"""Spec questions (SPEC §17): the runner raises them, the team lead answers them.

Called through scripts/spec-maintainer-ask.sh (raise, process, blocked). The lead (the design seat)
is the spec maintainer: the runner messages it, the lead rules in its own session and writes the
answer file, and `process` applies the answer. Runtime files only (QUEUE_ROOT/questions/).
Never writes project.yaml, product code or secrets; never sends messages itself: it prints the
exact actions the calling seat performs.
"""

from __future__ import annotations

import argparse

import json

import os

import secrets

import subprocess

import sys

from datetime import datetime, timezone

from pathlib import Path

from typing import Any

HERE = Path(__file__).resolve().parent

sys.path.insert(0, str(HERE.parents[1]))  # the plane root: `ccp` is the package the ledger library lives in

from ccp import director, refs  # noqa: E402  (the id shapes, §7; the director seat, §2.7)
from ccp.queue import QueueError, actor_env  # noqa: E402
from ccp.lib import (  # noqa: E402
    ACTORS,
    ANSWER_CLEARS,
    ESCALATING_VERDICTS,
    RUNNER,
    VERIFIER,
    append_event,
    apply_event,
    die,
    escalated_to,
    events_path,
    fmt_dt,
    fold_question,
    load_events,
    looks_like_secret,
    new_task_state,
    product_config,
    product_root,
    project_id,
    read_json,
    wait_writer_cmd,
    write_json,
)
from ccp.schema import schema_errors  # noqa: E402  (the plane's one schema checker)

RAISERS = (RUNNER, VERIFIER)

CONTRACTS = HERE.parents[1] / "contracts"


def contract(name: str) -> dict[str, Any]:
    """A contract in the plane's contracts/ (`question`, `question_answer`), read as JSON."""
    return json.loads((CONTRACTS / f"{name}.schema.json").read_text())


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def root_dir() -> Path:
    """The live queue: QUEUE_ROOT when set; else, as `ccp` finds it (SPEC §9.2), the queue the plane's own
    `bin/ccp --root <dir> where` prints for this product (the dir: CLAUDE_PROJECT_DIR, else the working
    directory). With neither, it dies naming `ccp init` and QUEUE_ROOT."""
    raw = os.environ.get("QUEUE_ROOT") or where_queue_root()
    if not raw:
        die("set QUEUE_ROOT to the live queue dir outside product git; no binding names this product: "
            "run `ccp init`, or set QUEUE_ROOT", 2)
    return Path(raw).expanduser().resolve()


def where_queue_root() -> str | None:
    """SPEC §9.2: the queue `ccp where` prints for the product at CLAUDE_PROJECT_DIR (else the working
    directory), from the plane's own `bin/ccp`; None when it names none or does not answer."""
    where = [sys.executable, str(HERE.parents[1] / "bin" / "ccp"),
             "--root", os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd(), "where"]
    try:
        r = subprocess.run(where, capture_output=True, text=True, timeout=30)
        q = json.loads(r.stdout).get("queue_root") if r.returncode == 0 else None
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return None
    return q if isinstance(q, str) and q else None


def unlimited(given: str | None = None) -> str | None:
    """`queue.actor_env`: `given`, else $ACTOR; either naming an actor ccp limits (the director, §2.7) is this
    script's refusal (exit 2), before anything is written."""
    try:
        return actor_env(given)
    except QueueError as e:
        die(str(e), e.code)
        raise  # not reached: die exits


def env_raiser() -> str | None:
    """$ACTOR only counts when it names a raising seat (an ambient ACTOR that names no raising seat must not leak in);
    an actor ccp limits is refused (`unlimited`)."""
    a = unlimited()
    return a if a in RAISERS else None


def emit(root: Path, pid: str, task_id: str, actor: str, typ: str, op: str, payload: dict[str, Any]) -> dict[str, Any]:
    return append_event(
        root,
        {
            "at": fmt_dt(now_utc()),
            "project_id": pid,
            "task_id": task_id or "",
            "actor": actor if actor in ACTORS else "system",
            "type": typ,
            "op": op,
            "payload": payload,
        },
    )


