---
task_id: 0382-the-rotation-hand-off-and-the-draft-verdict-go-to-the-task-s-progress-area-never-to-work-json
title: A runner being rotated writes its hand-off to progress/<task_id>/handoff.md, never work.json, and the verifier drafts its verdict at progress/<task_id>/verdict.json, with §10.2, §23.7 and the runner definition's lines signed
status: done
kind: feature
depends_on: []
spec_refs: ["S10", "S23"]
adr_refs: ["0047 The rotation hand-off"]
review_refs: ["sh-20261210T110724Z-217b#F08"]
review_point: R45
paths: ["docs/spec/02-delivery.md", "docs/spec/04-observability.md", "plugin/agents/delivery-runner.md", "templates/prompts/verify.md", "ccp/lifecycle.py", "scripts/observability/team.py", "tests/test_rotation_handoff.py", "tests/test_plane_workers_run_head.py"]
clashes_with: ["0191-the-grace-release-ends", "0383-the-harness-probes-and-a-headless-child-s-session-id-recorded-before-its-launch"]
sign_off: brief
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0382-the-rotation-hand-off-and-the-draft-verdict-go-to-the-task-s-progress-area-never-to-work-json

## Intent

A runner due for rotation is told, everywhere, to leave a hand-off for the task it holds in that task's progress
area, which the fresh runner reads and removes; no text tells it to write `work.json`, which only `ccp` writes. The
verifier drafts its verdict in the same area before `ccp verify record` reads it. The SPEC, the runner definition,
the verify prompt and ccp's own messages say the same.

## Context (not checked)

Finding F08 of the shape `sh-20261210T110724Z-217b` (`docs/delivery/reviews/sh-20261210T110724Z-217b.md`), and
preparatory task P4 of ADR-0047, carved out of its task 8. It cites the ADR by a section anchor, so the ADR's shape
applies and no decision's `requires` closure is pulled in. Read only these parts of
`docs/adr/0047-the-director-seat.md`: D10's paragraph **The rotation hand-off** and its SPEC changes after it (the
§10.2, runner definition and §23.7 passages), and Lead ruling L13. The passages below are copied from the ADR
verbatim, but for §23.7's PROPOSED, of which this task carries the first two sentences. The lead's ruling on the
shape's Q2 (2026-12-10), verbatim:

> **Q2: the split, as you recommend.** 0382 lands the first two sentences verbatim, and 8b adds the third along with the hook. Record it in the shaping record's task graph, so that 8b's text, written at RP2, includes it.

The contradiction predates the ADR, in every product: §10.2 item 4 and the runner definition's "Your rotation is
due" tell a runner being rotated to write `work.json`, while the definition's tools line says it never edits
`work.json` by hand, and no command writes it for the runner. ADR-0047's hook (task 8b) will refuse a model's write
of `work.json`; this task moves the hand-off first, so nothing the hook refuses is ever asked for.

