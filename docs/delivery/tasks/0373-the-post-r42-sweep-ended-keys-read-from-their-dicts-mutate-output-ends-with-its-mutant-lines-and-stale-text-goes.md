---
task_id: 0373-the-post-r42-sweep-ended-keys-read-from-their-dicts-mutate-output-ends-with-its-mutant-lines-and-stale-text-goes
title: The post-R42 sweep - the last two readers of ended keys take them from their defaults dicts and three functions lose their unread cfg, ccp mutate's per-mutant lines end its output when both streams share a pipe and a line of more than nine digits is refused, constant_override shows the value set as JSON, and the descriptions, comments, design notes and tests that still treat ended keys or retired text as current are corrected
status: done
kind: feature
depends_on: []
spec_refs: ["S20", "S29"]
review_refs: ["ar-20261203T094014Z-c7b0#F03", "ar-20261203T094014Z-c7b0#F05", "ar-20261203T094014Z-c7b0#F10"]
review_point: R43
paths: ["ccp/cli.py", "ccp/quality.py", "ccp/config.py", "ccp/calibrate.py", "ccp/health.py", "ccp/suite.py", "ccp/mutate.py", "ccp/tasklog.py", "contracts/plane_config.schema.json", "contracts/adr.schema.json", "docs/design/orientation.md", "docs/design/board.md", "tests/test_stale_blockers_retired.py", "tests/test_calibrate.py", "tests/test_gate_time.py", "tests/test_machine_account.py", "tests/test_rules.py", "tests/test_pkgdocs_config.py", "tests/test_short_plane_json.py", "tests/test_mutate.py", "tests/test_mutate_refusals.py", "tests/test_plane_json_constants.py"]
clashes_with: ["0191-the-grace-release-ends", "0372-the-plane-reads-no-managed-copy-agents-skills-protocols-and-hooks-come-from-the-plugin", "0374-the-spec-drops-its-removed-key-notes-and-the-board-and-rotation-drop-their-one-value-fields"]
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0373-the-post-r42-sweep-ended-keys-read-from-their-dicts-mutate-output-ends-with-its-mutant-lines-and-stale-text-goes

## Intent

The ended keys' leftovers are gone: every reader of an ended constant takes it from its defaults dict, no function
takes a config it does not read, and no description, comment, design note or test treats an ended key or a retired
sentence as current. A worker reading the tail of `ccp mutate`'s combined output sees the per-mutant lines, and an
absurd line number in a text mutant is refused like any line the file does not have. The warning for a set constant
shows both values the same way.

## Context (not checked)

Findings F03, F05 and F10 of architect pass `ar-20261203T094014Z-c7b0`
(`docs/delivery/reviews/ar-20261203T094014Z-c7b0.md`), bundled with the R42 follow-ups the lead passed to that triage
(the reviewers' and verifiers' follow-ups on 0366 to 0370), all one area: one post-R42 sweep. The lead ruled on
2026-12-03:

> R42's leftover stale readers and texts (...) go in one post-R42 sweep; the set value becomes JSON there too

Measured at `ed0bc7e0`:
- F05: `git grep -nF -e '(cfg.usage or config.USAGE_DEFAULTS)' -e 'a[k] for k in ("every_n_tasks", "max_days"' -- ccp`
  at `ed0bc7e0`: 2 lines (`ccp/cli.py`'s usage advice knobs, `ccp/quality.py`'s architect `settings`, which reads
  the ended `max_days`, `drift_ratio`, `grace_tasks` and `triage_grace_tasks` from the loaded block beside the live
  `every_n_tasks`, `notes_due` and `refactor_every`). `config.gate_limits(cfg)`, `calibrate.settings(cfg)` and
  `health.small_tasks(cfg, rows)` read no `cfg`; their callers are `ccp/health.py`, `ccp/suite.py`,
  `ccp/calibrate.py` and the tests (`git grep -nP 'gate_limits\(|calibrate\.settings\(|small_tasks\(' -- ccp tests`
  at `ed0bc7e0`: 13 lines, the definitions included).
