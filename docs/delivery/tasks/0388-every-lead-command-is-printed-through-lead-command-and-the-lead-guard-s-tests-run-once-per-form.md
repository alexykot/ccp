---
task_id: 0388-every-lead-command-is-printed-through-lead-command-and-the-lead-guard-s-tests-run-once-per-form
title: Every command ccp prints for the lead is built by lib.lead_command and E27's check refuses a hand-built prefix; LEAD_ONLY holds the commands alone, with the dry-run exemption as data one function reads; the guard's tests run each form end to end once and restate no list; one team.sh runner serves the tests; ccp/CLAUDE.md names the lead-form registry, the tip resolver and the launch record; which answers process acts on is decided in ccp beside the question fold
status: pending
kind: refactor
depends_on: []
rule_refs: ["E27", "E4", "E15"]
review_refs: ["ar-20261210T152746Z-2473#F02", "ar-20261210T152746Z-2473#F03", "ar-20261210T152746Z-2473#F08", "ar-20261210T152746Z-2473#F09", "ar-20261210T152746Z-2473#F12", "ar-20261210T152746Z-2473#F15"]
review_point: R46
paths: ["ccp/lib.py", "ccp/queue.py", "ccp/cli.py", "ccp/followups.py", "ccp/lifecycle.py", "ccp/selection.py", "ccp/verify.py", "ccp/CLAUDE.md", "scripts/observability/team.py", "docs/delivery/plane.json", "tests/team_hosting_fixture.py", "tests/rotation_fixture.py", "tests/upgrade_fixture.py", "tests/test_lead_records.py", "tests/test_cli_reference.py", "tests/test_init.py", "tests/test_notify.py", "tests/test_notify_lead.py", "tests/test_rotation_refill.py", "tests/test_wt.py", "scripts/observability/spec_maintainer.py", "tests/test_question_state.py"]
clashes_with: ["0191-the-grace-release-ends", "0387-the-director-dispatches-the-operator-s-notices-and-records-them-via-director"]
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0388-every-lead-command-is-printed-through-lead-command-and-the-lead-guard-s-tests-run-once-per-form

## Intent

A new or changed lead form is edited in one list, `lib.LEAD_ONLY`, and nowhere else: every command ccp prints for
the lead goes through `lib.lead_command`, the one exemption (a spawn's dry run) is data beside the list, and no test
or docstring restates the list. The guard's own tests stay fast: the full matrix of bad actors runs once, on plain
values, and each entry point runs end to end once. A test that runs `team.sh` calls one runner. A maintainer reading
the package map finds the lead-form registry, the tip resolver and the launch record. Which answers `process` acts
on is decided in ccp, beside the fold that gives a question its status.

## Context (not checked)

Findings F02, F03, F08, F09, F12 and F15 of architect pass `ar-20261210T152746Z-2473`
(`docs/delivery/reviews/ar-20261210T152746Z-2473.md`), and house rules E27 and E4 as that triage amended them. F12
also answers the follow-ups of 0383's review and verification (`ccp/CLAUDE.md` does not describe the launch record).

Measured at `e9b8dbc6`:
- F02: `git grep -nE 'ACTOR=(\{[^}]*LEAD\}|design-seat)' -- ccp scripts ':(exclude)ccp/lib.py'` → 10 lines: the
  report's nine (`ccp/cli.py:161`, `ccp/lifecycle.py:301, 962, 969, 1034`, `ccp/selection.py:69, 130, 163`,
  `ccp/verify.py:186`) and a tenth the report's `ACTOR={lib.LEAD}` grep misses, `ccp/followups.py:85`
  (`ACTOR={queue.lib.LEAD}`). Each names a `LEAD_ONLY` command (`ccp tasks hold`, `sign-off`, `prefer`, `ruling`,
  `follow-up`), so `lib.lead_command` takes each line as it is.
- F09: `lib.LEAD_ONLY` is 16 pairs (0386 added `team.sh gate ask-director`); no code reads the second field.
  `LEAD_ONLY_COMMANDS = tuple(c for c, _ in LEAD_ONLY)` (`ccp/lib.py:48`). The dry-run exemption is coded at
  `scripts/observability/team.py:938` (`not getattr(args, "dry_run", False)`) and `tests/team_hosting_fixture.py:24`
  (`"--dry-run" not in words`); `tests/upgrade_fixture.py:69` holds a third copy of the fixture's membership test
  for `ccp` forms. `ccp tasks prefer` and `hold` call the guard only on their write paths (`ccp/lifecycle.py:329,
  385`): a call with no task lists and writes nothing (§10.4).
- F08: `git grep -nE 'LEAD_ONLY.: |"ccp upgrade decline"\}|gate and runner lead forms' -- tests scripts` → 5 lines:
  the 16-name set literal (`tests/test_lead_records.py:57-62`), the module docstring (:1-6) and `TeamLeadForms`'s
  (:232), team.py's module docstring (:12-14) and `tests/upgrade_fixture.py:67`. Each member already has a
  behavioural refusal of its own: `TheThreeRecords` (sign-off, ruling, follow-up), `tests/test_lead_state_guard.py`
  (prefer, hold), `TeamLeadForms` (the three gate forms and five runner forms), `OtherLeadForms` (allowance,
  upgrade take and decline); `tests/test_cli_reference.py:205` holds docs/cli's Who column to the list.
