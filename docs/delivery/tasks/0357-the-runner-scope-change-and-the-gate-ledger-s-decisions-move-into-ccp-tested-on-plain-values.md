---
task_id: 0357-the-runner-scope-change-and-the-gate-ledger-s-decisions-move-into-ccp-tested-on-plain-values
title: The lead's runner-scope change and the gate ledger's transitions and exit codes move out of scripts/observability/team.py into ccp functions on plain values, tested there, with one team.sh wiring test each; 0351's untested branches and call-site arguments get their tests
status: done
kind: refactor
depends_on: []
rule_refs: ["E7", "E15"]
review_refs: ["ar-20261130T163933Z-c749#F01"]
review_point: R40
paths: ["ccp/runnerscope.py", "ccp/gateledger.py", "ccp/CLAUDE.md", "scripts/observability/team.py", "scripts/observability/CLAUDE.md", "tests/test_runner_scope.py", "tests/test_gate_ledger.py", "tests/test_team_hosting.py", "tests/test_team_dry_run.py"]
clashes_with: ["0191-the-grace-release-ends", "0356-a-constant-no-bound-product-sets-is-ignored-and-the-prompt-audit-keeps-no-body-and-is-pruned-by-its-stamp"]
adopt: "none"
created: 2026-11-30
updated: 2026-11-30
---

# Task: 0357-the-runner-scope-change-and-the-gate-ledger-s-decisions-move-into-ccp-tested-on-plain-values

## Intent

The two decisions `scripts/observability/team.py` still makes inline, which tasks a lead's `team.sh runner scope`
leaves in a running runner's scope (and when it refuses), and how a gate moves and what `team.sh gate status` exits
with, are ccp functions on plain values, each branch unit-tested without a fixture repo or a `team.sh` subprocess, as
house rule E7 says. `team.py` keeps the reading, the writing and the messages to teammates. Nothing a lead or runner
sees changes: the same refusals, messages and exit codes.

## Context (not checked)

Finding F01 of architect pass `ar-20261130T163933Z-c749` (`docs/delivery/reviews/ar-20261130T163933Z-c749.md`), and
the follow-ups of 0351's reviewer and verifier that the lead passed to this triage: two branches of 0351's functions
pinned by no test, and two of `team.py`'s call-site arguments pinned by no test after 0351's ruled cuts.