def qdir(root: Path) -> Path:
    return root / "questions"


def qpath(root: Path, qid: str) -> Path:
    return qdir(root) / f"{qid}.json"


def apath(root: Path, qid: str) -> Path:
    return qdir(root) / f"{qid}.answer.json"


def load_question(root: Path, ref: str) -> tuple[Path, dict[str, Any]]:
    p = Path(ref)
    if not p.is_file():
        p = qpath(root, ref)
    if not p.is_file():
        die(f"question not found: {ref}", 2)
    data = read_json(p)
    if not isinstance(data, dict):
        die(f"invalid question file {p}", 2)
    return p, data


def save_question(path: Path, q: dict[str, Any]) -> None:
    q["updated_at"] = fmt_dt(now_utc())
    if looks_like_secret(json.dumps(q)):
        die("refusing secret-like value in question file")
    write_json(path, q)


def validate_question(q: dict[str, Any]) -> list[str]:
    """§17.3: where a question `raise` has built breaks contracts/question.schema.json, plus what the contract
    cannot say: that it is a spec question, whatever its id (the contract's spec-question clause, which it asks only
    of an `sm-` id), and that nothing in it looks like a secret."""
    schema = contract("question")
    errs = schema_errors(q, schema, "question")
    spec = next(c["then"] for c in schema.get("allOf", []) if "question_id" in c.get("if", {}).get("properties", {}))
    errs += [e for e in schema_errors(q, spec, "question") if e not in errs]
    if looks_like_secret(json.dumps(q)):
        errs.append("question: a value looks like a secret; leave secrets, keys and .env contents out")
    return errs


def validate_answer(a: Any, qid: str, *, recorded: bool = False) -> list[str]:
    """§17.5: where an answer file breaks its contract, each message naming its field (`answer.<key>`, or `answer`
    for a missing key or a secret) and the form it expects. A new answer is held to
    contracts/question_answer.schema.json, plus what the contract cannot say: it answers question `qid`, its
    reasoning (and a resolved ruling, a needs_operator question for the operator, a needs_director question for the
    director) is more than blanks, and nothing
    in it looks like a secret. A `recorded` answer (the ledger holds it, `answer_recorded`) is held only to what
    `process` reads to act on it, so an answer file already in a queue reads as it did when it was recorded."""
    schema = contract("question_answer")
    if recorded:
        if not isinstance(a, dict):
            return ["answer: is not a JSON object"]
        verdicts = schema["properties"]["verdict"]["enum"]
        errs = [] if a.get("verdict") in verdicts else \
            [f"answer.verdict: {json.dumps(a.get('verdict'))[:60]} is not one of {', '.join(verdicts)}"]
        return _question_id_errors(a, qid) + errs
    errs = schema_errors(a, schema, "answer")
    if not isinstance(a, dict):
        return errs
    errs += [e for e in _question_id_errors(a, qid) if e not in errs]
    blank = [("reasoning", True), ("ruling", a.get("verdict") == "resolved"),
             ("question_for_operator", a.get("verdict") == "needs_operator"),
             ("question_for_director", a.get("verdict") == "needs_director")]
    for key, asked in blank:
        v = a.get(key)
        if asked and isinstance(v, str) and v and not v.strip():
            errs.append(f"answer.{key}: is only blanks; needs text")
    if looks_like_secret(json.dumps(a)):
        errs.append("answer: a value looks like a secret; leave secrets, keys and .env contents out")
    return errs


def _question_id_errors(a: dict[str, Any], qid: str) -> list[str]:
    v = a.get("question_id")
    if "question_id" not in a:
        return ["answer: missing question_id"]
    return [] if v == qid else [f"answer.question_id: {json.dumps(v)[:60]} is not this question's id, {qid}"]


