---
task_id: 0364-the-architect-board-and-runner-constants-end-and-a-runner-rotates-by-task-count-alone
title: The architect seat's tuning constants, the board's refresh and the binding's three runner limits, set by no bound product, end as removed keys, so the binding constants' registry goes and a runner rotates by its task count alone, with their load checks, the branches only another value reached, their tests' knobs, the runner brief and their signed §2.6, §10.2 and §20.4 sentences; the tombstone test of a renamed gate verb goes
status: done
kind: feature
depends_on: ["0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end"]
spec_refs: ["S2", "S10", "S20", "S29"]
review_refs: ["ar-20261201T043621Z-0ea1#F09"]
review_point: R41
paths: ["ccp/config.py", "ccp/lib.py", "ccp/lifecycle.py", "ccp/upgrade.py", "ccp/cli.py", "ccp/tasklog.py", "ccp/board.py", "ccp/usage.py", "plugin/agents/delivery-runner.md", "plugin/hooks/runner-idle.sh", "docs/design/architect.md", "contracts/plane_config.schema.json", "docs/spec/01-model.md", "docs/spec/02-delivery.md", "docs/spec/03-quality.md", "tests/test_plane_json_constants.py", "tests/test_short_plane_json.py", "tests/test_plane_config_defaults.py", "tests/test_config_unknown_keys.py", "tests/test_architect_default_on.py", "tests/test_architect_on.py", "tests/test_kinds.py", "tests/test_rules.py", "tests/test_team_hosting.py", "tests/test_toolkit.py", "tests/test_init.py", "tests/test_init_session_settings.py", "tests/test_rotation.py", "tests/rotation_fixture.py", "tests/test_rotation_refill.py", "tests/test_runner_idle_rotation.py", "tests/test_short_binding.py", "tests/test_tasklog_adopt.py", "contracts/project.schema.json", "ccp/init.py", "docs/design/team.md", "plugin/skills/writing-tasks/SKILL.md"]
clashes_with: ["0191-the-grace-release-ends", "0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end", "0362-the-suite-gate-health-and-timeout-constants-end", "0363-the-allowance-parallel-and-usage-advice-constants-end"]
sign_off: brief
adopt: "none"
created: 2026-12-01
updated: 2026-12-03
---

# Task: 0364-the-architect-board-and-runner-constants-end-and-a-runner-rotates-by-task-count-alone

## Intent

The architect seat's tuning figures and refactor mode, the board's refresh interval and the binding's runner limits
are the plane's constants with no second path: a product or binding that sets one gets the removed key's warning
naming the constant and the value is ignored. A runner's rotation is due after 4 tasks, never by its request
context, so the context trigger and its code go. The tests hold the constants instead of setting them as knobs, and
the SPEC and the runner's brief no longer describe a value a product or binding still sets.

## Context (not checked)

The operator's answer of 2026-11-30 ("Do them all soon", recorded under triage `ar-20261130T163933Z-c749`'s
questions): every constant key no bound product sets ends now. This is the fourth of four tasks by block; it depends
on 0361, which rules the mechanism (an ended key is a `REMOVED` outcome built from `_ENDED_KEYS`, its value kept in
its block's defaults dict for its readers, or a plain `REMOVED` entry when no reader is left), and shares
`ccp/config.py`, the schema and `tests/test_plane_json_constants.py` with 0361, 0362 and 0363, so the four are in
`clashes_with`.

Also finding F09 of architect pass `ar-20261201T043621Z-0ea1` (`docs/delivery/reviews/ar-20261201T043621Z-0ea1.md`):
`tests.test_team_hosting.TestGates.test_the_pre_rename_ask_verb_is_gone` pins a retired verb's absence (E4), built
from three literals; `test_ask_operator_then_decide_marks_the_operator` covers the current verb.

**The keys.** plane.json (7), set by no bound product's `docs/delivery/plane.json` at its integration branch (the
triage's read-only scan, recorded in 0361's Context): `architect`'s `max_days`, `drift_ratio`, `grace_tasks`,
`triage_grace_tasks`, `refactor_in_scope` and `call_timeout_minutes`, and `board.refresh_minutes`. The binding (3),
set by no binding: `runner.rotate_after_tasks` (4), `runner.rotate_at_context_tokens` (off) and
`runner.idle_block_limit` (3). The implementer re-reads which keys a bound product or binding sets at its base and
stops with a scope question if one of these is now set.

