---
task_id: 0375-unused-names-go-the-kind-check-drops-its-unreachable-branches-and-the-standing-dod-cites-the-right-sections
title: Module-level names nothing reads go (nine with no reference, six only tests read, the tests pointed at what the code calls), the task-kind check drops the branches only a patched constant reached with that patched test, and dod/standing.yaml cites the sections it means and drops its retired parameters
status: done
kind: refactor
depends_on: []
review_refs: ["ar-20261203T094014Z-c7b0#F04", "ar-20261203T094014Z-c7b0#F07", "ar-20261203T094014Z-c7b0#F09"]
review_point: R43
paths: ["ccp/config.py", "ccp/plane.py", "ccp/queue.py", "ccp/rules.py", "ccp/suite.py", "ccp/tasklog.py", "ccp/verify.py", "ccp/adr.py", "ccp/reviewpoints.py", "ccp/init.py", "ccp/architecture_review.py", "dod/standing.yaml", "tests/test_refs.py", "tests/test_init.py", "tests/test_verify_spec_text.py", "tests/test_architect_triage_schema.py", "tests/test_task_placeholders.py"]
clashes_with: []
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0375-unused-names-go-the-kind-check-drops-its-unreachable-branches-and-the-standing-dod-cites-the-right-sections

## Intent

A reader of `ccp` finds no constant or function that looks authoritative but is read by nothing, no branch only a
patched constant reaches, and a standing definition of done that cites the sections it means. Behaviour is unchanged.

## Context (not checked)

Findings F04, F07 and F09 of architect pass `ar-20261203T094014Z-c7b0`
(`docs/delivery/reviews/ar-20261203T094014Z-c7b0.md`), one clean-up area: dead or misleading code and data. F07's
tenth name, `usage.BUILTIN_WINDOWS`, is 0371's (it goes with the window choice).

Measured at `ed0bc7e0`:
- F07: `git grep -nwP 'MERGE_FIELDS|SKIP_REVIEW_FIELDS|DECISIONS|TASK_ID_RE|RULE_RE|resolve_argv|REFACTOR_REFS|PROSE_DEP_RE|LATER_STATES' -- ccp scripts plugin bin tests`
  at `ed0bc7e0`: 9 lines, each name's definition only. `git grep -nwP 'FILE_RE|RULE_ID_RE|ID_RE|origin_host|signed_passages|DISPOSITIONS' -- ccp/adr.py ccp/config.py ccp/reviewpoints.py ccp/init.py ccp/verify.py ccp/architecture_review.py tests`
  at `ed0bc7e0`: 15 lines, the six definitions and 9 test lines. No doc names any of the fifteen (`git grep -nwP` of
  the names over `*.md`, docs, contracts, scripts, plugin and templates at `ed0bc7e0`: no output).
- F04: `git grep -nF -e '_spec_hint(need)' -e 'if "rule_refs" in need' -- ccp/tasklog.py` at `ed0bc7e0`: 2 lines in
  `_check_kind`, where `need` is the refactor's own `refs_any` (`rule_refs`, `review_refs`): `_spec_hint` of it is
  always empty and `rule_refs` is always in it. `tests/test_task_placeholders.py`'s
  `test_a_kind_with_its_own_refs_naming_spec_refs_gets_the_hint` reaches the hint only by patching
  `TASK_LOG_DEFAULTS["kinds"]`.
- `tasklog.kind_forbids` reads `task_log.refs_any`, which one bound product sets (to the default value, read-only
  look at each bound product's `docs/delivery/plane.json` at triage); it stays, as the report proposes.
- F09: `git grep -nE '26\.8|project_params|adapter|25\.3, §27\.1|SPEC §27\.1' -- dod/standing.yaml` at `ed0bc7e0`:
  6 lines. §26.8 does not exist (the kinds are §20.3); the formal gate's verdict record is §15.4, and the merge rule
  §15.5 (§25.3 is the allowance checkpoint, §27.1 health measures); `project_params` and the header's "Project
  adapters supply params" describe the retired adapter and binding keys (`ccp/lib.py` `DERIVED_KEYS` names
  `durable_docs_path` as derived). The only reader of the file is `tests/test_formal_submit.py`, which reads the
  `formal_submit` block.

**Ruled.**
- Deleted, with no replacement: `config.MERGE_FIELDS`, `config.SKIP_REVIEW_FIELDS`, `plane.DECISIONS`,
  `queue.TASK_ID_RE`, `rules.RULE_RE`, `suite.resolve_argv`, `tasklog.REFACTOR_REFS`, `tasklog.PROSE_DEP_RE`,
  `verify.LATER_STATES`. The functions they were built from (`rules.rule_re`, `tasklog.prose_dep_re`) stay.
