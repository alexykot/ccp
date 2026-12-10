#!/usr/bin/env python3
"""The event ledger shared by `ccp` and the observability scripts: QUEUE_ROOT/observability/events.jsonl.

It validates and appends events, holds the work.json lock and the shared constants, among them the
values only read, never written (`WAIT_READ_ONLY`, `LEGACY_EVENT_TYPES`, `LEGACY_ACTORS`: house rule E9; a test,
`tests/test_event_registry.py`, holds the contracts' enums to the written values plus these), and folds a task's events
into its timers. The board (`ccp board`, SPEC §28) is the status; the older snapshot and its scripts are retired
(ADR-0034 D7).

The timers (`wall_hours`, `wait_hours`, `work_hours`) are SPEC §23.3's.
"""

from __future__ import annotations

import io
import json
import os
import re
import secrets
import sys
from contextlib import contextmanager, redirect_stderr
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LEAD = "design-seat"  # §2: the actor the lead's commands record as (queue.lead_actor guards its records)
# E27: the write forms the SPEC gives the lead alone (§3.5, §13.4, §17.5, §10.4, §17.9, §10.2, §25.3, §29.3), each
# (the command as typed after the program, the arguments that make it a write: "" for every call). The one list
# `queue.lead_actor` guards, and that docs/cli's Who column and every command printed for the lead follow.
LEAD_ONLY = (
    ("ccp tasks sign-off", ""),
    ("ccp tasks ruling", ""),
    ("ccp tasks follow-up", ""),
    ("ccp tasks prefer", "<id>… | --clear"),
    ("ccp tasks hold", "<id> | --clear <id>"),
    ("team.sh gate decide", ""),
    ("team.sh gate ask-director", ""),
    ("team.sh gate ask-operator", ""),
    ("team.sh runner spawn", "without --dry-run"),
    ("team.sh runner bind", ""),
    ("team.sh runner scope", ""),
    ("team.sh runner rotate", ""),
    ("team.sh runner stop", ""),
    ("ccp allowance continue", ""),
    ("ccp upgrade take", ""),
    ("ccp upgrade decline", ""),
)
LEAD_ONLY_COMMANDS = tuple(c for c, _ in LEAD_ONLY)


def lead_command(line: str) -> str:
    """A command line printed for the lead to run, as the lead runs it: `ACTOR=<LEAD> ` before it, so the guard
    (`queue.lead_actor`) takes it as printed. `line` starts with a `LEAD_ONLY` command; any other is a programming
    error (ValueError)."""
    if not any(line == c or line.startswith(c + " ") for c in LEAD_ONLY_COMMANDS):
        raise ValueError(f"{line!r} starts with no lead-only command (lib.LEAD_ONLY)")
    return f"ACTOR={LEAD} {line}"
RUNNER = "task-runner"  # §2: the actor the runner's commands record as
VERIFIER = "task-verifier"  # §2: the actor the verifier's records are written as (queue.seat_actor)
DIRECTOR = "director"  # §2.7, §23.2: the director's ledger actor, limited to the records ACTOR_RECORDS gives it
SEAT_IDS = (RUNNER, VERIFIER, LEAD)  # §18.3 (the director has no heartbeat, so it is no seat id here)
# The retired watchdog seat: old rows hold it, read only (E9); a test (`tests/test_event_registry.py`) holds the
# contracts' actor enums to the written values plus this.
LEGACY_ACTORS = ("delivery-watchdog",)
ACTORS = SEAT_IDS + (DIRECTOR, "adapter", "operator", "system", "plane-session")  # plane-session: §31.5 triage
# E27, §2.7: the actors limited to some records, each with the (type, op) pairs it may write; `validate_event`
# refuses it any other, and `queue.actor` refuses it as a command's ACTOR (`queue.actor_for` admits its pairs). The
# director records only the notices it sends (§3.6).
ACTOR_RECORDS: dict[str, frozenset[tuple[str, str]]] = {DIRECTOR: frozenset({("notify", "sent")})}
# E27, §2.7: ccp's entry (`queue.entry_refusal`) runs, for an actor `ACTOR_RECORDS` limits, only these read forms and
# that actor's `ACTOR_FORMS`, and refuses every other command before it writes. Each is (the command as typed after
# the program, the form: "" for any flags, a flag and its value, or "without F, G" for neither flag given), as
# `LEAD_ONLY` writes them.
LIMITED_READS = (
    ("ccp board status", ""),
    ("ccp board task", ""),
    ("ccp where", "without --register-lead, --register-director"),
    ("ccp orientation", ""),
    ("ccp tasks list", ""),
    ("ccp tasks check", ""),
    ("ccp spec show", ""),
    ("ccp adr check", ""),
    ("ccp notify pending", ""),
    ("ccp notify render", ""),
)
# Each limited actor's write forms: the command-line side of its `ACTOR_RECORDS`.
ACTOR_FORMS: dict[str, tuple[tuple[str, str], ...]] = {DIRECTOR: (("ccp notify sent", "--via director"),)}
# architecture_review and docs_audit: the retired review kinds' types (ADR-0034 D5), still read so an older ledger folds; nothing writes them (E9)
REVIEW_EVENT_TYPES = ("architecture_review", "docs_audit", "architect")
TEAM_EVENT_TYPES = ("gate", "runner")
TOOLKIT_EVENT_TYPES = ("run", "review", "verify", "allowance", "plane", "suite", "prefer", "hold", "sign_off",
                       "ruling", "notify", "pr")
# Read-only legacy types (E9's alias): the schema still allows them, so an old ledger validates; ccp writes none.
LEGACY_EVENT_TYPES = ("hosting",)  # an old ledger's hosting switch (Grok hosting is gone)
EVENT_TYPES = ("phase", "waiting_on", "lease", "claude", "auth", "seat", "durable", "note", "question", "spec_maintainer",
               *REVIEW_EVENT_TYPES, *TEAM_EVENT_TYPES, *TOOLKIT_EVENT_TYPES)
