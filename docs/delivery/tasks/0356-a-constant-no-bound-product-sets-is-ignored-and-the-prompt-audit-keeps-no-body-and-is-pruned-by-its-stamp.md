---
task_id: 0356-a-constant-no-bound-product-sets-is-ignored-and-the-prompt-audit-keeps-no-body-and-is-pruned-by-its-stamp
title: A constant key's value applies only while a bound product sets it, with its signed §29.3 sentence; a constant marked ended is ignored with a warning naming the key, and prompts.keep_body and prompts.audit_keep_days are the first ended, their readers and the automatic prune gone; the on-demand prune ages audits by the stamp in their name through one tested function, the estimator leaves the argv redaction to the writer, and the audit tests are one module
status: done
kind: feature
depends_on: []
spec_refs: ["S23", "S29"]
review_refs: ["ar-20261125T202431Z-1a86#F04", "ar-20261130T163933Z-c749#F06", "ar-20261130T163933Z-c749#F09", "ar-20261130T163933Z-c749#F10"]
review_point: R40
shaping: waived — the operator's answer to a triage question sets the rule and the keys; it amends one migration bullet of an accepted decision and adds no design
paths: ["docs/spec/05-operations.md", "ccp/config.py", "ccp/upgrade.py", "ccp/promptaudit.py", "ccp/prompt.py", "ccp/architect.py", "ccp/estimator.py", "scripts/observability/team.py", "scripts/observability/write-prompt-audit.sh", "scripts/observability/prune-prompts.sh", "contracts/plane_config.schema.json", "contracts/prompt_audit.schema.json", "docs/design/observability.md", "docs/design/threat-model.md", "tests/test_promptaudit.py", "tests/test_prompt_audit.py", "tests/test_architect.py", "tests/test_team_hosting.py", "tests/test_short_plane_json.py", "tests/test_plane_json_constants.py", "tests/test_config_unknown_keys.py"]
clashes_with: ["0191-the-grace-release-ends", "0357-the-runner-scope-change-and-the-gate-ledger-s-decisions-move-into-ccp-tested-on-plain-values", "0358-ccp-prompt-render-fills-values-a-dry-run-runs-and-the-prompt-tests-build-on-its-values"]
sign_off: brief
adopt: "none"
created: 2026-11-30
updated: 2026-11-30
---

# Task: 0356-a-constant-no-bound-product-sets-is-ignored-and-the-prompt-audit-keeps-no-body-and-is-pruned-by-its-stamp

## Intent

A maintainer reading §29.3 learns that a key made a constant has an end: once no bound product sets it, the next
release ignores a value set later, with a warning naming the key. The plane has the mechanism to end a constant, and
the two prompt-audit keys are the first ended, so §23.8 and §23.9 hold as written: no audit keeps a prompt body and
`ccp prompt` prunes none. An operator pruning audits on demand gets them aged by the stamp in their names, as a copied
queue needs, and only audit files are touched. Every seat's audit is redacted by the one writer.

## Context (not checked)

Finding F04 of architect pass `ar-20261125T202431Z-1a86` (`docs/delivery/reviews/ar-20261125T202431Z-1a86.md`) and the
operator's answer to that triage's question 1, given on 2026-11-26 through the lead:

> Sign it (Recommended)

That is option (a): "Sign the sentence and apply E9; the next triage tasks the removal of the `keep_body` and
audit-prune readers (and of any other constant key no bound product sets), so §23.8 and §23.9 hold as written. This
amends ADR-0043 D9's 'a constant's non-default value keeps applying until the product deletes the key'." The sentence
the operator approved is this task's PROPOSED, verbatim; the lead records the brief sign-off with these words. Triage
`ar-20261130T163933Z-c749` applied E9's constant-key sentence and added a dated operator note to ADR-0043.

Also findings F06, F09 and F10 of architect pass `ar-20261130T163933Z-c749`
(`docs/delivery/reviews/ar-20261130T163933Z-c749.md`): two prune paths with different clocks, `keep_body` tested end
to end per seat in two audit modules, and the estimator redacting its own argv.

