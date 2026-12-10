"""`ccp` — every command the plane runs inside a product checkout (SPEC §10, §19).

The parser, `build_parser`, is the one source of the command surface: `ccp -h` and `ccp <command> -h` list it,
and docs/cli.md holds the call syntax.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

from ccp.envvars import envvar
from ccp import baseline, config, pkgdocs, queue, refs, rules, runs, tasklog
from ccp.queue import QueueError


def _wait_arg(raw: str) -> int | str:
    """`ccp suite run --wait`: a whole number of seconds, or the word `auto` (SPEC §16.6)."""
    if raw == "auto":
        return raw
    try:
        return int(raw)
    except ValueError:
        raise argparse.ArgumentTypeError("--wait takes seconds or auto") from None


def _print_errs(label: str, errs: list[str], clean: str) -> int:
    if not errs:
        print(f"{label}: clean{clean}")
        return 0
    print(f"{label}: {len(errs)} failure(s)")
    for e in errs:
        print(f"  {e}")
    return 1


def _print_judged(cfg: config.Config, label: str, failures: list[baseline.Failure], clean: str,
                  argv: list[str]) -> int:
    """§21.2: print a check command's failures and return its exit code. In the run at a merge base the
    failures are written for the caller and printed as they are; elsewhere a failure already on the
    integration branch prints after the others, under its heading, and leaves the exit code alone."""
    if baseline.emit(failures):
        return _print_errs(label, [f.line for f in failures], clean)
    judged = baseline.judge(cfg, failures, argv)
    code = _print_errs(label, judged.failing, clean)
    if judged.preexisting:
        print(f"  {judged.heading}")
        for line in judged.preexisting:
            print(f"    {line}")
    return code


def cmd_tasks_list(cfg: config.Config, a: argparse.Namespace) -> int:
    tasks = tasklog.load(cfg)
    for t in tasks:  # not a task row: named on stderr, with where to look and the fix (§21.1)
        why = "no frontmatter" if not tasklog.has_frontmatter(t["_text"]) else \
            "no task_id in its frontmatter" if not t.get("task_id") else None
        if why:
            print(f"ccp tasks list: {cfg.rel(t['_file'])}: {why}, not listed: `ccp tasks check` names what is "
                  "wrong", file=sys.stderr)
    rows = [(t.get("task_id"), t.get("status") or "?", t.get("title") or "",
             ",".join(tasklog._as_list(t.get("depends_on"))) or "-", tasklog.kind_of(t))
            for t in tasks if tasklog.has_frontmatter(t["_text"]) and t.get("task_id")
            and (not a.status or t.get("status") == a.status)]
    if a.json:
        print(json.dumps([dict(zip(("task_id", "status", "title", "depends_on", "kind"), r)) for r in rows], indent=2))
        return 0
    if rows:
        w = max(28, *(len(r[0]) for r in rows))
        print(f"{'TASK':<{w}} {'STATUS':<12} {'TITLE':<52}   DEPS")
        for r in rows:
            print(f"{r[0]:<{w}} {r[1]:<12} {r[2][:52]:<52}   {r[3]}".rstrip())
    return 0


def _architect_gate(cfg: config.Config, a: argparse.Namespace, scope: list[str] | None,
                    t: dict | None) -> int | None:
    """§19.6 at `next`: exit 4 (printing why and what to do) while a pass or a triage is overdue.
    None lets `next` go on; architect notices go to stderr either way."""
    from ccp import architect, health  # noqa: PLC0415  (only a product whose seat is adopted pays for it)
    from ccp.queue import lib  # noqa: PLC0415
    q = architect.queue_root(required=False)
    if q is None:
        print("ccp tasks next: this product's architect seat is on (SPEC §19.6): set QUEUE_ROOT to its runtime "
              "queue so `next` can check the architect's passes", file=sys.stderr)
        return 2
    g = architect.gate(cfg, q, scope, t)
    for n in g["notices"]:
        print(f"architect: {n}", file=sys.stderr)
    if not g["blocked"]:
        return None
    if a.allow_overdue is not None:
        if not a.allow_overdue.strip():
            print("ccp tasks next: --allow-overdue needs a reason", file=sys.stderr)
            return 2
        try:
            health.add_note(q, f"allow-overdue: {a.allow_overdue.strip()} (was: {g['blocked']})",
                            str(t.get("task_id")) if t else None, queue.actor_env() or lib.RUNNER,
                            "allow-overdue")
        except (ValueError, QueueError) as e:  # §2.7: an actor ccp limits is refused before the note
            print(f"ccp tasks next: --allow-overdue: {e}", file=sys.stderr)
            return 2
        print(f"architect: overridden once ({g['blocked']}); recorded as a friction note", file=sys.stderr)
        a.board_dirty = True
        return None
    if a.json:
        print(json.dumps({"task_id": None, "architect": {k: g.get(k) for k in ("blocked", "kind", "review_id", "action")}},
                         indent=2))
    else:
        print(g["blocked"])
        print(f"  {g['action']} (SPEC §19.6)")
        print('  override once, on the owner\'s word: ccp tasks next --allow-overdue "<reason>"')
    return 4


def _record_starved(cfg: config.Config, a: argparse.Namespace, q: str | None, scope: list[str] | None,
                    sel: dict) -> None:
    """§23.2, §27.1: `next --holder <slot>` found nothing ready (exit 3): one `runner`/`starved` event per
    stretch, none while the slot's stretch is open (`health.starved_open`). A failed write is a warning."""
    slot = getattr(a, "holder", None)
    if not slot or not q:
        return
    from ccp import health  # noqa: PLC0415
    from ccp.queue import emit, load_task_state  # noqa: PLC0415
    try:
        root = Path(q)
        if not root.is_dir():
            raise QueueError(f"QUEUE_ROOT {q} is not a directory")
        if health.slot_starved(root, slot):
            return
        states = [load_task_state(root, t) for t in sel["in_flight"]]
        held = [st for st in states if st.get("lease_holder") == slot and st.get("status") != "done"]
        emit(root, cfg, "", "runner", "starved", {"slot": slot, "scope": list(scope or []), "in_flight": len(held)})
    except Exception as e:  # noqa: BLE001  (never changes next's exit code)
        print(f"ccp tasks next: warning: could not record the starved slot {slot}: {e}", file=sys.stderr)