EVENT_OPS = (
    "set",
    "clear",
    "transition",
    "launch",
    "exit",
    "heartbeat",
    "reconcile",
    "raised",
    "answered",
    "escalated",
    "resolved_by_operator",
    "forwarded_to_director",
    "resolved_by_director",
    "rebound",
    "opened",
    "decided",
    "spawn",
    "scope",
    "rotate",
    "stop",
    "starved",
    "switch",
    "bound",
    "stopped",
    "reported",
    "abandoned",
    "recorded",
    "sample",
    "proposed",
    "again",
    "triaged",
    "built",
    "armed",
    "fired",
    "pending",
    "sent",
    "adopted",
    "archived",
    "edited",
    "merged",
    "revoked",
)
# §10.1's runtime waits: what set-waiting-on.sh accepts on `set`. WAIT_READ_ONLY is read from an older queue,
# cleared like any wait, and never written (E9's alias).
WAIT_REASONS = ("quota", "reauth", "operator_decision", "runner", "spec_maintainer", "design_seat", "director",
                "null-class", "operator_step")
WAIT_READ_ONLY = ("steerer",)

OPEN_GATE_STATUSES = ("open", "waiting_director", "waiting_operator")
# §3.7, §17.9: the gate classes no delegation covers, which the lead takes to the operator and never forwards to the
# director (`gate ask-director` and `gate decide --by director` refuse them).
OPERATOR_GATE_CLASSES = ("spend", "credential", "reauth")
# §17.3: the spec question statuses that still hold the tasks a question blocks (`escalated`: to the director or the
# operator, `escalated_to`).
OPEN_QUESTION_STATUSES = ("open", "escalated")
# §17.5: the waits an answer clears on the tasks its question blocks (`steerer`: WAIT_READ_ONLY's old route).
ANSWER_CLEARS = ("spec_maintainer", "operator_decision", "director", "steerer")
# §17.3: who an escalated question waits on, by the verdict that escalated it.
ESCALATING_VERDICTS = {"needs_director": "director", "needs_operator": "operator"}


def question_fold(verdict: Any) -> dict[str, str]:
    """§17.5: the keys an answer's verdict sets on its question, for the ledger's fold and `process` alike: an
    escalating verdict (`ESCALATING_VERDICTS`) sets `status: escalated` and `escalated_to`, any other `answered`."""
    if verdict in ESCALATING_VERDICTS:
        return {"status": "escalated", "escalated_to": ESCALATING_VERDICTS[verdict]}
    return {"status": "answered"}


def fold_question(q: dict[str, Any], verdict: Any) -> None:
    """Applies `question_fold(verdict)` to the question record `q`: a question no longer escalated holds no `escalated_to`."""
    q.pop("escalated_to", None)
    q.update(question_fold(verdict))


def escalated_to(q: dict[str, Any]) -> str | None:
    """§17.3: who an `escalated` question waits on, `director` or `operator`; an escalated one with no `escalated_to`
    (an older file or ledger) reads as `operator`. None for a question that is not escalated."""
    if q.get("status") != "escalated":
        return None
    return "director" if q.get("escalated_to") == "director" else "operator"


def held_tasks(questions: Any, gates: Any) -> set[str]:
    """§17.3, §17.9, §18.2: the tasks an open spec question or an undecided lead gate holds back: each `blocks`
    entry of a question whose status is in OPEN_QUESTION_STATUSES, and the `task_id` of each gate to the lead
    (`to: design_seat`) whose status is in OPEN_GATE_STATUSES. A record that is not an object holds nothing."""
    held: set[str] = set()
    for q in questions:
        if isinstance(q, dict) and q.get("status") in OPEN_QUESTION_STATUSES and isinstance(q.get("blocks"), list):
            held.update(str(t) for t in q["blocks"])
    for g in gates:
        if isinstance(g, dict) and g.get("to") == "design_seat" and g.get("status") in OPEN_GATE_STATUSES \
                and g.get("task_id"):
            held.add(str(g["task_id"]))
    return held


