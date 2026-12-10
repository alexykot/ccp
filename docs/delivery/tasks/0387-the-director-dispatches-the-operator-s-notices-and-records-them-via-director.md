---
task_id: 0387-the-director-dispatches-the-operator-s-notices-and-records-them-via-director
title: In a product with a director, the director dispatches the operator's notices and records each with ccp notify sent --via director, its one write; --via director is refused to any other actor, the director may use no other --via and no other recording command, and the lead dispatches only while the director's session is not running, with §3.6 and §17.10's sender clauses signed
status: done
kind: feature
depends_on: ["0384-the-director-seat-its-block-read-at-the-integration-tip-its-limited-actor-and-its-teammate-types", "0386-gates-and-spec-questions-go-to-the-director-first-and-it-answers-within-its-grant"]
spec_refs: ["S3", "S9", "S17"]
adr_refs: ["0047 D7"]
rule_refs: ["E27"]
review_point: R45
paths: ["ccp/notify.py", "ccp/lib.py", "ccp/queue.py", "ccp/cli.py", "ccp/health.py", "ccp/prompt.py", "ccp/architecture_review.py", "scripts/observability/emit-event.sh", "scripts/observability/set-waiting-on.sh", "scripts/observability/write-prompt-audit.sh", "scripts/observability/heartbeat.sh", "scripts/observability/spec_maintainer.py", "scripts/observability/team.py", "docs/spec/01-model.md", "docs/spec/02-delivery.md", "docs/cli/01-model.md", "tests/test_notify_director.py", "tests/test_notify_lead.py", "tests/test_director.py"]
clashes_with: ["0191-the-grace-release-ends"]
sign_off: brief
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0387-the-director-dispatches-the-operator-s-notices-and-records-them-via-director

## Intent

In a product with a director, the director renders and sends each pending notice from its own session and records
it as `ccp notify sent … --via director` under its own actor, which is the one record ccp lets that actor make; the
lead sends only while the director's session is not running. A notice stays pending until either seat records it
sent. Run as the director, ccp runs only a short list of reads and that one write, and refuses every other command
before it writes; a script that records refuses the director too. Without a director block, nothing changes.

## Context (not checked)

ADR-0047 task 4 (D7). The ADR is 127 KB: read only these parts of `docs/adr/0047-the-director-seat.md`: `### D7`
with its SPEC changes, and in `### D1` the bullets **What it must not do** and **Its ledger actor**. The passages
below are copied from the ADR verbatim.

0384 adds the actor `director` with `lib.ACTOR_RECORDS[DIRECTOR]` empty, `validate_event` refusing it everything,
and `queue.actor()` refusing it (exit 2); 0386 edits §17.10's first sentence, which this task's sender clauses
follow. At `f2afab62`: `ccp/notify.py`'s `VIAS = ("command", "lead")`; `notify.sent` takes `by` from
`queue.actor(LEAD)`. Four commands read `ACTOR` from the environment without `queue.actor()` and record it:
`git grep -nF 'os.environ.get("ACTOR")' -- ccp ':!ccp/queue.py'` gives `architecture_review.actor_of`, `cli.py`'s
`--allow-overdue` note, `health`'s note `--by` default and `prompt.py`'s `allow-unreviewed-fix` note.