**Ending the context trigger is a § change** beyond the signed §29.3: with `rotate_at_context_tokens` off and no
binding able to set it, the context trigger can never fire, so its code goes and §2.6 and §10.2 step 4 stop naming
it. The operator signs it with this brief (question 4 of triage `ar-20261201T043621Z-0ea1`). A runner may still ask
the lead to rotate it sooner (§10.2 step 4, unchanged).

**The tests that set them as knobs.** The triage's trial at `3b571a5f` (a scratch clone, every plane.json constant but
the three kept ones ignored, `GATE_COLD=1 scripts/gate.sh`), for this task's plane.json keys, failing tests per
module: `tests.test_kinds` 3, `tests.test_short_plane_json` 3, `tests.test_architect_default_on` 2,
`tests.test_team_hosting` 2, and 1 each in `tests.test_init` and `tests.test_toolkit`; `tests.test_architect_on` and
`tests.test_rules` set one too. The trial logged the binding's limits but did not ignore them: the tests that set
one, by `git grep -c 'rotate_after_tasks\|rotate_at_context_tokens\|idle_block_limit' -- tests` at `3b571a5f`, are
`tests/test_rotation.py` (22 lines), `tests/test_short_binding.py` (18), `tests/test_init.py`,
`tests/test_rotation_refill.py`, `tests/test_tasklog_adopt.py` (2 each) and `tests/test_runner_idle_rotation.py` (1).

Measured at `3b571a5f`:
- `git grep -nP '\bat_context\b|binding_constants|registry=|"trigger": "context"' -- ccp scripts plugin` at `3b571a5f`: 12 lines (the
  context trigger in `ccp/lifecycle.py` and `ccp/lib.py`, the registry in `ccp/lib.py`, `ccp/upgrade.py` and the
  `constant_override` docstring). The pattern reads the variable `at_context` as a whole word, so a correct build's
  removed-key entry naming `runner.rotate_at_context_tokens` does not match it.
- `git grep -n 'context limit' -- plugin ccp` at `3b571a5f`: 3 lines (`plugin/agents/delivery-runner.md`,
  and `ccp/lifecycle.py`'s docstring and reason).
- the load checks: `git grep -cE '(drift_ratio|refactor_in_scope|board\.refresh_minutes) must' -- ccp/config.py` at
  `3b571a5f`: 3 lines; the integer architect keys are checked through `_INTS` (`max_days`, `grace_tasks`,
  `triage_grace_tasks`, `call_timeout_minutes` among its 9 entries, read at `3b571a5f`).
- `git grep -n test_the_pre_rename_ask_verb_is_gone -- tests` at `3b571a5f`: 1 line.
- `git grep -n 'still applies' -- contracts/project.schema.json` at `3b571a5f`: 3 lines, one per runner limit;
  `git grep -n '"constant":' -- ccp/init.py` at `3b571a5f`: 1 line (`binding_shape_warnings`);
  `git grep -n 'request context at its limit' -- docs/design/team.md` at `3b571a5f`: 1 line.

**Ruled.**
- The 7 plane.json keys end through 0361's mechanism (from `_CONSTANT_KEYS` to `_ENDED_KEYS`, or a plain `REMOVED`
  entry for one whose last reader goes); their load checks go (the four leave `_INTS`), and so does each branch only
  a value other than the constant reached: `refactor_in_scope: true` in `ccp/tasklog.py` (the `deps` mode, and
  `False` for a product without the seat, stay), and any other the implementer finds, each named in its report.
  `docs/design/architect.md` stops naming a `true` mode.
