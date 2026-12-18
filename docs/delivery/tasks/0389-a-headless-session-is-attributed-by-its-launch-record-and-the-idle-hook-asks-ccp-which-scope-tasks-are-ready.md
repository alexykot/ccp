---
task_id: 0389-a-headless-session-is-attributed-by-its-launch-record-and-the-idle-hook-asks-ccp-which-scope-tasks-are-ready
title: A headless session's seat and ref come from its launch record, one per call, and its usage row holds only its numbers under the session id ccp chose; the runner-idle hook takes the scope's ready tasks from a ccp function on plain values, reading statuses and dependencies as ccp tasks next does
status: pending
kind: feature
depends_on: []
spec_refs: ["S18", "S24"]
rule_refs: ["E7", "E9"]
review_refs: ["ar-20261210T152746Z-2473#F04", "ar-20261210T152746Z-2473#F06"]
review_point: R46
paths: ["ccp/headless.py", "ccp/usage.py", "ccp/seats.py", "ccp/architect.py", "ccp/estimator.py", "ccp/board_page.html", "ccp/runnerscope.py", "plugin/hooks/runner-idle.sh", "tests/test_usage.py", "tests/test_board_seats.py", "tests/test_architect.py", "tests/test_estimator.py", "tests/test_headless.py", "tests/test_runner_scope.py", "tests/test_parallel_hook.py", "tests/test_runner_idle_rotation.py", "docs/design/allowance.md", "docs/design/board.md", "contracts/headless_launch.schema.json"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-10
updated: 2026-12-18
---

# Task: 0389-a-headless-session-is-attributed-by-its-launch-record-and-the-idle-hook-asks-ccp-which-scope-tasks-are-ready

## Intent

A headless child has one record of who launched it and why, its launch record, and the usage numbers it printed
join it by session id. A child that dies before printing its JSON is still its seat's, and the estimator's two
records of one call name the same call. The runner-idle hook decides nothing ccp already decides: which scope tasks
are ready is a ccp function the hook calls with what it read, so a change to the statuses or the readiness rule is
made once.

## Context (not checked)

Findings F04 and F06 of architect pass `ar-20261210T152746Z-2473`
(`docs/delivery/reviews/ar-20261210T152746Z-2473.md`).

The lead's ruling on the review of this triage (2026-12-10), verbatim:

> **6, 0389.** Add `docs/design/allowance.md`, `docs/design/board.md` and `contracts/headless_launch.schema.json` to `paths`, with a one-line ruling for each:
> - the `kind` in allowance.md:131 goes;
> - board.md:47 names the launch record;
> - the schema's `ref` description reads `<run_id>:<tid>:<attempt>`.

Measured at `39bacf9e` (origin/main after 0387 and #477, which changed none of this task's paths; no line below
moved):
- F04: `headless.record_launch` (`ccp/headless.py:52-66`) writes `QUEUE_ROOT/headless/<session_id>.json`
  (`session_id`, `seat`, `project_id`, `launched_at`, `ref`) before each child, with the session id ccp chose;
  nothing in ccp reads those records yet. `usage.record_headless` (`ccp/usage.py:1366-1392`) appends
  `board/headless-usage.jsonl` after the run: `at`, `kind`, `review_id`, `models`, the totals and the child's own
  `session_id` from its JSON (`git grep -nE '"kind": kind|"review_id": review_id' -- ccp/usage.py` → 1 line,
  :1386). Seat attribution reads only those rows: `usage.fold`'s `headless_sessions` (:180-182) and
  `seats.py:193`. The architect records `ref=rid` and `kind=architect-<mode>`, `review_id=rid` (`ccp/architect.py:685,
  709`); the estimator records `ref=run_id` once per `call` (`ccp/estimator.py:431`) and
  `review_id=f"{run_id}:{tid}:{attempt}"` per attempt (:497). The board's "Headless runs" table shows each row's
  `kind`, with `review_id` as its title (`ccp/board_page.html:939-941`). `tests/test_architect.py:47-48` reads the
  row's `kind` and the stub child's `session_id` (`stub`, not the id ccp chose).
- The docs: `docs/design/allowance.md:131` says the estimator's usage row is of kind `estimator`;
  `docs/design/board.md:47` names a headless session by its seat tag or "its id in `headless-usage.jsonl`"; the
  `ref` description in `contracts/headless_launch.schema.json:37` says "the estimator's run id".
- SPEC §24.4: "a plane-launched headless session (architect, estimator) is its kind's seat, its subagents included;
  `board/headless-usage.jsonl` records the session id". It stays true as ruled (the row keeps the session id), so
  the SPEC does not change; §23.7 already lists the launch record.
- F06: `plugin/hooks/runner-idle.sh:198-213` decides readiness itself: settled is a queue status in `("done",
  "dropped")`, a dependency is met by `done` in the queue or the file, `depends_on` is split on commas, and a task is
  ready when its status is `in_progress`, or `pending` or `blocked` with every dependency met; `task_open` (:240-241)
  repeats the terminal pair. `git grep -n -e '"done"' -e '"dropped"' -e in_progress -e depends_on --
  plugin/hooks/runner-idle.sh` → 6 lines. ccp reads a legacy status through `tasklog.canonical_status`
  (`in_progress` and `blocked` are `pending`, `ccp/tasklog.py:79, 214-220`) and `tasklog.ranked` needs every
  dependency `done`, so the hook differs on a legacy `in_progress` task with a dependency not done: the hook calls
  it ready, `ccp tasks next` does not. The hook already imports `ccp.lib` from the plane (:180-193) for
  `held_tasks`, and `ccp.config` and `ccp.parallel` (:221-226).

**Ruled.**
- `ccp/headless.py` gets the one reader of the launch records, `launches(q) -> {session_id: record}` (a record that
  does not read is left out). `usage.record_headless(q, session_id, res)`: the caller passes the session id
  `record_launch` returned; the row holds `at`, `session_id` and the numbers (`models`, `total_cost_usd`,
  `duration_ms`, `num_turns`), and is written only when the child printed its usage; it no longer carries `kind` or
  `review_id`.
- `usage.fold` attributes a session by its launch record's `seat`. A row with no launch record (written before
  launch records existed) keeps its own `kind` as its seat and `review_id` as its ref: `board/headless-usage.jsonl`
  is append-only and never rewritten (E9). `fold`'s `headless` list is one entry per session in either record, with
  `session_id`, `seat`, `ref`, `at` (the launch time, else the row's) and the row's numbers when it has them;
  `seats.py` reads its session ids from that list, and the board's table shows `seat` and `ref`.
- The estimator gives `record_launch` the call's own ref, `f"{run_id}:{tid}:{attempt}"` (`call` takes it), so each
  attempt's launch record names it.
- `ccp/runnerscope.py`: `scope_ready(scope, tasks, statuses, held, waiting) -> list[str]`, on plain values: `scope`
  the ids in order; `tasks` the task log's rows as `ccp tasks list --json` gives them; `statuses` the queue's status
  by id; `held` and `waiting` id sets (the hook's `held_tasks` and runtime waits). A task is ready when it is in
  `tasks`, not held, settled (a queue status in `tasklog.TERMINAL`) or waiting, its status read through
  `tasklog.canonical_status` is `pending`, and every dependency is `done` in the queue or the log. The hook calls it
  and takes `task_open`'s terminal statuses from `tasklog.TERMINAL`; its slot, in-flight and architect logic stay.
  A legacy `in_progress` task is then ready as `ccp tasks next` reads it.
- `docs/design/allowance.md:131`: the parenthesis naming the row's kind, `estimator`, goes.
- `docs/design/board.md:47` names the launch record: a headless session is one whose rows are tagged with a seat, or
  that has a launch record (`QUEUE_ROOT/headless/`), or, from before launch records, whose id is in
  `headless-usage.jsonl`.
- `contracts/headless_launch.schema.json`: the `ref` description reads the architect's review id, the estimator's
  `<run_id>:<tid>:<attempt>`.

**How this fits with 0191** (on hold; its `paths` hold `ccp/usage.py` and all of `tests/`): recorded as a clash.

## Scope

- **In:** the files in `paths`.
- **Out:** the SPEC (above); pruning `QUEUE_ROOT/headless/` (ADR-0047's later task); the hook's slot, in-flight,
  rotation and architect logic; `ccp tasks next` itself.

## dod_checks

- id: `code-01`
  story: As the operator reading usage, a headless session is its launch record's seat, whether or not it printed its usage.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nE '"kind": kind|"review_id": review_id' -- ccp/usage.py`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_usage.HeadlessSessions.test_a_launched_session_with_no_usage_row_is_its_seat tests.test_usage.HeadlessSessions.test_a_usage_row_takes_its_seat_and_ref_from_the_launch_record tests.test_usage.HeadlessSessions.test_a_row_from_before_launch_records_keeps_its_kind tests.test_estimator.LaunchRecords.test_each_attempt_s_launch_record_names_the_attempt tests.test_board_seats tests.test_headless tests.test_architect`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`39bacf9e`): step 1 exit 0, 1 line (`ccp/usage.py:1386`); step 2 exit 1, 4 errors: the named tests do not exist.
- id: `code-02`
  story: As the runner, the idle hook calls the scope ready exactly as ccp reads statuses and dependencies.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -n -e '"done"' -e '"dropped"' -e in_progress -e depends_on -- plugin/hooks/runner-idle.sh`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_runner_scope.ScopeReady.test_a_dependency_done_in_the_queue_or_the_log_meets_it tests.test_runner_scope.ScopeReady.test_a_settled_held_or_waiting_task_is_not_ready tests.test_runner_scope.ScopeReady.test_a_legacy_status_reads_as_ccp_reads_it tests.test_parallel_hook tests.test_runner_idle_rotation`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`39bacf9e`): step 1 exit 0, 6 lines; step 2 exit 1, 3 errors: the named tests do not exist.
- id: `doc-01`
  story: As a maintainer reading the design docs and the contract, they describe the launch record as it is.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE '\(kind .estimator.\)' -- docs/design/allowance.md`.
    2. Run `git grep -n 'launch record' -- docs/design/board.md`.
    3. Run `git grep -nE 'run_id.:.tid.:.attempt' -- contracts/headless_launch.schema.json`.
  expect: step 1 prints nothing (git grep's exit 1); steps 2 and 3 each print at least 1 line.
  dry run (`39bacf9e`): step 1 exit 0, 1 line (`docs/design/allowance.md:131`); steps 2 and 3 exit 1, nothing.

## Implementation notes

## Verification notes