def answer_recorded(events: list[dict[str, Any]], qid: str, verdict: Any) -> bool:
    """§17.5: the ledger holds `question` `answered` for question `qid` at `verdict`: that answer is recorded."""
    return any(e.get("type") == "question" and e.get("op") == "answered"
               and (e.get("payload") or {}).get("question_id") == qid
               and (e.get("payload") or {}).get("verdict") == verdict for e in events)


def director_refusals(root: Path, q: dict[str, Any], qid: str, ans: dict[str, Any],
                      events: list[dict[str, Any]]) -> tuple[list[str], int]:
    """§17.5, D6a: where a new answer asks for a director the product lacks or one the grant does not cover, as
    (the messages, the exit code): `needs_director` needs a `director` block in plane.json (exit 2); an answer by
    `director_via_maintainer` needs a question forwarded to the director (`escalated_to: director`, exit 2, as
    `gate decide --by director` needs a `waiting_director` gate), `director.spec_answers` on the integration tip
    (exit 2, naming the key; exit 3 when the tip cannot be read) and an `answer.grant` equal to the tip's `director.grant` (exit 2). An answer the
    ledger records is read as it was: `needs_director` once `answered` holds it, a director's once
    `resolved_by_director` does."""
    try:
        if ans.get("verdict") == "needs_director" and not answer_recorded(events, qid, "needs_director") \
                and not director.has_director(root):
            return ["answer.verdict: needs_director needs a director: plane.json holds no `director` block "
                    "(SPEC §2.7); rewrite the answer as needs_operator"], 2
        if ans.get("answered_by") == "director_via_maintainer" and not any(
                e.get("type") == "question" and e.get("op") == "resolved_by_director"
                and (e.get("payload") or {}).get("question_id") == qid for e in events):
            if escalated_to(q) != "director":  # the director has the question only after `needs_director`
                return [f"answer.answered_by: {ans.get('answered_by')} is not taken: the question is not forwarded to "
                        "the director (needs_director); answer it as its status says"], 2
            grant = director.grant_for(root, "spec_answers")
            if ans.get("grant") != grant:  # the ledger records the grant the tip holds, not free text
                return [f"answer.grant: {ans.get('grant')!r} is not the grant director.grant holds at the integration "
                        "tip (SPEC §3.7); write it as plane.json gives it"], 2
    except QueueError as e:
        return [f"answer.answered_by: {e}" if ans.get("verdict") != "needs_director" else f"answer.verdict: {e}"], e.code
    return [], 0


def accepts(q: dict[str, Any], verdict: Any) -> bool:
    """§17.5: whether `process` acts on an answer at `verdict` for question `q`: any answer to an open question; to an
    escalated one, any but the verdict that escalated it (an escalated question is not sent back, so a question
    escalated to the operator takes no `needs_director` either)."""
    if q.get("status") == "open":
        return True
    if q.get("status") != "escalated":
        return False
    refused = ("needs_director",) if escalated_to(q) == "director" else tuple(ESCALATING_VERDICTS)
    return verdict not in refused


def fold_tasks(root: Path) -> dict[str, dict[str, Any]]:
    tasks: dict[str, dict[str, Any]] = {}
    seats: dict[str, dict[str, Any]] = {}
    auth: dict[str, Any] = {}
    for ev in load_events(events_path(root)):
        apply_event(tasks, seats, auth, ev, {"questions": {}, "lock": None})
    tdir = root / "tasks"
    if tdir.is_dir():
        for p in tdir.glob("*.json"):
            try:
                t = read_json(p)
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(t, dict):
                st = tasks.setdefault(t.get("task_id") or p.stem, new_task_state(t.get("task_id") or p.stem))
                if st.get("waiting_on") is None and t.get("waiting_on"):
                    st["waiting_on"] = t.get("waiting_on")
    return tasks


def waiting_for(root: Path, q: dict[str, Any], reasons: tuple[str, ...]) -> list[str]:
    tasks = fold_tasks(root)
    out = []
    for tid in q.get("blocks") or []:
        st = tasks.get(tid) or {}
        if st.get("waiting_on") in reasons and str(st.get("wait_detail") or "") == q["question_id"]:
            out.append(tid)
    return out