- F03: `git grep -c 'in BAD_ACTORS' -- tests/test_lead_records.py` → 3: `TheGuard` (plain values, every command ×
  8 actors), `TeamLeadForms.assert_refused` and `OtherLeadForms.assert_refused` (each a subprocess with two
  file-tree snapshots per actor). 17 `team.sh` and 6 `ccp` argv forms × 8 actors = 184 subprocess runs. Health:
  `tests.test_lead_records` 87 s (26 tests).
- F15: `git grep -nP '"scripts/team\.sh"|"scripts" / "team\.sh"|\bTEAM\b' -- 'tests/*.py'
  ':!tests/team_hosting_fixture.py' ':!tests/test_init_permissions.py' ':!tests/test_team_hosting.py'` → 8 lines:
  `tests/rotation_fixture.py:14, 45` (its own `TEAM` and runner), `tests/test_init.py:18, 800`,
  `tests/test_notify.py:301`, `tests/test_notify_lead.py:289`, `tests/test_rotation_refill.py:151`,
  `tests/test_wt.py:607`. `tests/test_init_permissions.py` names the path for permission rules and runs nothing;
  `tests/test_team_hosting.py` runs it through the fixture's `TEAM` in a sandbox, on purpose without a seat.
  `tests/test_contract_writers.py` and `tests/test_notify.py`'s `run_script` run several scripts by name, already
  seat-aware through `team_actor`; they stay.
- F12: `git grep -nwF -e lead_command -e integration_tip -e record_launch -- ccp/CLAUDE.md` → nothing.
- R45 follow-up (0386's runner; the lead passed it to this triage as E7 work): `accepts`
  (`scripts/observability/spec_maintainer.py:239-248`) decides from a question's status and `escalated_to` and an
  answer's verdict whether `process` acts on the answer: any answer to an open question; to an escalated one, any
  but the verdict that escalated it. It is a ccp decision kept in a script (E7), beside `lib.question_fold` and
  `lib.escalated_to` (`ccp/lib.py:140-160`), which it reads. Its one caller is `process` (:561); no test calls it
  directly, and `tests.test_director_escalation.Questions.test_process_accepts_a_later_answer` covers it end to end.

**Ruled.**
- F02: each of the ten messages builds its command with `lib.lead_command(...)`; the text printed does not change.
  `docs/delivery/plane.json`'s `E27` entry gains `&& ! git grep -nE 'ACTOR=(\{[^}]*LEAD\}|design-seat)' -- ccp
  scripts ':(exclude)ccp/lib.py'` (the triage widened the report's `ACTOR={lib.LEAD}` to catch `queue.lib.LEAD`, a
  bare `LEAD` and the literal id).
- F09: `lib.LEAD_ONLY` is the tuple of commands alone; `LEAD_ONLY_COMMANDS`, its copy, goes, and every reader reads
  `LEAD_ONLY`. Beside it, `lib` holds the one exemption as data (the flag that makes a call of a form write nothing:
  `team.sh runner spawn`'s `--dry-run`) and one function, `lib.lead_form(words)`: the `LEAD_ONLY` command a call is,
  given its words as typed (`["team.sh", "runner", "spawn", "--scope", "0001-a"]`), or None for a call that is no
  lead form or that its exempting flag makes a read. team.py's guard, `team_actor` and `upgrade_fixture`'s lead
  check call it. prefer's and hold's list reads stay where they are: the commands call the guard on their write paths.
- F08: the set literal and the docstrings that list the forms go; the module and class docstrings name
  `lib.LEAD_ONLY` and the rule, not its members. Membership stays pinned by the per-form refusals above.
- F03: `TheGuard` keeps the 8-actor matrix on plain values. `TeamLeadForms` and `OtherLeadForms` run each argv form
  once end to end with `ACTOR` unset (refused, exit 2, nothing written), and keep the lead's successes.
- F15: `tests/team_hosting_fixture.py` gets `run_team(env, *argv, actor=…)`: `bash scripts/team.sh <argv>` with
  `env` less `ACTOR`, plus the seat's `ACTOR` (`team_actor`) unless `actor` is given (None: unset), returning the
  completed process. `TeamCase.team` and `team_as`, `rotation_fixture`'s `team` and the five modules call it;
  `TEAM` stays the fixture's.
- F12: `ccp/CLAUDE.md`'s `lib.py` entry names `LEAD_ONLY` and `lead_command` (the one list of the lead's write forms
  and the one printer of them), `queue.py`'s names `lead_actor` (the one guard) and `integration_tip` (the one tip
  resolver), and the headless line names `record_launch` (the launch record written before every child; no record,
  no launch). One clause each, no rule text (E26).
- R45 follow-up: `accepts` moves to `ccp/lib.py`, beside `question_fold`, unchanged, and `spec_maintainer.py` calls
  `lib.accepts`. `tests/test_question_state.py`'s `TheFold` pins it on plain values: an open question takes any
  verdict; one escalated to the director takes any but `needs_director`; one escalated to the operator takes
  neither escalating verdict; an answered one takes none.

**How this fits with 0387** (pending, R45; its `paths` hold `ccp/lib.py`, `ccp/queue.py`, `ccp/cli.py`,
`scripts/observability/team.py` and `tests/test_notify_lead.py`): it adds the director's actor forms
(`lib.ACTOR_FORMS`) and a chokepoint at ccp's entry, and prints no lead command; this task changes neither. Recorded
as a clash, so the two run one at a time; whichever runs second keeps the other's lines.
**With 0191** (on hold; its `paths` hold `ccp/lifecycle.py` and all of `tests/`): recorded as a clash.

## Scope

- **In:** the files in `paths`.
- **Out:** the SPEC (no rule changes); which commands are lead-only; prefer's and hold's read forms;
  `tests/test_contract_writers.py` and `tests/test_notify.py`'s `run_script` (several scripts by name);
  `tests/test_team_hosting.py`'s sandbox runs; `tests/test_lead_state_guard.py`'s message assertions (the text does
  not change).

## dod_checks

- id: `code-01`
  story: As a maintainer, no message in ccp or scripts writes the lead's prefix by hand, and E27's check refuses one.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nE 'ACTOR=(\{[^}]*LEAD\}|design-seat)' -- ccp scripts ':(exclude)ccp/lib.py'`.
    2. Run `git grep -nF 'ACTOR=(' -- docs/delivery/plane.json`.
    3. Run `CCP_DEV=1 ./bin/ccp docs check --only E27; echo "exit $?"`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 prints 1 line, the `E27` entry; step 3 prints `exit 0`.
  dry run (`e9b8dbc6`): step 1 exit 0, 10 lines; step 2 exit 1, nothing; step 3 `exit 0` (the check does not hold the grep yet).
