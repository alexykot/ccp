---
task_id: 0363-the-allowance-parallel-and-usage-advice-constants-end
title: The session park and wake figures, the usage windows, the lead's expected model, the parallel session ceiling and the usage-advice thresholds, constants no bound product sets, end as removed keys through 0361's mechanism, with their load checks, the branches only another value reached, their tests' knobs and their signed §24.6, §25.2 and §27.1 sentences
status: done
kind: feature
depends_on: ["0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end"]
spec_refs: ["S24", "S25", "S27", "S29"]
review_refs: []
review_point: R41
paths: ["ccp/config.py", "ccp/usage.py", "ccp/forecast.py", "ccp/parallel.py", "ccp/health.py", "ccp/cli.py", "contracts/plane_config.schema.json", "docs/spec/04-observability.md", "tests/test_plane_json_constants.py", "tests/test_short_plane_json.py", "tests/test_plane_config_defaults.py", "tests/test_config_unknown_keys.py", "tests/test_allowance_windows.py", "tests/test_machine_account.py", "tests/test_session_park.py", "tests/test_board_seats.py", "tests/test_parallel_claims.py", "tests/test_usage_reading.py", "tests/test_usage_advice.py", "ccp/seats.py", "tests/board_seats_fixture.py"]
clashes_with: ["0191-the-grace-release-ends", "0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end", "0362-the-suite-gate-health-and-timeout-constants-end", "0364-the-architect-board-and-runner-constants-end-and-a-runner-rotates-by-task-count-alone"]
sign_off: brief
adopt: "none"
created: 2026-12-01
updated: 2026-12-03
---

# Task: 0363-the-allowance-parallel-and-usage-advice-constants-end

## Intent

The session park, wake-arm and wake-margin figures, the usage windows' rules, the lead's expected model and effort,
the parallel session ceiling and the usage-advice thresholds and window are the plane's constants with no second
path: a product that sets one gets the removed key's warning naming the constant and the value is ignored. The
allowance and usage code reads only the built-in windows, the tests hold the constants instead of setting them as
knobs, and the SPEC no longer describes a window rule or an advice window a product sets.

## Context (not checked)

The operator's answer of 2026-11-30 ("Do them all soon", recorded under triage `ar-20261130T163933Z-c749`'s
questions): every constant key no bound product sets ends now. This is the third of four tasks by block; it depends on
0361, which rules the mechanism (an ended key is a `REMOVED` outcome built from `_ENDED_KEYS`, its value kept in its
block's defaults dict for its readers, its schema property holding only `default`, `deprecated` and a
`Removed (SPEC §29.3)` description), and shares `ccp/config.py`, the schema and
`tests/test_plane_json_constants.py` with 0361, 0362 and 0364, so the four are in `clashes_with`.

**The keys** (10), each set by no bound product's `docs/delivery/plane.json` at its integration branch (the triage's
read-only scan, recorded in 0361's Context): `telemetry`'s `session_park_pct`, `session_wake_arm_pct`,
`session_wake_margin_s`, `windows` and `design_seat` (these five are `KEY_OUTCOMES` entries of their own, not
`_CONSTANT_KEYS` ones); `parallel.session_ceiling_pct`; and `usage.advice`'s `cache_5m_share`, `context_tokens`,
`coordination_share` and `window_hours`. The machine file's `allowance_cmd` and `allowance_stop_weekly` (§8.3), and
the plane.json places of those two (merged keys), are not constants and stay as they are. The implementer re-reads
which keys a bound product sets at its base and stops with a scope question if one of these is now set.

