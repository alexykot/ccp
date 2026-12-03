---
task_id: 0376-a-scope-of-architect-pass-fixes-calls-no-closing-pass-and-the-retired-copy-test-module-goes
title: A review point whose tasks all cite an architect pass calls no closing pass, its tasks still counting toward the cadence, with its signed §19.6 trigger 2; and the test module asserting that retired managed copies stay retired goes, its one live check moving to the architect tests
status: done
kind: feature
depends_on: []
spec_refs: ["S19"]
review_refs: ["ar-20261203T142044Z-e7ee#F01", "ar-20261203T142044Z-e7ee#F04"]
review_point: R44
paths: ["ccp/architect.py", "docs/spec/03-quality.md", "tests/architect_fixture.py", "tests/test_architect.py", "tests/test_no_managed_copy.py", "tests/test_team_hosting.py"]
clashes_with: ["0191-the-grace-release-ends"]
sign_off: brief
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0376-a-scope-of-architect-pass-fixes-calls-no-closing-pass-and-the-retired-copy-test-module-goes

## Intent

Closing a review point made only of an earlier pass's fixes no longer makes the next architect pass due, so the
plane stops reviewing its own fix batches in a loop. Such a point still counts toward the cadence, and every other
trigger (friction, drift, budget, on demand) is as it was. The tests hold no module whose only job is to assert that
retired managed copies stay retired.

## Context (not checked)

Findings F01 and F04 of architect pass `ar-20261203T142044Z-e7ee` (`docs/delivery/reviews/ar-20261203T142044Z-e7ee.md`).
F01 is a rule-cost finding; the operator decided it on 2026-12-03:

> Break the loop (Recommended)

That is: a review point whose tasks all cite an architect pass in `review_refs` does not call a closing pass (§19.6
trigger 2); such tasks still count toward the every-N-tasks cadence; the friction, drift, budget and on-demand
triggers stay as they are. The operator signed the exact §19.6 text below on 2026-12-03 ("Sign it (Recommended)", question 1 (a)); the lead records the brief sign-off.

Measured at `281adec2`:
- `ccp/architect.py`'s `due_info` adds the `review_point` reason when `scope_ids <= done and not _covered(...)`,
  whatever the tasks cite (`git grep -n 'review point closes' -- ccp` at `281adec2`: 1 line).
- `grep -c 'architect pass fixes' docs/delivery/review-points.yaml` at `281adec2`: 21 lines, the points made of
  pass fixes.
- An architect pass id starts `ar-` (`ccp/architecture_review.py`'s `PREFIXES`, `("ar", "sh")`: a pass, a shape);
  a `review_refs` entry is `<review_id>#F<n>` or a bare review id.
- F04: `tests/test_no_managed_copy.py` (`wc -l` at `281adec2`: 114 lines) writes product copies no product holds and
  asserts their names are absent from messages, which E4 rules out ("no test asserts that a retired name or a removed
  sentence is absent"). Its one check of live behaviour is
  `test_a_missing_plugin_skill_is_refused_whatever_the_product_holds`: no other module patches
  `architecture_review.PLUGIN_DIR` (`git grep -ln PLUGIN_DIR -- tests` at `281adec2`: 1 file, that module). The
  plugin lookups it also covers are tested in `tests/test_plugin.py`.
- `tests/test_team_hosting.py`'s docstring names "the managed copies sync reports" and a comment "the test product
  has no runner copy of its own" (`git grep -nE 'managed copies sync|runner copy of its own' -- tests/test_team_hosting.py`
  at `281adec2`: 2 lines).
- A cold whole-suite run with this change simulated (the condition below, the module deleted) at `281adec2` in a
  scratch copy failed no module.

**Ruled.**
- `due_info`: when every task of `scope_ids` has at least one `review_refs` entry whose review id (the part before
  `#`) is a pass's, its prefix `architecture_review.PREFIXES[0]` (`ar`), no `review_point` reason is added. A shape's
  ref (`PREFIXES[1]`, `sh`) is not a pass; the code names the prefix from `PREFIXES`, never a literal. One task in the scope
  citing no pass keeps the trigger as now. The cadence, `max_days`, friction, drift and budget reasons are unchanged;
  the tasks count toward the cadence as every done task does.
- New tests in `tests/test_architect.py`'s `PassIsEnforced` (the fixture's `merge` may take the refs to write):
  `test_a_scope_of_architect_pass_fixes_calls_no_closing_pass` (two merged tasks citing `ar-` findings: `tasks next
  --scope` exits 3 and prints no "review point closes"),
  `test_a_scope_with_a_task_citing_no_pass_still_calls_its_closing_pass` (one task citing an `ar-` finding, one a
  `sh-` shape: exit 4, "review point closes") and `test_architect_pass_fixes_still_count_toward_the_cadence` (as
  many fix tasks as `test_nothing_ready_and_a_due_pass_exits_4` merges: exit 4). The existing
  `test_review_point_close_needs_its_closing_pass` stays as it is.
