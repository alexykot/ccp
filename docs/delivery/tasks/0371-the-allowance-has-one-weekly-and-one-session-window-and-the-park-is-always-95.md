---
task_id: 0371-the-allowance-has-one-weekly-and-one-session-window-and-the-park-is-always-95
title: The allowance judges one weekly window (seven_day) and one session window (five_hour), with no stable choice among several of a kind, and the session park is always 95%, with no null-park branch in the park, the wake or the forecast, as the operator signed for §25.2, §25.4 and §26.5
status: done
kind: feature
depends_on: []
spec_refs: ["S25", "S26", "S16"]
review_refs: ["ar-20261203T013536Z-6c2a#F01"]
review_point: R43
paths: ["ccp/usage.py", "ccp/forecast.py", "docs/spec/04-observability.md", "docs/spec/02-delivery.md", "tests/test_allowance_windows.py", "tests/test_usage_reading.py", "tests/test_account_accessor.py", "tests/test_session_park.py", "tests/test_forecast.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0371-the-allowance-has-one-weekly-and-one-session-window-and-the-park-is-always-95

## Intent

The allowance code and the SPEC say what a product gets: the `seven_day` window is the weekly window, held to the
checkpoint, and the `five_hour` window is the session window, parked at 95%. No code chooses among several windows of
a kind or turns the park off, since no product can configure either, and the tests that reached those branches only
by patching a constant go with them. Recorded samples and decisions that name a window, and a reading with no session
figure (no session limit), read as before.

## Context (not checked)

Finding F01 of architect pass `ar-20261203T013536Z-6c2a`: with `telemetry.windows` and `session_park_pct` ended
(0363), the multi-window choice and the null-park branches are reachable only by patching `usage.account` or
`TELEMETRY_DEFAULTS`. The operator signed the SPEC text below on 2026-12-03 (question 1 of that record, option (a),
"Sign it (Recommended)"): "a task removes the choice, the null-park branches and their tests at the next triage with a
free slot". `docs/ROADMAP.md` carried the item until this triage (`ar-20261203T094014Z-c7b0`) tasked it. The brief
carries the signed PROPOSED verbatim, so it declares no `sign_off`; the "gating" rewording below is a §31.1
description of the signed change, as the roadmap item says.

Measured at `ed0bc7e0`:
- `git grep -nE 'park is None|def _binding|BUILTIN_WINDOWS' -- ccp` at `ed0bc7e0`: 7 lines (`ccp/usage.py`'s
  `free = park is None or`, its two `park is None` branches of `session_wake` and `session_fire`, `def _binding`,
  `BUILTIN_WINDOWS` (referenced nowhere else), and `ccp/forecast.py`'s `if park is None:` in `session_fit`).
- The tests that reach them by patching: `git grep -nE 'session_park_pct(=|.: )None|null.park|park_off|patch.object[(]usage, .account.' -- tests`
  at `ed0bc7e0`: 13 lines in the five test modules in `paths`.
- Each CURRENT passage below matches its SPEC file once at `ed0bc7e0`, whitespace-normalised; the signed ones are
  unchanged since `dd76bb1c`, where the operator read them.

**Ruled.**
- `usage.project` takes the `seven_day` window from the reading as the weekly window and `five_hour` as the session
  window, by name; `_binding` and `BUILTIN_WINDOWS` are deleted. A window that is not built in is still recorded in
  `windows` and otherwise ignored. `weekly_window` and `session_window` are still written, and `wname` still reads
  them, so samples and decisions that name another window read as before.
- The claim's checkpoint judges the `seven_day` window only (the loop over every weekly window in `ccp/usage.py`
  goes).
- The park is 95 (`TELEMETRY_DEFAULTS["session_park_pct"]`): every branch for a null park goes (the park's `free`
  test, `session-wake`'s and `--fire`'s "the session park % is null" paths, the forecast's `park is None` note and its
  printing), with the docstrings that describe a park that is off.
- The tests that patch a null park or a third window go: `test_a_null_park_constant_turns_the_park_off`, the
  null-park cases of `tests/test_session_park.py` and `tests/test_forecast.py`, and the patched windows of
  `tests/test_allowance_windows.py` and `tests/test_usage_reading.py`. A test in those modules that judges a recorded
  sample or decision naming a window stays, rewritten on the built-in two where it patched `usage.account`.
- Docstrings and comments that say "the gating weekly/session window" say "the weekly/session window".

**How this fits with 0191** (on hold): its `paths` hold `ccp/usage.py`, `docs/spec/02-delivery.md`,
`docs/spec/04-observability.md` and all of `tests/`, and it removes `usage.account`'s fallback to plane.json's old
`telemetry` keys, in the same function this task reduces; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; the SPEC, signed by the operator on 2026-12-03 (triage
  `ar-20261203T013536Z-6c2a`, question 1 (a)):

  CURRENT (`docs/spec/04-observability.md` at `ed0bc7e0`), §25.2:
  > - A **weekly** window has a stop (§25.3). **Every** weekly window is held to its own checkpoint: a claim is refused when any of them is at or past it. A **session** window has a park (§25.4).
  > - One window of each kind gates, chosen stably: among the windows at or past their threshold, the previous sample's while it still is, else the first by name; with none past, the one nearest its threshold, the previous sample's while it is as near, ties by name. Its figure and reset are recorded in the sample's `seven_day`/`resets_at` (weekly) and `five_hour`/`five_hour_resets_at` (session), with its name (`weekly_window`, `session_window`); every reading in this part reads those fields, and the sample keeps the full `windows` list. A window with no figure keeps its reset.

  PROPOSED:
  > - The **weekly** window has a stop (§25.3) and the **session** window a park (§25.4).
  > - `seven_day` gates as the weekly window and `five_hour` as the session window. Their figures and resets are recorded in the sample's `seven_day`/`resets_at` and `five_hour`/`five_hour_resets_at`, with their names (`weekly_window`, `session_window`); every reading in this part reads those fields, and the sample keeps the full `windows` list. A window with no figure keeps its reset.

  CURRENT (§25.4):
  > - **The park.** The gating session window's `park_pct` as configured at the time of the decision (null turns the park, the wake and the forecast's pauses off for that window). `ccp tasks claim`

  PROPOSED:
  > - **The park.** 95% of the session window. `ccp tasks claim`

  CURRENT (§26.5):
  > - **Session pauses.** For a gating session window with a park: its percentage per weekly percentage

  PROPOSED:
  > - **Session pauses.** For the session window: its percentage per weekly percentage

  The rest of each passage is unchanged, and so are §25.2's per-window bullet and its reading with no session figure.

  §31.1, describing the signed change (the "gating" mentions and the park that can no longer be off):

  CURRENT (`docs/spec/04-observability.md` at `ed0bc7e0`), §25.3:
  > - The project's checkpoint (the gating weekly window's `stop_pct`, the machine's `allowance_stop_weekly`) is drawn on the board.

  PROPOSED:
  > - The project's checkpoint (the weekly window's `stop_pct`, the machine's `allowance_stop_weekly`) is drawn on the board.

  CURRENT (§25.4):
  > - **The sample.** `allowance.jsonl` rows record `five_hour_resets_at` (the gating session window's reset, e.g. `five_hour.resets_at`; unknown is null, never zero).

  PROPOSED:
  > - **The sample.** `allowance.jsonl` rows record `five_hour_resets_at` (the session window's reset, `five_hour.resets_at`; unknown is null, never zero).

  CURRENT (§25.4):
  > the reading in force (§25.1) shows it known and under the park, the latest good sample's reset has passed, or the park is off.

  PROPOSED:
  > the reading in force (§25.1) shows it known and under the park, or the latest good sample's reset has passed.

  CURRENT (§25.4):
  > with no reading in force, a park lifts only when the latest good sample's reset has passed or the park is off.

  PROPOSED:
  > with no reading in force, a park lifts only when the latest good sample's reset has passed.

  CURRENT (§26.5):
  > - **The fit.** From `board/allowance.jsonl`, consecutive samples of one gating weekly window whose percentage did not fall

  PROPOSED:
  > - **The fit.** From `board/allowance.jsonl`, consecutive samples of one weekly window whose percentage did not fall

  CURRENT (`docs/spec/02-delivery.md` at `ed0bc7e0`), §16.3 rule 5:
  > is below the session ceiling (the gating session window, §25).

  PROPOSED:
  > is below the session ceiling (the session window, §25).

- **Out:** `contracts/allowance.schema.json` (the command may still print any number of windows; they are recorded);
  §25.2's per-window bullet; the session wake's arm and margin figures; the binding and machine reading of
  `allowance_cmd` (0191's).

## dod_checks

- id: `spec-01`
  story: As the operator, §25.2, §25.4, §26.5 and §16.3 say what I signed and what describes it.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0371`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`ed0bc7e0`): exit 1, all 9 PROPOSED passages not found.
- id: `code-01`
  story: As a maintainer, no code chooses among windows of a kind or branches on a null park.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'park is None|def _binding|BUILTIN_WINDOWS' -- ccp`.
    2. Run `git grep -nE 'park is off|gating (weekly|session) window|null park' -- ccp docs/spec`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0, 7 lines; step 2 exit 0, 19 lines.
- id: `test-01`
  story: As a maintainer, no test patches a null park or a third window, and the allowance modules pass on the built-in two.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nE 'session_park_pct(=|.: )None|null.park|park_off|patch.object[(]usage, .account.' -- tests`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_allowance_windows tests.test_usage_reading tests.test_account_accessor tests.test_session_park tests.test_forecast tests.test_machine_account`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`ed0bc7e0`): step 1 exit 0, 13 lines; step 2 exit 0, 144 tests (the modules pass at main; step 1 decides the check).

## Implementation notes

- `usage.project(wins)` takes `seven_day` and `five_hour` from the reading by name (it lost its `cfg`, `q` and `prev`
  parameters, which only the choice used); `weekly_window`/`session_window` are written when the window has a figure,
  as before. `_binding`, `BUILTIN_WINDOWS` and `window_kind` are gone. `weekly_over` judges the `seven_day` window only.
- `usage.session_settings(cfg)` lost its `rec` parameter: the park is 95 whatever window a recorded sample names, and
  the park is never `None` (the park's `free` test, `session_wake`, `session_armed`, `session_fire`, the forecast's
  note and printing lost their null-park branches). `usage.account`'s `park_pct` is a float.
- `ccp/sandbox.py`'s private `_binding` (a sandbox's binding file, unrelated to windows) is renamed `_sandbox_binding`:
  `code-01` step 1 greps `def _binding` over all of `ccp`, so it matched there, and the task's count of 7 lines at
  `ed0bc7e0` included it. Outside `paths`; no behaviour change.
- Tests: the patched-window and null-park tests are removed; `test_the_weekly_checkpoint_judges_seven_day_only` and
  `test_the_forecast_models_the_session_park_of_a_recorded_window` are new; the decision test now runs on a recorded
  sample naming `week`; the shared-reader test no longer patches `usage.account`.
- Left as is: §25.2's per-window bullet still says "the forecast joins only samples whose gating windows are the same"
  (outside the signed passages, the task's Out).
- Fix round 1 (three NITs of the review, all taken): dropped the `mock` import left in `tests/test_allowance_windows.py`
  and the `config` import left in `tests/test_forecast.py`; rewrapped the over-long line of `session_gate`'s docstring;
  pinned that `project` names a window (`weekly_window`/`session_window`) only when it has a figure, with
  `test_a_window_with_no_figure_is_not_named` and an assertion in `test_a_null_figure_keeps_its_reset`.

## Verification notes
- 2026-12-03 — verifier, PR #454 head `046f1f0` (squash `b0294b2`): APPROVE. Passed: spec-01, code-01, test-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0371-the-allowance-has-one-weekly-and-one-session-window-and-the-park-is-always-95.json.

