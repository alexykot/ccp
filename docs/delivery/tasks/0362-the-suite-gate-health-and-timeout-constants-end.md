---
task_id: 0362-the-suite-gate-health-and-timeout-constants-end
title: The suite, gate-time, health and command-timeout constants no bound product sets end as removed keys through 0361's mechanism, with their load checks, the branches only another value reached, their tests' knobs and their signed §12.1, §14.3 and §27.1 sentences; the language-pack doc stops listing for_tests' callers
status: done
kind: feature
depends_on: ["0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end"]
spec_refs: ["S12", "S14", "S27", "S29"]
review_refs: ["ar-20261201T043621Z-0ea1#F12"]
review_point: R41
paths: ["ccp/config.py", "ccp/cli.py", "ccp/wt.py", "ccp/suite.py", "ccp/health.py", "ccp/mutate.py", "ccp/notify.py", "contracts/plane_config.schema.json", "docs/spec/02-delivery.md", "docs/spec/04-observability.md", "ccp/doclang/CLAUDE.md", "tests/test_plane_json_constants.py", "tests/test_short_plane_json.py", "tests/test_plane_config_defaults.py", "tests/test_config_unknown_keys.py", "tests/test_full_lane_prompt.py", "tests/test_gate_lane_required.py", "tests/test_gate_time.py", "tests/test_health.py", "tests/test_health_suite.py", "tests/test_merge_base.py", "tests/test_mutate.py", "tests/test_notify.py", "tests/test_suite.py", "tests/test_suite_affected.py", "tests/test_suite_cold.py", "tests/test_suite_stages.py", "tests/test_tasklog_refactor_gate.py", "tests/test_verify_cache.py", "tests/test_wt.py", "ccp/lifecycle.py", "plugin/skills/writing-tasks/SKILL.md", "plugin/skills/review-triage/SKILL.md", "docs/design/architect.md"]
clashes_with: ["0191-the-grace-release-ends", "0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end", "0363-the-allowance-parallel-and-usage-advice-constants-end", "0364-the-architect-board-and-runner-constants-end-and-a-runner-rotates-by-task-count-alone"]
sign_off: brief
adopt: "none"
created: 2026-12-01
updated: 2026-12-03
---

# Task: 0362-the-suite-gate-health-and-timeout-constants-end

## Intent

The suite's lane roles, its log age and summary patterns and sizes, the gate's time limits, the health summary's
figures and the command timeouts of `env`, `auth_check`, `mutate` and `notify` are the plane's constants with no
second path: a product that sets one gets the removed key's warning naming the constant and the value is ignored. The
tests hold the constants instead of setting them as knobs, and the SPEC no longer names these keys as settings. A
reader of the language-pack doc learns that `for_tests(cfg)` is the one lookup of a pack's test facts, without a
list of callers that goes stale.

## Context (not checked)

The operator's answer of 2026-11-30 ("Do them all soon", recorded under triage `ar-20261130T163933Z-c749`'s questions):
every constant key no bound product sets ends now. This is the second of four tasks by block; 0361 rules the
mechanism (an ended key is a `REMOVED` outcome built from `_ENDED_KEYS`, its value kept in its block's defaults dict
for its readers, its schema property holding only `default`, `deprecated` and a `Removed (SPEC §29.3)` description)
and this task builds on it, so it depends on 0361. It shares `ccp/config.py`, the schema and
`tests/test_plane_json_constants.py` with 0361, 0363 and 0364 (and `docs/design/architect.md` with 0364), so the four
are in `clashes_with`.

Also finding F12 of architect pass `ar-20261201T043621Z-0ea1` (`docs/delivery/reviews/ar-20261201T043621Z-0ea1.md`):
`ccp/doclang/CLAUDE.md` names `ccp suite` and `ccp mutate` as `for_tests`' users, and `ccp/prompt.py` and
`ccp/tasklog.py` call it too.

**The keys** (16), each set by no bound product's `docs/delivery/plane.json` at its integration branch (the triage's
read-only scan, recorded in 0361's Context): `suite.roles`, `suite.log_keep_days`; `suite.summary`'s `ran_re`,
`cached_re`, `cached_tests_re`, `tail_lines` and `max_chars` (its `failed_re`, `skipped_re`, `section_re` and
`show_re` stay settings); `gate.shell_limit_seconds`, `gate.cut_line_seconds`; `health`'s `small_task_lines`,
`slowest_modules` and `suite_trend_runs`; and `timeout_seconds` of `env`, `auth_check`, `mutate` and `notify`. The
implementer re-reads which keys a bound product sets at its base and stops with a scope question if one of these is
now set.