0191 (on hold; it removes the moved keys' fallback reads, and its `paths` hold all of `tests/`) rules on no decision
this task moves; whichever lands second rebases. 0356 also edits `scripts/observability/team.py` (its `product_config`
and the lead-audit `keep_body` test in `tests/test_team_hosting.py`), so the two are recorded as a clash and never run
together. That is a file overlap, not a logic clash: neither rules on what the other changes, and it is recorded
only so the two are not built at once on one code file. 0359 also edits `scripts/observability/CLAUDE.md` (its
sentence on `spec_maintainer.py`'s launch, not the gate or scope lines this task adds) and `tests/test_team_hosting.py`;
0358 overlaps this task only in `tests/test_team_hosting.py`. Doc and test overlaps are recorded as no clash: whichever
lands second rebases.

Measured at `d4c05395`:

- `wc -l scripts/observability/team.py` at `d4c05395`: 956 lines.
- `git grep -nE 'needs --add IDS|in flight \(work.json in_flight\)|leave the scope empty|is already closed|--decision must be approved or refused|--resolution and --authority are required|--by must be one of' -- scripts/observability/team.py`
  at `d4c05395`: 7 lines, the four refusals of `"def _runner_scope"` but its status check and the three of
  `"def cmd_gate"`'s `decide` branch besides its already-closed refusal, all inline `die(...)` calls.
- `"def _runner_scope"` also refuses a runner that is not `running` or `draining` and computes `scope`, `added` and
  `removed` inline; `"def cmd_gate"`'s `status` branch computes its exit code inline (`0` closed and approved, `4`
  refused, `3` otherwise); `DECIDERS` is `team.py`'s.
- The end-to-end tests of these branches: `tests.test_team_hosting.TestRunner.test_scope_add_remove` (its four
  refusal lines after `# refusals:`), `test_scope_remove_refuses_any_task_in_flight`, and
  `tests.test_team_hosting.TestGates.test_open_decide_status` and `test_ask_operator_then_decide_marks_the_operator`;
  `grep -c "    def test_" tests/test_team_hosting.py` at `d4c05395`: 53 tests (the health summary: 42 s, the fifth
  slowest module).
- 0351's follow-ups, from its review and verify reports: `tests.test_runner_scope.PointScope.test_an_unknown_review_point_refuses_before_anything`
  calls `point_scope` only with `--scope` not given, so the mutant `if problem_given and not scope_given:` survives;
  `tests.test_runner_scope.ReadinessChecks.test_closed_point_failures_are_counted_and_the_first_five_named` passes two
  entries, so `closed_points`' five-entry cap is not pinned (the `held[:4]` mutant survives); and `team.py`'s
  `readiness_checks(..., errs, ...)` and `point_scope(..., bool(args.scope), ...)` arguments are pinned by no test.
  Both mutants survive at `d4c05395`: each applied by hand to a scratch clone, then
  `python3 -B -m unittest tests.test_runner_scope.PointScope.test_an_unknown_review_point_refuses_before_anything tests.test_runner_scope.ReadinessChecks.test_closed_point_failures_are_counted_and_the_first_five_named`
  prints `OK`.

**Ruled.**

- `ccp/runnerscope.py` gains two functions, because today's order puts the task-log check between them:
  `scope_request(add, remove, status)` raises `QueueError` with exit 2 and today's message for neither list given,
  then for a work.json `status` other than `running` or `draining`; `scope_change(old, add, remove, in_flight,
  task_id, phase)`, given work.json's `scope`, `in_flight`, `task_id` and `phase` and the two id lists, returns
  `(scope, added, removed)` as `_runner_scope` computes them, or raises `QueueError` with exit 2 and today's message
  for a `--remove` id the runner holds (in `in_flight`, or `task_id` with a phase other than none, empty, `done` or
  `idle`), then for a result that is empty. `_runner_scope` calls `scope_request`, then `sm.check_task_ids` for
  `--add` and `--remove` (where it is today, so its refusal keeps its place), then `scope_change`; it keeps the
  audit, the event, the work.json write and the action. The order and every message stay as today.
- `ccp/gateledger.py` (new) holds `DECIDERS` (moved from `team.py`), `status_code(gate)` (the `status` branch's exit
  code) and `decision(gate, decision, resolution, authority, by)`: it returns the fields `decide` sets (`status`,
  `decision`, `decided_by`, `authority`, `resolution`; the caller adds the clock's `decided_at` and `updated_at`), the
  default `by` derived as now from whether the gate waits on the operator, or raises `QueueError` with exit 2 and
  today's message for: a gate already closed; a decision other than `approved` or `refused`; no resolution or no
  authority; a `by` not in `DECIDERS`. The already-closed refusal also stays ahead of `ask-operator`, through the same
  function or a `closed(gate)` helper of the module. `cmd_gate` keeps the reads, writes, events, waits, notices and
  the secret refusal, and calls them.
- Both modules take no config and do no file, git or process work; each refusal is turned into `team.py`'s `die` as
  0351's `refusing` does. Messages and exit codes do not change.
- Tests: `tests/test_runner_scope.py` gains a class for `scope_request` and `scope_change`, a case per branch; `tests/test_gate_ledger.py`
  (new) tests `status_code` and `decision` per branch. By E15, in the same change: the four refusal lines of
  `test_scope_add_remove` go, and `test_scope_remove_refuses_any_task_in_flight` stays as the scope change's one
  wiring refusal; `test_open_decide_status` loses its missing-authority refusal line and keeps the rest as the gate's
  wiring. Every other end-to-end test stays. No other test expectation changes.
- 0351's follow-ups: `test_an_unknown_review_point_refuses_before_anything` also asserts the refusal with `--scope`
  given; `test_closed_point_failures_are_counted_and_the_first_five_named` passes seven entries and asserts the
  `7 failure(s)` detail naming the first five; the comment above `PointScope`'s no-problem call says "no problem, no
  warning". Two wiring tests: `tests.test_team_dry_run.TestSpawnDryRun.test_a_failing_tasks_check_makes_the_dry_run_not_ready`
  (a scope whose task log fails `tasks check`: the dry run's readiness is not ready, naming the check), and
  `tests.test_team_hosting.TestRunner.test_a_given_scope_with_a_review_point_is_kept` (`runner spawn --scope X
  --review-point R` spawns with scope X).
- `ccp/CLAUDE.md` names `gateledger.py`; `scripts/observability/CLAUDE.md` says the gate ledger's decisions come from
  it and the scope change from `ccp/runnerscope.py`.
- No SPEC change: `git grep -n 'team.py' -- docs/spec` at `d4c05395` prints no line stating where these decisions live.

## Scope

- **In:** `ccp/runnerscope.py`; `ccp/gateledger.py` (new); `ccp/CLAUDE.md`; `scripts/observability/team.py`;
  `scripts/observability/CLAUDE.md`; `tests/test_runner_scope.py`; `tests/test_gate_ledger.py` (new);
  `tests/test_team_hosting.py`; `tests/test_team_dry_run.py`.
- **Out:** `team.py`'s prompt-audit and `product_config` code (0356); any new `ccp` command; the SPEC; the NIT on
  `refactor_scope` stringifying work.json's refactor entries (no writer emits a non-string; rejected in the record).

## dod_checks

- id: `code-01`
  story: As a maintainer, the scope change and the gate's decisions are tested on plain values, and the lead's commands still work.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_gate_ledger tests.test_runner_scope tests.test_team_hosting tests.test_team_dry_run`.
  expect: exit 0.
  dry run (`d4c05395`): exit 1 (`ModuleNotFoundError: No module named 'tests.test_gate_ledger'`).
- id: `code-02`
  story: As a maintainer, team.py no longer holds the refusals; ccp does.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'needs --add IDS|in flight \(work.json in_flight\)|leave the scope empty|is already closed|--decision must be approved or refused|--resolution and --authority are required|--by must be one of' -- scripts/observability/team.py`.
    2. Run `git grep -nwE 'def (scope_request|scope_change|status_code|decision)' -- ccp/runnerscope.py ccp/gateledger.py`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 prints four lines, one per name.
  dry run (`ec7366dc`): step 1 printed 7 lines; step 2 printed nothing (exit 1).
- id: `test-01`
  story: As a maintainer, 0351's two unpinned branches and two unpinned call-site arguments are tested, and the two mutants that survived 0351's tests are killed.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_runner_scope.PointScope.test_an_unknown_review_point_refuses_before_anything tests.test_runner_scope.ReadinessChecks.test_closed_point_failures_are_counted_and_the_first_five_named tests.test_team_dry_run.TestSpawnDryRun.test_a_failing_tasks_check_makes_the_dry_run_not_ready tests.test_team_hosting.TestRunner.test_a_given_scope_with_a_review_point_is_kept`.
    2. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_runner_scope.PointScope.test_an_unknown_review_point_refuses_before_anything --mutant 'ccp/runnerscope.py:if problem_given:=>if problem_given and not scope_given:'`.
    3. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_runner_scope.ReadinessChecks.test_closed_point_failures_are_counted_and_the_first_five_named --mutant 'ccp/runnerscope.py:held[:5]=>held[:4]'`.
  expect: step 1 exits 0; steps 2 and 3 each print their mutant `killed`.
  dry run (`ec7366dc`): step 1 exit 1 (`AttributeError: type object 'TestSpawnDryRun' has no attribute 'test_a_failing_tasks_check_makes_the_dry_run_not_ready'`); steps 2 and 3 not run (they hold `<your run>`); run by hand, each mutant applied to a scratch clone at `d4c05395` and its named test run: `OK`, so each survives.

## Implementation notes

- `ccp/runnerscope.py` gains `scope_request` and `scope_change`; `ccp/gateledger.py` (new) holds `DECIDERS`,
  `status_code`, `closed` and `decision`. `team.py`'s `_runner_scope` calls `scope_request`, `sm.check_task_ids` for
  `--add` and `--remove`, then `scope_change`; `cmd_gate` calls `status_code`, `closed` (ahead of `ask-operator`, where
  the refusal was) and `decision`. Both go through `refusing`, which now names `gateledger` besides `runnerscope`.
- Choices the task left open, the narrowest reading: `closed(gate)` returns None and raises (it is not a predicate);
  `decision` re-checks `closed`, so it is right alone as the task's text has it; the gate's `decided_by` for the
  `gate decided` event comes from the fields `decision` returns.
- Premises re-measured at `1a81e22e`: the refusal grep still prints 7 lines (`team.py` is 943 lines after 0356, not
  956); `test_team_hosting.py` has 46 tests by the task's count (53 at `d4c05395`, 0356 and 0359 removed some).
- E15: the four refusal lines of `test_scope_add_remove` (with their comment and the `runner stop` only they needed)
  and `test_open_decide_status`'s missing-authority line are gone; their branches are `ScopeRequest`, `ScopeChange`
  (`tests/test_runner_scope.py`) and `tests/test_gate_ledger.py`.
- `ReadinessChecks`' closed-point test passes seven entries; the unknown-review-point test also refuses with `--scope`
  given; the comment above `PointScope`'s no-problem call reads "no problem, no warning".
- Fix round 1: the new refusal tests assert each refusal's exit code and a distinguishing token inline (`assertIn`), no
  hoisted message constants, so no 40+ character prose literal is added (the review's MINOR, first option). The
  `DECIDERS` copied-literal test is dropped (NIT): the accepted and refused deciders are pinned by behaviour.

## Verification notes
- 2026-11-30 — verifier, PR #439 head `2bc59a9` (squash `015274a`): APPROVE. Passed: code-01, code-02, test-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0357-the-runner-scope-change-and-the-gate-ledger-s-decisions-move-into-ccp-tested-on-plain-values.json.

