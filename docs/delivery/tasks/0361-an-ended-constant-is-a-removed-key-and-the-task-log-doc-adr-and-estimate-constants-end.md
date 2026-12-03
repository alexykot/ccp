---
task_id: 0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end
title: An ended constant is a removed key that names its constant, so the ended flag and its branches go and the two prompt keys are plain removed keys; the task-log, package-doc, ADR, review-point, estimate and workers constants no bound product sets end, with their load checks, the branches only another value reached, their tests' knobs and their signed §5.7 and §21.3 sentences; the audit's no-body assert stays in the writer and one wiring test, and the package docs name the prune's decision
status: done
kind: feature
depends_on: []
spec_refs: ["S5", "S21", "S29"]
review_refs: ["ar-20261201T043621Z-0ea1#F02", "ar-20261201T043621Z-0ea1#F10", "ar-20261201T043621Z-0ea1#F11"]
review_point: R41
paths: ["ccp/config.py", "ccp/upgrade.py", "ccp/cli.py", "ccp/init.py", "ccp/tasklog.py", "ccp/pkgdocs.py", "contracts/plane_config.schema.json", "docs/spec/01-model.md", "docs/spec/03-quality.md", "ccp/CLAUDE.md", "scripts/observability/CLAUDE.md", "tests/test_plane_json_constants.py", "tests/test_short_plane_json.py", "tests/test_plane_config_defaults.py", "tests/test_config_unknown_keys.py", "tests/test_adr.py", "tests/test_allowance_windows.py", "tests/test_binding_reader.py", "tests/test_calibrate.py", "tests/test_delivery_ids.py", "tests/test_doc_rules.py", "tests/test_estimate.py", "tests/test_models_block.py", "tests/test_pkgdocs_config.py", "tests/test_plugin.py", "tests/test_prompt_model.py", "tests/test_prompt_review_refs.py", "tests/test_review_points.py", "tests/test_spec_maintainer_task_ids.py", "tests/test_task_format.py", "tests/test_task_placeholders.py", "tests/test_tasklog.py", "tests/test_promptaudit.py", "tests/test_architect.py", "tests/test_team_hosting.py", "ccp/estimate.py", "ccp/calibrate.py", "docs/design/plugin.md", "docs/design/allowance.md", "plugin/skills/writing-tasks/SKILL.md"]
clashes_with: ["0191-the-grace-release-ends", "0362-the-suite-gate-health-and-timeout-constants-end", "0363-the-allowance-parallel-and-usage-advice-constants-end", "0364-the-architect-board-and-runner-constants-end-and-a-runner-rotates-by-task-count-alone"]
sign_off: brief
adopt: "none"
created: 2026-12-01
updated: 2026-12-03
---

# Task: 0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end

## Intent

A product that sets a plane.json key the plane made a constant, once no bound product sets it, gets one outcome:
the key is removed, ignored with a warning that names the constant, and `ccp upgrade status` asks it to delete the
key, as for every other removed key. The plane carries one way to end a key, not two. After this task the task-log,
package-doc, ADR, review-point, estimate and workers constants are ended that way, their tests hold the constants
rather than setting them as knobs, and the SPEC no longer describes a product that still sets `task_log.index` or
`package_docs.doc_name`. A maintainer reading the package docs learns where the on-demand prune's decision lives.

## Context (not checked)

The operator's answer of 2026-11-30 to the deviation recorded at triage `ar-20261130T163933Z-c749` (that record holds
it under its questions):

> Do them all soon

