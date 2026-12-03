---
task_id: 0377-the-post-r43-sweep-window-rules-keep-only-their-stop-removed-keys-are-known-from-their-place-and-repeated-ignore-tests-go
title: The post-R43 sweep - a usage window's rule keeps only the stop its readers take, with its signed §25.2 opening and its stale forecast clause reworded, a block's removed keys are known from its place in the key map, the ten tests repeating the removed-key registry test go, a weekly figure at its checkpoint is pinned as over, and the refactor capacity comment says what its key does
status: done
kind: feature
depends_on: []
spec_refs: ["S8", "S25", "S29"]
review_refs: ["ar-20261203T142044Z-e7ee#F03", "ar-20261203T142044Z-e7ee#F05", "ar-20261203T142044Z-e7ee#F06"]
review_point: R44
paths: ["ccp/config.py", "ccp/usage.py", "docs/spec/04-observability.md", "tests/test_account_accessor.py", "tests/test_machine_account.py", "tests/test_allowance_windows.py", "tests/test_plane_json_constants.py", "tests/test_gate_time.py", "tests/test_health.py", "tests/test_health_suite.py", "tests/test_kinds.py", "tests/test_usage_advice.py", "tests/test_short_plane_json.py"]
clashes_with: ["0191-the-grace-release-ends"]
sign_off: brief
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0377-the-post-r43-sweep-window-rules-keep-only-their-stop-removed-keys-are-known-from-their-place-and-repeated-ignore-tests-go

## Intent

What R43 left behind is gone. A usage window's rule holds only what is read, and §25.2 says plainly what the two
windows do, with no clause about gating windows that can no longer differ. A block's removed keys are known because
of where the block sits, so a key removed from a block's defaults is never reported as unknown. The ended-key
behaviour is tested once, by the registry test, and the weekly stop's boundary is pinned.

## Context (not checked)

Findings F03, F05 and F06 of architect pass `ar-20261203T142044Z-e7ee`
(`docs/delivery/reviews/ar-20261203T142044Z-e7ee.md`), bundled with the R43 follow-ups the lead passed to that
triage, all one area: one post-R43 sweep of the config loader, the allowance windows and their tests. The lead's
items in it:

> §25.2 clause 'the forecast joins only samples whose gating windows are the same' (docs/spec/04-observability.md:297) is still stale; rulings into 0371 and 0374 both missed. Put it IN A TASK FILE's Scope and a dod grep this time (§31.1 description of 0371's signed change).

> 0371: pin weekly_over's pct >= cp boundary in the allowance tests (mutant survived)

> 0374: config.py:121's comment above refactor_every goes in the post-R43 sweep

Measured at `281adec2`:
- F06: `git grep -nE '"kind": "(weekly|session)"|[{]kind, stop_pct, park_pct[}]' -- ccp` at `281adec2`: 4 lines
  (`usage.account`'s two rules and its docstring, `window_rules`' docstring). Every reader of `window_rules` takes
  `stop_pct` (`git grep -n 'window_rules(' -- ccp` at `281adec2`: 3 call lines, in `checkpoint`, `status` and
  `forecast`); the park is `account`'s own `park_pct`. Tests pinning the rule's shape:
  `tests/test_account_accessor.py` (two whole-dict assertions and the five-hour `park_pct` line of
  `test_each_key_set`) and `tests/test_machine_account.py`'s
  `test_a_product_park_of_90_parks_at_95_with_the_warning_naming_95` (its `window_rules` line).
- §25.2: `git grep -n 'gating windows are the same' -- docs/spec` at `281adec2`: 1 line. Since 0371 the gating
  windows are always `seven_day` and `five_hour`; the forecast's fits join consecutive samples of one weekly window
  (`forecast.allowance_fit`, `same_window`) and of one 5-hour window (`session_fit`), as §26.5 says.
- F03: `git grep -nF 'old="' -- ccp/config.py` at `281adec2`: 10 lines, each a `_BLOCK_KEYS` entry repeating its
  own path; `board`, `health`, `parallel` and `adr` pass none. 0374's implementer hit it: a key removed from
  `ARCHITECT_DEFAULTS` read as unknown until the architect line gained `old="architect"` (two full-gate failures).