def check_task_ids(root: Path, ids: list[str], flag: str) -> list[str]:
    """Refuse anything that is not a task id, before any write (no fragment ever becomes a task_id).

    Each entry must match the product's task-id shape at its width (ccp refs; the default `Ids` when no
    plane.json can be read). When the product's config is loaded and its task directory (`tasks_dir`) has
    tasks, it must also name an existing task (<tasks_dir>/<id>.md) or a claimed one (QUEUE_ROOT/tasks/<id>.json).
    """
    cfg = product_config(root)
    shape = refs.ids(cfg)
    bad = [i for i in ids if not shape.task_id_re.match(i)]
    if bad:
        die(f"{flag}: not task ids: {', '.join(repr(b) for b in bad)}. Give task ids only, comma-separated "
            f"({'N' * shape.task_width}-slug, e.g. {shape.format_task_number(8)}-p1-regimes); put explanations "
            "in --text or --tried.", 2)
    tdir = cfg.tasks_dir if cfg is not None else None
    if tdir and tdir.is_dir() and any(tdir.glob("*.md")):
        unknown = [i for i in ids if not (tdir / f"{i}.md").is_file() and not (root / "tasks" / f"{i}.json").is_file()]
        if unknown:
            die(f"{flag}: no such task: {', '.join(unknown)} (not in {tdir} nor the queue's tasks/)", 2)
    return ids


def set_wait(root: Path, action: str, tid: str, reason: str, actor: str, pid: str, detail: str,
             resets_at: str | None = None, quota_class: str | None = None) -> None:
    cmd = wait_writer_cmd(action, tid, reason, actor=actor, project_id=pid, quota_class=quota_class,
                          resets_at=resets_at, detail=detail)
    r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "QUEUE_ROOT": str(root)})
    if r.returncode != 0:
        die(f"set-waiting-on {action} {tid} failed: {r.stderr.strip()}")


def notify_operator(root: Path, trigger: str, task_id: str, ident: str, actor: str | None = None) -> list[str]:
    """SPEC §3.6: fire a trigger: its pending notice on record, the rendered notice on stderr, and the
    product's notify command when its plane.json names one. Best effort; returns the warnings to show
    (a command that failed, a record not written, or a plane.json that could not be read). With no
    product root or plane.json, or one that cannot be read, the notice is still recorded and printed,
    under the binding's project id, for the lead's session: no channel is configured, so none runs."""
    sys.path.insert(0, str(HERE.parents[1]))
    from ccp import config as ccp_config, notify  # noqa: PLC0415
    prod = product_root(root)
    warns: list[str] = []
    cfg = None
    if prod:
        try:
            cfg = product_config(root, strict=True)
        except Exception as e:  # noqa: BLE001  (the step happened; the notice goes to the lead's session)
            warns.append(f"notify: could not read the product's plane.json ({e}); raise the {trigger} in the "
                         "lead's session")
    if cfg is None:  # no channel configured: record it and print it for the lead's session
        cfg = ccp_config.Config(root=Path(prod) if prod else root, project_id=project_id(root), task_log={},
                                package_docs=None)
    return warns + notify.fire(cfg, root, trigger, task_id=task_id, ident=ident, who=actor)[1]


def protocol_doc_path() -> str:
    """Absolute path of the maintainer's protocol: the plugin's `spec-maintainer` skill (§17.2)."""
    return str(Path(__file__).resolve().parents[2] / "plugin" / "skills" / "spec-maintainer" / "SKILL.md")


def out(obj: dict[str, Any], code: int = 0) -> int:
    print(json.dumps(obj, indent=2, ensure_ascii=False))
    return code