def cmd_tasks_next(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import selection  # noqa: PLC0415  (the board's ready queue reads the same function, §20)
    from ccp.queue import lib  # noqa: PLC0415
    try:  # §8.1, §10.3, §14.1: no gate lane names no task (exit 2); a warning in the grace release
        if warning := config.require_gate_lane(cfg):
            print(f"ccp tasks next: warning: {warning}", file=sys.stderr)
    except config.MissingKey as e:
        print(f"ccp tasks next: {e}", file=sys.stderr)
        return 2
    scope = [s.strip() for s in (a.scope or "").split(",") if s.strip()] or None
    q = os.environ.get("QUEUE_ROOT")
    sel = selection.pick(cfg, Path(q) if q else None, scope)
    scope = sel["scope"]
    if sel["scope_from_work"]:
        print(f"ccp tasks next: scope from work.json ({len(scope)} task(s))", file=sys.stderr)
    for note in sel["prefer_notes"]:
        print(f"ccp tasks next: {note}", file=sys.stderr)
    for tid in sel["passed_over"]:  # §10.4: the lead's holds
        h = sel["held"].get(tid) or {}
        print(f"ccp tasks next: passed over {tid}: held ({', '.join(x for x in (h.get('by') or '?', h.get('reason')) if x)}; "
              f"`ACTOR={lib.LEAD} ccp tasks hold --clear {tid}`)", file=sys.stderr)
    for tid in sel["unsigned"]:  # §10.3, §3.5: claim would refuse it (missing, stale or malformed)
        print(f"ccp tasks next: passed over {tid}: {sel['unsigned_why'][tid]['why']}", file=sys.stderr)
    if getattr(a, "explain", False):
        _explain(cfg, sel)
    from ccp import parallel  # noqa: PLC0415  (§16.3: the board's ready queue reads the same choice)
    choice = parallel.next_choice(cfg, Path(q) if q else None, sel)
    for over in choice["passed_over"]:  # §16.3: it waits only for the in-flight tasks rule 3 keeps it from
        print(f"ccp tasks next: passed over {over['task_id']}: {over['why']}", file=sys.stderr)
    t, why = choice["pick"] or (None, None)
    why = why or None
    if config.architect_adopted(cfg):
        code = _architect_gate(cfg, a, scope, t)
        if code is not None:
            return code
    if choice["slots_full"]:
        return _slots_full(a, choice["slots_full"])
    if a.json:
        print(json.dumps(None if not t else {
            "task_id": t.get("task_id"), "title": t.get("title"), "path": cfg.rel(t["_file"]),
            "kind": tasklog.kind_of(t), "why": why,
            "spec_refs": tasklog._as_list(t.get("spec_refs")),
            "adr_refs": tasklog._as_list(t.get("adr_refs")),
            "rule_refs": tasklog._as_list(t.get("rule_refs")),
            "review_refs": tasklog._as_list(t.get("review_refs")), "checks": t["_checks"],
            "passed_over": choice["passed_over"]}, indent=2))
        if not t:
            _record_starved(cfg, a, q, scope, sel)
        return 0 if t else 3
    if not t:
        print("nothing ready" + (" in scope" if scope else "") + ": " + _nothing_ready_why(sel))
        _record_starved(cfg, a, q, scope, sel)
        return 3
    print(f"{t['task_id']}  {t.get('title')}")
    print(f"  file:      {cfg.rel(t['_file'])}")
    if tasklog.kind_of(t) != "feature":
        print(f"  kind:      {tasklog.kind_of(t)}")
    for k in dict.fromkeys([*cfg.task_log["refs_any"], *tasklog.kind_refs(cfg, tasklog.kind_of(t))]):
        print(f"  {k + ':':<10} {', '.join(tasklog._as_list(t.get(k))) or '-'}")
    print(f"  checks:    {', '.join(t['_checks'])}")
    if why:
        print(f"  why:       {why}")
    return 0


def _nothing_ready_why(sel: dict) -> str:
    """Why `tasks next` found nothing: the counts of the ready tasks it passed over for a brief sign-off
    missing or stale, or a malformed `sign_off:` value (§3.5), or a hold (§10.4), which stderr names, else
    blocked or done."""
    unsigned, held = len(sel["unsigned"]), len(sel["passed_over"])
    if not unsigned and not held:
        return "every pending task is blocked on a dependency, or all are done"
    parts = ([f"{unsigned} {'waits' if unsigned == 1 else 'wait'} on a brief sign-off"] if unsigned else []) \
        + ([f"{held} held"] if held else [])
    return f"{', '.join(parts)} (stderr names {'it' if unsigned + held == 1 else 'them'})"


def _slots_full(a: argparse.Namespace, held: dict) -> int:
    """§16.3: exit 7, the runner carries on with what it holds (exit 3 stays "nothing ready")."""
    from ccp import parallel  # noqa: PLC0415
    if a.json:
        print(json.dumps({"slots_full": True, **held}, indent=2))
    else:
        head = f"{held['head']} waits: " if held.get("head") else ""
        print(f"slots full: {head}{held['reason']}. Carry on with {', '.join(held['in_flight'])} (SPEC §16.3)")
    return parallel.EXIT_SLOTS


def _explain(cfg: config.Config, sel: dict) -> None:
    """`ccp tasks next --explain`: the full ranked queue on stderr, held tasks and those awaiting their
    sign-off (missing, stale or malformed) marked, the pick first."""
    held, waits = sel["held"], sel["unsigned_why"]
    rows = sel["ranked_all"]
    pick = sel["ranked"][0][0].get("task_id") if sel["ranked"] else None
    print(f"ccp tasks next --explain: {len(rows)} ready, {len(sel['passed_over'])} held, {len(waits)} unsigned",
          file=sys.stderr)
    for n, (t, why) in enumerate(rows, 1):
        tid = str(t.get("task_id"))
        mark = "held" if tid in held else ("sign" if tid in waits else ("next" if tid == pick else ""))
        h = held.get(tid) or {}
        extra = f" held by {h.get('by') or '?'}" + (f": {h['reason']}" if h.get("reason") else "") if tid in held else ""
        extra += f" awaits its sign-off: {waits[tid]['kind']}" if mark == "sign" else ""
        print(f"  {n:>2}. {mark:<4} {tid}  {t.get('title') or ''}{'  — ' + why if why else ''}{extra}", file=sys.stderr)
    for tid in sorted(set(held) - {str(t.get('task_id')) for t, _ in rows}):
        h = held[tid]
        print(f"   -  held {tid}  (not ready now){': ' + h['reason'] if h.get('reason') else ''}", file=sys.stderr)


def cmd_tasks_lease_check(cfg: config.Config, a: argparse.Namespace) -> int:
    """`ccp tasks check --lease [--staged]` (§10.5): a claimed task's file is edited only in its PR. Exit 1
    naming each edit on the integration branch to a task file with a live lease, 2 without QUEUE_ROOT."""
    from ccp import lifecycle, queue  # noqa: PLC0415
    try:
        q = queue.root()
    except QueueError as e:
        print(f"ccp tasks check --lease: {e}", file=sys.stderr)
        return 2
    integ = queue.integration_branch(q)
    errs = [f"{e['task_id']}: leased by {e['holder']}, and its task file {e['file']} "
            + (f"is changed in the commit staged on {integ}" if e["sha"] is None
               else f"changed on {integ} in {e['sha'][:7]} {e['subject']!r}")
            + ". A claimed task's file changes only in its PR: send a ruling or clarification to the runner holding the task;"
            + " any other change (intent, scope, dod_checks, id, dependencies) needs the task released or superseded first (SPEC §10.5)"
            for e in lifecycle.lease_edits(cfg, q, staged=a.staged)]
    return _print_errs("tasks --lease", errs, " (no leased task's file edited on " + integ + ")")


def cmd_tasks_check(cfg: config.Config, a: argparse.Namespace) -> int:
    stale = getattr(a, "stale", False)
    if stale and (getattr(a, "lease", False) or getattr(a, "staged", False) or getattr(a, "closed_points", False)):
        print("ccp tasks check: --stale goes with no other flag", file=sys.stderr)
        return 2
    if getattr(a, "staged", False) and not getattr(a, "lease", False):
        print("ccp tasks check: --staged goes with --lease", file=sys.stderr)
        return 2
    if getattr(a, "closed_points", False) and getattr(a, "lease", False):
        print("ccp tasks check: --closed-points does not go with --lease", file=sys.stderr)
        return 2
    if getattr(a, "lease", False):
        return cmd_tasks_lease_check(cfg, a)
    errs = tasklog.check(cfg)
    no_queue = None
    if getattr(a, "closed_points", False):  # §22.2: the lead's check, never a worker's gate
        from ccp import followups, queue  # noqa: PLC0415
        try:
            q = queue.root()
        except QueueError as e:
            no_queue = f"--closed-points read no queue ({e}): no closed review point was checked (SPEC §22.2)"
        else:
            try:
                errs = errs + followups.closed_points(cfg, q)
            except QueueError as e:
                print(f"ccp tasks check --closed-points: {e}", file=sys.stderr)
                return e.code
    argv = ["tasks", "check"] + (["--closed-points"] if getattr(a, "closed_points", False) else [])
    code = _print_judged(cfg, "tasks", baseline.rule_failures(errs), f" ({len(tasklog.load(cfg))} tasks)", argv)
    from ccp import reviewpoints  # noqa: PLC0415
    from ccp import parallel  # noqa: PLC0415
    from ccp import plan  # noqa: PLC0415  (§21.1: advisory; never changes the exit code)
    tasks = tasklog.load(cfg)
    chain_notes, chain_warnings = plan.chain_report(cfg, tasks)
    # §21.1: `--stale` names each stale-Context task, in place of every other warning (the count among them)
    warns = tasklog.stale(cfg, tasks) if stale else \
        tasklog.warnings(cfg) + reviewpoints.notes(cfg) + parallel.scope_warnings(cfg, tasks) + chain_warnings
    for w in warns:
        print(f"  warning: {w}")
    from ccp import estimator  # noqa: PLC0415  (§26.3: advisory; never changes the exit code)
    for n in chain_notes + estimator.notice(cfg) + ([no_queue] if no_queue else []):
        print(f"  note: {n}")
    return code


def cmd_tasks_dry_run(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import dryrun  # noqa: PLC0415
    try:
        return dryrun.dry_run(cfg, a.task, a.write, a.check, a.here)
    except QueueError as e:
        print(f"ccp tasks dry-run: {e}", file=sys.stderr)
        return e.code


def cmd_tasks_checks(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import queue  # noqa: PLC0415
    try:
        meta = queue.task_meta(cfg, a.task)
    except QueueError as e:
        print(f"ccp tasks checks: {e}", file=sys.stderr)
        return e.code
    rows = [{"id": c.id, "runs_on": c.runs_on} for c in tasklog.checks(meta["_text"])]
    if a.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print(f"{r['id']}\t{r['runs_on'] or '-'}")
    return 0


def cmd_tasks_index(cfg: config.Config, a: argparse.Namespace) -> int:
    gone = tasklog.missing_task_files(cfg)
    if gone:
        return _print_errs("tasks index: refused", gone, "")
    if a.stdout:
        sys.stdout.write(tasklog.render_index(cfg))
    else:
        print(f"wrote {tasklog.write_index(cfg)}")
        from ccp import estimator  # noqa: PLC0415  (§26.3: the task-writing flow's trigger; advisory)
        for n in estimator.notice(cfg):
            print(f"  note: {n}")
    return 0


PLANE_PATH_SKIP = ("docs/delivery/tasks/", "docs/delivery/reviews/", ".control-plane/")
# §4.4: a plane checkout path, as `ccp docs check` finds it in a tracked product file.
PLANE_DIR_RE = r"/control-plane(-run)?/"
PLANE_PATH_RE = PLANE_DIR_RE + r"(bin/ccp|scripts/|templates/|plugin/|projects/|SPEC\.md)"
SETTINGS_REL = ".claude/settings.json"


def _settings_names_plane(cfg: config.Config) -> bool:
    """§4.3, §4.4: whether the product's `.claude/settings.json` names a plane checkout path once the
    `permissions.allow` and `permissions.deny` entries that name one only through a seat script `ccp init
    --permissions` prints (§4.5) are set aside. A file that does not read as JSON does, as before."""
    from ccp.init import SEAT_SCRIPTS  # noqa: PLC0415  (at call time, as cmd_docs_check does)
    seat = re.compile(PLANE_DIR_RE + "(" + "|".join(map(re.escape, SEAT_SCRIPTS)) + r")(?![\w.-])")
    plane = re.compile(PLANE_PATH_RE)
    try:
        data = json.loads((cfg.root / SETTINGS_REL).read_text())
    except (OSError, ValueError):
        return True

    def seat_only(entry: object) -> bool:
        return isinstance(entry, str) and bool(seat.search(entry)) and not plane.search(seat.sub("", entry))

    perms = data.get("permissions") if isinstance(data, dict) else None
    if isinstance(perms, dict):
        perms = {k: [e for e in v if not seat_only(e)] if k in ("allow", "deny") and isinstance(v, list) else v
                 for k, v in perms.items()}
        data = {**data, "permissions": perms}
    return plane.search(json.dumps(data, ensure_ascii=False)) is not None


def plane_path_warnings(cfg: config.Config) -> list[str]:
    """SPEC §4.4: product docs name the plane in one line and restate none of it. A plane checkout
    path in a tracked product file is a warning (the task log and reviews are history, and exempt); the
    seat-script entries of `.claude/settings.json` the permission block names are not (§4.3)."""
    import subprocess  # noqa: PLC0415
    r = subprocess.run(["git", "-C", str(cfg.root), "grep", "-l", "-I", "-E", PLANE_PATH_RE],
                       capture_output=True, text=True)
    return [f"{f}: names a control-plane checkout path; say `ccp`, or point at the plane in one line (SPEC §4.4)"
            for f in r.stdout.split()
            if not f.startswith(PLANE_PATH_SKIP) and (f != SETTINGS_REL or _settings_names_plane(cfg))]


def cmd_docs_history_paths(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import docrules  # noqa: PLC0415
    attr = a.attr or ((cfg.package_docs or {}).get("rules") or {}).get("history_attr")
    if not attr:
        print("ccp docs history-paths: name the attribute (--attr) or set package_docs.rules.history_attr",
              file=sys.stderr)
        return 2
    for p in sorted(docrules.history_paths(cfg, attr)):
        print(p)
    return 0


def cmd_docs_check(cfg: config.Config, a: argparse.Namespace) -> int:
    # The task log and the house rules are part of the documentation contract: one command, one gate.
    if getattr(a, "only", None) is not None:
        return _docs_check_only(cfg, a.only)
    from ccp import adr  # noqa: PLC0415
    try:  # §8.1: the package-doc checks follow the language; unset, a warning in the grace release, else exit 2
        config.require_language(cfg, "`ccp docs check`")
    except config.MissingKey as e:
        print(f"ccp docs check: {e}", file=sys.stderr)
        return 2
    docs_runs = rules.run_check_runs(cfg, cfg.docs["checks"])  # §21.5 docs.checks
    doc_errs, house_runs = rules.house_checks(cfg)
    failures = (baseline.rule_failures(config.unknown_key_errors(cfg) + pkgdocs.check(cfg) + tasklog.check(cfg) + doc_errs)
                + baseline.check_failures("check", house_runs)
                + baseline.rule_failures(rules.starter_check(cfg) + adr.check(cfg))
                + baseline.check_failures("docs check", docs_runs))
    code = _print_judged(cfg, "docs", failures, "", ["docs", "check"])
    for n in rules.starter_notes(cfg):  # §20.5: what the product declined, and the checks that skips
        print(f"  {n}")
    from ccp import reviewpoints  # noqa: PLC0415
    from ccp.init import placeholder_warnings  # noqa: PLC0415
    warns = (plane_path_warnings(cfg) + reviewpoints.notes(cfg) + adr.warnings(cfg) + pkgdocs.notes(cfg)
             + rules.doc_warnings(cfg) + placeholder_warnings(cfg.root))
    for w in warns:
        print(f"  warning: {w}")
    if warns:
        print("  (warnings are not failures: the gate is the line above)")
    return code


def _docs_check_only(cfg: config.Config, cid: str) -> int:
    """§20.1 `ccp docs check --only <id>`: the one `architect.checks` or `docs.checks` entry `ccp docs check` runs
    by that id, through the same runner and judging, and nothing else; exit 2 for an id it runs no check by."""
    kind, entry, known = rules.check_by_id(cfg, cid)
    if entry is None:
        print(f"ccp docs check: --only {cid}: ccp docs check runs no check {cid} (its checks: "
              f"{', '.join(known) or 'none'})", file=sys.stderr)
        return 2
    failures = baseline.check_failures(kind, rules.run_check_runs(cfg, [entry]))
    return _print_judged(cfg, "docs", failures, f": {cid} only", ["docs", "check", "--only", cid])


def cmd_budgets_check(cfg: config.Config, a: argparse.Namespace) -> int:
    """SPEC §20.2: the house-rule budgets on the files this change touches (the implementer's pre-gate
    and the verifier's gate). Exit 1 when the change grew a file over its budget; a file at or above its
    budget's cut line, within the limit, only warns."""
    try:
        r = rules.budget_check(cfg, a.base)
    except (ValueError, OSError) as exc:  # exit 1 is a budget failure only; anything else is 2
        print(f"ccp budgets check: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, indent=2, default=str))
        return 1 if r["failures"] else 0
    for row in r["failures"]:
        print(f"budgets: {row['text']}")
    for row in r["warnings"]:
        print(f"  warning: {row['text']}")
    print(f"budgets: {'FAIL' if r['failures'] else 'ok'} ({r.get('note') or str(r['touched']) + ' file(s) touched since ' + str(r['merge_base'])[:12]})")
    return 1 if r["failures"] else 0


def cmd_wt(cfg: config.Config, a: argparse.Namespace) -> int:
    """SPEC §12.1: worktrees and environments. A base run's own refusals exit wt.BASE_REFUSED (125), not
    the usage and not-ready codes (2, 3) a command it runs may well exit with."""
    from ccp import wt  # noqa: PLC0415
    base_run = a.action == "create" and a.kind == "base"
    try:
        q = wt._queue_root()
        command = list(getattr(a, "command", None) or [])
        if command and not base_run:
            raise QueueError("only `ccp wt create --kind base` runs a command after `--`", 2)
        timeout = getattr(a, "timeout", None)
        if timeout is not None and not base_run:
            raise QueueError("--timeout bounds the command of `ccp wt create --kind base`", 2)
        if timeout is not None and not (re.fullmatch(r"[0-9]+", timeout) and int(timeout) >= 1):  # ASCII digits only
            raise QueueError(f"--timeout {timeout!r}: give a whole number of seconds, at least 1", 2)
        if getattr(a, "shallow", False) and (base_run or getattr(a, "baseline", False)):
            raise QueueError("--shallow is for `ccp wt create --kind rev|ver|mut|mac --task ID --sha SHA`", 2)
        own_hooks = bool(getattr(a, "own_hooks", False))
        if own_hooks and getattr(a, "baseline", False):  # §12.2
            raise QueueError("--own-hooks is for `ccp wt create --kind KIND --task ID`, not --baseline", 2)
        if getattr(a, "baseline", False):  # §12.1: the adopting lead's gate run on the tip, no task
            if a.kind != "ver":
                raise QueueError("--baseline is for `ccp wt create --kind ver --baseline`", 2)
            given = [f for f, v in (("--task", a.task), ("--sha", a.sha), ("--name", a.name)) if v]
            if given:
                raise QueueError(f"--baseline makes {wt.BASELINE} at the integration tip with no task; "
                                 f"drop {', '.join(given)}", 2)
            body: object = wt.create_baseline(cfg, q, a.seat, a.tag)
        elif a.action == "create":
            if not a.task:
                raise QueueError("usage: ccp wt create --kind KIND --task ID [--sha SHA] [--name N] [--seat S] [--tag T] "
                                 "[--shallow] [--own-hooks] [--timeout S -- COMMAND (base only)], or ccp wt create --kind ver --baseline", 2)
            from ccp.queue import task_meta  # noqa: PLC0415
            tid = str(task_meta(cfg, a.task)["task_id"])
            if a.kind == "base":  # §12.1: made, the command run there, removed again; exit with its code
                res = wt.run_on_base(cfg, q, tid, a.sha or "", command, a.name, a.seat, a.tag,
                                     int(timeout) if timeout is not None else None, own_hooks)
                for w in res["warnings"]:
                    print(f"warning: {w}", file=sys.stderr)
                print(json.dumps(res, indent=2, ensure_ascii=False))
                return int(res["exit"])
            body = wt.create(cfg, q, tid, a.kind or "impl", a.sha, a.name, a.seat, a.tag, bool(getattr(a, "shallow", False)),
                             own_hooks=own_hooks)
        elif a.action == "list":
            body = wt.listing(cfg, q, a.task)
        elif a.action == "gc":
            body = wt.gc(cfg, q)
        else:
            if not a.name_arg:
                raise QueueError(f"usage: ccp wt {a.action} NAME", 2)
            name = a.name_arg
            if a.action == "remove":
                body = {"ok": True, "removed": name, "warnings": wt.remove(cfg, q, name)}
            elif a.action == "up":
                body = wt.up(cfg, q, name)
            elif a.action == "down":
                body = wt.down(cfg, q, name)
            else:
                body = wt.urls(cfg, q, name)
    except QueueError as e:
        if base_run and e.code < 128:  # §12.1: its own refusal; 128 + N is a signal to this ccp, as for a command
            print(f"ccp wt create: {e} (exit {wt.BASE_REFUSED}: ccp's own refusal, not its command's exit code)",
                  file=sys.stderr)
            return wt.BASE_REFUSED
        print(f"ccp wt {a.action}: {e}", file=sys.stderr)
        return e.code
    if isinstance(body, dict):
        for w in body.get("warnings") or []:
            print(f"warning: {w}", file=sys.stderr)
    print(json.dumps(body, indent=2, ensure_ascii=False))
    return 0


def cmd_wt_exec(a: argparse.Namespace, args: list[str]) -> int:
    """SPEC §12.1: run (or print) a worktree's own bin/ccp. It needs no plane.json, so a change the
    installed ccp cannot load can still be tried."""
    from ccp import wt  # noqa: PLC0415
    try:
        if a.print_path and args:
            raise QueueError("--print runs nothing: give no arguments after `--`", 2)
        exe = wt.own_ccp(None if a.name_arg is not None else config.find_root(a.root), a.name_arg)
    except QueueError as e:
        print(f"ccp wt exec: {e}", file=sys.stderr)
        return e.code
    except config.ConfigError as e:
        print(f"ccp wt exec: {e}", file=sys.stderr)
        return 2
    if a.print_path:
        print(exe)
        return 0
    return wt.exec_ccp(exe, args)


def cmd_auth(cfg: config.Config, a: argparse.Namespace) -> int:
    """SPEC §30: run plane.json auth_check.probes; exit 1 when one fails."""
    from ccp import wt  # noqa: PLC0415
    q = os.environ.get("QUEUE_ROOT")
    body = wt.auth_check(cfg, Path(q) if q and Path(q).is_dir() else None)
    if not (cfg.auth_check or {}).get("probes"):
        body["note"] = "plane.json declares no auth_check.probes"
    print(json.dumps(body, indent=2, ensure_ascii=False))
    return 0 if body["ok"] else 1


class _OwnArgs(argparse.ArgumentParser):
    """An action's parser that refuses an argument it does not take itself, with its own usage, rather than
    leaving it to the parent parser, whose refusal shows the whole command's usage."""

    def parse_known_args(self, args=None, namespace=None):  # noqa: ANN001, ANN201  (argparse's own signature)
        known, extra = super().parse_known_args(args, namespace)
        if extra:
            self.error(f"unrecognized arguments: {' '.join(extra)}")
        return known, extra


def _pr_number(raw: str) -> str:
    """`ccp pr`'s PR argument: the PR number, never a branch, so no call reaches the current branch's PR."""
    if not raw.isdigit() or int(raw) < 1:
        raise argparse.ArgumentTypeError(f"takes the PR number, not {raw!r}")
    return str(int(raw))


def _nonblank(raw: str) -> str:
    """`ccp verify`'s FILE and TASK: any value but a blank one, which no file or task could be."""
    if not raw.strip():
        raise argparse.ArgumentTypeError("takes a non-blank value, not " + repr(raw))
    return raw


def _full_sha(raw: str) -> str:
    """`ccp pr merge --head`: the PR's full head sha (SHA-1 or SHA-256, case-folded), never a short sha, a
    branch or anything else a `merge.command` template would take as given."""
    from ccp.wt import FULL_SHA_RE  # noqa: PLC0415
    if not FULL_SHA_RE.fullmatch(raw.lower()):
        raise argparse.ArgumentTypeError(f"takes the full head sha, not {raw!r}")
    return raw.lower()


def _body_text(path: str) -> str:
    """`--body-file`: the file's text, or stdin for `-`; a file that cannot be read is a usage error."""
    if path == "-":
        return sys.stdin.read()
    try:
        return Path(path).read_text()
    except OSError as e:
        raise QueueError(f"--body-file {path}: {e.strerror or e}", 2) from None


def cmd_pr(cfg: config.Config, a: argparse.Namespace) -> int:
    """SPEC §15.5, ADR-0040 D1: the PR-host interface for workers and the runner, each call given the PR
    number (open names the branch). Exit 1 on a host error, naming it; 2 on a usage error."""
    import dataclasses  # noqa: PLC0415
    from ccp import prhost, queue  # noqa: PLC0415
    try:
        if a.cmd == "open":
            body = _body_text(a.body_file)
            print(prhost.open(cfg, a.branch, queue.integration_branch(queue.root()), a.title, body))
        elif a.cmd == "view":
            facts = prhost.view(cfg, a.pr, with_body=True)
            if a.json:
                print(json.dumps(dataclasses.asdict(facts), indent=2, ensure_ascii=False))
            else:
                for k, v in dataclasses.asdict(facts).items():
                    if k != "body":
                        print(f"{k}: {'' if v is None else v}")
                if facts.body:
                    print(f"\n{facts.body}")
        elif a.cmd == "diff":
            sys.stdout.write(prhost.diff(cfg, a.pr))
        elif a.cmd == "edit":
            prhost.edit(cfg, a.pr, _body_text(a.body_file))
            print(f"PR #{a.pr}: body replaced")
        else:
            r = prhost.merge(cfg, a.pr, a.head, config_task(cfg, a.task))
            if not r.ok:
                why = " (a conflict with what merged since)" if r.conflict else ""
                print(f"ccp pr merge: PR #{a.pr} not merged{why}: {r.message}", file=sys.stderr)
                return 1
            print(f"PR #{a.pr}: merge at {a.head} accepted" + (f": {r.message}" if r.message else ""))
    except QueueError as e:
        print(f"ccp pr {a.cmd}: {e}", file=sys.stderr)
        return e.code
    except prhost.HostError as e:
        print(f"ccp pr {a.cmd}: {e}", file=sys.stderr)
        return 1
    return 0


def cmd_adr(cfg: config.Config, a: argparse.Namespace) -> int:
    """SPEC §6.6: the ADR tool. `ccp docs adr index|list` is the same command."""
    from ccp import adr  # noqa: PLC0415
    try:
        if a.action == "new":
            f = adr.new(cfg, " ".join(a.args))
            print(f"wrote {cfg.rel(f)} (status proposed); fill in its decisions, then `ccp adr status {f.name[:f.name.index('-')]} accepted`")
            return 0
        if a.action == "status":
            if len(a.args) != 2:
                raise adr.AdrError("usage: ccp adr status N STATUS [--note T]")
            r = adr.set_status(cfg, a.args[0], a.args[1], a.note)
            print(f"{r['path']}: status {r['status']}" + (f"; decisions: {', '.join(r['decisions'])}" if r.get("decisions") else ""))
            return 0
        if a.action == "decide":
            if len(a.args) != 3:
                raise adr.AdrError("usage: ccp adr decide N Dn STATE [--by REF] [--note T]")
            r = adr.decide(cfg, a.args[0], a.args[1], a.args[2], a.by, a.note)
            print(f"{r['path']}: {r['decision']} {r['state']}")
            return 0
        if a.action == "supersede":
            if len(a.args) != 2:
                raise adr.AdrError("usage: ccp adr supersede OLD NEW [--decisions D2,D4] [--by Dn] [--archive]")
            r = adr.supersede(cfg, a.args[0], a.args[1], a.decisions.split(",") if a.decisions else None, a.by, a.archive)
            print(f"{r['new']} supersedes {', '.join(r['supersedes'])}" + (f"; moved to {r['archived_to']}" if r["archived_to"] else ""))
            return 0
        if a.action == "migrate":
            if not a.markers:
                raise adr.AdrError("usage: ccp adr migrate --markers [--dry-run]")
            r = adr.migrate_markers(cfg, a.dry_run)
            for row in r["files"]:
                if row["changed"] or row.get("error"):
                    print(f"{'would rewrite' if a.dry_run else 'rewrote'} {row['path']}: {row['changed']} decision marker(s)"
                          + (f" — {row['error']}" if row.get("error") else ""))
            for path, dec in r["left"]:
                print(f"left      {path}: {dec} is one item of a list of other things; rewrite it by hand")
            print(f"{r['changed_files']} file(s), {r['changed_lines']} marker(s) {'to rewrite' if a.dry_run else 'rewritten'}"
                  + (f", {len(r['left'])} left" if r["left"] else ""))
            return 1 if r["errors"] else 0
    except adr.AdrError as e:
        print(f"ccp adr {a.action}: {e}", file=sys.stderr)
        return e.code
    except adr.ParseError as e:
        print(f"ccp adr {a.action}: {e}", file=sys.stderr)
        return 2
    if a.action == "check":
        if cfg.adr is None:
            print("ccp adr check: plane.json has no adr block (SPEC §6.1)", file=sys.stderr)
            return 2
        _, errs, warns = adr.analyse(cfg)
        code = _print_errs("adr", errs, "")
        for w in warns:
            print(f"  warning: {w}")
        return code
    if a.action == "index":
        if not cfg.adr or not cfg.adr.get("index"):
            print("ccp adr index: plane.json has no adr.index (SPEC §6.1)", file=sys.stderr)
            return 2
        if a.stdout:
            sys.stdout.write(adr.render_index(cfg))
        else:
            print(f"wrote {adr.write_index(cfg)}")
        return 0
    metas, errs = adr.load(cfg, getattr(a, "dir", None))
    if a.json:
        print(json.dumps({"adrs": [adr.public(m) for m in metas], "errors": errs}, indent=2, default=str))
    else:
        for m in metas:
            pts = m.get("review_points") if isinstance(m.get("review_points"), list) else []
            b = adr.built(m)
            print(f"{m.get('id', '?'):<9} {str(m.get('status') or '?'):<12} {str(m.get('date') or ''):<10} "
                  f"{str(m.get('title') or '')[:70]}" + ("  (archived)" if m.get("_archived") else "")
                  + (f"  [{', '.join(map(str, pts))}]" if pts else "")
                  + (f"  built {b[0]}/{b[1]}" if b and b[1] else "  all decisions retired" if b else ""))
    return 0


def cmd_architect(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import architect
    return architect.main(cfg, a)


def cmd_verify(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import verify
    return verify.main(cfg, a)


def cmd_health(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import health
    return health.main(cfg, a)


def _toolkit(fn, after=None) -> object:
    """Run a §10 toolkit command: JSON on stdout, then `after(body)`'s lines, if given, on stderr; a refusal on
    stderr with its exit code."""
    def run(cfg: config.Config, a: argparse.Namespace) -> int:
        try:
            out = fn(cfg, a)
        except QueueError as e:
            print(f"ccp {a.group}: {e}", file=sys.stderr)
            return e.code
        body, code = out if isinstance(out, tuple) else (out, 0)
        for w in body.get("warnings") or []:
            print(f"warning: {w}", file=sys.stderr)
        print(json.dumps(body, indent=2, ensure_ascii=False))
        sys.stdout.flush()  # before the `after` lines, so they end the output when both streams share a pipe
        for line in after(body) if after else []:
            print(line, file=sys.stderr)
        return code
    return run


def _lifecycle(cfg: config.Config, a: argparse.Namespace):
    from ccp import lifecycle
    if a.cmd == "claim":
        return lifecycle.claim(cfg, a.task, a.holder)
    if a.cmd == "worktree":
        return lifecycle.runner_worktree(cfg, a.runner)
    if a.cmd == "rotation-due":
        return lifecycle.rotation_check(a.holder)
    if a.cmd == "prefer":
        a.board_dirty = bool(a.tasks) or a.clear  # §28: a set or a clear changes the Now panel
        return lifecycle.prefer(cfg, a.tasks, (a.reason or "").strip(), a.clear)
    if a.cmd == "hold":
        a.board_dirty = a.task is not None or a.clear is not None  # §28: the Now panel shows holds
        return lifecycle.hold(cfg, a.task, (a.reason or "").strip(), a.clear)
    if a.cmd == "release":
        return lifecycle.release(cfg, a.task, (a.reason or "").strip(), a.keep_branch)
    if a.cmd == "sign-off":
        return lifecycle.sign_off(cfg, a.task, a.stage, a.by or "", a.words or "", a.head, a.at, a.revoke,
                                  a.follow_up)
    if a.cmd == "ruling":
        return lifecycle.ruling(cfg, a.task, a.words or "", a.check)
    if a.cmd == "follow-up":
        from ccp import followups, queue  # noqa: PLC0415
        by = queue.lead_actor("ccp tasks follow-up")
        kind, value = next((k, v) for k, v in (("task", a.task), ("proposal", a.proposal), ("drop", a.drop))
                           if v is not None)
        return followups.decide(queue.root(), cfg, a.follow_up, kind, value, by)
    if a.cmd == "drop":
        return lifecycle.drop(cfg, a.task, (a.reason or "").strip())
    if a.cmd == "phase":
        return lifecycle.phase(cfg, a.task, a.phase, a.note or "")
    if a.cmd == "submit":
        from ccp import submit  # noqa: PLC0415
        return submit.submit(cfg, a.task)
    if a.cmd in ("wait", "resume"):
        return lifecycle.wait(cfg, a.task, "set" if a.cmd == "wait" else "clear", a.reason,
                              getattr(a, "until", None), a.detail, getattr(a, "quota_class", None))
    if a.cmd == "sync":
        body = lifecycle.sync(cfg, a.dry_run)
        a.board_dirty = bool(body["changed"]) and not a.dry_run  # §28.3: the board follows a sync that wrote
        return body
    return lifecycle.close(cfg, a.task, a.pr, a.summary or "")


def _est_queue(what: str) -> Path | None:
    q = os.environ.get("QUEUE_ROOT")
    if q and Path(q).is_dir():
        return Path(q)
    print(f"ccp {what}: set QUEUE_ROOT to this project's runtime queue (SPEC §26.5)", file=sys.stderr)
    return None


def cmd_tasks_estimate(cfg: config.Config, a: argparse.Namespace) -> int:
    """§26: `tasks estimate ID --baseline`, `--all --baseline`, `show ID`. Advisory records only."""
    from ccp import estimate  # noqa: PLC0415
    q = _est_queue("tasks estimate")
    if q is None:
        return 2
    args = list(a.args or [])
    if args[:1] == ["show"]:
        if len(args) != 2:
            print("ccp tasks estimate show: give one task id", file=sys.stderr)
            return 2
        try:
            tid = str(config_task(cfg, args[1]))
        except QueueError as e:
            print(f"ccp tasks estimate: {e}", file=sys.stderr)
            return 2
        from ccp import calibrate  # noqa: PLC0415  (phase D: raw and calibrated)
        rs = estimate.rows(q, tid)
        cal = calibrate.model(q)
        if a.json:
            print(json.dumps({"task_id": tid, "rows": rs, "latest": {s: estimate.latest(rs, s) for s in
                                                                    (*estimate.SOURCES, "actual")},
                              "calibrated": {s: estimate.latest(rs, s, calibrated=True, cal=cal) for s in estimate.SOURCES}},
                             indent=2))
        else:
            print(estimate.show_text(tid, rs, cal))
        return 0
    if a.all == bool(args):
        print("ccp tasks estimate: give one task id, or --all", file=sys.stderr)
        return 2
    if not a.baseline:
        return _tasks_estimate_agent(cfg, q, a, args)
    try:
        body = estimate.estimate_tasks(cfg, q, None if a.all else args, a.dry_run, a.force)
    except QueueError as e:
        print(f"ccp tasks estimate: {e}", file=sys.stderr)
        return e.code
    a.board_dirty = bool(body["written"])
    if a.json:
        print(json.dumps(body, indent=2, ensure_ascii=False))
        return 0
    for r in body["tasks"]:
        print(f"{r['task_id']}: {r['action']} ({r['reason']})" + (f"\n  {estimate.row_text(r['row'])}" if r.get("row") else ""))
    print(f"{body['written']} row(s) written" + (" (dry run: nothing written)" if a.dry_run else ""))
    return 0


def _tasks_estimate_agent(cfg: config.Config, q: Path, a: argparse.Namespace, args: list[str]) -> int:
    """§26.3 phase B: the estimator seat (ccp/estimator.py). Advisory rows only."""
    from ccp import estimator  # noqa: PLC0415
    from ccp.queue import lib  # noqa: PLC0415
    who = a.actor if a.actor in lib.ACTORS else "system"  # an actor the audit and the ledger would refuse falls back
    if a.print_prompt:
        if len(args) != 1:
            print("ccp tasks estimate --print-prompt: give one task id", file=sys.stderr)
            return 2
        try:
            sys.stdout.write(estimator.prompt_for(cfg, q, args[0]))
        except QueueError as e:
            print(f"ccp tasks estimate: {e}", file=sys.stderr)
            return e.code
        return 0
    if a.max < 1:
        print("ccp tasks estimate: --max must be at least 1", file=sys.stderr)
        return 2
    if a.detach:
        if args or a.dry_run:
            print("ccp tasks estimate --detach: only with --all, and not with --dry-run", file=sys.stderr)
            return 2
        if estimator.running(q):
            print("ccp tasks estimate: an estimator batch is already running", file=sys.stderr)
            return 3
        body = estimator.spawn(cfg, q, a.max, who)
        print(json.dumps(body, indent=2) if a.json else f"started {body['run_id']} in the background; log {body['log']}")
        return 0
    try:
        body = estimator.run(cfg, q, None if a.all else args, a.max, a.dry_run, a.force, who, a.run_id)
    except QueueError as e:
        print(f"ccp tasks estimate: {e}", file=sys.stderr)
        return e.code
    a.board_dirty = bool(body.get("written"))
    print(json.dumps(body, indent=2, ensure_ascii=False) if a.json else estimator.run_text(body))
    return 3 if not body.get("ok") else 1 if body.get("failed") else 0


def config_task(cfg: config.Config, task: str) -> str:
    from ccp.queue import task_meta  # noqa: PLC0415
    return str(task_meta(cfg, task)["task_id"])


def cmd_forecast(cfg: config.Config, a: argparse.Namespace) -> int:
    """§26.4 phase C: the review point's and the backlog's completion, tokens, cost and weekly %."""
    from ccp import forecast  # noqa: PLC0415
    q = _est_queue("forecast")
    if q is None:
        return 2
    f = forecast.run(cfg, q, a.point)
    if a.json:
        print(json.dumps(f, indent=2))
    else:
        print(forecast.text(f, "backlog" if a.backlog else "point" if a.point else None))
    return 0


def cmd_estimate(cfg: config.Config, a: argparse.Namespace) -> int:
    """§26.6: `estimate accuracy [--json]`, `estimate calibration [--json]`, `estimate backfill [--dry-run] [--json]`."""
    from ccp import estimate  # noqa: PLC0415
    q = _est_queue("estimate")
    if q is None:
        return 2
    if a.action == "accuracy":
        acc = estimate.accuracy(estimate.all_rows(q))
        print(json.dumps(acc, indent=2) if a.json else estimate.accuracy_text(acc))
        return 0
    if a.action == "calibration":
        from ccp import calibrate  # noqa: PLC0415
        m = calibrate.model(q)
        print(json.dumps(calibrate.summary(m), indent=2) if a.json else calibrate.text(m))
        return 0
    body = estimate.backfill(cfg, q, a.dry_run)
    a.board_dirty = not a.dry_run and bool(body["baselines"] or body["actuals"])
    if a.json:
        print(json.dumps(body, indent=2))
        return 0
    print(f"{body['tasks']} completed task(s) with a wall time: {body['baselines']} baseline(s) and {body['actuals']} actual "
          f"row(s) {'to write' if a.dry_run else 'written'}; {body['kept']} already estimated; {body['no_pool']} with "
          f"no earlier task to compare with" + (" (dry run: nothing written)" if a.dry_run else ""))
    print(estimate.accuracy_text(body["accuracy"]))
    return 0


def cmd_tasks_follow_ups(cfg: config.Config, a: argparse.Namespace) -> int:
    """§13.4, ADR-0044 D4: one line per follow-up (all, or with --open the undecided), then how many are open;
    --json the list."""
    from ccp import followups, queue  # noqa: PLC0415
    try:
        records = runs.all_runs(queue.root())
    except QueueError as e:
        print(f"ccp tasks: {e}", file=sys.stderr)
        return e.code
    rows = followups.listing(records, a.open)
    if a.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0
    for r in rows:
        print(followups.line(r))
    print(f"{len(followups.undecided(records))} open")
    return 0


def cmd_tasks_orphans(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import health  # noqa: PLC0415
    return health.orphans_main(cfg, a)


def cmd_tasks_backfill(cfg: config.Config, a: argparse.Namespace) -> int:
    """§22.6: one line per done task without a point (task, point, evidence), then the counts; --json the body."""
    from ccp import backfill  # noqa: PLC0415
    try:
        body = backfill.backfill(cfg, a.dry_run)
    except QueueError as e:
        print(f"ccp tasks: {e}", file=sys.stderr)
        return e.code
    for w in body.get("warnings") or []:
        print(f"warning: {w}", file=sys.stderr)
    if a.json:
        print(json.dumps(body, indent=2, ensure_ascii=False))
        return 0
    for r in body["tasks"]:
        if r.get("how") == "log":
            ev = f"log: {r['log']}" + (f"; the ledger says {r['ledger_says'] or 'nothing'}" if "ledger_says" in r else "")
        elif r.get("spawn_at"):
            ev = f"{r['how']}: spawn {r['spawn_at']}" + (f", scope {r['scope_hit']}" if r.get("scope_hit") else ", not in scope")
        else:
            ev = r.get("why") or ""
        tail = f" [not stamped: {r['why']}]" if r["action"] == "skip" else ""
        print(f"{r['task_id']} -> {r['review_point'] or '-'}  (claim {r['claim_at'] or '?'} from {r['claim_from']}; {ev}){tail}")
    counts = ", ".join(f"{k} {v}" for k, v in body["counts"].items()) or "none"
    print(f"\n{len(body['tasks'])} done tasks without a review point: {counts}. Already set: {body['already_set']}. "
          f"To stamp: {body['to_stamp']}; not an accepted review point (ids.review_point.pattern, or the register once it exists): {body['skipped_pattern']}.")
    if body["written"]:
        print(f"Written (working tree only, nothing committed): {len(body['written'])} files. Review the diff, then "
              f"commit them as one change:\n  {body['commit']}")
    elif not a.dry_run:
        print("Nothing written.")
    return 0


def _rp_line(g: dict) -> str:
    st = g.get("status") or ("not in the register" if not g.get("in_register") else "?")
    o = g.get("open") or {}
    opn = ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in o.items() if v) or "none open"
    dates = " ".join(x for x in (f"opened {g['opened']}" if g.get("opened") else "",
                                 f"closed {g['closed']}" if g.get("closed") else "") if x)
    return (f"{'*' if g.get('current') else ' '} {g['id']:<5} {str(g.get('name') or '–')[:40]:<40} {st:<8} "
            f"{g['done']}/{g['tasks']} done, {opn}{'  ' + dates if dates else ''}{'  (runner)' if g.get('runner') else ''}")


def cmd_review_points(cfg: config.Config, a: argparse.Namespace) -> int:
    """§22: the review-point register: list, show, tag, migrate."""
    from ccp import reviewpoints as rp  # noqa: PLC0415
    action = a.action or "list"
    if action in ("tag", "migrate"):
        try:
            if action == "tag":
                body = rp.tag(cfg, a.point or "", a.ids, a.from_work, a.dry_run)
            else:
                if not (a.from_ and a.to):
                    print("ccp review-points migrate: needs --from OLD --to R<n>", file=sys.stderr)
                    return 2
                body = rp.migrate(cfg, a.from_, a.to, a.dry_run, a.merge)
        except (rp.RegisterError, QueueError) as e:
            print(f"ccp review-points: {e}", file=sys.stderr)
            return e.code
        a.board_dirty = not a.dry_run and bool(body.get("written") or (body.get("queue") or {}).get("written"))
        for w in body.get("warnings") or []:
            print(f"warning: {w}", file=sys.stderr)
        if a.json:
            print(rp.dumps(body))
            return 0
        if action == "tag":
            for r in body["tasks"]:
                print(f"{r['action']:<8} {r['task_id']}  ({r['status']})")
        else:
            print(f"{len(body['tasks'])} task file(s) carry review_point: {body['from']} -> {body['to']}"
                  + ("" if not body["tasks"] else ": " + ", ".join(refs.ids(cfg).task_number(r["task_id"]) for r in body["tasks"])))
            qb = body.get("queue")
            if qb:
                wj = qb["work_json"]
                print(f"queue {qb['path']}: work.json review_point {wj['review_point'] or '–'}"
                      + (f" -> {body['to']}" if wj["change"] else " (unchanged)")
                      + f"; ledger: {qb['ledger']['events']} runner event(s) name {body['from']} (history, not rewritten"
                      + ("; a rename event maps them" if qb["ledger"]["events"] or wj["change"] else "") + ")")
            if body.get("product_log"):
                pl = body["product_log"]
                print(f"product log {pl['path']}: {pl['tasks']} close entr{'y' if pl['tasks'] == 1 else 'ies'} name "
                      f"{body['from']} (history, not rewritten)")
        if a.dry_run:
            print("Dry run: nothing written.")
        elif body.get("written"):
            print(f"Written (working tree only, nothing committed): {len(body['written'])} file(s). Review the diff, "
                  f"then commit them as one change:\n  {body['commit']}")
        else:
            print("No task file to change.")
        return 0
    from ccp.queue import load_work  # noqa: PLC0415
    entries, errs = rp.load(cfg)
    q = os.environ.get("QUEUE_ROOT")
    work = load_work(Path(q)) if q and Path(q).is_dir() else {}
    groups = rp.summary(rp.task_rows(tasklog.load(cfg)), work, entries, tasklog.in_scope, refs.ids(cfg))
    if action == "show":
        g = next((x for x in groups if x["id"] == a.point), None)
        if g is None:
            print(f"ccp review-points show: no review point {a.point!r} in the register or on any task", file=sys.stderr)
            return 2
        if a.json:
            print(rp.dumps(g))
            return 0
        print(_rp_line(g).strip())
        if g.get("goal"):
            print("\n" + "\n".join("  " + x for x in str(g["goal"]).splitlines()))
        print(f"\nOpen ({len(g['open_ids'])}): {', '.join(g['open_ids']) or 'none'}")
        print(f"Done: {g['done']} of {g['tasks']}" + (f"; {g['dropped']} dropped" if g["dropped"] else ""))
        return 0
    if a.json:
        print(rp.dumps({"register": cfg.rel(rp.path(cfg)), "exists": entries is not None, "errors": errs,
                        "review_points": groups}))
        return 1 if errs else 0
    for w in rp.notes(cfg, entries):
        print(f"warning: {w}", file=sys.stderr)
    for g in groups:
        print(_rp_line(g))
    if not groups:  # §22.1: review points are optional; a fresh product has none, and says so
        print(f"no review points (register {cfg.rel(rp.path(cfg))}" + (")" if entries is not None else ": absent)"))
    for e in errs:
        print(f"  problem: {e}")
    return 1 if errs else 0


def _prompt(cfg: config.Config, a: argparse.Namespace):
    from ccp import prompt
    return prompt.build(cfg, a)


def cmd_prompt(cfg: config.Config, a: argparse.Namespace) -> int:
    """`ccp prompt <phase> <task>`, or `ccp prompt env <worktree>`: the dry render of `prompts.worker_env`
    (SPEC §13.3), plain lines on stdout, nothing written and no board refresh; or `ccp prompt render <phase>`:
    the phase's prompt with `{name}` placeholder values, on stdout, reading no task and writing nothing (SPEC §13.2);
    `--on` is render's only, refused with any other phase (exit 2)."""
    if a.on and a.phase != "render":
        print("ccp prompt: --on is render's only", file=sys.stderr)
        return 2
    if a.phase not in ("env", "render"):
        return _toolkit(_prompt)(cfg, a)
    from ccp import prompt  # noqa: PLC0415
    a.read_only = True
    if a.phase == "render":
        try:
            text = prompt.render_placeholders(a.task, a.on or ())
        except QueueError as e:
            print(f"ccp prompt: {e}", file=sys.stderr)
            return e.code
        sys.stdout.write(text)
        return 0
    try:
        text = prompt.env_lines(cfg, a.task)
    except QueueError as e:
        print(f"ccp prompt: {e}", file=sys.stderr)
        return e.code
    if not text:
        print("ccp prompt: plane.json names no prompts.worker_env: its workers get no environment file (SPEC §13.3)",
              file=sys.stderr)
    sys.stdout.write(text)
    return 0


def _report(cfg: config.Config, a: argparse.Namespace):
    from ccp import report
    return report.submit(cfg, a.run_id, a.file)


def _runs_gc(cfg: config.Config, a: argparse.Namespace):
    from ccp import runs
    body = runs.gc(cfg, a.dry_run)
    a.board_dirty = bool(body["abandoned"]) and not a.dry_run  # §28: the Seats table follows
    return body


def _suite_list(cfg: config.Config, a: argparse.Namespace):
    from ccp import suite
    return suite.listing(cfg, a)


def cmd_suite_wait(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import suite  # noqa: PLC0415
    return suite.main_wait(cfg, a)


def cmd_suite_affected(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import suite  # noqa: PLC0415
    return suite.main_affected(cfg, a)


def _mutate_lines(body: dict) -> list[str]:
    from ccp import mutate  # noqa: PLC0415
    return mutate.lines(body)


def _mutate(cfg: config.Config, a: argparse.Namespace):
    from ccp import mutate, wt  # noqa: PLC0415
    return mutate.run(cfg, wt._queue_root(), a.run, a.test, a.mutant or [], reverts=a.revert or [],
                      mutant_files=a.mutant_file or [], together=a.together)


def _plane(cfg: config.Config, a: argparse.Namespace):
    from ccp import plane
    return {"propose": plane.propose, "triage": plane.triage, "built": plane.built, "list": plane.listing,
            "check": plane.check}[a.cmd](cfg, a)


def _upgrade(cfg: config.Config, a: argparse.Namespace):
    from ccp import upgrade
    return {"notes": upgrade.notes, "status": upgrade.status, "decline": upgrade.decline,
            "take": upgrade.take}[a.cmd](cfg, a)


def cmd_agent(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import plane
    print(json.dumps(plane.agent_hook(cfg, a.action, plane.read_stdin())))
    return 0  # a hook never fails the agent it watches


def _adr_index_list(actions: argparse._SubParsersAction) -> None:  # noqa: SLF001  (argparse's own type)
    """`ccp adr index|list` and their alias `ccp docs adr index|list`: each action's own flags (SPEC §6.6)."""
    actions.add_parser("index", help="regenerate the ADR index") \
        .add_argument("--stdout", action="store_true", help="index: print instead of writing")
    p = actions.add_parser("list", help="every ADR's frontmatter")
    p.add_argument("--json", action="store_true", help="list: JSON")
    p.add_argument("--dir", help="list: the ADR directory (default: plane.json adr.dir, else docs/adr)")


def build_parser() -> argparse.ArgumentParser:
    # No abbreviations of --root: `ccp suite run`'s `--` split reads the words past it (§14.1).
    ap = argparse.ArgumentParser(prog="ccp", description="Control-plane product tool (SPEC §8)", allow_abbrev=False)
    ap.add_argument("--root", help="product checkout (default: $CCP_ROOT, else the git toplevel here)")
    sub = ap.add_subparsers(dest="group", required=True)

    t = sub.add_parser("tasks", help="the durable task log").add_subparsers(dest="cmd", required=True)
    p = t.add_parser("list", help="every task, in number order")
    p.add_argument("--status")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_tasks_list)
    p = t.add_parser("next", help="lowest pending task whose dependencies are done (exit 3: none; "
                                  "exit 4: an architect pass or triage is overdue; exit 7: the runner "
                                  "holds what it can, carry on with it, SPEC §16.3; exit 2: no gate lane, §14.1)")
    p.add_argument("--scope", help="comma-separated task ids or NNNN numbers; only these are candidates")
    p.add_argument("--json", action="store_true")
    p.add_argument("--allow-overdue", metavar="REASON",
                   help="override an exit-4 block once; recorded as a friction note (SPEC §19.6)")
    p.add_argument("--explain", action="store_true",
                   help="also list the full ranked queue on stderr, held tasks marked (SPEC §10.4)")
    p.add_argument("--holder", metavar="SLOT",
                   help="the asking runner's slot: exit 3 records a runner/starved event (SPEC §23.2, §27.1)")
    p.set_defaults(fn=cmd_tasks_next)
    p = t.add_parser("check", help="validate the log and the index")
    p.add_argument("--lease", action="store_true",
                   help="only this: fail on an edit on the integration branch to the file of a task with a live "
                        "lease, since its claim (needs QUEUE_ROOT, SPEC §10.5)")
    p.add_argument("--staged", action="store_true",
                   help="with --lease: judge the staged change instead, when HEAD is on the integration branch "
                        "(the commit hook)")
    p.add_argument("--closed-points", action="store_true",
                   help="also fail on a review point the register records closed while a follow-up of one of its "
                        "tasks is undecided (reads QUEUE_ROOT; without it, a note; SPEC §22.2)")
    p.add_argument("--stale", action="store_true",
                   help="name each task not yet done whose Context was measured before commits that changed its "
                        "paths, in place of the other warnings, which count them (with no other flag; SPEC §21.1)")
    p.set_defaults(fn=cmd_tasks_check)
    p = t.add_parser("dry-run", help="run each dod_check step that is one backticked command, through bash -c, at the "
                                     "integration tip in a temporary worktree, and print what it printed (SPEC §21.1; "
                                     "needs QUEUE_ROOT; exit 2: --here with --write, or no such check; exit 3: the task "
                                     "is done, dropped or, without --here, claimed)")
    p.add_argument("task", help="a task id or NNNN")
    p.add_argument("--write", action="store_true",
                   help="write each run check's dry-run record into the task file, replacing the one there")
    p.add_argument("--check", metavar="CHECK_ID", help="run only this dod_check")
    p.add_argument("--here", action="store_true",
                   help="run the steps in this checkout at its HEAD and write nothing; takes a claimed task, so its "
                        "worker runs a check as the dry run does")
    p.set_defaults(fn=cmd_tasks_dry_run)
    p = t.add_parser("checks", help="a task's dod_checks in the checkout, each id with where it runs: its `runs_on` "
                                    "value, null (- in text) for the workers' (SPEC §5.5; exit 2: no such task)")
    p.add_argument("task", help="a task id or NNNN")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_tasks_checks)
    p = t.add_parser("index", help="regenerate INDEX.yaml")
    p.add_argument("--stdout", action="store_true", help="print instead of writing")
    p.set_defaults(fn=cmd_tasks_index)
    life = _toolkit(_lifecycle)
    p = t.add_parser("prefer", help="the lead names the runner's next tasks, in order: `tasks next` returns the first "
                                    "ready one; its claim removes only that one, and a new list replaces the old. "
                                    "No arguments: show it (SPEC §10.4)")
    p.add_argument("tasks", nargs="*", metavar="task", help="task ids or NNNN, in the order wanted")
    p.add_argument("--reason", help="one line: why these tasks next")
    p.add_argument("--clear", action="store_true", help="remove the list")
    p.set_defaults(fn=life)
    p = t.add_parser("hold", help="the lead holds a task back: `tasks next` passes over it (a preference or a "
                                  "refactor too) until --clear. No arguments: list the holds (SPEC §10.4)")
    p.add_argument("task", nargs="?", help="task id or NNNN")
    p.add_argument("--reason", help="one line: why it waits")
    p.add_argument("--clear", metavar="ID", help="lift the hold on ID")
    p.set_defaults(fn=life)
    p = t.add_parser("sign-off", help="the lead records the operator's sign-off on a task that declares sign_off: "
                                      "who, the words and the head it covers, in the ledger. claim needs a brief "
                                      "one; close needs every declared one, a build one at the head it merges "
                                      "(SPEC §3.5). `--by director` records the director's, as delegated and within its "
                                      "grant at the integration tip (§3.7); `--revoke` records the operator's "
                                      "reversal of a delegated one")
    p.add_argument("task", help="task id or NNNN")
    p.add_argument("--stage", choices=("brief", "build"), help="which sign-off (default: the one the task declares; "
                                                               "required with --revoke)")
    p.add_argument("--by", required=True, help="who signed: the operator's id, or `director` (its one spelling); "
                                               "`operator` with --revoke")
    p.add_argument("--words", required=True, help="what they signed with, one line")
    p.add_argument("--head", "--from", dest="head", help="the commit it covers (default: brief, the task file's last "
                                                       "commit; build, the verified head)")
    p.add_argument("--at", help="when the operator gave a sign-off that could not be recorded then (YYYY-MM-DD, a "
                                "UTC date, or an RFC 3339 time with its offset): kept as signed_at")
    p.add_argument("--revoke", action="store_true", help="revoke the stage's delegated sign-off, on the operator's own "
                                                         "word: `--stage S --by operator --words ...`")
    p.add_argument("--follow-up", dest="follow_up", metavar="TASK_ID", help="with --revoke, for a done task: the pending "
                   "task in the task log at the integration tip that changes what the revoked text allowed")
    p.set_defaults(fn=life)
    p = t.add_parser("ruling", help="the lead records a ruling it gave a runner by message, in the ledger: its id "
                                    "`<task_id>-r<n>` (printed) is what a verdict cites as the ruling of a check "
                                    "it holds as_written: false (SPEC §17.5, §15.4)")
    p.add_argument("task", help="task id or NNNN")
    p.add_argument("--words", required=True, help="the ruling, as the lead gave it, one line")
    p.add_argument("--check", help="the dod_check id the ruling concerns")
    p.set_defaults(fn=life)
    p = t.add_parser("follow-up", help="the lead records what became of a worker report's follow-up: a task in the "
                                       "log at the integration tip, a plane proposal, or dropped with a reason; run "
                                       "again, it replaces the outcome (SPEC §13.4; needs QUEUE_ROOT)")
    p.add_argument("follow_up", metavar="RUN_ID#N", help="the follow-up's id (`ccp tasks follow-ups` lists them)")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--task", help="a task id or NNNN in the task log at origin/<integration branch>, of any status")
    g.add_argument("--proposal", help="a plane proposal's id (plane/proposals.jsonl)")
    g.add_argument("--drop", metavar="REASON", help="why the work is not worth doing")
    p.set_defaults(fn=life)
    p = t.add_parser("follow-ups", help="worker follow-ups across tasks, one line each with its outcome or `open`, "
                                        "then how many are open (SPEC §13.4; needs QUEUE_ROOT)")
    p.add_argument("--open", action="store_true", help="only those with no outcome")
    p.add_argument("--json", action="store_true", help="the list as JSON")
    p.set_defaults(fn=cmd_tasks_follow_ups)
    p = t.add_parser("claim", help="lease a task, make its worktree, record it (SPEC §10.5; needs QUEUE_ROOT)")
    p.add_argument("task", help="task id or NNNN")
    p.add_argument("--holder", default="runner", help="the claiming runner's slot (SPEC §16.4; required with "
                                                       "several runners)")
    p.set_defaults(fn=life)
    p = t.add_parser("rotation-due", help="whether a runner slot's rotation is due, by the rule claim enforces: "
                                          "JSON with `due` (SPEC §10.2 step 4, §18.2; needs QUEUE_ROOT)")
    p.add_argument("--holder", default="runner", help="the runner's slot (SPEC §16.4; required with several runners)")
    p.set_defaults(fn=life)
    p = t.add_parser("worktree", help="a runner's own merge worktree, made when missing (SPEC §12.1, §16.5)")
    p.add_argument("--runner", metavar="SLOT", help="the runner's slot (required with several runners; without "
                                                    "it, the one runner's derived worktree, §12.1)")
    p.set_defaults(fn=life)
    p = t.add_parser("release", help="undo a claim taken too early: a leased task with no run goes back to pending, "
                                     "its lease and wait cleared; its worktree is kept (SPEC §10.4)")
    p.add_argument("task", help="task id or NNNN")
    p.add_argument("--reason", required=True, help="one line: why the claim is undone")
    p.add_argument("--keep-branch", action="store_true",
                   help="release a claimed task whose runs are all closed, keeping its branch and PR for a later "
                        "claim to resume on (SPEC §10.5)")
    p.set_defaults(fn=life)
    p = t.add_parser("drop", help="settle a task its file marks dropped while it was in flight (its PR not merged): "
                                  "runs abandoned, lease and wait cleared, out of work.json (SPEC §10.4)")
    p.add_argument("task", help="task id or NNNN")
    p.add_argument("--reason", required=True, help="one line: why it was dropped")
    p.set_defaults(fn=life)
    p = t.add_parser("phase", help="a phase change with no run of its own (operator step, merging)")
    p.add_argument("task")
    p.add_argument("phase")
    p.add_argument("--note")
    p.set_defaults(fn=life)
    p = t.add_parser("submit", help="formal-submit, the standing DoD's checklist before the verify: exit 4 naming "
                                    "each failed item, else the task moves to submitted (SPEC §15.1; needs QUEUE_ROOT)")
    p.add_argument("task", help="task id or NNNN")
    p.set_defaults(fn=life)
    for name, hlp in (("wait", "set waiting_on (through set-waiting-on.sh)"), ("resume", "clear waiting_on")):
        p = t.add_parser(name, help=hlp)
        p.add_argument("task")
        p.add_argument("reason", help="wait: why (quota, operator_decision, operator_step, design_seat, …); resume: what cleared it")
        if name == "wait":
            p.add_argument("--until", help="RFC3339 planned resume")
            p.add_argument("--quota-class", choices=("session", "credit"), help="a quota wait's class (§23.6)")
        p.add_argument("--detail")
        p.set_defaults(fn=life)
    p = t.add_parser("close", help="merge-ok, the pinned merge, the reconcile, the queue: one step (SPEC §10.5)")
    p.add_argument("task")
    p.add_argument("--pr", required=True)
    p.add_argument("--summary", help="one line for the product log (reconcile.log)")
    p.set_defaults(fn=life)
    p = t.add_parser("sync", help="the queue follows the task log: a done or dropped task's queue file loses its "
                                  "wait and lease and takes the durable status (SPEC §4, §10.4). A task leased "
                                  "mid-flight is skipped: close it, or release it, first")
    p.add_argument("--dry-run", action="store_true", help="print the planned changes, write nothing")
    p.set_defaults(fn=life)
    p = t.add_parser("orphans", help="the integration branch's commits since a ref that no task covers: not a task's "
                                     "merge or reconcile, not named in a task's covers:, changing more than the task "
                                     "log. Exit 1 when it lists one (SPEC §10.7)")
    p.add_argument("--since", required=True, help="the ref to list from (its own commit is not listed)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_tasks_orphans)
    p = t.add_parser("backfill-review-points",
                     help="stamp review_point into done tasks closed before close stamped it, from the queue's runner "
                          "history; working tree only, never overwrites (SPEC §22.6; needs QUEUE_ROOT)")
    p.add_argument("--dry-run", action="store_true", help="print task -> point with the evidence, write nothing")
    p.add_argument("--json", action="store_true", help="the full plan as JSON")
    p.set_defaults(fn=cmd_tasks_backfill)
    p = t.add_parser("estimate", help="advisory estimates (SPEC §26.3; needs QUEUE_ROOT): ID | --all [--max N] (the "
                                      "estimator seat) | ID --baseline | --all --baseline | show ID. A row is written when "
                                      "the task changed or a dependency merged")
    p.add_argument("args", nargs="*", help="a task id or NNNN; or `show ID`")
    p.add_argument("--baseline", action="store_true", help="the reference-class baseline (no LLM); without it, the "
                                                             "estimator seat (headless Sonnet, phase B)")
    p.add_argument("--all", action="store_true", help="every open task that needs a new row")
    p.add_argument("--max", type=int, default=10, help="the estimator: at most this many tasks per batch (default 10)")
    p.add_argument("--detach", action="store_true", help="the estimator, --all: run in the background and return")
    p.add_argument("--print-prompt", action="store_true", help="the estimator: print the prompt for one task, call nothing")
    p.add_argument("--run-id", help=argparse.SUPPRESS)
    p.add_argument("--actor", help=argparse.SUPPRESS)
    p.add_argument("--force", action="store_true", help="write a row even when the latest still stands")
    p.add_argument("--dry-run", action="store_true", help="say what would be written, write nothing")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_tasks_estimate)

    p = sub.add_parser("estimate", help="estimates against actuals (SPEC §26.6; needs QUEUE_ROOT): accuracy | calibration "
                                        "| backfill")
    p.set_defaults(fn=cmd_estimate)
    es = p.add_subparsers(dest="action", required=True, parser_class=_OwnArgs)
    for action, text in (("accuracy", "The accuracy panel"),
                         ("calibration", "The calibration factors and rolling check (§26.6)")):
        es.add_parser(action, help=text).add_argument("--json", action="store_true")
    p = es.add_parser("backfill", help="Baselines and actuals for merged tasks (§26.3)")
    p.add_argument("--dry-run", action="store_true", help="backfill: say what would be written, write nothing")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("forecast", help="when the review point and the backlog finish, their tokens, cost and weekly %% "
                                        "(P50/P90, advisory; SPEC §26.4; needs QUEUE_ROOT)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--point", metavar="R<n>", help="this review point only (default: the runner's)")
    g.add_argument("--backlog", action="store_true", help="the whole open backlog only")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_forecast)

    p = sub.add_parser("review-points", help="the review-point register (SPEC §22): list | show R<n> | tag R<n> IDS "
                                             "| migrate --from OLD --to R<n>")
    p.add_argument("action", nargs="?", choices=("list", "show", "tag", "migrate"), default="list")
    p.add_argument("point", nargs="?", help="show, tag: the review point (R<n>)")
    p.add_argument("ids", nargs="*", help="tag: task ids or NNNN")
    p.add_argument("--from-work", action="store_true", help="tag: also every task in work.json's scope (needs QUEUE_ROOT)")
    p.add_argument("--from", dest="from_", help="migrate: the old point's name (for example PM)")
    p.add_argument("--to", help="migrate: the register's R<n> it becomes")
    p.add_argument("--merge", action="store_true", help="migrate: rename into a point tasks already carry")
    p.add_argument("--dry-run", action="store_true", help="tag, migrate: say what would change, write nothing")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_review_points)

    p = sub.add_parser("prompt", help="render a worker's prompt, audit it, open its run (SPEC §13.2; needs QUEUE_ROOT); "
                                      "`ccp prompt env <worktree>` prints the worker_env lines a worktree's workers "
                                      "would get, opening nothing (SPEC §13.3); `ccp prompt render <phase>` prints a "
                                      "phase's prompt with placeholder values, writing nothing (SPEC §13.2)")
    p.add_argument("phase", choices=(*runs.PHASES, "env", "render"))
    p.add_argument("task", help="task id or NNNN; for env, the worktree (its path or its recorded name); "
                                "for render, the phase")
    p.add_argument("--on", action="append", metavar="SECTION",
                   help="render only: switch a template section on (every section is off otherwise); repeatable")
    p.add_argument("--pr")
    p.add_argument("--head", help="the PR head this run works on (every phase but implement)")
    p.add_argument("--base", help="implement: the integration sha the branch starts from (default origin's)")
    p.add_argument("--worktree", help="the task worktree (default: worktrees.dir/impl-NNNN)")
    p.add_argument("--note", help="at most 4000 characters of runner text for this run (ruling: the lead's ruling)")
    p.add_argument("--note-file", metavar="PATH", help="the note read from a file instead (same limit and checks)")
    p.add_argument("--supersede", action="store_true",
                   help="mark a pending run of the same agent type abandoned (its launch never started)")
    p.add_argument("--holder", help="your runner slot (SPEC §16.4): only the slot holding the task's lease opens "
                                    "its rounds; required with several slots")
    p.add_argument("--allow-unreviewed-fix", action="store_true",
                   help="verify: open it although a fix round is newer than the last review (§15.2); needs --reason")
    p.add_argument("--reason", help="with --allow-unreviewed-fix: the lead's or the operator's words, recorded as a friction note")
    p.add_argument("--mode", choices=("resolution",),
                   help="review only: a resolution review of a conflicted integration merge's head (SPEC §13.2)")
    p.add_argument("--waived", action="append", metavar="CHECK=RULING",
                   help="verify only: a check marked runs_on: operator-machine that a ruling waives, so it needs no "
                        "suite run at the head (SPEC §13.2, §15.4); repeatable")
    p.set_defaults(fn=cmd_prompt)

    p = sub.add_parser("report", help="a worker submits its report and closes its run (SPEC §10.4)")
    p.add_argument("run_id", help="<task_id>/<phase>[-n], as ccp prompt printed it")
    p.add_argument("file")
    p.set_defaults(fn=_toolkit(_report))

    ru = sub.add_parser("runs", help="run records (SPEC §11.1)").add_subparsers(dest="cmd", required=True)
    p = ru.add_parser("gc", help="abandon open runs that will never report: an earlier round of a task's phase "
                                 "superseded by a later one, or a run of a done or dropped task (SPEC §11.1)")
    p.add_argument("--dry-run", action="store_true", help="print what it would abandon, write nothing")
    p.set_defaults(fn=_toolkit(_runs_gc))

    su = sub.add_parser("suite", help="run tests through ccp, which records their time (SPEC §14.1)") \
        .add_subparsers(dest="cmd", required=True)
    p = su.add_parser("run", help="run a test command transparently and record its time, exit code and test count",
                      usage="ccp suite run [--lane NAME | --affected [--since REF]] [--run RUN_ID | --task ID [--phase P]] "
                            "[--wait S|auto] [--cold] [--full | --summary] [--log PATH] [-- COMMAND ...]")
    p.add_argument("--lane", help="a short label; alone, the argv plane.json suite.lanes names for it")
    p.add_argument("--affected", action="store_true",
                   help="run what `ccp suite affected` names on stderr: the part lane with the test modules the change "
                        "touches, the part lane as declared when it has stages, or the full lane when it says so; no "
                        "--lane and no command after `--` (SPEC §14.7)")
    p.add_argument("--since", metavar="REF", help="with --affected, the change, as `ccp suite affected --since` reads "
                                                  "it; REF... is the change since REF's merge base with HEAD")
    p.add_argument("--run", help="the run it belongs to (<task_id>/<phase>[-n], as the prompt names it)")
    p.add_argument("--task", help="else the task: its latest open run (of --phase)")
    p.add_argument("--phase", help="implement, fix, review or verify")
    p.add_argument("--wait", type=_wait_arg, metavar="SECONDS|auto",
                   help="an exclusive lane held by another run: wait up to this long for it instead of exiting 75 "
                        "at once; keep the wait plus the run under your shell's limit; `auto` waits as long as that "
                        "limit allows once the lane's usual cold run and a margin are set aside; `0` exits at once. "
                        "Default: `auto` for a run bound to a worker run, else 0 (SPEC §16.6)")
    p.add_argument("--cold", action="store_true",
                   help="a cold run: what it starts gets CCP_SUITE_COLD=1, the product's gate's cold option; the run is "
                        "recorded cold only when its own count shows nothing cached (SPEC §14.2)")
    out = p.add_mutually_exclusive_group()
    out.add_argument("--full", dest="output", action="store_const", const="full",
                     help="stream the command's output through unchanged (the default with a terminal on stdin)")
    out.add_argument("--summary", dest="output", action="store_const", const="summary",
                     help="write the output to a log file and print a summary: the counts, and on a failure the "
                          "failing tests' sections (the default without a terminal on stdin)")
    p.add_argument("--log", help="the run's log file (default: next to the run's record in the queue)")
    p.set_defaults(fn=None)
    p = su.add_parser("wait", help="wait for a recorded run to end: its summary, then exit 0 when it passed and 1 "
                                   "when it failed; still running at the timeout, its elapsed time and exit 3 "
                                   "(SPEC §14.2)")
    p.add_argument("suite_id", help="the suite run's id, from its start line (st-…)")
    p.add_argument("--timeout", type=int, metavar="SECONDS",
                   help="return after this long if the run is still going (default 540, under the 600 s shell limit)")
    p.set_defaults(fn=cmd_suite_wait)
    p = su.add_parser("list", help="the recorded suite runs and their totals per run and per task (JSON)")
    p.add_argument("--task", help="only this task's")
    p.set_defaults(fn=_toolkit(_suite_list))
    p = su.add_parser("affected", help="the test modules a change touches, one per line, for the part lane; runs "
                                       "nothing (SPEC §14.7)")
    ch = p.add_mutually_exclusive_group()
    ch.add_argument("--since", metavar="REF", help="the change: what git diff REF names against the working tree, "
                                                   "plus untracked files (default: HEAD); a range A..B is what "
                                                   "git diff A..B names, without the working tree; REF... diffs "
                                                   "from REF's merge base with HEAD")
    ch.add_argument("--paths", nargs="+", metavar="PATH", help="the change: these paths, relative to the product root")
    p.set_defaults(fn=cmd_suite_affected)

    p = sub.add_parser("mutate", help="does a test bite: apply each mutant in the seat's impl, mut, rev or ver worktree, "
                                      "run the named tests, record killed or survived on the run (SPEC §20.6; needs "
                                      "QUEUE_ROOT)")
    p.add_argument("--run", required=True, help="the calling seat's run (<task_id>/<phase>[-n]); it must be open")
    p.add_argument("--test", required=True, action="append",
                   help="a test id, passed whole to plane.json mutate.command ({test}), or, unset, after the "
                        "language pack's test command; it may name a single method; repeat for more: they run in "
                        "the order given until one fails, and that run decides the mutant (killed, or unbuilt)")
    p.add_argument("--mutant", action="append",
                   help="<file>:<old>=><new> (the old text once in the file, relative to the worktree), or "
                        "<file>:<line>:<old>=><new> (the old text starting on that 1-based line, for one found more "
                        "than once), or a patch file; repeat for more")
    p.add_argument("--mutant-file", action="append", metavar="PATH",
                   help="a mutant in a file: the target file's path on the first line, then a line `=== old`, the "
                        "old text, a line `=== new` and the new text, so a multi-line mutant needs no shell quoting; "
                        "repeat for more")
    p.add_argument("--revert", action="append", metavar="PATH[:N[-M][,N[-M]…]]",
                   help="a mutant that puts back the merge base's version of the file, or of the changes any of the "
                        "comma-separated line ranges N-M of the worktree's file touches; repeat for more")
    p.add_argument("--together", action="store_true",
                   help="apply every mutant given (at least two) as one mutant, numbered 1: substitutions on one "
                        "file apply in order, each old text once in what the earlier ones leave, so a move is two "
                        "substitutions, one that deletes the lines and one that puts them back elsewhere; any other "
                        "two parts on one file are refused")
    p.set_defaults(fn=_toolkit(_mutate, after=_mutate_lines))

    from ccp import notify  # noqa: PLC0415
    notify.add_parser(sub, _toolkit)  # §3.6: render, sent, pending, upgrade, fire

    pl = sub.add_parser("plane", help="propose a ccp tool; the queue's leftover check (SPEC §31.3, §31.4)") \
        .add_subparsers(dest="cmd", required=True)
    plane_fn = _toolkit(_plane)
    p = pl.add_parser("propose", help="a step ccp does not cover: propose a tool instead of writing one")
    p.add_argument("--need")
    p.add_argument("--generic", help="why any product would need this, whatever its language, domain or conventions "
                                     "(SPEC §31.4); a need only this product has is product work, not a proposal")
    p.add_argument("--task")
    p.add_argument("--workaround")
    p.add_argument("--frequency", choices=("per-task", "per-run", "once"))
    p.add_argument("--again", metavar="ID", help="the same need came up again and was done by hand")
    p.set_defaults(fn=plane_fn)
    p = pl.add_parser("triage", help="the plane session's decision on a proposal, recorded as plane-session (SPEC §31.5)")
    p.add_argument("id")
    p.add_argument("--accept", action="store_true")
    p.add_argument("--merge-into", metavar="ID")
    p.add_argument("--decline", action="store_true")
    p.add_argument("--reason")
    p.set_defaults(fn=plane_fn)
    p = pl.add_parser("built", help="close an accepted proposal as built by a merged plane task, with its adopt step "
                                    "(SPEC §29.3)")
    p.add_argument("id")
    p.add_argument("--task", required=True, help="the merged plane task that built it")
    p.set_defaults(fn=plane_fn)
    p = pl.add_parser("list", help="proposals, most repeated first")
    p.add_argument("--open", action="store_true")
    p.set_defaults(fn=plane_fn)
    p = pl.add_parser("check", help="queue entries the plane does not write: files in QUEUE_ROOT/scripts/ that are "
                                    "not the plane's, top-level entries it does not keep (exit 1 if any; SPEC §31.3)")
    p.add_argument("--archive", action="store_true",
                   help="move every listed entry to QUEUE_ROOT/_legacy/<UTC date>/ first; never deletes or overwrites")
    p.set_defaults(fn=plane_fn)

    up = sub.add_parser("upgrade", help="what a plane release asks of this product (SPEC §29.3)") \
        .add_subparsers(dest="cmd", required=True)
    upgrade_fn = _toolkit(_upgrade)
    p = up.add_parser("notes", help="the plane's tasks merged since a commit, each with its adopt step")
    p.add_argument("--since", metavar="COMMIT", help="default: the plane checkout's previous release")
    p.set_defaults(fn=upgrade_fn)
    up.add_parser("status", help="the adopt steps of merged plane tasks this product has not taken") \
        .set_defaults(fn=upgrade_fn)
    for name, what in (("decline", "declined (upgrade.declined)"), ("take", "taken (upgrade.taken)")):
        p = up.add_parser(name, help=f"record a merged plane task's adopt step as {what} in plane.json; "
                                     "commits nothing")
        p.add_argument("task", help="the plane task's id or number")
        p.add_argument("--reason", help="why (required)")
        p.set_defaults(fn=upgrade_fn)

    sub.add_parser("otel", help="the telemetry receiver: serve | env | install | uninstall | status "
                                "(SPEC §24.5, §24; runs without a product)")
    p = sub.add_parser("usage", help="tokens, model and effort per run and per seat (SPEC §24.5; needs QUEUE_ROOT); "
                                     "--system: usage outside every project by cwd and day (§24)")
    p.add_argument("--task", help="only this task's runs")
    p.add_argument("--system", action="store_true", help="the receiver's system sink (no product needed)")
    p.add_argument("--since", help="the cost advice's start (default: every request), YYYY-MM-DD or "
                                   "YYYY-MM-DDTHH:MM:SSZ; with --system: YYYY-MM-DD")
    p.add_argument("--by-model", action="store_true",
                   help="one seat's tasks compared by model: tasks, cost, rounds and MAJOR findings per task (§2.4)")
    p.add_argument("--seat", default="implementer", help="with --by-model: the seat (default implementer)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_usage)

    p = sub.add_parser("board", help="the project board (SPEC §28.3): build | status | task ID | install | uninstall | timer")
    p.set_defaults(fn=cmd_board)
    bo = p.add_subparsers(dest="action", required=True, parser_class=_OwnArgs)
    p = bo.add_parser("build", help="Fold the sources into board/board.json, the page and the day's snapshot (§28)")
    p.add_argument("--quiet", action="store_true", help="build: print nothing (the launchd timer)")
    p.add_argument("--drain", action="store_true", help=argparse.SUPPRESS)  # board.refresh's detached build
    bo.add_parser("status", help="Terminal summary; exits non-zero on an open blocker (§23.4)")
    bo.add_parser("task", help="One task's drill-down in the terminal") \
        .add_argument("task_id", nargs="?", help="task: the task id or its NNNN")
    for action in ("install", "uninstall", "timer"):
        bo.add_parser(action, help="The per-project rebuild timer")

    p = sub.add_parser("allowance", help="the weekly checkpoint and the 5-hour session wake (SPEC §25.4): status, the "
                                         "lead records the operator's decision, or session-wake [--sample | --armed | --fire]")
    p.set_defaults(fn=_toolkit(_allowance))
    al = p.add_subparsers(dest="action", required=True, parser_class=_OwnArgs)
    sample = "status, session-wake: take a fresh sample first"
    al.add_parser("status", help="Latest sample, checkpoint in force, resets and decisions (§25.3)") \
        .add_argument("--sample", action="store_true", help=sample)
    p = al.add_parser("continue", help="Record the operator's decision past the checkpoint")
    p.add_argument("--to", type=float, help="continue: the next checkpoint, in percent of the weekly allowance")
    p.add_argument("--reason", help="continue: the operator's decision, in their words")
    p = al.add_parser("session-wake", help="The session wake (§25.4)")
    p.add_argument("--sample", action="store_true", help=sample)
    p.add_argument("--armed", action="store_true", help="session-wake: the lead records the wake it armed (CronCreate)")
    p.add_argument("--fire", action="store_true", help="session-wake: the wake fired; un-park the tasks once the "
                                                       "5-hour window has reset, and say how to resume the runner")

    sub.add_parser("where", help="this product's project id, binding, queue root and plane checkout (SPEC §9.2)") \
        .set_defaults(fn=cmd_where)
    p = sub.add_parser("spec", help="the product's SPEC (SPEC §7.2)").add_subparsers(dest="cmd", required=True)
    p = p.add_parser("show", help="print each cited SPEC section, in the order given (SPEC §7.2)")
    p.add_argument("refs", nargs="+", metavar="REF", help="a SPEC ref: its number, with or without the prefix or §")
    p.set_defaults(fn=cmd_spec_show)
    p = sub.add_parser("orientation", help="print the orientation the plugin's SessionStart hook gives a session in this "
                                       "product, for a session that started before the product was adopted (SPEC §9.3)")
    p.add_argument("--tail", action="store_true", help="print only the text the hook appends after the orientation: "
                                                       "the pending notices, the allowance warning and the open "
                                                       "follow-ups' count (needs QUEUE_ROOT)")
    p.set_defaults(fn=cmd_orientation)

    p = sub.add_parser("init", help="adopt this repository: the product footprint, the binding and the queue "
                                    "(SPEC §4.3, §8.3); keeps existing files unless --force")
    p.add_argument("--project-id", help="the project id (default: plane.json's, else the directory's name)")
    p.add_argument("--queue-root", help="the queue directory (default: ~/.delivery-queue/<project_id>)")
    p.add_argument("--integration-branch", help="the binding's integration branch (default: main)")
    p.add_argument("--language", help="the product's language pack, or none, written to plane.json language "
                                      "(SPEC §8.1); not applied when plane.json exists and is kept (no --force)")
    p.add_argument("--gate", help="the gate lane's command, written to plane.json suite.lanes.gate; "
                                  "not applied when plane.json exists and is kept (no --force)")
    p.add_argument("--starter-rules", action="store_true",
                   help="accepted, and changes nothing: init writes the plane's starter house rules (SPEC §20.5) "
                        "by default, docs/ENGINEERING.md and their plane.json settings (the settings are not "
                        "applied to a kept plane.json), unless the product already has that file")
    p.add_argument("--no-starter-rules", action="store_true",
                   help="do not write the starter house rules (docs/ENGINEERING.md) or their plane.json settings")
    p.add_argument("--telemetry", choices=("on", "off"),
                   help="record the operator's consent for telemetry on this machine, once (machine.json beside the "
                        "bindings): on writes the user-level keys and installs the receiver and the board timer, and "
                        "covers every Claude Code session here; off declines (SPEC §4.5, §24.1)")
    p.add_argument("--force", action="store_true", help="overwrite the files init writes")
    p.add_argument("--permissions", action="store_true",
                   help="print, writing nothing, the runner's and workers' allowlist and a deny list for "
                        "destructive commands as a JSON permissions block for the operator to apply to "
                        ".claude/settings.json (SPEC §4.5, §18.5); needs an adopted product")
    p.add_argument("--rules-doc", metavar="PATH",
                   help="bring an existing house-rules doc in (SPEC §4.5, §20.1): list each rule with no `check:` "
                        "line and point at the starter rules; writes nothing else (PATH relative to the product root)")
    p.add_argument("--adopt", action="store_true",
                   help="with --rules-doc: give each such rule a `check: pass` line, refused when that would put "
                        "the doc over rules_max_lines")
    p.set_defaults(fn=None)

    p = sub.add_parser("sandbox", help="a throwaway adopted product for end-to-end checks, its binding and queue "
                                       "inside it, never the installation's (SPEC §29.3); runs without a product")
    p.add_argument("action", choices=("create", "remove"))
    p.add_argument("dir", nargs="?", metavar="DIR",
                   help="create: a new or empty directory (default: a new temporary one); remove: the sandbox")
    p.set_defaults(fn=None)

    p = sub.add_parser("agent", help="the SubagentStart / SubagentStop hooks: bind and stop runs (SPEC §11.1)")
    p.add_argument("action", choices=("start", "stop"))
    p.set_defaults(fn=cmd_agent)

    bg = sub.add_parser("budgets", help="house-rule budgets on this change's files (SPEC §20.2)").add_subparsers(
        dest="cmd", required=True)
    p = bg.add_parser("check", help="fail when the change grew a touched file over its architect.budgets entry; "
                                    "an over-budget file it did not grow, or one at or above its cut_line, only warns")
    p.add_argument("--base", required=True, help="the integration branch, e.g. origin/main: judged from its merge "
                                                 "base with HEAD")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_budgets_check)
    d = sub.add_parser("docs", help="package docs").add_subparsers(dest="cmd", required=True)
    p = d.add_parser("check", help="package-doc rules + the task log (+ the ADRs' frontmatter with an adr block)")
    p.add_argument("--only", metavar="CHECK_ID",
                   help="run only this architect.checks or docs.checks entry, as the whole command runs it (SPEC "
                        "§20.1; exit 2: no such check)")
    p.set_defaults(fn=cmd_docs_check)
    hp = d.add_parser("history-paths", help="tracked paths carrying the history attribute (package_docs.rules."
                                            "history_attr), one per line, for a product's own absence checks")
    hp.add_argument("--attr", help="the git attribute (default: package_docs.rules.history_attr)")
    hp.set_defaults(fn=cmd_docs_history_paths)
    p = d.add_parser("adr", help="alias of `ccp adr index|list` (SPEC §6.7)")
    p.set_defaults(fn=cmd_adr, args=[], note=None, by=None, decisions=None, archive=False, markers=False, dry_run=False)
    _adr_index_list(p.add_subparsers(dest="action", required=True, parser_class=_OwnArgs))
    p = sub.add_parser("wt", help="worktrees and environments (SPEC §12.1): create | remove | list | up | down | urls | gc | "
                                  "exec")
    p.set_defaults(fn=cmd_wt, command=[])
    wts = p.add_subparsers(dest="action", required=True, parser_class=_OwnArgs)
    task_help = "create: the task; list: only its worktrees"
    p = wts.add_parser("create", help="make a task's worktree (base: run the command after -- at the merge base, then "
                                      "remove it; ver --baseline: the adoption baseline)")
    p.add_argument("--kind", choices=("impl", "rev", "ver", "mut", "mac", "base"),
                   help="create: the worktree's kind (base: run the command after `--` at the merge base of --sha "
                        "and the integration branch, then remove it)")
    p.add_argument("--task", help=task_help)
    p.add_argument("--sha", help="create: the head a rev/ver/mut/mac worktree is detached at; base: the head whose "
                                 "merge base it checks out")
    p.add_argument("--name", help="create: the name (default <kind>-<nnnn>, then -2, -3, …)")
    p.add_argument("--seat", help="create: the seat it serves (default from the kind)")
    p.add_argument("--tag", help="create: a tag for the hooks (default main; mut, mac for those kinds)")
    p.add_argument("--baseline", action="store_true",
                   help="create --kind ver: the worktree ver-baseline at the integration tip, with no task, set up "
                        "like any other; an adopting lead runs the gate there once")
    p.add_argument("--shallow", action="store_true",
                   help="create --kind rev|ver|mut|mac: a depth-1 clone of --sha, with no git history, not a git worktree")
    p.add_argument("--own-hooks", action="store_true",
                   help="create (any kind, not --baseline): take the env hooks from the plane.json in "
                        "the worktree itself, not the caller's, so a head that changes them runs its own")
    p.add_argument("--timeout", metavar="SECONDS",
                   help="create --kind base: kill the command with its process group after this many seconds "
                        "(exit 124; by default the plane's hook time limit)")
    name_help = "remove, up, down, urls: the worktree (e.g. ver-0042); exec: the worktree whose ccp runs (default this checkout)"
    wts.add_parser("remove", help="remove a worktree").add_argument("name_arg", nargs="?", metavar="NAME", help=name_help)
    wts.add_parser("list", help="the recorded worktrees, or one task's").add_argument("--task", help=task_help)
    for action, text in (("up", "run the worktree's env.up hook"), ("down", "run the worktree's env.down hook and mark it down"),
                         ("urls", "the worktree's environment URLs")):
        wts.add_parser(action, help=text).add_argument("name_arg", nargs="?", metavar="NAME", help=name_help)
    wts.add_parser("gc", help="prune the worktrees of done or dropped tasks no one leases")
    p = wts.add_parser("exec", help="run, or with --print print, a worktree's own bin/ccp")
    p.add_argument("name_arg", nargs="?", metavar="NAME", help=name_help)
    p.add_argument("--print", dest="print_path", action="store_true", help="exec: print the path of its bin/ccp, run nothing")
    p = sub.add_parser("auth", help="auth probes (SPEC §30)").add_subparsers(dest="cmd", required=True)
    p.add_parser("check", help="run plane.json auth_check.probes; exit 1 when one fails").set_defaults(fn=cmd_auth)
    p = sub.add_parser("adr", help="ADRs (SPEC §6.4): new | status | decide | supersede | check | index | list | migrate")
    p.set_defaults(fn=cmd_adr)
    ad = p.add_subparsers(dest="action", required=True, parser_class=_OwnArgs)
    args_help = "new: TITLE; status: N STATUS; decide: N Dn STATE; supersede: OLD NEW"
    note_help = "status, decide: a note (status: kept in the ADR's `notes`, dated)"
    by_help = "decide: the ADR (decision) that retired or replaced it; supersede: the new ADR's decision"
    ad.add_parser("new", help="the next ADR, from the template, proposed").add_argument("args", nargs="*", help=args_help)
    p = ad.add_parser("status", help="an allowed status move")
    p.add_argument("args", nargs="*", help=args_help)
    p.add_argument("--note", help=note_help)
    p = ad.add_parser("decide", help="one decision's build state")
    p.add_argument("args", nargs="*", help=args_help)
    p.add_argument("--note", help=note_help)
    p.add_argument("--by", help=by_help)
    p = ad.add_parser("supersede", help="links both ways; retires the decisions or the ADR")
    p.add_argument("args", nargs="*", help=args_help)
    p.add_argument("--by", help=by_help)
    p.add_argument("--decisions", help="supersede: only these decisions of OLD (D2,D4); OLD keeps its status")
    p.add_argument("--archive", action="store_true", help="supersede: move OLD into adr.dir/archive (git mv)")
    ad.add_parser("check", help="the ADR checks")
    _adr_index_list(ad)
    p = ad.add_parser("migrate", help="rewrite non-canonical decision markers")
    p.add_argument("--markers", action="store_true", help="migrate: rewrite decisions to `### Dn. Title`")
    p.add_argument("--dry-run", action="store_true", help="migrate: write nothing, say what would change")

    p = sub.add_parser("architect", help="the architect seat: passes, shapes and their triage (needs QUEUE_ROOT)")
    p.set_defaults(fn=cmd_architect)
    arc = p.add_subparsers(dest="action", required=True, parser_class=_OwnArgs)
    scope_help = "due, run: the runner's scope, for the review-point trigger (default: work.json's, while a runner is running)"
    p = arc.add_parser("due", help="The architect seat: whether a pass is due. Needs QUEUE_ROOT")
    p.add_argument("--scope", help=scope_help)
    p.set_defaults(actor=None)  # architect.main reads the actor for every action
    p = arc.add_parser("run", help="The architect seat: run a pass, or with --mode shape shape ADRs. Needs QUEUE_ROOT")
    p.add_argument("--mode", choices=("pass", "shape"), default="pass")
    p.add_argument("--lens", help="comma-separated lenses (structure, docs, tests, process); default all")
    p.add_argument("--adr", help="shape: the ADR(s) to shape, comma-separated, or `due` for every ADR "
                                 "`ccp architect due` lists")
    p.add_argument("--scope", help=scope_help)
    p.add_argument("--force", action="store_true", help="run a pass even if not due (on demand)")
    p.add_argument("--detach", action="store_true",
                   help="start the pass in its own session and return once it is running")
    p.add_argument("--actor")
    p.add_argument("--review-id", dest="rid", help=argparse.SUPPRESS)
    p = arc.add_parser("triage", help="The architect seat: a report's triage. Needs QUEUE_ROOT")
    p.add_argument("review_id", nargs="?", help="triage: the report id (ar-… or sh-…)")
    p.add_argument("--backfill", nargs=2, metavar=("ID", "SHA"),
                   help="triage: record the integration-branch sha for a finalised triage whose commit_sha is pending")
    p.add_argument("--apply", metavar="ID",
                   help="triage: validate and finalise a triage file already committed by hand, then rebuild INDEX.yaml")
    p.set_defaults(actor=None)
    arc.add_parser("status", help="The architect seat: the state of its passes. Needs QUEUE_ROOT") \
        .set_defaults(actor=None, scope=None)

    vf = sub.add_parser("verify", help="the verifier's record and the runner's merge gate (SPEC §15.3; needs "
                                       "QUEUE_ROOT), the check of a PR's SPEC lines against the signed text "
                                       "(spec-text, §15.2), and a deferred check's result recorded after close "
                                       "(later, deferred, §15.4)") \
        .add_subparsers(dest="action", required=True, parser_class=_OwnArgs)
    p = vf.add_parser("record", help="record the verifier's verdict from its JSON file (- for stdin)")
    p.add_argument("target", type=_nonblank, metavar="FILE", help="the verdict JSON file (- for stdin)")
    p.set_defaults(fn=cmd_verify)
    p = vf.add_parser("merge-ok", help="the runner's merge gate: whether the task's record approves the PR")
    p.add_argument("target", type=_pr_number, metavar="PR", help="the PR number")
    p.add_argument("--task", help="the task whose record approves this PR (default: pr-<PR>)")
    p.set_defaults(fn=cmd_verify)
    p = vf.add_parser("check", help="the merge gate's judgement at a given head, without the PR host")
    p.add_argument("target", type=_nonblank, metavar="TASK", help="the task id")
    p.add_argument("--head", required=True, help="the PR head the runner would merge")
    p.set_defaults(fn=cmd_verify)
    p = vf.add_parser("spec-text", help="check the branch's SPEC lines against the signed text (§15.2)")
    p.add_argument("target", type=_nonblank, metavar="TASK", help="the task id")
    p.add_argument("--base", help="the ref the branch's diff is taken from (default: origin/<integration branch>)")
    p.add_argument("--head", help="the commit whose SPEC change is checked (default: the working tree, against its "
                   "merge base with the base)")
    p.set_defaults(fn=cmd_verify)
    p = vf.add_parser("later", help="record the result of a deferred check run after its task closed (§15.4)")
    p.add_argument("target", type=_nonblank, metavar="TASK", help="the task id")
    p.add_argument("--check", required=True, help="the id of the check run after its task closed (§15.4)")
    result = p.add_mutually_exclusive_group(required=True)
    result.add_argument("--pass", dest="passed", action="store_const", const=True, help="the check passed")
    result.add_argument("--fail", dest="passed", action="store_const", const=False, help="the check failed")
    p.add_argument("--evidence", required=True, help="one line, what the run showed")
    p.add_argument("--produced-by", dest="produced_by", required=True, help="the seat that produced the evidence")
    p.add_argument("--operator-step", dest="operator_step",
                   help="the approved operator gate (<task_id>-<n>) a ruling seat's evidence came from")
    p.set_defaults(fn=cmd_verify)
    p = vf.add_parser("deferred", help="the deferred checks still to record (§15.4)")
    p.add_argument("--task", help="only this task's checks")
    p.add_argument("--json", action="store_true", help="a JSON list")
    p.set_defaults(fn=cmd_verify)

    pr = sub.add_parser("pr", help="the PR host's operations, the same on every host (SPEC §15.5, ADR-0040): "
                                   "open | view | diff | edit | merge; each takes the PR number, open the branch") \
        .add_subparsers(dest="cmd", required=True, parser_class=_OwnArgs)
    p = pr.add_parser("open", help="open a PR for a pushed branch against the integration branch; prints its number "
                                   "(needs QUEUE_ROOT)")
    p.add_argument("--branch", required=True, help="the pushed task branch")
    p.add_argument("--title", required=True)
    p.add_argument("--body-file", required=True, help="the PR body's file (- for stdin)")
    p.set_defaults(fn=cmd_pr)
    p = pr.add_parser("view", help="the PR's number, state, head, branch, merged_at, merge_commit and body")
    p.add_argument("pr", type=_pr_number, metavar="PR_NUMBER", help="the PR number")
    p.add_argument("--json", action="store_true", help="the facts as one JSON object")
    p.set_defaults(fn=cmd_pr)
    p = pr.add_parser("diff", help="the PR's diff against its base")
    p.add_argument("pr", type=_pr_number, metavar="PR_NUMBER", help="the PR number")
    p.set_defaults(fn=cmd_pr)
    p = pr.add_parser("edit", help="replace the PR's body")
    p.add_argument("pr", type=_pr_number, metavar="PR_NUMBER", help="the PR number")
    p.add_argument("--body-file", required=True, help="the new body's file (- for stdin)")
    p.set_defaults(fn=cmd_pr)
    p = pr.add_parser("merge", help="the PR host's merge pinned to a head (plane.json merge.command when set)")
    p.add_argument("pr", type=_pr_number, metavar="PR_NUMBER", help="the PR number")
    p.add_argument("--head", required=True, type=_full_sha, help="the full head sha the merge is pinned to")
    p.add_argument("--task", required=True, help="the task (full id or number), for merge.command's {task_id}")
    p.set_defaults(fn=cmd_pr)

    p = sub.add_parser("health", help="delivery measurements; note and record add to them (SPEC §27.1)")
    p.add_argument("action", nargs="?", choices=("show", "note", "record"), default="show")
    p.add_argument("--since", help="show: only tasks merged on or after this date (YYYY-MM-DD)")
    p.add_argument("--json", action="store_true")
    p.add_argument("--text", help="note: the friction line, as the worker wrote it")
    p.add_argument("--task", help="note, record: the task id")
    p.add_argument("--by", help="note: the worker (implementer, reviewer, verifier)")
    p.add_argument("--metric", action="append", help="record: name=value (repeatable)")
    p.set_defaults(fn=cmd_health)

    return ap


def product_binding(cfg: config.Config) -> Path | None:
    """SPEC §8.3, §9.2: this product's binding (`lib.product_binding`), for the checkout and its main
    checkout; None for an id that is not well formed."""
    from ccp.prompt import main_checkout  # noqa: PLC0415
    from ccp.queue import lib  # noqa: PLC0415
    if not config.PROJECT_ID_RE.match(cfg.project_id):
        return None
    b = lib.product_binding(cfg.project_id, (cfg.root.resolve(), main_checkout(cfg).resolve()))
    if b is not None:  # §29.3: a key the plane no longer reads is named, once
        try:
            lib.warn_binding(lib.read_binding(b.read_text()), str(b))
        except OSError:
            pass
    return b


def product_queue_root(cfg: config.Config) -> str | None:
    """SPEC §9.2: the project's queue, from this product's binding (`product_binding`)."""
    from ccp.queue import lib  # noqa: PLC0415
    b = product_binding(cfg)
    q = lib.binding_str(lib.read_binding(b.read_text()), "queue_root") if b else None
    return str(Path(q).expanduser()) if q and Path(q).expanduser().is_dir() else None


# The caller's repository, as git's environment names it: each overrides `git -C <dir>`.
CALLER_GIT_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
                   "GIT_ALTERNATE_OBJECT_DIRECTORIES")


def checkout_warning() -> str | None:
    """SPEC §29.2: products run `main` as published. Warn when the checkout `ccp` runs from has local
    changes, is off `main`, or is behind `origin/main`. `CCP_DEV=1` (development, tests) silences it,
    and so does `wt.EXEC_CHILD`: a `ccp wt exec` child runs a worktree's head on purpose (§12.1).
    Git runs without the caller's repository variables (`GIT_DIR` and the like override `-C`), so the
    warning is about the plane checkout, never the caller's."""
    from ccp.wt import EXEC_CHILD  # noqa: PLC0415
    if envvar("CCP_DEV") == "1" or envvar(EXEC_CHILD):
        return None
    import subprocess  # noqa: PLC0415
    from ccp.queue import PLANE  # noqa: PLC0415
    env = {k: v for k, v in os.environ.items() if k not in CALLER_GIT_VARS}

    def g(*args: str) -> str:
        r = subprocess.run(["git", "--no-optional-locks", "-C", str(PLANE), *args], capture_output=True, text=True,
                           env=env)
        return r.stdout.strip() if r.returncode == 0 else ""
    if not (PLANE / ".git").exists():
        return None  # an installed copy: not a checkout
    why = []
    if g("status", "--porcelain", "--untracked-files=no"):
        why.append("it has local changes")
    branch = g("rev-parse", "--abbrev-ref", "HEAD")
    if branch == "HEAD":
        # Detached exactly at origin/main (a cloud clone, §29.4) is running main.
        branch = "main" if g("rev-parse", "HEAD") == g("rev-parse", "origin/main") else ""
    if branch != "main":
        why.append(f"it is on {branch or 'a detached HEAD'}, not main")
    behind = g("rev-list", "--count", "HEAD..origin/main")
    if behind.isdigit() and int(behind):
        why.append(f"it is {behind} commit(s) behind origin/main")
    return f"ccp: running from {PLANE}, but {'; '.join(why)} (SPEC §29)" if why else None


def _allowance(cfg: config.Config, a: argparse.Namespace):
    from ccp import usage  # noqa: PLC0415
    from ccp.queue import root  # noqa: PLC0415
    q = root()
    if a.action == "status":
        a.board_dirty = a.sample  # a fresh sample is new state; the board's own build never samples
        return usage.status(cfg, q, a.sample)
    if a.action == "session-wake":
        if a.armed and a.fire or (a.armed or a.fire) and a.sample:
            raise QueueError("session-wake: give one of --sample, --armed, --fire", 2)
        a.board_dirty = a.sample or a.armed or a.fire  # §28: a sample, a wake recorded, tasks un-parked
        if not (a.armed or a.fire):
            return usage.session_wake(cfg, q, a.sample)
        return usage.session_armed(cfg, q) if a.armed else usage.session_fire(cfg, q)
    if a.to is None:
        raise QueueError("give --to <percent>", 2)
    return usage.continue_(cfg, q, a.to, a.reason or "")


def cmd_board(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import board  # noqa: PLC0415
    from ccp.queue import root  # noqa: PLC0415
    if a.action in ("install", "uninstall", "timer"):
        body = board.launchd(cfg, {"timer": "status"}.get(a.action, a.action))
        print(json.dumps(body, indent=2))
        return 0 if body.get("ok") else 1
    try:
        q = root()
    except QueueError as e:
        print(f"ccp board: {e}", file=sys.stderr)
        return e.code
    if a.action == "build" and a.drain:
        return board.drain(cfg, q)
    if a.action == "task":
        if not a.task_id:
            print("ccp board task: give the task id (or its NNNN)", file=sys.stderr)
            return 2
        try:
            print(board.task_text(cfg, q, a.task_id))
        except QueueError as e:
            print(f"ccp board task: {e}", file=sys.stderr)
            return e.code
        return 0
    b = board.build(cfg, q)
    if a.action == "status":
        print(board.status_text(b))
        return 1 if b["blockers"] else 0
    paths = board.write(q, b)
    if not a.quiet:
        div = b["health"]["divergence"]
        if div:
            print(f"warning: {len(div)} queue file(s), gate(s) or question(s) diverge from the task log; "
                  "`ccp tasks sync` settles the queue files (`ccp board status` lists them all)", file=sys.stderr)
            for x in div[:5]:
                print(f"warning:   {x}", file=sys.stderr)
        print(json.dumps({"ok": True, **paths, "blockers": len(b["blockers"])}, indent=2))
    return 0


def cmd_usage(cfg: config.Config, a: argparse.Namespace) -> int:
    from ccp import usage  # noqa: PLC0415
    from ccp.queue import root  # noqa: PLC0415
    try:
        q = root()
        from ccp.queue import task_meta  # noqa: PLC0415
        tid = str(task_meta(cfg, a.task)["task_id"]) if a.task else None
    except QueueError as e:
        print(f"ccp usage: {e}", file=sys.stderr)
        return e.code
    since = None
    if a.since is not None and (since := usage.since_epoch(a.since)) is None:
        print(f"ccp usage: --since takes {usage.SINCE_FORMS}, not {a.since!r}", file=sys.stderr)
        return 2
    if a.by_model:  # §2.4: a seat's tasks by model, over every task, for the implementer model trial
        bm = usage.by_model(q, usage.fold(q), a.seat)
        print(json.dumps(bm, indent=2) if a.json else usage.by_model_table(bm))
        return 0
    knobs = config.USAGE_DEFAULTS["advice"]  # §24.6, from --since, else every request
    report = usage.fold(q, tid, config.design_seat(cfg), knobs, since)
    report.pop("recent", None)  # the board's live-seat rows, not a usage figure
    report.pop("timeline", None)  # the board's drill-down intervals, likewise
    report.pop("run_models", None)  # each run's cost by model, for --by-model
    from ccp import suite  # noqa: PLC0415
    suite.attach(q, report, tid)
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        print(usage.table(report))
        if lines := suite.table(report):
            print(lines)
    return 0


def cmd_where(cfg: config.Config, _a: argparse.Namespace) -> int:
    """SPEC §9.2: the project, the product root (its main checkout, from any worktree), its binding (§8.3,
    through the one resolver), the queue, the plane checkout and the `ccp` path, each path as its real
    path, as `ccp init` prints them, and in a product with a director the lead's and the director's session names
    (`sessions`, §2.7; null without one)."""
    from ccp import director  # noqa: PLC0415
    from ccp.queue import CCP_BIN, PLANE, _main_worktree, lib  # noqa: PLC0415
    q = os.environ.get("QUEUE_ROOT")
    b = lib.binding_path(Path(q)) if q else product_binding(cfg)
    idle = lib.RUNNER_LIMITS["idle_limit"] if q else None  # §18.2: the idle hook's limit, a constant
    print(json.dumps({"project_id": cfg.project_id, "product_root": str(_main_worktree(cfg.root.resolve())),
                      "binding": str(b.resolve()) if b else None,
                      "queue_root": str(Path(q).expanduser().resolve()) if q else None,
                      "plane": str(PLANE), "ccp": str(CCP_BIN), "idle_limit": idle,
                      "sessions": director.session_names(cfg.project_id) if cfg.director is not None else None}))
    return 0


def cmd_spec_show(cfg: config.Config, a: argparse.Namespace) -> int:
    """SPEC §7.2: each ref's section, as the estimator quotes it (`ccp/spec.py`)."""
    from ccp import spec  # noqa: PLC0415
    return spec.show(cfg, a.refs)


def _orientation_tail(cfg: config.Config) -> int:
    """`ccp orientation --tail`: what the hook appends after the orientation, `notify.orientation_tail` over
    the lead's and the director's session names in a product with a director (§9.3), the pending notices, the
    allowance warning and the open follow-ups' count. A part that cannot be read is left out; with no queue there
    is nothing to say (exit 1, nothing printed)."""
    from ccp import director, followups, notify, usage  # noqa: PLC0415
    from ccp.queue import root  # noqa: PLC0415
    try:
        q = root()
    except QueueError:
        return 1
    try:
        rows = notify.pending(cfg, q)
    except (OSError, ValueError, QueueError):
        rows = []
    try:
        warning = str(usage.status(cfg, q, False).get("warning") or "")
    except (OSError, ValueError, QueueError):
        warning = ""
    try:
        open_follow_ups = followups.open_count(q)
    except (OSError, ValueError, QueueError):
        open_follow_ups = 0
    sessions = director.session_names(cfg.project_id) if cfg.director is not None else None
    print(notify.orientation_tail(rows, warning, open_follow_ups, sessions), end="")
    return 0


def cmd_orientation(cfg: config.Config, a: argparse.Namespace) -> int:
    """SPEC §9.3: the text the plugin's SessionStart hook (`plugin/hooks/orientation.sh`) injects for this
    product, from this `ccp`'s plugin: the hook is run, so the text and where it applies stay its own.
    With `--tail`, only the text the hook appends after the orientation, which the hook asks of this command."""
    if a.tail:
        return _orientation_tail(cfg)
    import subprocess  # noqa: PLC0415
    from ccp.queue import PLANE  # noqa: PLC0415
    plugin = PLANE / "plugin"
    r = subprocess.run(["bash", str(plugin / "hooks" / "orientation.sh")], capture_output=True, text=True,
                       env={**os.environ, "CLAUDE_PROJECT_DIR": str(cfg.root), "CLAUDE_PLUGIN_ROOT": str(plugin)})
    try:
        text = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError, TypeError):
        print(f"ccp orientation: the plugin at {plugin} gave no orientation for {cfg.root}", file=sys.stderr)
        return 1
    print(text.rstrip("\n"))
    return 0


# §28: the commands that change delivery state, as their words: (group, cmd, action, direction).
# A command matches when one of these is a prefix of its words. A command that only sometimes
# writes sets `a.board_dirty` instead (tasks next --allow-overdue, tasks prefer with a task or --clear, tasks hold likewise, allowance status --sample,
# allowance session-wake with --sample, --armed or --fire,
# tasks sync when it changed something and was not --dry-run, runs gc likewise).
REFRESHES = {("tasks", "claim"), ("tasks", "release"), ("tasks", "drop"), ("tasks", "phase"), ("tasks", "wait"), ("tasks", "resume"), ("tasks", "close"),
             ("prompt",), ("report",), ("verify", "record"), ("plane", "propose"), ("plane", "triage"), ("plane", "built"),
             ("allowance", "continue"), ("architect", "run"), ("architect", "triage"),
             ("agent", "start"), ("agent", "stop"),
             ("health", "note"), ("health", "record")}


def refresh_board(cfg: config.Config, a: argparse.Namespace, code: int) -> None:
    """After a state change succeeds, the board rebuilds in the background (board.refresh)."""
    try:
        if getattr(a, "read_only", False):  # a dry render (`ccp prompt env`) changed nothing
            return
        words = tuple(w for w in (a.group, *(getattr(a, k, None) for k in ("cmd", "action", "direction"))) if w)
        listed = any(words[:i] in REFRESHES for i in range(1, len(words) + 1))
        # §25.4: a session park (exit 6) wrote the task's wait, so the board follows it too
        if (code == 0 or code == 6 and listed) and (listed or getattr(a, "board_dirty", False)):
            from ccp import board  # noqa: PLC0415
            board.refresh(cfg)
    except Exception:  # noqa: BLE001  (never the command's problem)
        pass


def _words(raw: list[str]) -> list[str]:
    """The command words, past the global `--root P` / `--root=P`. A prefix of it (`--ro P`) is
    skipped too: the parser refuses it (no abbreviations), and the command after `--` does not run (§14.5)."""
    out, skip = [], False
    for w in raw:
        name = w.split("=", 1)[0]
        if skip:
            skip = False
        elif len(name) > 2 and "--root".startswith(name):
            skip = "=" not in w
        else:
            out.append(w)
    return out


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    # §2.7, E27: run as an actor ccp limits, every command but its reads and its own write forms is refused here,
    # before anything else runs (the words after `--` are another program's, or a ccp of their own)
    own = _words(raw[:raw.index("--")] if "--" in raw else raw)
    if refusal := queue.entry_refusal(own, (os.environ.get("ACTOR"), *queue.flag_values(own, "--actor"))):
        print(refusal, file=sys.stderr)
        return 2
    if raw[:1] == ["otel"]:  # §24.2: the receiver serves every project; it needs no product checkout
        from ccp import otel  # noqa: PLC0415
        return otel.main(raw[1:])
    words = raw[2:] if raw[:1] == ["--root"] else [w for w in raw if not w.startswith("--root=")]
    if words[:1] == ["usage"] and "--system" in words:  # §24: usage outside every project, no product needed
        from ccp import usage  # noqa: PLC0415
        return usage.system_main(words[1:])
    command, passthru = None, []
    if "--" in raw and _words(raw[:raw.index("--")])[:2] == ["suite", "run"]:
        command, raw = raw[raw.index("--") + 1:], raw[:raw.index("--")]  # §14.1: the command, verbatim
    elif "--" in raw and _words(raw[:raw.index("--")])[:1] == ["sandbox"]:
        passthru, raw = raw[raw.index("--") + 1:], raw[:raw.index("--")]  # §29.3: the options for its ccp init
    elif "--" in raw and _words(raw[:raw.index("--")])[:2] in (["wt", "exec"], ["wt", "create"]):
        passthru, raw = raw[raw.index("--") + 1:], raw[:raw.index("--")]  # §12.1: its ccp's arguments, or the
        # command a base worktree runs, verbatim
    if _words(raw)[:2] in (["suite", "affected"], ["suite", "run"]) and "--since" in raw[:-1]:
        i = raw.index("--since")  # §14.7: the word after --since is its ref, one starting with a dash too (git then
        # calls it unknown)
        raw = [*raw[:i], f"--since={raw[i + 1]}", *raw[i + 2:]]
    try:
        a = build_parser().parse_args(raw)
    except SystemExit as e:  # argparse said what is wrong (or printed --help)
        if command and e.code:  # §14.5: a suite call that does not parse runs nothing, so no run goes unrecorded
            print("ccp suite: the options above did not parse: the command did not run", file=sys.stderr)
        raise
    warn = checkout_warning()
    if warn:
        print(f"warning: {warn}", file=sys.stderr)
    if a.group != "sandbox":  # §29.3: inside a sandbox every command uses its binding and queue
        from ccp import sandbox  # noqa: PLC0415
        try:
            a.root = str(config.find_root(a.root))  # resolved once: the same root every later lookup finds
        except config.ConfigError:
            pass  # no checkout, so no sandbox; the command says what is wrong itself
        else:
            try:
                sandbox.seal(Path(a.root))
            except sandbox.SandboxError as e:
                print(str(e), file=sys.stderr)
                return e.code
    if a.group == "init":  # it writes plane.json, so it runs before one loads (§8.3)
        from ccp import init  # noqa: PLC0415
        return init.main(a.root, a)
    if a.group == "sandbox":  # it makes its own product, so it runs without one (§29.3)
        from ccp import sandbox  # noqa: PLC0415
        return sandbox.main(a, passthru)
    if a.group == "suite" and a.cmd == "run":  # it runs even where plane.json does not load
        from ccp import suite  # noqa: PLC0415
        return suite.main_run(a, command)
    if a.group == "wt" and a.action == "exec":  # it runs even where this ccp cannot load the checkout's plane.json
        return cmd_wt_exec(a, passthru)
    if a.group == "wt":
        a.command = passthru
    try:
        cfg = config.load(config.find_root(a.root))
    except config.ConfigError as e:
        print(f"ccp: {e}", file=sys.stderr)
        return 2
    if not os.environ.get("QUEUE_ROOT") and envvar("CCP_NO_BINDING_QUEUE") != "1" \
            and (q := product_queue_root(cfg)):
        os.environ["QUEUE_ROOT"] = q
    code = a.fn(cfg, a)
    refresh_board(cfg, a, code)
    return code