- F05: `git grep -nwE 'def (test_a_value_a_product_sets_is_ignored|test_a_line_a_product_sets_is_ignored|test_a_refactor_in_scope_a_product_sets_is_ignored|test_a_threshold_plane_json_still_sets_is_ignored|test_an_hours_window_plane_json_still_sets_is_ignored|test_an_ended_key_set_in_plane_json_is_ignored_with_a_warning_naming_the_constant|test_the_prompt_keys_are_plain_removed_keys_and_a_value_set_for_them_is_ignored|test_the_windows_a_plane_json_names_are_ignored|test_a_design_seat_the_product_still_sets_is_ignored_with_a_warning)' -- tests`
  at `281adec2`: 10 lines, each a single-key repeat of `tests/test_plane_json_constants.py`'s
  `test_a_value_set_for_any_ended_key_is_ignored_with_one_warning` (every `config.ENDED` key) or
  `test_a_value_set_for_a_removed_key_with_no_constant_is_ignored_with_its_reason` (every `PLAIN_REMOVED` key);
  every key they set is in one of the two. The one thing only they assert is the warning's `; delete it (SPEC
  §29.3)` ending (`git grep -nF 'delete it (SPEC' -- tests` at `281adec2`: 1 line, in `test_short_plane_json`); the
  `key_notes` count is asserted again at `test_short_plane_json`'s `CONSTANT_KEY` test.
- The boundary: `usage.weekly_over` returns the window when `pct >= cp`; no test has a figure equal to its
  checkpoint, so `pct > cp` survived 0371's mutation run.
- `ccp/config.py`'s comment above `refactor_every` says "a refactor joins a scope only when a scope task depends on
  it", which is §20.4's reach, not this key; the key is §20.3's capacity (`git grep -n 'refactor_every' --
  docs/spec/03-quality.md` at `281adec2`: 2 lines).
- A cold whole-suite run with F03 and F06 simulated (the rule shape below, the `old=` arguments dropped and derived)
  at `281adec2` in a scratch copy failed only the tests named here.

**Ruled.**
- F06: `usage.account`'s `windows` is `{"seven_day": {"stop_pct": stop}, "five_hour": {"stop_pct": None}}`;
  `window_rules` and `account` say so in their docstrings. The three readers are unchanged. `test_account_accessor`'s
  two whole-dict assertions expect that shape, its `test_each_key_set` drops the five-hour `park_pct` line (the
  `park_pct` it asserts from `account` stays), and `test_machine_account` drops its `window_rules(...)["five_hour"]`
  line.
- §25.2: the opening sentence as PROPOSED below (signed), and the per-window bullet's last clause as
  a §31.1 description of 0371's signed change.
- F03: `_known` takes no `old`; after `_BLOCK_KEYS` is built, one walker adds `old_keys(<dotted path>)` to the dict at
  every path (blocks and nested objects alike), so no entry names its own path.
- F05: the ten tests above are deleted. `test_a_value_set_for_any_ended_key_is_ignored_with_one_warning` asserts each
  warning through its `; delete it (SPEC §29.3)` ending.
- The boundary: `tests/test_allowance_windows.py`'s `Windows.test_a_weekly_figure_at_its_checkpoint_stops_a_claim`
  (stop 60, `seven_day` at 60: the claim is refused with code 5, "is at 60%, its checkpoint is 60%").
- The comment above `refactor_every` reads: "Refactor capacity (§20.3): once `refactor_every` features have merged
  since the last refactor, a ready refactor goes first (0 turns it off)."
- No other SPEC change: `git grep -n 'old_keys\|_BLOCK_KEYS' -- docs/spec` at `281adec2` prints nothing.

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, `ccp/usage.py`,
`docs/spec/04-observability.md` and all of `tests/`): it ends the grace of moved keys in the same loader and the
`allowance_cmd` reading in `usage.account`; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; the SPEC, signed by the operator on 2026-12-03 (triage `ar-20261203T142044Z-e7ee`,
  question 2 (a)):

  CURRENT (`docs/spec/04-observability.md` at `281adec2`), §25.2:
  > Each window has a rule: `{kind: weekly|session, stop_pct, park_pct}`. There are two: `seven_day` (weekly, `stop_pct` = the machine's `allowance_stop_weekly`) and `five_hour` (session, `park_pct` 95).

  PROPOSED:
  > There are two windows: `seven_day`, the weekly window, stopping at its `stop_pct`, the machine's `allowance_stop_weekly`, and `five_hour`, the session window, parking at 95%.

  §31.1, describing 0371's signed change (the gating windows can no longer differ):

  CURRENT (§25.2):
  > a counter reset compares samples of the same window; the forecast joins only samples whose gating windows are the same.

  PROPOSED:
  > a counter reset compares samples of the same window, and the forecast's fits join only samples of one window (§26.5).

  The rest of §25.2 is unchanged.
- **Out:** `ccp/forecast.py` (it reads `stop_pct`, which stays); the session park's constant; 0191's loader work.

## dod_checks

- id: `spec-01`
  story: As the operator, §25.2 says what I signed and no longer speaks of gating windows that differ.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0377`.
    2. Run `git grep -nE 'gating windows are the same|kind: weekly.session' -- docs/spec`.
  expect: step 1 exits 0, both PROPOSED passages found; step 2 prints nothing (git grep's exit 1).
  dry run (`281adec2`): step 1 exit 1, the two PROPOSED passages not found; step 2 exit 0, 2 lines.
- id: `code-01`
  story: As a maintainer, a window's rule holds only its stop.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nE '"kind": "(weekly|session)"|[{]kind, stop_pct, park_pct[}]' -- ccp`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_account_accessor tests.test_machine_account tests.test_allowance_windows`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`281adec2`): step 1 exit 0, 4 lines; step 2 exit 0.
- id: `code-02`
  story: As a maintainer, no block names its own path for its removed keys to be known, and the refactor capacity comment says what its key does.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF 'old="' -- ccp/config.py`.
    2. Run `git grep -nF 'a refactor joins a scope only when a scope task depends on it' -- ccp/config.py`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plane_json_constants tests.test_short_plane_json tests.test_config_unknown_keys`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1); step 3 exits 0.
  dry run (`281adec2`): step 1 exit 0, 10 lines; step 2 exit 0, 1 line; step 3 exit 0.