def act_on_answer(root: Path, qp: Path, q: dict[str, Any], ans: dict[str, Any], actor: str) -> dict[str, Any]:
    pid = project_id(root, q)
    qid = q["question_id"]
    verdict = ans["verdict"]
    events = load_events(events_path(root))
    result: dict[str, Any] = {"question_id": qid, "verdict": verdict, "actions": []}
    was_escalated = q.get("status") == "escalated"

    if ans.get("answered_by") == "operator_via_maintainer" and verdict in ("resolved", "not_a_spec_question"):
        seen = any(e.get("type") == "question" and e.get("op") == "resolved_by_operator"
                   and (e.get("payload") or {}).get("question_id") == qid for e in events)
        if not seen:
            emit(root, pid, q["task_id"], actor, "question", "resolved_by_operator",
                 {"question_id": qid, "commit_sha": ans.get("commit_sha")})

    if ans.get("answered_by") == "director_via_maintainer" and verdict == "resolved":  # D6a
        seen = any(e.get("type") == "question" and e.get("op") == "resolved_by_director"
                   and (e.get("payload") or {}).get("question_id") == qid for e in events)
        if not seen:
            emit(root, pid, q["task_id"], actor, "question", "resolved_by_director",
                 {"question_id": qid, "commit_sha": ans.get("commit_sha"), "grant": ans.get("grant")})

    already = answer_recorded(events, qid, verdict)
    fold_question(q, verdict)
    q["dispatch"] = "done"
    q["answer_ref"] = f"questions/{qid}.answer.json"
    save_question(qp, q)
    if not already:
        payload = {"question_id": qid, "verdict": verdict, "answered_by": ans.get("answered_by")}
        if ans.get("commit_sha"):
            payload["commit_sha"] = ans["commit_sha"]
        emit(root, pid, q["task_id"], actor, "question", "answered", payload)

    if verdict in ("resolved", "not_a_spec_question"):
        clear_reason = "spec_resolved" if verdict == "resolved" else "not_a_spec_question"
        cleared = []
        for tid in waiting_for(root, q, ANSWER_CLEARS + ("quota",)):
            set_wait(root, "clear", tid, clear_reason, actor, pid, qid)
            cleared.append(tid)
        result["cleared"] = cleared
        if verdict == "resolved":
            note = f"Spec question `{qid}` resolved: {ans.get('ruling')}, commit `{ans.get('commit_sha')}`"
            result["actions"] += [
                {"action": "durable_log_note", "tasks": q.get("blocks"), "text": note},
                {"action": "pull_worktrees", "detail": "pull/rebase worktrees to pick up the spec commit before the next launch"},
                {"action": "resume_prompt_context", "ruling": ans.get("ruling"), "commit_sha": ans.get("commit_sha")},
            ]
        else:
            result["actions"] += [
                {"action": "decide_as_implementation_choice", "guidance": ans.get("guidance"),
                 "reasoning": ans.get("reasoning")},
                {"action": "durable_log_note", "tasks": q.get("blocks"),
                 "text": f"Spec question `{qid}` answered not_a_spec_question; seat decision: <record it>"},
            ]
        result["was_escalated"] = was_escalated
    elif verdict == "needs_director":  # D2: forwarded to the director; the tasks wait on it, no §3.6 notice
        moved = []
        for tid in q.get("blocks") or []:
            set_wait(root, "set", tid, "director", actor, pid, qid)
            moved.append(tid)
        result["waiting_on_director"] = moved
        if not any(e.get("type") == "question" and e.get("op") == "forwarded_to_director"
                   and (e.get("payload") or {}).get("question_id") == qid for e in events):
            emit(root, pid, q["task_id"], actor, "question", "forwarded_to_director",
                 {"question_id": qid, "blocks": list(q.get("blocks") or [])})
        names = director.session_names(pid)
        result["actions"].append({
            "action": "wait_for_lead",
            "detail": f"The design seat forwards it to the director (session {names['director']}). It rewrites the "
                      "answer file when the director rules: `resolved` with `answered_by: director_via_maintainer` "
                      "and the `grant`, or `needs_operator` when the director cannot resolve it; then run "
                      f"spec-maintainer-ask.sh process {qid}. Skip ahead meanwhile.",
        })
    else:  # needs_operator
        moved = []
        for tid in q.get("blocks") or []:
            set_wait(root, "set", tid, "operator_decision", actor, pid, qid)
            moved.append(tid)
        result["waiting_on_operator"] = moved
        if not already and (warn := notify_operator(root, "decision", str(q.get("task_id") or ""), qid, actor)):
            result["warnings"] = result.get("warnings", []) + warn
        # The notice is pending on record; a notify command, if any, has had the trigger (§3.6).
        result["actions"].append({
            "action": "wait_for_lead",
            "detail": "The design seat is asking the operator in its own session. It rewrites the answer file "
                      f"when they rule; then run spec-maintainer-ask.sh process {qid}. Skip ahead meanwhile.",
        })
    return result


