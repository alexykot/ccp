---
task_id: 0374-the-spec-drops-its-removed-key-notes-and-the-board-and-rotation-drop-their-one-value-fields
title: The SPEC stops restating single removed keys and a lock file nothing writes (§5.7, §14.3, §17.2, §20.4, §23.7), leaving §29.3 and the schema as their record, and the board's refactor mode and the rotation's trigger, each with one possible value, are dropped with refactor_in_scope's constant, as the operator signs
status: done
kind: feature
depends_on: []
spec_refs: ["S5", "S14", "S17", "S20", "S23", "S27", "S29"]
review_refs: ["ar-20261203T094014Z-c7b0#F06", "ar-20261203T094014Z-c7b0#F08"]
review_point: R43
paths: ["docs/spec/01-model.md", "docs/spec/02-delivery.md", "docs/spec/03-quality.md", "docs/spec/04-observability.md", "ccp/board.py", "ccp/board_page.html", "ccp/lifecycle.py", "ccp/config.py", "contracts/plane_config.schema.json", "tests/test_board.py", "tests/test_rotation.py", "tests/test_short_binding.py", "tests/test_kinds.py", "tests/test_team_hosting.py", "tests/test_plane_json_constants.py"]
clashes_with: ["0191-the-grace-release-ends", "0372-the-plane-reads-no-managed-copy-agents-skills-protocols-and-hooks-come-from-the-plugin", "0373-the-post-r42-sweep-ended-keys-read-from-their-dicts-mutate-output-ends-with-its-mutant-lines-and-stale-text-goes"]
sign_off: brief
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0374-the-spec-drops-its-removed-key-notes-and-the-board-and-rotation-drop-their-one-value-fields

## Intent

The SPEC states the rules in force: how a removed key behaves is said once, in §29.3, with the schema marking each
key deprecated, and no section repeats it for one key or describes a lock file nothing touches. The board and the
rotation check stop reporting a field that can only ever hold one value, so no reader branches on it.

## Context (not checked)

Findings F06 and F08 of architect pass `ar-20261203T094014Z-c7b0`
(`docs/delivery/reviews/ar-20261203T094014Z-c7b0.md`). Some of the text is recently signed, so the operator decides
(triage question 2); this brief declares `sign_off: brief`, and the operator signs these words before the claim.

Measured at `ed0bc7e0`:
- `git grep -nE 'task_log.index. a product sets|modules_cached_re. are removed|spec_maintainer. block is a removed|refactor_in_scope. a product sets|spec-maintainer[.]lock. written' -- docs/spec`
  at `ed0bc7e0`: 5 lines, the five passages below. §29.3 says how every removed key behaves, and
  `contracts/plane_config.schema.json` and `contracts/project.schema.json` mark each of these keys `deprecated`.
- `git grep -nE 'rw\.mode|"mode": config|"trigger": "tasks"|"refactor_in_scope": "deps"' -- ccp` at `ed0bc7e0`:
  5 lines: `board.py`'s `refactors_waiting.mode` (always `ARCHITECT_DEFAULTS["refactor_in_scope"]`, `deps`), the
  page's two `rw.mode === "deps"` branches, `lifecycle.rotation_due`'s only `trigger` value, and the constant.
  No hook or runner script reads `trigger` (`git grep -n 'trigger' -- plugin/hooks scripts/observability/team.py`
  at `ed0bc7e0`: no output).
- `git grep -n 'spec-maintainer.lock' -- ccp scripts plugin` at `ed0bc7e0`: nothing; `tests/test_team_hosting.py`
  asserts the file is absent after a raise, an absence check of a retired name (E4).

**Ruled.**
- The board's `now.refactors_waiting` drops `mode`; the page shows "the next review point takes them" whenever the
  count is not zero (the `deps` rule, §20.4).
- `lifecycle.rotation_due` and `ccp tasks rotation-due` drop `trigger`; `why` stays.
- `architect.refactor_in_scope` becomes a plain removed key: `ARCHITECT_DEFAULTS` loses it, it leaves `_ENDED_KEYS`,
  and `KEY_OUTCOMES` gets a `REMOVED` outcome whose `why` says a refactor joins the scope a task depending on it
  starts (§20.4); its schema description says so in place of "A constant in code, `deps`.".
- Tests: `tests/test_board.py` and `tests/test_rotation.py` and `tests/test_short_binding.py` stop reading the two
  fields; `tests/test_kinds.py`'s `test_deps_is_the_default` goes (the loaded block no longer holds the key);
  `tests/test_team_hosting.py`'s `spec-maintainer.lock` assertion goes; `tests/test_plane_json_constants.py`'s
  `test_a_value_the_checks_once_refused_is_ignored_with_the_same_warning` drops `refactor_in_scope` from its input
  and its tuple (it reads `ARCHITECT_DEFAULTS["refactor_in_scope"]`, which goes); `EndedKeys` checks the removed key
  as it checks every other.

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, `contracts/plane_config.schema.json`, the
four SPEC files and all of `tests/`): it ends the grace of moved keys in the same registry and SPEC; recorded as a
clash. **With 0373**: both change the ended-key registry's entries and the schema's deprecated descriptions;
recorded as a clash, so they run one at a time (both also edit `tests/test_plane_json_constants.py`). **With
0372**: both edit §17.2's paragraph in `docs/spec/02-delivery.md`, in adjacent sentences (this task the binding's
block, 0372 the protocol file); recorded as a clash, so the second rebases on the first's text.

## Scope

