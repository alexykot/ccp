---
task_id: 0358-ccp-prompt-render-fills-values-a-dry-run-runs-and-the-prompt-tests-build-on-its-values
title: ccp prompt render fills each value as {name}, which a dry run runs, and refuses --on for any other phase; the prompt tests build their values from it and lose two tombstones; render is tested with no QUEUE_ROOT, the Lanes test reads the pack's module example, and the language-pack doc names module_example and the kind group
status: done
kind: feature
depends_on: []
spec_refs: ["S13", "S21"]
review_refs: ["ar-20261130T163933Z-c749#F02", "ar-20261130T163933Z-c749#F08", "ar-20261130T163933Z-c749#F14", "ar-20261130T163933Z-c749#F15"]
review_point: R40
paths: ["docs/spec/02-delivery.md", "docs/cli/02-delivery.md", "ccp/prompt.py", "ccp/cli.py", "ccp/doclang/CLAUDE.md", "tests/render_helpers.py", "tests/test_prompt_render.py", "tests/test_prompt_gate_block.py", "tests/test_prompt_tools.py", "tests/test_suite.py", "tests/test_full_lane_prompt.py", "tests/test_followups_closed_point.py", "tests/test_lead_ruling.py", "tests/test_prompt_env.py", "tests/test_report_follow_ups.py", "tests/test_report_sections.py", "tests/test_review_record.py", "tests/test_team_hosting.py", "tests/test_worker_efficiency.py", "tests/test_wt.py", "tests/test_wt_unrecorded.py"]
clashes_with: ["0191-the-grace-release-ends", "0356-a-constant-no-bound-product-sets-is-ignored-and-the-prompt-audit-keeps-no-body-and-is-pruned-by-its-stamp"]
adopt: "none"
created: 2026-11-30
updated: 2026-11-30
---

# Task: 0358-ccp-prompt-render-fills-values-a-dry-run-runs-and-the-prompt-tests-build-on-its-values

## Intent

A task writer pins a rendered prompt value in a dod_check by grepping `ccp prompt render`'s output, and the dry run
runs that check instead of listing it as holding a placeholder. `ccp prompt <phase> <task> --on X` says `--on` is
render's, instead of ignoring it. The prompt tests take their placeholder values from the one function that makes
them, assert no retired wording, and cover render with no queue. A product overriding its language pack learns from
the pack doc that `module_example` feeds the Lanes line and that a `kind` group feeds a mutant row's kinds.

## Context (not checked)

Findings F02, F08, F14 and F15 of architect pass `ar-20261130T163933Z-c749`
(`docs/delivery/reviews/ar-20261130T163933Z-c749.md`), and the follow-ups of 0353's implementer, reviewer and
verifier that the lead passed to this triage.

0191 (on hold; its `paths` hold all of `tests/` and `ccp/prompt.py`) rules on nothing here; whichever lands second
rebases. 0356 also edits `ccp/prompt.py` (the audit prune, not render): a file overlap, not a logic clash, since
neither rules on what the other changes; it is recorded in `clashes_with` only so the two are not built at once on
one code file. 0357 and 0359 overlap this task only in test files, recorded as no clash.

Measured at `d4c05395`:

- `"def placeholder_values"` (`ccp/prompt.py`) fills every value as `f"<{n}>"`; `PLACEHOLDER_RE` (`ccp/dryrun.py`)
  lists a step holding `<`, a letter and text up to `>` as not run (§21.1). So a check grepping a rendered value is
  not run: 0353's `cmd-01` step 1 was run by hand by its reviewer and verifier (friction 2026-11-25T22:59:46Z and
  23:10:09Z).
- `git grep -lE "<(run_id|task_id|nnnn|phase|worktree|queue_root|main_checkout|head|ccp|lane)>" -- tests` at
  `d4c05395`: 15 files, the test files of this task's `paths`; the implementer re-reads each for an expectation built
  on a rendered placeholder.
- `CCP_DEV=1 ./bin/ccp prompt render implement | grep -cF -- 'suite run --run {run_id}'` at `d4c05395`: prints 0.
- `"def values"` (`tests/test_prompt_gate_block.py`) scans the templates with its own two regexes to build what
  `prompt.placeholder_values()` returns.