- F03: `ccp/cli.py`'s command runner prints the JSON body with `print` and then the `after` lines to stderr; `git
  grep -nE 'flush=True|stdout.flush' -- ccp/cli.py` at `ed0bc7e0` prints nothing, so with both streams on one pipe
  the buffered JSON comes last.
- `ccp/mutate.py`'s `LINE_RE` is `([0-9]+):(.*)` and `parse` calls `int()` on the digits; `python3 -c "int('9'*5000)"`
  raises `ValueError` (the interpreter's digit limit), so such a line is a traceback, not an exit 2 (0369's verifier
  follow-up).
- F10 and the lead's text items: `git grep -nE 'Its name is (ran|cached)_re|plane.json adr.statuses' -- contracts`
  at `ed0bc7e0`: 3 lines; `ccp/tasklog.py`'s "a product may require more" comment (1 line);
  `tests/test_stale_blockers_retired.py` cites §23.4 for the snapshot's retirement twice, which §23.4 no longer
  states since 0368 (ADR-0034 D7 holds it); `docs/design/orientation.md`'s "How the orientation was accepted" names
  the managed copies' drift check; `docs/design/board.md`'s architect card names `max_days`, `refactor_every` and
  "drift against `drift_ratio`", where the board's fields are `settings.max_days`, `settings.refactor_every` and
  `drift.drift_limit`.
- Tests restating ended values: `tests/test_calibrate.py` patches `calibration` with a `"k": None` the constant no
  longer holds; `tests/test_machine_account.py`'s `test_a_value_set_is_ignored_with_one_warning_naming_the_constant`
  repeats what `tests/test_plane_json_constants.py`'s `EndedKeys` checks for every ended key, with four values
  copied; `git grep -nF -e '(600, 540)' -e '(4, 1, 2, 4)' -e 'max_checks"], 6)' -- tests/test_gate_time.py tests/test_rules.py tests/test_pkgdocs_config.py`
  at `ed0bc7e0`: 5 lines of copied constants (E4).

**Ruled.**
- `ccp/cli.py`'s `usage` reads `config.USAGE_DEFAULTS["advice"]`; `ccp/quality.py`'s `settings` takes the four ended
  figures from `config.ARCHITECT_DEFAULTS` and the three live ones from the loaded block.
- `gate_limits()`, `calibrate.settings()` and `health.small_tasks(rows)` take no `cfg`; every caller drops it.
- `ccp/cli.py`'s runner flushes stdout before it prints the `after` lines, so they end the combined output. §20.6
  already says the lines go to stderr after the JSON; no SPEC change (`git grep -n 'one line per mutant' --
  docs/spec` at `ed0bc7e0`: 1 line, §20.6, unchanged).
- A line-anchored mutant whose line has more than nine digits is refused before `int()` (exit 2), with the refusal
  for a line the file does not have; `together`'s docstring says a part may name its line.
- `config.constant_override`'s warning shows the value set as JSON (`_as_json`), as it shows the constant.
  `tests/test_plane_json_constants.py`'s three assertions of the old form (the values `/elsewhere`, `.other` and
  `../trees`; `git grep -n "the value '" -- tests/test_plane_json_constants.py` at `ed0bc7e0`: 3 lines) assert the
  value as JSON (`the value "/elsewhere" set here still applies`).
- The two schema descriptions say "Removed (SPEC §29.3): ignored, with a warning. A result file gives ran and cached
  (SPEC §14.3)."; `contracts/adr.schema.json`'s `status` says one of the plane's ADR statuses (`ADR_DEFAULTS`), moved
  by `ccp adr status` along its transitions; `ccp/tasklog.py`'s comment says the canonical six (the plane's
  constant).
- `tests/test_stale_blockers_retired.py` cites ADR-0034 D7 for the snapshot; `docs/design/orientation.md`'s section
  drops the drift check (the fresh-session question and its answer from the SessionStart context stay);
  `docs/design/board.md` names the board fields above.
- Tests: `test_calibrate` drops `"k": None`; `test_machine_account` drops
  `test_a_value_set_is_ignored_with_one_warning_naming_the_constant` and `CASES` (the class's other tests stay);
  `test_gate_time`, `test_rules` and `test_pkgdocs_config` compare with `GATE_DEFAULTS` and `GATE_CUT_SHARE`,
  `ARCHITECT_DEFAULTS` and `TASK_LOG_DEFAULTS`.
- New tests: `tests.test_mutate.Outcomes.test_the_mutant_lines_end_the_output_when_both_streams_share_one_pipe` (a
  run of `bin/ccp mutate` with stderr joined to stdout: the last line is a `mutant 1:` line),
  `tests.test_mutate_refusals.TextMutants.test_a_line_of_more_than_nine_digits_is_refused_with_exit_2` and
  `tests.test_short_plane_json.Constants.test_the_value_set_is_shown_as_json_beside_the_constant`.

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, `contracts/plane_config.schema.json` and all
of `tests/`): it ends the grace of moved keys in the same loader, its warnings and the schema's deprecated
descriptions; recorded as a clash. **With 0374**: that task makes `architect.refactor_in_scope` a plain removed key
in the same registry and schema and its tests (both edit `tests/test_plane_json_constants.py`); recorded as a clash,
so they run one at a time, in either order. **With 0372**: both edit `docs/design/board.md` (0372 its pinned-definition
line, this task the architect card); recorded as a clash.

## Scope

- **In:** the files in `paths`.
- **Out:** the SPEC (above); `ccp/usage.py` (0371's); the managed-copy text (0372's); `tests/test_health_suite.py`'s
  figures (the reviewer's "5/10" pins were not found as stated, `git grep -nwE '5|10' -- tests/test_health_suite.py`
  at `ed0bc7e0` shows fixture data, not a copied constant).

## dod_checks

- id: `code-01`
  story: As a maintainer, no reader takes an ended key from the loaded block and no function takes a config it does not read.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nF -e '(cfg.usage or config.USAGE_DEFAULTS)' -e 'a[k] for k in ("every_n_tasks", "max_days"' -- ccp`.
    2. Run `git grep -nE 'def (gate_limits|small_tasks)[(]cfg|def settings[(]cfg' -- ccp/config.py ccp/calibrate.py ccp/health.py`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0, 2 lines; step 2 exit 0, 3 lines.
