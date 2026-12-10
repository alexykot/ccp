---
task_id: 0392-ccp-tasks-close-moves-a-review-point-to-current-and-to-closed-in-its-reconcile-commit
title: ccp tasks close writes the review-point register's statuses in the reconcile commit it already makes; the runner's point becomes current, with an opened date if it has none, and the point that was current becomes closed when none of its tasks is open, else planned; a point none of whose tasks is left open becomes closed, dated that day; the register is part of the task log for orphans and the behind-tip check; with §10.5, §10.7 and §22.2 for the operator to sign
status: pending
kind: feature
depends_on: []
spec_refs: ["S10", "S22"]
rule_refs: ["E15"]
review_refs: ["ar-20261210T152746Z-2473#F07"]
review_point: R46
paths: ["ccp/reviewpoints.py", "ccp/lifecycle.py", "docs/spec/02-delivery.md", "docs/spec/03-quality.md", "tests/test_review_points.py"]
clashes_with: ["0191-the-grace-release-ends", "0387-the-director-dispatches-the-operator-s-notices-and-records-them-via-director"]
sign_off: brief
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0392-ccp-tasks-close-moves-a-review-point-to-current-and-to-closed-in-its-reconcile-commit

## Intent

A reader without a queue (the forecast, the plan, a clone of the product) can tell from the register which review
point is running and which are finished, with their dates, because ccp writes each move. Nobody keeps the status by
hand, so it does not drift.

## Context (not checked)

Finding F07 of architect pass `ar-20261210T152746Z-2473` (`docs/delivery/reviews/ar-20261210T152746Z-2473.md`).
The triage PR closed R44 and made R45 current by hand, for the last time.

**Ruled** (the lead, 2026-12-10). The ruling first, then the answer to how it is made, verbatim:

> **F07 → the lead decides:** ccp writes a review point's status transitions. `team.sh runner spawn --review-point` sets that point `current`, and the reconcile or close that finishes a point's last task sets it `closed` with its date. The register stays readable without a queue and keeps closed points' dates. It becomes a task.

> F07 answer, repeated in case my earlier reply crossed with your message: **(b), and yes.**
> - Close makes both transitions inside the reconcile commit it already makes. It sets the runner's point `current` (and `opened`, if the point has none) unless it already is. When this close finishes the point's last open task, it sets the point `closed`, dated today. Spawn stays queue-only.
> - When a point becomes current, the old current point is demoted: to `closed` if all its tasks are done, otherwise to `planned`. That keeps §22.2's "at most one current".
> - Reason: one writer, no new git path, and a lag of one task is cheap.

Measured at `e9b8dbc6`:
- Nothing in ccp or scripts writes a point's `status`: `git log -- docs/delivery/review-points.yaml` shows only
  triage commits. Readers: `reviewpoints.current` (`ccp/reviewpoints.py:241-242`), `ccp/plan.py:312-320` (the
  register's current point and its mismatch line against the runner's) and `ccp/forecast.py:955` (the fallback
  point).
- §22.2: a point is `planned`, `current` or `closed`, "at most one current"; `closed:` only on a closed point;
  "The task-log owner writes it with the operator; no tool or seat invents a name." The check refuses two current
  points and a closed date on a point that is not closed.
- Close's reconcile (`_reconcile_once`, `ccp/lifecycle.py:1977-2026`, §10.5) runs in its merge worktree, detached
  at `origin/<integration>`. It marks the task file done and stamps `work.json`'s `review_point` into it when the
  file has none (`review_point_stamp`, :1114). It then writes the index and the log entry, and commits every changed
  path (`_changed`, :2019) and pushes with `_push`'s rebase and one retry (:1416-1425). A register edit made there
  lands in the same commit.
- `lifecycle.task_log_paths` (:1439-1446) is the task files, `INDEX.yaml` and the reconcile log. Two readers skip
  those paths: `ccp tasks orphans` (§10.7 rule 4, `ccp/health.py:161-176`) and the behind-tip check (§16.5 rule 4,
  `_tip_pathspec`, :1545-1548; `ccp/prompt.py:532`). Without the register among them, a reconcile that moves a
  point would put every in-flight head behind the tip.
- `tests/test_review_points.py` holds the register's plain-value tests (`Register`) and spawn's (`Spawn`).

