"""Notifying the operator (SPEC §3.6, §17.10): the plane owns the trigger, the content and the record;
the lead dispatches, or in a product with a director (§2.7) the director; the channel is the product's `notify`
block.

The plane names five triggers on which the operator must hear: a `blocker` (a wait only the operator
clears: `reauth`, `operator_step`; or a claim refused by a failed auth probe, reason `reauth`, §30.1), a
`decision` (a wait on `operator_decision`: a gate taken to the operator, a spec question answered
`needs_operator`), `review_point_done` (a close that leaves its review point with no open task),
`allowance_checkpoint` (a claim refused at the weekly checkpoint, or with the account's usage unread
for an hour, reason `usage unread`, §25.3) and `upgrade` (a release brought `adopt` steps the product
has not taken, §29.3). A notice the lead sends on its own judgment is trigger `other`.

When a trigger fires (`fire`), `ccp` writes a `notify` `pending` event to the ledger and prints the
rendered notice on stderr with the channel to use. plane.json `notify.command` is the unattended
channel: a shell command run, with an empty stdin, in the checkout the call came from (as reconcile
hooks are; for a gate or a spec question, the binding's product root), given the trigger and ids only
in its environment (`CCP_NOTIFY_TRIGGER`, `CCP_PROJECT_ID`, `CCP_TASK_ID`, `CCP_NOTIFY_ID`,
`CCP_NOTIFY_REASON`, and all of them as one line, `CCP_NOTIFY_LINE`); `ccp` records its send as a
`notify` `sent` event, `via: command`, `ok` false when it failed or timed out. Sending is best effort:
a failure is a warning on the step, never a refusal, and the step itself has already happened.
`notify.lead` (`{tool, to}`) declares that the lead sends with that tool from its own session: it
renders the notice (`render`), sends it and records it (`record_sent`, `via: lead`). With neither,
the lead's session is the route. In a product with a director, the director sends and records its sends
`via: director`, as the actor `director`, and the lead sends only while the director's session is not running.
`pending` lists every fired notice no successful `sent` matches, whichever seat recorded it.

`upgrade` is recorded, never sent: `record_upgrade`, which `scripts/run-checkout.sh update` runs in each
bound product after its checks, writes the `pending` event (the release's commit as its id, the steps
as its reason) and runs no command; the lead dispatches it like any other pending notice.

`ccp notify fire` fires a test notice as a step would (`fire`), in a sandbox only (§29.3): firing a
made-up notice in a real product would reach the operator. It needs `--task` or `--id`, as every step
that fires one gives.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from ccp import lib
from ccp.config import NOTIFY_DEFAULTS, Config

TRIGGERS = ("blocker", "decision", "review_point_done", "allowance_checkpoint", "upgrade")
# §29.3: recorded by a release for the lead to dispatch; `ccp` never runs the command channel for it
RECORD_ONLY = ("upgrade",)
# `other`: a notice the lead sends on its own judgment; never fired by the plane
RENDER_TRIGGERS = TRIGGERS + ("other",)
VIAS = ("command", "lead", "director")
# §3.6: the waits that are the operator's to clear; every other wait is the lead's or the plane's
BLOCKER_WAITS = ("reauth", "operator_step")
DECISION_WAITS = ("operator_decision",)
NOTE_MAX = 4000  # §8.4: the `--note` limit


def trigger_for_wait(reason: str) -> str | None:
    """The trigger a wait set with this reason fires, or None for a wait the operator is not told of."""
    if reason in DECISION_WAITS:
        return "decision"
    if reason in BLOCKER_WAITS:
        return "blocker"
    return None


def channel(cfg: Config) -> str | None:
    """The product's notify command, or None when it names none."""
    return (cfg.notify or {}).get("command") or None


def lead_channel(cfg: Config) -> dict[str, str] | None:
    """The product's `notify.lead` (`{tool, to}`), or None when it declares no tool for the lead."""
    return (cfg.notify or {}).get("lead") or None


def channel_text(cfg: Config) -> str:
    """The channel to use, in one phrase: the lead's tool, else the command, else the lead's session."""
    if lead := lead_channel(cfg):
        return f"the lead sends it with {lead['tool']} to {lead['to']}"
    if channel(cfg):
        return "the product's notify command"
    return "the lead's session"


