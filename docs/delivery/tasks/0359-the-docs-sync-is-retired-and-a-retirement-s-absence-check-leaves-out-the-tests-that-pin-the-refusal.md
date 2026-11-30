---
task_id: 0359-the-docs-sync-is-retired-and-a-retirement-s-absence-check-leaves-out-the-tests-that-pin-the-refusal
title: scripts/sync-product-docs.sh is retired, as §29.3 ends a fix-up no bound product needs, with its signed §4.3, §9.5 and §19.12 sentences and the design notes that said a sync removes copies; the writing-tasks skill says a retirement's absence check leaves out the tests that pin the refusal; the observability doc and the spec-maintainer script stop carrying a removed launch and its date
status: done
kind: feature
depends_on: []
spec_refs: ["S4", "S9", "S19", "S29"]
review_refs: ["ar-20261130T163933Z-c749#F03", "ar-20261130T163933Z-c749#F05", "ar-20261130T163933Z-c749#F07"]
review_point: R40
paths: ["ccp/otel.py", "docs/spec/01-model.md", "docs/spec/03-quality.md", "scripts/sync-product-docs.sh", "scripts/CLAUDE.md", "scripts/observability/CLAUDE.md", "scripts/observability/spec_maintainer.py", "plugin/skills/writing-tasks/SKILL.md", "docs/design/architect.md", "docs/design/plugin.md", "docs/design/telemetry.md", "docs/design/orientation.md", "tests/test_binding_by_id.py", "tests/test_binding_reader.py", "tests/test_plugin.py", "tests/test_team_hosting.py", "tests/test_usage.py", "tests/test_plane_check.py"]
clashes_with: ["0191-the-grace-release-ends"]
sign_off: brief
adopt: "none"
created: 2026-11-30
updated: 2026-11-30
---

# Task: 0359-the-docs-sync-is-retired-and-a-retirement-s-absence-check-leaves-out-the-tests-that-pin-the-refusal

## Intent

The plane stops shipping a checker for managed copies no product holds: `scripts/sync-product-docs.sh` and its tests
go, and the SPEC and design notes stop naming it or saying a sync removes copies. A task writer retiring a value
learns that the absence check leaves out the tests that pin the old value's refusal, so the refusal is tested by
name. The observability doc and the spec-maintainer script say only what is there.

## Context (not checked)

Findings F03, F05 and F07 of architect pass `ar-20261130T163933Z-c749`
(`docs/delivery/reviews/ar-20261130T163933Z-c749.md`), and the lead's follow-up items from 0352 that the lead passed
to this triage (§19.12, `docs/design/architect.md` and `docs/design/plugin.md` say a sync removes copies; no `--check`
test for the import line and stale hook entries without `enabledPlugins`), which the retirement settles.

§29.3, as 0352 signed it, says a release's fix-up "is retired, with any compatibility reading it serves, once no bound
product's dry run changes anything". The sync was 0352's check-only fix-up, and the triage ran its `--check`
read-only against every bound product's checkout at `d4c05395`: each exited 0 with no `DRIFT` line. The retirement
changes three § sentences, so the operator signs them (question 2 of the record); the brief sign-off is recorded with
the operator's words before the claim.

`ccp plane check` and `ccp upgrade status` read nothing of the sync, so no product's check or upgrade status changes;
the task ships no fix-up. §9.1's rule that a product's own agent or skill wins over the plugin's
(`"def definition"` in `ccp/runs.py`, `"def architect_skill"` in `ccp/architecture_review.py`) is a product's choice,
not the sync's compatibility reading, and stays.

0191 (on hold; its `paths` hold all of `tests/` and the SPEC files) rules on none of these passages; whichever lands
second rebases. 0356 and 0358 overlap this task only in `tests/test_team_hosting.py`; 0357 also edits
`scripts/observability/CLAUDE.md` (the gate and scope lines, not the launch clause this task drops). None rules on the
sync, and doc and test overlaps are recorded as no clash.

Measured at `d4c05395`:

- `wc -l scripts/sync-product-docs.sh` at `d4c05395`: 148 lines.
- `CCP_BINDINGS_DIR=<the run checkout's bindings> bash scripts/sync-product-docs.sh <project_id> --check` for each of
  the 4 bindings at `d4c05395`: exit 0, `grep -c DRIFT` 0 for each.
