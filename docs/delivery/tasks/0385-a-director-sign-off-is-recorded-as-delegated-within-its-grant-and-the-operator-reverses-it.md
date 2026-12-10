---
task_id: 0385-a-director-sign-off-is-recorded-as-delegated-within-its-grant-and-the-operator-reverses-it
title: A director sign-off is recorded as delegated, in one spelling and only within the grant at the integration tip; claim and close re-check it there, close refuses a task PR that changes what judges it, and the operator revokes a delegated sign-off, after a merge only with a follow-up task, with §3.5 signed
status: done
kind: feature
depends_on: ["0384-the-director-seat-its-block-read-at-the-integration-tip-its-limited-actor-and-its-teammate-types"]
spec_refs: ["S3", "S6", "S10", "S15", "S31"]
adr_refs: ["0047 D4", "0047 D5"]
review_point: R45
paths: ["ccp/lifecycle.py", "ccp/director.py", "ccp/adr.py", "ccp/cli.py", "ccp/lib.py", "contracts/observability_event.schema.json", "docs/spec/01-model.md", "docs/cli/02-delivery.md", "tests/test_director_sign_off.py", "tests/test_sign_off.py", "tests/test_event_registry.py"]
clashes_with: ["0191-the-grace-release-ends"]
sign_off: brief
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0385-a-director-sign-off-is-recorded-as-delegated-within-its-grant-and-the-operator-reverses-it

## Intent

In a product with a director, the lead records the director's sign-off as delegated, and only what the operator's
grant at the integration tip covers holds: a narrowed grant stops claim and close from accepting what it no longer
covers. SPEC-changing text needs an ADR the operator accepted. A task cannot change, through its own PR, the grant,
the SPEC's paths, the ADRs' judging keys or an operator-accepted ADR's decisions. The operator reverses a delegated
sign-off with a recorded revocation; after the merge, only with a follow-up task that undoes it. Without a director
block, nothing changes.

## Context (not checked)

ADR-0047 task 2 (D4, D5). The ADR is 127 KB: read only these parts of `docs/adr/0047-the-director-seat.md`: `### D4`
and `### D5` with their SPEC changes; in `### D3`, the paragraphs from **The authoritative grant** to **Which guard
catches what** and its list; Lead rulings L1, L2, L5 and L6. The passages below are copied from the ADR verbatim.