**The tests that set them as knobs.** The triage's trial at `3b571a5f` (a scratch clone, every constant but the three
kept ones ignored, `GATE_COLD=1 scripts/gate.sh`), for this task's keys, failing tests per module:
`tests.test_usage_advice` 16, `tests.test_allowance_windows` 11 (it also sets 0361's `estimate.path_suffixes`),
`tests.test_machine_account` 6, `tests.test_session_park` 3, `tests.test_board_seats` 2, and 1 each in
`tests.test_parallel_claims` and `tests.test_usage_reading`. `tests.test_config_unknown_keys` and
`tests.test_plane_json_constants` set keys of all four tasks.

Measured at `3b571a5f`:
- the load checks of these keys: `git grep -cE '(telemetry\.(\{k\}|session_wake_margin_s|windows|design_seat)|parallel\.session_ceiling_pct|usage\.advice\.(\{k\}|context_tokens|window_hours)) must|telemetry\.windows\.\{n\}: |telemetry: set the' -- ccp/config.py`
  at `3b571a5f`: 12 lines (the percentage, margin, windows, both-ways, design-seat, ceiling and advice checks).
- `git grep -n 'window_hours' -- ccp ':!ccp/config.py'` at `3b571a5f`: the advice's window in `ccp/usage.py`,
  `ccp/health.py` and `ccp/cli.py`.

**Ruled.**
- Each key ends through 0361's mechanism: the five `telemetry` entries and `parallel.session_ceiling_pct` leave
  `KEY_OUTCOMES`' constant entries, the four `usage.advice` keys leave `_CONSTANT_KEYS`, and all ten join
  `_ENDED_KEYS`, each keeping its value in its block's defaults dict for its readers. Each schema property holds only
  `default`, `deprecated` and the `Removed (SPEC §29.3)` description naming the constant.
- Each load check of these keys goes, and so does each branch only a value other than the constant reached: the
  reading of a product's `windows` rules and the both-ways refusal (only the built-in `seven_day` and `five_hour`
  rules remain, the weekly stop still from the machine file), the advice's hours window (with `window_hours` 0 the
  advice reads every request, or those since `--since`), and any other the implementer finds, each named in its
  report. `usage.advice.window_hours` has no reader once its branch goes, so, as 0361 rules for such a key, it is a
  plain `REMOVED` entry (`why`: "the advice reads every request, or those since `--since` (§24.6)"), outside
  `USAGE_DEFAULTS["advice"]` and `config.ENDED`, and joins the schema test's tuple of ended keys no code reads; any
  other key here whose last reader goes is handled the same way and named in the report.
- `telemetry.design_seat`'s readers go with their branches: `config.design_seat`'s `given` branch and
  `ccp/seats.py`'s `set_here` source line (the board names `models.lead` as the source); with no reader left, the key
  is a plain `REMOVED` entry as `window_hours` is. `tests/test_board_seats.py` and `tests/board_seats_fixture.py`
  stop setting it.
- Tests: as 0361 rules (patch the block's defaults dict in process where the branch is still reachable with the
  constant; a test that proved only that a set value applied, or was refused at load, goes). New test:
  `tests.test_plane_json_constants.EndedKeys.test_the_allowance_parallel_and_advice_keys_are_ended` (each of the 10
  keys is a `REMOVED` outcome and none is a `CONSTANT` one).

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, `ccp/usage.py`, the schema and all of
`tests/`): it ends the grace for the account keys' old plane.json places (merged keys, not these), and rules on no
constant; recorded as a clash because both change the loader and `ccp/usage.py`.

## Scope