**Why only two keys are ended here.** The triage read every bound product's `plane.json` at its integration branch,
read-only, against `config.KEY_OUTCOMES` and `lib.binding_constants` (a scratch script; counts only):
- `python3 -B` over `KEY_OUTCOMES` entries of kind `constant` at `d4c05395`: 57 plane.json constants, of which 3 are
  set by a bound product (2 of them at a value other than the constant), neither of them a `prompts` key; those 3
  stay applying;
- `lib.binding_constants()` at `d4c05395`: 3 runner limits, set by no binding.
- A trial at `d4c05395` that ignored every other constant set to another value (a scratch clone, `constant_override`
  and `binding_findings` patched, `GATE_COLD=1 scripts/gate.sh`): 51 of the 243 modules that finished failed, with 170
  failing tests, before `tests.test_mutate` stalled on the mutate timeout its tests lower; tests set those keys as
  fixture knobs.

Ending the other keys is planned by block in `docs/ROADMAP.md`, each block's task turning its tests' knobs into
patches of the constant; this task builds the mechanism they use and ends the two keys the operator's answer names.

0191 (on hold; it ends ADR-0043's grace release, and its `paths` hold `ccp/config.py`, `ccp/prompt.py`, the schema and
all of `tests/`) rules on the moved and required keys, not on constants; its Context line "Not ended here, by the ADR:
a constant's non-default value keeps applying, with its warning, until the product deletes the key" is stale once
this lands, and 0191 is re-read before it is preferred. Whichever lands second rebases. 0357 also changes
`scripts/observability/team.py` (the scope change and the gate) and 0358 `ccp/prompt.py` (render's values). These are
file overlaps, not logic clashes: neither rules on what this task changes. Each is recorded in `clashes_with` only so
the two are not built at once on one code file. 0359 overlaps this task only in `tests/test_team_hosting.py`, recorded
as no clash.

Measured at `d4c05395`:

- `git grep -nE 'keep_body|keep-body|KEEP_BODY|audit_keep_days|prune_audits' -- ccp scripts ':!ccp/config.py'` at
  `d4c05395`: 21 lines, in `ccp/promptaudit.py` (`"def write"` adds `--keep-body` when `cfg.prompts["keep_body"]`
  is set), `ccp/prompt.py` (`"def prune_audits"` and its call in `ccp prompt`, and the module docstring),
  `scripts/observability/team.py` (`"def product_config"`, read only for the audit), `write-prompt-audit.sh`
  (`--keep-body`, `KEEP_BODY`, the body and the conditional argv redaction) and `prune-prompts.sh` (its comments).
- `git grep -n 'prompts.keep_body must\|audit_keep_days must' -- ccp/config.py` at `d4c05395`: 2 lines, the two
  knobs' checks.
- `git grep -nF 'argv.index("-p")' -- ccp/estimator.py` at `d4c05395`: 1 line, the estimator splicing the redaction
  into its argv before the writer; `ccp/architect.py` passes its argv whole.
- `git grep -n 'st_mtime' -- scripts/observability/prune-prompts.sh` at `d4c05395`: 2 lines (age and keep-last), over
  every `*.json` under `prompts/`, the rendered prompts and env files included.
- Tests: `grep -c "    def test_" tests/test_prompt_audit.py tests/test_promptaudit.py` at `d4c05395`: 13 and 4;
  the `keep_body` cases are `tests.test_promptaudit.Write.test_the_body_is_kept_only_under_the_products_setting`,
  `tests.test_prompt_audit` `test_opting_in_keeps_the_text_and_old_audits_are_pruned`, `test_the_knobs_are_checked`,
  `Pruning`, `test_keep_body_keeps_the_text_and_the_argv` and `test_the_estimator_audit_follows_keep_body`,
  the second half of `tests.test_architect`'s `test_the_audit_keeps_the_prompt_text_only_when_the_product_opts_in`,
  and `tests.test_team_hosting`'s `test_the_lead_audits_follow_keep_body` and the case that imports `team.py` by path
  to read `product_config`.
- `git grep -n 'still applies' -- docs/spec` at `d4c05395`: 1 line, the §29.3 sentence below; no SPEC text names
  `keep_body` or `audit_keep_days`.

**Ruled.**

- `config.Outcome` gains `ended: bool = False`. `constant_override` given an ended key set to a value other than the
  constant uses the constant and warns once:
  `<where>: <key> is a constant in code (<shown>); the value <given!r> set here is ignored: delete the key (SPEC §29.3)`.
  A value equal to the constant warns as now. `_apply_outcomes`' finding keeps `differs`; `upgrade.key_change` says for
  an ended key `delete \`<key>\`: it is a constant, <shown>, and yours (<set!r>) is ignored`. An ended key's schema
  description ends "A value set here other than the constant is ignored, with a warning naming the key." A key not
  ended behaves as today.
- Ended here: `prompts.keep_body` and `prompts.audit_keep_days`. Their `PROMPTS_DEFAULTS` entries stay (they are the
  constants); their readers go: the `--keep-body` branch and the `cfg` parameter of `promptaudit.write` (every caller
  drops the argument), `team.py`'s `product_config` (it has no other caller), `prompt.py`'s `prune_audits` and its call,
  the two knob checks in `ccp/config.py`, and `write-prompt-audit.sh`'s `--keep-body` (an unknown option now, exit 2)
  and `KEEP_BODY`: the writer always replaces an argv entry that is the prompt with `<prompt>` and never writes
  `prompt_body`. `contracts/prompt_audit.schema.json` keeps `prompt_body` optional (older audits hold it, and
  `ccp/health.py` reads its length) and describes it as never written.
- The estimator passes its argv whole, as the architect does; the writer redacts it (F10).
- F06: `ccp/promptaudit.py` gains `prune_candidates(paths, older_than_days, keep_last, now)`: on plain values (paths and
  a clock, no file access), it returns the audits to remove, reading only names the audit stamp pattern matches
  (`prompt.py`'s `AUDIT_RE` moves here) and taking each one's age and order from that stamp: older than the cutoff, or
  past the newest `keep_last` in its task directory. `prune-prompts.sh` lists the files and calls it; its options, its
  dry-run default and its `PRUNE_PROMPTS=1` plus `--apply` guard stay, and its comments stop naming
  `audit_keep_days`.
- F09: `tests/test_prompt_audit.py`'s remaining tests move into `tests/test_promptaudit.py`, one module for the
  concept; the `keep_body` and prune cases listed above go, `test_without_keep_body_the_argv_prompt_is_replaced` stays
  as the writer's redaction test. New tests: `tests.test_promptaudit.Prune.test_candidates_are_aged_by_the_stamp_and_only_audits_count`
  (plain values) and `tests.test_promptaudit.Prune.test_the_script_lists_the_candidates_and_deletes_only_with_both_guards`
  (the script, once); `tests.test_short_plane_json.Constants.test_an_ended_constant_set_to_another_value_is_ignored_with_a_warning_naming_it`
  and `tests.test_short_plane_json.UpgradeStatus.test_an_ended_constant_s_change_says_the_value_is_ignored` (each with
  a test constant marked ended, as `TEST_CONSTANT` is patched in).
- `docs/design/observability.md` and `docs/design/threat-model.md` stop describing a kept body or an automatic prune.

Ruling 0356-a-constant-no-bound-product-sets-is-ignored-and-the-prompt-audit-keeps-no-body-and-is-pruned-by-its-stamp-r1
(the lead, 2026-11-30), as the runner passed it:

> - Drop `adr_refs: ["0043 D9"]` from the task file on its branch, as 0337 and 0338 did. D9 stays not_built until 0191,
>   and adr.strict refuses a head that cites it. The ADR-0043 notes line already records the amendment, and spec_refs
>   S23 and S29 carry the task. Do NOT run `ccp adr decide`.
> - contracts/plane_config.schema.json: since the readers of audit_keep_days go in this task, the schema's typing of it
>   goes in this task too, as part of its intent (and prompts.keep_body likewise). If a check or the task's paths
>   refuse it, stop and report instead of working around it.
> - 0191's stale Context line is a follow-up for the lead: leave it.
> - The reviewer's three NITs (blank line in tests/test_promptaudit.py; docstring of tests/test_short_plane_json.py;
>   the ended-key list pinned in two tests) may be fixed in the same round if cheap.

## Scope

- **In:** `ccp/config.py`; `ccp/upgrade.py`; `ccp/promptaudit.py`; `ccp/prompt.py`; `ccp/architect.py`;
  `ccp/estimator.py`; `scripts/observability/team.py`; `scripts/observability/write-prompt-audit.sh`;
  `scripts/observability/prune-prompts.sh`; `contracts/plane_config.schema.json`; `contracts/prompt_audit.schema.json`;
  `docs/design/observability.md`; `docs/design/threat-model.md`; `tests/test_promptaudit.py`;
  `tests/test_prompt_audit.py` (removed); `tests/test_architect.py`; `tests/test_team_hosting.py`;
  `tests/test_short_plane_json.py`; `tests/test_plane_json_constants.py`; `tests/test_config_unknown_keys.py`; the
  SPEC, signed:

  CURRENT (`docs/spec/05-operations.md` at `d4c05395`), §29.3:
  > A key that becomes a constant in code is never dropped silently: a value other than the constant still applies, with a warning, until the product deletes the key or the plane takes a proposal to keep it.

  PROPOSED:
  > A key that becomes a constant in code is never dropped silently: a value other than the constant still applies,
  > with a warning, until no bound product sets the key or the plane takes a proposal to keep it; the release after
  > that removes its readers, and a value set later is ignored with a warning naming the key.

  Retired: "until the product deletes the key". The rest of §29.3, 0352's fix-up sentence included, is unchanged.
- **Out:** ending any other constant key or a binding's runner limits (planned by block in `docs/ROADMAP.md`);
  `docs/ENGINEERING.md` and `docs/adr/0043-opinionated-defaults-short-configuration.md` (triage
  `ar-20261130T163933Z-c749` wrote them); `ccp/health.py`'s reading of an older audit's body length.

## dod_checks

- id: `spec-01`
  story: As the operator, §29.3 says what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0356`.
  expect: exit 0, the PROPOSED passage found.
  dry run (`d4c05395`): exit 1, the PROPOSED passage not found.
- id: `code-01`
  story: As an operator, an ended constant set in plane.json is ignored with a warning naming it, and upgrade status says so.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_short_plane_json.Constants.test_an_ended_constant_set_to_another_value_is_ignored_with_a_warning_naming_it tests.test_short_plane_json.UpgradeStatus.test_an_ended_constant_s_change_says_the_value_is_ignored tests.test_short_plane_json tests.test_plane_json_constants tests.test_plane_config_defaults tests.test_config_unknown_keys`.
  expect: exit 0.
  dry run (`d4c05395`): exit 1 (`AttributeError: type object 'Constants' has no attribute 'test_an_ended_constant_set_to_another_value_is_ignored_with_a_warning_naming_it'`).
- id: `code-02`
  story: As a maintainer, nothing reads keep_body or audit_keep_days and nothing prunes audits automatically.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'keep_body|keep-body|KEEP_BODY|audit_keep_days|prune_audits' -- ccp scripts ':!ccp/config.py'`.
    2. Run `git grep -n 'prompts.keep_body must\|audit_keep_days must' -- ccp/config.py`.
  expect: step 1 and step 2 each print nothing (git grep's exit 1).
  dry run (`d4c05395`): step 1 printed 21 lines; step 2 printed 2 lines.
- id: `code-03`
  story: As an operator pruning audits on demand, only audits go, aged by the stamp in their name.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_promptaudit.Prune.test_candidates_are_aged_by_the_stamp_and_only_audits_count tests.test_promptaudit.Prune.test_the_script_lists_the_candidates_and_deletes_only_with_both_guards`.
    2. Run `git grep -n 'st_mtime' -- scripts/observability/prune-prompts.sh`.
  expect: step 1 exits 0; step 2 prints nothing (git grep's exit 1).
  dry run (`d4c05395`): step 1 exit 1 (`AttributeError: module 'tests.test_promptaudit' has no attribute 'Prune'`); step 2 printed 2 lines.
- id: `test-01`
  story: As a maintainer, the audit is tested in one module, every seat's audit is redacted by the writer, and the seats' tests pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git ls-files tests/test_prompt_audit.py`.
    2. Run `git grep -nF 'argv.index("-p")' -- ccp/estimator.py`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_promptaudit tests.test_architect tests.test_estimator tests.test_team_hosting tests.test_health`.
  expect: step 1 and step 2 each print nothing (step 2: git grep's exit 1); step 3 exits 0.
  dry run (`d4c05395`): step 1 printed `tests/test_prompt_audit.py`; step 2 printed 1 line; step 3 exit 0.

## Implementation notes

- `config.Outcome.ended` and the ended branch of `constant_override` as ruled; `_apply_outcomes` and `key_outcomes_set`
  needed no change (an ended key set to another value still has `differs`). `prompts.keep_body` and
  `prompts.audit_keep_days` are marked ended after the `KEY_OUTCOMES` build, with a comment naming §29.3.
- Both knob checks left `ccp/config.py` with the readers: a value set for either key is no longer validated (it is
  ignored whatever it is), which the task's Ruled list implies.
- `promptaudit.write` lost `cfg`; `promptaudit.prune_candidates` and `stamp` (with `AUDIT_RE` moved here) are on plain
  values. A candidate list is deduplicated, ordered by path for the age selector and newest first within each task
  directory for `keep_last`; the task directory is the file's parent. `prune-prompts.sh` lists the files, calls it with
  the clock and keeps its options, dry-run default and both delete guards; it now puts the plane's root on `PYTHONPATH`
  as the writer does.
- `write-prompt-audit.sh` rejects `--keep-body` as an unknown argument (exit 2), always redacts an argv entry that is the
  prompt and never writes `prompt_body`; its `die("prompt_body is empty")` messages are unchanged.
- The audit tests are one module, `tests/test_promptaudit.py`; `tests/test_prompt_audit.py` is removed. The seat audit
  cases that read `prompt_body` (architect, team host) went with `keep_body`; the architect keeps its hash-and-argv
  test, the team host's spawn test asserts no body. `TestKeepBodyImport` went with `product_config`.
- `tests/test_config_unknown_keys.py` and `tests/test_plane_json_constants.py` needed no change for the registry
  (`prompts.keep_body: False` there equals the constant); the latter gained a check that an ended key's schema
  description says the value is ignored and no other constant's says so.
- The E4 long-literal assert count (`architect.checks` E4, max 447) is a ratchet the new tests first passed at 452; the
  new asserts use short literals.
- `ccp adr decide 43 D9 built` is not run: D9 (a short configuration) is not built by this task alone (the other
  constants are ended by block, and 0191 ends the grace release), so ADR-0043 stays `D9 not_built`.
- Ruling r1 (lead, 2026-11-30): the `adr_refs: ["0043 D9"]` field is removed from the front matter (`spec_refs` S23
  and S29 carry the task), because adr.strict refuses a head citing D9, which stays `not_built` until 0191; `ccp adr
  decide` is not run. The schema typing of the two ended keys goes: `prompts.keep_body` and `prompts.audit_keep_days`
  keep `default`, `deprecated` and their description in `contracts/plane_config.schema.json` and lose `type` and
  `minimum`, since nothing reads or checks a value set for them (the narrowest reading of "the schema's typing");
  `tests.test_plane_json_constants.TheConstants.test_an_ended_constants_schema_types_no_value` holds it. The reviewer's
  three NITs are fixed: a blank line dropped in `tests/test_promptaudit.py`, the `tests/test_short_plane_json.py`
  docstring names the ended constant, and the exact ended-key list is asserted only in `tests/test_plane_json_constants.py`.

## Verification notes
- 2026-11-30 — verifier, PR #437 head `3dc9ea9` (squash `e32e5e1`): APPROVE. Passed: spec-01, code-01, code-02, code-03, test-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0356-a-constant-no-bound-product-sets-is-ignored-and-the-prompt-audit-keeps-no-body-and-is-pruned-by-its-stamp.json.