0384 gives `ccp/director.py`'s `at_rev` and `at_tip` (what judges a task, as committed) and the `director` block;
0379 makes `tasks sign-off`, every form of it, the lead's. At `f2afab62`, `ccp/lifecycle.py`'s `sign_off` records a
`sign_off` `recorded` event (`stage`, `by`, `words`, `head`; `lib.py`'s required payload) and `sign_off_gaps` is what
claim and close ask; nothing in `ccp/` names `director (delegated)`.

**Ruled.**
- **Two single sources.**
  - `ccp/adr.py`: `DELEGATED_DECIDERS = "director (delegated)"` and `operator_accepted(fm) -> bool`, true when
    `deciders` is not that value (Lead ruling L1). A check that needs the ADR accepted as well reads `status` too. No
    other module writes the string.
  - `ccp/director.py`: `judging_changes(old: ScopeInputs, new: ScopeInputs) -> list[str]`, each change between two
    revisions that changes what judges a task, named by its key: the `director` block, `spec_paths`, `adr.dir`; an
    existing ADR's `status`, `deciders`, `amends`, `supersedes` or `review_points`; an added ADR whose `status` is
    not `proposed`; an added `retired` entry in, or a set `superseded_by` on, an ADR that `operator_accepted` holds
    (a decision moved to `built` is not a change). Close calls it with (the tip, the PR head); task 9's board
    commit list is its next caller.
- **Record** (`tasks sign-off`): `--by` refuses, exit 2, a value that, trimmed and in any case, contains `director`
  but is not exactly `director`. With `--by director`, in a product with a director, the command reads
  `director.at_tip` (exit 3 with no tip) and refuses, exit 2 and naming the key: a stage `director.sign_off` does not
  list; a review point `director.review_points`, when set, does not name; SPEC-changing text whose `adr_refs` cite no
  decision of an `accepted` ADR that `operator_accepted` holds. SPEC-changing at `brief`: the task's `paths` at the
  tip name a `spec_paths` entry; at `build`, also the head's diff against the tip touches one, or the latest verdict
  lists `spec_beyond_intent`. The event also carries `delegated_from: operator` and `grant` (the block's). `--by
  director` in a product without a director is refused (exit 2).
- **Claim and close** count a delegated sign-off as the operator's only while `at_tip`'s grant still covers it (same
  checks; the refusal names the key). Close re-checks the SPEC rule against the PR's diff ∩ `spec_paths` and the
  verdict's `spec_beyond_intent`.
- **What judges a task** (close, in a product with a director): refuses a PR for which `judging_changes(tip, head)`
  names the `director` block, `spec_paths` or `adr.dir` unless the task carries a `brief` sign-off the operator gave
  (not `--by director`); refuses any other change it names; refuses a PR whose diff touches a `spec_paths` entry
  when its authority is delegated (a delegated sign-off, or `adr_refs` citing only ADRs `operator_accepted` does not
  hold) and it has neither an operator sign-off nor an operator-accepted ADR cited. A task resting on §31.1's other
  approvals is unaffected. Each refusal names the change.
- **Revoke:** `tasks sign-off <id> --revoke --stage S --by operator --words "…" [--follow-up <task_id>]` writes
  `sign_off` `revoked` (`stage`, `by`, `words`, `follow_up`; `lib.py`'s registry and the event contract's
  description). It refuses a stage with no delegated sign-off on record. A revoked sign-off no longer holds for claim
  or close. For a `done` task it requires `--follow-up` naming a `pending` task in the task log at the integration
  tip. `docs/cli/02-delivery.md`'s row shows the form.
- Tests in `tests/test_director_sign_off.py` (new), on scratch products with a local bare origin and a `director`
  block committed at the tip.

**How this fits with 0191** (on hold; its `paths` hold all of `tests/` and the SPEC): it ends ADR-0043's grace
release and touches neither sign-off nor close; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; the SPEC, for the operator to sign (ADR-0047 D4, D5; Lead rulings L1, L2, L5, L6):

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.5, the recording paragraph's first sentence:
  > The lead records each sign-off with `ccp tasks sign-off <id> --by <who> --words "…" [--stage brief|build] [--head <sha>] [--at <date>]`: a `sign_off` `recorded` event in the ledger (§23.2) with `stage`, `by`, `words` and `head`; the event's `at` is when.

  PROPOSED:
  > The lead records each sign-off with `ccp tasks sign-off <id> --by <who> --words "…" [--stage brief|build] [--head <sha>] [--at <date>]`: a `sign_off` `recorded` event in the ledger (§23.2) with `stage`, `by`, `words` and `head`; the event's `at` is when. `--by director` records the director's sign-off, given within its delegation (§3.7), as delegated: the event also carries `delegated_from: operator` and `grant`, read from the `director` block at the integration tip. Any other spelling of the director (a `--by` value that contains `director` in any case but is not exactly `director`) is refused (exit 2). The command refuses (exit 2), naming the key, a stage `director.sign_off` does not list, a task whose review point `director.review_points`, when set, does not name, and SPEC-changing text whose task's `adr_refs` cite no decision of an ADR the operator accepted (one whose `deciders` is not `director (delegated)`): at `brief`, a task whose `paths` name a `spec_paths` entry; at `build`, also one whose head's diff touches one or whose latest verdict lists `spec_beyond_intent`. The `director` block, `spec_paths`, `adr.dir`, the ADRs' frontmatter and the task's `review_point`, `paths` and `adr_refs` are read at the integration tip. Claim and close accept a delegated sign-off as the operator's while the grant at the integration tip still covers it, and name the key when it does not; close re-checks the SPEC rule against the PR's diff and the verdict's `spec_beyond_intent`. In a product with a director, close refuses a task whose PR changes the `director` block, `spec_paths` or `adr.dir` unless the operator, not the director, signed its brief, any task whose PR changes an existing ADR's `status`, `deciders`, `amends`, `supersedes` or `review_points` or adds an ADR whose `status` is not `proposed`, which happen only on the lead's record path (§6.6), any task whose PR adds a `retired` entry to the `decisions` of, or sets `superseded_by` on, an ADR whose `deciders` is not `director (delegated)` (recording a decision `built` stays allowed), and a task whose PR's diff touches a `spec_paths` entry when its authority is delegated (it carries a delegated sign-off, or its `adr_refs` cite only ADRs accepted by delegation) and it has neither a sign-off the operator gave nor an operator-accepted ADR cited; a task resting on §31.1's other approvals (an operator ruling, an accepted proposal, a plan the operator approved, or corrections) is unaffected.

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.5: none; a paragraph after the recording paragraph.

  PROPOSED:
  > The operator reverses a delegated sign-off with `ccp tasks sign-off <id> --revoke --stage <stage> --by operator --words "…" [--follow-up <task_id>]`, which the lead runs on the operator's own word (§17.9): a `sign_off` `revoked` event. It refuses (exit 2) a stage with no delegated sign-off on record. A revoked sign-off no longer holds for claim or close. For a task already `done` nothing is reverted: the command requires `--follow-up`, naming a `pending` task at the integration tip that changes what the revoked text allowed.

  The rest of §3.5 is unchanged.
- **Out:** delegated ADR acceptance and its refusals (task 5); the board's commit list (task 9); a PR's edits to
  another task's `review_point`, `paths` or `adr_refs` (the lead's and the reviewer's to catch, D3).

## dod_checks

- id: `spec-01`
  story: As the operator, §3.5 says what I signed: how a delegated sign-off is recorded, checked and reversed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0385`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`f2afab62`, with this brief): exit 1, none of the 2 PROPOSED passages found.
- id: `code-01`
  story: As the lead, I record the director's sign-off as delegated, in its one spelling, and only within the grant at the integration tip.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director_sign_off.Record.test_by_director_records_delegated_from_and_the_grant tests.test_director_sign_off.Record.test_any_other_spelling_of_the_director_is_refused tests.test_director_sign_off.Record.test_a_stage_or_review_point_the_grant_does_not_cover_is_refused_naming_the_key tests.test_director_sign_off.Record.test_spec_changing_text_needs_an_operator_accepted_adr_cited tests.test_sign_off tests.test_sign_off_beyond_intent`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 4 errors: the module does not exist (the named modules pass).
- id: `code-02`
  story: As the operator, narrowing the grant at the integration tip stops claim and close from accepting a sign-off it no longer covers.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director_sign_off.ClaimAndClose.test_claim_accepts_a_covered_delegated_sign_off tests.test_director_sign_off.ClaimAndClose.test_a_narrowed_grant_reverses_what_it_no_longer_covers tests.test_director_sign_off.ClaimAndClose.test_close_rechecks_the_spec_rule_against_the_diff_and_the_verdict tests.test_sign_off_stale_brief`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 3 errors: the module does not exist (the named module passes).
- id: `code-03`
  story: As the operator, a task's own PR cannot change what judges it.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director_sign_off.WhatJudgesATask.test_a_pr_changing_the_block_spec_paths_or_adr_dir_needs_an_operator_brief tests.test_director_sign_off.WhatJudgesATask.test_a_pr_changing_an_existing_adr_s_judging_keys_is_refused tests.test_director_sign_off.WhatJudgesATask.test_an_added_adr_must_be_proposed tests.test_director_sign_off.WhatJudgesATask.test_retiring_or_superseding_an_operator_accepted_adr_is_refused_and_built_is_not tests.test_director_sign_off.WhatJudgesATask.test_a_spec_diff_on_delegated_authority_alone_is_refused tests.test_director_sign_off.WhatJudgesATask.test_without_a_director_close_is_unchanged`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 6 errors: the module does not exist.
- id: `code-04`
  story: As the operator, I reverse a delegated sign-off, and after the merge only with a follow-up task that changes what it allowed.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director_sign_off.Revoke.test_a_revoked_sign_off_no_longer_holds tests.test_director_sign_off.Revoke.test_revoking_a_stage_with_no_delegated_sign_off_is_refused tests.test_director_sign_off.Revoke.test_after_the_merge_a_pending_follow_up_is_required tests.test_event_registry`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 3 errors: the module does not exist (the named module passes).
- id: `code-05`
  story: As a maintainer, "operator-accepted" and "changes what judges a task" are each defined once.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF '"director (delegated)"' -- ccp scripts`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director_sign_off.SingleSources.test_operator_accepted_reads_deciders tests.test_director_sign_off.SingleSources.test_judging_changes_names_each_change_between_two_revisions`.
  expect: step 1 prints 1 line, in `ccp/adr.py`; step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 1, nothing; step 2 exit 1, 2 errors: the module does not exist.

## Implementation notes

- `ccp/adr.py`: `DELEGATED_DECIDERS` and `operator_accepted(fm)`, the only place the string is written.
- `ccp/director.py`: `judging_changes(old, new)`, plus `grant_gap` (why the grant at a revision does not cover a delegated sign-off, naming the key), `close_refusals` (what a PR changes of what judges it), `spec_changing`, `operator_adr_cited`, `cited_adrs`, `delegated`. `ScopeInputs` gained an `ids` field (the ADR number parser) with a default.
- `ccp/lifecycle.py`: `sign_off` refuses any other spelling of the director, records `--by director` with `delegated_from` and `grant` (`_delegated_record`), and `--revoke` (`_revoke`). `director_gaps` is what claim and close ask after `sign_off_gaps`.
- `ccp/queue.py`: `sign_offs` replays `recorded` and `revoked`; `sign_offs_revoked` names a revoked stage (the claim message says so).
- `ccp/lib.py`, the event contract, `docs/cli/02-delivery.md`, §3.5, ADR-0047 D4 and D5 recorded `built`.
- Narrowest readings, flagged: the ADR cited must be `accepted` exactly, and the ref must cite a decision (`0047 D4`), not the ADR whole. The PR's changes to what judges it are read from the merge base of the tip and the head (the tip itself once the head holds it), so a head that is only behind the tip is not charged with the tip's changes. A merged PR's reconcile (`close` re-run) does not re-check the grant or the PR's changes: the merge stands.
- Not covered by the task's list: an ADR file deleted by a PR is not named by `judging_changes`; `tasks next` does not apply the grant re-check (claim does).

## Verification notes
- 2026-12-10 — verifier, PR #474 head `a788283` (squash `ecddfa5`): APPROVE. Passed: spec-01, code-01, code-02, code-03, code-04, code-05. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0385-a-director-sign-off-is-recorded-as-delegated-within-its-grant-and-the-operator-reverses-it.json.