- Tombstones (E4): `tests.test_suite.ReviewFixes.test_no_module_wording_is_left_in_the_contracts_and_prompts` (three
  `assertNotIn` of `modules_ran` / `modules ran`), and the `assertNotIn("mut worktree", …)` loop of
  `tests.test_prompt_tools.PromptsNameTheTools.test_no_template_sends_a_worker_to_a_mutation_worktree_or_a_discovery_command`,
  whose first assertion (the `--kind mut` line is in `_common.md` only) stays.
- 0353's follow-ups: `tests/test_prompt_render.py` runs every case under `ToolkitFixture`, which sets `QUEUE_ROOT`, so
  no test shows render needs no queue; `ccp prompt <phase> <task> --on X` ignores `--on` (`"def cmd_prompt"`);
  `tests.test_full_lane_prompt` `test_the_part_argv_names_the_packs_module_form` copies the Python pack's
  `MODULE_EXAMPLE` as the literal `tests.test_x` (`git grep -n tests.test_x -- tests/test_full_lane_prompt.py` at
  `d4c05395`: 1 line); `"def suite_lanes"`'s docstring has a line over 150 characters
  (`python3 -B -c "import inspect,ccp.prompt as p; print(max(map(len, inspect.getsource(p.suite_lanes).splitlines())))"`
  at `d4c05395`: prints 156).
- `ccp/doclang/CLAUDE.md`'s list of what a pack owns names neither `module_example` nor the `kind` group of
  `summary.section_re` (`git grep -n 'module_example\|kind' -- ccp/doclang/CLAUDE.md` at `d4c05395`: no line).

**Ruled.**

- `placeholder_values` fills each value as `{name}` (one brace each side); a section stays off unless `--on` names it.
  `tests/render_helpers.py` and every test expectation built on a rendered `<name>` value follow. Text the templates
  hold literally (`<test id>`, `<file>`) is not a value and does not change.