- id: `test-01`
  story: As a maintainer, the ended-key behaviour is tested once, by the registry test, which also holds the warning's ending.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nwE 'def (test_a_value_a_product_sets_is_ignored|test_a_line_a_product_sets_is_ignored|test_a_refactor_in_scope_a_product_sets_is_ignored|test_a_threshold_plane_json_still_sets_is_ignored|test_an_hours_window_plane_json_still_sets_is_ignored|test_an_ended_key_set_in_plane_json_is_ignored_with_a_warning_naming_the_constant|test_the_prompt_keys_are_plain_removed_keys_and_a_value_set_for_them_is_ignored|test_the_windows_a_plane_json_names_are_ignored|test_a_design_seat_the_product_still_sets_is_ignored_with_a_warning)' -- tests`.
    2. Run `git grep -nF 'delete it (SPEC' -- tests/test_plane_json_constants.py`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 prints at least one line.
  dry run (`281adec2`): step 1 exit 0, 10 lines; step 2 exit 1, no output.
- id: `test-02`
  story: As the operator, a weekly figure exactly at its checkpoint stops a new claim.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_allowance_windows.Windows.test_a_weekly_figure_at_its_checkpoint_stops_a_claim`.
  expect: exit 0.
  dry run (`281adec2`): exit 1, 1 error: the named new test does not exist.

## Implementation notes

- Measured premises at 53294301 matched the task's figures: 4 rule lines, 3 `window_rules(` readers, 10 `old="` lines, 1 `gating windows are the same` line, 10 duplicate tests, 1 `delete it (SPEC` line in tests.
- F06: `usage.account`'s `windows` is `{"seven_day": {"stop_pct": stop}, "five_hour": {"stop_pct": None}}`; `account` and `window_rules` docstrings say so. The three readers are unchanged.
- F03: `_known` takes no `old`; `_add_old_keys` walks `_BLOCK_KEYS` once after it is built and adds `old_keys(<dotted path>)` to every dict at every path (blocks and nested objects; `_Each` shapes are not walked, as before: their item paths are not fixed). It uses `setdefault`, so a key a block already names keeps its shape.
- F05: the ten tests are deleted; `EndedKeys.test_a_value_set_for_any_ended_key_is_ignored_with_one_warning` asserts each warning through its `; delete it (SPEC §29.3)` ending. `io` and `redirect_stderr` imports left unused in `tests/test_allowance_windows.py` are dropped.
- Boundary: `Windows.test_a_weekly_figure_at_its_checkpoint_stops_a_claim`.
- The `refactor_every` comment reads as ruled. §25.2 carries the two signed passages.
- Fix round 1: removed `ccp/config.py-E`, a stray backup copy of `ccp/config.py` that BSD `sed -i -E` had left in the commit; it was outside the task's paths and doubled every grep over `ccp/`. No other change.

## Verification notes
- 2026-12-03 — verifier, PR #460 head `ae1b0c9` (squash `b468cd2`): APPROVE. Passed: spec-01, code-01, code-02, test-01, test-02. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0377-the-post-r43-sweep-window-rules-keep-only-their-stop-removed-keys-are-known-from-their-place-and-repeated-ignore-tests-go.json.

