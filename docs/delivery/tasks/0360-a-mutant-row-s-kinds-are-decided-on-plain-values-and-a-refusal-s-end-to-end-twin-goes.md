---
task_id: 0360-a-mutant-row-s-kinds-are-decided-on-plain-values-and-a-refusal-s-end-to-end-twin-goes
title: Whether a mutant row carries failed_kinds is one ccp/mutate.py function tested on plain values, including failing tests whose every kind is None, and test_mutate's end-to-end twin of the other-task worktree refusal goes
status: done
kind: refactor
depends_on: []
rule_refs: ["E15"]
review_refs: ["ar-20261130T163933Z-c749#F13"]
review_point: R40
paths: ["ccp/mutate.py", "tests/test_mutate.py", "tests/test_mutate_interface.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-11-30
updated: 2026-11-30
---

# Task: 0360-a-mutant-row-s-kinds-are-decided-on-plain-values-and-a-refusal-s-end-to-end-twin-goes

## Intent

A maintainer changing how `ccp mutate` records a failing test's kind finds the rule (a row carries `failed_kinds`
only when some failing test has a kind) in one function, pinned on plain values for every case, the one 0354's tests
missed included. The slowest test module stops building two extra worktrees for a refusal a plain-value test already
holds. Nothing `ccp mutate` records or prints changes.

## Context (not checked)

Finding F13 of architect pass `ar-20261130T163933Z-c749` (`docs/delivery/reviews/ar-20261130T163933Z-c749.md`), and
the follow-up of 0354's reviewer and verifier that the lead passed to this triage: no test covers failing tests whose
every kind is None.

0191 (on hold; its `paths` hold all of `tests/`) rules on nothing here; whichever lands second rebases. No other open
task changes `ccp/mutate.py`.

Measured at `d4c05395`:

- The row's kinds are decided inline in `"def mutate"`'s loop:
  `kinds = {"failed_kinds": [k for _, k in found]} if any(k for _, k in found) else {}`
  (`git grep -n 'if any(k for _, k in found)' -- ccp/mutate.py` at `d4c05395`: 1 line).
- 0354's reviewer: `tests.test_mutate_interface.SeveralTests.test_the_product_s_section_pattern_replaces_the_pack_s`
  uses the pattern `^NEVER: `, which matches nothing, so `found` is empty and the row has no `failed_kinds` whether
  the code tests `any(k ...)` or only `found`; the mutant `if any(k for _, k in found) else {}` => `if found else {}`
  survives `tests.test_mutate_interface` and `tests.test_mutate`, and would write `failed_kinds: [null, …]` for a
  product whose `section_re` matches but has no `kind` group.
- `tests.test_mutate.Refusals.test_a_worktree_of_another_task` builds a `mut` and a `rev` worktree of another task on
  the git fixture and runs `ccp mutate` in each; the same branch of `"def _worktree"` is held on plain values by
  `tests.test_mutate_refusals.Worktree.test_each_seat_s_worktree_of_the_task_is_taken_and_another_task_s_is_refused`.
  `grep -c "    def test_" tests/test_mutate.py` at `d4c05395`: 77 tests (the health summary: 59 s, the slowest module).

**Ruled.**

- `ccp/mutate.py` gains `failed_kinds(found)`: given `_failed`'s `(id, kind)` list, it returns the list of kinds in
  order, or None when no entry has a kind (an empty list included). The loop builds the row's `failed_kinds` from it
  and leaves the key out on None, as now.
- `tests/test_mutate_interface.py`'s `FailedIds` class gains
  `test_kinds_are_kept_in_order_and_left_out_when_no_failing_test_has_one`: `[("a", "FAIL"), ("b", None)]` gives
  `["FAIL", None]`; `[("a", None), ("b", None)]` gives None; `[]` gives None.
- By E15, `tests.test_mutate.Refusals.test_a_worktree_of_another_task` goes; the other `Refusals` cases stay as the
  wiring. No other test expectation changes.
- No SPEC change: §20.6 already says the kinds are left out when every entry is None (0354's signed passage).

## Scope

- **In:** `ccp/mutate.py` (`failed_kinds` and its one caller); `tests/test_mutate.py`;
  `tests/test_mutate_interface.py`.
- **Out:** whether an error-only kill counts as `killed` (deferred in `docs/ROADMAP.md`); a line-anchored mutant
  form (deferred in `docs/ROADMAP.md`, `ar-20261130T163933Z-c749` F12); the SPEC.

## dod_checks

- id: `code-01`
  story: As a maintainer, the row's kinds rule is pinned on plain values for every case.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_mutate_interface.FailedIds.test_kinds_are_kept_in_order_and_left_out_when_no_failing_test_has_one tests.test_mutate_interface`.
  expect: exit 0.
  dry run (`d4c05395`): exit 1 (`AttributeError: type object 'FailedIds' has no attribute 'test_kinds_are_kept_in_order_and_left_out_when_no_failing_test_has_one'`).
- id: `test-01`
  story: As a maintainer, the slowest module no longer runs the end-to-end twin of a plain-value refusal, and the plain-value test still holds it.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -n 'def test_a_worktree_of_another_task' -- tests/test_mutate.py`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_mutate_refusals.Worktree.test_each_seat_s_worktree_of_the_task_is_taken_and_another_task_s_is_refused tests.test_mutate`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`d4c05395`): step 1 printed 1 line; step 2 exit 0.

## Implementation notes

- `ccp/mutate.py`: `failed_kinds(found)` returns the kinds in order, or None when no entry has a kind (an empty list included); `"def mutate"`'s loop builds the row's `failed_kinds` from it and leaves the key out on None, as before.
- `tests/test_mutate_interface.py`: `FailedIds.test_kinds_are_kept_in_order_and_left_out_when_no_failing_test_has_one` holds the three cases. The mutant `if any(k for _, k in found) else None` => `if found else None` is killed by it.
- `tests/test_mutate.py`: `Refusals.test_a_worktree_of_another_task` removed (E15); the plain-value `tests.test_mutate_refusals.Worktree` test holds the branch.

## Verification notes
- 2026-11-30 — verifier, PR #436 head `3e1f908` (squash `b03f055`): APPROVE. Passed: code-01, test-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0360-a-mutant-row-s-kinds-are-decided-on-plain-values-and-a-refusal-s-end-to-end-twin-goes.json.