def load_answer(root: Path, qid: str) -> tuple[dict[str, Any] | None, list[str]]:
    """§17.5: the question's answer file and where it is refused: (None, []) with no file; (None, the messages)
    for a file that does not read or is refused; else (the answer, []). An answer the ledger records
    (`answer_recorded`, at its verdict) is held only to what `process` reads; a new one to its contract."""
    p = apath(root, qid)
    if not p.is_file():
        return None, []
    try:
        a = read_json(p)
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"answer: the file is not readable JSON ({exc}); needs one JSON object"]
    recorded = isinstance(a, dict) and answer_recorded(load_events(events_path(root)), qid, a.get("verdict"))
    errs = validate_answer(a, qid, recorded=recorded)
    return (a if not errs else None), errs


def cmd_raise(args: argparse.Namespace) -> int:
    root = root_dir()
    env = env_raiser()  # §2.7: refuses an actor ccp limits, --raised-by or not
    raised_by = args.raised_by or env
    if raised_by not in RAISERS:
        die("--raised-by must be task-runner or task-verifier (the Watchdog never raises)", 2)
    pid = project_id(root)
    try:
        spec_refs = json.loads(args.spec_refs) if args.spec_refs.strip().startswith("[") else [x for x in args.spec_refs.split(",") if x]
        blocks = json.loads(args.blocks) if args.blocks and args.blocks.strip().startswith("[") else [x for x in (args.blocks or "").split(",") if x.strip()]
    except json.JSONDecodeError as exc:
        die(f"invalid JSON list: {exc}", 2)
    if not isinstance(blocks, list):
        die("--blocks must be task ids, comma-separated, or a JSON list", 2)
    blocks = [str(x).strip() for x in blocks]
    check_task_ids(root, [args.task_id], "--task-id")
    check_task_ids(root, blocks, "--blocks")
    if args.task_id not in blocks:
        blocks.insert(0, args.task_id)
    route = "spec_maintainer"
    t = now_utc()
    qid = f"sm-{t.strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(2)}"
    q = {
        "task_id": args.task_id,
        "project_id": pid,
        "question_id": qid,
        "class": "spec",
        "route": route,
        "text": args.text,
        "inconsistency": args.inconsistency,
        "spec_refs": spec_refs,
        "tried": args.tried,
        "blocks": blocks,
        "raised_by": raised_by,
        "status": "open",
        "dispatch": "pending",
        "answer_ref": None,
        "asked_at": fmt_dt(t),
        "updated_at": fmt_dt(t),
    }
    errs = validate_question(q)
    if errs:
        die("invalid question: " + "; ".join(errs), 2)
    if looks_like_secret(json.dumps(q)):
        die("refusing secret-like value in question")
    qd = qdir(root)
    qd.mkdir(parents=True, exist_ok=True)
    qp = qpath(root, qid)
    # 1. question file
    write_json(qp, q)
    # 2. waiting_on per blocked task (event first via set-waiting-on.sh)
    for tid in blocks:
        set_wait(root, "set", tid, "spec_maintainer", raised_by, pid, qid)
    # 3. question/raised
    emit(root, pid, args.task_id, raised_by, "question", "raised",
         {"question_id": qid, "raised_by": raised_by, "blocks": blocks, "route": route, "spec_refs": spec_refs})
    result: dict[str, Any] = {"question_id": qid, "question_file": str(qp), "route": route, "blocks": blocks}
    q["dispatch"] = "in_call"
    q["lead_messaged_at"] = now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    save_question(qp, q)
    result["outcome"] = "sent_to_lead"
    result["actions"] = [lead_message_action(root, q)]
    return out(result)