- id: `code-02`
  story: As a maintainer, the lead-only list holds the commands alone and the dry-run exemption is read from one place.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF -e '"--dry-run" not in words' -e 'getattr(args, "dry_run", False)' -e 'for c, _ in' -- ccp scripts tests`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_lead_records.TheGuard.test_a_spawn_s_dry_run_is_no_lead_form tests.test_lead_records.TheGuard.test_each_listed_form_is_a_lead_form_as_typed tests.test_cli_reference tests.test_upgrade`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`e9b8dbc6`): step 1 exit 0, 4 lines (`ccp/lib.py:48`, `scripts/observability/team.py:938`, `tests/team_hosting_fixture.py:24`, `tests/test_lead_records.py:57`); step 2 exit 1, 2 errors: the named tests do not exist.
- id: `test-01`
  story: As a maintainer, the guard's tests restate no list and run the bad-actor matrix once, on plain values.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -c 'in BAD_ACTORS' -- tests/test_lead_records.py`.
    2. Run `git grep -nE 'LEAD_ONLY.: |"ccp upgrade decline"\}|gate and runner lead forms' -- tests scripts`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_lead_records tests.test_lead_state_guard`.
  expect: step 1 prints `tests/test_lead_records.py:1`; step 2 prints nothing (git grep's exit 1); step 3 exits 0.
  dry run (`e9b8dbc6`): step 1 `tests/test_lead_records.py:3`; step 2 exit 0, 5 lines; step 3 exit 0, 34 tests (steps 1 and 2 decide the check).
- id: `test-02`
  story: As a maintainer, a test that runs team.sh goes through the one fixture runner.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nP '"scripts/team\.sh"|"scripts" / "team\.sh"|\bTEAM\b' -- 'tests/*.py' ':!tests/team_hosting_fixture.py' ':!tests/test_init_permissions.py' ':!tests/test_team_hosting.py'`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_init.OneBinding.test_team_sh_spawns_the_derived_name_whatever_the_binding_names tests.test_notify tests.test_notify_lead tests.test_rotation_refill tests.test_rotation tests.test_rotation_handoff tests.test_wt.SingleRunnerWorktree`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`e9b8dbc6`): step 1 exit 0, 8 lines; step 2 exit 0, 99 tests (step 1 decides the check).
- id: `doc-01`
  story: As a maintainer, the package map names the lead-form registry, the tip resolver and the launch record.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nwF lead_command -- ccp/CLAUDE.md`.
    2. Run `git grep -nwF integration_tip -- ccp/CLAUDE.md`.
    3. Run `git grep -nwF record_launch -- ccp/CLAUDE.md`.
  expect: each step prints at least 1 line.
  dry run (`e9b8dbc6`): each step exit 1, nothing.
- id: `code-03`
  story: As a maintainer, which answers process acts on is one ccp function beside the question fold.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -n 'def accepts' -- ccp scripts`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_question_state.TheFold.test_which_answers_process_acts_on tests.test_question_state tests.test_director_escalation.Questions`.
  expect: step 1 prints 1 line, in `ccp/lib.py`; step 2 exits 0.
  dry run (`e9b8dbc6`): step 1 exit 0, 1 line (`scripts/observability/spec_maintainer.py:239`); step 2 exit 1, 1 error: the named test does not exist.

## Implementation notes

## Verification notes