Triage `ar-20261201T043621Z-0ea1` ends every remaining constant key no bound product sets, in four tasks by block:
this one (it also changes the mechanism, F02), 0362 (suite, gate, health and the command timeouts), 0363 (the
allowance, parallel and usage-advice keys) and 0364 (architect, board and the binding's runner limits). 0362, 0363
and 0364 depend on this task, because they use the mechanism it rules; they share `ccp/config.py`, the schema and
`tests/test_plane_json_constants.py` with it and with each other, so all four are in `clashes_with` and run one at a
time.

Findings of architect pass `ar-20261201T043621Z-0ea1` (`docs/delivery/reviews/ar-20261201T043621Z-0ea1.md`): F02 (an
`ended` constant is the `removed` outcome under a second name), F10 (the no-body assert repeated per seat, and a
ToolkitFixture twin of a config test) and F11 (the package docs do not name the prune's decision). The lead's item
from 0356: the ended keys' schema test hardens to `set(prop) <= {"default", "deprecated", "description"}`.

**Which keys a bound product sets.** A read-only scan of every bound product's `docs/delivery/plane.json` at its
integration branch against `config.KEY_OUTCOMES`, at `3b571a5f` (a scratch script; counts only): 57 constants, 2 of
them ended (`prompts.keep_body`, `prompts.audit_keep_days`); 3 set by a bound product (`worktrees.dir`,
`task_log.required`, `task_log.refs_any`), which keep applying and are not ended here; the other 52 set by none. No
binding sets a runner limit (`lib.binding_constants`, 3 keys). This task ends 19 of the 52: `task_log`'s `dir`,
`sections`, `kinds`, `reviews_dir`, `max_checks`, `soft_words` and `index`; `package_docs`' `doc_name`, `size_ratio`,
`banned_headings`, `path_ref_suffixes` and `no_delivery_ids`; `adr`'s `statuses` and `transitions`;
`review_points.file`; `estimate`'s `k`, `path_suffixes` and `calibration`; and `workers.small_estimate_minutes`.
The implementer re-reads the bindings and product files the same way at its base and stops with a scope question
if a key here is now set by a bound product.

**The tests that set these keys as knobs.** A trial at `3b571a5f` (a scratch clone, `constant_override` patched to
ignore a value other than the constant for every constant but the three kept ones and to log each key a test set,
`GATE_COLD=1 scripts/gate.sh`): 149 failing tests in 46 modules over all four tasks. For this task's keys, the
failing tests per module are: `tests.test_plane_config_defaults` 6, `tests.test_task_format` 4,
`tests.test_delivery_ids` 3, `tests.test_adr` 2, `tests.test_calibrate` 2, `tests.test_plugin` 2,
`tests.test_prompt_model` 2, and 1 each in `tests.test_binding_reader`, `tests.test_doc_rules`,
`tests.test_estimate`, `tests.test_models_block`, `tests.test_pkgdocs_config`, `tests.test_prompt_review_refs`,
`tests.test_review_points`, `tests.test_spec_maintainer_task_ids` and `tests.test_task_placeholders`;
`tests.test_tasklog` and `tests.test_allowance_windows` set a key of this task too (`soft_words`, `path_suffixes`),
and `tests.test_config_unknown_keys` and `tests.test_plane_json_constants` set keys of all four tasks.

Measured at `3b571a5f`:
- `git grep -nP '(?<!self)\.ended\b(?!\()|ended: bool|ended=True' -- ccp tests scripts` at `3b571a5f`: 8 lines (the field, the
  loop marking the two prompt keys, the branches in `constant_override` and `upgrade.key_change`, and five in
  `tests/test_plane_json_constants.py` and `tests/test_short_plane_json.py`). The `(?<!self)` and `(?!\()` leave out
  the suite fixtures' `self.ended` helper, which is not this flag.
- the load checks of this task's keys: `git grep -nE '(task_log\.(dir|sections|kinds|reviews_dir|max_checks|soft_words|index)|package_docs\.(doc_name|size_ratio|banned_headings|path_ref_suffixes|no_delivery_ids)|adr\.(statuses|transitions)|review_points\.file|estimate\.(k|path_suffixes|calibration)|workers\.small_estimate_minutes)[.a-z_]* must' -- ccp/config.py`
  at `3b571a5f`: 16 lines; `adr.transitions names a status that is not in adr.statuses` is a seventeenth.
- the branches only a value other than the constant reaches: `git grep -n 'get("index", True)' -- ccp` at
  `3b571a5f`: 6 lines in `ccp/cli.py`, `ccp/config.py`, `ccp/init.py` and `ccp/tasklog.py` (the index-off
  branches and the load check).
- `git grep -n 'assertNotIn("prompt_body"' -- tests` at `3b571a5f`: 8 lines, in `tests/test_architect.py`,
  `tests/test_promptaudit.py` (6) and `tests/test_team_hosting.py`.
- `git grep -n prune_candidates -- ccp/CLAUDE.md scripts/observability/CLAUDE.md` at `3b571a5f`: no output.
- `tests/test_short_plane_json.py`'s `test_a_removed_or_merged_key_has_no_default_and_a_constant_is_its_default`
  asserts that a removed key is not in its block's defaults dict; it changes as ruled below.

**Ruled.**
- An ended constant is a `REMOVED` outcome. `ccp/config.py` gains `_ENDED_KEYS`, in the shape of `_CONSTANT_KEYS`
  (`(block, defaults, keys)`), and each of its keys gets `Outcome(REMOVED, why=f"a constant in code, {value!r}")`,
  the value read from its block's defaults dict. The key leaves `_CONSTANT_KEYS` and keeps its value in its block's
  defaults dict, the constant its readers go on reading from the loaded block: the loader already drops a removed
  key's value, so the block always holds the constant. A public `ENDED`, the frozenset of `_ENDED_KEYS`' dotted
  keys, is what the tests read. The load warning is the removed key's (`<where> is removed and ignored: a constant
  in code, 6; delete it (SPEC §29.3)`), and `upgrade.key_change` asks `delete \`<key>\`: it is removed (a constant
  in code, 6)`, with no branch of its own.
- `Outcome.ended`, the `elif out.ended` branch of `constant_override`, the `ended` branch of `upgrade.key_change` and
  the loop that marks the two prompt keys go. `prompts.keep_body` and `prompts.audit_keep_days` become
  `Outcome(REMOVED, why=...)` entries (`why`: "no prompt audit keeps the prompt text (§23.8)" and "`ccp prompt`
  prunes no audit (§23.9)"), leave `PROMPTS_DEFAULTS` and `_CONSTANT_KEYS` (nothing reads them) and lose their
  schema `default`. The same holds for any key a later task ends whose last reader goes with its dead branches: it
  is a plain `REMOVED` entry with its own `why`, outside its block's dict and outside `config.ENDED`.
- An ended key's schema property holds only `default` (its constant, where the block's dict keeps one),
  `deprecated: true` and a description that starts `Removed (SPEC §29.3)` and names the constant; `type`, `enum`,
  `minimum`, `items` and the like go. The old "Constant, …" and "still applies" text goes from these keys.
- Each load check of a key ended here goes (it can no longer see a product's value), and so does each branch only a
  value other than the constant reached: the index-off branches above, and any the implementer finds, each
  named in its report. Readers of the constant through the loaded block stay as they are.
- `test_a_removed_or_merged_key_has_no_default_and_a_constant_is_its_default` keeps its rule for a removed or merged
  key not in `config.ENDED`, and holds an ended key to its constant in the block.
- Tests: a test that set an ended key as a knob to reach a branch patches the block's defaults dict in process
  (`mock.patch.dict`) when the branch is still reachable with the constant, or goes with the branch; a test that
  only proved a value set for the key applied, or was refused at load, goes. New tests:
  `tests.test_plane_json_constants.EndedKeys.test_each_ended_key_is_removed_naming_its_constant_and_keeps_it_in_its_block`
  (every key of `config.ENDED` and the two prompt keys is `REMOVED`, none is in `_CONSTANT_KEYS`);
  `tests.test_plane_json_constants.EndedKeys.test_an_ended_keys_schema_holds_only_default_deprecated_and_description`
  (the hardened test: `set(prop) <= {"default", "deprecated", "description"}` for each key of `config.ENDED` and of
  the test module's own tuple of ended keys no code reads, the two prompt keys here, replacing `test_an_ended_constants_schema_description_says_the_value_is_ignored` and
  `test_an_ended_constants_schema_types_no_value`);
  `tests.test_short_plane_json.Removed.test_an_ended_key_set_in_plane_json_is_ignored_with_a_warning_naming_the_constant`
  (a plane.json setting `task_log.max_checks` to 3 loads with the block's 6 and one warning naming the key and 6),
  replacing `Constants.test_an_ended_constant_set_to_another_value_is_ignored_with_a_warning_naming_it` and its
  patched test constant; and `tests.test_short_plane_json.UpgradeStatus.test_an_ended_key_is_asked_to_be_deleted_as_removed`,
  replacing `test_an_ended_constant_s_change_says_the_value_is_ignored`.
- The branches only another value of this task's keys reached include `estimate.suffixes`' read of
  `estimate.path_suffixes` in `ccp/estimate.py` and `calibrate.settings`' read of `estimate.calibration` in
  `ccp/calibrate.py` (its `k` branch: the constant's `k` is null); each reads the constant, or goes with its branch, and
  `tests/test_estimate.py` and `tests/test_calibrate.py` stop setting them as knobs.
- The docs that name an ended key as a setting say what the plane does: `docs/design/plugin.md`'s two
  `task_log.index: false` passages go (every product keeps the index); `docs/design/allowance.md` names the built-in
  path suffixes, the class size and the calibration figures as the plane's, not `estimate.path_suffixes`,
  `plane.json estimate.k` and `estimate.calibration.*`; `plugin/skills/writing-tasks/SKILL.md` says the plane's kind
  table says which refs a kind cites, not `task_log.kinds`.
- F10: `tests.test_promptaudit.PromptAudit.test_the_ended_keys_a_product_still_sets_keep_no_text_and_prune_no_audit`
  goes (the loader test above holds a removed key). The no-body assert stays in `Write`, in `Writer`'s
  `test_the_argv_prompt_is_replaced_and_no_text_is_kept` and in `PromptAudit.test_an_audit_has_the_hash_and_no_text`
  (the `ccp prompt` wiring test), and goes from `tests/test_architect.py`'s audit test, `tests/test_team_hosting.py`'s
  spawn test and `EstimatorAudit`; the schema's `required` assert at its own line is a different property and stays.
- F11: `ccp/CLAUDE.md`'s `promptaudit.py` entry adds that it decides the audits an on-demand prune removes
  (`prune_candidates`); `scripts/observability/CLAUDE.md` names `ccp/promptaudit.py`'s `prune_candidates` as
  `prune-prompts.sh`'s decision.

**How this fits with 0191** (on hold; it ends ADR-0043's grace release, and its `paths` hold `ccp/config.py`,
`ccp/upgrade.py`, the schema and all of `tests/`). It rules on the moved and required keys, not on constants. Its
Context line on constants was amended at this triage to say that §29.3 ends them (0356, 0361 to 0364). The two
touch the same loader, so they are recorded as a clash; whichever lands second rebases.

## Scope

- **In:** `ccp/config.py`; `ccp/upgrade.py`; `ccp/cli.py`, `ccp/init.py`, `ccp/tasklog.py` (the index-off branches
  only); `ccp/pkgdocs.py` (a branch only another `doc_name` reached, if any); `ccp/estimate.py`, `ccp/calibrate.py`
  (the estimate keys' branches); `docs/design/plugin.md`, `docs/design/allowance.md` and
  `plugin/skills/writing-tasks/SKILL.md` (the ended keys named as settings); `contracts/plane_config.schema.json`;
  `ccp/CLAUDE.md`; `scripts/observability/CLAUDE.md`; the test modules in `paths`; the SPEC, signed:

  CURRENT (`docs/spec/01-model.md` at `3b571a5f`), §5.7:
  > - Every product keeps one. A product that still sets `task_log.index: false` (§29.3) keeps none: `ccp tasks check` does not require it, no command writes one, and the plane's readers use the task files.

  PROPOSED:
  > - Every product keeps one; a `task_log.index` a product sets is a removed key, ignored with a warning (§29.3).

  CURRENT (`docs/spec/03-quality.md` at `3b571a5f`), §21.3:
  > | Package doc | `CLAUDE.md` in a source directory (`claude_md_dirs`, or every source directory in a product that still sets `doc_name: CLAUDE.md`, §29.3) | automatically, when a session reads a file under that directory |
  > | On-demand package doc | `.claude.md` in a source directory (or the `doc_name` a product still sets, §29.3) | when a session reads it |

  PROPOSED:
  > | Package doc | `CLAUDE.md` in a source directory `claude_md_dirs` names | automatically, when a session reads a file under that directory |
  > | On-demand package doc | `.claude.md` in a source directory | when a session reads it |

  CURRENT (`docs/spec/03-quality.md` at `3b571a5f`), §21.3:
  > Every directory below the root that holds source (not exempt) carries a package doc (`.claude.md`, or the `doc_name` a product still sets, or `CLAUDE.md` for `claude_md_dirs`), and the language pack's files carry module docstrings (§21.4).

  PROPOSED:
  > Every directory below the root that holds source (not exempt) carries a package doc (`.claude.md`, or `CLAUDE.md`
  > for `claude_md_dirs`), and the language pack's files carry module docstrings (§21.4).

  Retired: §5.7's "A product that still sets `task_log.index: false` … keeps none" and §21.3's three mentions of a
  `doc_name` a product still sets. §29.3 and §5.6 (which already calls these fixed) are unchanged.
- **Out:** the three keys a bound product sets; the keys of 0362, 0363 and 0364; `docs/ROADMAP.md` and
  `docs/ENGINEERING.md` (triage `ar-20261201T043621Z-0ea1` wrote them); `docs/delivery/tasks/0191-the-grace-release-ends.md`
  (the triage amended its Context).

## dod_checks

- id: `spec-01`
  story: As the operator, §5.7 and §21.3 say what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0361`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`3b571a5f`): exit 1, none of the 3 PROPOSED passages found (no SPEC hunk at this commit).
- id: `code-01`
  story: As an operator, an ended key set in plane.json is ignored with the removed key's warning naming its constant, upgrade status asks me to delete it, and the tests that used the keys as knobs pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plane_json_constants.EndedKeys.test_each_ended_key_is_removed_naming_its_constant_and_keeps_it_in_its_block tests.test_plane_json_constants.EndedKeys.test_an_ended_keys_schema_holds_only_default_deprecated_and_description tests.test_short_plane_json.Removed.test_an_ended_key_set_in_plane_json_is_ignored_with_a_warning_naming_the_constant tests.test_short_plane_json.UpgradeStatus.test_an_ended_key_is_asked_to_be_deleted_as_removed tests.test_plane_json_constants tests.test_short_plane_json tests.test_plane_config_defaults tests.test_config_unknown_keys tests.test_adr tests.test_allowance_windows tests.test_binding_reader tests.test_calibrate tests.test_delivery_ids tests.test_doc_rules tests.test_estimate tests.test_models_block tests.test_pkgdocs_config tests.test_plugin tests.test_prompt_model tests.test_prompt_review_refs tests.test_review_points tests.test_spec_maintainer_task_ids tests.test_task_format tests.test_task_placeholders tests.test_tasklog`.
  expect: exit 0.
  dry run (`3b571a5f`): exit 1, 506 tests, 4 errors: the 4 named new tests do not exist; every other test in the named modules passed.
- id: `code-02`
  story: As a maintainer, there is one way to end a key: no ended flag or branch is left.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nP '(?<!self)\.ended\b(?!\()|ended: bool|ended=True' -- ccp tests scripts`.
  expect: no output (git grep's exit 1).
  dry run (`3b571a5f`): exit 0, 8 lines (the flag, its marking loop, its two branches, four test lines).
- id: `code-03`
  story: As a maintainer, no load check is left for a value the loader drops.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE '(task_log\.(dir|sections|kinds|reviews_dir|max_checks|soft_words|index)|package_docs\.(doc_name|size_ratio|banned_headings|path_ref_suffixes|no_delivery_ids)|adr\.(statuses|transitions)|review_points\.file|estimate\.(k|path_suffixes|calibration)|workers\.small_estimate_minutes)[.a-z_]* must' -- ccp/config.py`.
    2. Run `git grep -n 'get("index", True)' -- ccp`.
  expect: step 1 and step 2 each print nothing (git grep's exit 1).
  dry run (`3b571a5f`): step 1 exit 0, 16 lines; step 2 exit 0, 6 lines.
- id: `test-01`
  story: As a maintainer, the no-body property is asserted by the writer's tests and one wiring test, not per seat.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -n 'assertNotIn("prompt_body"' -- tests/test_architect.py tests/test_team_hosting.py`.
    2. Run `git grep -n test_the_ended_keys_a_product_still_sets_keep_no_text_and_prune_no_audit -- tests`.
  expect: step 1 and step 2 each print nothing (git grep's exit 1).
  dry run (`3b571a5f`): step 1 exit 0, 2 lines (`tests/test_architect.py`, `tests/test_team_hosting.py`); step 2 exit 0, 1 line.
- id: `doc-01`
  story: As a maintainer, both package docs name where the on-demand prune's decision lives.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -c prune_candidates -- ccp/CLAUDE.md scripts/observability/CLAUDE.md`.
  expect: two lines, one per file, each count at least 1.
  dry run (`3b571a5f`): exit 1, no output.

## Implementation notes

- **Mechanism.** `ccp/config.py`: `Outcome.ended`, the `elif out.ended` branch of `constant_override`, the marking loop and
  `upgrade.key_change`'s `ended` branch are gone. `_ENDED_KEYS` (block, defaults dict, keys) holds the 19 keys; each is
  `Outcome(REMOVED, why=f"a constant in code, {value!r}")` with its value read from its block's dict, and `ENDED` is the
  frozenset of their dotted keys. `prompts.keep_body` and `prompts.audit_keep_days` are plain `REMOVED` entries with their
  own `why`, left `PROMPTS_DEFAULTS`; `_known(PROMPTS_DEFAULTS, old="prompts")` lists them so they are not reported unknown.
- **Branches only another value reached, removed** (each besides the load checks and the index-off branches the task names):
  `tasklog.check`'s `if soft_re` and its empty-`soft_words` arm; `pkgdocs.core_check`'s `if banned` and its empty
  `banned_headings` arm; `pkgdocs.ids_check`'s `no_delivery_ids` early return; `config._task_log` (the per-kind merge of a
  product's `kinds`, now `_merge` inline); `config.KIND_KEYS`; the nested shapes of `task_log.kinds` and
  `estimate.calibration` in `_BLOCK_KEYS` (an ended key's value is dropped, so nothing inside it is read by key);
  `config._ignored_keys` no longer reads a product's `review_points.file` (its `raw` parameter went);
  `estimate.suffixes` and `cited`'s `cfg` parameter (the constant is null: always `EXTS`); `calibrate.settings`' `k` and
  `fit_metric`'s fixed-`k` branch with its "set in plane.json" note (the constant's `k` is null). Readers of a constant
  through the loaded block (`cfg.task_log["sections"]`, `cfg.estimate["k"]`, `models`' `small_estimate_minutes`, ...) are as
  they were.
- **Schema.** Each ended key keeps `default` (its constant; not the two prompt keys), `deprecated: true` and a description
  `Removed (SPEC §29.3): ignored, with a warning. A constant in code, ...`; `type`, `enum`, `minimum`, `items`,
  `properties` went.
- **Bound products.** Re-read at the base: each bound product's integration-branch plane.json sets none of the 19 keys.
- **Tests.** A test that set an ended key as a knob patches the block's defaults dict (`mock.patch.dict`:
  `test_task_format`, `test_task_placeholders`, `test_prompt_review_refs`, `test_review_points`, `test_calibrate`), or
  uses the constant (`test_models_block`, `test_prompt_model`, `test_doc_rules`, `test_spec_maintainer_task_ids`,
  `test_binding_reader`, `test_estimate`, `test_allowance_windows`, `test_pkgdocs_config`, `test_tasklog`); the tests that
  proved only that a value set applied or was refused at load went (`test_plane_config_defaults` two, `test_adr` three
  bad values, `test_delivery_ids` two and a bad value, `test_plugin` two, `test_task_format.Kinds` bad block,
  `test_calibrate` and `test_estimate` bad values, `test_prompt_model` two bad values). New: the four tests the task
  names, and `Removed.test_an_ended_keys_value_is_not_read_by_key_so_nothing_inside_it_is_unknown`,
  `Removed.test_the_prompt_keys_are_plain_removed_keys_and_a_value_set_for_them_is_ignored`,
  `Index.test_a_task_log_index_a_product_sets_is_ignored_and_its_index_is_kept` and
  `Config.test_the_settings_are_the_blocks_constants`.
- **F10, F11.** The no-body assert stays in `Write`, `Writer.test_the_argv_prompt_is_replaced_and_no_text_is_kept` and
  `PromptAudit.test_an_audit_has_the_hash_and_no_text`; it went from the architect audit test, the team spawn test and
  `EstimatorAudit`, and `PromptAudit.test_the_ended_keys_a_product_still_sets_keep_no_text_and_prune_no_audit` and its
  `plane` helper went. Both package docs name `prune_candidates`.
- **Docs.** `docs/design/plugin.md`'s two `task_log.index: false` passages go; `docs/design/allowance.md` names the
  built-in suffixes, class size (`K_DEFAULT`) and calibration figures (`HALF_LIFE`, `MIN_PAIRS`) as the plane's;
  `writing-tasks/SKILL.md` says the plane's kind table. SPEC §5.7 and §21.3 carry the signed text (`verify spec-text`: ok).

## Verification notes
- 2026-12-03 — verifier, PR #443 head `1d4b1b2` (squash `5fd3398`): APPROVE. Passed: spec-01, code-01, code-02, code-03, test-01, doc-01. Gate: `scripts/gate.sh (ccp suite run --lane gate)` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0361-an-ended-constant-is-a-removed-key-and-the-task-log-doc-adr-and-estimate-constants-end.json.