STATUS_ENUM = (
    "pending",
    "leased",
    "implementing",
    "implemented",
    "reviewing",
    "fixing",
    "reviewed",
    "submitted",
    "verifying",
    "merging",
    "done",
    "blocked",
    "failed",
    "dropped",
)
MID_FLIGHT = {
    "leased",
    "implementing",
    "reviewing",
    "fixing",
    "implemented",
    "reviewed",
    "submitted",
    "verifying",
    "merging",
}
WORK_PHASES = {
    "implement",
    "implementing",
    "mk_pr",
    "mk-pr",
    "mkpr",
    "review",
    "reviewing",
    "fixing",
    "fix-review",
    "fix_review",
    "verify",
    "verifying",
    "merge",
    "merging",
}
REQUIRED_PAYLOAD = {
    ("phase", "transition"): ("from", "to"),
    ("waiting_on", "set"): ("reason",),
    ("waiting_on", "clear"): ("reason", "was"),
    ("lease", "set"): ("holder",),
    ("lease", "clear"): ("holder",),
    ("sign_off", "recorded"): ("stage", "by", "words", "head"),
    ("sign_off", "revoked"): ("stage", "by", "words"),  # §3.5: `--follow-up` is carried when given
    ("ruling", "recorded"): ("id", "n", "words"),
    ("notify", "pending"): ("trigger", "project", "task", "id", "reason"),
    ("notify", "sent"): ("trigger", "project", "task", "id", "via", "by", "ok"),
    ("claude", "launch"): ("phase", "prompt_ref"),
    ("claude", "exit"): ("exit_code",),
    ("auth", "transition"): ("overall",),
    ("seat", "heartbeat"): ("seat_id", "wake_kind", "action_summary"),
    ("durable", "reconcile"): ("field", "old", "new"),
    ("note", "set"): ("message",),
    # §17.8 spec maintainer
    ("question", "raised"): ("question_id", "raised_by", "blocks", "route", "spec_refs"),
    ("question", "answered"): ("question_id", "verdict", "answered_by"),
    ("question", "escalated"): ("question_id", "blocks", "email_sent"),
    ("question", "resolved_by_operator"): ("question_id", "commit_sha"),
    ("question", "forwarded_to_director"): ("question_id", "blocks"),  # §17.8
    ("question", "resolved_by_director"): ("question_id", "commit_sha", "grant"),
    ("spec_maintainer", "set"): ("holder", "reason"),
    ("spec_maintainer", "clear"): ("holder", "reason"),
    ("spec_maintainer", "rebound"): ("old_session_id", "new_session_id", "alias"),
    # §23.7: gates (task-scoped) and the runner teammate (project-level)
    ("gate", "opened"): ("escalation_id", "class", "standing"),
    ("gate", "decided"): ("escalation_id", "decision", "decided_by", "authority"),
    ("gate", "escalated"): ("escalation_id",),
    ("runner", "spawn"): ("name", "scope", "prompt_ref"),
    ("runner", "scope"): ("name", "scope", "prompt_ref"),
    ("runner", "rotate"): ("name", "reason"),
    ("runner", "stop"): ("name", "reason"),
    ("runner", "bound"): ("name", "previous"),
    ("runner", "starved"): ("slot", "scope", "in_flight"),  # §23.2: ccp tasks next --holder, nothing ready
    # §23.2 the toolkit's ledger
    ("run", "opened"): ("run_id", "phase", "round", "agent_type", "expected_model", "expected_effort"),
    ("run", "bound"): ("run_id", "agent_id"),
    ("run", "stopped"): ("run_id", "agent_id"),
    ("run", "reported"): ("run_id", "outcome"),
    ("run", "abandoned"): ("run_id", "reason"),
    ("run", "recorded"): ("run_id", "mutants", "killed", "unbuilt", "survived"),  # §20.6 `ccp mutate`
    ("review", "recorded"): ("run_id", "verdict", "severity"),
    ("verify", "recorded"): ("run_id", "verdict", "head_sha"),
    ("allowance", "sample"): ("five_hour", "seven_day", "resets_at"),
    ("allowance", "decided"): ("to", "reason", "resets_at"),
    # §25.4 the session wake: the lead armed one (`session-wake --armed`), and it fired (`--fire`)
    ("allowance", "armed"): ("five_hour_resets_at", "wake_at"),
    ("allowance", "fired"): ("five_hour", "unparked"),
    ("plane", "proposed"): ("proposal_id", "need"),
    ("plane", "again"): ("proposal_id",),
    ("plane", "triaged"): ("proposal_id", "decision"),
    ("plane", "built"): ("proposal_id", "built_task"),
    # §4.5: `ccp init` adopted the product (the plane checkout's HEAD; the binding `written` or `kept`)
    ("plane", "adopted"): ("plane", "binding"),
    # §31.3: `ccp plane check --archive` moved or failed to move queue entries (counts only, no paths)
    ("plane", "archived"): ("day", "archived", "not_moved"),
    ("suite", "recorded"): ("suite_id", "exit_code", "seconds"),
    # §23.2: the local PR host's record (ccp/prhost.py `Local`), one per opening, body edit and merge
    ("pr", "opened"): ("pr", "head"),
    ("pr", "edited"): ("pr", "head"),
    ("pr", "merged"): ("pr", "head", "merge_commit"),
    ("prefer", "set"): ("by", "reason"),
    ("prefer", "clear"): ("was", "reason"),
    # The retired architecture review and docs audit (ADR-0034 D5): readers of old records only.
    # Review events are project-level: task_id is empty; they never touch task timers.
    ("architecture_review", "launch"): ("review_id", "phase", "prompt_ref"),
    ("architecture_review", "exit"): ("review_id", "phase", "exit_code"),
    ("architecture_review", "transition"): ("review_id", "from", "to"),
    ("architecture_review", "set"): ("holder", "reason"),
    ("architecture_review", "clear"): ("holder", "reason"),
    ("docs_audit", "launch"): ("review_id", "phase", "prompt_ref"),
    ("docs_audit", "exit"): ("review_id", "phase", "exit_code"),
    ("docs_audit", "transition"): ("review_id", "from", "to"),
    ("docs_audit", "set"): ("holder", "reason"),
    ("docs_audit", "clear"): ("holder", "reason"),
    ("architect", "launch"): ("review_id", "phase", "prompt_ref"),
    ("architect", "exit"): ("review_id", "phase", "exit_code"),
    ("architect", "transition"): ("review_id", "from", "to"),
    ("architect", "set"): ("holder", "reason"),
    ("architect", "clear"): ("holder", "reason"),
}
# §18.3: no seat runs on a routine (the team lead sees idle and failure notices directly), so
# every seat is event-only: there is no stale rule for seats and no verifier-progress timer.
SECRET_VALUE_RE = re.compile(
    r"(sk-ant-[A-Za-z0-9_-]{8,}"
    r"|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"
    r"|(?:ANTHROPIC_API_KEY|CLAUDE_API_KEY|ANTHROPIC_AUTH_TOKEN)\s*[:=]\s*\S+"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|ghp_[A-Za-z0-9]{20,})",
    re.I,
)


def die(msg: str, code: int = 1) -> None:
    print(f"observability: {msg}", file=sys.stderr)
    raise SystemExit(code)


