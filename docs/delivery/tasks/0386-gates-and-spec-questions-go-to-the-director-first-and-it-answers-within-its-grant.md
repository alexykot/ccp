---
task_id: 0386-gates-and-spec-questions-go-to-the-director-first-and-it-answers-within-its-grant
title: In a product with a director, the lead forwards a gate (gate ask-director) or a spec question (needs_director) to the director first, records its decision or answer within the grant at the integration tip, and escalates to the operator what it cannot resolve; director is a wait reason, with §10.1's waits, §17.1-§17.10 and §23.2's reasons signed
status: done
kind: feature
depends_on: ["0384-the-director-seat-its-block-read-at-the-integration-tip-its-limited-actor-and-its-teammate-types", "0380-the-question-fold-and-open-statuses-are-ccp-s-and-answer-files-are-checked-against-their-contract"]
spec_refs: ["S10", "S17", "S23"]
adr_refs: ["0047 D2", "0047 D6a"]
rule_refs: ["E7", "E12"]
review_point: R45
paths: ["scripts/observability/team.py", "scripts/team.sh", "scripts/observability/spec_maintainer.py", "ccp/gateledger.py", "ccp/lib.py", "ccp/queue.py", "ccp/director.py", "contracts/escalation.schema.json", "contracts/task.schema.json", "contracts/question.schema.json", "contracts/question_answer.schema.json", "contracts/observability_event.schema.json", "docs/spec/02-delivery.md", "docs/spec/04-observability.md", "docs/cli/02-delivery.md", "plugin/skills/spec-maintainer/SKILL.md", "tests/test_director_escalation.py", "tests/test_question_state.py", "tests/test_team_hosting.py", "tests/test_gate_ledger.py", "tests/test_wait_reasons.py"]
clashes_with: ["0191-the-grace-release-ends"]
sign_off: brief
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0386-gates-and-spec-questions-go-to-the-director-first-and-it-answers-within-its-grant

## Intent

In a product with a director, what the lead would have brought to the operator goes to the director first: a gate
by `gate ask-director`, a spec question by the verdict `needs_director`. The lead records the director's decision or
answer as the director's, with the grant, only when the grant at the integration tip turns that authority on and
never for a class the operator keeps; what the director cannot resolve the lead escalates to the operator as today.
A task held by the director waits on `director`, which every reader of waits and open questions knows. Without a
director block, nothing changes.

## Context (not checked)

ADR-0047 task 3 (D2, D6a). The ADR is 127 KB: read only these parts of `docs/adr/0047-the-director-seat.md`:
`### D2` and `### D6a` with their SPEC changes; in `### D3`, **What the operator keeps**; Lead ruling L7. The passages
below are copied from the ADR verbatim, but for §10.1's: D2 makes `director` a wait reason and §10.1 lists every one
("Only these names are read"), but the ADR drafted no §10.1 text, so that passage is the lead's (the review of the
shape's PR, 2026-12-10), signed with this brief. Its gloss cites §17.5, whose `needs_director` row sets the wait,
and §17.9, whose `gate ask-director` row sets it.

0384 gives `director.at_tip` and the block; 0380 gives `lib.question_fold`, `ANSWER_CLEARS`,
`OPEN_QUESTION_STATUSES` and `lib.held_tasks`, so each status and wait below is added in one place; 0379 gives
`lib.LEAD_ONLY` and the one guard. At `f2afab62`: `lib.OPEN_GATE_STATUSES = ("open", "waiting_operator")`;
`team.py`'s `GATE_CLASSES` holds `spend`, `credential` and `reauth` among others; `lib.WAIT_REASONS` has no
`director`.

