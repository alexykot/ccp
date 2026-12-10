"""A plane-launched `claude -p` (SPEC §24.3, house rule E8): its environment without the API keys, the
session id ccp chose and recorded for it before the launch (§23.7), the JSON it prints, and whether it
stopped on a quota. The architect and estimator seats launch through it."""
from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ccp import schema
from ccp.envvars import envvar
from ccp.queue import QueueError, lib

# §23.7: QUEUE_ROOT/headless/<session_id>.json, a headless child's launch record, and its contract.
LAUNCH_DIR = "headless"
LAUNCH_SCHEMA = Path(__file__).resolve().parents[1] / "contracts" / "headless_launch.schema.json"

STRIP_KEYS = ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY", "ANTHROPIC_AUTH_TOKEN")

QUOTA_RE = re.compile(
    r"(usage limit|session limit|limit reached|rate[ _-]?limit|credit balance|out of credits|"
    r"quota|5-hour limit|weekly limit|resets? at)",
    re.I,
)

ISO_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})")

EPOCH_RE = re.compile(r"\b(1[7-9]\d{8})\b")


def headless_env(project_id: str, seat: str) -> dict[str, str]:
    """The environment of a plane-launched `claude -p` (SPEC §24.3): ours without the API keys, plus
    the resource attributes that route its telemetry to the project and to its seat, subagents too."""
    env = {k: v for k, v in os.environ.items() if k not in STRIP_KEYS}
    keep = [x.strip() for x in (env.get("OTEL_RESOURCE_ATTRIBUTES") or "").split(",")
            if x.strip() and not x.strip().startswith("ccp.")]
    env["OTEL_RESOURCE_ATTRIBUTES"] = ",".join(keep + [f"ccp.project_id={project_id}", f"ccp.seat={seat}"])
    return env


def launch_record(session_id: str, seat: str, project_id: str, ref: str, at: datetime) -> dict[str, Any]:
    """§23.7: a headless child's launch record, ids and a time only: its session id, the seat that launches it,
    the project, when, and `ref`, the id of the seat's own record of the call (a review id, a run id)."""
    return {"session_id": session_id, "seat": seat, "project_id": project_id, "launched_at": lib.fmt_dt(at),
            "ref": ref}


def record_launch(q: Path, *, seat: str, project_id: str, ref: str) -> str:
    """§23.7: a fresh session id for a headless child, recorded in `QUEUE_ROOT/headless/<session_id>.json`
    before the child is launched, and returned for its `--session-id`. A record that breaks its contract or
    cannot be written raises QueueError, and the seat does not launch."""
    sid = str(uuid.uuid4())
    rec = launch_record(sid, seat, project_id, ref, datetime.now(timezone.utc))
    errs = schema.schema_errors(rec, json.loads(LAUNCH_SCHEMA.read_text()), at="headless launch record")
    if errs:
        raise QueueError("; ".join(errs), 1)
    try:
        lib.write_json(q / LAUNCH_DIR / f"{sid}.json", rec)
    except OSError as exc:
        raise QueueError(f"headless launch record not written: {exc}", 1) from exc
    return sid


def claude_argv(override_var: str, prompt: str, flags: list[str], *, session_id: str) -> list[str]:
    """A seat's `claude -p` argv: `env` removing each of `STRIP_KEYS`, the binary named by the seat's override
    variable (`claude` when it is unset), `-p`, the prompt, `--session-id` with the id `record_launch` recorded,
    and the seat's flags."""
    argv = ["env"]
    for k in STRIP_KEYS:
        argv += ["-u", k]
    return argv + [envvar(override_var) or "claude", "-p", prompt, "--session-id", session_id, *flags]


def parse_claude_json(stdout: str) -> dict[str, Any]:
    """The result object of `--output-format json`: the last `result` entry of a list, the object itself, or
    the last JSON object line of mixed output; {} when there is none."""
    s = (stdout or "").strip()
    if not s:
        return {}
    try:
        obj = json.loads(s)
        if isinstance(obj, list):
            obj = next((x for x in reversed(obj) if isinstance(x, dict) and x.get("type") == "result"), {})
        return obj if isinstance(obj, dict) else {}
    except json.JSONDecodeError:
        for line in reversed(s.splitlines()):
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    return obj
            except json.JSONDecodeError:
                continue
    return {}


def detect_quota(res: dict[str, Any], stdout: str, stderr: str) -> tuple[bool, str | None, str | None]:
    """(stopped on a quota, its class `credit` or `session`, when it resets as a UTC stamp or None)."""
    text = " ".join([str(res.get("result") or ""), str(res.get("api_error_status") or ""), stdout[-4000:], stderr[-4000:]])
    is_err = bool(res.get("is_error")) or not res
    if not (is_err and QUOTA_RE.search(text)) and str(res.get("api_error_status") or "") != "429":
        return False, None, None
    qclass = "credit" if re.search(r"credit|balance", text, re.I) else "session"
    resets = res.get("resets_at")
    if not resets:
        m = ISO_RE.search(text)
        if m:
            resets = m.group(0)
        else:
            m = EPOCH_RE.search(text)
            if m:
                resets = lib.fmt_dt(datetime.fromtimestamp(int(m.group(1)), tz=timezone.utc))
    if resets:
        try:
            resets = lib.fmt_dt(lib.parse_dt(resets))
        except Exception:
            resets = None
    return True, qclass, resets