def utcnow() -> datetime:
    raw = os.environ.get("OBS_NOW") or os.environ.get("NOW")
    if raw:
        return parse_dt(raw)
    return datetime.now(timezone.utc)


def fmt_dt(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if not value:
        raise ValueError("empty datetime")
    s = str(value).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def looks_like_secret(text: str) -> bool:
    return bool(SECRET_VALUE_RE.search(text or ""))


def wait_writer_cmd(action: str, tid: str, reason: str, *, actor: str, project_id: str, task_only: bool = False,
                    quota_class: str | None = None, resets_at: str | None = None,
                    planned_resume_at: str | None = None, detail: str | None = None) -> list[str]:
    """The argv of one call to `waiting_on`'s single writer, scripts/observability/set-waiting-on.sh (§10.1): each
    option that is set, and `--task-only` when asked. Each caller runs it and handles its failure itself."""
    writer = Path(__file__).resolve().parents[1] / "scripts" / "observability" / "set-waiting-on.sh"
    cmd = [str(writer), action, tid, reason, "--actor", actor, "--project-id", project_id]
    for flag, value in (("--quota-class", quota_class), ("--resets-at", resets_at),
                        ("--planned-resume-at", planned_resume_at), ("--detail", detail)):
        if value:
            cmd += [flag, value]
    if task_only:
        cmd.append("--task-only")
    return cmd


def queue_root() -> Path:
    raw = os.environ.get("QUEUE_ROOT")
    if not raw:
        die("set QUEUE_ROOT to live queue dir outside product git")
    return Path(raw).expanduser().resolve()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text())