**Ruled.**
- **Gates** (`scripts/observability/team.py`, `ccp/gateledger.py`, `scripts/team.sh`'s usage):
  - `gate ask-director <id>`, the lead's (`lib.LEAD_ONLY` and docs/cli's Who column gain it): refused (exit 2) in a
    product without a director, and for a gate whose class `lib.OPERATOR_GATE_CLASSES` (new: `spend`, `credential`,
    `reauth`, the classes no delegation covers) holds, naming `gate ask-operator`. It sets the file `waiting_director`
    and the task's `waiting_on` `director`, and records `gate`/`escalated` with `to: director`.
  - `gate decide <id> … --by director`: only on a `waiting_director` gate; it reads `director.at_tip` (exit 3 with
    no tip) and is refused (exit 2, naming the key) when `director.gates` is off or the class is in
    `OPERATOR_GATE_CLASSES`. It records `decided_by: director_via_design_seat` and `authority`, the grant.
  - `gate ask-operator` on a `waiting_director` gate moves it on as from `open`. `gate status` exits 3 on
    `waiting_director`. `OPEN_GATE_STATUSES` gains `waiting_director`, and `lib.held_tasks` holds a gate in it.
  - `contracts/escalation.schema.json` gains the status, `to: director` and `decided_by: director_via_design_seat`.