**The tests that set them as knobs.** The triage's trial at `3b571a5f` (a scratch clone, every constant but the three
kept ones ignored, `GATE_COLD=1 scripts/gate.sh`), for this task's keys, failing tests per module:
`tests.test_suite` 14, `tests.test_gate_time` 11, `tests.test_health_suite` 11, `tests.test_notify` 4,
`tests.test_suite_affected` 4, `tests.test_gate_lane_required` 3, `tests.test_health` 3, `tests.test_wt` 3,
`tests.test_full_lane_prompt` 2, `tests.test_suite_stages` 2, and 1 each in `tests.test_merge_base`,
`tests.test_suite_cold`, `tests.test_tasklog_refactor_gate` and `tests.test_verify_cache`; `tests.test_mutate`
stalled on the mutate timeout its tests lower (it did not finish). `tests.test_config_unknown_keys` and
`tests.test_plane_json_constants` set keys of all four tasks.

Measured at `3b571a5f`:
- the load checks of these keys: `git grep -cE '(suite\.(roles|log_keep_days)|gate\.(shell_limit_seconds|cut_line_seconds)|health\.(small_task_lines|\{k\})|(env|auth_check|mutate|notify)\.timeout_seconds) must|suite\.summary\.\{k\} must be an integer' -- ccp/config.py`
  at `3b571a5f`: 12 lines.
