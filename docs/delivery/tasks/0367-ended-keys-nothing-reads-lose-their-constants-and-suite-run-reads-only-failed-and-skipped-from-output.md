---
task_id: 0367-ended-keys-nothing-reads-lose-their-constants-and-suite-run-reads-only-failed-and-skipped-from-output
title: The seven ended keys nothing reads (the three cache-tally patterns, task_log.index, package_docs.no_delivery_ids, estimate.path_suffixes, gate.cut_line_seconds) become plain removed keys saying what applies, so suite run reads only failed and skipped from output and the tally fixture goes; calibration's unread k goes; an ended key's warning shows its constant as JSON; the loader's stale reasons and docstring are rewritten; the tests of choices a product can no longer make go
status: done
kind: feature
depends_on: []
spec_refs: ["S14", "S29"]
review_refs: ["ar-20261203T013536Z-6c2a#F02", "ar-20261203T013536Z-6c2a#F05", "ar-20261203T013536Z-6c2a#F06"]
review_point: R42
paths: ["ccp/config.py", "ccp/suite.py", "contracts/plane_config.schema.json", "tests/suite_fixture.py", "tests/test_suite.py", "tests/test_plane_json_constants.py", "tests/test_short_plane_json.py", "tests/test_plane_config_defaults.py", "tests/test_config_unknown_keys.py", "tests/test_machine_account.py", "tests/test_delivery_ids.py", "tests/test_gate_time.py", "tests/test_estimate.py", "tests/test_task_format.py", "tests/test_review_points.py", "tests/test_prompt_review_refs.py"]
clashes_with: ["0191-the-grace-release-ends", "0370-ended-constants-are-read-from-one-place-and-the-tests-derive-the-ended-keys-from-the-registry"]
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0367-ended-keys-nothing-reads-lose-their-constants-and-suite-run-reads-only-failed-and-skipped-from-output

## Intent

A key R41 ended that no code reads is a plain removed key whose warning says what applies instead, with no constant
left in a defaults dict for it. `ccp suite run` reads only the failed and skipped counts from a run's output, as
§14.3 says; the ran, cached and cached-tests counts come only from a result file. An ended key's warning shows its
constant the way plane.json spells it (`true`, `"docs/delivery"`), not as a Python value. The loader's warnings and
docstrings stop naming ended keys as settings, and no test exercises a choice a product can no longer make.

## Context (not checked)

Findings F02 and F05 of architect pass `ar-20261203T013536Z-6c2a`
(`docs/delivery/reviews/ar-20261203T013536Z-6c2a.md`), and F06's `ccp/config.py` part, with the R41 follow-ups the
lead passed to that triage: suite.py's idle output-pattern reading for ran, cached and cached_tests (0362), and an
ended key's `why` printing a Python repr (0361). 0361's mechanism (`_ENDED_KEYS`) keeps an ended key's value in its
block's dict for its readers, "or a plain `REMOVED` entry when no reader is left" (0364's Context); these seven have
no reader left.

**The keys and their readers**, measured at `dd76bb1c`:
- `suite.summary`'s `ran_re`, `cached_re` and `cached_tests_re` are `[]` in `SUITE_SUMMARY_DEFAULTS`; `suite._field_patterns`
  builds patterns for every name in `SUMMARY_FIELDS` (`"failed", "skipped", "ran", "cached", "cached_tests"`), so it
  compiles three empty lists; only `tests/suite_fixture.py`'s `tallied()` patches them in, at 4 places in
  `tests/test_suite.py` (`git grep -nw tallied -- tests` at `dd76bb1c`: 7 lines, the definition and import
  included). `_Counter` is not dead: it counts the tests (`_count_res`) and the failed and skipped fields.
- `git grep -nE 'task_log(\.get\(|\[)"index"' -- ccp` at `dd76bb1c`: no output. `git grep -n 'cut_line_seconds\|no_delivery_ids\|path_suffixes' -- ccp ':(exclude)ccp/config.py'` at `dd76bb1c`: no output; `config.gate_limits` takes the cut line as `limit * GATE_CUT_SHARE`.
- `ESTIMATE_DEFAULTS["calibration"]` holds `"k": None`, which `calibrate.settings` does not read (it reads
  `half_life` and `min_pairs`).
- `config.py`'s `why=f"a constant in code, {defaults[key]!r}"` prints `'docs/delivery'`, `True`, `None` and a Python
  dict; `constant_override`'s `shown = repr(out.value)` does the same for the three kept constants.
