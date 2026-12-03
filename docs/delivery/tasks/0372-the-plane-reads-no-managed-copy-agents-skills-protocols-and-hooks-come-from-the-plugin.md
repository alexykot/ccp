---
task_id: 0372-the-plane-reads-no-managed-copy-agents-skills-protocols-and-hooks-come-from-the-plugin
title: The plane reads no managed copy, as §9.5 says: agent definitions, the architect skill and the triage and spec-maintainer protocols come from the plugin, the hooks take no managed-copy arguments, every worker prompt stops naming docs/delivery/CONTROL-PLANE.md, and the fixtures and hook tests use the plugin path, with §9.1, §17.2, §19.3 and §19.7 for the operator to sign
status: done
kind: feature
depends_on: []
spec_refs: ["S9", "S17", "S19"]
review_refs: ["ar-20261203T094014Z-c7b0#F01", "ar-20261203T094014Z-c7b0#F02"]
review_point: R43
paths: ["ccp/runs.py", "ccp/prompt.py", "ccp/seats.py", "ccp/architecture_review.py", "ccp/architect.py", "scripts/observability/team.py", "scripts/observability/spec_maintainer.py", "plugin/hooks/run-binding.sh", "plugin/hooks/runner-idle.sh", "plugin/orientation.md", "plugin/agents/delivery-runner.md", "plugin/skills/spec-maintainer/SKILL.md", "templates/prompts/_common.md", "docs/design/plugin.md", "docs/spec/01-model.md", "docs/spec/02-delivery.md", "docs/spec/03-quality.md", "tests/helpers.py", "tests/toolkit_fixture.py", "tests/architect_fixture.py", "tests/team_hosting_fixture.py", "tests/test_plugin.py", "tests/test_architect.py", "tests/test_board_seats.py", "tests/test_models_block.py", "tests/test_team_hosting.py", "tests/test_parallel_by_default.py", "tests/test_parallel_hook.py", "tests/test_parallel_runner.py", "tests/test_rotation_refill.py", "tests/test_runner_idle_rotation.py", "tests/test_self_hosting.py", "tests/test_plane_workers_run_head.py", "tests/test_toolkit.py", "tests/test_no_managed_copy.py", "docs/design/board.md", "docs/design/team.md", "contracts/architecture_review_triage.schema.json", "plugin/skills/architect/SKILL.md"]
clashes_with: ["0191-the-grace-release-ends", "0373-the-post-r42-sweep-ended-keys-read-from-their-dicts-mutate-output-ends-with-its-mutant-lines-and-stale-text-goes", "0374-the-spec-drops-its-removed-key-notes-and-the-board-and-rotation-drop-their-one-value-fields"]
sign_off: brief
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0372-the-plane-reads-no-managed-copy-agents-skills-protocols-and-hooks-come-from-the-plugin

## Intent

The plane does what §9.5 says: it neither installs nor checks for a managed copy. A worker is launched from the
plugin's agent definition, the architect runs the plugin's skill, the lead's triage and spec-maintainer protocols
are the plugin's skills, the hooks find the queue through `ccp where` only, and no worker prompt names a file no
product has. The tests exercise the plugin path the products use, not the managed-copy shape.

## Context (not checked)

Findings F01 and F02 of architect pass `ar-20261203T094014Z-c7b0`
(`docs/delivery/reviews/ar-20261203T094014Z-c7b0.md`). F01 asked the operator whether a product may still override
an agent definition (§9.1); triage question 1 carries the CURRENT → PROPOSED below, and this brief declares
`sign_off: brief`, so the operator signs these words before the claim (option (a)). Under option (b) the lead
amends this brief before the claim to keep §9.1's agent override, `runs.definition`'s and `team.py`'s product-copy
lookups, `prompt.ccp_command`'s check and the fixtures' agent copies; under (c) it is cut to F02 alone.