The script writers read it too. `` git grep -nF -e 'environ.get("ACTOR")' -e '${ACTOR:' -- scripts plugin `` at
`f2afab62` gives 5 lines: `emit-event.sh` (`ACTOR_IN`'s default and the event's fallback), `set-waiting-on.sh` and
`write-prompt-audit.sh` (`ACTOR_IN`'s default, `task-runner` in the latter), and `spec_maintainer.py`'s `env_raiser`,
which `raise` and `process` read (`spec-maintainer-ask.sh` runs both). `heartbeat.sh` takes only `--actor`, and its
event passes `validate_event`, which refuses the director (0384). Of the plugin's hooks, `run-binding.sh` and
`runner-idle.sh` unset `ACTOR` before their `ccp` calls; `orientation.sh` does not, so its `ccp orientation --tail`
inherits `ACTOR`, and it runs because `orientation` is on `LIMITED_READS` (below). `team.py` reads no `ACTOR`: its
lead forms call 0379's guard, which refuses every actor but the lead's, and `gate open`, its one runner write, records
as the runner whatever `ACTOR` says. Finding F02 of the shape `sh-20261210T110724Z-217b` and the lead's review of its
PR: every one of these refuses the director, so §3.6's "that actor may run no other recording command" and §2.7's
"refuses that actor on any other recording command" (0384) hold on every writer that reads an actor.

Some ccp commands record a fixed actor and read none, so the readers above do not cover them. `git grep -n
'seat_actor(' -- ccp` at `f2afab62` gives 5 lines: `ccp report` records as the run's seat (`ccp/report.py`, 3) and the
suite's run as its seat (`ccp/suite.py`, 1), whatever `ACTOR` says. And `runs.open_run`, which `ccp prompt <phase>
<id>` runs, saves the run record before its event reads the actor, so 0384's refusal in `queue.actor()` comes after a
write. The lead's ruling (2026-12-10), verbatim:

> My ruling: a deny-by-default chokepoint at ccp's CLI entry.
> - When `ACTOR`, or a command's `--actor`, names a limited actor (today only `director`), ccp refuses with exit 2, before any write, every subcommand form except two:
>   - a read-only allowlist;
>   - that actor's allowed write forms, which for the director is only `notify sent --via director`.
> - The allowlist is one table in ccp beside the actor allowance. List it at (command, subcommand/form) granularity: board, where, `tasks show/list/check`, `spec show`, `adr check`, `notify pending/render`, and whatever else the ADR's D1/D7 and the director skill say the director reads. Enumerate from the ADR, and keep it short. The refusal message tells the director what it may run and points to the lead for everything else.
> - A form not on the list is refused, so a missed read costs only a rephrase or a message to the lead.
> - The scripts already go through `actor_env()`; this covers the ccp commands that record a fixed actor.

**Ruled.**
- `lib.ACTOR_RECORDS[DIRECTOR]` becomes `frozenset({("notify", "sent")})`.
- `ccp/queue.py`: `actor_for(type_, op, default) -> str`, the actor for a command that writes the one (type, op)
  given: like `actor()`, but it admits an actor whose `ACTOR_RECORDS` entry holds the pair. `notify.sent` reads its
  `by` through it. `actor_env(given: str | None = None) -> str | None`: `given` (an `--actor` value, or the actor a
  script was handed) when set, else `ACTOR` as set (None when unset or empty), refusing (exit 2), before its caller
  writes anything, when either names an actor `ACTOR_RECORDS` limits. The four readers above call it in place of
  `os.environ.get("ACTOR")`, so what they record is unchanged for every other value.
- The script writers call it before they write, and exit with the refusal's code and message: `emit-event.sh` on the
  event's actor (`--actor`, `--json`'s, else `ACTOR`); `set-waiting-on.sh` and `write-prompt-audit.sh` on
  `--actor`; `spec_maintainer.py`'s `env_raiser`, so `raise` and `process` refuse it, and `process` on its
  `--actor`; `team.py`'s `gate open`. The shell scripts no longer default `ACTOR_IN` from `ACTOR`: `actor_env`
  reads it, so what each records for any other actor is unchanged (`write-prompt-audit.sh` still defaults to the
  runner). `heartbeat.sh` calls it on `--actor` too: it reads no `ACTOR`, but run under `ACTOR=director` it would
  record as the seat it is given.
- **The entry** (deny by default). `ccp/lib.py`, beside `ACTOR_RECORDS`:
  - `LIMITED_READS`, one tuple of the read forms an actor `ACTOR_RECORDS` limits may run, each a (command, form) pair
    written as `LEAD_ONLY` writes them: `ccp board status`, `ccp board task`, `ccp where` (`"without --register-lead,
    --register-director"`, the ADR's registration flags, which join `where` in task 8a), `ccp orientation`, `ccp tasks
    list`, `ccp tasks check`, `ccp spec show`, `ccp adr check`, `ccp notify pending`, `ccp notify render`. They come
    from D1 (the board, `tasks list`, `notify pending` and `render`, `where`, and the orientation every session gets),
    D7, and the lead's list (`tasks check`, `spec show`, `adr check`; there is no `tasks show`).
  - `ACTOR_FORMS: dict[str, tuple[tuple[str, str], ...]]`, each limited actor's write forms, the command-line side
    of its `ACTOR_RECORDS`: `{DIRECTOR: (("ccp notify sent", "--via director"),)}`.
- `ccp/queue.py`: `entry_refusal(words: list[str], actors: tuple[str | None, ...]) -> str | None`, on plain values:
  when any of `actors` (`ACTOR`, and the command's `--actor` value) is one `ACTOR_RECORDS` limits, the refusal unless
  `words` (the command as typed after the program, its flags included) is a `LIMITED_READS` form or one of that
  actor's `ACTOR_FORMS`; else None. A form is `""` (any flags), a flag and its value (`"--via director"`, as `--via
  director` or `--via=director`), or `"without F, G"` (neither flag given). The refusal names the actor and the
  command, lists what the actor may run, and says to tell the lead for anything else.
  - It reads a flag the way argparse does, because only the top-level parser sets `allow_abbrev=False` and every
    subcommand's parser accepts a prefix: a word is the flag F when the part before any `=` is longer than two
    characters and a prefix of F (as `cli._words` reads `--root`), and its value is the part after `=` or else the
    next word. So `--register-d` is `--register-director`, and `--act director`, `--actor=director` and `--a=director`
    are all read as `--actor`. A prefix that fits more than one flag counts as each, so a `without` form or an actor
    is matched wherever argparse could read it; the error is only ever on the refusing side.
  - A flag-and-value form (`--via director`) is matched only as written, whole or with `=`. An abbreviation of it is
    refused, which costs the director a rephrase.
- `ccp/cli.py`'s `main` calls it first, on its words (after `--root`) with `ACTOR` and any `--actor` among them, and
  exits 2 with the refusal before anything else runs: the `otel` and `usage --system` shortcuts (on no list), the
  parse, the sandbox seal, the config load and every handler. A form on no list is refused, so a read the list misses
  costs a rephrase or a message to the lead. 0384's refusal in `queue.actor()`, `actor_env` and `actor_for` stay: they
  hold for a direct call and for the scripts, which do not pass through ccp's entry.
- `docs/cli/01-model.md`, beside the `notify sent` row: run as `director`, ccp runs only the listed reads and
  `notify sent --via director`, and refuses every other command (exit 2).
- `ccp/notify.py`: `VIAS` gains `director`. `--via director` is refused (exit 2) unless the actor is `director`;
  the actor `director` is refused any other `--via`; `--via director` in a product without a director is refused.
  `upgrade` is recorded the same way.
- `notify.orientation_tail`, in a product with a director: the pending notices are the director's to send, the
  lead's only while the director's session is not running, and the call shown is `ACTOR=director ccp notify sent …
  --via director` where the channel is `lead` or there is none. Without a director the tail is unchanged.
- `docs/cli/01-model.md`'s `notify sent` row shows `--via command|lead|director` and the Who column "lead, or the
  director".
- Tests in `tests/test_notify_director.py` (new), one per script writer in `ScriptWriters`, each run as
  `ACTOR=director` (and `emit-event.sh` with `--actor director` too) on a scratch queue that holds nothing after;
  `TheEntry` runs `ccp` itself under `ACTOR=director` on a scratch product and compares the queue before and after.
  `TheEntry.test_an_abbreviated_actor_flag_naming_the_director_is_refused` runs `ccp tasks estimate <id> --act
  director` with no `ACTOR` and expects exit 2 and no queue change;
  `TheEntry.test_a_without_flag_is_read_as_argparse_reads_it` calls `entry_refusal` on `where --register-d`, `where
  --register-director=x` and `where --register` as the director and expects a refusal for each.
  `TheEntry.test_every_other_form_is_refused` walks `cli.build_parser()`'s subparsers to every command (as
  `tests/test_cli_reference.py`'s `node_of` does) and asserts `queue.entry_refusal(<its words>, ("director",))` is not
  None for every command on neither `LIMITED_READS` nor `ACTOR_FORMS`, and for `notify sent` without `--via director`;
  it also asserts the walk reached every command `LEAD_ONLY` names, so an empty walk cannot pass.

**How this fits with 0191** (on hold; its `paths` hold all of `tests/` and the SPEC): it ends ADR-0043's grace
release and touches no notice; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; the SPEC, for the operator to sign (ADR-0047 D7):

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the sentence before the bullets:
  > The plane owns the trigger, the content and the record; the lead dispatches; the channel is configuration.

  PROPOSED:
  > The plane owns the trigger, the content and the record; the lead dispatches, or in a product with a director (§2.7) the director; the channel is configuration.

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the record bullet's first sentence:
  > - **Record.** `ccp notify sent <trigger> [--task ID] [--id ID] --via command|lead [--note TEXT]` writes a `notify` `sent` event (`trigger`, `project`, `task`, `id`, `via`, `by`: the seat it was run as, `ok`, `note`).

  PROPOSED:
  > - **Record.** `ccp notify sent <trigger> [--task ID] [--id ID] --via command|lead|director [--note TEXT]` writes a `notify` `sent` event (`trigger`, `project`, `task`, `id`, `via`, `by`: the seat it was run as, `ok`, `note`). `--via director` is refused unless it is run as the actor `director` (§2.7); run as that actor, `notify sent` refuses any other `--via`, and that actor may run no other recording command.

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the record bullet's trigger `other` sentence:
  > A notice the lead sends on its own judgment is trigger `other` with a one-line `--note` (ids and a short reason, no content); `other` without one is refused (exit 2).

  PROPOSED:
  > A notice the lead, or the director in a product with one, sends on its own judgment is trigger `other` with a one-line `--note` (ids and a short reason, no content); `other` without one is refused (exit 2).

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the record bullet's last sentence:
  > `ccp notify pending` lists every notice fired with no later `sent` event for the same trigger, task and id with `ok` true, once however often it fired, so a trigger that fired while the lead was idle is still found.

  PROPOSED:
  > `ccp notify pending` lists every notice fired with no later `sent` event for the same trigger, task and id with `ok` true, once however often it fired, so a trigger that fired while the dispatching seat (the lead, or the director in a product with one) was idle or not running is still found.

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the `command` channel item:
  > the unattended channel `ccp` runs on each trigger but `upgrade`, which is only recorded for the lead to dispatch,

  PROPOSED:
  > the unattended channel `ccp` runs on each trigger but `upgrade`, which is only recorded for the lead, or the director in a product with one, to dispatch,

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the `lead` channel item:
  > - `lead`, `{"tool": …, "to": …}`, both non-empty, single-line strings: the lead sends each notice with that tool from its own session (a tool that exists only there, such as an MCP mail or chat server).

  PROPOSED:
  > - `lead`, `{"tool": …, "to": …}`, both non-empty, single-line strings: the lead, or the director in a product with one, sends each notice with that tool from its own session (a tool that exists only there, such as an MCP mail or chat server). In a product with a director the tool must exist in the director's session, and in the lead's too while the lead dispatches for it.

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the channels bullet's last item:
  > - With neither, the lead's session is the route: the lead brings the notice to the operator there (§17.10).

  PROPOSED:
  > - With neither, the lead's session is the route: the lead brings the notice to the operator there (§17.10). In a product with a director, the director's session is the route, and the director brings it.

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the seats bullet:
  > - **Seats.** Of the seats, only the lead sends (the command is `ccp`'s). With a `lead` channel it renders each pending notice, sends it with the tool and records it (`--via lead`); it may also send on its own judgment (trigger `other`). The runner and the workers never send; `by` records the seat a `sent` was run as (`$ACTOR` when it names a ledger actor, else `design-seat`).

  PROPOSED:
  > - **Seats.** Of the seats, only the lead sends, or, in a product with a director (§2.7), the director (the command is `ccp`'s). With a `lead` channel the sending seat renders each pending notice, sends it with the tool and records it (`--via lead`, or `--via director` for the director); either may also send on its own judgment (trigger `other`). With a director, the lead sends only while the director's session is not running. The runner and the workers never send; `by` records the seat a `sent` was run as (`$ACTOR` when it names a ledger actor, else `design-seat`).

  CURRENT (`docs/spec/01-model.md` at `f2afab62`), §3.6, the best-effort bullet:
  > - Sending is best effort: a command that fails or overruns its timeout is a `notify:` warning on the step, which has happened all the same, and its notice stays pending for the lead.

  PROPOSED:
  > - Sending is best effort: a command that fails or overruns its timeout is a `notify:` warning on the step, which has happened all the same, and its notice stays pending for the lead, or the director in a product with one.

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.10, its route sentence:
  > With neither, the lead's session is the route.

  PROPOSED:
  > With neither, the lead's session is the route, or the director's in a product with one.

  CURRENT (`docs/spec/02-delivery.md` at `f2afab62`), §17.10, in the same paragraph:
  > of the seats only the lead sends it

  PROPOSED:
  > of the seats only the lead, or the director in a product with one (§3.6), sends it

  The rest of §3.6 and §17.10 is unchanged.
- **Out:** the director's skill, which tells it how to render and send (task 6); the hook (8a, 8b); `ccp where
  --register-director`, which task 8a adds to the director's forms with the command; telling whether the director's
  session is running (the lead's judgement, D7).

## dod_checks

- id: `spec-01`
  story: As the operator, §3.6 and §17.10 say what I signed: in a product with a director, the director dispatches my notices.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0387`.
  expect: exit 0, every PROPOSED passage found.
  dry run (`f2afab62`, with this brief): exit 1, none of the 11 PROPOSED passages found.
- id: `code-01`
  story: As the director, I record each notice I send with `--via director`, and no other seat can record one that way.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_notify_director.Record.test_the_director_records_a_sent_via_director tests.test_notify_director.Record.test_via_director_is_refused_to_any_other_actor tests.test_notify_director.Record.test_the_director_may_use_no_other_via tests.test_notify_director.Record.test_a_sent_by_either_seat_clears_the_pending_notice tests.test_notify tests.test_notify_lead tests.test_notify_upgrade`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 4 errors: the module does not exist (the named modules pass).
- id: `code-02`
  story: As the operator, a command run as the director that would record anything but a notice sent is refused before it writes.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF 'os.environ.get("ACTOR")' -- ccp ':!ccp/queue.py'`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_notify_director.OtherRecords.test_each_reader_of_actor_refuses_the_director tests.test_notify_director.OtherRecords.test_a_step_that_fires_a_notice_still_refuses_the_director`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 4 lines; step 2 exit 1, 2 errors: the module does not exist.
- id: `code-04`
  story: As the operator, a script run as the director that would record anything is refused before it writes, and every other actor records as before.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `` git grep -nF -e 'environ.get("ACTOR")' -e '${ACTOR:' -- scripts plugin ``.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_notify_director.ScriptWriters.test_emit_event_refuses_the_director tests.test_notify_director.ScriptWriters.test_set_waiting_on_refuses_the_director tests.test_notify_director.ScriptWriters.test_write_prompt_audit_refuses_the_director tests.test_notify_director.ScriptWriters.test_heartbeat_refuses_the_director tests.test_notify_director.ScriptWriters.test_spec_maintainer_raise_and_process_refuse_the_director tests.test_notify_director.ScriptWriters.test_team_sh_gate_open_refuses_the_director tests.test_promptaudit tests.test_wait_reasons tests.test_spec_maintainer_blocked tests.test_team_hosting.TestGates`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 5 lines; step 2 exit 1, 6 errors: the module does not exist (the named modules pass).
- id: `code-05`
  story: As the operator, ccp refuses the director every command but its reads and its one write, before anything is written, so a command that records a fixed actor cannot record as another seat.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_notify_director.TheEntry.test_report_as_the_director_is_refused_with_no_queue_change tests.test_notify_director.TheEntry.test_prompt_as_the_director_is_refused_with_no_queue_change tests.test_notify_director.TheEntry.test_an_actor_flag_naming_the_director_is_refused tests.test_notify_director.TheEntry.test_an_abbreviated_actor_flag_naming_the_director_is_refused tests.test_notify_director.TheEntry.test_a_without_flag_is_read_as_argparse_reads_it tests.test_notify_director.TheEntry.test_every_other_form_is_refused tests.test_notify_director.TheEntry.test_board_status_runs_as_the_director tests.test_notify_director.TheEntry.test_notify_sent_via_director_runs_as_the_director tests.test_notify_director.TheEntry.test_every_listed_form_is_a_ccp_command tests.test_cli_reference`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 9 errors: the module does not exist (`tests.test_cli_reference` passes).
- id: `code-03`
  story: As the director, the session tail tells me the pending notices are mine to send, with the call that records them.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_notify_director.Tail.test_with_a_director_the_tail_names_the_director_and_its_call tests.test_notify_director.Tail.test_without_a_director_the_tail_is_unchanged`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 2 errors: the module does not exist.

## Implementation notes

- Premises re-measured at `e9b8dbc6`: the four `os.environ.get("ACTOR")` readers in ccp, the five script lines and the
  five `seat_actor(` lines are as the Context states.
- `lib.ACTOR_RECORDS[DIRECTOR]` holds `("notify", "sent")`; `lib.LIMITED_READS` and `lib.ACTOR_FORMS` sit beside it.
  `queue.actor_for`, `queue.actor_env`, `queue.flag_values` and `queue.entry_refusal` are as ruled; `cli.main` calls
  the entry first, on its words before any `--` (the words after it are another program's, or a ccp of their own,
  whose entry reads them), with `ACTOR` and every `--actor` value (`queue.entry_actors`, so ccp's one reader of
  `ACTOR` stays `ccp/queue.py`, as code-02's grep holds).
- A flag-and-value form (`--via director`) matches only when every word argparse could read as `--via` is
  `--via director` or `--via=director`, so `--via director --vi lead` is refused too.
- `notify.via_refusal` holds the three refusals on plain values; `record_sent` reads its actor through
  `actor_for("notify", "sent", LEAD)` and refuses what `via_refusal` names (exit 2 through `toolkit`). "A product
  with a director" is the loaded plane.json's `director` block, as the orientation tail reads it.
- The tail, with a director, shows the director's call for every pending row, not only where the channel is `lead`
  or none: a pending row under a `command` channel is one whose command failed, which §3.6 leaves pending "for the
  lead, or the director", and the director can record no other `--via`.
- `docs/cli/01-model.md`'s row carries the entry's clause without "(exit 2)": house rule E25's check refuses an exit
  code in docs/cli.
- `tasks next --allow-overdue` now catches the reader's refusal (exit 2) rather than raising; `prompt.py`'s reader is
  reached only after `audit`'s `queue.actor()`, which refuses the director first, so no test reaches it.

## Verification notes
- 2026-12-10 — verifier, PR #475 head `98a698e` (squash `db82f73`): APPROVE. Passed: spec-01, code-01, code-02, code-04, code-05, code-03. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0387-the-director-dispatches-the-operator-s-notices-and-records-them-via-director.json.