- id: `code-02`
  story: As a worker, the mutant lines end the combined output, a huge line is refused cleanly, and a set constant's warning shows both values as JSON.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_mutate.Outcomes.test_the_mutant_lines_end_the_output_when_both_streams_share_one_pipe tests.test_mutate_refusals.TextMutants.test_a_line_of_more_than_nine_digits_is_refused_with_exit_2 tests.test_short_plane_json.Constants.test_the_value_set_is_shown_as_json_beside_the_constant tests.test_mutate_refusals tests.test_short_plane_json tests.test_gate_time tests.test_calibrate tests.test_machine_account tests.test_rules tests.test_pkgdocs_config tests.test_stale_blockers_retired tests.test_plane_json_constants`.
    2. Run `git grep -n "the value '" -- tests/test_plane_json_constants.py`.
  expect: step 1 exits 0; step 2 prints nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 1, 3 errors: the 3 named new tests do not exist; step 2 exit 0, 3 lines.
- id: `doc-01`
  story: As a reader, no description, comment or design note names an ended key or retired text as current.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'Its name is (ran|cached)_re|plane.json adr.statuses' -- contracts`.
    2. Run `git grep -n 'a product m.y require more' -- ccp`.
    3. Run `git grep -n '23\.4' -- tests/test_stale_blockers_retired.py`.
    4. Run `git grep -nE 'drift check|drift against .drift_ratio.' -- docs/design/orientation.md docs/design/board.md`.
  expect: steps 1 to 4 each print nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0, 3 lines; step 2 exit 0, 1 line; step 3 exit 0, 2 lines; step 4 exit 0, 2 lines.
- id: `test-01`
  story: As a maintainer, no test patches a key the constant lacks, repeats the ended-key check, or copies a constant's value.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nF '"k": None' -- tests/test_calibrate.py`.
    2. Run `git grep -n 'def test_a_value_set_is_ignored_with_one_warning_naming_the_constant' -- tests/test_machine_account.py`.
    3. Run `git grep -nF -e '(600, 540)' -e '(4, 1, 2, 4)' -e 'max_checks"], 6)' -- tests/test_gate_time.py tests/test_rules.py tests/test_pkgdocs_config.py`.
  expect: steps 1 to 3 each print nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0, 1 line; step 2 exit 0, 1 line; step 3 exit 0, 5 lines.