- `ccp prompt <phase> <task>` given `--on` exits 2 with `ccp prompt: --on is render's only` and writes nothing.
- `tests/test_prompt_gate_block.py`'s `values` starts from `prompt.placeholder_values()` and applies its overrides.
- The two tombstones go: the `ReviewFixes` test whole, and the `mut worktree` loop.
- `tests/test_prompt_render.py` gains `test_it_renders_with_no_queue_root` (render with `QUEUE_ROOT` removed from the
  environment exits 0 and prints the phase's prompt) and `test_on_is_refused_with_any_other_phase`.
- The Lanes test builds its expected text from the Python pack's `module_example` through `ccp.doclang`; the
  `suite_lanes` docstring is reflowed.
- `ccp/doclang/CLAUDE.md` adds both facts to its list: `module_example`, the test-module form the Lanes line shows, and
  the `kind` group of `summary.section_re`, from which a mutant row's `failed_kinds` come (left out without it).
- §13.2's description of render follows, §31.1: it describes this task's own change to render. `docs/cli/02-delivery.md`'s
  render row says the placeholders are `{name}`.

## Scope

- **In:** `ccp/prompt.py`; `ccp/cli.py` (`cmd_prompt` only); `ccp/doclang/CLAUDE.md`; `docs/cli/02-delivery.md`;
  `tests/render_helpers.py`; `tests/test_prompt_render.py`; `tests/test_prompt_gate_block.py`;
  `tests/test_prompt_tools.py`; `tests/test_suite.py`; `tests/test_full_lane_prompt.py`; and the other test files a
  search for a rendered `<name>` value finds (`paths` lists them); the SPEC, §31.1:

  CURRENT (`docs/spec/02-delivery.md` at `d4c05395`), §13.2:
  > `ccp prompt render <phase> [--on <name>]…` prints a phase's prompt as `ccp prompt` joins its parts, every value a `<name>` placeholder and every section off unless `--on` names it, so two checkouts' renders show what a template change changed; it needs no task, claim or queue and writes nothing.

  PROPOSED:
  > `ccp prompt render <phase> [--on <name>]…` prints a phase's prompt as `ccp prompt` joins its parts, every value
  > a `{name}` placeholder, which `ccp tasks dry-run` runs (§21.1), and every section off unless `--on` names it, so
  > two checkouts' renders show what a template change changed; it needs no task, claim or queue and writes
  > nothing. `--on` with any other form of `ccp prompt` is refused (exit 2).

  Nothing retired.
- **Out:** `ccp/dryrun.py` and §21.1's placeholder rule (unchanged); the templates' literal text; the audit prune
  in `ccp/prompt.py` (0356).

## dod_checks

- id: `spec-01`
  story: As a reader of §13.2, it says how render spells a value and that --on is render's.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0358`.
  expect: exit 0, the PROPOSED passage found.
  dry run (`d4c05395`): exit 1, the PROPOSED passage not found.
- id: `cmd-01`
  story: As a task writer, a check that greps a rendered value is one the dry run runs.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp prompt render implement | grep -cF -- 'suite run --run {run_id}'`.
  expect: prints a count of 1 or more; exit 0.
  dry run (`d4c05395`): printed `0`, exit 1.
- id: `code-01`
  story: As a maintainer, render needs no queue, --on is refused elsewhere, and the prompt tests build on render's values.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_prompt_render.PromptRender.test_it_renders_with_no_queue_root tests.test_prompt_render.PromptRender.test_on_is_refused_with_any_other_phase tests.test_prompt_render tests.test_prompt_gate_block tests.test_prompt_tools tests.test_full_lane_prompt tests.test_worker_efficiency tests.test_report_sections tests.test_review_record`.
  expect: exit 0.
  dry run (`d4c05395`): exit 1 (`AttributeError: type object 'PromptRender' has no attribute 'test_it_renders_with_no_queue_root'`).
- id: `test-01`
  story: As a maintainer, no prompt test asserts retired wording or scans the templates for its own placeholders.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'def test_no_module_wording_is_left|"mut worktree"|VAR_RE\.findall' -- tests/test_suite.py tests/test_prompt_tools.py tests/test_prompt_gate_block.py`.
  expect: prints nothing (git grep's exit 1).
  dry run (`d4c05395`): printed 3 lines.
- id: `test-02`
  story: As a maintainer, the Lanes test reads the pack's module example instead of copying it, and suite_lanes' docstring fits the line length.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -n tests.test_x -- tests/test_full_lane_prompt.py`.
    2. Run `git grep -c module_example -- tests/test_full_lane_prompt.py`.
    3. Run `python3 -B -c "import inspect,ccp.prompt as p; print(max(map(len, inspect.getsource(p.suite_lanes).splitlines())))"`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 prints `tests/test_full_lane_prompt.py:` followed by 1 or more; step 3 prints a number of 150 or less.
  dry run (`ec7366dc`): step 1 printed 1 line; step 2 printed nothing (exit 1); step 3 printed `156`.
- id: `doc-01`
  story: As a product overriding its language pack, the pack doc names module_example and the kind group.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -c 'module_example\|failed_kinds' -- ccp/doclang/CLAUDE.md`.
  expect: prints `ccp/doclang/CLAUDE.md:` followed by 2 or more.
  dry run (`d4c05395`): printed nothing (exit 1).

## Implementation notes

- `placeholder_values` fills `{name}` (`f"{{{n}}}"`); a section stays off unless `--on` names it. `cmd_prompt` refuses
  `--on` with any phase but `render` before anything else runs (exit 2, `ccp prompt: --on is render's only`).
- Measured premises re-run at 1a81e22e: `suite run --run {run_id}` count 0, `tests.test_x` 1 line, `suite_lanes` longest line 156,
  no `module_example`/`kind` in the pack doc: all as the task states. The one commit since the measure (a19afe09) touched none of
  this task's paths.
- Tests that read a rendered value now expect `{name}`: `tests/test_prompt_render.py`, `tests/test_prompt_gate_block.py`
  (its `--since {head}`), `tests/test_worker_efficiency.py` (`{integration}`, `{ccp}`). `tests/test_prompt_env.py`,
  `tests/test_prompt_tools.py`, `tests/test_suite.py`, `tests/test_team_hosting.py` and the other `paths` files hold `<name>` text that is a
  template literal or a docstring (or `ccp prompt env`'s own `<run_id>`, not render's), so they are unchanged.
- Narrowest reading: `test_it_renders_with_no_queue_root` removes only `QUEUE_ROOT` from the environment.
- `suite_lanes`'s docstring line was reflowed (156 to 126 characters).

## Verification notes
- 2026-11-30 — verifier, PR #440 head `f9eef84` (squash `b1d6585`): APPROVE. Passed: spec-01, cmd-01, code-01, test-01, test-02, doc-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0358-ccp-prompt-render-fills-values-a-dry-run-runs-and-the-prompt-tests-build-on-its-values.json.