**The bound products** (read-only, each product's integration branch at triage, 2026-12-03): none holds a
`.claude/agents/delivery-*.md`, a `.claude/skills/architect/`, or a `docs/delivery/CONTROL-PLANE.md`,
`REVIEW-TRIAGE.md` or `SPEC-MAINTAINER.md` (`git ls-files` in each). One holds a product agent of its own in
`.claude/agents/` under another name, which no lookup here reads. So every lookup below takes its plugin branch
today for every bound product: no product changes behaviour, and none needs a step (`adopt: none`).

Measured at `ed0bc7e0`:
- `git grep -nE 'ARCHITECT_SKILL|REVIEW-TRIAGE\.md|SPEC-MAINTAINER\.md|CONTROL-PLANE\.md|"\.claude" / "agents"' -- ccp scripts plugin templates contracts ':!contracts/project.schema.json'`
  at `ed0bc7e0`: 18 lines (`contracts/architecture_review_triage.schema.json`, `ccp/architect.py`, `ccp/architecture_review.py`, `ccp/prompt.py`, `ccp/runs.py`,
  `plugin/orientation.md`, `plugin/skills/spec-maintainer/SKILL.md`, `scripts/observability/spec_maintainer.py`,
  `scripts/observability/team.py`, `templates/prompts/_common.md`).
- `git grep -nE 'on managed copies|managed copy (while|if|.before)|own copy (while|of the runner)|still has its own copy|while it has (the copy|them)' -- ccp scripts plugin templates docs/design`
  at `ed0bc7e0`: 12 lines.
- `git grep -nE 'HOOK, "--queue-root"|runner-idle.sh"[)], "--queue-root"' -- tests` at `ed0bc7e0`: 10 lines in 7
  modules; `git grep -c 'toolkit_fixture import' -- tests` at `ed0bc7e0`: 92 modules use the fixture that copies
  three agent definitions into the product.
- The fixture's agent copies: with `tests/toolkit_fixture.py`'s three copies removed, the whole suite run cold
  (`GATE_COLD=1 bash scripts/gate.sh` in a scratch worktree at `ed0bc7e0`) fails 2 tests in 2 modules:
  `tests/test_toolkit.py`'s `test_prompt_renders_audits_and_opens_a_run` (its `subagent_type` pin) and
  `tests/test_board_seats.py`'s `test_the_product_copy_wins_over_the_plugin`. `tests/test_plane_workers_run_head.py`
  writes its own copy (`".claude" / "agents"`) for `test_managed_copies_keep_the_plane_path_and_still_run_the_head`.
- `git grep -nE '\.claude/(agents|skills)|installed a copy' -- ccp scripts plugin templates contracts docs/design ':!docs/design/toolkit.md'`
  at `ed0bc7e0`: 8 lines, among them `docs/design/board.md`'s pinned-definition line, `docs/design/team.md`'s hook
  copy line and `plugin/skills/architect/SKILL.md`'s briefs line; `contracts/architecture_review_triage.schema.json`'s
  description names `docs/delivery/REVIEW-TRIAGE.md`.
- `CCP_NO_BINDING_QUEUE=1 QUEUE_ROOT=<a queue> bin/ccp --root <checkout> where` prints that queue as `queue_root`,
  with `ccp` the head's `bin/ccp` (run at `ed0bc7e0`): the plugin mode of `runner-idle.sh` works under the tests'
  fence when `QUEUE_ROOT` is set.

**Ruled.**
- `runs.definition` returns the plugin's definition (`ccp:<type>` and its file) always; `runs.unscoped` stays, so a
  hook given either name binds its run.
- `prompt.ccp_command` drops its product-copy check: `ccp` when it is on PATH, else the head's full path, and
  `wt exec --` for a checkout with its own `bin/ccp`, as now.
- `seats.definition_pins` names the plugin's file; its "product copy" label and the module docstring's copy go.
- `architecture_review`: `ARCHITECT_SKILL` goes; `architect_skill` is the plugin's skill; `plugin_args` always gives
  `--plugin-dir`; `triage_doc` is the plugin's `review-triage` skill, and the refusal that names a missing protocol
  names only the plugin's skill. `ccp/architect.py`'s module docstring and its `SKILL` follow.
- `scripts/observability/team.py`'s runner agent is `ccp:delivery-runner`; `spec_maintainer.py`'s protocol lookup
  returns the plugin's `spec-maintainer` skill, reading no product file and no `protocol_doc` value.
- `plugin/hooks/runner-idle.sh` drops `--queue-root` and `--ccp` (it always asks `ccp where`), and
  `plugin/hooks/run-binding.sh` drops its `<queue root> <plane checkout>` form; their headers stop describing a
  managed copy.
- `plugin/orientation.md`'s comment and its "Your role" line, `plugin/agents/delivery-runner.md`'s agent-type line,
  `plugin/skills/spec-maintainer/SKILL.md`'s triage paragraph (it names the plugin's `review-triage` skill) and
  `docs/design/plugin.md`'s agent-type and project-lookup items stop describing a product on copies.
