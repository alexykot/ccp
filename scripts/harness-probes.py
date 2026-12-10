#!/usr/bin/env python3
"""harness-probes.py — what a headless `claude -p` shows at the points ADR-0047's hook rests on (its Spike report
and D10's untested points), one probe a question; docs/design/harness-probes.md records the results and the
interactive probes the operator runs. Plane development only (E7): it holds its own program and reads and writes
no queue. Each probe runs in a fresh temporary directory, with a PreToolUse hook on Bash that is this script
again (`--hook`), logging only the hook input's ids. Every call spends a little of the login's allowance."""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ccp.headless import STRIP_KEYS, parse_claude_json  # noqa: E402

BIN_VAR = "CCP_PROBE_CLAUDE_BIN"
HOOK_KEYS = ("session_id", "agent_id", "agent_type", "hook_event_name", "tool_name")
ENV_PREFIX = "CLAUDE_CODE_"
MAX_BUDGET_USD = "0.25"
CALL_TIMEOUT_S = 300


# ------------------------------------------------------------------------------ the hook

def hook(log: Path, rewrite_to: str | None, stdin: str) -> str:
    """The PreToolUse hook: one line in `log` with only HOOK_KEYS of its input; with `rewrite_to`, the answer that
    replaces the Bash command, else nothing."""
    try:
        data = json.loads(stdin)
    except json.JSONDecodeError:
        data = {}
    data = data if isinstance(data, dict) else {}
    with open(log, "a") as fh:
        fh.write(json.dumps({k: data.get(k) for k in HOOK_KEYS}) + "\n")
    if rewrite_to is None:
        return ""
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                              "updatedInput": {**tool_input, "command": rewrite_to}}})


# ------------------------------------------------------------------------------ one call

class Probe:
    """One probe's temporary directory and its calls to `claude -p`."""

    def __init__(self, d: Path, model: str):
        self.d, self.model, self.calls = d, model, 0

    def claude(self, command: str, *flags: str, rewrite_to: str | None = None) -> tuple[dict[str, Any], list[dict]]:
        """One `claude -p` asked to run `command` in Bash: (its result object, {} when none; the hook's log lines)."""
        self.calls += 1
        log = self.d / f"hook-{self.calls}.jsonl"
        cmd = [sys.executable, str(Path(__file__).resolve()), "--hook", str(log)]
        if rewrite_to is not None:
            cmd += ["--rewrite-to", rewrite_to]
        settings = self.d / f"settings-{self.calls}.json"
        settings.write_text(json.dumps({"hooks": {"PreToolUse": [
            {"matcher": "Bash", "hooks": [{"type": "command", "command": shlex.join(cmd)}]}]}}))
        prompt = f"Run this one Bash command exactly as written, once, and then stop:\n{command}\n"
        argv = [*strip_argv(), claude_bin(), "-p", prompt, *flags, "--settings", str(settings), "--model", self.model,
                "--max-budget-usd", MAX_BUDGET_USD, "--output-format", "json", "--allowedTools", "Bash"]
        try:
            proc = subprocess.run(argv, cwd=self.d, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  timeout=CALL_TIMEOUT_S)
            out = proc.stdout
        except subprocess.TimeoutExpired:
            out = ""
        lines = [json.loads(x) for x in log.read_text().splitlines() if x.strip()] if log.is_file() else []
        return parse_claude_json(out), lines


def strip_argv() -> list[str]:
    argv = ["env"]
    for k in STRIP_KEYS:
        argv += ["-u", k]
    return argv


def claude_bin() -> str:
    return os.environ.get(BIN_VAR) or "claude"


def ids(lines: list[dict], key: str) -> list[Any]:
    return sorted({x.get(key) for x in lines}, key=str)


# ------------------------------------------------------------------------------ the probes

def _session_id(p: Probe, *flags: str) -> tuple[bool, dict[str, Any]]:
    sid = str(uuid.uuid4())
    res, lines = p.claude("echo probe", "--session-id", sid, *flags)
    seen = {"session_id": sid, "hook_calls": len(lines), "hook_session_ids": ids(lines, "session_id"),
            "hook_agent_ids": ids(lines, "agent_id"), "result_session_id": res.get("session_id")}
    return bool(lines) and seen["hook_session_ids"] == [sid] and res.get("session_id") == sid, seen


