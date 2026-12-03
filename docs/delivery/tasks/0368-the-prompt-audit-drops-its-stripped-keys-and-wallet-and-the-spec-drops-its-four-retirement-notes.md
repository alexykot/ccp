---
task_id: 0368-the-prompt-audit-drops-its-stripped-keys-and-wallet-and-the-spec-drops-its-four-retirement-notes
title: A prompt audit no longer records the stripped environment keys or the wallet, with §23.8's signed sentence, and the SPEC's four retirement notes are cut as signed (§19.12 with its heading, §18.4's backstop, §23.4's snapshot scripts, §29.4's vendored copy), the code and docs citing §19.12 citing ADR-0034 D5 instead and the orientation note's managed-copies section one sentence
status: done
kind: feature
depends_on: []
spec_refs: ["S18", "S19", "S23", "S29"]
review_refs: ["ar-20261201T043621Z-0ea1#F06", "ar-20261201T043621Z-0ea1#F08"]
review_point: R42
paths: ["scripts/observability/write-prompt-audit.sh", "contracts/prompt_audit.schema.json", "docs/design/observability.md", "docs/spec/02-delivery.md", "docs/spec/03-quality.md", "docs/spec/04-observability.md", "docs/spec/05-operations.md", "docs/design/orientation.md", "docs/design/architect.md", "docs/design/board.md", "ccp/architecture_review.py", "ccp/lib.py", "ccp/queue.py", "ccp/seats.py", "contracts/project.schema.json", "tests/test_review_aliases_retired.py", "tests/test_promptaudit.py", "tests/test_contract_writers.py"]
clashes_with: []
sign_off: brief
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0368-the-prompt-audit-drops-its-stripped-keys-and-wallet-and-the-spec-drops-its-four-retirement-notes

## Intent

A prompt audit records what a launch was (its argv, head, worktree, task and prompt hash), not two constants nothing
reads, one of them untrue for in-session launches. The normative SPEC states the rules in force and no longer
carries notes that only say something was retired: Git and the ADRs hold that history. Every code comment, contract
description, design note and test docstring that cited the cut §19.12 cites its decision, ADR-0034 D5.

## Context (not checked)

Findings F06 and F08 of architect pass `ar-20261201T043621Z-0ea1`, which the operator signed on 2026-12-02 (that
record's questions 2 and 3, option (a) each, "All four signed."), deferred in `docs/ROADMAP.md` to "the next triage
with a free slot" and tasked by triage `ar-20261203T013536Z-6c2a`. The CURRENT text and the signed PROPOSED are in
`docs/delivery/reviews/ar-20261201T043621Z-0ea1.md`; this task carries them, re-read at `dd76bb1c`, and declares
`sign_off: brief`, as that record's question 3 option (a) says, so the operator signs this brief's words before the
claim.

**The audit fields**, measured at `dd76bb1c`: `scripts/observability/write-prompt-audit.sh` writes
`"env_stripped": [...]` and `"wallet": "prepaid_oauth"`; `contracts/prompt_audit.schema.json` lists both in
`required` and in `properties` (with `additionalProperties: false`); `docs/design/observability.md`'s example audit
holds both; `git grep -n 'wallet\|env_stripped' -- ccp tests` at `dd76bb1c` prints nothing (no reader, no test).

**The §19.12 citations**, measured with `git grep -n '19\.12' -- ccp contracts docs/design docs/spec tests` at
`dd76bb1c`: 10 lines, the heading included (`ccp/architecture_review.py`, `ccp/lib.py` twice, `ccp/queue.py` twice,
`ccp/seats.py`, `contracts/project.schema.json`, `docs/design/architect.md`, `tests/test_review_aliases_retired.py`'s
docstring). ADR-0034 D5 ("The old architecture-review and docs-audit aliases are retired") is the decision each names.

**Ruled.**
- The writer stops writing `env_stripped` and `wallet`. The contract drops both from `required` and keeps them as
  read-only properties (`deprecated: true`, a description saying an audit written before this task may hold them,
  and nothing reads them), so an audit already in a live queue still validates. The design note's example drops
  both. The signed 0ea1 answer said to drop both from the contract; the operator approved keeping them as
  deprecated optional properties on 2026-12-03 (triage `ar-20261203T013536Z-6c2a`, question 4):

  > Keep as deprecated (Recommended)

  This is E9's alias rule (readers accept every value a live queue may hold, until the products' data no longer
  holds it), not its append-only sentence: an audit is a file `scripts/observability/prune-prompts.sh` may prune
  on demand (§23.8), not the event ledger, and the two fields are not in `ccp/lib.py`'s legacy tables. So the alias
  names its end in `docs/ROADMAP.md`: once no bound queue holds an audit with either field, a task removes both
  properties.
- §23.8's sentence is the signed PROPOSED below.
- The four notes go: §19.12 with its heading, §18.4's backstop bullet, §23.4's retired snapshot scripts (the
  sentence becomes the signed PROPOSED below) and §29.4's `.control-plane/` bullet.
- `docs/design/board.md`'s retired-scripts line and `docs/design/observability.md`'s retired-snapshot note cite
  `ADR-0034 D7` alone, not the cut §23.4 sentence.
- Each `§19.12` citation becomes `ADR-0034 D5` (the description in `contracts/project.schema.json` cites
  `ADR-0034 D5, SPEC §29.3`); `docs/design/architect.md`'s line, which cites both, keeps only the ADR.
- `docs/design/orientation.md`'s section "The earlier mechanism: managed copies" becomes one sentence: before the
  plugin, products held managed copies of the orientation and the protocols; the plugin's SessionStart hook and
  skills replaced them.

**How this fits with 0191** (on hold): its `paths` hold three of the SPEC files, `contracts/project.schema.json` and
all of `tests/`, but it rules on the grace of moved plane.json and binding keys, none of these passages, fields or
citations; no clash.

## Scope

- **In:** the files in `paths`; the SPEC, signed (`ar-20261201T043621Z-0ea1` questions 2 and 3):

  CURRENT (`docs/spec/04-observability.md` at `dd76bb1c`), §23.8:
  > - The file holds the argv, the stripped environment keys, the wallet, the git head, the worktree, the task's path and spec refs, and the prompt's sha256 and length (`prompt_chars`).

  PROPOSED:
  > - The file holds the argv, the git head, the worktree, the task's path and spec refs, and the prompt's sha256
  >   and length (`prompt_chars`).

  CURRENT (`docs/spec/04-observability.md` at `dd76bb1c`), §23.4:
  > The board is the status: the older snapshot (`now.json`, `STATUS.md`) and the scripts that write or read it (`status.sh`, `rebuild-now.sh`) are retired; `emit-event.sh` and `set-waiting-on.sh` remain as single writers built on `ccp`'s own library (§10.6).

  PROPOSED:
  > The board is the status; `emit-event.sh` and `set-waiting-on.sh` remain as single writers built on `ccp`'s
  > own library (§10.6).

  Cut, with no replacement:

  CURRENT (`docs/spec/03-quality.md` at `dd76bb1c`), §19.12 with its heading `### 19.12 Older commands`:
  > `scripts/architecture-review.sh` and `ccp docs audit`, the thin aliases of the architect seat, are retired: every bound project has moved to the architect seat, and none holds a copy of the two older skills.

  CURRENT (`docs/spec/02-delivery.md` at `dd76bb1c`), §18.4:
  > - The twelve-hour runaway backstop is retired (ADR-0032).

  CURRENT (`docs/spec/05-operations.md` at `dd76bb1c`), §29.4:
  > - `.control-plane/` and the old `vendor` command are retired: no product carries a vendored copy of the plane.

- **Out:** the other managed-copies mentions (`plugin/orientation.md`, `plugin/hooks/runner-idle.sh`,
  `ccp/prompt.py`, `docs/design/plugin.md`, §9.5), which describe a product still on copies, not a retirement note;
  `docs/adr/`; `docs/ROADMAP.md` (the triage updates it).

## dod_checks

- id: `spec-01`
  story: As the operator, §23.8 and §23.4 say what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0368`.
  expect: exit 0, both PROPOSED passages found.
  dry run (`dd76bb1c`): exit 1, neither PROPOSED passage found.
- id: `doc-01`
  story: As a reader of the SPEC, the four retirement notes are gone, and nothing cites the cut §19.12 or §23.4 sentence.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE '### 19\.12 Older commands|twelve-hour runaway backstop|older snapshot [(].now\.json|old .vendor. command' -- docs/spec`.
    2. Run `git grep -n '19\.12' -- ccp contracts docs/design docs/spec tests`.
    3. Run `git grep -nE 'sync-product-docs|--daily-stamp|--allow-dirty' -- docs/design/orientation.md`.
    4. Run `git grep -n '§23\.4' -- docs/design/board.md docs/design/observability.md`.
  expect: steps 1 to 4 each print nothing (git grep's exit 1).
  dry run (`dd76bb1c`): step 1 exit 0, 4 lines; step 2 exit 0, 10 lines; step 3 exit 0, 4 lines; step 4 exit 0, 2 lines.
- id: `code-01`
  story: As an operator reading an audit, it holds no stripped-keys list or wallet, and the contract no longer requires them.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nw -e env_stripped -e wallet -- scripts/observability/write-prompt-audit.sh docs/design/observability.md`.
    2. Run `git grep -nE '^    "(env_stripped|wallet)",$' -- contracts/prompt_audit.schema.json`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`dd76bb1c`): step 1 exit 0, 4 lines; step 2 exit 0, 2 lines (the `required` entries).

## Implementation notes

- Premises re-measured at `6b7ba296`: every figure as stated (no `wallet`/`env_stripped` in `ccp` or `tests`; 10
  `19.12` lines; the dry-run counts of doc-01 and code-01 unchanged).
- The writer drops both fields; the contract drops both from `required` and keeps them as `deprecated` properties,
  each described as never written now and read by nothing, so an older audit still validates. The roadmap already
  holds the alias's end (triage `ar-20261203T013536Z-6c2a` question 4).
- SPEC: §23.8 and §23.4 take the signed PROPOSED text; §19.12 (heading included), §18.4's backstop bullet and §29.4's
  `.control-plane/` bullet are cut.
- Each `§19.12` citation now cites `ADR-0034 D5` (the project contract's `ADR-0034 D5, SPEC §29.3`); the test
  module's docstring already opened with `ADR-0034 D5`, so it only drops the SPEC citation. `board.md` and
  `observability.md` cite `ADR-0034 D7` alone; `orientation.md`'s managed-copies section is one sentence.
- Tests: `test_promptaudit` checks that an audit holds no property the contract marks deprecated (E9's writers emit
  only the current value); `test_contract_writers` checks that an audit holding both old fields still validates.
- Fix round 1 (review MINOR 1): `ccp/lib.py`'s module docstring cited the cut §23.4 sentence for the
  snapshot's retirement; it now cites `ADR-0034 D7`, as `board.md` and `observability.md` do.

## Verification notes
- 2026-12-03 — verifier, PR #451 head `c634a67` (squash `b6dea1c`): APPROVE. Passed: spec-01, doc-01, code-01. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0368-the-prompt-audit-drops-its-stripped-keys-and-wallet-and-the-spec-drops-its-four-retirement-notes.json.

