---
task_id: 0372-the-plane-reads-no-managed-copy-agents-skills-protocols-and-hooks-come-from-the-plugin
title: The plane reads no managed copy, as §9.5 says: agent definitions, the architect skill and the triage and spec-maintainer protocols come from the plugin, the hooks take no managed-copy arguments, every worker prompt stops naming docs/delivery/CONTROL-PLANE.md, and the fixtures and hook tests use the plugin path, with §9.1, §17.2, §19.3 and §19.7 for the operator to sign
status: pending
kind: feature
depends_on: []
spec_refs: ["S9", "S17", "S19"]
review_refs: ["ar-20261203T094014Z-c7b0#F01", "ar-20261203T094014Z-c7b0#F02"]
review_point: R43
paths: ["ccp/runs.py", "ccp/prompt.py", "ccp/seats.py", "ccp/architecture_review.py", "ccp/architect.py", "scripts/observability/team.py", "scripts/observability/spec_maintainer.py", "plugin/hooks/run-binding.sh", "plugin/hooks/runner-idle.sh", "plugin/orientation.md", "plugin/agents/delivery-runner.md", "plugin/skills/spec-maintainer/SKILL.md", "templates/prompts/_common.md", "docs/design/plugin.md", "docs/spec/01-model.md", "docs/spec/02-delivery.md", "docs/spec/03-quality.md", "tests/helpers.py", "tests/toolkit_fixture.py", "tests/architect_fixture.py", "tests/team_hosting_fixture.py", "tests/test_plugin.py", "tests/test_architect.py", "tests/test_board_seats.py", "tests/test_models_block.py", "tests/test_team_hosting.py", "tests/test_parallel_by_default.py", "tests/test_parallel_hook.py", "tests/test_parallel_runner.py", "tests/test_rotation_refill.py", "tests/test_runner_idle_rotation.py", "tests/test_self_hosting.py"]
clashes_with: ["0191-the-grace-release-ends"]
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
- `git grep -nE 'ARCHITECT_SKILL|REVIEW-TRIAGE\.md|SPEC-MAINTAINER\.md|CONTROL-PLANE\.md|"\.claude" / "agents"' -- ccp scripts plugin templates`
  at `ed0bc7e0`: 17 lines (`ccp/architect.py`, `ccp/architecture_review.py`, `ccp/prompt.py`, `ccp/runs.py`,
  `plugin/orientation.md`, `plugin/skills/spec-maintainer/SKILL.md`, `scripts/observability/spec_maintainer.py`,
  `scripts/observability/team.py`, `templates/prompts/_common.md`).
- `git grep -nE 'on managed copies|managed copy (while|if|.before)|own copy (while|of the runner)|still has its own copy|while it has (the copy|them)' -- ccp scripts plugin templates docs/design`
  at `ed0bc7e0`: 12 lines.
- `git grep -nE 'HOOK, "--queue-root"|runner-idle.sh"[)], "--queue-root"' -- tests` at `ed0bc7e0`: 10 lines in 7
  modules; `git grep -c 'toolkit_fixture import' -- tests` at `ed0bc7e0`: 92 modules use the fixture that copies
  three agent definitions into the product.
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
- F02: `templates/prompts/_common.md`'s second line drops `(docs/delivery/CONTROL-PLANE.md)`.
- Tests: `tests/toolkit_fixture.py` copies no agent definition; `tests/architect_fixture.py` and
  `tests/team_hosting_fixture.py` write no skill or protocol copy; the product-copy tests in `tests/test_plugin.py`,
  `tests/test_architect.py`, `tests/test_board_seats.py` and `tests/test_models_block.py` go; the hook tests run
  `runner-idle.sh` with no arguments, `QUEUE_ROOT` set and a directory on `PATH` holding `ccp` (the head's `bin/ccp`,
  or the test's stub), through one helper in `tests/helpers.py`.

**How this fits with 0191** (on hold): its `paths` hold `ccp/prompt.py`, `plugin/agents/delivery-runner.md`, three
of the SPEC files and all of `tests/`; it removes the grace of moved keys, among them `prompt.py`'s fallbacks beside
`ccp_command`; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; the SPEC, for the operator to sign with this brief (triage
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

- **Out:** §9.5 (already says this); `contracts/project.schema.json`'s deprecated `spec_maintainer.protocol_doc`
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
    1. Run `git grep -nE 'ARCHITECT_SKILL|REVIEW-TRIAGE\.md|SPEC-MAINTAINER\.md|CONTROL-PLANE\.md|"\.claude" / "agents"' -- ccp scripts plugin templates`.
    2. Run `git grep -nE 'on managed copies|managed copy (while|if|.before)|own copy (while|of the runner)|still has its own copy|while it has (the copy|them)' -- ccp scripts plugin templates docs/design`.
    3. Run `git grep -nE 'arg[(]"--queue-root"|queue="[$][{]2' -- plugin/hooks`.
  expect: steps 1 to 3 each print nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0, 17 lines; step 2 exit 0, 12 lines; step 3 exit 0, 4 lines.
- id: `test-01`
  story: As a maintainer, the fixtures install no copy, the hook tests use the plugin path, and the modules that used either pass.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nE '\.claude/agents|\.claude/skills|REVIEW-TRIAGE|SPEC-MAINTAINER' -- tests`.
    2. Run `git grep -nE 'HOOK, "--queue-root"|runner-idle.sh"[)], "--queue-root"' -- tests`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plugin tests.test_architect tests.test_board_seats tests.test_models_block tests.test_team_hosting tests.test_parallel_by_default tests.test_parallel_hook tests.test_parallel_runner tests.test_rotation_refill tests.test_runner_idle_rotation tests.test_self_hosting`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1); step 3 exits 0.
  dry run (`ed0bc7e0`): step 1 exit 0, 19 lines; step 2 exit 0, 10 lines; step 3 exit 0 (the modules pass at main; steps 1 and 2 decide the check).

## Implementation notes

## Verification notes