@contextmanager
def work_lock(root: Path):
    """SPEC §16.4: the lock every writer of QUEUE_ROOT/work.json holds across its read and write (the
    same `work.json.lock` as ccp's `file_lock`), so two writers at once cannot lose each other's change."""
    import fcntl  # noqa: PLC0415

    lp = Path(root) / "work.json.lock"
    lp.parent.mkdir(parents=True, exist_ok=True)
    with lp.open("a") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def write_atomic(path: Path, text: str) -> None:
    """The one atomic write: `text` into a temporary file beside `path`, under a name no other writer
    (process or thread) takes, then replaced onto `path`; a write that fails removes its temporary file.
    The directory must exist."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp")
    try:
        with open(tmp, "x", encoding="utf-8", newline="") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(path, json.dumps(obj, indent=2) + "\n")


def load_events(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    for i, line in enumerate(path.read_text().splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError as exc:
            die(f"events.jsonl line {i}: {exc}")
        if not isinstance(ev, dict):
            die(f"events.jsonl line {i}: not an object")
        out.append(ev)
    out.sort(key=lambda e: str(e.get("at") or ""))
    return out


def validate_event(ev: dict[str, Any], *, require_payload: bool = True) -> list[str]:
    """The errors of one event to be written: its actor is one of `ACTORS`, never a `LEGACY_ACTORS` one, and an
    actor `ACTOR_RECORDS` limits writes only its (type, op) pairs (E27, §2.7)."""
    errors: list[str] = []
    for key in ("at", "project_id", "task_id", "actor", "type", "op", "payload"):
        if key not in ev:
            errors.append(f"missing {key}")
    if ev.get("actor") not in ACTORS:
        errors.append(f"invalid actor {ev.get('actor')!r}")
    elif ev["actor"] in ACTOR_RECORDS and (ev.get("type"), ev.get("op")) not in ACTOR_RECORDS[ev["actor"]]:
        errors.append(f"actor {ev['actor']} may not write {ev.get('type')}/{ev.get('op')}")
    if ev.get("type") not in EVENT_TYPES:
        errors.append(f"invalid type {ev.get('type')!r}")
    if ev.get("op") not in EVENT_OPS:
        errors.append(f"invalid op {ev.get('op')!r}")
    if not ev.get("project_id"):
        errors.append("project_id empty")
    try:
        parse_dt(ev.get("at"))
    except Exception:
        errors.append("at is not RFC3339")
    payload = ev.get("payload")
    if not isinstance(payload, dict):
        errors.append("payload must be object")
        payload = {}
    needed = REQUIRED_PAYLOAD.get((ev.get("type"), ev.get("op")))
    if require_payload and needed:
        for k in needed:
            if k not in payload:
                errors.append(f"payload missing {k}")
    dumped = json.dumps(ev, default=str)
    if looks_like_secret(dumped):
        errors.append("refusing secret-like value (API key / token / private key)")
    return errors


def events_path(root: Path) -> Path:
    """The ledger this queue root writes and reads: observability/events.jsonl."""
    return root / "observability" / "events.jsonl"


def append_event(root: Path, ev: dict[str, Any]) -> dict[str, Any]:
    errors = validate_event(ev)
    if errors:
        die("invalid event: " + "; ".join(errors))
    ev = {
        "at": ev["at"],
        "project_id": ev["project_id"],
        "task_id": ev.get("task_id") or "",
        "actor": ev["actor"],
        "type": ev["type"],
        "op": ev["op"],
        "payload": ev.get("payload") or {},
    }
    dest = events_path(root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(ev, separators=(",", ":"), ensure_ascii=False)
    with dest.open("a") as fh:
        fh.write(line + "\n")
    return ev


def new_task_state(task_id: str) -> dict[str, Any]:
    return {
        "task_id": task_id,
        "durable_status": None,
        "runtime_status": None,
        "phase": None,
        "waiting_on": None,
        "waiting_on_since": None,
        "planned_resume_at": None,
        "quota_class": None,
        "implementation_started_at": None,
        "wait_seconds": 0.0,
        "work_seconds": 0.0,
        "cursor": None,
        "claude_open": False,
        "claude_pid": None,
        "pr_url": None,
        "head_sha": None,
        "lease_holder": None,
        "lease_expires_at": None,
        "prompt_last_ref": None,
        "wait_detail": None,
        "wait_by_reason": {},
        "wait_by_qid": {},
    }


def is_work_phase(phase: str | None) -> bool:
    return bool(phase) and phase in WORK_PHASES


def accrue(state: dict[str, Any], until: datetime) -> None:
    cursor = state.get("cursor")
    if not cursor:
        state["cursor"] = until
        return
    if until <= cursor:
        state["cursor"] = until
        return
    delta = (until - cursor).total_seconds()
    if state.get("waiting_on"):
        state["wait_seconds"] += delta
        reason = str(state["waiting_on"])
        by_reason = state.setdefault("wait_by_reason", {})
        by_reason[reason] = by_reason.get(reason, 0.0) + delta
        detail = str(state.get("wait_detail") or "")
        if detail.startswith("sm-"):
            by_qid = state.setdefault("wait_by_qid", {})
            key = f"{detail}|{reason}"
            by_qid[key] = by_qid.get(key, 0.0) + delta
    elif is_work_phase(state.get("phase")) and state.get("claude_open"):
        state["work_seconds"] += delta
    state["cursor"] = until


def apply_event(
    tasks: dict[str, dict[str, Any]],
    seats: dict[str, dict[str, Any]],
    auth: dict[str, Any],
    ev: dict[str, Any],
    extra: dict[str, Any] | None = None,
) -> None:
    at = parse_dt(ev["at"])
    typ, op = ev.get("type"), ev.get("op")
    payload = ev.get("payload") or {}
    task_id = ev.get("task_id") or ""

    if typ in ("question", "spec_maintainer"):
        # §17.8: question + lock ledger. Never touches task timers.
        if extra is not None:
            apply_spec_maintainer_event(extra, ev)
        return

    if typ in LEGACY_EVENT_TYPES:
        return  # read past it

    if typ in TOOLKIT_EVENT_TYPES:
        # §23.2: the toolkit's own ledger. The phase, lease and waiting_on events ccp writes beside
        # these move the task; these never do.
        return

    if typ in TEAM_EVENT_TYPES:
        # §23.7: gate + runner ledger. Project-level; never moves a task phase,
        # opens a work interval or starts the wall timer. waiting_on for gates goes through
        # set-waiting-on.sh as for every other wait.
        if extra is not None:
            led = extra.setdefault(typ, {})
            led["last_op"] = op
            led["updated_at"] = ev["at"]
            for k in ("escalation_id", "decision", "scope", "reason", "name"):
                if payload.get(k) is not None:
                    led[k] = payload[k]
        return

    if typ in REVIEW_EVENT_TYPES:
        # §19.10 / §21: project-level review ledger (reviewer + triage calls, review lock). Not
        # implementer work: never moves a task phase, opens a work interval or starts the wall timer.
        if extra is not None:
            ar = extra.setdefault(typ, {})
            if op == "transition":
                ar["last_review_id"] = payload.get("review_id")
                ar["status"] = payload.get("to")
                ar["updated_at"] = ev["at"]
        return

    if typ == "seat" and op == "heartbeat":
        sid = payload.get("seat_id") or task_id
        if sid:
            seats.setdefault(sid, empty_seat())
            seats[sid]["last_wake_at"] = ev["at"]
            seats[sid]["wake_kind"] = payload.get("wake_kind")
            seats[sid]["last_action"] = payload.get("action_summary") or ""
        return

    if typ == "auth" and op == "transition":
        auth["overall"] = payload.get("overall") or auth.get("overall") or "ok"
        auth["checked_at"] = ev["at"]
        failed = payload.get("failed_checks") or []
        if isinstance(failed, list):
            auth["failed_checks"] = [str(x) for x in failed]
        if "ambient_api_key" in payload:
            auth["ambient_api_key"] = bool(payload["ambient_api_key"])
        return

    if not task_id:
        return

    st = tasks.setdefault(task_id, new_task_state(task_id))
    accrue(st, at)

    if typ == "phase" and op == "transition":
        dest = payload.get("to")
        st["phase"] = dest
        if dest in STATUS_ENUM:
            st["runtime_status"] = dest
        if dest in ("implementing", "implement") and not st["implementation_started_at"]:
            st["implementation_started_at"] = ev["at"]
    elif typ == "waiting_on" and op == "set":
        st["waiting_on"] = payload.get("reason")
        st["waiting_on_since"] = ev["at"]
        st["planned_resume_at"] = payload.get("resets_at") or payload.get("planned_resume_at")
        st["quota_class"] = payload.get("quota_class")
        st["wait_detail"] = payload.get("detail")
        if st["waiting_on"] == "blocked":
            st["runtime_status"] = "blocked"
    elif typ == "waiting_on" and op == "clear":
        st["waiting_on"] = None
        st["waiting_on_since"] = None
        st["planned_resume_at"] = None
        st["quota_class"] = None
        st["wait_detail"] = payload.get("detail")
    elif typ == "lease" and op == "set":
        st["lease_holder"] = payload.get("holder")
        st["lease_expires_at"] = payload.get("expires_at")
        if st["runtime_status"] in (None, "pending"):
            st["runtime_status"] = "leased"
            st["phase"] = st["phase"] or "leased"
    elif typ == "lease" and op == "clear":
        st["lease_holder"] = None
        st["lease_expires_at"] = None
    elif typ == "claude" and payload.get("phase") == "spec-maintainer":
        # A headless call is audited like any plane launch, but it is not
        # implementer work — it must not move the task phase, open a work interval,
        # or start the wall timer.
        if op == "launch":
            st["prompt_last_ref"] = payload.get("prompt_ref") or st.get("prompt_last_ref")
    elif typ == "claude" and op == "launch":
        st["claude_open"] = True
        st["claude_pid"] = payload.get("pid")
        st["prompt_last_ref"] = payload.get("prompt_ref")
        if payload.get("phase"):
            st["phase"] = payload["phase"]
        if not st["implementation_started_at"]:
            st["implementation_started_at"] = ev["at"]
            if not st["runtime_status"] or st["runtime_status"] in ("pending", "leased"):
                st["runtime_status"] = "implementing"
    elif typ == "claude" and op == "exit":
        st["claude_open"] = False
        st["claude_pid"] = None
    elif typ == "durable" and op == "reconcile":
        field = payload.get("field")
        if field in ("status", "durable_status", "INDEX status", "INDEX.yaml status", "meta.status"):
            st["durable_status"] = payload.get("new")
        if field in ("pr_url", "pr"):
            st["pr_url"] = payload.get("new")
        if field in ("head_sha", "merge_sha"):
            st["head_sha"] = payload.get("new")
    elif typ == "note" and op == "set":
        pass

    if payload.get("pr_url"):
        st["pr_url"] = payload["pr_url"]
    if payload.get("head_sha"):
        st["head_sha"] = payload["head_sha"]


def apply_spec_maintainer_event(extra: dict[str, Any], ev: dict[str, Any]) -> None:
    typ, op = ev.get("type"), ev.get("op")
    payload = ev.get("payload") or {}
    if typ == "spec_maintainer":
        if op == "set":
            extra["lock"] = {
                "holder": payload.get("holder"),
                "since": ev.get("at"),
                "question_id": payload.get("question_id"),
            }
        elif op == "clear":
            extra["lock"] = None
        elif op == "rebound":
            extra["rebound"] = {"at": ev.get("at"), **payload}
        return
    qid = payload.get("question_id")
    if not qid:
        return
    q = extra.setdefault("questions", {}).setdefault(
        qid,
        {
            "question_id": qid,
            "task_id": ev.get("task_id") or None,
            "status": "open",
            "verdict": None,
            "route": None,
            "dispatch": None,
            "raised_by": None,
            "blocks": [],
            "since": ev.get("at"),
        },
    )
    if op == "raised":
        q["raised_by"] = payload.get("raised_by")
        q["blocks"] = list(payload.get("blocks") or [])
        q["route"] = payload.get("route")
        q["since"] = ev.get("at")
        q["task_id"] = ev.get("task_id") or q.get("task_id")
    elif op == "answered":
        q["verdict"] = payload.get("verdict")
        fold_question(q, payload.get("verdict"))
    elif op == "escalated":
        q["status"] = "escalated"
        q["escalated_to"] = "operator"
        q["verdict"] = q.get("verdict") or "needs_operator"
    elif op == "forwarded_to_director":
        q["status"] = "escalated"
        q["escalated_to"] = "director"
    elif op in ("resolved_by_operator", "resolved_by_director"):
        q.pop("escalated_to", None)
        q["status"] = "answered"
        q["verdict"] = "resolved"


def _pid_alive_raw(pid: Any) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except PermissionError:
        return True
    except (OSError, ValueError, TypeError):
        return False


def lock_is_stale(lock: dict[str, Any], now: datetime | None = None, host: str | None = None) -> bool:
    """§11.2 stale rule.

    Plane holder: stale when its pid is dead on this host (even inside the TTL), or when
    the TTL has passed and the pid cannot be checked (other host). Operator: stale only after TTL.
    """
    import socket

    now = now or datetime.now(timezone.utc)
    try:
        since = parse_dt(lock.get("since"))
        ttl = int(lock.get("ttl_seconds") or 0)
        expired = (now - since).total_seconds() > ttl
    except Exception:
        expired = True
    if lock.get("holder") == "operator":
        return expired
    local = host or socket.gethostname()
    lock_host = str(lock.get("host") or "")
    same_host = not lock_host or lock_host.split(".")[0].lower() == local.split(".")[0].lower()
    if same_host and lock.get("pid"):
        return not _pid_alive_raw(lock.get("pid"))
    return expired


def empty_seat() -> dict[str, Any]:
    return {
        "last_wake_at": None,
        "wake_kind": None,
        "last_action": "",
    }


_BINDING_LINE = re.compile(r"^([ \t]*)([^\s#:-][^:#]*?):(?:[ \t]+(.*))?$")


def read_binding(text: str) -> dict[str, Any]:
    """SPEC §8.3: the one parser of a binding's text. The `key: value` lines as nested objects by
    indentation: a scalar is its string (quotes and an ` #` comment dropped), a key with no value on its
    line is a dict of what is indented under it (empty when nothing is). List items are not read."""
    out: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, out)]
    for line in text.splitlines():
        m = _BINDING_LINE.match(line.split(" #", 1)[0].rstrip())
        if not m:
            continue
        depth = len(m.group(1).expandtabs(2))
        while stack[-1][0] >= depth:
            stack.pop()
        node: dict[str, Any] = {}
        stack[-1][1][m.group(2).strip()] = (m.group(3) or "").strip().strip("'\"") or node
        stack.append((depth, node))
    return out


def binding_str(data: dict[str, Any], *path: str) -> str | None:
    """The scalar at `path` in a `read_binding` dict (`binding_str(d, "runner", "name")`), or None when
    the key is absent, has no value or holds a block."""
    node: Any = data
    for key in path:
        node = node.get(key) if isinstance(node, dict) else None
    return node if isinstance(node, str) and node else None


def _yaml_block_scalars(text: str, block: str) -> dict[str, str]:
    """The scalars directly under a top-level `block:` of the binding, by `read_binding`."""
    node = read_binding(text).get(block)
    return {k: v for k, v in node.items() if isinstance(v, str)} if isinstance(node, dict) else {}


def bindings_dir() -> Path:
    """SPEC §8.3: this plane's bindings, `projects/` beside its code (`CCP_BINDINGS_DIR` overrides it)."""
    return Path(os.environ.get("CCP_BINDINGS_DIR") or Path(__file__).resolve().parents[1] / "projects")