- `docs/design/board.md`'s pinned-definition line says the plugin's definition; `docs/design/team.md` drops the
  sentence about a product's hook copy; `contracts/architecture_review_triage.schema.json`'s description says "after
  following the plugin's `review-triage` skill"; `plugin/skills/architect/SKILL.md`'s process-lens item names the
  plugin's agent definitions (`plugin/agents/`, `ccp:delivery-*`), not `.claude/agents/`.
- F02: `templates/prompts/_common.md`'s second line drops `(docs/delivery/CONTROL-PLANE.md)`.
- Tests: `tests/toolkit_fixture.py` copies no agent definition; `tests/architect_fixture.py` and
  `tests/team_hosting_fixture.py` write no skill or protocol copy; the product-copy tests in `tests/test_plugin.py`,
  `tests/test_architect.py`, `tests/test_board_seats.py` and `tests/test_models_block.py` go; the hook tests run
  `runner-idle.sh` with no arguments, `QUEUE_ROOT` set and a directory on `PATH` holding `ccp` (the head's `bin/ccp`,
  or the test's stub), through one helper in `tests/helpers.py`.
- `tests/test_plane_workers_run_head.py`'s `test_managed_copies_keep_the_plane_path_and_still_run_the_head` and its
  fixture's `managed` argument go; `tests/test_toolkit.py`'s `subagent_type` pin expects `ccp:delivery-implementer`.
- A regression test, `tests/test_no_managed_copy.py` (new): a product that holds `.claude/agents/delivery-implementer.md`,
  `.claude/skills/architect/SKILL.md` and `docs/delivery/REVIEW-TRIAGE.md` and `SPEC-MAINTAINER.md` still gets the
  plugin's: `runs.definition` returns `ccp:delivery-implementer`, `prompt.ccp_command` is as for a product without
  them, and `architecture_review.architect_skill` and `triage_doc` name the plugin's skills. It is the one test
  module that writes a product copy.

**How this fits with 0191** (on hold): its `paths` hold `ccp/prompt.py`, `plugin/agents/delivery-runner.md`, three
of the SPEC files and all of `tests/`; it removes the grace of moved keys, among them `prompt.py`'s fallbacks beside
`ccp_command`; recorded as a clash, so the two run one at a time. **With 0373**: both edit `docs/design/board.md` (this task its pinned-definition line, 0373 the
architect card); recorded as a clash. **With 0374**: both edit §17.2's paragraph in `docs/spec/02-delivery.md`, in
adjacent sentences (this task the protocol, 0374 the binding's block); recorded as a clash.

## Scope

- **In:** the files in `paths`, `tests/test_no_managed_copy.py` (new) among them; the SPEC, for the operator to sign with this brief (triage
  `ar-20261203T094014Z-c7b0`, question 1):

  CURRENT (`docs/spec/01-model.md` at `ed0bc7e0`), §9.1:
  > - A product's own copy of an agent definition in `.claude/agents/` wins over the plugin's while it keeps one; run binding and the agent hooks accept either name.

  PROPOSED:
  > - The plane launches the plugin's agent definitions (`ccp:<type>`); run binding and the agent hooks accept the
  >   name with or without the `ccp:` prefix.

  CURRENT (`docs/spec/02-delivery.md` at `ed0bc7e0`), §17.2:
  > The lead's protocol is the plugin's `spec-maintainer` skill, or the product's `docs/delivery/SPEC-MAINTAINER.md` where one is installed.

  PROPOSED:
  > The lead's protocol is the plugin's `spec-maintainer` skill.

  CURRENT (`docs/spec/03-quality.md` at `ed0bc7e0`), §19.3:
  > | Triage protocol | The plugin's `review-triage` skill (a product may still carry `docs/delivery/REVIEW-TRIAGE.md`) |

  PROPOSED:
  > | Triage protocol | The plugin's `review-triage` skill |

  CURRENT (`docs/spec/03-quality.md` at `ed0bc7e0`), §19.7:
  > The architect skill must be present (the plugin's, or a product copy); the run fails closed without it.

  PROPOSED:
  > The plugin's architect skill must be present; the run fails closed without it.

- **Out:** §9.5 (already says this); `docs/design/toolkit.md`'s note that plugin agents ignore `hooks` and
  `permissionMode` (a fact about the harness, not a lookup of the plane's); `contracts/project.schema.json`'s deprecated `spec_maintainer.protocol_doc`
  description (a removed key's, E9); `docs/design/orientation.md` (0373's line); the binding's removed
  `spec_maintainer` block sentence in §17.2 (0374's).

## dod_checks

- id: `spec-01`
  story: As the operator, §9.1, §17.2, §19.3 and §19.7 say what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0372`.
  expect: exit 0, all four PROPOSED passages found.
  dry run (`ed0bc7e0`): exit 1, the four PROPOSED passages not found.
- id: `code-01`
  story: As a maintainer, no code, hook, prompt or plugin text looks for or describes a managed copy.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'ARCHITECT_SKILL|REVIEW-TRIAGE\.md|SPEC-MAINTAINER\.md|CONTROL-PLANE\.md|"\.claude" / "agents"' -- ccp scripts plugin templates contracts ':!contracts/project.schema.json'`.
    2. Run `git grep -nE 'on managed copies|managed copy (while|if|.before)|own copy (while|of the runner)|still has its own copy|while it has (the copy|them)' -- ccp scripts plugin templates docs/design`.
    3. Run `git grep -nE 'arg[(]"--queue-root"|queue="[$][{]2' -- plugin/hooks`.
    4. Run `git grep -nE '\.claude/(agents|skills)|installed a copy' -- ccp scripts plugin templates contracts docs/design ':!docs/design/toolkit.md'`.
  expect: steps 1 to 4 each print nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0, 18 lines; step 2 exit 0, 12 lines; step 3 exit 0, 4 lines; step 4 exit 0, 8 lines.
- id: `test-01`
  story: As a maintainer, the fixtures and the modules that used a copy install none, the hook tests use the plugin path, the one regression module shows a product copy is ignored, and all of them pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nE '\.claude/(agents|skills)|"\.claude" / "(agents|skills)"|REVIEW-TRIAGE|SPEC-MAINTAINER|managed=True' -- tests/helpers.py tests/toolkit_fixture.py tests/architect_fixture.py tests/team_hosting_fixture.py tests/test_plugin.py tests/test_architect.py tests/test_board_seats.py tests/test_models_block.py tests/test_team_hosting.py tests/test_plane_workers_run_head.py tests/test_toolkit.py`.
    2. Run `git grep -nE 'HOOK, "--queue-root"|runner-idle.sh"[)], "--queue-root"' -- tests`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plugin tests.test_architect tests.test_board_seats tests.test_models_block tests.test_team_hosting tests.test_parallel_by_default tests.test_parallel_hook tests.test_parallel_runner tests.test_rotation_refill tests.test_runner_idle_rotation tests.test_self_hosting tests.test_plane_workers_run_head tests.test_toolkit tests.test_no_managed_copy`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1); step 3 exits 0.
  dry run (`ed0bc7e0`): step 1 exit 0, 22 lines; step 2 exit 0, 10 lines; step 3 exit 1 (`tests.test_no_managed_copy` does not exist; the other modules pass).

## Implementation notes

- Re-measured at `ff507c5d`: the four `git grep` figures (18, 12, 4, 8 lines) and the hook tests' 10 lines in 7 modules were as the brief gives them.
- `architecture_review.architect_skill`, `plugin_args` and `triage_doc` take no argument now (nothing is left for a product to change); `triage()` lost its `product_dir` parameter and `_checkout` went, since only the triage-protocol lookup used them. `architect.py`'s missing-skill refusal names the plugin's skill only.
- `spec_maintainer.protocol_doc_path()` takes no argument and returns the plugin's skill; the lead's spec-question message names that skill and its path.
- `seats.definition_pins` keeps the `(plugin)` suffix on its source; only the "product copy" branch went.
- `runner-idle.sh` keeps its fallback that finds the plane from the `ccp` the hook uses when `ccp where` names none (as before, for a `ccp` outside a plane checkout); only the argument forms went.
- The hook tests go through `tests/helpers.py`'s `idle_hook`; the rotation test's stub `ccp` answers `where` itself and names itself as the `ccp` to call. `tests/test_short_binding.py` took `HOOK` from the fixture, so it now names the hook itself, as `tests/test_init.py` does.
- `tests/test_architect.py`'s two dirty-checkout tests dirty a task file now (they used the triage copy the fixture no longer writes).

## Verification notes
- 2026-12-03 — verifier, PR #456 head `c7d2217` (squash `bf2881d`): APPROVE. Passed: spec-01, code-01, test-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0372-the-plane-reads-no-managed-copy-agents-skills-protocols-and-hooks-come-from-the-plugin.json.

