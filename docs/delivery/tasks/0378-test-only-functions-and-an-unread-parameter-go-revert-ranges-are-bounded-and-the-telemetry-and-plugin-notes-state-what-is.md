---
task_id: 0378-test-only-functions-and-an-unread-parameter-go-revert-ranges-are-bounded-and-the-telemetry-and-plugin-notes-state-what-is
title: Three functions only tests call and calibrate.model's unread cfg go, a --revert range of more than nine digits is refused with exit 2 instead of a traceback, and the telemetry and plugin design notes state what the receiver, the settings and the plugin do now, with no superseded rule, former location, removed key or wrong section
status: done
kind: feature
depends_on: []
spec_refs: ["S20", "S24"]
review_refs: ["ar-20261203T142044Z-e7ee#F07", "ar-20261203T142044Z-e7ee#F08"]
review_point: R44
paths: ["ccp/refs.py", "scripts/observability/spec_maintainer.py", "tests/test_refs.py", "tests/test_operator_rename.py", "ccp/calibrate.py", "ccp/cli.py", "ccp/estimate.py", "ccp/estimator.py", "tests/test_calibrate.py", "ccp/mutate.py", "tests/test_mutate.py", "docs/design/telemetry.md", "docs/design/plugin.md"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0378-test-only-functions-and-an-unread-parameter-go-revert-ranges-are-bounded-and-the-telemetry-and-plugin-notes-state-what-is

## Intent

No function lives only for its tests and no function takes a config it does not read. A worker who mistypes a huge
line range in `ccp mutate --revert` gets the same refusal as for any range the file does not have. A reader of the
telemetry and plugin design notes learns what the receiver, the settings and the plugin do now, without reading a rule
and then its retraction, a file's former location or a key that no longer exists.

## Context (not checked)

Findings F07 and F08 of architect pass `ar-20261203T142044Z-e7ee`
(`docs/delivery/reviews/ar-20261203T142044Z-e7ee.md`), bundled with the R43 follow-ups the lead passed to that
triage in the same files:

> 0372: docs/design/plugin.md's history item on the removed spec_maintainer.protocol_doc key goes in the post-R43 sweep; 0374's paths don't hold plugin.md

> 0373: calibrate.model's unread cfg parameter (callers in estimate.py/estimator.py) and a digit bound on mutate._ranges' --revert ranges go in the post-R43 sweep

Measured at `281adec2`:
- F07: `git grep -nwE 'actor_for|spec_ref|spec_ref_re' -- ccp scripts plugin tests bin` at `281adec2`: 7 lines, the
  definitions in `ccp/refs.py` (`spec_ref_re`, `spec_ref`) and `scripts/observability/spec_maintainer.py`
  (`actor_for`) and their calls in `tests/test_refs.py` and `tests/test_operator_rename.py`; SPEC refs are read by
  `ccp/spec.py` and `ccp/docrules.py` with their own patterns.
- `calibrate.model(q, cfg, by)` reads no `cfg` (`settings()` takes none since 0373):
  `git grep -nE 'calibrate\.model\([^)]*cfg' -- ccp tests` at `281adec2`: 6 lines, 5 calls (`ccp/cli.py` twice,
  `ccp/estimate.py`, `ccp/estimator.py`, `tests/test_calibrate.py`) and `ccp/estimate.py`'s error text.
- `mutate._ranges` calls `int()` on each bound that `RANGE_RE` (`[1-9][0-9]*`) matched, with no digit bound, so a
  bound of more than 4300 digits raises the interpreter's `ValueError`, a traceback; a text mutant's line got
  `MAX_LINE_DIGITS` in 0373. §20.6 already says "a range outside the file, refuses the call (exit 2)"
  (`git grep -n 'range outside the file' -- docs/spec` at `281adec2`: 1 line), so no SPEC change.
- F08: `git grep -nE 'Superseded|[*]Replaces[*]|§8\.4 records' -- docs/design/telemetry.md` at `281adec2`: 4 lines
  (the spike's pointer to §8.4, which is "Configuration knobs"; the receiver's dropped records; `ccp otel env
  --project`'s old block; the project key's *Replaces*). `git grep -nE 'templates/(claude-|docs-delivery/)|used to be|protocol_doc' -- docs/design/plugin.md`
  at `281adec2`: 5 lines (the Layout item's former locations and the removed `spec_maintainer.protocol_doc` item).
- A cold whole-suite run with F07 and the `cfg` removal simulated at `281adec2` in a scratch copy failed no module.

**Ruled.**
- `Ids.spec_ref_re`, `Ids.spec_ref` and `actor_for` are deleted with their test lines.
  `tests/test_operator_rename.py`'s `test_the_operator_is_an_actor_and_an_old_name_reads_as_system` keeps its
  `lib.ACTORS` assertion and is renamed `test_the_operator_is_an_actor`.
- `calibrate.model(q, by=None)`: every caller drops `cfg`, `estimate.latest`'s error names `calibrate.model(q)`, and
  `tests/test_calibrate.py`'s cache test calls `calibrate.model(self.q)` under its patch, with no product.
- `_ranges` refuses a bound of more than `MAX_LINE_DIGITS` digits before `int()`, with its refusal for a range the
  file does not have (exit 2, "lines <part> are not a range of <file>'s <n> lines", the part as given). New test
  `tests.test_mutate.RevertLines.test_a_range_of_more_than_nine_digits_is_refused_with_exit_2` (`1234567890` and a
  `2-` followed by 5000 nines, on a seven-line file).
- `docs/design/telemetry.md`: the spike's sentence points at "The headless spike's results", below; the receiver's
  item says a record with no known project goes by session or to the system sink (the routing order, below) and keeps
  "Metrics are accepted and ignored."; the `ccp otel env --project ID` item is cut (the project key item states what
  `ccp otel env` prints); the project key item ends at "without `--project` it prints the user block as before.",
  its *Replaces* sentences cut.
- `docs/design/plugin.md`: the Layout item lists the plugin's parts with no former location; the protocol doc item is
  cut.

**How this fits with 0191** (on hold; its `paths` hold all of `tests/`): it changes none of this code; recorded as a
clash because both edit tests.

## Scope

- **In:** the files in `paths`.
- **Out:** the SPEC (above); `ccp/spec.py` and `ccp/docrules.py`'s own ref patterns; the rest of the two design
  notes.

## dod_checks

- id: `code-01`
  story: As a maintainer, no function lives only for its tests and calibrate.model takes no config.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nwE 'actor_for|spec_ref|spec_ref_re' -- ccp scripts plugin tests bin`.
    2. Run `git grep -nE 'calibrate\.model\([^)]*cfg|def model[(]q: Path . None, cfg' -- ccp tests`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`281adec2`): step 1 exit 0, 7 lines; step 2 exit 0, 7 lines (the definition, 5 calls and `ccp/estimate.py`'s error text).
- id: `code-02`
  story: As a worker, a huge revert range is refused cleanly, and the touched modules pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_mutate.RevertLines.test_a_range_of_more_than_nine_digits_is_refused_with_exit_2 tests.test_mutate tests.test_refs tests.test_operator_rename tests.test_calibrate`.
  expect: exit 0.
  dry run (`281adec2`): exit 1, 1 error: the named new test does not exist; the other 129 tests pass.
- id: `doc-01`
  story: As a reader, the telemetry and plugin notes state what is, cite the right section and name no former location or removed key.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'Superseded|[*]Replaces[*]|§8\.4 records' -- docs/design/telemetry.md`.
    2. Run `git grep -nE 'templates/(claude-|docs-delivery/)|used to be|protocol_doc' -- docs/design/plugin.md`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`281adec2`): step 1 exit 0, 4 lines; step 2 exit 0, 5 lines.

## Implementation notes

- Deleted `Ids.spec_ref_re`, `Ids.spec_ref`, `actor_for` and their test lines; `test_operator_rename.py` no longer imports
  `spec_maintainer` (nor needs its `sys.path` insert), so both went with it.
- `calibrate.model(q, by=None)`: five callers and `estimate.latest`'s error text dropped `cfg`; the calibrate cache
  test calls `calibrate.model(self.q)` under its patch with no `Product`.
- `mutate._ranges` refuses a bound of more than `MAX_LINE_DIGITS` digits before `int()`, as "lines <part> are not a
  range of <file>'s <n> lines" with the part as given (exit 2).
- telemetry.md and plugin.md cut as ruled. Left as is, out of Scope: the "finding" item of telemetry.md's last section
  still says "the product block of docs/design/telemetry.md exported nothing", a block this task's cut no longer
  describes.

## Verification notes
- 2026-12-03 — verifier, PR #462 head `aae2984` (close's catch-up of the approved `697a76c`, gate run st-20261203T232529Z-58ecc6) (squash `38ef061`): APPROVE. Passed: code-01, code-02, doc-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0378-test-only-functions-and-an-unread-parameter-go-revert-ranges-are-bounded-and-the-telemetry-and-plugin-notes-state-what-is.json.