- **In:** `ccp/config.py`; `ccp/usage.py`, `ccp/forecast.py`, `ccp/parallel.py`, `ccp/health.py`, `ccp/cli.py`,
  `ccp/seats.py` (branches only another value reached, and the advice window); `contracts/plane_config.schema.json`; the test
  modules in `paths`; the SPEC, signed:

  CURRENT (`docs/spec/04-observability.md` at `3b571a5f`), §24.6:
  > The advice reads the requests from `--since` when given, else those of the last `usage.advice.window_hours` hours (every request when that is 0), and each line names its start.

  PROPOSED:
  > The advice reads the requests from `--since` when given, else every request, and each line names its start.

  CURRENT (`docs/spec/04-observability.md` at `3b571a5f`), §25.2:
  > A window that is neither built in nor named by the rules is recorded and otherwise ignored. A config that sets a built-in window's threshold both ways (the legacy key and `windows.<name>`), a `stop_pct` on a session window or a `park_pct` on a weekly one, is refused.

  PROPOSED:
  > A window that is not built in is recorded and otherwise ignored.

  CURRENT (`docs/spec/04-observability.md` at `3b571a5f`), §27.1:
  > (the usage advice, `ccp usage`'s, reads the requests since `--since`, else `usage.advice.window_hours` back, every request when that is 0; the rotation slots due now judge each slot since its own spawn)

  PROPOSED:
  > (the usage advice, `ccp usage`'s, reads the requests since `--since`, else every request; the rotation slots due
  > now judge each slot since its own spawn)

  Retired: §24.6's and §27.1's advice window, and §25.2's window rules named by a config and their both-ways
  refusal. §29.3 is unchanged.
- **Out:** the keys of 0361, 0362 and 0364; the machine file's account keys and their merged plane.json places;
  `docs/ROADMAP.md` and `docs/ENGINEERING.md`.

## dod_checks

- id: `spec-01`
  story: As the operator, §24.6, §25.2 and §27.1 say what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0363`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`3b571a5f`): exit 1, none of the 3 PROPOSED passages found.
- id: `code-01`
  story: As an operator, the allowance, parallel and advice keys are removed keys, and the tests that used them as knobs pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plane_json_constants.EndedKeys.test_the_allowance_parallel_and_advice_keys_are_ended tests.test_plane_json_constants tests.test_short_plane_json tests.test_plane_config_defaults tests.test_config_unknown_keys tests.test_allowance_windows tests.test_machine_account tests.test_session_park tests.test_board_seats tests.test_parallel_claims tests.test_usage_reading tests.test_usage_advice`.
  expect: exit 0.
  dry run (`3b571a5f`): exit 1, 242 tests, 1 error: the named new test does not exist; every other test in the named modules passed.
- id: `code-02`
  story: As a maintainer, no load check is left for a value the loader drops, and the advice has no hours window.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE '(telemetry\.(\{k\}|session_wake_margin_s|windows|design_seat)|parallel\.session_ceiling_pct|usage\.advice\.(\{k\}|context_tokens|window_hours)) must|telemetry\.windows\.\{n\}: |telemetry: set the' -- ccp/config.py`.
    2. Run `git grep -n 'window_hours' -- ccp ':!ccp/config.py'`.
  expect: step 1 and step 2 each print nothing (git grep's exit 1).
  dry run (`3b571a5f`): step 1 exit 0, 12 lines; step 2 exit 0, 8 lines (`ccp/cli.py`, `ccp/health.py`, `ccp/usage.py`).

## Implementation notes

- Premises re-run at `34c81136`: the load-check grep gave 12 lines and `git grep -n 'window_hours' -- ccp ':!ccp/config.py'` 8 lines, as the task states; none of the 10 keys is set by a bound product's integration branch (the four bindings' plane.json read with `git show`: no `telemetry` key, `parallel` only `exclusive`, `max_in_flight`, `schedule` and `shared`, no `usage`).
- Built as the Scope gives it. `session_park_pct`, `session_wake_arm_pct`, `session_wake_margin_s`, `parallel.session_ceiling_pct` and the three advice thresholds join `_ENDED_KEYS` and stay in their dicts; `telemetry.windows`, `telemetry.design_seat` and `usage.advice.window_hours` have no reader left and are plain `REMOVED` entries outside the dicts and `ENDED`, known to the unknown-key check through `old=` on `telemetry` and `usage.advice`, and listed in `PLAIN_REMOVED`.
- Removed: the 12 load checks (the percentage, wake-margin, windows, both-ways, design-seat, ceiling and advice ones,); `config.design_seat`'s `given` branch; `seats.py`'s `set_here` source line; `usage.account`'s `windows` merge, the `or`/`isinstance` fallbacks of the wake arm and margin, and the read of the loaded block for the park, wake and ceiling (now the constants); `usage.advice_start` (the advice's hours window: `--since` or every request, as `ccp usage` and `ccp health` now pass it); `config.WINDOW_KEYS` and `DESIGN_SEAT_KEYS`.
- Texts that named the keys as settings now say what the plane does: the `--since` help, docstrings of `usage`, `health` and `forecast`, the rule 5 refusal ("at or above the session ceiling, 60%"), the null-park reasons, `contracts/allowance.schema.json`'s window name, and one line of `docs/design/allowance.md`.
- Kept, not named by the task: the park-null branch (`session_park_pct` null: no park, no wake, no 5-hour modelling) and the generic choice of the gating window (`usage._binding`, `usage.project`): both are reachable only with a value or a rule beyond the constants, but SPEC §25 still describes them and no signed text drops them; their tests hold the constant apart (`mock.patch.dict` on `config.TELEMETRY_DEFAULTS`) or add rules beyond the two built-in ones to `usage.account`'s result. Reported as follow-ups.
- Tests: the modules in `paths`, plus `tests.test_account_accessor` and `tests.test_forecast` (their set-a-value cases). A test that proved only that a set value applied or was refused at load went (`ConfigChecks.test_bad_windows_are_refused`, `Config.test_defaults_and_validation`'s refusals, `Knobs.test_bad_values_are_refused`'s window and range cases, the `session_ceiling_pct` case of `test_config_is_checked`, `test_a_nested_constant_applies_with_a_warning_too`, the account accessor's bad-wake-values and windows-merge tests, and the `Window` class's 24-hour-window tests); the others patch the dict or the readers. New: `EndedKeys.test_the_allowance_parallel_and_advice_keys_are_ended`, and tests that a value or window a plane.json still sets is ignored (`test_a_value_set_for_one_of_those_is_ignored_with_a_warning_and_the_blocks_keep_the_constants`, `test_the_windows_a_plane_json_names_are_ignored`, `test_a_window_that_is_not_built_in_is_recorded_and_gates_nothing`, `test_an_hours_window_plane_json_still_sets_is_ignored`, `test_a_threshold_plane_json_still_sets_is_ignored`, `test_a_design_seat_the_product_still_sets_is_ignored_with_a_warning`).
- SPEC: §24.6, §25.2 and §27.1 carry the signed PROPOSED text; `ccp verify spec-text 0363` passes.

## Verification notes
- 2026-12-03 — verifier, PR #445 head `4423eb7` (squash `5b9380e`): APPROVE. Passed: spec-01, code-01, code-02. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0363-the-allowance-parallel-and-usage-advice-constants-end.json.