def line(trigger: str, project_id: str, task_id: str = "", ident: str = "", reason: str = "") -> str:
    """The one line a command may pass on as it is: the trigger, then each id that is set."""
    parts = [trigger, f"project={project_id}"]
    parts += [f"{k}={v}" for k, v in (("task", task_id), ("id", ident), ("reason", reason)) if v]
    return " ".join(parts)


def _one_line(name: str, value: str) -> str:
    if "\n" in value or "\r" in value:
        raise ValueError(f"{name} must be one line")
    if len(value) > NOTE_MAX:
        raise ValueError(f"{name} is {len(value)} characters; the limit is {NOTE_MAX}")
    return value


def render(project_id: str, trigger: str, task_id: str = "", ident: str = "", reason: str = "") -> dict[str, Any]:
    """The notice: a subject, `[<project>] <trigger>: <task or id>`, and a body of one `key: value`
    line each for project, trigger, task, id and reason, those given; and those fields. Ids and a
    short reason only: never a brief, a question's text or file content."""
    if trigger not in RENDER_TRIGGERS:
        raise ValueError(f"unknown notify trigger {trigger!r}")
    fields = {k: _one_line(k, str(v).strip()) for k, v in (("project", project_id), ("trigger", trigger),
                                                            ("task", task_id or ""), ("id", ident or ""),
                                                            ("reason", reason or "")) if str(v or "").strip()}
    head = fields.get("task") or fields.get("id")
    subject = f"[{project_id}] {trigger}" + (f": {head}" if head else "")
    return {"subject": subject, "body": "\n".join(f"{k}: {v}" for k, v in fields.items()), **fields}


def record_command(trigger: str, task_id: str = "", ident: str = "", via: str = "lead") -> str:
    """The `ccp notify sent` call that records a seat's send of this notice: the lead's (`via` lead), or the
    director's (`via` director), run as the actor `director`."""
    return " ".join([*([f"ACTOR={lib.DIRECTOR}"] if via == "director" else []), "ccp notify sent",
                     *([trigger] if trigger else []), *([f"--task {task_id}"] if task_id else []),
                     *([f"--id {ident}"] if ident else []), f"--via {via}"])


def via_refusal(via: str, by: str, has_director: bool) -> str | None:
    """§3.6, §2.7: why a send recorded over `via` by the actor `by` is refused, in a product that has a director or
    not; None when it is not. `--via director` is the director's alone, and only where there is one; the director
    records no other `via`."""
    if via == "director" and by != lib.DIRECTOR:
        return (f"--via director is recorded only as the actor {lib.DIRECTOR} (ACTOR={lib.DIRECTOR}); this is "
                f"{by}: record your send with --via lead (SPEC §3.6)")
    if by == lib.DIRECTOR and via != "director":
        return f"run as {lib.DIRECTOR}, `ccp notify sent` records only --via director, not --via {via} (SPEC §3.6)"
    if via == "director" and not has_director:
        return ("--via director needs a director, and this product has none (no `director` block in plane.json, "
                "SPEC §2.7): the lead sends and records --via lead")
    return None


def send(cfg: Config, trigger: str, task_id: str = "", ident: str = "", reason: str = "") -> dict[str, Any] | None:
    """Run the channel command for one trigger. None when the product names no command (nothing runs);
    else `{trigger, exit}`, with `warning` when the command failed or timed out. Never raises on the
    command's account: the step that fired the trigger has happened either way."""
    if trigger not in TRIGGERS or trigger in RECORD_ONLY:
        raise ValueError(f"notify trigger {trigger!r} is not sent by a command")
    cmd = channel(cfg)
    if not cmd:
        return None
    from ccp import wt  # noqa: PLC0415  (wt imports the queue; notify stays light for its callers)
    env = {"CCP_NOTIFY_TRIGGER": trigger, "CCP_PROJECT_ID": cfg.project_id, "CCP_TASK_ID": task_id or "",
           "CCP_NOTIFY_ID": ident or "", "CCP_NOTIFY_REASON": reason or "",
           "CCP_NOTIFY_LINE": line(trigger, cfg.project_id, task_id, ident, reason)}
    timeout = int(NOTIFY_DEFAULTS["timeout_seconds"])
    try:
        # an empty stdin: a channel that reads a body (`mail`) must not wait on ccp's own
        code, _ = wt.run_cmd(cmd, cfg.root, timeout, env, no_stdin=True)
    except OSError as exc:
        return {"trigger": trigger, "exit": None, "warning": f"notify: the {trigger} command could not start ({exc})"}
    out: dict[str, Any] = {"trigger": trigger, "exit": code}
    if code == 124:
        out["warning"] = f"notify: the {trigger} command timed out after {timeout} s; raise it in the lead's session"
    elif code != 0:
        out["warning"] = f"notify: the {trigger} command exited {code}; raise it in the lead's session"
    return out