Measured at `f2afab62`: `` git grep -nF -e 'write work.json and' -e 'write work.json, report' -e 'write `work.json`, and' -- ccp scripts plugin templates ``
gives 3 lines: `ccp/lifecycle.py:184` (claim's refusal when rotation is due), `scripts/observability/team.py:746`
(the drain message of `team.sh runner stop --drain`) and `plugin/agents/delivery-runner.md:331`; `ccp/queue.py:378`'s
"must not write work.json itself" is about `edit`, not the hand-off.
`templates/prompts/verify.md:50` tells the verifier to run `verify record <file>` and names no place for the file.

**Ruled.**
- Claim's refusal (`ccp/lifecycle.py`, rotation due) ends: "… It takes no new task until the lead rotates it
  (`<rotate>`): finish the current phase, write a hand-off for any task you hold to
  `$QUEUE_ROOT/progress/<task_id>/handoff.md` and ask the lead to rotate you (SPEC §10.2)".
- The drain message (`scripts/observability/team.py`, `runner stop --drain`): "Drain: finish the phase in flight,
  write a hand-off for the task you hold to $QUEUE_ROOT/progress/<task_id>/handoff.md, report, then stop."
- `templates/prompts/verify.md:50` becomes: "Draft your verdict with Write at
  `{{queue_root}}/progress/{{task_id}}/verdict.json`, then record it with `QUEUE_ROOT={{queue_root}} {{ccp}} verify
  record {{queue_root}}/progress/{{task_id}}/verdict.json`: it validates …" (the rest of the line unchanged). It is not
  SPEC text and needs no signature. `tests/test_plane_workers_run_head.py`'s `RenderedPrompt` assertion on `verify
  record <file>` changes to the rendered path; no other test expectation changes.
- New tests in `tests/test_rotation_handoff.py`: `TheHandOff.test_a_claim_refused_for_rotation_names_the_hand_off`
  and `TheHandOff.test_a_drain_asks_for_the_hand_off` (each message names `handoff.md` and not `work.json`);
  `TheDraftVerdict.test_the_verify_prompt_names_the_draft_path` (`ccp prompt verify` renders
  `<queue>/progress/<task_id>/verdict.json` in the `verify record` command).
- Nothing in ccp reads or removes `handoff.md`: the fresh runner does, as its definition says.

**How this fits with 0191** (on hold; its `paths` hold all of `tests/` and the SPEC): it ends ADR-0043's grace
release and touches neither §10.2 nor §23.7; recorded as a clash, so the two run one at a time. **With 0383:** both
add rows to §23.7's table; recorded as a clash. Whichever lands second places its rows so that the table reads
hand-off, draft verdict, headless launch record, after the `progress/<id>/<phase>-report.md` row.

## Scope

- **In:** the files in `paths`, the passages below among them.
- **For the operator to sign** (ADR-0047, D10's rotation hand-off; Lead ruling L13), in the SPEC and the runner
  definition:

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §10.2, item 4, "Rotate":
  > The runner finishes the current phase, writes `work.json` and asks the lead to rotate it, as it also may sooner when its context gets heavy.

  PROPOSED:
  > The runner finishes the current phase, writes a hand-off for any task it holds to `QUEUE_ROOT/progress/<task_id>/handoff.md` (`work.json` is written only through ccp, §23.7), and asks the lead to rotate it, as it also may sooner when its context gets heavy. The fresh runner reads the hand-off when it resumes the task, and then removes it.

  CURRENT (`plugin/agents/delivery-runner.md` at `f2afab62`), the runner definition, "Your tools are `ccp`":
  > Each command does the step **and** records it (events, the run, the queue files), so you never edit `work.json`, `tasks/<id>.json`, `progress/` or the event log by hand, never write a worker prompt yourself, and never copy a worker's report into the health log.

  PROPOSED:
  > Each command does the step **and** records it (events, the run, the queue files), so you never edit `work.json`, `tasks/<id>.json`, a task's phase file `progress/<task_id>.json` or the event log by hand, never write a worker prompt yourself, and never copy a worker's report into the health log. Your drafts and your rotation hand-off under `progress/<task_id>/` are yours to write.

  CURRENT (`plugin/agents/delivery-runner.md` at `f2afab62`), the runner definition, "Your rotation is due":
  > Finish the current phase, write `work.json`, and ask the lead to rotate you, as you may sooner when your context feels heavy.

  PROPOSED:
  > Finish the current phase, write a hand-off for any task you hold to `$QUEUE_ROOT/progress/<task_id>/handoff.md`, and ask the lead to rotate you, as you may sooner when your context feels heavy.

  CURRENT (`plugin/agents/delivery-runner.md` at `f2afab62`), the runner definition's loop, step 1, "Resume first":
  > If a task is mid-flight, pick it up at its recorded `phase`, after reading its `progress/<task_id>/*-report.md` files: a report may have arrived after the last runner stopped.

  PROPOSED:
  > If a task is mid-flight, pick it up at its recorded `phase`, after reading its `progress/<task_id>/handoff.md`, if there is one (remove it once you have read it), and its `progress/<task_id>/*-report.md` files: a report may have arrived after the last runner stopped.

  CURRENT (`docs/spec/04-observability.md` at `f2afab62`), §23.7, its first sentence (the proposal is D10's first two sentences; its third, the hook's refusal, is task 8b's):
  > `ccp` writes the queue files, called by the runner and, for its own report, by each worker.

  PROPOSED:
  > `ccp` writes the queue files, called by the runner and, for its own report, by each worker. A seat writes with Write only these: the lead's answer files (`questions/*.answer.json`), which `process` records; and, under `progress/<task_id>/`, each worker's report, which `ccp report` records, and the runner's and the verifier's drafts, the rotation hand-off and the draft verdict among them.

  CURRENT (`docs/spec/04-observability.md` at `f2afab62`), §23.7, the table of queue-file writers: none; two rows after `progress/<id>/<phase>-report.md`'s (D10's rows for the hand-off and the verifier's draft; the table's header is unchanged).

  PROPOSED:
  > | `progress/<task_id>/handoff.md`, the rotation hand-off (§10.2) | the runner being rotated, with Write; the fresh runner reads it and removes it |
  > | `progress/<task_id>/verdict.json`, the verifier's draft verdict | the verifier, with Write, before `ccp verify record` reads it into `verification/<id>.json` |

  The rest of §10.2, §23.7 and the runner definition is unchanged.
- **Out:** §23.7's third sentence, the hook's refusal of every other queue file (task 8b); the hook itself; §23.7's
  row for the headless launch record (0383); any ccp read or removal of `handoff.md`.

## dod_checks

- id: `spec-01`
  story: As the operator, §10.2, §23.7 and the runner definition say what I signed: the hand-off goes to the task's progress area.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0382`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`f2afab62`, with this brief): exit 1, none of the 6 PROPOSED passages found.
- id: `code-01`
  story: As a runner due for rotation or being drained, ccp tells me to write a hand-off for my task to its progress area, never work.json.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `` git grep -nF -e 'write work.json and' -e 'write work.json, report' -e 'write `work.json`, and' -- ccp scripts plugin templates ``.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_rotation_handoff.TheHandOff tests.test_rotation tests.test_team_hosting.TestRunner`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 3 lines; step 2 exit 1, 1 error: the module does not exist (the other two pass).
- id: `code-02`
  story: As the verifier, my prompt names where I draft my verdict, which `ccp verify record` then reads.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF 'progress/{{task_id}}/verdict.json' -- templates/prompts/verify.md`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_rotation_handoff.TheDraftVerdict tests.test_plane_workers_run_head tests.test_sign_off_beyond_intent`.
  expect: step 1 prints 1 line; step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 1, nothing; step 2 exit 1, 1 error: the module does not exist (the other two pass).

## Implementation notes

- §10.2 item 4, §23.7's first sentence and its two new rows, and the runner definition's three lines carry the
  signed PROPOSED text verbatim, reflowed to the files' line width; `ccp verify spec-text 0382` finds all six.
- Claim's rotation refusal (`ccp/lifecycle.py`) and the single runner's drain message (`scripts/observability/team.py`,
  `runner stop --drain`) carry the ruled wording. The slot drain (`runner stop --drain` with runner slots) already
  said "finish the task you hold, report, then stop" and named no `work.json`; it is unchanged.
- `templates/prompts/verify.md` names the draft path `{{queue_root}}/progress/{{task_id}}/verdict.json` in the
  `verify record` command; `RenderedPrompt` asserts the rendered path instead of `<file>`.
- The task cites ADR-0047 by its section "The rotation hand-off", not by a decision, so no `adr decide` is run: D10
  stays `not_built` until its hook lands (task 8b).

## Verification notes
- 2026-12-10 — verifier, PR #470 head `1d2160c` (squash `cac1f4a`): APPROVE. Passed: spec-01, code-01, code-02. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0382-the-rotation-hand-off-and-the-draft-verdict-go-to-the-task-s-progress-area-never-to-work-json.json.