- F04: `tests/test_no_managed_copy.py` is deleted. Its missing-skill check moves to `tests/test_architect.py` as
  `PassIsEnforced.test_a_missing_plugin_skill_refuses_the_pass_and_the_triage`, with no product copy and no
  absence assertion: with `architecture_review.PLUGIN_DIR` patched to an empty directory, `architect run --force`
  exits non-zero naming "no architect skill: the plugin's is missing", and `architect triage` of a reported pass
  exits non-zero naming "the review-triage protocol (the plugin's skill)".
- `tests/test_team_hosting.py`'s docstring ends at "the triage hand-off"; the comment says the spawn names the
  plugin's runner type (§9.1).

**How this fits with 0191** (on hold; its `paths` hold `docs/spec/03-quality.md` and all of `tests/`): it ends
ADR-0043's grace release and rules on no §19.6 trigger; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; `tests/test_no_managed_copy.py` (removed); the SPEC, signed by the operator on
  2026-12-03 (triage `ar-20261203T142044Z-e7ee`, question 1 (a)):

  CURRENT (`docs/spec/03-quality.md` at `281adec2`), §19.6:
  > 2. **A review point closes.** Every task in the runner's scope is `done`. The scope's closing pass is part of its review pack. `ccp architect due|run --scope` (default: the running runner's `work.json` scope) carries the scope.

  PROPOSED:
  > 2. **A review point closes.** Every task in the runner's scope is `done`, unless every one of them cites an architect pass in `review_refs`: a scope of a pass's fixes calls no closing pass, and its tasks count toward the cadence like any others. The scope's closing pass is part of its review pack. `ccp architect due|run --scope` (default: the running runner's `work.json` scope) carries the scope.

  The rest of §19.6 is unchanged.
- **Out:** the other triggers; the register (`docs/delivery/review-points.yaml`); `tests/test_plugin.py`.

## dod_checks

- id: `spec-01`
  story: As the operator, §19.6 trigger 2 says what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0376`.
  expect: exit 0, the PROPOSED passage found.
  dry run (`281adec2`): exit 1, the PROPOSED passage not found.
- id: `code-01`
  story: As the operator, a review point of pass fixes calls no closing pass, one with other work still does, and fixes still count toward the cadence.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_architect.PassIsEnforced.test_a_scope_of_architect_pass_fixes_calls_no_closing_pass tests.test_architect.PassIsEnforced.test_a_scope_with_a_task_citing_no_pass_still_calls_its_closing_pass tests.test_architect.PassIsEnforced.test_architect_pass_fixes_still_count_toward_the_cadence tests.test_architect.PassIsEnforced.test_review_point_close_needs_its_closing_pass tests.test_board_quality`.
  expect: exit 0.
  dry run (`281adec2`): exit 1, 3 errors: the 3 named new tests do not exist; the other 17 tests pass.
- id: `test-01`
  story: As a maintainer, no module asserts that retired managed copies stay retired, and the missing plugin skill is still refused.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git ls-files -- tests/test_no_managed_copy.py`.
    2. Run `git grep -nE 'managed copies sync|runner copy of its own' -- tests/test_team_hosting.py`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_architect.PassIsEnforced.test_a_missing_plugin_skill_refuses_the_pass_and_the_triage tests.test_team_hosting`.
  expect: step 1 prints nothing; step 2 prints nothing (git grep's exit 1); step 3 exits 0.
  dry run (`281adec2`): step 1 exit 0, 1 line (the module); step 2 exit 0, 2 lines; step 3 exit 1, 1 error: the named new test does not exist (`tests.test_team_hosting` passes).

## Implementation notes

- `ccp/architect.py`: `_cites_a_pass(task)` holds when a `review_refs` entry begins with `architecture_review.PREFIXES[0]`
  and a `-` (the review id begins the ref, so the part before `#` need not be split off); `due_info` adds the
  `review_point` reason only when not every task of the scope cites a pass. The cadence, `max_days`, friction, drift
  and budget reasons are untouched. The module docstring's trigger line says so.
- `tests/architect_fixture.py`: `Harness.merge` takes `review_refs` and writes them into the done task's frontmatter.
- `tests/test_architect.py`: the three ruled tests and the moved missing-skill test in `PassIsEnforced`. The review
  ids are built from `ar.PREFIXES` as `PASS_ID` and `SHAPE_ID`; the module already holds a `SHAPE` (a shape report's
  fixture), which a first draft shadowed.
- `tests/test_no_managed_copy.py` deleted; `tests/test_team_hosting.py`'s docstring and comment as ruled.
- SPEC §19.6 trigger 2 carries the signed text (`verify spec-text 0376`: found).

## Verification notes
- 2026-12-03 — verifier, PR #461 head `e3e2347` (squash `6e12d6a`): APPROVE. Passed: spec-01, code-01, test-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0376-a-scope-of-architect-pass-fixes-calls-no-closing-pass-and-the-retired-copy-test-module-goes.json.