- **Spec questions** (`scripts/observability/spec_maintainer.py`, `ccp/lib.py`):
  - The verdict `needs_director`, with `question_for_director` (non-blank, as `question_for_operator`), refused in
    a product without a director. `lib.question_fold` gives `{"status": "escalated", "escalated_to": "director"}`
    for it and `escalated_to: operator` for `needs_operator`; an `escalated` question without `escalated_to` reads
    as `operator`. It moves the blocked tasks to `waiting_on=director` and records `question`/
    `forwarded_to_director` (`question_id`, `blocks`). `process` accepts a later answer to it, as to an open
    question.
  - The director's answer: a `resolved` answer with `answered_by: director_via_maintainer` and `grant`, refused
    (exit 2, naming the key) unless `director.spec_answers` is on at the tip; it records `question`/
    `resolved_by_director` (`question_id`, `commit_sha`, `grant`), and the fold sets `answered` with verdict
    `resolved`. When the director cannot resolve it, the lead rewrites the answer as `needs_operator`, as today.
  - `contracts/question.schema.json` gains `escalated_to` (`director`, `operator`);
    `contracts/question_answer.schema.json` gains the verdict, `question_for_director`, the `answered_by` value and
    `grant`; `lib.py`'s event registry and the event contract gain the two ops.
  - `lib.py`'s question event fold (the `answered`, `escalated` and `resolved_by_operator` branches at
    `f2afab62`). `answered` applies `question_fold` to its verdict and, on each escalating one, sets `escalated_to`
    from it: `needs_director` → `director`, `needs_operator` → `operator`. At `f2afab62` `process` records one `answered` per
    verdict and never `escalated` (`act_on_answer`), so a question that went to the director and then to the
    operator folds to `escalated_to: operator`, as §17.3's PROPOSED says, only because the second `answered`
    overwrites the first. `escalated` sets `status: escalated`, `escalated_to: operator` (and the verdict
    `needs_operator` when none is set, as today); `forwarded_to_director` (new) sets `status: escalated`,
    `escalated_to: director` (D2); `resolved_by_director` (new) sets `status: answered`, verdict `resolved`, as
    `resolved_by_operator` does. `Questions.test_needs_operator_after_the_director_escalates_to_the_operator` reads
    `escalated_to` from the ledger fold (`lib`'s fold over the recorded events), not from the question file.
- **The wait:** `lib.WAIT_REASONS` gains `director`; `ANSWER_CLEARS` gains it, so an answer clears it;
  `contracts/task.schema.json`'s `waiting_on` enum gains it (`tests.test_wait_reasons` holds that enum equal to
  lib's table). §10.1 lists it, with its gloss. It is not a §3.6 trigger. The board's blocker kind for it is task 9's.
- The spec-maintainer skill names `needs_director` and when to use it (§17.2).
- Tests in `tests/test_director_escalation.py` (new).

**How this fits with 0191** (on hold; its `paths` hold all of `tests/` and the SPEC): it ends ADR-0043's grace
release and touches neither gates nor questions; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; the SPEC, for the operator to sign (ADR-0047 D2, D6a; Lead ruling L7):

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.1, its fourth sentence:
  > Whatever needs the operator is raised in the lead's session (§17.10), and on a trigger of §3.6 reaches the product's notify channel too.

  PROPOSED:
  > Whatever needs the operator is raised in the lead's session (§17.10), and on a trigger of §3.6 reaches the product's notify channel too. In a product with a director (§2.7), the lead forwards it to the director first; what the director cannot resolve within its delegation (§3.7) it tells the lead, which records the escalation to the operator, and the director dispatches the notice (§3.6). A class §3.7 keeps for the operator the lead escalates at once.

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.2, after the table:
  > Only the spec maintainer may return `needs_operator`; seats never contact the operator about spec questions.

  PROPOSED:
  > Only the spec maintainer may return `needs_operator` or, in a product with a director, `needs_director`; seats never contact the operator about spec questions. With a director, the spec maintainer returns `needs_director` for what it would have returned `needs_operator`, except a question in a class §3.7 keeps for the operator; when the director tells it it cannot resolve a question, it rewrites the answer as `needs_operator`. The director's one contact with the operator about a spec question is the `decision` notice it dispatches (§3.6).

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.3, the question file's `status`:
  > `raised_by`, `route` (`spec_maintainer`), `status` (`open`, `answered`, `escalated`),

  PROPOSED:
  > `raised_by`, `route` (`spec_maintainer`), `status` (`open`, `answered`, `escalated`), `escalated_to` (with `escalated`: `director` after `needs_director`, `operator` after `needs_operator`; absent reads as `operator`),

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.5, the verdict table: three rows; a fourth row after them.

  PROPOSED:
  > | `needs_director` | `reasoning`, `question_for_director` | Moves the blocked tasks to `waiting_on=director`, sets the question `escalated` with `escalated_to: director`, and prints `wait_for_lead`; `process` accepts a later answer to it, as to an open question |

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.5, the `answered_by` sentence:
  > `answered_by` is `spec_maintainer`, or `operator_via_maintainer` after the operator rules.

  PROPOSED:
  > `answered_by` is `spec_maintainer`, `director_via_maintainer` after the director rules within its delegation (§3.7; the answer also carries `grant`, and `process` refuses it when `director.spec_answers` is off), or `operator_via_maintainer` after the operator rules.

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.6: none; a sentence at the end of the section.

  PROPOSED:
  > A `needs_director` question the director resolves is recorded the same way, with `answered_by: director_via_maintainer` and `question`/`resolved_by_director`.

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.8, the event table's last row (the proposal keeps that row and adds two after it):
  > | `question` | `resolved_by_operator` | `question_id`, `commit_sha` |

  PROPOSED:
  > | `question` | `resolved_by_operator` | `question_id`, `commit_sha` |
  > | `question` | `forwarded_to_director` | `question_id`, `blocks` |
  > | `question` | `resolved_by_director` | `question_id`, `commit_sha`, `grant` |

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.8, the waits sentence:
  > `waiting_on` is `spec_maintainer` while a question is open and `operator_decision` once escalated, `detail` naming the `question_id`; both are blocker kinds.

  PROPOSED:
  > `waiting_on` is `spec_maintainer` while a question is open, `director` once forwarded to the director, and `operator_decision` once escalated, `detail` naming the `question_id`; all three are blocker kinds.

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.9, the gate command table: there is no `ask-director` row; the row goes before `gate ask-operator`.

  PROPOSED:
  > | `gate ask-director <id>` | lead | file `waiting_director`; `waiting_on=director`; `gate`/`escalated` with `to: director` |

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.9, the `gate decide` row:
  > `decided_by` (`design_seat`, or `operator_via_design_seat` after `ask-operator`)

  PROPOSED:
  > `decided_by` (`design_seat`, `director_via_design_seat` with `--by director` after `ask-director`, or `operator_via_design_seat` after `ask-operator`)

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.9, the `gate status` row:
  > | `gate status <id>` | runner | exit 0 approved, 3 open or waiting on the operator, 4 refused |

  PROPOSED:
  > | `gate status <id>` | runner | exit 0 approved, 3 open or waiting on the director or the operator, 4 refused |

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.10, its first sentence:
  > Whatever needs the operator is raised in the lead's session: the runner's question or gate reaches the lead through the mailbox, and the lead asks the operator or decides it (§17.9).

  PROPOSED:
  > Whatever needs the operator is raised in the lead's session: the runner's question or gate reaches the lead through the mailbox, and the lead asks the operator or decides it (§17.9). In a product with a director, the lead forwards it to the director first and records the hand-off (`gate ask-director`, `needs_director`); the director decides within its delegation (§3.7), or tells the lead it cannot, and the lead records the escalation (`gate ask-operator`, `needs_operator`) and the director dispatches the notice (§3.6). A class §3.7 keeps for the operator the lead escalates at once.

  CURRENT (`docs/spec/04-observability.md` at `f2afab62`), §23.2, the `waiting_on` `set` row's reasons:
  > `reason` (`quota`, `reauth`, `operator_decision`, `runner`, `spec_maintainer`, `design_seat`, `null-class`, `operator_step`; `steerer` only in older ledgers)

  PROPOSED:
  > `reason` (`quota`, `reauth`, `operator_decision`, `runner`, `spec_maintainer`, `design_seat`, `director`, `null-class`, `operator_step`; `steerer` only in older ledgers)

- **For the operator to sign** (the lead's text, not the ADR's; D2):

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §10.1, the runtime waits and their glosses:
  > **Runtime waits** (`waiting_on`): `null` | `runner` | `steerer` | `spec_maintainer` | `quota` | `reauth` | `operator_decision` | `operator_step` | `design_seat`. `spec_maintainer`: an open spec question lists the task (§17.3). `operator_decision`: something waits on the operator. `operator_step`: a step only the operator's machine can run (§15.8). `design_seat`: an open gate (§17.9). `steerer` is read for older queues.

  PROPOSED:
  > **Runtime waits** (`waiting_on`): `null` | `runner` | `steerer` | `spec_maintainer` | `quota` | `reauth` | `operator_decision` | `operator_step` | `design_seat` | `director`. `spec_maintainer`: an open spec question lists the task (§17.3). `operator_decision`: something waits on the operator. `operator_step`: a step only the operator's machine can run (§15.8). `design_seat`: an open gate (§17.9). `director`: a gate or spec question forwarded to the director (§17.5, §17.9). `steerer` is read for older queues.

  The rest of §10.1, §17 and §23.2 is unchanged.
- **Out:** who dispatches the `decision` notice (0387); the board's `director` blocker kind and marks (task 9);
  delegated ADR acceptance (task 5).

## dod_checks

- id: `spec-01`
  story: As the operator, §10.1, §17 and §23.2 say what I signed: blockers go to the director first, it decides only within its grant, and its wait is listed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0386`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`f2afab62`, with this brief): exit 1, none of the 14 PROPOSED passages found.
- id: `code-01`
  story: As the lead, I forward a gate to the director and record its decision within the grant, and a class the operator keeps never goes to it.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director_escalation.Gates.test_ask_director_sets_waiting_director_and_the_wait tests.test_director_escalation.Gates.test_decide_by_director_records_the_grant tests.test_director_escalation.Gates.test_decide_by_director_is_refused_when_gates_is_off tests.test_director_escalation.Gates.test_a_kept_class_is_refused tests.test_director_escalation.Gates.test_gate_status_reads_waiting_director_as_open tests.test_gate_ledger tests.test_team_hosting.TestGates tests.test_cli_reference`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 5 errors: the module does not exist (the named modules pass).
- id: `code-02`
  story: As the lead, a spec question I forward to the director stays open for its answer, and its answer records only when the grant allows it.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director_escalation.Questions.test_needs_director_escalates_to_the_director_and_waits tests.test_director_escalation.Questions.test_process_accepts_a_later_answer tests.test_director_escalation.Questions.test_a_director_answer_records_resolved_by_director tests.test_director_escalation.Questions.test_a_director_answer_is_refused_when_spec_answers_is_off tests.test_director_escalation.Questions.test_needs_operator_after_the_director_escalates_to_the_operator tests.test_team_hosting.TestTeamLeadQuestions tests.test_spec_maintainer_blocked`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 5 errors: the module does not exist (the named modules pass).
- id: `code-03`
  story: As a maintainer, the fold, the open statuses and the wait reasons each know the director in one place, and a task the director holds is not ready.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director_escalation.TheFold.test_escalated_without_escalated_to_reads_as_operator tests.test_director_escalation.TheFold.test_a_task_the_director_holds_is_not_ready tests.test_question_state tests.test_wait_reasons tests.test_runner_idle_rotation tests.test_event_registry tests.test_contract_writers`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 3 errors: the two tests' module and `tests.test_question_state` (0380's) do not exist (the other modules pass).