def _emit(q: Path, cfg: Config, op: str, task_id: str, payload: dict[str, Any], who: str | None) -> dict[str, Any]:
    from ccp import queue  # noqa: PLC0415  (the queue loads the ledger library)
    return queue.emit(q, cfg, task_id, "notify", op, payload, who)


def record_pending(q: Path, cfg: Config, trigger: str, task_id: str = "", ident: str = "", reason: str = "",
                   who: str | None = None) -> dict[str, Any]:
    """The `notify` `pending` event: a trigger fired."""
    return _emit(q, cfg, "pending", task_id, {"trigger": trigger, "project": cfg.project_id, "task": task_id or "",
                                              "id": ident or "", "reason": reason or ""}, who)


def record_sent(q: Path, cfg: Config, trigger: str, task_id: str = "", ident: str = "", *, via: str, ok: bool = True,
                note: str = "", who: str | None = None) -> dict[str, Any]:
    """The `notify` `sent` event: a notice sent over `via`, by the seat that ran it (`by`), `ok` false
    for a command that failed or timed out. A notice on a seat's own judgment (`other`) carries a
    one-line note; every other field is an id. A `via` the seat may not record (`via_refusal`) is refused."""
    from ccp import queue  # noqa: PLC0415
    if trigger not in RENDER_TRIGGERS:
        raise ValueError(f"unknown notify trigger {trigger!r}")
    if via not in VIAS:
        raise ValueError(f"--via must be one of {', '.join(VIAS)}")
    note = _one_line("--note", (note or "").strip())
    if trigger == "other" and not note:
        raise ValueError("a notice on the lead's own judgment (other) needs --note: ids and a short reason, one line")
    task_id, ident = _one_line("--task", (task_id or "").strip()), _one_line("--id", (ident or "").strip())
    by = who or queue.actor_for("notify", "sent", lib.LEAD)
    if refusal := via_refusal(via, by, cfg.director is not None):
        raise ValueError(refusal)
    payload = {"trigger": trigger, "project": cfg.project_id, "task": task_id, "id": ident, "via": via, "by": by,
               "ok": bool(ok), **({"note": note} if note else {})}
    return _emit(q, cfg, "sent", task_id, payload, by)


def fire(cfg: Config, q: Path, trigger: str, task_id: str = "", ident: str = "", reason: str = "",
         who: str | None = None) -> tuple[dict[str, Any] | None, list[str]]:
    """A trigger fired: record it `pending`, run the command channel if the product names one (and
    record its send), and print the rendered notice on stderr with the channel to use. Returns the
    command's result (None when none ran) and the step's warnings. Never raises on the notice's
    account: the step that fired it has happened either way."""
    if trigger not in TRIGGERS or trigger in RECORD_ONLY:
        raise ValueError(f"notify trigger {trigger!r} is not fired by a step")
    from ccp import queue  # noqa: PLC0415
    who = who or queue.actor()  # the seat whose step fired it ran the command too
    warns: list[str] = []
    try:
        record_pending(q, cfg, trigger, task_id, ident, reason, who)
    except Exception as exc:  # noqa: BLE001  (the step happened; only the record is lost)
        warns.append(f"notify: could not record the {trigger} notice ({exc}); raise it in the lead's session")
    sent = send(cfg, trigger, task_id, ident, reason)
    if sent is not None:
        warns += warnings(sent)
        try:
            record_sent(q, cfg, trigger, task_id, ident, via="command", ok=sent.get("exit") == 0, who=who)
        except Exception as exc:  # noqa: BLE001
            warns.append(f"notify: could not record the {trigger} command's send ({exc})")
    done = sent is not None and sent.get("exit") == 0
    try:
        n = render(cfg.project_id, trigger, task_id, ident, reason)
        how = "sent by the product's notify command" if done else channel_text(cfg)
        out = [f"operator notice (SPEC §3.6), channel: {how}", f"  subject: {n['subject']}",
               *(f"  {x}" for x in n["body"].splitlines())]
        if not done:
            out.append(f"  once sent, record it: {record_command(trigger, task_id, ident)}")
        print("\n".join(out), file=sys.stderr)
    except ValueError:
        pass  # an id that is not one line cannot be rendered; the record holds it
    return sent, warns


