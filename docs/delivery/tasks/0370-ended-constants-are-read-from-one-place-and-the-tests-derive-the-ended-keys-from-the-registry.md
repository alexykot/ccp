---
task_id: 0370-ended-constants-are-read-from-one-place-and-the-tests-derive-the-ended-keys-from-the-registry
title: Every reader of an ended constant takes it from its block's defaults dict, with no fallback literal or second module constant, and the tests derive the ended keys from config.ENDED and KEY_OUTCOMES instead of restating the registry, its values and per-task key lists
status: done
kind: refactor
depends_on: []
review_refs: ["ar-20261203T013536Z-6c2a#F03", "ar-20261203T013536Z-6c2a#F04"]
review_point: R42
paths: ["ccp/config.py", "ccp/models.py", "ccp/reviewpoints.py", "ccp/board.py", "ccp/init.py", "ccp/estimate.py", "ccp/estimator.py", "ccp/calibrate.py", "ccp/health.py", "ccp/tasklog.py", "ccp/architect.py", "ccp/adr.py", "ccp/pkgdocs.py", "ccp/usage.py", "tests/helpers.py", "tests/test_plane_json_constants.py", "tests/test_short_plane_json.py", "tests/test_plane_config_defaults.py", "tests/test_machine_account.py", "tests/test_calibrate.py", "tests/test_estimate.py", "tests/test_prompt_review_refs.py", "tests/test_mutate.py", "docs/design/allowance.md"]
clashes_with: ["0191-the-grace-release-ends", "0366-text-a-product-reads-stops-naming-ended-keys-as-settings-and-an-own-hooks-worktree-takes-only-its-hooks", "0367-ended-keys-nothing-reads-lose-their-constants-and-suite-run-reads-only-failed-and-skipped-from-output"]
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0370-ended-constants-are-read-from-one-place-and-the-tests-derive-the-ended-keys-from-the-registry

## Intent

Each ended constant is stated once, in its block's defaults dict, and every reader takes it from there; no reader
falls back to a literal or a module constant of the same value, and none reads it from the loaded block. The tests
check the ended keys from the registry itself (`config.ENDED`, `KEY_OUTCOMES`) and the schema, so changing a
constant means changing the code and the schema, not a third copy in the tests.

## Context (not checked)

Findings F03 and F04 of architect pass `ar-20261203T013536Z-6c2a` (`docs/delivery/reviews/ar-20261203T013536Z-6c2a.md`).
The loader drops an ended key's set value, so its loaded block always holds the constant: reading the defaults dict
instead changes no behaviour, which makes this a refactor.

**F03, measured at `dd76bb1c`:**
- fallback literals: `git grep -nF -e 'small_estimate_minutes") or 30' -e 'or "docs/delivery/review-points.yaml"' -e 'get("reviews_dir") or "reviews"' -e 'get("refresh_minutes") or 5' -- ccp` at `dd76bb1c`: 4 lines (`ccp/models.py`, `ccp/reviewpoints.py`, `ccp/config.py` `reviews_dir`, `ccp/board.py`); `ccp/init.py`'s board timer line holds the same `or 5` in single quotes;
- second module constants: `git grep -nP '^K_DEFAULT = 6|^HALF_LIFE = 40|^MIN_PAIRS = 8' -- ccp/estimate.py ccp/calibrate.py` at
  `dd76bb1c`: 3 lines; `estimate.K_DEFAULT` is read as `(cfg.estimate or {}).get("k") or K_DEFAULT` in
  `ccp/estimate.py` and `ccp/estimator.py`; `tests.test_calibrate` asserts `calibrate.HALF_LIFE` and `MIN_PAIRS` equal
  the dict's (`git grep -n 'calibrate.HALF_LIFE, calibrate.MIN_PAIRS' -- tests` at `dd76bb1c`: 1 line). `calibrate.K_DEFAULT`
  (10.0, the shrinkage strength) and `estimate.HALF_LIFE` (30 completions) are other constants and stay;
