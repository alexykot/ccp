---
task_id: 0380-the-question-fold-and-open-statuses-are-ccp-s-and-answer-files-are-checked-against-their-contract
title: The question's verdict fold, the waits an answer clears and the open question statuses are ccp's, the answer and question files are checked against their contracts, and the idle hook takes the tasks it holds from ccp
status: pending
kind: feature
depends_on: []
spec_refs: ["S17"]
rule_refs: ["E7", "E12"]
review_refs: ["sh-20261210T110724Z-217b#F03", "sh-20261210T110724Z-217b#F04", "sh-20261210T110724Z-217b#F05"]
review_point: R45
paths: ["ccp/lib.py", "ccp/queue.py", "scripts/observability/spec_maintainer.py", "plugin/hooks/runner-idle.sh", "tests/test_question_state.py", "tests/test_contract_writers.py", "tests/test_runner_idle_rotation.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0380-the-question-fold-and-open-statuses-are-ccp-s-and-answer-files-are-checked-against-their-contract

## Intent

A spec question's life is written once: which status an answer's verdict gives it, which waits an answer clears,
which question and gate statuses hold a task, and what an answer file may hold. The ledger fold, the maintainer
script and the runner's idle hook all read those from ccp, and the answer and question files are checked against
their contracts, so ADR-0047's director values (task 3, 0386) are added in one place each.

## Context (not checked)

Findings F03, F04 and F05 of the shape `sh-20261210T110724Z-217b`
(`docs/delivery/reviews/sh-20261210T110724Z-217b.md`). Preparatory task P2 of ADR-0047; it cites no decision.

A feature, not a refactor: measured at `f2afab62` by running both validators on the same records, the answer
contract refuses five answer files `validate_answer` accepts today: an `answered_at` with no zone
(`2026-12-10T11:00:00`) or with a space for the `T`, an empty `project_id`, a non-string `ruling` or
`files_changed` item, and `schema_version: true`. After this task they are refused, as §17.5 already says (the
answer file follows `contracts/question_answer.schema.json`, `docs/spec/02-delivery.md` at `f2afab62`: `git grep -n
'question_answer.schema' -- docs/spec` → 1 line). Everything else behaves as before.

Measured at `f2afab62`:
- The fold: `git grep -nF 'q["status"] = "escalated" if' -- ccp scripts` at `f2afab62`: 2 lines, `ccp/lib.py`'s
  `answered` fold and `spec_maintainer.py`'s `act_on_answer`.
- The waits an answer clears: `git grep -nF '("spec_maintainer", "operator_decision", "steerer"' -- scripts` at
  `f2afab62`: 2 lines, `act_on_answer` (with `"quota"`) and the already-answered path (without).
- The open statuses: `git grep -nF -e '("open", "escalated")' -e '("open", "waiting_operator")' -- ccp
  plugin/hooks` at `f2afab62`: 4 lines: `ccp/lib.py`'s `OPEN_GATE_STATUSES`, `ccp/queue.py`'s `open_questions`, and
  `plugin/hooks/runner-idle.sh`'s question and gate checks.
- `scripts/observability/spec_maintainer.py`'s `validate_answer` docstring: "Mirror of
  contracts/question_answer.schema.json (no jsonschema dependency)"; `ccp/schema.py`'s `schema_errors` is the
  plane's one checker. No test pins a validator message (`git grep -n 'validate_answer\|validate_question' --
  tests` at `f2afab62`: 1 line, `tests/test_contract_writers.py`'s round trip).
- The idle hook already imports `ccp` from the plane `ccp where` names, for the configuration.

**Ruled.**
- `ccp/lib.py`: `question_fold(verdict) -> dict[str, str]`, the keys an answer's verdict sets on the question:
  `{"status": "escalated"}` for `needs_operator`, `{"status": "answered"}` for any other. The ledger's `answered`
  fold and `act_on_answer` both apply it. (Task 3 adds `escalated_to` for `needs_director` there.)
- `ccp/lib.py`: `ANSWER_CLEARS = ("spec_maintainer", "operator_decision", "steerer")`, the waits an answer
  clears; `act_on_answer` passes `ANSWER_CLEARS + ("quota",)`, the already-answered path `ANSWER_CLEARS`, as now.
- `ccp/lib.py`: `OPEN_QUESTION_STATUSES = ("open", "escalated")`, read by `queue.open_questions`; and
  `held_tasks(questions, gates) -> set[str]`, plain values in and out: each `blocks` entry of a question whose
  status is in `OPEN_QUESTION_STATUSES`, and the `task_id` of each gate `to: design_seat` whose status is in
  `OPEN_GATE_STATUSES`.
- `plugin/hooks/runner-idle.sh` reads the question and gate files as now and takes the held set from
  `lib.held_tasks`, imported from the plane it already imports `config` from, before the readiness loop. When no
  plane imports, it lets the runner idle (exit 0, a line on stderr), as it does for any error it cannot judge.
- `validate_answer(a, qid)` and `validate_question(q)` return `schema.schema_errors` on their contracts, plus only
  what a contract cannot say: the answer's `question_id` equals the question's, and matches the full
  `sm-<yyyymmddThhmmssZ>-<4hex>` id; `reasoning`, a resolved `ruling` and a `needs_operator`
  `question_for_operator` are non-blank after stripping; a spec question has `class: spec` and its `route`,
  `raised_by`, `blocks` and `dispatch`; nothing looks like a secret. `VERDICTS` and the hand-kept key, verdict
  and `answered_by` lists go.
- Tests, in `tests/test_question_state.py` (new), on plain values: `TheFold`, `TheHeldSet`, `TheAnswerFile`.

**How this fits with 0191** (on hold; its `paths` hold all of `tests/`): it ends ADR-0043's grace release and
touches no question code; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; `tests/test_question_state.py` (new). No SPEC change (above).
- **Out:** the director's values (`needs_director`, `escalated_to`, `director_via_maintainer`, `waiting_director`:
  0386); the contracts themselves; the `steerer` aliases (`docs/ROADMAP.md`'s trigger).

## dod_checks

- id: `code-01`
  story: As a maintainer, an answer's verdict folds to a status in one ccp function, and the waits an answer clears are one constant.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF 'q["status"] = "escalated" if' -- ccp scripts`.
    2. Run `git grep -nF '("spec_maintainer", "operator_decision", "steerer"' -- scripts`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_question_state.TheFold.test_needs_operator_escalates_and_every_other_verdict_answers tests.test_question_state.TheFold.test_an_answer_clears_the_maintainer_operator_and_steerer_waits tests.test_spec_maintainer_blocked`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1); step 3 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 2 lines; step 2 exit 0, 2 lines; step 3 exit 1, 2 errors: the module does not exist (`tests.test_spec_maintainer_blocked` passes).
- id: `code-02`
  story: As the lead, an answer file the contract refuses is refused, and the checks the contract cannot express still refuse.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -n 'Mirror of contracts' -- scripts`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_question_state.TheAnswerFile.test_an_answered_at_with_no_zone_is_refused tests.test_question_state.TheAnswerFile.test_a_mismatched_question_id_a_blank_reasoning_and_a_secret_are_refused tests.test_question_state.TheAnswerFile.test_a_question_of_another_class_is_refused tests.test_contract_writers`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 1 line; step 2 exit 1, 3 errors: the module does not exist (`tests.test_contract_writers` passes).
- id: `code-03`
  story: As the runner, an open question or an undecided gate holds its task through ccp's statuses, and the idle hook copies none.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF -e '("open", "escalated")' -e '("open", "waiting_operator")' -- plugin/hooks ccp/queue.py`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_question_state.TheHeldSet.test_an_open_or_escalated_question_holds_what_it_blocks tests.test_question_state.TheHeldSet.test_an_undecided_lead_gate_holds_its_task tests.test_question_state.TheHeldSet.test_an_answered_question_and_a_closed_gate_hold_nothing tests.test_runner_idle_rotation`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 3 lines; step 2 exit 1, 3 errors: the module does not exist (`tests.test_runner_idle_rotation` passes).

## Implementation notes

## Verification notes