MACHINE_FILE = "machine.json"


def machine_path() -> Path:
    """SPEC §8.3: the machine file, `machine.json` in the bindings directory (so `CCP_BINDINGS_DIR` moves it
    with the bindings). Its name does not match the bindings' `*.yaml` glob. Contract
    `contracts/machine.schema.json`."""
    return bindings_dir() / MACHINE_FILE


def read_machine() -> dict[str, Any]:
    """The machine file's keys; empty when it is missing, unreadable or not a JSON object."""
    try:
        data = json.loads(machine_path().read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _same_dir(a: str, b: Path) -> bool:
    try:
        return Path(a).expanduser().resolve() == b.resolve()
    except (OSError, RuntimeError):
        return False


def binding_path(root: Path) -> Path | None:
    """SPEC §8.3: the one resolver every binding reader goes through, for the queue `root`.

    1. `PROJECT_YAML` (or `PLANE_PROJECT_YAML`), when it names a file: an explicit choice;
    2. the binding in `bindings_dir()` whose `queue_root` is this queue;
    3. `QUEUE_ROOT/project.yaml`, the retired queue copy, read only when no binding names the queue
       (a queue set up before the copy was retired).
    """
    for key in ("PROJECT_YAML", "PLANE_PROJECT_YAML"):
        v = os.environ.get(key)
        if v and Path(v).expanduser().is_file():
            return Path(v).expanduser()
    d = bindings_dir()
    for b in sorted(d.glob("*.yaml")) if d.is_dir() else []:
        try:
            queue = binding_str(read_binding(b.read_text()), "queue_root")
        except OSError:
            continue
        if queue and _same_dir(queue, root):
            return b
    p = root / "project.yaml"
    return p if p.is_file() else None


def binding_for_id(project_id: str) -> Path | None:
    """SPEC §8.3: the binding of the project `project_id` (the caller checks the id is well formed): the file
    `PROJECT_YAML` (or `PLANE_PROJECT_YAML`) names, when it is a file whose `project_id` is this one (a sandbox's
    binding sits outside the bindings directory, §29.3); else `<bindings_dir()>/<project_id>.yaml` when that is a
    file; else None."""
    for key in ("PROJECT_YAML", "PLANE_PROJECT_YAML"):
        v = os.environ.get(key)
        b = Path(v).expanduser() if v else None
        if b is not None and b.is_file():
            try:
                named = binding_str(read_binding(b.read_text()), "project_id")
            except OSError:
                continue
            if named == project_id:
                return b
    b = bindings_dir() / f"{project_id}.yaml"
    return b if b.is_file() else None


def product_binding(project_id: str, roots: Any) -> Path | None:
    """SPEC §8.3, §9.2: the binding of the product `project_id` (the caller checks the id is well formed):
    the file `PROJECT_YAML` names, when it is set, ahead of `<bindings_dir()>/<project_id>.yaml` (a
    sandbox's binding sits outside the bindings directory, §29.3); either only when its `product_root` is
    one of `roots` (real paths: the checkout and its main checkout). A scratch clone or a fork that names
    a live project's id gets nothing."""
    explicit = os.environ.get("PROJECT_YAML")
    for b in ([Path(explicit).expanduser()] if explicit else []) + [bindings_dir() / f"{project_id}.yaml"]:
        if not b.is_file():
            continue
        root = binding_str(read_binding(b.read_text()), "product_root")
        if root and Path(root).expanduser().resolve() in roots:
            return b
    return None


def binding_where(root: Path) -> str:
    """How a warning names the binding of the queue `root`: its path (`binding_path`), else `the binding`."""
    p = binding_path(root)
    return str(p) if p else "the binding"


def binding_data(root: Path) -> dict[str, Any]:
    """The binding of the queue `root` (`binding_path`), parsed by `read_binding`, with one warning for each
    key it sets that the plane no longer reads (`warn_binding`); empty when there is none."""
    data = read_binding(project_yaml_text(root))
    warn_binding(data, binding_where(root))
    return data


# §8.3: what a binding holds, and what became of the rest. The runner's agent, name and worktree and the
# task-log directory are derived; the runner's limits are constants (§29.3); the lead's compaction window
# moved to the product's own settings.
BINDING_KEPT = ("project_id", "integration_branch", "product_root", "queue_root", "ci", "notes")
RUNNER_AGENT = "ccp:delivery-runner"
RUNNER_NAME = "runner"
# The runner's two limits, constants in code (§10.2, §18.2): the tasks a runner completes before its rotation is
# due, and the blocked idle attempts before the idle hook lets it idle.
RUNNER_LIMITS = {"after_tasks": 4, "idle_limit": 3}
WINDOW_KEY = "lead.auto_compact_window"
DERIVED_KEYS = {
    "runner.agent_type": f"the runner's agent is {RUNNER_AGENT}",
    "runner.name": f"the runner's name is {RUNNER_NAME}",
    "runner.worktree": "the runner's worktree is <product_root>/<worktrees.dir>/runner",
    "durable_docs_path": "the task log is docs/delivery, the plane's constant",
    "runner.rotate_after_tasks": f"a constant in code, {RUNNER_LIMITS['after_tasks']}",
    "runner.rotate_at_context_tokens": "a runner's rotation is due by its task count alone (§10.2)",
    "runner.idle_block_limit": f"a constant in code, {RUNNER_LIMITS['idle_limit']}",
}
MOVED_KEYS = {WINDOW_KEY: "the product's .claude/settings.json autoCompactWindow, which `ccp init` writes when it is absent"}


def _config() -> Any:
    """`ccp.config`, for its warning-once store; imported when used, so this module still runs as a file
    (`lib.py binding`) with the standard library alone."""
    from ccp import config  # noqa: PLC0415
    return config


def _leaves(data: dict[str, Any], prefix: str = "") -> list[tuple[str, Any]]:
    """Each dotted key of a `read_binding` dict that holds a value (a scalar, or a block with nothing in it)."""
    out: list[tuple[str, Any]] = []
    for k, v in data.items():
        out += _leaves(v, f"{prefix}{k}.") if isinstance(v, dict) and v else [(f"{prefix}{k}", v)]
    return out


def binding_findings(data: dict[str, Any]) -> list[dict[str, Any]]:
    """§8.3, §29.3: each key a `read_binding` dict sets that the plane no longer reads, as `{key, outcome, set}`:
    `removed` (ignored: any key `BINDING_KEPT` does not hold, `why` for a derived key or a runner limit) or
    `moved` (`replacement`: the lead's compaction window)."""
    out: list[dict[str, Any]] = []
    for key, given in _leaves(data):
        if key.split(".")[0] in BINDING_KEPT:
            continue
        f: dict[str, Any] = {"key": key, "set": given}
        if key in MOVED_KEYS:
            f.update(outcome="moved", replacement=MOVED_KEYS[key])
        else:
            f.update(outcome="removed", why=DERIVED_KEYS.get(key, ""))
        out.append(f)
    return out


def warn_binding(data: dict[str, Any], where: str) -> None:
    """One warning on stderr for each key `binding_findings` lists (once per `where` and process): a removed key
    is ignored, the lead's window is used by `ccp init`."""
    c = _config()
    for f in binding_findings(data):
        key = f["key"]
        if f["outcome"] == "removed":
            c._warn_once(where, f"{where}: {key} is removed and ignored" + (f": {f['why']}" if f["why"] else "")
                         + "; delete it (SPEC §29.3)")
        elif f["outcome"] == "moved":
            c._warn_once(where, f"{where}: {key} moved to {f['replacement']}; `ccp init` writes the binding's value "
                         "there while it is set: set it there and delete the key (SPEC §29.3)")


def _product_config(product_root: Path, *, strict: bool = False) -> Any:
    """The product's `ccp.config` Config (E16: the one reader of plane.json), or None when plane.json is missing
    or does not load; with `strict`, a plane.json that exists but does not load raises the load's error instead.
    The load's warnings are not printed, and are not marked as shown: the process's later loads
    (`ccp.config._WARNED`) still print each once."""
    cfg = _config()
    shown = set(cfg._WARNED)
    try:
        with redirect_stderr(io.StringIO()):
            return cfg.load(product_root)
    except Exception:  # noqa: BLE001  (no plane.json, invalid JSON, a ConfigError: the defaults, as before)
        if strict and (Path(product_root) / cfg.CONFIG_REL).is_file():
            raise
        return None
    finally:
        cfg._WARNED.clear()
        cfg._WARNED.update(shown)


def product_config(root: Path, *, strict: bool = False) -> Any:
    """The loaded plane.json of the product the binding names for the queue `root`, quietly (`_product_config`);
    None with no `product_root` or no plane.json. A plane.json that exists but does not load is None too, or with
    `strict` raises the load's error."""
    prod = binding_str(binding_data(root), "product_root")
    if not prod:
        return None
    return _product_config(Path(prod).expanduser(), strict=strict)


def project_id(root: Path, q: dict[str, Any] | None = None) -> str:
    """The project id: `PROJECT_ID` in the environment, else the question's, else the binding's, else the queue
    directory's name."""
    pid = os.environ.get("PROJECT_ID") or (q or {}).get("project_id")
    return pid or binding_str(binding_data(root), "project_id") or root.name


def product_root(root: Path) -> str:
    """The binding's `product_root` for the queue `root`, or "" when it names none."""
    return binding_str(binding_data(root), "product_root") or ""


def runner_worktree(root: Path) -> str | None:
    """§8.3, §16: the runner's worktree for the queue `root`, derived: `<product_root>/<worktrees.dir>/runner`
    (`.plane-runtime` while plane.json names no directory); with several runners each slot's is this plus
    `-<slot>`. None when the binding has no `product_root`."""
    product_root = binding_str(binding_data(root), "product_root")
    if not product_root:
        return None
    base = Path(product_root).expanduser()
    cfg = _product_config(base)
    wdir = ((cfg.worktrees or {}).get("dir") if cfg is not None else None) or _config().WORKTREES_DIR
    return os.path.normpath(base / str(wdir) / RUNNER_NAME)


def project_yaml_text(root: Path) -> str:
    """The binding's text for the queue `root` (`binding_path`), or "" when there is none."""
    p = binding_path(root)
    if p is None:
        return ""
    try:
        return p.read_text()
    except OSError:
        return ""


def main(argv: list[str]) -> int:
    """`lib.py binding <file>`: the top-level scalars of a binding file (`read_binding`) as one JSON
    object, for the shell that reads a binding (SPEC §8.3: no second parser). A block is not printed."""
    if len(argv) != 2 or argv[0] != "binding":
        print("usage: lib.py binding <binding file>", file=sys.stderr)
        return 2
    try:
        text = Path(argv[1]).read_text()
    except OSError as e:
        print(f"lib.py: cannot read {argv[1]}: {e.strerror or e}", file=sys.stderr)
        return 1
    print(json.dumps({k: v for k, v in read_binding(text).items() if isinstance(v, str)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