- The binding's three limits end: each is a `removed` binding key (`binding_findings`, with a `why` naming the
  constant, as `DERIVED_KEYS` gives one), so `lib.binding_constants`, the `constant` outcome in `binding_findings` and
  `warn_binding`, `constant_override`'s `registry` parameter and `ccp/upgrade.py`'s binding-constant branch go.
  `lib.RUNNER_LIMITS` becomes the two constants by their short names, `{"after_tasks": 4, "idle_limit": 3}`, read by
  `lifecycle.rotation_knobs` (which returns the task count alone) and `ccp/cli.py`'s idle limit; `lib.runner_limits`
  goes. `ccp where` still reports `idle_limit`; `plugin/hooks/runner-idle.sh`'s comment stops naming a binding's value.
- The binding contract and init follow: `contracts/project.schema.json`'s three runner-limit properties hold only
  `default`, `deprecated` and a description starting `Removed (SPEC §29.3)` naming the constant, as 0361 rules for
  plane.json; `init.binding_shape_warnings` in `ccp/init.py` loses its `"constant"` outcome, and its `removed` text
  carries the finding's `why` when it has one, so a kept binding's `rotate_after_tasks` reads "which the plane no
  longer reads (a constant in code, 4)". `tests.test_init`'s
  `test_every_removed_key_and_runner_limit_is_named_and_the_kept_ones_are_not` keeps asserting `a constant in code, 4`
  for `runner.rotate_after_tasks`.
- The context trigger goes: `lifecycle.rotation_due`'s context branch and its `trigger: "context"` result, and
  `usage.runner_context` if nothing else calls it. `plugin/agents/delivery-runner.md` says rotation is due when the
  count reaches 4, and `docs/design/team.md` drops "or the latest request context at its limit".
  `plugin/skills/writing-tasks/SKILL.md` names the refactor mode as the plane's (§20.4), not `refactor_in_scope: "deps"`.
- Tests: as 0361 rules. A rotation test that lowered the task limit records a slot's `tasks_done` at 4 instead; the
  context-trigger tests go with the trigger; `tests.test_short_binding.Limits` tests that a limit a binding sets is a
  removed key. New tests: `tests.test_plane_json_constants.EndedKeys.test_the_architect_and_board_keys_are_ended`
  (each of the 7 keys is a `REMOVED` outcome and none is a `CONSTANT` one) and
  `tests.test_short_binding.Limits.test_a_runner_limit_a_binding_sets_is_removed_naming_the_constant`, replacing
  `test_a_value_other_than_the_constant_applies_with_a_warning_naming_both`.
- F09: `test_the_pre_rename_ask_verb_is_gone` goes.

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, `ccp/lifecycle.py`, `ccp/upgrade.py`,
`plugin/agents/delivery-runner.md`, the schema and all of `tests/`): it ends the grace for the binding's compaction
window (a moved key, not these) and rules on no constant; recorded as a clash because both change the loader, the
binding reader and the runner brief.

## Scope