- loaded-block readers the report names: `git grep -nF -e 'getattr(cfg, "health", None) or HEALTH_DEFAULTS' -e 'getattr(cfg, "gate", None) or GATE_DEFAULTS' -e 'tl["soft_words"]' -- ccp` at `dd76bb1c`: 4 lines (`ccp/health.py` twice, `config.gate_limits`, `ccp/tasklog.py`'s soft-word check). Others read an ended key from `cfg.<block>` too (the architect keys through `architect._settings`, the ADR statuses and transitions, the package-doc keys, the task-log keys): the implementer lists each reader it moves in its report.
- tests that patch a constant only while the config loads
  (`tests.test_prompt_review_refs.PromptRefs.test_the_record_is_in_the_products_own_reviews_directory`, the one test
  in that module 0367 deletes; the module stays) or around a later read (`tests/test_mutate.py`) follow the reader
  they patch. If 0370 runs before 0367, it keeps that test passing, moving its patch of `config.TASK_LOG_DEFAULTS`
  around the read if the `reviews_dir` reader moves; 0367 then deletes it.
- `docs/design/allowance.md` names the second constants (`git grep -nP 'K_DEFAULT. in .ccp/estimate|.HALF_LIFE., 40|.MIN_PAIRS. \(8' -- docs/design/allowance.md` at `dd76bb1c`: 3 lines, 72, 291 and 306).

**F04, measured at `dd76bb1c`:** `tests/test_plane_json_constants.py` holds `ENDED` (the ended keys by block), `WAS`
(every constant's value) and three per-task tuples with pinned lengths (`SUITE_GATE_HEALTH_TIMEOUT` 16,
`ALLOWANCE_PARALLEL_ADVICE` 10, `ARCHITECT_BOARD` 7); `git grep -nP '^(ENDED|WAS) = \{|SUITE_GATE_HEALTH_TIMEOUT|ARCHITECT_BOARD|ALLOWANCE_PARALLEL_ADVICE' -- tests/test_plane_json_constants.py` at `dd76bb1c`: 13 lines.
`tests.test_short_plane_json`'s `test_a_removed_or_merged_key_has_no_default_and_a_constant_is_its_default` and
`tests.test_machine_account.TheConstants` check the ended keys again; the nested `suite.summary` defaults are walked
by `defaults_of`, twice inline in `tests/test_short_plane_json.py` and by `SEPARATE` in
`tests/test_plane_config_defaults.py`, which stays the one test holding the schema's defaults to the code.

**Ruled.**
- Readers: each reads `config.<BLOCK>_DEFAULTS[key]` (or a `config` helper over it), never `cfg.<block>[key]` and
  never with an `or <literal>`; `estimate.K_DEFAULT`, `calibrate.HALF_LIFE` and `calibrate.MIN_PAIRS` go, and the
  test that holds the two copies together goes. `docs/design/allowance.md`'s three lines name the defaults-dict
  keys instead: `ESTIMATE_DEFAULTS["k"]` (6), `ESTIMATE_DEFAULTS["calibration"]["half_life"]` (40) and
  `ESTIMATE_DEFAULTS["calibration"]["min_pairs"]` (8), in `ccp/config.py`. The three constants a bound product still sets (`worktrees.dir`,
  `task_log.required`, `task_log.refs_any`) are read from the loaded block as now: a set value still applies.
- Tests: `ENDED`, `WAS` and the three tuples go. Two tests derived from `config.ENDED` replace the per-key and
  per-task ones: `tests.test_plane_json_constants.EndedKeys.test_every_ended_key_is_removed_naming_its_constant_with_the_schema_form`
  (each key in `config.ENDED` is a `REMOVED` outcome whose `why` names the value in its block's dict, and its schema
  property holds only `default`, `deprecated` and `description`) and
  `tests.test_plane_json_constants.EndedKeys.test_a_value_set_for_any_ended_key_is_ignored_with_one_warning` (a
  plane.json setting every ended key to a value other than its constant loads, each block holds the constant, and
  each key is warned once). The ended-key half of
  `test_a_removed_or_merged_key_has_no_default_and_a_constant_is_its_default` and
  `tests.test_machine_account.TheConstants`'s registry test go; that class's tests of what `usage.account` returns
  stay. The nested-defaults walk is one helper in `tests/helpers.py`, used by the three modules. Tests that 0367
  adds to `EndedKeys` stay.

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, `ccp/models.py`, `ccp/usage.py`,
`ccp/init.py` and all of `tests/`): it ends the grace of moved keys, which are read through the same loader and
tested in the same modules; recorded as a clash. **With 0367**: both change how ended keys are held and tested in
`ccp/config.py` and `tests/test_plane_json_constants.py`; they run one at a time, in either order. **With 0366**: that
task rewrites docstrings in `ccp/models.py`, `ccp/reviewpoints.py`, `ccp/health.py`, `ccp/tasklog.py` and
`ccp/board.py`, not their reads, and other lines of `docs/design/allowance.md` (its null-park text); both edit that
file, so they are recorded as a clash and run one at a time, in either order.

