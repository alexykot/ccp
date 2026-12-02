---
task_id: 0365-e4-s-long-literal-count-reads-only-the-compared-arguments-and-prints-its-count-and-figure-every-run
title: E4's long-literal count reads only an assert's compared arguments, never its msg, prints its count and figure on every run, and its figure is the count at triage ar-20261201T043621Z-0ea1's head plus 10
status: done
kind: refactor
depends_on: []
rule_refs: ["E4"]
review_refs: ["ar-20261201T043621Z-0ea1#F01"]
review_point: R41
paths: ["scripts/house_checks.py", "docs/delivery/plane.json", "tests/test_self_hosting.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-01
updated: 2026-12-02
---

# Task: 0365-e4-s-long-literal-count-reads-only-the-compared-arguments-and-prints-its-count-and-figure-every-run

## Intent

A worker running E4's house check sees how much room the long-literal count has left on every run, and a message
argument (`msg`) no longer counts as pinned prose, so a test may explain its assert at length. The figure carries ten
of room over the count, as the operator ruled, so a task may add a few long literals and the next triage takes the
room back.

## Context (not checked)

The operator's answer of 2026-11-30 to question 1 of triage `ar-20261130T163933Z-c749` (that record holds it):

> Ratchet +10 (Recommended)

That is option (b): "the count reads only the compared argument, and each triage sets the figure to the count at its
head plus 10". Triage `ar-20261201T043621Z-0ea1` applied E4's text in `docs/ENGINEERING.md` and, until this task
lands, kept the figure at the current rule's count at its head. Finding F01 of architect pass `ar-20261201T043621Z-0ea1`
(`docs/delivery/reviews/ar-20261201T043621Z-0ea1.md`): the count prints nothing under its figure, so no worker sees
the room left, and two tasks reshaped or hoisted literals to stay under it.

Measured at `3b571a5f`:
- `python3 -B scripts/house_checks.py e4-count --max 0` at `3b571a5f`: `E4 long-literal asserts: 440 > 0`, the
  count under the current rule (every argument, `msg` included).
- the count under the rule below, by a scratch script over the same files with `scripts/house_checks.py`'s own
  `parsed`, `tracked` and `_literal` (`python3 -B` from the repo root) at `3b571a5f`: 431. The figure this task sets
  is 431 + 10 = 441.
- `git grep -n 'e4-count --max' -- docs/delivery/plane.json` at `3b571a5f`: 1 line, `--max 447`; this triage's PR
  sets it to 450, the current rule's count (440) plus 10, as E4's applied text says. This task, changing the rule,
  sets 441.

**Ruled.**
- `_long_assert` counts an `assert…` call when one of its compared arguments holds a string of 40 or more characters
  (`_literal`, as now): its first positional argument for `assertTrue`, `assertFalse`, `assertIsNone` and
  `assertIsNotNone`, its first two for every other `assert…` method, and every keyword argument but `msg`. A
  positional argument past those (the `msg`) does not count.
- `e4_count` prints one line on every run: `E4 long-literal asserts: <count> of <figure>` and exit 0 at or under the
  figure; `E4 long-literal asserts: <count> > <figure>` and exit 1 over it, as now.
- `docs/delivery/plane.json`'s E4 check runs `e4-count --max 441`. If the count under this rule at the task's base is
  over 441 (other tasks landed long literals), the implementer stops with a scope question rather than raise it.
- Tests in `tests.test_self_hosting.LongLiteralCount`:
  `test_the_long_literal_count_reads_every_assert_form_and_names_its_figure` drops the `msg=` case from its count
  (its expected count and the under-figure output change, named here);
  `test_the_long_literal_count_skips_a_file_it_cannot_parse` expects the count line on stdout; new
  `tests.test_self_hosting.LongLiteralCount.test_the_count_reads_only_the_compared_arguments_and_prints_count_and_figure_every_run`
  (a long `msg`, positional or keyword, does not count; a long second argument of `assertIn` does; an
  `assertTrue` whose second, `msg`, argument is long does not; the under-figure line names count and figure).

**How this fits with 0191** (on hold; its `paths` hold all of `tests/`): no logic is shared; recorded as a clash only
because 0191's `paths` take every test file. No other open task touches `scripts/house_checks.py`.

## Scope

- **In:** `scripts/house_checks.py` (`_long_assert`, `e4_count`); `docs/delivery/plane.json` (the E4 check's
  figure); `tests/test_self_hosting.py`.
- **Out:** `docs/ENGINEERING.md` (triage `ar-20261201T043621Z-0ea1` wrote E4); `e4-imports`, `e24` and every other
  house check; any test's literals.

## dod_checks

- id: `code-01`
  story: As a maintainer, the count reads only the compared arguments and prints its count and figure every run.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_self_hosting.LongLiteralCount.test_the_count_reads_only_the_compared_arguments_and_prints_count_and_figure_every_run tests.test_self_hosting`.
  expect: exit 0.
  dry run (`3b571a5f`): exit 1: the named new test does not exist.
- id: `code-02`
  story: As a worker, the house check tells me the count and the figure while I am under it.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `python3 -B scripts/house_checks.py e4-count --max 441`.
  expect: exit 0 and exactly one line on stdout, `E4 long-literal asserts: <n> of 441`, with n at most 441.
  dry run (`3b571a5f`): exit 0 and no output (the count prints nothing under its figure).
- id: `code-03`
  story: As the architect, the E4 check's figure is the count at the triage's head plus 10.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -c 'e4-count --max 441' -- docs/delivery/plane.json`.
  expect: `docs/delivery/plane.json:1`.
  dry run (`3b571a5f`): exit 1, no output (the figure at this commit is 447; this triage's PR sets 450, where it also fails).

## Implementation notes

- `_long_assert` reads the first positional argument for the four one-argument forms (a named set,
  `ONE_ARGUMENT_ASSERTS`), the first two for any other `assert…` call, and every keyword argument but `msg`.
- `e4_count` prints `E4 long-literal asserts: <count> of <figure>` at or under the figure; over it, as before.
- The count under the new rule at the base `90885fad` is 431 (the task's measured figure); the E4 check in
  `docs/delivery/plane.json` runs `--max 441`, replacing 450.
- Tests: the two named tests changed as ruled (the `msg=` case dropped, expected count 5 to 4, the figures
  3 and 4; the unparsable-file test expects the count line); the new test covers positional and keyword `msg`,
  `assertTrue` and `assertIsNone` second arguments, `assertIn`'s second argument, a non-`msg` keyword and the
  count-and-figure lines.
- Fix round 1: the new test's table gains `assertFalse` and `assertIsNotNone` cases (long `msg`, count 0), so each
  member of `ONE_ARGUMENT_ASSERTS` is pinned; a recorded mutation dropping either name now fails the test.

## Verification notes
- 2026-12-02 — verifier, PR #442 head `f17fa1b` (squash `811ca72`): APPROVE. Passed: code-01, code-02, code-03. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0365-e4-s-long-literal-count-reads-only-the-compared-arguments-and-prints-its-count-and-figure-every-run.json.