- Deleted, with their tests pointed at what the code calls: `adr.FILE_RE`, `reviewpoints.ID_RE` and
  `config.RULE_ID_RE` (`tests/test_refs.py` asserts `refs.DEFAULT`'s `adr_file_re`, `review_point_re` and
  `rule_id_re`); `init.origin_host` (`tests/test_init.py`'s `OriginHost` calls `url_host(origin_url(...))`, as
  `origin_warning` does, and asserts `origin_url` is None with no origin); `verify.signed_passages`
  (`tests/test_verify_spec_text.py` reads `tasklog.signed_blocks`, dropping each block's file);
  `architecture_review.DISPOSITIONS` (`tests/test_architect_triage_schema.py` drops that assertion: the contract's
  enum is the one list, `validate_triage` checks against it; the `RULE_DISPOSITIONS` assertion stays).
- `_check_kind` drops `_spec_hint(need)` and the `if "rule_refs" in need` condition; the patched test goes.
- `dod/standing.yaml`: the kinds cite §20.3, the formal gate's note §15.4, the merge note §15.5; the header's second
  line and `project_params` go. The phases stay, as the operator chose.

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, `ccp/init.py` and all of `tests/`): it rules
on the grace of moved keys, not on these names, the kind check or the standing DoD; no clash. It shares files with
0372 (`ccp/architecture_review.py`), 0373 (`ccp/config.py`, `ccp/tasklog.py`) and 0374 (`ccp/config.py`), at other
lines and logic; no clash.

## Scope

- **In:** the files in `paths`.
- **Out:** the SPEC; `usage.BUILTIN_WINDOWS` (0371's); `tasklog.kind_forbids` and `kind_refs`; the standing DoD's
  phases.

## dod_checks

- id: `code-01`
  story: As a reader of ccp, no module-level name is left that nothing reads.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nwP 'MERGE_FIELDS|SKIP_REVIEW_FIELDS|DECISIONS|TASK_ID_RE|RULE_RE|resolve_argv|REFACTOR_REFS|PROSE_DEP_RE|LATER_STATES' -- ccp scripts plugin bin tests`.
    2. Run `git grep -nwP 'FILE_RE|RULE_ID_RE|ID_RE|origin_host|signed_passages|DISPOSITIONS' -- ccp/adr.py ccp/config.py ccp/reviewpoints.py ccp/init.py ccp/verify.py ccp/architecture_review.py tests`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0, 9 lines; step 2 exit 0, 15 lines.
- id: `code-02`
  story: As a maintainer, the kind check holds no branch only a patched constant reaches, and the modules whose tests were repointed pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF -e '_spec_hint(need)' -e 'if "rule_refs" in need' -- ccp/tasklog.py`.
    2. Run `git grep -n 'def test_a_kind_with_its_own_refs_naming_spec_refs_gets_the_hint' -- tests`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_task_placeholders tests.test_kinds tests.test_refs tests.test_init tests.test_verify_spec_text tests.test_architect_triage_schema`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1); step 3 exits 0.
  dry run (`ed0bc7e0`): step 1 exit 0, 2 lines; step 2 exit 0, 1 line; step 3 exit 0 (the modules pass at main; steps 1 and 2 decide the check).
- id: `doc-01`
  story: As a reader of the standing DoD, it cites the sections it means and holds no retired parameters.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE '26\.8|project_params|adapter|25\.3, §27\.1|SPEC §27\.1' -- dod/standing.yaml`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_formal_submit`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`ed0bc7e0`): step 1 exit 0, 6 lines; step 2 exit 0 (passes at main; step 1 decides the check).

## Implementation notes

- Deleted the nine unreferenced names and the six test-only ones as ruled; `rules.rule_re` and `tasklog.prose_dep_re`
  stay. `_check_kind` drops `_spec_hint(need)` and the `if "rule_refs" in need` condition (`_spec_hint` stays: the
  task-log refs check still calls it); the patched test is gone, with the `mock` import it alone used.
- Tests repointed as ruled: `tests/test_refs.py` reads `refs.DEFAULT`; `tests/test_init.py` calls
  `origin_url` and `url_host`; `tests/test_architect_triage_schema.py` drops the `DISPOSITIONS` assertion.
  `tests/test_verify_spec_text.py` reads `tasklog.signed_blocks` through a module-level helper `passages_of` (named so
  that `code-01`'s grep for `signed_passages` finds nothing), and no longer imports `verify`.
- `dod/standing.yaml`: kinds cite §20.3, the formal gate note §15.4, the merge note §15.5; the header's second line and
  `project_params` are gone.

## Verification notes
- 2026-12-03 — verifier, PR #455 head `bddafb0` (squash `a444848`): APPROVE. Passed: code-01, code-02, doc-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0375-unused-names-go-the-kind-check-drops-its-unreachable-branches-and-the-standing-dod-cites-the-right-sections.json.