**Built as ruled:**
- `ccp/reviewpoints.py` takes a decision on plain values (E15): `transitions(entries, rows, run_point, task_point,
  day) -> list[(id, status, dates)]`. `rows` are the task log's rows after the close (`task_rows`); a task is open
  while it is neither `done` nor `dropped`. The moves:
  - `run_point` (`work.json`'s) becomes `current`, with `opened: day` if it has none, unless it is already current
    or closed.
  - When it does, the point that was current becomes `closed`, dated `day`, if none of its tasks is open, and
    otherwise `planned`.
  - `task_point` (the one the task carries, or close's stamp) becomes `closed`, dated `day`, when none of its tasks
    is open and it is not already closed.

  A closed point is never reopened. A point that is not in the register, or a product with no register, moves
  nothing.
- A second function writes the moves into the register's text and keeps every other byte, a CRLF file included.
- `_reconcile_once`, after the task file is marked done, applies the moves when there are any. They land in the
  reconcile commit. A re-run after a landed reconcile finds nothing left to move.
- `task_log_paths` adds the register's path, so orphans and the behind-tip check skip a register move.
- Spawn stays queue-only, and `scripts/observability/team.py` does not change.

**How this fits with 0387** (pending, R45; its `paths` hold `docs/spec/02-delivery.md`): recorded as a clash, so
the two run one at a time.
**With 0388** (R46): both change `ccp/lifecycle.py`, but different functions (0388 changes the lead-command
messages). Under `parallel.schedule: clashes` they may run together, so no clash is recorded.
**With 0390** (R46): different passages of the same two SPEC files, so no clash.
**With 0191** (on hold; its `paths` hold the SPEC and all of `tests/`): recorded as a clash.

## Scope

- **In:** the files in `paths`; the SPEC, for the operator to sign:

  CURRENT (`docs/spec/03-quality.md` at `e9b8dbc6`), §22.2, the register's second bullet:
  > - The task-log owner writes it with the operator; no tool or seat invents a name.

  PROPOSED:
  > - The task-log owner writes it with the operator; no tool or seat invents a name. `ccp tasks close` moves the points' `status` and dates, in its reconcile commit (§10.5), and nothing else: the runner's review point (`work.json`'s) becomes `current`, with an `opened` date if it has none, and the point that was `current` becomes `closed` if none of its tasks is open, else `planned`; a point none of whose tasks is left open becomes `closed`, dated that day. A task is open while it is neither `done` nor `dropped`. A closed point stays closed.

  CURRENT (`docs/spec/02-delivery.md` at `e9b8dbc6`), §10.5, item 2 (Reconcile), its start:
  > 2. **Reconcile:** the task file's status and Verification notes line (from the verifier's record), dated by the clock; `review_point` stamped when the task has none;

  PROPOSED:
  > 2. **Reconcile:** the task file's status and Verification notes line (from the verifier's record), dated by the clock; `review_point` stamped when the task has none; the register's status moves (§22.2);

  CURRENT (`docs/spec/02-delivery.md` at `e9b8dbc6`), §10.7, rule 4:
  > 4. it changes nothing outside the task log (its task files, `INDEX.yaml`, the reconcile log) and the SPEC files (`spec_paths`): the lead's own task-log commits and spec rulings, however they were merged.

  PROPOSED:
  > 4. it changes nothing outside the task log (its task files, `INDEX.yaml`, the reconcile log, the review-point register) and the SPEC files (`spec_paths`): the lead's own task-log commits and spec rulings, however they were merged.

  The rest of §10.5, §10.7 and §22.2 is unchanged.
- **Out:**
  - spawn and `scripts/observability/team.py` (spawn stays queue-only, as ruled);
  - the register's other fields and its check;
  - `ccp review-points tag|migrate` and `ccp tasks backfill-review-points`;
  - reopening a closed point.

## dod_checks

- id: `spec-01`
  story: As the operator, the SPEC text I signed is the text that landed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0392`.
  expect: exit 0.
  dry run (`e9b8dbc6`): exit 1: each PROPOSED is not in the SPEC.
- id: `code-01`
  story: As a maintainer, the register's moves are one decision on plain values: one current point, closed dates kept, a closed point never reopened.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_review_points.Transitions.test_the_runner_s_point_becomes_current_and_the_old_one_closed_or_planned tests.test_review_points.Transitions.test_a_point_with_no_open_task_closes_dated_that_day tests.test_review_points.Transitions.test_a_closed_point_stays_closed tests.test_review_points.Transitions.test_a_move_keeps_every_other_byte tests.test_review_points.Register`.
  expect: exit 0.
  dry run (`e9b8dbc6`): exit 1, 4 errors: the named tests do not exist.
- id: `code-02`
  story: As a reader without a queue, the register moves in the reconcile commit, and a register move is part of the task log.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_review_points.CloseMovesThePoint.test_the_first_close_makes_the_runner_s_point_current_in_its_reconcile_commit tests.test_review_points.CloseMovesThePoint.test_the_close_of_the_last_open_task_closes_the_point tests.test_review_points.CloseMovesThePoint.test_a_register_move_puts_no_head_behind_the_tip_and_is_no_orphan tests.test_review_points.Spawn`.
  expect: exit 0.
  dry run (`e9b8dbc6`): exit 1, 3 errors: the named tests do not exist.

## Implementation notes

## Verification notes