- The removed-key reasons of `suite.summary.modules_ran_re` and `modules_cached_re` ("its name is ran_re", "its
  name is cached_re") point at keys that are themselves removed; `_workers_problems`'s docstring says it checks "`small_estimate_minutes` an integer >= 1",
  which it no longer does.
- The tests of ended choices: `tests.test_task_format`'s `test_a_product_may_require_an_extra_section` and
  `test_a_configured_kind_sets_its_own_refs`, `tests.test_review_points`'s `test_a_custom_register_path`,
  `tests.test_prompt_review_refs`'s `test_the_record_is_in_the_products_own_reviews_directory` (each patches a
  constant to a value no product can set).
- No SPEC change: `git grep -n 'cut_line_seconds\|no_delivery_ids\|path_suffixes\|cached_tests_re' -- docs/spec` at
  `dd76bb1c` prints nothing, §5 already says every product keeps the index (`docs/spec/01-model.md`, "a
  `task_log.index` a product sets is a removed key"), and §14.3 already says "No pattern reads the units ran or cached
  from the output" and names `ran_re` and `cached_re` removed keys.

**Ruled.**
- The seven keys leave `_ENDED_KEYS` and their block's dict and become plain `REMOVED` entries in `KEY_OUTCOMES`, each
  `why` saying what applies: the three patterns, "a result file gives ran, cached and cached_tests (§14.3)";
  `task_log.index`, "every product keeps the generated index (§5.7)"; `package_docs.no_delivery_ids`, "a package doc
  never names a delivery id (§21.3)"; `estimate.path_suffixes`, "the estimator's own suffix list"; `gate.cut_line_seconds`,
  "the cut line is 90% of the gate's limit (§14.6)". `calibration` loses `"k"`.
- `suite._field_patterns` builds patterns for `failed` and `skipped` only; `_Counter`, `counted`, `SUMMARY_FIELDS` and
  the result-file reading of all five fields stay. `tallied()` and `TALLY_SUMMARY`'s three tally patterns go; the
  all-cached and missing-count rules (`all_cached_tests`, the summary line) are tested on plain `fields` values. The
  test of a quoted tally inside a line goes (nothing reads a tally from output). The test that the removed
  `modules_*_re` names are ignored stays.
- The removed-key reasons for `suite.summary.modules_ran_re` and `modules_cached_re` say "a result file gives ran and
  cached (§14.3)"; `_workers_problems`'s docstring drops `small_estimate_minutes`.
- An ended key's `why`, and `constant_override`'s message for a kept constant, show the value as JSON
  (`json.dumps(value, sort_keys=True)`): `a constant in code, "docs/delivery"`, `a constant in code, 95`.
- The schema: each of the seven properties holds only `deprecated` and a description starting `Removed (SPEC §29.3):
  ignored, with a warning.` followed by what applies; no `default`. `calibration`'s `k` goes from its schema too.
- Tests: the four tests of ended choices go; a test that reads one of the seven from its block's dict (for
  instance `tests/test_delivery_ids.py`'s `no_delivery_ids`, `tests/test_gate_time.py`'s set of `gate` properties,
  `tests/test_estimate.py`'s whole `estimate` block) reads what is left; tests that pin a Python repr pin the JSON
  form. New: `tests.test_plane_json_constants.EndedKeys.test_a_key_nothing_reads_is_a_plain_removed_key_saying_what_applies`
  (each of the seven is `REMOVED`, not in `config.ENDED`, absent from its block's dict, and its `why` does not say
  "a constant in code"), `tests.test_plane_json_constants.EndedKeys.test_an_ended_keys_why_shows_its_constant_as_json`
  (`task_log.dir`'s `why` is `a constant in code, "docs/delivery"`) and
  `tests.test_suite.Digest.test_only_failed_and_skipped_are_read_from_the_output` (`_field_patterns`'s keys are
  `failed` and `skipped`).

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, the schema and all of `tests/`): it ends the
grace of moved keys in the same loader and registry; recorded as a clash because both change `KEY_OUTCOMES` and the
schema's deprecated properties. **With 0370**: both change how the ended keys are held and tested
(`tests/test_plane_json_constants.py`'s copies); they run one at a time, in either order.

## Scope

- **In:** `ccp/config.py`; `ccp/suite.py`; `contracts/plane_config.schema.json` (the seven properties and
  `calibration.k`); the test modules in `paths`.
- **Out:** reading the other ended constants from one place, and the copied registry in the tests (0370); text
  outside `ccp/config.py` (0366); `docs/adr/` (ADR-0043 keeps the keys it decided on); the SPEC (no change, measured
  above).

## dod_checks

- id: `code-01`
  story: As a product's lead, the seven keys are removed keys saying what applies, an ended key's warning shows its constant as JSON, and suite run reads only failed and skipped from output.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plane_json_constants.EndedKeys.test_a_key_nothing_reads_is_a_plain_removed_key_saying_what_applies tests.test_plane_json_constants.EndedKeys.test_an_ended_keys_why_shows_its_constant_as_json tests.test_suite.Digest.test_only_failed_and_skipped_are_read_from_the_output tests.test_plane_json_constants tests.test_short_plane_json tests.test_plane_config_defaults tests.test_config_unknown_keys tests.test_machine_account tests.test_delivery_ids tests.test_gate_time tests.test_estimate tests.test_task_format tests.test_review_points tests.test_prompt_review_refs tests.test_suite`.
  expect: exit 0.
  dry run (`dd76bb1c`): exit 1, 3 errors: the 3 named new tests do not exist.
- id: `code-02`
  story: As a maintainer, no constant, pattern fixture or loader text is left for the seven keys.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nF -e '"ran_re": []' -e '"cached_re": []' -e '"cached_tests_re": []' -e '"index": True' -e '"no_delivery_ids": True' -e '"path_suffixes": None' -e '"cut_line_seconds": None' -e '"k": None' -- ccp/config.py`.
    2. Run `git grep -nw tallied -- tests`.
    3. Run `git grep -nE 'its name is .ran_re.|its name is .cached_re.|.small_estimate_minutes. an integer|[{]defaults\[key\]!r[}]|shown = repr[(]' -- ccp/config.py`.
  expect: steps 1 to 3 each print nothing (git grep's exit 1).
  dry run (`dd76bb1c`): step 1 exit 0, 8 lines; step 2 exit 0, 7 lines; step 3 exit 0, 5 lines.
- id: `test-01`
  story: As a maintainer, no test exercises a task-log, register or reviews-directory choice a product can no longer make.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'def (test_a_product_may_require_an_extra_section|test_a_configured_kind_sets_its_own_refs|test_a_custom_register_path|test_the_record_is_in_the_products_own_reviews_directory)\(' -- tests`.
  expect: no output (git grep's exit 1).
  dry run (`dd76bb1c`): exit 0, 4 lines.

## Implementation notes

- The seven keys leave `_ENDED_KEYS` and their blocks' dicts and are plain `REMOVED` entries in `KEY_OUTCOMES`, each
  `why` the ruled text; `calibration` loses `k`. The loader knows the removed keys of `gate` and `package_docs` through
  `_known(..., old=...)`, as it already did for `task_log`, `estimate` and `suite.summary`: it drops unknown keys before
  it applies the outcomes, so without it a product setting `gate.cut_line_seconds` or `package_docs.no_delivery_ids`
  would hear "unknown key" instead of the removed-key warning.
- `config._as_json` (`json.dumps(value, sort_keys=True)`) gives an ended key's `why` and `constant_override`'s
  constant. The value a product sets, in `constant_override`'s "the value … set here" clause, is still shown as
  Python's repr: the narrowest reading of the ruling, which names the constant.
- `suite.OUTPUT_FIELDS` (`failed`, `skipped`) are the fields `_field_patterns` builds; `SUMMARY_FIELDS` and the
  result-file reading of all five stay. `TALLY_SUMMARY` keeps only its `show_re`; the all-cached and missing-count
  tests run on plain `fields` and the summary line.
- `tests.test_plane_json_constants.UNREAD` names the seven; `PLAIN_REMOVED` includes them, so the plain-removed
  schema and load-warning tests cover them too.
- Context's SPEC premise: `git grep -n 'cut_line_seconds\|no_delivery_ids\|path_suffixes\|cached_tests_re' --
  docs/spec` prints `docs/spec/02-delivery.md:779` (at `dd76bb1c` too), the §14.3 line naming `cached_tests_re` a
  removed key, so the no-SPEC-change conclusion holds.
- Fix round 1 (review NITs): `TASK_LOG_DEFAULTS["sections"]`'s comment no longer says a product may require more
  (an ended constant); the `ran_re`/`cached_re` half of `test_suite`'s ended-summary-keys test moved into
  `test_the_removed_knob_names_are_ignored`, since those two are now plain removed keys, leaving the ended test with
  `tail_lines` and `max_chars`; `_BLOCK_KEYS["package_docs"]` is re-wrapped under 120 columns.

## Verification notes
- 2026-12-03 — verifier, PR #450 head `f75318a` (squash `44533b8`): APPROVE. Passed: code-01, code-02, test-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0367-ended-keys-nothing-reads-lose-their-constants-and-suite-run-reads-only-failed-and-skipped-from-output.json.