def pending(cfg: Config, q: Path) -> list[dict[str, Any]]:
    """Every notice fired and not yet sent: one per trigger, task and id, however often it fired,
    until a later `sent` event for the same trigger, task and id with `ok` true. Ledger order."""
    from ccp import queue  # noqa: PLC0415
    open_: dict[tuple[str, str, str], dict[str, Any]] = {}
    for ev in queue.lib.load_events(queue.events_path(q)):
        p = ev.get("payload")
        if ev.get("type") != "notify" or not isinstance(p, dict):
            continue
        key = (str(p.get("trigger") or ""), str(p.get("task") or ""), str(p.get("id") or ""))
        if ev.get("op") == "sent" and p.get("ok") is True:
            open_.pop(key, None)
        elif ev.get("op") == "pending":
            if key in open_:
                open_[key]["fired"] += 1
                continue
            open_[key] = {"trigger": key[0], "project": str(p.get("project") or ev.get("project_id") or ""),
                          "task": key[1], "id": key[2], "reason": str(p.get("reason") or ""),
                          "at": ev.get("at"), "fired": 1}
    out = []
    for n in open_.values():
        try:
            r = render(n["project"] or cfg.project_id, n["trigger"], n["task"], n["id"], n["reason"])
        except ValueError:
            r = {"subject": "", "body": ""}
        out.append({**n, "subject": r["subject"], "body": r["body"],
                    "record": record_command(n["trigger"], n["task"], n["id"])})
    return out


TAIL_CAP = 2400  # the pending-notices section's body, in characters
TAIL_REASON = 500  # one notice's reason, in characters
TAIL_WARNING = 600  # the allowance warning, in characters


def orientation_tail(rows: list[dict[str, Any]], warning: str, open_follow_ups: int = 0,
                     sessions: dict[str, str] | None = None) -> str:
    """What the SessionStart hook appends after the orientation (SPEC §9.3), on plain values: in a product with a
    director, the line naming the lead's and the director's sessions (`sessions`, `director.session_names`; None
    without a director) and asking the session to confirm its role with the operator before it acts as either;
    the "Pending notices" section for `rows` (`pending`'s rows: a heading, one line per notice, its reason cut
    at TAIL_REASON, the body held to TAIL_CAP with a "more" line for the rest; with a director, the notices are the
    director's to send, the lead's only while the director's session is not running, and each call shown is the
    director's, §3.6), then the `warning`
    `ccp allowance status` gives (cut at TAIL_WARNING), then, when `open_follow_ups` is above zero, the one
    line with that count and the command that lists them (ADR-0044 D4; not a notice). Empty when there is none
    of these."""
    out = ""
    if sessions:
        out = (f"\n\nThis product has a director (plane SPEC §2.7): the lead's session is `{sessions['lead']}`, the "
               f"director's `{sessions['director']}`. Confirm your role with the operator before you act as either.\n")
    if rows:
        who = ("The director sends each over the product's channel and records it with the `ccp notify sent` call "
               "shown; the lead sends only while the director's session is not running, and records its send with "
               "`--via lead`; " if sessions else
               "The lead sends each over the product's channel and records it with the `ccp notify sent` call shown; ")
        out += (f"\n\n## Pending notices\n\nFired and not yet sent (plane SPEC §3.6). {who}`ccp notify pending` "
                "lists them in full.\n")
        lines = []
        for r in rows:
            reason = str(r.get("reason") or "")
            reason = (f" — {reason[:TAIL_REASON]}…" if len(reason) > TAIL_REASON
                      else (f" — {reason}" if reason else ""))
            call = (record_command(str(r.get("trigger") or ""), str(r.get("task") or ""), str(r.get("id") or ""),
                                   "director") if sessions else r.get("record", ""))
            lines.append(f"- {r.get('subject') or r.get('trigger')}{reason}. Record: `{call}`")
        body = ""
        for i, ln in enumerate(lines):
            if len(body) + len(ln) + 1 > TAIL_CAP:
                body += f"- … {len(lines) - i} more: `ccp notify pending`\n"
                break
            body += ln + "\n"
        out += body
    warning = str(warning or "")[:TAIL_WARNING]
    if warning:
        out += f"\n\n## Warning\n\n{warning}\n"
    if open_follow_ups > 0:
        noun = "follow-up" if open_follow_ups == 1 else "follow-ups"
        out += f"\n\n{open_follow_ups} {noun} open: `ccp tasks follow-ups --open`\n"
    return out