def lead_message_action(root: Path, q: dict[str, Any]) -> dict[str, Any]:
    """§17.3: the one message the runner sends the team lead for a spec question."""
    qid = q["question_id"]
    return {
        "action": "send_message_to_lead",
        "to": "team-lead",
        "message": (f"Spec question {qid} for task {q['task_id']} (blocks {', '.join(q.get('blocks') or [])}). "
                    f"Question file: {qpath(root, qid)}. Answer file: {apath(root, qid)}. "
                    f"Rule per the control-plane plugin's spec-maintainer skill ({protocol_doc_path()}), then reply with the "
                    "verdict and commit sha."),
        "detail": "Then skip ahead (spec-maintainer-ask.sh blocked) or wait for the reply; on the reply run "
                  f"spec-maintainer-ask.sh process {qid}.",
    }


def refused_message_action(root: Path, q: dict[str, Any], errs: list[str]) -> dict[str, Any]:
    """§17.5: the message the runner sends the lead when `process` refuses the answer file it wrote."""
    qid = q["question_id"]
    return {
        "action": "send_message_to_lead",
        "to": "team-lead",
        "message": (f"The answer file for spec question {qid} (task {q.get('task_id')}) is refused, so nothing is "
                    f"recorded: {apath(root, qid)}. Fix each field and reply: " + "; ".join(errs)),
        "detail": "Then skip ahead (spec-maintainer-ask.sh blocked) or wait for the reply; on the reply run "
                  f"spec-maintainer-ask.sh process {qid}.",
    }


def process(root: Path, qp: Path, actor: str | None = None, extra: dict[str, Any] | None = None) -> int:
    q = read_json(qp)
    qid = q["question_id"]
    unlimited(actor)  # §2.7: --actor or ACTOR naming an actor ccp limits is refused before anything is written
    actor = actor or env_raiser() or q.get("raised_by") or RUNNER
    if actor not in ACTORS:
        actor = "system"
    result: dict[str, Any] = dict(extra or {})
    result.setdefault("question_id", qid)

    # Answer already present (lead wrote it, operator rewrite, earlier call wrote it)?
    ans, errs = load_answer(root, qid)
    code = 2
    if ans is not None:  # D2, D6a: a director the product lacks, or one the grant at the tip does not cover
        errs, code = director_refusals(root, q, qid, ans, load_events(events_path(root)))
    if errs:  # §17.5: a refused answer goes back to the lead; the question, its tasks' waits and the ledger stay
        result.update(outcome="answer_refused", errors=errs, actions=[refused_message_action(root, q, errs)])
        return out(result, code)
    if ans is not None:
        if accepts(q, ans["verdict"]):
            result.update(act_on_answer(root, qp, q, ans, actor))
            result["outcome"] = "answered"
            return out(result)
        if q.get("status") == "answered":
            leftover = waiting_for(root, q, ANSWER_CLEARS)
            if leftover:
                result.update(act_on_answer(root, qp, q, ans, actor))
            result["outcome"] = "already_answered"
            return out(result)
        result["outcome"] = f"escalated_waiting_on_{escalated_to(q)}"
        return out(result)
    if q.get("status") != "open":
        result["outcome"] = f"nothing_to_do_status_{q.get('status')}"
        return out(result)

    # §17: the lead answers in its own session (a question raised before 2026-11-05 for the steerer
    # or a headless maintainer is sent to the lead the same way).
    # The lead gets the message once: a question raised before (by the steerer route, a headless call
    # that died mid-flight, or a lock or quota queue) carries no lead_messaged_at and is sent now; its
    # tasks' old steerer or quota wait becomes the spec-maintainer wait.
    result["outcome"] = "waiting_on_lead"
    if q.get("lead_messaged_at"):
        result["actions"] = [{"action": "skip_ahead", "detail": "No answer file yet: the lead has not ruled. "
                              "Continue unaffected work (spec-maintainer-ask.sh blocked) or wait for its reply."}]
        return out(result)
    result["actions"] = [lead_message_action(root, q)]
    tasks = fold_tasks(root)
    pid = q.get("project_id") or ""
    for tid in q.get("blocks") or []:
        if (tasks.get(tid) or {}).get("waiting_on") in ("steerer", "quota"):
            set_wait(root, "set", tid, "spec_maintainer", actor, pid, qid)
    q["dispatch"] = "in_call"
    q["lead_messaged_at"] = now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
    save_question(qp, q)
    return out(result)


