---
task_id: 0379-the-lead-only-commands-are-listed-once-and-one-guard-refuses-them-to-any-other-actor
title: The write forms the SPEC gives the lead alone are listed once in ccp, and one guard refuses each of them, team.sh's gate and runner commands, allowance continue and upgrade take and decline included, to any ACTOR but the lead's, and every command ccp prints for the lead to run carries the lead's ACTOR
status: done
kind: feature
depends_on: []
spec_refs: ["S10", "S17", "S25", "S29"]
rule_refs: ["E27"]
review_refs: ["sh-20261210T110724Z-217b#F01"]
review_point: R45
paths: ["ccp/lib.py", "ccp/queue.py", "ccp/cli.py", "ccp/lifecycle.py", "ccp/runnerscope.py", "ccp/usage.py", "ccp/upgrade.py", "scripts/observability/team.py", "docs/cli/02-delivery.md", "docs/cli/04-observability.md", "docs/cli/05-operations.md", "plugin/orientation.md", "plugin/skills/spec-maintainer/SKILL.md", "plugin/agents/delivery-runner.md", "tests/test_lead_records.py", "tests/test_cli_reference.py", "tests/rotation_fixture.py", "tests/team_hosting_fixture.py", "tests/test_*.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0379-the-lead-only-commands-are-listed-once-and-one-guard-refuses-them-to-any-other-actor

## Intent

These write forms refuse to record unless `ACTOR` names the lead, through one guard over one list of them in ccp:
`ccp tasks sign-off`, `ruling`, `follow-up`, and `prefer` and `hold` with a task or `--clear`; `team.sh gate decide`
and `gate ask-operator`; `team.sh runner spawn` (without `--dry-run`), `bind`, `scope`, `rotate` and `stop`; `ccp
allowance continue`; `ccp upgrade take` and `decline`. Today only the first five check; the rest record as the lead,
or write the lead's file, whatever `ACTOR` says. Every command ccp prints for the lead to run that the guard refuses
without the prefix is printed with it. The list is the one the director's hook (ADR-0047 D10) and the docs read
later, so none of them keeps its own copy.

## Context (not checked)

Finding F01 of the shape `sh-20261210T110724Z-217b` (`docs/delivery/reviews/sh-20261210T110724Z-217b.md`), house rule
E27 as amended there: "ccp lists the SPEC's one-seat commands once; one guard refuses each to any other ACTOR, unset
or unknown too". Preparatory task P1 of ADR-0047; it cites no decision, and ADR task 1 (0384) builds on it.

The lead's ruling on the shape's Q1 (2026-12-10), verbatim:

> **Q1: (b).** Task 0379 guards only what the SPEC already gives the lead: `gate ask-operator`, `gate decide` (§17.9) and the runner's spawn, bind, scope, rotate and stop (§10.2). It adds no § text, so it carries no `sign_off`. Using `kind: feature` is fine; give your reason in the task.
> - The ADR moves (`adr status`, `supersede`, `decide … retired`) stay out of it. They become lead-only rows in 0379's registry under ADR-0047's own signed text, in the RP2 task that lands it (task 5, D6b, or 8a, wherever the ADR's §6.6 PROPOSED sits).
> - Put that in 0379's Out section, and in the shaping record as F01's scope note.
> - Reason: the preparatory tasks change no rule. The one rule change here is the operator's accepted ADR text, and it lands with the task built for it.

And on the review of the shape's PR (2026-12-10), verbatim:

> **(MINOR) 0379's scope.** My Q1 principle was "what the SPEC already gives the lead"; gate and runner were the examples. So:
> - Enumerate every command the SPEC gives the lead alone. The reviewer names `ccp allowance continue` (§25.3) and `ccp upgrade take|decline`; find the rest.
> - Put the unambiguous ones into 0379's registry and guard, while the task stays around a few hundred changed lines.
> - Leave out anything another seat or the plane session also runs per the SPEC.
> - Record whatever you leave out as a deferral, in the shaping record and the ROADMAP, with a trigger.
> - Word the Intent to exactly what 0379 guards.

It adds no SPEC text, so it needs no sign-off. A feature, not a refactor: an unset, wrong or unknown `ACTOR` is
refused on the forms that today record as the lead, or write the lead's file, whatever `ACTOR` says.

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
- The other write forms the SPEC gives the lead: §25.3, "Only the lead records a decision, and only the operator's"
  (`ccp allowance continue`, which `usage.continue_` records `by` `lib.LEAD` whatever `ACTOR` says); and `ccp
  upgrade take` and `decline`, the product's answer to the adopt steps the plane session tells its lead about
  (§29.3), which write the product's `plane.json` and which docs/cli gives the lead alone.
- Left out, each deferred in the shaping record and `docs/ROADMAP.md` with its trigger: `ccp notify sent` (§3.6
  records an unset `ACTOR` as `design-seat`, and 0387 gives the director `--via director`); `ccp allowance
  session-wake --armed` and `--fire` (§25.4: `--fire` runs from the scheduler prompt ccp prints, in the session the
  wake opens); `ccp wt create --kind ver --baseline` (§4.5, §12.1: it makes a worktree and records nothing); and the
  task-log writers `ccp tasks dry-run --write`, `ccp review-points tag` and `migrate` and `ccp tasks
  backfill-review-points` (§21.1, §22.4, §22.6, §22.7: they write task files in the working tree and record
  nothing, and a teammate writing tasks for the lead runs them too, as this shape's triage did). The ADR moves are
  task 5's (Out). `ccp tasks estimate`, `ccp estimate backfill` and `ccp plane check --archive` are the lead's in
  docs/cli only: the SPEC gives them to no seat (§26.3, §31.3), so they are not candidates.
- Commands ccp prints for the lead to run that this guard would refuse unprefixed, at `f2afab62`:
  `lifecycle.rotation_due`'s `rotate` (`team.sh runner rotate [--slot S]`, which claim's refusal at rotation also
  prints) and `rotation_step_left`'s four `cmd`s (`runner spawn`, `runner bind`); `lifecycle.prefer`'s out-of-scope
  refusal (`team.sh runner scope --add`); `lifecycle.runner_worktree`'s slot refusal (`team.sh runner spawn
  --count`); `ccp/runnerscope.py`'s three refusals (`team.sh runner stop --drain`, `team.sh runner spawn --scope
  ...`, `team.sh runner stop`); `usage.CONTEXT_SETTING`'s runner hint (`team.sh runner rotate`) and
  `usage.checkpoint_stop`'s message (`ccp allowance continue …`); and `team.py`'s spawn, respawn, bind, scope and
  stop actions, warnings and refusals and its two gate messages (`Decide with: team.sh gate decide …`, the
  ask-operator detail).

**Ruled.**
- `ccp/lib.py`, beside `LEAD`: `LEAD_ONLY`, one tuple of the lead-only write forms, each a (command, form) pair:
  the command as typed after the program (`"ccp tasks sign-off"`, `"team.sh gate decide"`) and the arguments that
  make it a write (`""` for every call; `"<id>… | --clear"` for `tasks prefer`, `"<id> | --clear <id>"` for `tasks
  hold`; `"without --dry-run"` for `runner spawn`). Its entries: `ccp tasks sign-off`, `ruling`, `follow-up`,
  `prefer`, `hold`; `team.sh gate decide`, `gate ask-operator`; `team.sh runner spawn`, `bind`, `scope`, `rotate`,
  `stop`; `ccp allowance continue`; `ccp upgrade take`, `upgrade decline`.
- `ccp/queue.py`'s `lead_actor` is the one guard. It takes a `LEAD_ONLY` command (a command not in it is a
  programming error: `ValueError`), and refuses, exit 2, before anything is read or written, every `ACTOR` but
  `lib.LEAD`, unset, empty and unknown included; its message names the command and says the lead runs it as
  `ACTOR=design-seat …` and any other seat tells the lead. The five callers pass their command;
  `usage.continue_` and `upgrade._record` call it first.
- `scripts/observability/team.py` calls it at the top of `gate decide`, `gate ask-operator`, and `runner spawn`
  (not with `--dry-run`), `bind`, `scope`, `rotate` and `stop`, on the slots and the single-runner paths alike, and
  exits with its code and message. `gate open`, `status`, `list` and `runner prompt`, `status` call nothing.
- Every command ccp prints for the lead to run that the guard refuses unprefixed carries `ACTOR=design-seat `: each
  site listed under "Measured" above, so ccp never prints a command its own guard refuses (the lead's ruling on the
  review of the shape's PR). A message that names a lead form only as the context of its own refusal ("runner
  bind needs --name …") is not a command to run and is unchanged.
- `docs/cli/02-delivery.md`, `04-observability.md` and `05-operations.md`: every lead-only form's row says `lead
  (needs \`ACTOR=design-seat\`)` (or `writes need` for `prefer` and `hold`); `team.sh gate
  open|decide|ask-operator|status` becomes two rows, `gate open|status` (runner, lead) and `gate
  decide|ask-operator` (lead, needs ACTOR). A new test, `tests/test_cli_reference.py`'s
  `CliReference.test_the_who_column_names_exactly_the_lead_only_forms`, reads every row whose Who cell holds
  `ACTOR=design-seat` and compares the commands they name with `lib.LEAD_ONLY`'s, both ways.
- `plugin/orientation.md`'s sentence on the lead's records names `ccp tasks sign-off`, `ruling`, `follow-up`,
  `prefer`, `hold` and the `team.sh` gate and runner writes, and points at docs/cli's Who column;
  `plugin/skills/spec-maintainer/SKILL.md` writes each `team.sh gate decide|ask-operator` and `team.sh runner
  spawn|bind|scope|rotate|stop` it tells the lead to run as `ACTOR=design-seat team.sh …`, and the allowance
  decision as `ACTOR=design-seat ccp allowance continue …`.
- `plugin/agents/delivery-runner.md`'s vacant-slot message to the lead names `ACTOR=design-seat team.sh runner spawn
  --slot <slot>`: the lead runs what it is sent, so it must be runnable as sent. Its other mentions of `team.sh
  runner spawn` and `bind` say what the lead did, not what to run, and are unchanged.
- Tests that run a guarded form as the lead set `ACTOR=design-seat` for that call (the two fixtures' `team()` for
  the lead's ops; the allowance and upgrade modules' calls).
- New tests in `tests/test_lead_records.py`: `OtherLeadForms` (allowance continue, upgrade take and decline) and
  `ThePrintedCommands` (each printed command above carries the prefix).

**How this fits with 0191** (on hold; its `paths` hold all of `tests/` and the SPEC): it ends ADR-0043's grace
release and touches no guard; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`. No SPEC change: §10.2, §17.9 and §25.3 already give these commands to the lead, and
  §29.3 sends the adopt steps `upgrade take` and `decline` answer to it.
- **Out:** the ADR moves (`ccp adr status`, `adr supersede`, `adr decide … retired`). They become lead-only rows of
  this task's `LEAD_ONLY` in ADR-0047's task 5 (D6b, the second review point), which carries the ADR's §6.6 text,
  under the ADR's own signed text and Lead ruling L11 (the lead's ruling on the shape's Q1: the preparatory tasks
  change no rule; the one rule change here is the operator's accepted ADR text, and it lands with the task built for
  it). Also out, each deferred with its trigger: the lead's other commands listed under "Measured" above as left
  out. And: the actor allowance for the director (0384); the director's hook and its pin of this list (task 8a); the
  runner's and the verifier's own actors (`queue.actor`).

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
- id: `code-04`
  story: As the lead, the operator's allowance decision and the product's upgrade records are mine to record.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_lead_records.OtherLeadForms.test_allowance_continue_refuses_an_unset_wrong_or_unknown_actor tests.test_lead_records.OtherLeadForms.test_upgrade_take_and_decline_refuse_an_unset_wrong_or_unknown_actor tests.test_allowance_lapse tests.test_allowance_windows tests.test_usage_reader_rules tests.test_upgrade`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 2 errors: the class does not exist (the four modules pass).
- id: `code-05`
  story: As the lead, every command ccp prints for me to run is one I can run as printed.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_lead_records.ThePrintedCommands.test_the_rotation_and_runner_steps_carry_the_prefix tests.test_lead_records.ThePrintedCommands.test_each_refusal_and_hint_that_names_a_lead_form_carries_the_prefix tests.test_lead_records.ThePrintedCommands.test_team_sh_s_actions_and_gate_messages_carry_the_prefix tests.test_runner_scope tests.test_rotation_refill`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 3 errors: the class does not exist (the two modules pass).
- id: `doc-01`
  story: As a reader of the command docs and the lead's instructions, the Who column names exactly the listed forms, and the skill and the runner's message to the lead give each lead form as the lead runs it.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_cli_reference.CliReference.test_the_who_column_names_exactly_the_lead_only_forms`.
    2. Run `git grep -nP '(?<!ACTOR=design-seat )(team\.sh (gate (decide|ask-operator)|runner (spawn|bind|scope|rotate|stop))|ccp allowance continue)' -- plugin/skills/spec-maintainer/SKILL.md`.
    3. Run `git grep -nP '(?<!ACTOR=design-seat )team\.sh runner spawn --slot' -- plugin/agents/delivery-runner.md`.
  expect: step 1 exits 0; steps 2 and 3 print nothing (git grep's exit 1).
  dry run (`f2afab62`): step 1 exit 1, 1 error: the test does not exist; step 2 exit 0, 12 lines; step 3 exit 0, 1 line.

## Implementation notes

- 2026-12-10 (implementer): `ccp/lib.py` holds `LEAD_ONLY` (the fifteen (command, form) pairs the Ruled list names),
  `LEAD_ONLY_COMMANDS` (its commands) and `lead_command(line)`, which writes a command line for the lead as
  `ACTOR=design-seat <line>` and raises ValueError for a line that starts with no listed command, so every printed
  command is tied to the list. `queue.lead_actor(command)` takes a listed command (else ValueError) and refuses every
  other `ACTOR` (exit 2) with "only the lead records `<command>` (ACTOR is …): the lead runs it as ACTOR=design-seat
  <command> …; any other seat tells the lead"; the five old callers pass their command, `usage.continue_` and
  `upgrade._record` call it first and `continue_` records the actor it returns.
- `team.py`'s `main` calls the guard once, after parsing and before any read, for `team.sh <cmd> <op>` when that is in
  `LEAD_ONLY_COMMANDS` and the call is no `--dry-run`: one place covers the single-runner and the slots paths.
- The printed commands go through `lib.lead_command`: the Measured sites, plus team.py's slot stop refusal, which now
  names the full `ACTOR=design-seat team.sh runner stop --slot S --drain` (it named `stop --slot S --drain`).
  `ccp health`'s rotation line reads `rotation_due`'s `rotate`, so it carries the prefix too. The runner's scope
  message ("Scope change from the lead (team.sh runner scope)") names the form as context and is unchanged.
- Tests that ran a lead form as another actor now run it as the lead: the two team fixtures' `team()` set the lead's
  `ACTOR` for a lead form through `team_hosting_fixture.team_actor`, which `test_contract_writers`, `test_notify` and
  `test_notify_lead` also use; `tests/upgrade_fixture.py`'s `ccp()` (outside `paths`, a fixture this change breaks)
  runs `upgrade take` and `decline` as the lead; the allowance tests wrap `continue` in `as_lead()`. Tests that pinned
  a printed command now pin it with the prefix.

## Verification notes
- 2026-12-10 — verifier, PR #469 head `43a3662` (close's catch-up of the approved `76f6ec2`, gate run st-20261210T144152Z-be0fd5) (squash `2c7afcf`): APPROVE. Passed: code-01, code-02, code-03, code-04, code-05, doc-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0379-the-lead-only-commands-are-listed-once-and-one-guard-refuses-them-to-any-other-actor.json.