def upgrade_reason(steps: list[dict[str, Any]]) -> str:
    """The `upgrade` notice's reason: `<task>: <adopt step>` for each step, `; ` between them, one line
    within NOTE_MAX; the steps that do not fit are counted and left to `ccp upgrade status`."""
    parts = [" ".join(f"{s['task']}: {s['adopt']}".split()) for s in steps]
    kept: list[str] = []
    for i, part in enumerate(parts):
        rest = len(parts) - i - 1
        tail = len(f"; +{rest} more: ccp upgrade status") if rest else 0
        if len("; ".join([*kept, part])) + tail > NOTE_MAX:
            break
        kept.append(part)
    dropped = len(parts) - len(kept)
    more = [f"+{dropped} more: ccp upgrade status"] if dropped else []
    return "; ".join([*kept, *more])


def record_upgrade(cfg: Config, q: Path, since: str | None) -> dict[str, Any]:
    """§29.3: the `upgrade` notice of a release: the `adopt` steps of the plane tasks merged since
    `since` (`ccp upgrade notes`) that this product has not taken (`ccp upgrade status`), recorded
    `pending` with the release's commit as its id and the steps as its reason. None to adopt records
    nothing. No command runs: the lead dispatches it."""
    from ccp import queue, upgrade  # noqa: PLC0415
    notes = upgrade.notes(cfg, argparse.Namespace(since=since))
    brought = {str(t["task"]) for t in notes["tasks"]}
    steps = [{"task": s["task"], "adopt": s["adopt"], "check": s["check"]}
             for s in upgrade.status(cfg, None)["steps"] if s["task"] in brought]
    release = str(notes.get("head") or "")
    out: dict[str, Any] = {"ok": True, "release": release, "since": notes["since"], "steps": steps,
                           "recorded": False}
    if steps:
        reason = upgrade_reason(steps)
        record_pending(q, cfg, "upgrade", "", release, reason, queue.actor("plane-session"))
        out.update(recorded=True, notice=render(cfg.project_id, "upgrade", "", release, reason))
    return out


def review_point_done(cfg: Config, rp: str) -> bool:
    """Whether the task log's tasks that carry review point `rp` are all closed (done or dropped), one
    of them at least done: the close that makes this so fires `review_point_done`."""
    from ccp import tasklog  # noqa: PLC0415
    if not rp:
        return False
    statuses = [tasklog.canonical_status(t.get("status")) for t in tasklog.load(cfg)
                if str(t.get("review_point") or "") == rp]
    return "done" in statuses and all(s in ("done", "dropped") for s in statuses)


def warnings(sent: dict[str, Any] | None) -> list[str]:
    """The warning a send left, as a list to add to a command's own."""
    return [sent["warning"]] if sent and sent.get("warning") else []


# ------------------------------------------------------------------ `ccp notify`

def _task(cfg: Config, task: str | None) -> str:
    """A `--task` as the task log names it: a full id or its NNNN, resolved as `ccp tasks` does; one
    that matches no task is refused (exit 2). Empty when none is given."""
    from ccp import queue  # noqa: PLC0415
    return str(queue.task_meta(cfg, task.strip())["task_id"]) if task and task.strip() else ""


def toolkit(cfg: Config, a: argparse.Namespace) -> dict[str, Any]:
    """`ccp notify sent` and `ccp notify pending` (JSON out; QUEUE_ROOT)."""
    from ccp import queue  # noqa: PLC0415
    q = queue.root()
    if a.cmd == "pending":
        rows = pending(cfg, q)
        return {"ok": True, "channel": channel_text(cfg), "count": len(rows), "pending": rows}
    if a.cmd == "upgrade":
        return record_upgrade(cfg, q, a.since)
    try:
        ev = record_sent(q, cfg, a.trigger, _task(cfg, a.task), a.id or "", via=a.via, ok=True, note=a.note or "")
    except ValueError as exc:
        raise queue.QueueError(str(exc), 2) from exc
    return {"ok": True, "recorded": ev.get("payload", ev)}