- `git grep -nE 'sync-product-docs|product_block_keys' -- scripts ccp tests plugin templates contracts docs/spec docs/cli docs/design/architect.md docs/design/plugin.md docs/design/telemetry.md README.md | wc -l`
  at `d4c05395`: 24 lines (the script's own, `scripts/CLAUDE.md`, two § sentences, `docs/design/telemetry.md`, the
  five test modules, and `product_block_keys`' def and its one test call).
- `git grep -l sync-product-docs -- tests` at `d4c05395`: `tests/test_binding_by_id.py`, `tests/test_binding_reader.py`,
  `tests/test_plugin.py`, `tests/test_team_hosting.py`, `tests/test_usage.py`.
- `git grep -nE 'A sync (still )?removes|a sync removes' -- docs/spec docs/design` at
  `d4c05395`: 3 lines (§19.12, `docs/design/architect.md`, `docs/design/plugin.md`); `docs/design/orientation.md`'s
  last paragraph says "The sync now only reports a product's leftover copies".
- F03: `tests/test_plane_check.py`'s `test_the_retired_docs_sync_stamp_is_a_leftover_that_is_archived` joins the
  stamp's name from two strings because 0352's `code-02` grep spanned `tests`; the writing-tasks skill's absence-check
  bullet (`plugin/skills/writing-tasks/SKILL.md`, "An absence check first shows its pattern") never says to leave
  out the tests that pin a refusal.
- What else goes with the sync: its `--check` also prints three notes, never drift. Each, and what reports it once
  the sync is gone:
  - a missing `architect.rules_doc` file: `ccp architect due` already shows `rules_doc: missing: <path>`
    (`"def _rules_doc_state"`, `ccp/architect.py`), and the next pass's prompt says it runs without house rules
    (§19.11's `rules_doc` row). One of the 4 bindings prints this note at `d4c05395` (the `--check` runs above);
  - telemetry-enabling `env` keys in a product's `.claude/settings.json`: Claude Code ignores them there and warns
    (§4.3, §24); no plane command reports them afterwards. `otel.product_block_keys`, whose only caller is a test of
    the sync (`git grep -n product_block_keys -- ccp scripts tests` at `d4c05395`: 2 lines, its def and that test),
    goes with it (E9);
  - `cpl.project_id` in `OTEL_RESOURCE_ATTRIBUTES`: nothing reports it; the receiver no longer reads the old key
    (ADR-0036 D3). No binding prints it at `d4c05395`.
- F07: `git grep -n 'headless launch\|removed on 2026-11-05' -- scripts/observability/CLAUDE.md scripts/observability/spec_maintainer.py`
  at `d4c05395`: 2 lines; `spec_maintainer.py` imports no headless code.

**Ruled.**

- `scripts/sync-product-docs.sh` is deleted, with its three notes (Context): nothing replaces them. Each test that
  runs it goes: `tests.test_binding_reader.SyncReaderTest` whole (its 4 tests each run the sync), and
  `tests.test_usage.OtelCli.test_a_product_telemetry_block_is_not_required_and_is_flagged_as_ignored` whole, with
  `ccp/otel.py`'s `product_block_keys`, which only that test calls, and `PROJECT_KEYS` (`ccp/otel.py:677`), which only `product_block_keys` reads. No other test expectation changes.
- `scripts/CLAUDE.md` drops the script's entry; `docs/design/architect.md`, `docs/design/plugin.md` and
  `docs/design/telemetry.md` drop the sentences that say what a sync does; `docs/design/orientation.md`'s last
  paragraph says the plugin replaced the copies and nothing checks for them, its history paragraphs staying.
- The writing-tasks skill's absence-check bullet gains: a retirement's absence check leaves `tests/` out of its
  pathspec, or excludes the tests that pin the refusal of the old value, so they pin the refusal by its value.
  `tests/test_plane_check.py`'s stamp name becomes the plain literal `"product-docs-check.json"`.
- `scripts/observability/CLAUDE.md` drops "the headless launch `ccp/headless.py`'s"; `spec_maintainer.py`'s docstring
  drops its sentence on the removed headless maintainer.

## Scope

- **In:** `scripts/sync-product-docs.sh` (removed); `ccp/otel.py` (`product_block_keys` and `PROJECT_KEYS` only); `scripts/CLAUDE.md`; `scripts/observability/CLAUDE.md`;
  `scripts/observability/spec_maintainer.py` (docstring only); `plugin/skills/writing-tasks/SKILL.md`;
  `docs/design/architect.md`; `docs/design/plugin.md`; `docs/design/telemetry.md`; `docs/design/orientation.md`;
  `tests/test_binding_by_id.py`; `tests/test_binding_reader.py`; `tests/test_plugin.py`; `tests/test_team_hosting.py`;
  `tests/test_usage.py`; `tests/test_plane_check.py`; the SPEC, signed:

  CURRENT (`docs/spec/01-model.md` at `d4c05395`), §4.3:
  > Claude Code ignores it in a project's `.claude/settings.json`; a block left there does nothing, and `scripts/sync-product-docs.sh` notes that it can be removed.

  PROPOSED:
  > Claude Code ignores it in a project's `.claude/settings.json`, where a block left over does nothing and can be
  > removed.

  CURRENT (`docs/spec/01-model.md` at `d4c05395`), §9.5:
  > The plugin ships the agents, skills, hooks and orientation; no product holds a managed copy of them. `scripts/sync-product-docs.sh --check` reports a leftover managed copy as stale.

  PROPOSED:
  > The plugin ships the agents, skills, hooks and orientation; no product holds a managed copy of them, and the
  > plane neither installs nor checks for one.

  CURRENT (`docs/spec/03-quality.md` at `d4c05395`), §19.12:
  > `scripts/architecture-review.sh` and `ccp docs audit`, the thin aliases of the architect seat, are retired: every bound project has moved to the architect seat. A sync removes a product's leftover managed copies of the two older skills and `--check` reports them as `retired`.

  PROPOSED:
  > `scripts/architecture-review.sh` and `ccp docs audit`, the thin aliases of the architect seat, are retired: every
  > bound project has moved to the architect seat, and none holds a copy of the two older skills.

  Retired: the sentences naming `scripts/sync-product-docs.sh` in §4.3 and §9.5, and §19.12's sentence on a sync.
- **Out:** §9.1's own-copy precedence and its readers; `ccp/queue.py` (0352 took the stamp out of `QUEUE_OWNED`);
  `docs/ROADMAP.md` and `docs/ENGINEERING.md` (triage `ar-20261130T163933Z-c749` wrote them).

## dod_checks

- id: `spec-01`
  story: As the operator, §4.3, §9.5 and §19.12 say what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0359`.
  expect: exit 0, each of the three PROPOSED passages found.
  dry run (`d4c05395`): exit 1, the three PROPOSED passages not found.
- id: `code-01`
  story: As a maintainer, the docs sync and its one helper are gone from the code, tests, plugin, SPEC and design notes, no note says a sync removes copies, and the modules that ran the sync pass without it.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nE 'sync-product-docs|product_block_keys' -- scripts ccp tests plugin templates contracts docs/spec docs/cli docs/design/architect.md docs/design/plugin.md docs/design/telemetry.md README.md`.
    2. Run `git grep -nE 'A sync (still )?removes|a sync removes' -- docs/spec docs/design`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_binding_reader tests.test_binding_by_id tests.test_plugin tests.test_team_hosting tests.test_usage tests.test_plane_check`.
  expect: step 1 and step 2 each print nothing (git grep's exit 1); step 3 exits 0.
  dry run (`ec7366dc`): step 1 printed 24 lines; step 2 printed 3 lines; step 3 exit 0.
- id: `doc-01`
  story: As a task writer, the skill says a retirement's absence check leaves out the refusal's tests; as a reader, the observability doc and the spec-maintainer script carry no removed launch or its date, and no test hides a retired name.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -c 'pin the refusal' -- plugin/skills/writing-tasks/SKILL.md`.
    2. Run `git grep -nE 'joined: the name is retired|headless launch|removed on 2026-11-05' -- tests/test_plane_check.py scripts/observability/CLAUDE.md scripts/observability/spec_maintainer.py`.
  expect: step 1 prints `plugin/skills/writing-tasks/SKILL.md:1`; step 2 prints nothing (git grep's exit 1).
  dry run (`d4c05395`): step 1 printed nothing (exit 1); step 2 printed 3 lines.

## Implementation notes

- Deleted `scripts/sync-product-docs.sh`, `ccp/otel.py`'s `product_block_keys` and `PROJECT_KEYS`, and the three SPEC passages as signed.
- Tests that ran the script and so went with it, beyond the two the Ruled section names: `tests.test_binding_by_id`'s two sync tests,
  `tests.test_plugin.SyncInPluginMode` and `SyncFlagsStaleHookEntries`, and `tests.test_team_hosting.TestSync` whole (each only ran the sync).
  `tests.test_binding_reader.SyncReaderTest` and `tests.test_usage.OtelCli.test_a_product_telemetry_block_is_not_required_and_is_flagged_as_ignored` as ruled.
  The now-unused `subprocess` import of `tests/test_binding_by_id.py` and `PLANE_ROOT` import of `tests/test_usage.py` went too.
- `docs/design/plugin.md`: the "Sync in plugin mode" choice bullet was only about the sync, so the whole bullet is dropped.
- `docs/design/orientation.md`: its history bullets on the sync stay; the last paragraph says nothing checks for the old copies.
- The skill line is one line of `git grep` for `pin the refusal`, as `doc-01` counts.

## Verification notes
- 2026-11-30 — verifier, PR #438 head `200046d` (squash `a19afe0`): APPROVE. Passed: spec-01, code-01, doc-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0359-the-docs-sync-is-retired-and-a-retirement-s-absence-check-leaves-out-the-tests-that-pin-the-refusal.json.