- **In:** `ccp/config.py`; `ccp/lib.py`; `ccp/lifecycle.py`; `ccp/upgrade.py`; `ccp/cli.py` (the idle limit);
  `ccp/tasklog.py` and `ccp/board.py` (the refactor mode); `ccp/usage.py` (`runner_context`, if unused);
  `plugin/agents/delivery-runner.md`; `plugin/hooks/runner-idle.sh` (its comment); `contracts/project.schema.json`
  (the runner limits); `ccp/init.py` (`binding_shape_warnings`); `docs/design/team.md`;
  `plugin/skills/writing-tasks/SKILL.md` (the refactor mode); `docs/design/architect.md`;
  `contracts/plane_config.schema.json`; the test modules in `paths`; the SPEC, signed:

  CURRENT (`docs/spec/01-model.md` at `3b571a5f`), §2.6:
  > - A runner's rotation is due after 4 tasks, or at a request context of a size that is off unless a binding still sets one (§10.2 step 4, §29.3). With one runner, rotation reads the single-runner fields of `work.json` whatever holder the claim names; only with several runners does the holder pick the slot.

  PROPOSED:
  > - A runner's rotation is due after 4 tasks (§10.2 step 4). With one runner, rotation reads the single-runner
  >   fields of `work.json` whatever holder the claim names; only with several runners does the holder pick the slot.

  CURRENT (`docs/spec/02-delivery.md` at `3b571a5f`), §10.2:
  > The spawn prompt holds nothing else. Unless a product still sets `refactor_in_scope` to `true` or `false` (§20.4, §29.3), a spawn that starts a new review point puts every waiting refactor at the top of the scope it records,

  PROPOSED:
  > The spawn prompt holds nothing else. A spawn that starts a new review point puts every waiting refactor
  >    at the top of the scope it records,

  CURRENT (`docs/spec/02-delivery.md` at `3b571a5f`), §10.2 step 4:
  > 4. **Rotate.** When its slot's `tasks_done` reaches 4, or the runner seat's request context reaches its limit (off unless a binding still sets one, §29.3), rotation is due:

  PROPOSED:
  > 4. **Rotate.** When its slot's `tasks_done` reaches 4, rotation is due:

  CURRENT (`docs/spec/03-quality.md` at `3b571a5f`), §20.4:
  > - **A product that still sets `refactor_in_scope`** (§29.3) keeps its value, with a warning: `true` puts refactors in every runner's scope, `false` runs a refactor only in a scope that names it.

  PROPOSED:
  > - **A `refactor_in_scope` a product sets** is a removed key, ignored with a warning (§29.3).

  Retired: the context trigger in §2.6 and §10.2 step 4, and the `refactor_in_scope` a product still sets in §10.2
  and §20.4. §8.3 (the rotation and idle limit are constants) and §29.3 are unchanged.
- **Out:** the keys of 0361, 0362 and 0363; the other `architect` keys, which are settings; `team.py`'s inline
  refusals (`ar-20261201T043621Z-0ea1` F03, deferred); `docs/ROADMAP.md` and `docs/ENGINEERING.md`.

## dod_checks

- id: `spec-01`
  story: As the operator, §2.6, §10.2 and §20.4 say what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0364`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`3b571a5f`): exit 1, none of the 4 PROPOSED passages found.
- id: `code-01`
  story: As an operator, the architect and board keys and the runner limits are removed keys, rotation follows the task count, and the tests that used them as knobs pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plane_json_constants.EndedKeys.test_the_architect_and_board_keys_are_ended tests.test_short_binding.Limits.test_a_runner_limit_a_binding_sets_is_removed_naming_the_constant tests.test_plane_json_constants tests.test_short_plane_json tests.test_plane_config_defaults tests.test_config_unknown_keys tests.test_architect_default_on tests.test_architect_on tests.test_kinds tests.test_rules tests.test_team_hosting tests.test_toolkit tests.test_init tests.test_init_session_settings tests.test_rotation tests.test_rotation_refill tests.test_runner_idle_rotation tests.test_short_binding tests.test_tasklog_adopt`.
  expect: exit 0.
  dry run (`3b571a5f`): exit 1, 447 tests, 2 errors: the 2 named new tests do not exist; every other test in the named modules passed.