## Implementation notes

- Premises re-measured at `12ceb0e0`: every figure the Context holds is unchanged (the two `(cfg.usage ...)` lines, the 13
  `gate_limits`/`settings`/`small_tasks` lines, no `flush`, the 3 schema lines, 1 tasklog line, 2 `23.4` lines, 2 doc lines,
  5 copied constants, 3 `the value '` lines).
- `quality._architect_view` keeps the key order of `settings`; the live three come from the loaded block, the four ended from
  `ARCHITECT_DEFAULTS`.
- The refusal of a line of more than nine digits is `MAX_LINE_DIGITS` in `ccp/mutate.py`, checked in `parse` before `int()`; it
  says the old text does not start on that line, as `_once` does for a line the file lacks. A `--together` part is parsed by
  the same function, so it is refused the same way. Narrowest reading: leading zeros count as digits (changed in fix round 1,
  below).
- `test_gate_time`'s "a value a product sets is ignored" now loads the product with the `gate` block and compares
  `gate_limits()` with the constants (the function takes no config any more).
- `test_machine_account`'s `TheConstants.test_unset_each_is_the_constant_and_says_nothing` still holds its four literal
  figures; the Context leaves it in place.

- Fix round 1: the review's MINOR is fixed (the `assertNotIn("'nine'", ...)` in `test_the_value_set_is_shown_as_json_beside_the_constant`
  is gone: the `assertIn` already pins the JSON form) and its first NIT (that test builds the constant's text from
  `config._as_json(config.BOARD_DEFAULTS["refresh_minutes"])`, not a copied `(5)`). The second NIT is taken: `parse` counts the
  digits of a line after `lstrip("0")`, so `calc.py:0000000002:...` names line 2 as it did before the PR, and a run of zeros
  with no digit after it is line 0 for `int()`; the refusal still comes before `int()`. The two follow-ups
  (`calibrate.model`'s unread `cfg`, `_ranges`' unbounded `int()`) are left alone as the runner asked.
- Fix round 2: the verifier's MAJOR is fixed. Round 1 counted the digits after `lstrip("0")` but `int()` still got the raw
  digits, so a run of more than 4300 zeros before a short line was a traceback. `parse` now keeps the stripped digits and reads
  `int(digits or "0")`, the refusal still before `int()`. `test_a_line_of_more_than_nine_digits_is_refused_with_exit_2` also
  parses 5001 zeros then `2` as line 2 and refuses 5000 zeros then `12345678901` with exit 2, with and without the count.

## Verification notes
- 2026-12-03 — verifier, PR #457 head `ae63216` (squash `0b68060`): APPROVE. Passed: code-01, code-02, doc-01, test-01. Gate: `ccp suite run --lane gate` exit 0, `ccp suite run --lane part -- scripts/gate.sh <the task's modules>` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0373-the-post-r42-sweep-ended-keys-read-from-their-dicts-mutate-output-ends-with-its-mutant-lines-and-stale-text-goes.json.