- **In:** the files in `paths`; the SPEC, for the operator to sign with this brief (triage
  `ar-20261203T094014Z-c7b0`, question 2):

  CURRENT (`docs/spec/01-model.md` at `ed0bc7e0`), §5.7:
  > - Every product keeps one; a `task_log.index` a product sets is a removed key, ignored with a warning (§29.3).

  PROPOSED:
  > - Every product keeps one.

  CURRENT (`docs/spec/02-delivery.md` at `ed0bc7e0`), §14.3:
  > No pattern reads the units ran or cached from the output. `suite.summary`'s `ran_re`, `cached_re`, `cached_tests_re`, `modules_ran_re` and `modules_cached_re` are removed keys (§29.3). `section_re` and `show_re` shape the summary.

  PROPOSED:
  > No pattern reads the units ran or cached from the output. `section_re` and `show_re` shape the summary.

  CURRENT (`docs/spec/02-delivery.md` at `ed0bc7e0`), §17.2:
  > No binding is needed for the lead to be the maintainer; a binding's `spec_maintainer` block is a removed key (§8.3) and is not read.

  PROPOSED:
  > No binding is needed for the lead to be the maintainer.

  CURRENT (`docs/spec/03-quality.md` at `ed0bc7e0`), §20.4:
  > The board shows the waiting refactors (`now.refactors_waiting`: count, ids, the oldest, the mode;

  PROPOSED:
  > The board shows the waiting refactors (`now.refactors_waiting`: count, ids, the oldest;

  CURRENT (`docs/spec/04-observability.md` at `ed0bc7e0`), §27.1:
  > - **Runner rotation** (§10.2 step 4): the runner slots whose rotation is due and not recorded, each with its trigger and the rotate command,

  PROPOSED:
  > - **Runner rotation** (§10.2 step 4): the runner slots whose rotation is due and not recorded, each with the
  >   rotate command,

  Cut, with no replacement:

  CURRENT (`docs/spec/03-quality.md` at `ed0bc7e0`), §20.4:
  > - **A `refactor_in_scope` a product sets** is a removed key, ignored with a warning (§29.3).

  CURRENT (`docs/spec/04-observability.md` at `ed0bc7e0`), §23.7:
  > The queue may still hold a `spec-maintainer.lock` written before the `claude-session` maintainer was removed; nothing writes or reads it.

  The rest of each passage is unchanged.
- **Out:** §8.3 and §29.3 (the binding's and the plane's records of removed keys); the other sentences of §17.2's
  paragraph (0372's); `contracts/project.schema.json`.

## dod_checks

- id: `spec-01`
  story: As the operator, §5.7, §14.3, §17.2, §20.4 and §27.1 say what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0374`.
  expect: exit 0, all five PROPOSED passages found.
  dry run (`ed0bc7e0`): exit 1, the five PROPOSED passages not found.
- id: `doc-01`
  story: As a reader of the SPEC, no section restates a single removed key or the old lock file.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'task_log.index. a product sets|modules_cached_re. are removed|spec_maintainer. block is a removed|refactor_in_scope. a product sets|spec-maintainer[.]lock. written' -- docs/spec`.
  expect: prints nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): exit 0, 5 lines.
- id: `code-01`
  story: As a maintainer, the board, its page and the rotation check carry no one-value field, and the refactor mode has no constant.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'rw\.mode|"mode": config|"trigger": "tasks"|"refactor_in_scope": "deps"' -- ccp`.
    2. Run `git grep -nE 'rw\["mode"\]|d\["trigger"\]|body\["trigger"\]|due\["trigger"\]|test_deps_is_the_default|spec-maintainer\.lock|DEFAULTS\["refactor_in_scope"\]' -- tests/test_board.py tests/test_rotation.py tests/test_short_binding.py tests/test_kinds.py tests/test_team_hosting.py tests/test_plane_json_constants.py`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0, 5 lines; step 2 exit 0, 8 lines.
- id: `test-01`
  story: As a maintainer, the modules that read the two fields or the constant pass without them.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_board tests.test_rotation tests.test_short_binding tests.test_kinds tests.test_team_hosting tests.test_plane_json_constants tests.test_short_plane_json tests.test_plane_config_defaults`.
    2. Run `git grep -n '"refactor_in_scope": "deps"' -- ccp/config.py`.
  expect: step 1 exits 0; step 2 prints nothing (git grep's exit 1).
  dry run (`ed0bc7e0`): step 1 exit 0 (the modules pass at main); step 2 exit 0, 1 line, which decides the check at main.

## Implementation notes

- The five PROPOSED SPEC passages and the two cuts are applied as signed; §8.3, §29.3 and the other sentences of
  §17.2's paragraph are untouched.
- `architect.refactor_in_scope` is a plain removed key: gone from `ARCHITECT_DEFAULTS` and `_ENDED_KEYS`, a
  `KEY_OUTCOMES` entry with a `why`, and listed in `_BLOCK_KEYS["architect"]` through `old="architect"` (without it
  the loader called the key unknown, not removed). Its schema entry lost `default`, as the other plain removed keys.
- The board's `refactors_waiting` has no `mode`, the page always says the next review point takes them, and
  `rotation_due` and `ccp tasks rotation-due` have no `trigger`.
- `tests/test_plane_json_constants.py` lists the key in `UNREAD`, so `EndedKeys` checks it as every other.
- Left alone: `docs/design/plugin.md`'s history item on `spec_maintainer.protocol_doc` is outside this task's paths
  and its removed-key sweep.

## Verification notes
- 2026-12-03 — verifier, PR #458 head `267e103` (squash `fd24bf4`): APPROVE. Passed: spec-01, doc-01, code-01, test-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0374-the-spec-drops-its-removed-key-notes-and-the-board-and-rotation-drop-their-one-value-fields.json.