- id: `code-02`
  story: As a maintainer, no binding-constant registry, context trigger, dropped value's load check, constant runner limit in the binding contract or init, or design note of the trigger is left.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nP '\bat_context\b|binding_constants|registry=|"trigger": "context"' -- ccp scripts plugin`.
    2. Run `git grep -n 'context limit' -- plugin ccp`.
    3. Run `git grep -nE '(drift_ratio|refactor_in_scope|board\.refresh_minutes) must' -- ccp/config.py`.
    4. Run `git grep -n 'still applies' -- contracts/project.schema.json`.
    5. Run `git grep -n '"constant":' -- ccp/init.py`.
    6. Run `git grep -n 'request context at its limit' -- docs/design/team.md`.
  expect: steps 1 to 6 each print nothing (git grep's exit 1).
  dry run (`3b571a5f`): step 1 exit 0, 12 lines; step 2 exit 0, 3 lines; step 3 exit 0, 3 lines; step 4 exit 0, 3 lines; step 5 exit 0, 1 line; step 6 exit 0, 1 line.
- id: `test-01`
  story: As a maintainer, no test pins a retired gate verb's absence.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -n test_the_pre_rename_ask_verb_is_gone -- tests`.
  expect: no output (git grep's exit 1).
  dry run (`3b571a5f`): exit 0, 1 line (`tests/test_team_hosting.py:254`).

## Implementation notes

- Re-measured at `cf24e715` (the base, after 0361, 0362 and 0363): the task's premises hold. `code-02`'s step 1
  printed 11 lines (the task's 12 at `3b571a5f`; 0361 to 0363 touched none of those sites, so the figure is one line
  short, not a changed premise); steps 2 to 6 printed 3, 3, 3, 1 and 1 lines as stated, and the 7 plane.json keys
  and the 3 binding keys were still set by no bound product or binding the task's Context names.
- plane.json: the 7 keys moved from `_CONSTANT_KEYS` to `_ENDED_KEYS` (their values stay in `ARCHITECT_DEFAULTS` and
  `BOARD_DEFAULTS` for the readers); their load checks went (`drift_ratio`, `refactor_in_scope`,
  `board.refresh_minutes`, and the four `_INTS` entries `max_days`, `grace_tasks`, `triage_grace_tasks`,
  `call_timeout_minutes`).
- Branches only another value reached, removed: `tasklog.refactor_reach`'s `true` and `false` modes (a scope's
  refactors are the ones a scope task depends on, and none unless the seat is adopted), `tasklog.ranked`'s "refactors
  belong to every scope" reason, and `scripts/observability/team.py`'s `refactor_log` check of a mode other than
  `deps` (it now asks only whether the seat is on). `board.py`'s `mode` field still reads the block's constant
  (`deps`): the board page reads it. `config.Outcome.shown` and `upgrade.shown_constant` went too: only the binding's
  `rotate_at_context_tokens` constant used them.
- Binding: `lib.RUNNER_LIMITS` is `{"after_tasks": 4, "idle_limit": 3}`; `lib.binding_constants`, `_limit_value`,
  `runner_limits`, the `constant` outcome of `binding_findings` and `warn_binding`, `constant_override`'s `registry`
  parameter and `upgrade.binding_change`'s constant branch went. The three limit keys are `removed` binding keys
  whose `why` is in `DERIVED_KEYS`: "a constant in code, 4" and "a constant in code, 3", and for
  `rotate_at_context_tokens`, which has no constant left, "a runner's rotation is due by its task count alone
  (§10.2)". `lifecycle.rotation_knobs()` takes no argument and returns the task count; `ccp where` reports
  `lib.RUNNER_LIMITS["idle_limit"]`. Reading the binding no longer happens on `ccp tasks claim`, so a binding's
  runner-limit warning shows where the binding is read (`ccp where`, `init`, `upgrade status`), not at claim.
- The context trigger: `lifecycle.rotation_due`'s context branch, `lifecycle._last_spawn` and `usage.runner_context`
  went (nothing else called them); `rotation_due` still returns `trigger: "tasks"`. The runner brief and
  `docs/design/team.md` say rotation is due at 4 tasks done.
- Contracts: the 7 plane.json properties and the 3 binding properties hold only `default`, `deprecated` and a
  `Removed (SPEC §29.3)` description. `init.binding_shape_warnings` lost its `constant` outcome and its `removed`
  text carries the finding's `why`.
- SPEC: the four PROPOSED passages, as signed (`ccp verify spec-text 0364` passes).
- Tests: rotation tests record `tasks_done` at 4; the context-trigger tests, the `true`/`false` refactor-mode tests,
  the load-check tests of the dropped keys and `test_the_pre_rename_ask_verb_is_gone` went. `tests.test_short_plane_json`
  keeps its test-only constant (`board.refresh_minutes` patched into the registry) for the mechanism's own tests.

## Verification notes
- 2026-12-03 — verifier, PR #446 head `1bfa029` (squash `4551bac`): APPROVE. Passed: spec-01, code-01, code-02, test-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0364-the-architect-board-and-runner-constants-end-and-a-runner-rotates-by-task-count-alone.json.