## Implementation notes

- `ccp/lib.py`: `director` in `WAIT_REASONS` and `ANSWER_CLEARS`; `waiting_director` in `OPEN_GATE_STATUSES`; `OPERATOR_GATE_CLASSES`; `ESCALATING_VERDICTS`; `question_fold` gives `escalated_to` for `needs_director` and `needs_operator`; `fold_question` (applies it and drops a stale `escalated_to`) and `escalated_to` (absent reads as `operator`) are the two helpers the fold and `process` share; the ledger fold handles `forwarded_to_director` and `resolved_by_director`; the registry and `ccp.lib.LEAD_ONLY` gain the ops and `gate ask-director`.
- `ccp/director.py`: `at_tip` takes the queue root when the caller has it; `has_director(q)` and `grant_for(q, key)` read the block (the loaded plane.json, and at the tip for the grant).
- `ccp/gateledger.py`: `ask_director`, `by_director`, `kept`; `decision` takes `by == "director"` with the grant.
- `scripts/observability/team.py`: `gate ask-director`, `gate decide --by director`; the `gate`/`decided` event now carries the recorded `authority`.
- `scripts/observability/spec_maintainer.py`: `needs_director`, `director_refusals`, `accepts`.
- Open points, narrowest rule taken: `ask-director` and `needs_director` ask for a `director` block in the product's loaded plane.json (not the tip; only the authorities of `gate decide --by director` and a director answer read the tip); `ask-director` goes only to an `open` gate; with `--by director` the recorded `authority` is the grant and a given `--authority` follows it after `; `; `resolved_by_director` records the grant (fix round 1: an answer whose `grant` differs from the tip's `director.grant` is refused, exit 2, naming `answer.grant`, so the recorded grant is the one the tip holds); the contract holds a `director_via_maintainer` answer to verdict `resolved` and a `grant`; a question escalated to the operator takes no `needs_director` answer; a recorded director answer is not re-judged against the grant.
- The tests of `tests/test_question_state.py` and `tests/test_lead_records.py` that pinned the old fold and the lead-only list are updated.
- Fix round 1: `team.py` used a quote inside an f-string's braces (Python 3.12 only; the floor is 3.9), now `g['authority']`; every changed .py file compiles under `/usr/bin/python3`. `director_refusals` refuses an answer whose `grant` is not the tip's. `open_refs`' docstring says an escalated question may be the director's.
- Fix round 2: `director_refusals` takes the question and refuses a new `director_via_maintainer` answer (none recorded yet) unless the question is `escalated_to: director` (exit 2, naming `answer.answered_by`, "not forwarded to the director"), as `gate decide --by director` needs a `waiting_director` gate; an open question and one sent straight to the operator no longer take a director's answer.

## Verification notes
- 2026-12-10 — verifier, PR #473 head `d3680b9` (squash `19923a4`): APPROVE. Passed: spec-01, code-01, code-02, code-03. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0386-gates-and-spec-questions-go-to-the-director-first-and-it-answers-within-its-grant.json.