def cmd_process(args: argparse.Namespace) -> int:
    root = root_dir()
    qp, _ = load_question(root, args.question)
    return process(root, qp, actor=args.actor)


def dependency_map(root: Path) -> dict[str, list[str]]:
    """§17.7: each task's `depends_on`, from the task log (through the binding's product root) united with the
    queue's `tasks/*.json`; with no product root, or a plane.json that cannot be read, the queue's alone."""
    from ccp import tasklog  # noqa: PLC0415
    deps: dict[str, list[str]] = {}

    def add(tid: str, ds: Any) -> None:
        ds = ds if isinstance(ds, list) else ([] if ds in (None, "") else [ds])
        deps[tid] = list(dict.fromkeys([*deps.get(tid, []), *(str(d) for d in ds)]))

    tdir = root / "tasks"
    if tdir.is_dir():
        for p in tdir.glob("*.json"):
            try:
                t = read_json(p)
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(t, dict):
                add(str(t.get("task_id") or p.stem), t.get("depends_on"))
    cfg = product_config(root)
    if cfg is not None:
        try:
            log = tasklog.load(cfg)
        except (OSError, ValueError):
            log = []
        for t in log:
            add(str(t.get("task_id") or t["_file"].stem), t.get("depends_on"))
    return deps


def descendants(deps: dict[str, list[str]], seeds: list[str]) -> set[str]:
    """§17.7: the seeds plus every task whose `depends_on` closure (`deps`, `dependency_map`) holds one."""
    from ccp import graph  # noqa: PLC0415
    want = set(seeds)
    return want | {tid for tid in deps if graph.closure(deps, tid) & want}


def cmd_blocked(args: argparse.Namespace) -> int:
    from ccp.queue import open_questions  # noqa: PLC0415  (the open-question rule, §17)
    root = root_dir()
    by_q = {}
    allb: set[str] = set()
    deps = dependency_map(root)
    for q in open_questions(root):
        d = descendants(deps, list(q.get("blocks") or []))
        by_q[q["question_id"]] = {"blocks": q.get("blocks"), "descendants": sorted(d - set(q.get("blocks") or []))}
        allb |= d
    obj: dict[str, Any] = {"blocked": sorted(allb), "by_question": by_q}
    if args.task_id:
        obj = {"task_id": args.task_id, "blocked": args.task_id in allb, "by_question": by_q}
    return out(obj)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Spec questions (SPEC §17): raise, process, blocked")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("raise")
    r.add_argument("--task-id", required=True)
    r.add_argument("--text", required=True)
    r.add_argument("--inconsistency", required=True)
    r.add_argument("--spec-refs", default="[]")
    r.add_argument("--tried", default="")
    r.add_argument("--blocks", default="")
    r.add_argument("--raised-by", default=None)
    r.set_defaults(fn=cmd_raise)
    p = sub.add_parser("process")
    p.add_argument("question")
    p.add_argument("--actor", default=None)
    p.set_defaults(fn=cmd_process)
    b = sub.add_parser("blocked")
    b.add_argument("--task-id", default=None)
    b.set_defaults(fn=cmd_blocked)
    args = ap.parse_args(argv)
    return int(args.fn(args) or 0)

if __name__ == "__main__":
    raise SystemExit(main())