- `git grep -n 'env.timeout_seconds' -- ccp ':!ccp/config.py'` at `3b571a5f`: 3 lines (`ccp/cli.py`'s help, two
  `ccp/wt.py` docstrings naming it as plane.json's).
- `git grep -nE 'mutate. use' -- ccp/doclang/CLAUDE.md` at `3b571a5f`: 1 line.

**Ruled.**
- Each key moves from `_CONSTANT_KEYS` to `_ENDED_KEYS` (0361's mechanism); its value stays in its block's defaults
  dict and its readers read it from the loaded block as now. Its schema property holds only `default`, `deprecated`
  and the `Removed (SPEC §29.3)` description naming the constant.
- Each load check of these keys goes (the loader drops the value before it), and so does each branch only a value
  other than the constant reached, each named in the implementer's report; the remaining `suite.summary` patterns
  keep their check. `ccp/cli.py`'s help and `ccp/wt.py`'s docstrings stop calling the timeout plane.json's.
- Tests: as 0361 rules (patch the block's defaults dict in process where the branch is still reachable with the
  constant; a test that proved only that a set value applied, or was refused at load, goes). A test that named its
  own lanes through `suite.roles` uses the default lane names. New test:
  `tests.test_plane_json_constants.EndedKeys.test_the_suite_gate_health_and_timeout_keys_are_ended` (each of the 16
  keys is a `REMOVED` outcome and none is a `CONSTANT` one).
- The texts that name these keys as settings say what the plane does: `lifecycle`'s no-gate-lane reason in
  `ccp/lifecycle.py` names the gate role's lane without `(suite.roles)`; `plugin/skills/writing-tasks/SKILL.md`
  (the small-task line count and the lanes of the gate and full roles) and `plugin/skills/review-triage/SKILL.md`
  (the small-task line count) and `docs/design/architect.md` (the small-task line count, its value in
  `HEALTH_DEFAULTS`) stop naming `health.small_task_lines` and `suite.roles` as settings.
- F12: `ccp/doclang/CLAUDE.md` says `for_tests(cfg)` is the one lookup of a pack's test facts, with no list of
  callers.

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, the schema and all of `tests/`): it rules on
the moved and required keys, not on constants; recorded as a clash because both change the loader.

## Scope

- **In:** `ccp/config.py`; `ccp/cli.py` (the timeout help line); `ccp/wt.py`, `ccp/suite.py`, `ccp/health.py`,
  `ccp/mutate.py`, `ccp/notify.py` (docstrings, and branches only another value reached); `contracts/plane_config.schema.json`;
  `ccp/doclang/CLAUDE.md`; `ccp/lifecycle.py` (a reason's text); `plugin/skills/writing-tasks/SKILL.md`,
  `plugin/skills/review-triage/SKILL.md`, `docs/design/architect.md`; the test modules in `paths`; the SPEC, signed:

  CURRENT (`docs/spec/02-delivery.md` at `3b571a5f`), §12.1:
  > COMMAND still running after `--timeout` seconds (default plane.json `env.timeout_seconds`) is killed with its process group: exit 124.

  PROPOSED:
  > COMMAND still running after `--timeout` seconds (by default the plane's hook time limit) is killed with its
  > process group: exit 124.

  CURRENT (`docs/spec/02-delivery.md` at `3b571a5f`), §14.3:
  > No pattern reads the units ran or cached from the output unless a product still sets `suite.summary`'s `ran_re`, `cached_re` or `cached_tests_re` (§29.3): those (a pattern or a list, first group a number, summed) give the units ran and cached and the tests behind the cached units. The older keys `suite.summary.modules_ran_re` and `modules_cached_re` are removed keys (§29.3).

  PROPOSED:
  > No pattern reads the units ran or cached from the output. `suite.summary`'s `ran_re`, `cached_re`,
  > `cached_tests_re`, `modules_ran_re` and `modules_cached_re` are removed keys (§29.3).

  CURRENT (`docs/spec/04-observability.md` at `3b571a5f`), §27.1:
  > - **Small tasks:** the share of the tasks merged in the window whose diff (lines added plus deleted, summed over all of a task's merges in the window) is strictly fewer than `health.small_task_lines` lines, with the count and the line, so the task-log owner sees follow-ups drifting into one task each (bundle them by area, the writing-tasks skill); `small_tasks` in `--json`.

  PROPOSED:
  > - **Small tasks:** the share of the tasks merged in the window whose diff (lines added plus deleted,
  >   summed over all of a task's merges in the window) is strictly fewer than the plane's small-task line count,
  >   with the count and the line, so the task-log owner sees follow-ups drifting into one task each (bundle them by
  >   area, the writing-tasks skill); `small_tasks` in `--json`.

  Retired: §12.1's "default plane.json `env.timeout_seconds`", §14.3's "unless a product still sets …" and §27.1's
  `health.small_task_lines` as a setting. §29.3 is unchanged.
- **Out:** the keys of 0361, 0363 and 0364; `suite.summary`'s other patterns and every `suite`, `verify` and `mutate`
  key that is no constant; `docs/ROADMAP.md` and `docs/ENGINEERING.md`.

## dod_checks

- id: `spec-01`
  story: As the operator, §12.1, §14.3 and §27.1 say what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0362`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`3b571a5f`): exit 1, none of the 3 PROPOSED passages found.
- id: `code-01`
  story: As an operator, the suite, gate, health and timeout keys are removed keys, and the tests that used them as knobs pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plane_json_constants.EndedKeys.test_the_suite_gate_health_and_timeout_keys_are_ended tests.test_plane_json_constants tests.test_short_plane_json tests.test_plane_config_defaults tests.test_config_unknown_keys tests.test_full_lane_prompt tests.test_gate_lane_required tests.test_gate_time tests.test_health tests.test_health_suite tests.test_merge_base tests.test_mutate tests.test_notify tests.test_suite tests.test_suite_affected tests.test_suite_cold tests.test_suite_stages tests.test_tasklog_refactor_gate tests.test_verify_cache tests.test_wt`.
  expect: exit 0.
  dry run (`3b571a5f`): exit 1, 672 tests, 1 error: the named new test does not exist; every other test in the named modules passed (`tests.test_mutate` included, 195 s).
- id: `code-02`
  story: As a maintainer, no load check is left for a value the loader drops, and no help line calls the timeout a plane.json setting.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE '(suite\.(roles|log_keep_days)|gate\.(shell_limit_seconds|cut_line_seconds)|health\.(small_task_lines|\{k\})|(env|auth_check|mutate|notify)\.timeout_seconds) must|suite\.summary\.\{k\} must be an integer' -- ccp/config.py`.
    2. Run `git grep -n 'env.timeout_seconds' -- ccp ':!ccp/config.py'`.
  expect: step 1 and step 2 each print nothing (git grep's exit 1).
  dry run (`3b571a5f`): step 1 exit 0, 12 lines; step 2 exit 0, 3 lines (`ccp/cli.py`, two in `ccp/wt.py`).
- id: `doc-01`
  story: As a reader of the language-pack doc, I am not given a stale list of for_tests' callers.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'mutate. use' -- ccp/doclang/CLAUDE.md`.
  expect: no output (git grep's exit 1).
  dry run (`3b571a5f`): exit 0, 1 line (`ccp/doclang/CLAUDE.md:18`).

## Implementation notes

- **Mechanism.** The 16 keys moved from `_CONSTANT_KEYS` to `_ENDED_KEYS` (0361's mechanism), each a `REMOVED` outcome with `why`
  "a constant in code, <value>"; each keeps its value in its block's defaults dict (`ENV_DEFAULTS`, `AUTH_CHECK_DEFAULTS`,
  `GATE_DEFAULTS`, `HEALTH_DEFAULTS`, `SUITE_SUMMARY_DEFAULTS`, `SUITE_DEFAULTS`, `MUTATE_DEFAULTS`, `NOTIFY_DEFAULTS`).
  Schema properties hold only `default`, `deprecated` and `Removed (SPEC §29.3)`; the `health` block text no longer calls
  its figures knobs. Bound products re-read at the base (each integration branch's plane.json): none sets one of the 16.
- **Load checks removed:** `env`, `auth_check`, `mutate` and `notify` `timeout_seconds`; `gate.shell_limit_seconds` and
  `cut_line_seconds`; `health.small_task_lines`, `slowest_modules`, `suite_trend_runs`; `suite.roles` (shape and unique
  lanes); `suite.log_keep_days`; `suite.summary.tail_lines` and `max_chars` (the `suite.summary` object check and the
  pattern checks of the remaining keys stay).
- **Branches only another value reached, removed:** `config._suite` (the per-role merge of `roles`, now `_merge` inline) and
  the `roles=_known(SUITE_ROLES)` nested shape; `lane_for`'s and `gate_stage_names`' reads of a block's `roles`
  (`SUITE_DEFAULTS["roles"]`); `gate_limits`' `or` fallback; `wt._timeout(env)` and its `or 600` (`hook_timeout()` takes no
  cfg and reads `ENV_DEFAULTS`); `wt.auth_check`'s `or 60` and `notify`'s `or 30`; `mutate`'s read of the block
  (`MUTATE_DEFAULTS`); `suite._keep_days` and `LOG_KEEP_DAYS` (a second home of 14; `SUITE_DEFAULTS["log_keep_days"]`);
  `suite._summary_cfg`'s read of a block's value for an ended key and its int check of `tail_lines`/`max_chars`.
- **Text.** `lifecycle`'s no-gate-lane reason, `prompt`, `upgrade`, `verify`, `health` docstrings, `ccp/cli.py`'s `--timeout` help
  and `--own-hooks` help (the timeout is no longer the worktree's own), `ccp/wt.py`'s module doc and docstrings, the
  writing-tasks and review-triage skills (100 changed lines; the lanes named `gate` and `full`), `docs/design/architect.md`
  and `ccp/doclang/CLAUDE.md` (F12: `for_tests(cfg)` is the one lookup of a pack's test facts).
- **SPEC.** §12.1, §14.3 and §27.1 carry the signed text (`ccp verify spec-text 0362`: ok).
- **Tests.** A test that set one of the keys as a knob patches the block's defaults dict (`mock.patch.dict`) or uses the
  constant: `test_gate_time`, `test_health`, `test_health_suite`, `test_notify`, `test_merge_base`, `test_wt`,
  `test_mutate`; the summary tally in `test_suite` goes through `suite_fixture.tallied()` in process, and the gates that
  printed a tally through `suite_fixture.writes_result` (the result file, §14.1) in `test_suite` and `test_verify_cache`;
  tests that named their lanes through `suite.roles` use the default names (`test_full_lane_prompt`,
  `test_gate_lane_required`, `test_suite_stages`, `test_tasklog_refactor_gate`, `test_suite_affected`, `test_suite`);
  tests that proved only that a value applied or was refused at load went (the bad gate, health, timeout, log-days,
  roles and summary-size values; `test_the_new_knob_name_is_read_and_the_removed_one_is_flagged`; the printed-tally cold
  test). `test_catch_up_decision` followed the reason's text. New:
  `EndedKeys.test_the_suite_gate_health_and_timeout_keys_are_ended` and `..._a_value_set_for_one_of_them_is_ignored_...`,
  `Digest.test_the_ended_summary_keys_a_config_holds_are_read_as_their_constants`,
  `RolesAreTheConstants.test_a_roles_block_in_a_config_is_not_read`, `MergeAndAuth.test_a_probe_past_the_auth_time_limit_...`.
- **Left in place (flagged).** `ran_re`, `cached_re` and `cached_tests_re` are now `[]` in production, so the output-pattern
  reading of units ran and cached (`suite._Counter`, `_field_patterns`) is data-driven and idle; its removal is a larger
  refactor than this task's scope, and the in-process tests still exercise it through `tallied()`.
- **Fix round 1.** `gate_limits` returns `round(limit * GATE_CUT_SHARE, 3)` as the cut line: the `cut_line_seconds` arm was
  reachable only by patching the constant to a value it never holds, and the test's patched-cut-line assertions went with it
  (`GateKnobs.test_the_line_follows_the_limit`). `GATE_DEFAULTS` keeps `cut_line_seconds: None` as the ended key's constant.
  The stale `SUITE_SUMMARY_DEFAULTS` comment no longer says a product sets `ran`/`cached`/`cached_tests`; the
  `suite.summary` object-check message lists only the keys not in `ENDED`; `suite.digest`'s zero-tail branch (unreachable,
  `tail_lines` being the constant 40) is gone. SPEC §12.2's `--own-hooks` sentence (review MINOR-1) is left for the lead's
  ruling, recorded as a follow-up.

## Verification notes
- 2026-12-03 — verifier, PR #444 head `b0a14b3` (squash `07106a4`): APPROVE. Passed: spec-01, code-01, code-02, doc-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0362-the-suite-gate-health-and-timeout-constants-end.json.