def cmd_render(cfg: Config, a: argparse.Namespace) -> int:
    """`ccp notify render`: the subject and the body, or both and their fields as JSON; nothing else."""
    from ccp.queue import QueueError  # noqa: PLC0415
    try:
        n = render(cfg.project_id, a.trigger, _task(cfg, a.task), a.id or "", a.reason or "")
    except (ValueError, QueueError) as exc:
        print(f"ccp notify render: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(n, indent=2, ensure_ascii=False) if a.json else f"{n['subject']}\n\n{n['body']}")
    return 0


def cmd_fire(cfg: Config, a: argparse.Namespace) -> int:
    """`ccp notify fire`: a test notice, fired as a step fires one (`fire`), in a sandbox only (§3.6, §29.3).
    Refused (exit 2) outside a sandbox, for `upgrade` (`ccp notify upgrade` records it), without `--task` or
    `--id` (every step that fires one gives a task or an id), and for an id or reason that is not one line."""
    from ccp import queue, sandbox  # noqa: PLC0415
    if sandbox.sandbox_of(cfg.root) is None:
        print(f"ccp notify fire: {cfg.root} is not in a sandbox: a test notice fires only in one (SPEC §29.3), "
              "since in a real product it would reach the operator", file=sys.stderr)
        return 2
    if a.trigger in RECORD_ONLY:
        print(f"ccp notify fire: {a.trigger} is recorded by `ccp notify {a.trigger}`, not fired", file=sys.stderr)
        return 2
    if not (a.task or "").strip() and not (a.id or "").strip():
        print("ccp notify fire: give --task or --id: a notice names the task, gate or question it is about, "
              "as every step that fires one does (SPEC §3.6)", file=sys.stderr)
        return 2
    try:
        q = queue.root()
        task = _task(cfg, a.task)
        ident, reason = (_one_line(k, (v or "").strip()) for k, v in (("--id", a.id), ("--reason", a.reason)))
    except (ValueError, queue.QueueError) as exc:
        print(f"ccp notify fire: {exc}", file=sys.stderr)
        return 2
    sent, warns = fire(cfg, q, a.trigger, task, ident, reason)
    for w in warns:
        print(f"warning: {w}", file=sys.stderr)
    print(json.dumps({"ok": True, "trigger": a.trigger, "task": task, "id": ident, "sent": sent}, indent=2))
    return 0


def add_parser(sub: Any, toolkit_wrap: Any) -> None:
    """The `ccp notify` subcommands (SPEC §3.6)."""
    nt = sub.add_parser("notify", help="the operator's notices: render one, record a send, list the pending, fire a test one "
                                       "(SPEC §3.6)").add_subparsers(dest="cmd", required=True)
    p = nt.add_parser("render", help="the notice to send for a trigger: a subject and a body of ids, nothing else")
    p.add_argument("trigger", choices=RENDER_TRIGGERS)
    p.add_argument("--task", help="the task: its id or NNNN (a task the log does not have is refused)")
    p.add_argument("--id", help="the gate, question or review point")
    p.add_argument("--reason", help="one line: the wait's reason, or a short reason for `other`")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_render)
    p = nt.add_parser("sent", help="record a notice sent: the trigger, its ids, the channel and the seat (needs "
                                   "QUEUE_ROOT)")
    p.add_argument("trigger", choices=RENDER_TRIGGERS)
    p.add_argument("--task", help="the task: its id or NNNN (a task the log does not have is refused)")
    p.add_argument("--id", help="the gate, question or review point, as `ccp notify pending` lists it")
    p.add_argument("--via", required=True, choices=VIAS)
    p.add_argument("--note", help="one line: ids and a short reason, no content (required for `other`)")
    p.set_defaults(fn=toolkit_wrap(toolkit))
    p = nt.add_parser("fire", help="fire a test notice as a step would: the pending record, the notify command, "
                                   "the rendered notice; in a sandbox only (SPEC §29.3)")
    p.add_argument("trigger", choices=TRIGGERS)
    p.add_argument("--task", help="the task: its id or NNNN (a task the log does not have is refused)")
    p.add_argument("--id", help="the gate, question or review point")
    p.add_argument("--reason", help="one line: the wait's reason")
    p.set_defaults(fn=cmd_fire)
    p = nt.add_parser("pending", help="every notice fired and not yet sent (needs QUEUE_ROOT)")
    p.set_defaults(fn=toolkit_wrap(toolkit))
    p = nt.add_parser("upgrade", help="record this product's upgrade notice for a release: the adopt steps of "
                                      "the plane tasks merged since a commit it has not taken, or nothing when "
                                      "none (SPEC §29.3; needs QUEUE_ROOT)")
    p.add_argument("--since", metavar="COMMIT", help="the plane checkout before the release (default: its "
                                                    "previous release)")
    p.set_defaults(fn=toolkit_wrap(toolkit))
