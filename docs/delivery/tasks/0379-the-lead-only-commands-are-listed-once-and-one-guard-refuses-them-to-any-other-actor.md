---
task_id: 0379-the-lead-only-commands-are-listed-once-and-one-guard-refuses-them-to-any-other-actor
title: The lead-only write forms are listed once in ccp, and one guard refuses each of them, team.sh's gate and runner commands included, to any ACTOR but the lead's
status: pending
kind: feature
depends_on: []
spec_refs: ["S10", "S17"]
rule_refs: ["E27"]
review_refs: ["sh-20261210T110724Z-217b#F01"]
review_point: R45
paths: ["ccp/lib.py", "ccp/queue.py", "ccp/cli.py", "ccp/lifecycle.py", "scripts/observability/team.py", "docs/cli/02-delivery.md", "plugin/orientation.md", "plugin/skills/spec-maintainer/SKILL.md", "tests/test_lead_records.py", "tests/test_cli_reference.py", "tests/rotation_fixture.py", "tests/team_hosting_fixture.py", "tests/test_*.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0379-the-lead-only-commands-are-listed-once-and-one-guard-refuses-them-to-any-other-actor

## Intent

Every command the SPEC gives the lead alone refuses to record unless `ACTOR` names the lead, through one guard over
one list of those commands in ccp. Today only five commands check; the lead's gate and runner bookkeeping in
`team.sh` records as the lead whatever `ACTOR` says. The list is the one the director's hook (ADR-0047 D10) and the
docs read later, so none of them keeps its own copy.

## Context (not checked)

Finding F01 of the shape `sh-20261210T110724Z-217b` (`docs/delivery/reviews/sh-20261210T110724Z-217b.md`), house rule
E27 as amended there: "ccp lists the SPEC's one-seat commands once; one guard refuses each to any other ACTOR, unset
or unknown too". Preparatory task P1 of ADR-0047; it cites no decision, and ADR task 1 (0384) builds on it.

It guards only what the SPEC already gives the lead: `gate decide` and `gate ask-operator` (§17.9's gate table) and
the runner's spawn, bind, scope, rotate and stop (§10.2), beside the five commands that check today. It adds no SPEC
text, so it needs no sign-off (the lead's ruling on the shape's Q1, 2026-12-10). A feature, not a refactor: an
unset, wrong or unknown `ACTOR` is refused on the `team.sh` forms, which today record as the lead whatever `ACTOR`
says.

Measured at `f2afab62`:
- `git grep -n 'lead_actor(' -- ccp` at `f2afab62`: 5 call sites (`ccp/cli.py`'s follow-up outcome;
  `ccp/lifecycle.py`'s preference, hold, sign-off and ruling).
- `git grep -c 'emit(root, [^,]*, LEAD' -- scripts/observability/team.py` at `f2afab62`: 12 events written as the
  lead: `runner` `scope`, `spawn` (2), `bound` (2), `rotate` (2), `stop` (3); `gate` `escalated` and `decided`.
  `git grep -c ACTOR -- scripts/observability/team.py` at `f2afab62`: 0.
- Which `team.sh` forms are the lead's, from the SPEC at `f2afab62`: §17.9's gate table gives `gate decide` and
  `gate ask-operator` to the lead and `gate open` and `gate status` to the runner (`gate list` is a read); §10.2:
  "Only the lead spawns, rotates, re-scopes or stops a runner", and the lead binds the fresh runner's name
  (`team.sh runner bind`). `runner status` is the lead's view and writes nothing; `runner prompt` and `runner spawn
  --dry-run` write nothing. So nothing the runner runs is guarded.

**Ruled.**
- `ccp/lib.py`, beside `LEAD`: `LEAD_ONLY`, one tuple of the lead-only write forms, each a (command, form) pair:
  the command as typed after the program (`"ccp tasks sign-off"`, `"team.sh gate decide"`) and the arguments that
  make it a write (`""` for every call; `"<id>… | --clear"` for `tasks prefer`, `"<id> | --clear <id>"` for `tasks
  hold`; `"without --dry-run"` for `runner spawn`). Its entries: `ccp tasks sign-off`, `ruling`, `follow-up`,
  `prefer`, `hold`; `team.sh gate decide`, `gate ask-operator`; `team.sh runner spawn`, `bind`, `scope`, `rotate`,
  `stop`.
- `ccp/queue.py`'s `lead_actor` is the one guard. It takes a `LEAD_ONLY` command (a command not in it is a
  programming error: `ValueError`), and refuses, exit 2, before anything is read or written, every `ACTOR` but
  `lib.LEAD`, unset, empty and unknown included; its message names the command and says the lead runs it as
  `ACTOR=design-seat …` and any other seat tells the lead. The five callers pass their command.
- `scripts/observability/team.py` calls it at the top of `gate decide`, `gate ask-operator`, and `runner spawn`
  (not with `--dry-run`), `bind`, `scope`, `rotate` and `stop`, on the slots and the single-runner paths alike, and
  exits with its code and message. `gate open`, `status`, `list` and `runner prompt`, `status` call nothing.
- The commands ccp prints for the lead to run carry the prefix: team.py's gate-open message ("Decide with: …") and
  its ask-operator detail.
- `docs/cli/02-delivery.md`: every lead-only form's row says `lead (needs \`ACTOR=design-seat\`)` (or `writes need`
  for `prefer` and `hold`); `team.sh gate open|decide|ask-operator|status` becomes two rows, `gate open|status`
  (runner, lead) and `gate decide|ask-operator` (lead, needs ACTOR). A new test, `tests/test_cli_reference.py`'s
  `CliReference.test_the_who_column_names_exactly_the_lead_only_forms`, reads every row whose Who cell holds
  `ACTOR=design-seat` and compares the commands they name with `lib.LEAD_ONLY`'s, both ways.
- `plugin/orientation.md`'s sentence on the lead's records names `ccp tasks sign-off`, `ruling`, `follow-up`,
  `prefer`, `hold` and the `team.sh` gate and runner writes, and points at docs/cli's Who column;
  `plugin/skills/spec-maintainer/SKILL.md` writes each `team.sh gate decide|ask-operator` and `team.sh runner
  spawn|bind|scope|rotate|stop` it tells the lead to run as `ACTOR=design-seat team.sh …`.
- Tests that run a guarded form as the lead set `ACTOR=design-seat` for that call (the two fixtures' `team()` for
  the lead's ops).

**How this fits with 0191** (on hold; its `paths` hold all of `tests/` and the SPEC): it ends ADR-0043's grace
release and touches no guard; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`. No SPEC change: §17.9's gate table and §10.2 already give these commands to the lead.
- **Out:** the ADR moves (`ccp adr status`, `adr supersede`, `adr decide … retired`). They become lead-only rows of
  this task's `LEAD_ONLY` in ADR-0047's task 5 (D6b, the second review point), which carries the ADR's §6.6 text,
  under the ADR's own signed text and Lead ruling L11 (the lead's ruling on the shape's Q1: the preparatory tasks
  change no rule; the one rule change here is the operator's accepted ADR text, and it lands with the task built for
  it). Also out: the actor allowance for the director (0384); the director's hook and its pin of this list (task 8a);
  the command names other messages print (`lifecycle.rotation_due`'s `cmd`, `runnerscope`'s refusals); the runner's
  and the verifier's own actors (`queue.actor`).

## dod_checks

- id: `code-01`
  story: As the lead, the gate's lead commands refuse any other actor and record as me, and the runner's gate commands need no actor.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_lead_records.TeamLeadForms.test_gate_decide_and_ask_operator_refuse_an_unset_wrong_or_unknown_actor tests.test_lead_records.TeamLeadForms.test_gate_decide_and_ask_operator_record_as_the_lead tests.test_lead_records.TeamLeadForms.test_gate_open_and_status_need_no_actor`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 3 errors: the class does not exist.
- id: `code-02`
  story: As the lead, the runner bookkeeping refuses any other actor, while a dry-run spawn and the status view need none.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_lead_records.TeamLeadForms.test_runner_spawn_bind_scope_rotate_and_stop_refuse_an_unset_wrong_or_unknown_actor tests.test_lead_records.TeamLeadForms.test_runner_spawn_dry_run_and_status_need_no_actor tests.test_rotation tests.test_parallel_slots`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 2 errors: the class does not exist (the two modules pass).
- id: `code-03`
  story: As a maintainer, one list holds every lead-only form and the one guard refuses a command not in it, and the five existing records behave as before.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_lead_records.TheGuard.test_a_command_not_in_the_list_is_a_programming_error tests.test_lead_records.TheGuard.test_each_listed_command_refuses_an_unset_wrong_or_unknown_actor tests.test_lead_records.TheThreeRecords tests.test_prefer`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 2 errors: the two named new tests do not exist (`TheThreeRecords` and `tests.test_prefer` pass).
- id: `doc-01`
  story: As a reader of the command docs and the lead's instructions, the Who column names exactly the listed forms, and the skill runs each team.sh lead form as the lead.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_cli_reference.CliReference.test_the_who_column_names_exactly_the_lead_only_forms`.
    2. Run `git grep -nP '(?<!ACTOR=design-seat )team\.sh (gate (decide|ask-operator)|runner (spawn|bind|scope|rotate|stop))' -- plugin/skills/spec-maintainer/SKILL.md`.
  expect: step 1 exits 0; step 2 prints nothing (git grep's exit 1).
  dry run (`f2afab62`): step 1 exit 1, 1 error: the test does not exist; step 2 exit 0, 11 lines.

## Implementation notes

## Verification notes