def probe_session_id(p: Probe) -> tuple[bool, dict[str, Any]]:
    """With `--session-id <uuid>`, do the hook input's and the result's `session_id` equal it?"""
    return _session_id(p)


def probe_session_id_unpersisted(p: Probe) -> tuple[bool, dict[str, Any]]:
    """The same with `--no-session-persistence`, as the estimator launches."""
    return _session_id(p, "--no-session-persistence")


def probe_resume(p: Probe) -> tuple[bool, dict[str, Any]]:
    """A second call with `--resume <uuid>` of the first: is the hook input's `session_id` the same or new?"""
    sid = str(uuid.uuid4())
    first, lines1 = p.claude("echo first", "--session-id", sid)
    second, lines2 = p.claude("echo second", "--resume", sid)
    seen = {"session_id": sid, "first_hook_session_ids": ids(lines1, "session_id"),
            "first_result_session_id": first.get("session_id"),
            "resumed_hook_session_ids": ids(lines2, "session_id"), "resumed_result_session_id": second.get("session_id"),
            "same": ids(lines2, "session_id") == [sid]}
    return bool(lines1) and bool(lines2), seen


def probe_rewrite(p: Probe) -> tuple[bool, dict[str, Any]]:
    """The hook answers `updatedInput` with a command that writes a second marker: which marker exists?"""
    original, rewritten = p.d / "original-marker", p.d / "rewritten-marker"
    res, lines = p.claude(f"touch {shlex.quote(str(original))}", rewrite_to=f"touch {shlex.quote(str(rewritten))}")
    seen = {"hook_calls": len(lines), "original_ran": original.exists(), "rewritten_ran": rewritten.exists(),
            "result_session_id": res.get("session_id")}
    return bool(lines) and seen["original_ran"] != seen["rewritten_ran"], seen


def probe_bash_env(p: Probe) -> tuple[bool, dict[str, Any]]:
    """The names, never the values, of the CLAUDE_CODE_* variables a Bash child sees."""
    names = p.d / "env-names"
    p.claude(f"env | cut -d= -f1 | grep '^{ENV_PREFIX}' | sort -u > {shlex.quote(str(names))}")
    got = sorted({x for x in names.read_text().split() if x.startswith(ENV_PREFIX)}) if names.is_file() else []
    mine = sorted(k for k in os.environ if k.startswith(ENV_PREFIX))
    return names.is_file(), {"names": got, "also_in_this_script_s_environment": [k for k in got if k in mine]}


PROBES: dict[str, Callable[[Probe], tuple[bool, dict[str, Any]]]] = {
    "session-id": probe_session_id,
    "session-id-unpersisted": probe_session_id_unpersisted,
    "resume": probe_resume,
    "rewrite": probe_rewrite,
    "bash-env": probe_bash_env,
}


# ------------------------------------------------------------------------------ main

def run(model: str) -> int:
    """`claude --version`, then one JSON object a probe on stdout; exit 0 when every probe is ok."""
    v = subprocess.run([*strip_argv(), claude_bin(), "--version"], capture_output=True, text=True)
    if v.returncode != 0:
        print(f"claude --version failed (exit {v.returncode}); no probe ran", file=sys.stderr)
        return 1
    print(v.stdout.strip())
    bad = 0
    for name, fn in PROBES.items():
        with tempfile.TemporaryDirectory(prefix=f"ccp-probe-{name}-") as d:
            ok, seen = fn(Probe(Path(d).resolve(), model))
        bad += not ok
        print(json.dumps({"probe": name, "ok": ok, "observed": seen}), flush=True)
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--list", action="store_true", help="print the probe names and launch nothing")
    ap.add_argument("--model", default="haiku", help="the model each call runs on (default: haiku)")
    ap.add_argument("--hook", metavar="LOG", help=argparse.SUPPRESS)  # the probes' PreToolUse hook
    ap.add_argument("--rewrite-to", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.hook:
        out = hook(Path(a.hook), a.rewrite_to, sys.stdin.read())
        if out:
            print(out)
        return 0
    if a.list:
        print("\n".join(PROBES))
        return 0
    return run(a.model)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