## Scope

- **In:** the files in `paths`.
- **Out:** the SPEC (`git grep -n 'K_DEFAULT\|MIN_PAIRS\|HALF_LIFE' -- docs/spec` at `dd76bb1c`: no output, and the
  SPEC names no reader); the null-park and window-choice branches (F01, triage question 1); the seven keys 0367
  ends as plain removed keys.

## dod_checks

- id: `code-01`
  story: As a maintainer, the ended keys are checked from the registry, and the modules that held the copies pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plane_json_constants.EndedKeys.test_every_ended_key_is_removed_naming_its_constant_with_the_schema_form tests.test_plane_json_constants.EndedKeys.test_a_value_set_for_any_ended_key_is_ignored_with_one_warning tests.test_plane_json_constants tests.test_short_plane_json tests.test_plane_config_defaults tests.test_machine_account tests.test_calibrate tests.test_estimate tests.test_mutate`.
  expect: exit 0.
  dry run (`dd76bb1c`): exit 1, 2 errors: the 2 named new tests do not exist.
- id: `code-02`
  story: As a maintainer, no ended constant has a fallback literal, a second module constant or a loaded-block reader of the kinds the report names, and the design note names the defaults-dict keys.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nF -e 'small_estimate_minutes") or 30' -e 'or "docs/delivery/review-points.yaml"' -e 'get("reviews_dir") or "reviews"' -e 'get("refresh_minutes") or 5' -e "get('refresh_minutes') or 5" -- ccp`.
    2. Run `git grep -nP '^K_DEFAULT = 6|^HALF_LIFE = 40|^MIN_PAIRS = 8' -- ccp/estimate.py ccp/calibrate.py`.
    3. Run `git grep -nF -e 'getattr(cfg, "health", None) or HEALTH_DEFAULTS' -e 'getattr(cfg, "gate", None) or GATE_DEFAULTS' -e 'tl["soft_words"]' -- ccp`.
    4. Run `git grep -nwP 'K_DEFAULT|HALF_LIFE|MIN_PAIRS' -- docs/design/allowance.md`.
  expect: steps 1 to 4 each print nothing (git grep's exit 1).
  dry run (`dd76bb1c`): step 1 exit 0, 5 lines; step 2 exit 0, 3 lines; step 3 exit 0, 4 lines; step 4 exit 0, 3 lines.
- id: `test-01`
  story: As a maintainer, the tests hold no copy of the ended keys, their values or per-task key lists.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nP '^(ENDED|WAS) = \{|SUITE_GATE_HEALTH_TIMEOUT|ARCHITECT_BOARD|ALLOWANCE_PARALLEL_ADVICE' -- tests/test_plane_json_constants.py`.
    2. Run `git grep -n 'calibrate.HALF_LIFE, calibrate.MIN_PAIRS' -- tests`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`dd76bb1c`): step 1 exit 0, 13 lines; step 2 exit 0, 1 line.

## Implementation notes

Readers moved to the defaults dict (`config.<BLOCK>_DEFAULTS[key]`), no behaviour change:
- `ccp/config.py`: `Config.delivery_dir` (`task_log.dir`), `Config.reviews_dir` (`task_log.reviews_dir`), `gate_limits` (`gate.shell_limit_seconds`; its `cfg` argument is kept and no longer read).
- `ccp/models.py`: `workers.small_estimate_minutes` (a local import of `WORKERS_DEFAULTS`, as `config` imports this module).
- `ccp/reviewpoints.py`: `review_points.file`. `ccp/board.py`: `board.refresh_minutes`, `architect.refactor_in_scope`. `ccp/init.py`: `board.refresh_minutes`, `task_log.dir`.
- `ccp/estimate.py`, `ccp/estimator.py`: `estimate.k` (six sites); `estimate.K_DEFAULT` is gone and `baseline`'s `k` has no default (every caller passes it).
- `ccp/calibrate.py`: `HALF_LIFE` and `MIN_PAIRS` are gone; `settings` reads `ESTIMATE_DEFAULTS["calibration"]` (its `cfg` argument is kept and no longer read). `calibrate.K_DEFAULT` and `estimate.HALF_LIFE` are other constants and stay.
- `ccp/health.py`: `health.slowest_modules`, `health.suite_trend_runs`, `health.small_task_lines`, `usage.advice` (`usage_advice`), `architect.drift_ratio` (`collect`).
- `ccp/tasklog.py`: `task_log.kinds` (five sites), `soft_words`, `sections`, `max_checks`. `task_log.required`, `refs_any` and `dry_run` stay read from the loaded block.
- `ccp/architect.py`: `max_days`, `drift_ratio`, `grace_tasks`, `triage_grace_tasks`, `call_timeout_minutes`, from `ARCHITECT_DEFAULTS`.
- `ccp/adr.py`: `adr.statuses`, `adr.transitions`. `ccp/pkgdocs.py`: `doc_name`, `size_ratio`, `banned_headings`, `path_ref_suffixes`.
- `ccp/usage.py` already read `TELEMETRY_DEFAULTS`, `PARALLEL_DEFAULTS`; no edit.
- `docs/design/allowance.md`: the three lines name `ESTIMATE_DEFAULTS["k"]`, `["calibration"]["half_life"]` and `["calibration"]["min_pairs"]`, in `ccp/config.py`.

Tests: `ENDED`, `WAS` and the three per-task tuples are gone from `tests/test_plane_json_constants.py`; `EndedKeys` holds `test_every_ended_key_is_removed_naming_its_constant_with_the_schema_form` and `test_a_value_set_for_any_ended_key_is_ignored_with_one_warning`, both walking `config.ENDED`, and two tests for the five removed keys with no constant (`PLAIN_REMOVED`, which no registry list holds). `defaults_at` in `tests/helpers.py` is the one walk of the nested defaults, used by `test_plane_json_constants`, `test_short_plane_json` and `test_plane_config_defaults`. `test_prompt_review_refs` holds its `reviews_dir` patch around the read.

Not moved (outside `paths`): `ccp/cli.py` (`usage` advice knobs, line 2014) and `ccp/quality.py` (the architect `settings` figures) still read an ended key from the loaded block.

Fix round 1: the comment above `_ENDED_KEYS` in `ccp/config.py` and the `EndedKeys` docstring said the readers go on reading the constant from the loaded block, which this task makes false; both now say the readers read it from the block's defaults dict.

## Verification notes
- 2026-12-03 — verifier, PR #448 head `9fe347a` (squash `e7d9706`): APPROVE. Passed: code-01, code-02, test-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0370-ended-constants-are-read-from-one-place-and-the-tests-derive-the-ended-keys-from-the-registry.json.

