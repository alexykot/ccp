---
task_id: 0380-the-question-fold-and-open-statuses-are-ccp-s-and-answer-files-are-checked-against-their-contract
title: The question's verdict fold, the waits an answer clears and the open question statuses are ccp's, the answer and question files are checked against their contracts, and the idle hook takes the tasks it holds from ccp
status: done
kind: feature
depends_on: []
spec_refs: ["S17"]
rule_refs: ["E7", "E12"]
review_refs: ["sh-20261210T110724Z-217b#F03", "sh-20261210T110724Z-217b#F04", "sh-20261210T110724Z-217b#F05"]
review_point: R45
paths: ["ccp/lib.py", "ccp/queue.py", "ccp/schema.py", "scripts/observability/spec_maintainer.py", "plugin/hooks/runner-idle.sh", "tests/test_question_state.py", "tests/test_contract_writers.py", "tests/test_runner_idle_rotation.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0380-the-question-fold-and-open-statuses-are-ccp-s-and-answer-files-are-checked-against-their-contract

## Intent

A spec question's life is written once: which status an answer's verdict gives it, which waits an answer clears,
which question and gate statuses hold a task, and what an answer file may hold. The ledger fold, the maintainer
script and the runner's idle hook all read those from ccp, and a new answer and a new question are checked against
their contracts, so ADR-0047's director values (task 3, 0386) are added in one place each. A new answer the
contract refuses goes back to the lead with each field named and the form it expects; an answer already recorded
in a queue reads as before.

## Context (not checked)

Findings F03, F04 and F05 of the shape `sh-20261210T110724Z-217b`
(`docs/delivery/reviews/sh-20261210T110724Z-217b.md`). Preparatory task P2 of ADR-0047; it cites no decision.

The lead's ruling on the shape's Q3 (2026-12-10), verbatim:

> **Q3: (b).** The contract wins, and 0380 is `kind: feature`, citing S17 (§17.5). The fold, the waits and the held set stay behaviour-preserving. Two conditions:
> 1. **The refusal names the field and the form it expects** (for example, "answered_at: needs a UTC zone, e.g. 2026-12-10T11:00:00Z"), so a lead fixes a hand-written answer in one go. Add a dod_check that pins the message.
> 2. **Only new answers are refused.** Check every reader that validates an answer file: `process`, the board, health, `tasks check` and anything else that calls validate_answer. Only the recording of a new answer may refuse. An answer file already recorded in a queue must still read. If any reader re-validates stored answers, scope it out or add a dod_check proving that an old zone-less answer still reads.

And on `process` reporting a refused new answer (below), 2026-12-10, verbatim:

> Confirmed: `answer_refused` (errors, one send_message_to_lead action, exit 2, nothing recorded) is right, because a refusal the lead never sees is no refusal.

A feature, not a refactor: measured at `f2afab62` by running both validators on the same records, the answer contract
refuses five answer files `validate_answer` accepts today: an `answered_at` with no zone (`2026-12-10T11:00:00`) or
with a space for the `T`, an empty `project_id`, a non-string `ruling` or `files_changed` item, and `schema_version:
true`. After this task a new answer of those forms is refused, as §17.5 already says (the answer file follows
`contracts/question_answer.schema.json`, `docs/spec/02-delivery.md` at `f2afab62`: `git grep -n
'question_answer.schema' -- docs/spec` → 1 line). The fold, the waits and the held set behave as before. The refusal
says "with a zone", not "a UTC zone": the contract takes any RFC 3339 offset.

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
- Who validates an answer or question file: `git grep -n 'validate_answer\|validate_question' -- ccp scripts plugin`
  at `f2afab62`: 4 lines, the two definitions, `load_answer` (which `process` calls on every run, the
  already-answered and escalated paths included) and `cmd_raise` (on the question it has just built). No other
  reader validates one: the board's `_open_questions`, `queue.open_questions`, `report`'s question list and the idle
  hook skip answer files; `verify`'s ruling check reads only an answer's `verdict`; `ccp health` and `ccp tasks check`
  read no answer file. So `process` is the one reader that re-validates a stored answer.
- At `f2afab62`, `process` treats an answer file that fails `validate_answer` as no answer: it reports
  `waiting_on_lead` ("No answer file yet: the lead has not ruled") and drops the errors, so the lead never sees
  them.
- `ccp/schema.py`'s date-time refusal reads `<at>: '<value>' is not an RFC 3339 date-time`, with no example. `git
  grep -n 'RFC 3339 date-time' -- tests` at `f2afab62`: nothing, so no test pins it.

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
- `validate_question(q)` returns `schema.schema_errors(q, <question contract>, "question")`, plus only what the
  contract cannot say: a spec question has `class: spec` and its `route`, `raised_by`, `blocks` and `dispatch`, its
  `question_id` matches the full `sm-<yyyymmddThhmmssZ>-<4hex>` id, and nothing looks like a secret. Only `raise`
  calls it, on the question it has just built.
- `validate_answer(a, qid, *, recorded: bool = False)`. A new answer (`recorded` false) gets
  `schema.schema_errors(a, <answer contract>, "answer")` plus only what the contract cannot say: its `question_id`
  equals `qid`; `reasoning`, a resolved `ruling` and a `needs_operator` `question_for_operator` are non-blank after
  stripping; nothing looks like a secret. A recorded answer (`recorded` true) is held only to what `process` reads
  to act on it: an object, its `question_id` equal to `qid`, its `verdict` one of the contract's `verdict` values
  (read from the contract). `VERDICTS` and the hand-kept key, verdict and `answered_by` lists go.
- Every message names its field as `answer.<key>` (`answer.files_changed[0]`), or `answer` for a missing key or a
  secret, and says what it expects. `ccp/schema.py`'s date-time refusal, for every contract, becomes `<at>:
  '<value>' is not an RFC 3339 date-time with a zone, e.g. 2026-12-10T11:00:00Z`, so an answer with `answered_at`
  `2026-12-10T11:00:00` is refused with exactly `answer.answered_at: '2026-12-10T11:00:00' is not an RFC 3339
  date-time with a zone, e.g. 2026-12-10T11:00:00Z`.
- `spec_maintainer.answer_recorded(events, qid, verdict) -> bool`: the ledger holds `question` `answered` for `qid`
  at `verdict`, the test `act_on_answer` makes today as `already`, which it then calls. `load_answer` reads the
  answer's `verdict`, asks `answer_recorded` and validates with its result.
- `process`, when the answer file exists and is refused (unreadable JSON, or any message above): the outcome
  `answer_refused`, `errors` (every message) and one `send_message_to_lead` action naming the answer file and the
  errors, exit 2; the question file, its tasks' waits and the ledger are unchanged. With no answer file it goes on as
  now (`waiting_on_lead`), and a recorded answer reads as now (`already_answered`, `escalated_waiting_on_operator`).
- Tests, in `tests/test_question_state.py` (new): `TheFold`, `TheHeldSet` and `TheAnswerFile` on plain values;
  `TheProcess` runs `scripts/spec-maintainer-ask.sh process` in a temporary queue, set up as
  `tests/test_spec_maintainer_blocked.py` sets up its own.

**How this fits with 0191** (on hold; its `paths` hold all of `tests/`): it ends ADR-0043's grace release and
touches no question code; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; `tests/test_question_state.py` (new). No SPEC change (above).
- **Out:** the director's values (`needs_director`, `escalated_to`, `director_via_maintainer`, `waiting_director`:
  0386); the contracts themselves; the `steerer` aliases (`docs/ROADMAP.md`'s trigger); any rewrite or re-check of
  an answer or question file already in a queue.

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
  story: As the lead, a hand-written answer the contract refuses is refused with each field named and the form it expects, so I fix it in one go, and the checks the contract cannot express still refuse.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -n 'Mirror of contracts' -- scripts`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_question_state.TheAnswerFile.test_an_answered_at_with_no_zone_is_refused_with_the_form_it_expects tests.test_question_state.TheAnswerFile.test_each_other_form_the_contract_refuses_names_its_field tests.test_question_state.TheAnswerFile.test_a_mismatched_question_id_a_blank_reasoning_and_a_secret_are_refused tests.test_question_state.TheAnswerFile.test_a_question_of_another_class_is_refused tests.test_contract_writers`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 1 line; step 2 exit 1, 4 errors: the module does not exist (`tests.test_contract_writers` passes).
- id: `code-03`
  story: As the runner, an open question or an undecided gate holds its task through ccp's statuses, and the idle hook copies none.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF -e '("open", "escalated")' -e '("open", "waiting_operator")' -- plugin/hooks ccp/queue.py`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_question_state.TheHeldSet.test_an_open_or_escalated_question_holds_what_it_blocks tests.test_question_state.TheHeldSet.test_an_undecided_lead_gate_holds_its_task tests.test_question_state.TheHeldSet.test_an_answered_question_and_a_closed_gate_hold_nothing tests.test_runner_idle_rotation`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 3 lines; step 2 exit 1, 3 errors: the module does not exist (`tests.test_runner_idle_rotation` passes).
- id: `code-04`
  story: As the runner, process sends a refused new answer back to the lead and records nothing, and an answer already recorded in the queue still reads, zone or no zone.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_question_state.TheProcess.test_a_new_answer_the_contract_refuses_goes_back_to_the_lead_and_nothing_is_recorded tests.test_question_state.TheProcess.test_a_recorded_answer_with_no_zone_still_reads tests.test_question_state.TheProcess.test_an_escalated_question_s_recorded_answer_with_no_zone_still_waits_on_the_operator tests.test_question_state.TheAnswerFile.test_a_recorded_answer_is_held_only_to_its_question_and_verdict tests.test_spec_maintainer_blocked`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 4 errors: the module does not exist (`tests.test_spec_maintainer_blocked` passes).

## Implementation notes

- `ccp/lib.py`: `OPEN_QUESTION_STATUSES`, `ANSWER_CLEARS`, `question_fold(verdict)` and `held_tasks(questions,
  gates)` beside `OPEN_GATE_STATUSES`. The ledger's `answered` fold and `act_on_answer` apply `question_fold`;
  `queue.open_questions` reads `OPEN_QUESTION_STATUSES`. `held_tasks` skips a record that is not an object, a
  `blocks` that is not a list and a gate with no `task_id` (the hook crashed or added `None` there before).
- `ccp/schema.py`: the date-time refusal, for every contract, reads `<at>: '<value>' is not an RFC 3339 date-time
  with a zone, e.g. 2026-12-10T11:00:00Z`.
- `spec_maintainer.py`: `validate_question` is the question contract plus the contract's own spec-question clause
  (the `then` it asks of an `sm-` id: `class: spec`, `route`, `raised_by`, `blocks`, `dispatch`, the full id
  pattern), applied whatever the id and with a message the contract already gave left out, plus the secret check.
  `validate_answer(a, qid, *, recorded=False)`: a new answer is the answer contract plus `question_id == qid`,
  non-blank-after-strip `reasoning`, resolved `ruling` and needs_operator `question_for_operator` (only for a
  non-empty string, so the contract's own `minLength` message is not repeated), and the secret check; a recorded
  one is an object, `question_id == qid` and a `verdict` from the contract's enum. `VERDICTS`, `QID_RE` and the
  hand-kept lists are gone. `answer_recorded(events, qid, verdict)` is the ledger test `act_on_answer` made as
  `already`; `load_answer` returns `(None, [])` with no file, and asks it before validating.
- `process` with a refused answer file (unreadable JSON or any message): outcome `answer_refused`, `errors`, one
  `send_message_to_lead` action naming the answer file and the errors, exit 2, before anything is written.
- `plugin/hooks/runner-idle.sh`: the plane lookup moves ahead of the held set; it imports `ccp.lib` from that plane
  and takes the set from `lib.held_tasks`; with no plane whose `ccp` imports, it prints one line on stderr and
  exits 0. The configuration load further down reuses the same plane.
- Tests: `tests/test_question_state.py` (`TheFold`, `TheHeldSet`, `TheAnswerFile`, `TheProcess`), and two in
  `tests/test_runner_idle_rotation.py`: an open question holding the runner's task, and the no-plane idle.

## Verification notes
- 2026-12-10 — verifier, PR #468 head `e5fc988` (squash `bddbd26`): APPROVE. Passed: code-01, code-02, code-03, code-04. Gate: `ccp suite run --lane gate` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0380-the-question-fold-and-open-statuses-are-ccp-s-and-answer-files-are-checked-against-their-contract.json.

