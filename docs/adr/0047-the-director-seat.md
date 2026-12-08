---
id: ADR-0047
title: "The director seat"
status: proposed
date: "2026-12-08"
deciders: operator
spec_refs: [S2, S3, S5, S8, S9, S17, S23]
amends: ["ADR-0043 D9", "ADR-0006", "ADR-0039"]
requires: ["D2 D1", "D3 D1", "D4 D3", "D5 D4", "D6 D2", "D6 D3", "D7 D1", "D9 D1"]
notes: |-
  Proposed from a managed product's plane proposals for a product-level director seat, which the
  operator accepted as one feature on 2026-11-24, and from the operator's rulings of that day,
  quoted in Context. It adds a seat, moves part of the operator's authority to it by delegation and
  changes SPEC rules (listed per decision), so the operator decides it. The SPEC text under each
  decision is drafted for the operator's signature at tasking (§31); nothing here changes the SPEC.
  D10 and D11 record two rulings of the same message that are already built (tasks 0337 and 0338).
decisions:
  - "D10 built"
  - "D11 built"
---
# ADR-0047 — The director seat

## Context

A managed product ran a "director" session beside its lead for some weeks and proposed it as a
standard seat. The director plans ahead, keeps the product's roadmap, runs prototypes and research
through its own teammates, and writes briefs that the lead turns into ADRs and tasks. The proposals
asked for three things the plane does not have:

- **A seat between the lead and the operator.** Today only the design seat brings a decision to
  the operator (§3.1, `docs/spec/01-model.md:158`), and the operator decides every escalation
  personally.
- **Delegated approvals.** The operator wanted routine approvals off their desk: sign-offs on text
  that follows from an accepted brief, ADR acceptance that carries out a brief, and spec answers
  that follow from the docs. Today a sign-off is "the operator's sign-off" (§3.5) and nothing
  records who else may give one.
- **Its own notices.** Today "of the seats, only the lead sends" (§3.6, ADR-0039).

The operator ruled the shape on 2026-11-24. Confirmed in the lead's session ("director rulings
confirmed"):

> 1. The director is a full seat in §2.1. Blockers go to the director first, and it escalates to
>    the operator only what it can't resolve.
> 2. A director sign-off counts as the operator's for claim and close, as a delegated sign-off:
>    within a configured scope, recorded as delegated, and reversible by the operator.
> 3. The director sends its own operator notices, recorded `--via director`. That is its only ccp
>    write.

The lead's recommendations, which the operator accepted ("Agree with all recommendations. Go
ahead."):

> - The runner keeps raising blockers to the lead, and the lead forwards to the director what it
>   can't resolve. The runner cannot message another session.
> - Reversing a delegated sign-off after a merge gets a follow-up task, never an automatic revert.
> - ADR acceptance and spec answers can be delegated to the director, within the delegation scope.
> - The director dispatches the notices ccp fires.
> - The operator records carve-outs themselves. A relayed carve-out is never recorded.

In the same message the operator also made `architect.rules_max_lines`, `architect.notes_due`,
`architect.max_new_tasks`, `task_log.dry_run` and `docs.workers` settings again, reversing part of
ADR-0043 D9's appendix, and let a feature task cite `adr_refs` in place of `spec_refs` (§5.4). Both
are built; D10 and D11 record them.

Two limits shape the mechanics:

- **The director is a separate session.** The runner is the lead's teammate. It reaches the lead
  through the team mailbox and no other session (§2.2).
- **The harness distrusts relays.** A message from another session is not the user's word, and
  an approval relayed by another agent is untrusted (§17.9, Harness limits). Authority has to rest
  on the operator's written grant, not on a message.

## Options considered

1. **The director as a role inside the lead's session.** No new seat. The lead's context would
   carry planning and prototypes as well as delivery, and §2.3 forbids combined seats. Rejected.
2. **The director as a teammate of the lead.** The lead could message it. But a teammate is not
   restored on `/resume` (§2.2), and the operator talks to the director directly, for long
   stretches. Rejected.
3. **A peer interactive session with its own ccp writes** (sign-off, gate decide, adr status). It
   is the most direct, but it gives a second session the lead's recording commands. Two seats
   would then write the task log's records, and the "one write" ruling would not hold. Rejected.
4. **A peer interactive session whose decisions the lead records.** The director decides by
   message, the lead records the decision as the director's, and the plane checks it against the
   operator's written grant. The director's only ccp write is its notices. Chosen.

## Decision

### D1. The director is a seat of the product

The director is an interactive Claude Code session that the operator launches and talks to, in
the product's main checkout. It is not a teammate: the lead cannot spawn, message by mailbox,
rotate or stop it, and the runner cannot reach it. A product has a director when its `plane.json`
has a `director` block (D3). Without the block nothing in this ADR applies and every rule reads as
today.

- **What it does:**
  - It keeps the product's direction records under `director.dir` (default `docs/director/`): a
    roadmap, briefs, a state file it boots from, and an ideas registry. These are product records,
    and the plane ships their templates only (D9).
  - It runs research and prototypes as its own background teammates, which write only under its
    directory. Their results inform briefs, never a task's evidence (§2.3).
  - It writes briefs that the lead turns into proposed ADRs. The lead never reopens what a brief
    records as decided with the operator.
  - It decides what the lead forwards to it (D2), within its delegation (D3–D6), by message to the
    lead, who records the decision.
  - It dispatches the operator's notices (D7).
- **What it must not do:**
  - edit ADRs, the SPEC, PROJECT, task files, source or tests;
  - run any ccp write other than `ccp notify sent --via director` (D7);
  - direct the runners: it asks the lead;
  - decide beyond its delegation, change its own delegation, or record a carve-out (D8).
- **Its tools:**
  - the operator's interactive session, with ccp's read commands (the board, `ccp tasks list`,
    `ccp notify pending`, `ccp notify render`);
  - the `ccp:director` skill (D9);
  - the notify tool named in `notify.lead`, when one is configured;
  - git, to commit its own records by explicit path only, because it shares the checkout with
    the lead.
- **Its ledger actor:** `director`, used only by its notices.
- **Its model:** the operator's choice, as for the lead. ccp writes none.
- **Its session name:** `<project_id>-director`; the lead's is `<project_id>-lead`. Both are
  constants. `ccp where` and the orientation print them. The orientation names the director among
  the seats and tells every interactive session to confirm its role with the operator before it
  acts as one. A restarted director boots from its state file, and the lead resends what was
  waiting on it.

**SPEC changes.**

§2.1, the seat table. CURRENT: there is no director row. PROPOSED, a row after the design seat:

> | **Director** (product direction, delegated approver) | an interactive session the operator launches in the product's main checkout, beside the lead; not a teammate (§2.7) | keep the product's direction records under `director.dir`; run research and prototype teammates that write only there; decide what the lead forwards to it, within its delegation (§3.7); talk product direction with the operator; dispatch the operator's notices (§3.6) | edit ADRs, SPEC, PROJECT, task files, source or tests; run a ccp write other than `ccp notify sent --via director`; direct runners; decide beyond its delegation or change it; record a carve-out (§17.9) |

§2.2, last bullet. CURRENT:

> - The route to the operator is the lead's session, and on the triggers of §3.6 the product's notify channel as well.

PROPOSED:

> - The route to the operator is the lead's session, and on the triggers of §3.6 the product's notify channel as well. In a product with a director (§2.7) the route runs through it: the lead forwards what it cannot resolve to the director, which brings to the operator what it cannot resolve.

§2.3, second bullet, first two sentences. CURRENT:

> - **The seat that rules never produces the evidence it rules on.** The seats that rule on a task are the lead and the runner at a gate.

PROPOSED:

> - **The seat that rules never produces the evidence it rules on.** The seats that rule on a task are the lead, the runner at a gate, and the director when it decides within its delegation (§3.7). The director's research and prototypes are never a task's evidence.

New §2.7. CURRENT: none. PROPOSED:

> ### 2.7 The director
>
> A product with a `director` block in `plane.json` (§8.1) has a director: an interactive Claude Code session the operator launches in the product's main checkout, named `<project_id>-director` (the lead is `<project_id>-lead`; `ccp where` prints both). It is not a teammate: the lead cannot spawn, rotate or stop it, and the runner cannot message it. Its model is the operator's choice. It keeps the product's direction records (roadmap, briefs, state, ideas) under `director.dir` and commits them by explicit path; it runs research and prototypes as its own teammates, which write only there. It decides what the lead forwards to it (§17.9, §17.6) within its delegation (§3.7), by message to the lead, which records each decision as the director's. Its one ccp write is `ccp notify sent --via director` (§3.6), as the ledger actor `director`. Its protocol is the plugin's `director` skill.

§8.1, the block table. CURRENT: no `director` row. PROPOSED, a row:

> | `director` | the director seat and its delegation: `dir`, `grant`, `sign_off`, `review_points`, `adrs`, `spec_answers`, `gates` | §2.7, §3.7 |

§9.3, the bullet on how questions flow. CURRENT:

> - how questions flow: implementation questions go to the runner, spec questions to the design seat, and only the design seat may bring a question to the operator; on the triggers of §3.6 the operator is also notified (the plane names the triggers, the product the channel);

PROPOSED:

> - how questions flow: implementation questions go to the runner, spec questions to the design seat, and only the design seat may bring a question to the operator, or, in a product with a director, to the director, which brings to the operator what it cannot resolve; on the triggers of §3.6 the operator is also notified (the plane names the triggers, the product the channel);
> - in a product with a director, the session names of the lead and the director, and that an interactive session confirms its role with the operator before acting as either;

§23.2, the actors sentence. CURRENT:

> Actors are seat ids (`design-seat` for the lead, `task-runner` for a runner, `task-verifier` for the verifier subagent), `operator` and `system`.

PROPOSED:

> Actors are seat ids (`design-seat` for the lead, `task-runner` for a runner, `task-verifier` for the verifier subagent, `director` for the director, which writes only `notify` `sent`), `operator` and `system`.

**Code (estimate).** `ccp/config.py` and `contracts/plane_config.schema.json` (the block); `ccp/lib.py`
`ACTORS` and the contracts' actor enums; `ccp where`; `plugin/orientation.md` and
`plugin/hooks/orientation.sh`. About 150 lines of code and 60 of tests, mostly the block's loader.

### D2. Blockers run runner → lead → director → operator

The runner's routes do not change: it raises spec questions and gates to the lead (§17.3, §17.9).
The lead decides what it can, as today. What it would have brought to the operator it forwards to
the director instead, by a cross-session message, after recording the hand-off:

- **A gate:** `team.sh gate ask-director <id>` sets the file to `waiting_director` and the task's
  `waiting_on` to `director`, and records `gate`/`escalated` with `to: director`. When the
  director decides within its delegation (D3), the lead records it with `gate decide … --by
  director`: `decided_by: director_via_design_seat`, `authority` the grant. When the director
  cannot resolve it, the lead runs `gate ask-operator`, as today, which fires `decision`.
- **A spec question:** a new verdict, `needs_director`, moves the blocked tasks to
  `waiting_on=director`. The director's answer is recorded as a `resolved` ruling with
  `answered_by: director_via_maintainer` (D6). When the director cannot resolve it, the lead
  rewrites the answer as `needs_operator`, as today.
- `director` is a blocker kind on the board. It is not a §3.6 trigger: the operator is not told
  about what the director still holds.

A gate or question in a class the operator keeps (D3) goes straight to `ask-operator` or
`needs_operator`. The director still sees it, because it dispatches the notice (D7).

**SPEC changes.**

§17.1, third sentence. CURRENT:

> Whatever needs the operator is raised in the lead's session (§17.10), and on a trigger of §3.6 reaches the product's notify channel too.

PROPOSED:

> Whatever needs the operator is raised in the lead's session (§17.10), and on a trigger of §3.6 reaches the product's notify channel too. In a product with a director (§2.7), the lead forwards it to the director first, which brings to the operator what it cannot resolve.

§17.2, after the table. CURRENT:

> Only the spec maintainer may return `needs_operator`; seats never contact the operator about spec questions.

PROPOSED:

> Only the spec maintainer may return `needs_operator` or, in a product with a director, `needs_director`; seats never contact the operator about spec questions. With a director, the spec maintainer returns `needs_director` for what it would have returned `needs_operator`, except a question in a class the operator keeps (§3.7).

§17.5, the verdict table. CURRENT: three rows. PROPOSED, a fourth row:

> | `needs_director` | `reasoning`, `question_for_operator` (the question, for the director) | Moves the blocked tasks to `waiting_on=director` and prints `wait_for_lead` |

§17.8, the waits sentence. CURRENT:

> `waiting_on` is `spec_maintainer` while a question is open and `operator_decision` once escalated, `detail` naming the `question_id`; both are blocker kinds.

PROPOSED:

> `waiting_on` is `spec_maintainer` while a question is open, `director` once forwarded to the director, and `operator_decision` once escalated, `detail` naming the `question_id`; all three are blocker kinds.

§17.9, the gate command table. CURRENT: no `ask-director` row. PROPOSED, a row before `gate ask-operator`:

> | `gate ask-director <id>` | lead | file `waiting_director`; `waiting_on=director`; `gate`/`escalated` with `to: director` |

and in the `gate decide` row, CURRENT "`decided_by` (`design_seat`, or `operator_via_design_seat` after `ask-operator`)", PROPOSED "`decided_by` (`design_seat`, `director_via_design_seat` with `--by director` after `ask-director`, or `operator_via_design_seat` after `ask-operator`)".

§17.10, first sentence. CURRENT:

> Whatever needs the operator is raised in the lead's session: the runner's question or gate reaches the lead through the mailbox, and the lead asks the operator or decides it (§17.9).

PROPOSED:

> Whatever needs the operator is raised in the lead's session: the runner's question or gate reaches the lead through the mailbox, and the lead asks the operator or decides it (§17.9). In a product with a director, the lead forwards it to the director by message instead, and records the hand-off (`gate ask-director`, `needs_director`); the director decides within its delegation (§3.7) or tells the lead to take it to the operator.

§23.2, the `waiting_on` reasons: `director` is added to the list.

**Code (estimate).** `scripts/team.sh`, `scripts/observability/team.py` and `ccp/gateledger.py` (`ask-director`,
`--by director`); `scripts/observability/spec_maintainer.py` (`needs_director`);
`contracts/escalation.schema.json`, `contracts/question_answer.schema.json`; the wait reasons
in `ccp/lib.py` and the board. About 200 lines and 120 of tests. The runner's definition does not
change.

### D3. The delegation is a written grant with a scope

The `director` block holds the operator's grant:

| Key | Default | Meaning |
|---|---|---|
| `dir` | `docs/director/` | where the director's records live |
| `grant` | none | where and when the operator gave the delegation: a one-line reference (date and words, or a document path). Required when any authority below is on |
| `sign_off` | `[]` | the sign-off stages the director may give: `brief`, `build` |
| `review_points` | `[]` (every point) | the review points its sign-offs and ADR acceptances may cover |
| `adrs` | `false` | it may accept a proposed ADR (D6) |
| `spec_answers` | `false` | it may answer a spec question forwarded to it (D6) |
| `gates` | `false` | it may decide a gate forwarded to it, in a class it may take |

With every authority off, the director plans and forwards, and decides nothing. The lead edits
the block only on the operator's own word in the lead's session. A change to the delegation is a
carve-out (D8), so a relayed one is never written.

**What the operator keeps.** No delegation covers these. Each goes to the operator:

- money: spend, payments, the allowance checkpoint (the `spend` gate class);
- legal and compliance matters;
- a decision that contradicts one the operator recorded: PROJECT, the SPEC, the plan, an ADR the
  operator accepted, a task, a commit attributed to them;
- credentials, single sign-on and re-authentication, and anything else that needs the operator's
  hands (the `credential` and `reauth` classes);
- promotion to production, and an irreversible destructive operation without a verified backup;
- the delegation itself, and any carve-out from an operator gate.

These are the classes §17.9 already makes the lead bring to the operator. The director takes
over only what the lead decides today by judgement to bring to the operator. A decision the
director recorded within its delegation is not "a decision the operator recorded": the director
may revise its own, never the operator's.

**SPEC changes.**

New §3.7. CURRENT: none. PROPOSED:

> ### 3.7 Delegation to the director
>
> In a product with a director (§2.7), the operator delegates to it, in writing, what `plane.json` `director` grants: `sign_off` (the stages it may sign, `brief`, `build`), `adrs` (accepting a proposed ADR), `spec_answers` (answering a spec question forwarded to it), `gates` (deciding a gate forwarded to it), and `review_points` (the points its sign-offs and acceptances may cover; empty, every point). `grant` names where and when the operator gave it, and is required when any of these is on; every authority is off by default. A delegated decision is recorded as the director's, with the grant, and counts as the operator's for what it covers. The operator may reverse it (§3.5). No delegation covers: money; legal or compliance matters; contradicting a decision the operator recorded (a decision the director recorded within its delegation is the director's, and it may revise it); credentials, single sign-on, re-authentication or anything else that needs the operator's hands; production promotion, or an irreversible destructive operation without a verified backup; the delegation itself, or a carve-out from an operator gate (§17.9).

§3.1, first bullet. CURRENT:

> - The operator is an escalation gate, not the message bus. Only the design seat brings a decision to the operator, in its own session (§17). The plane names when the operator must hear, and the product names the channel (§3.6).

PROPOSED:

> - The operator is an escalation gate, not the message bus. Only the design seat brings a decision to the operator, in its own session (§17); in a product with a director (§2.7), the design seat brings it to the director, and the director brings to the operator what it cannot resolve within its delegation (§3.7). The plane names when the operator must hear, and the product names the channel (§3.6).

§3.1, third bullet. CURRENT:

> - The operator's own records (PROJECT with the design seat, the ADRs they accept, approvals of SPEC changes, §31) are what the design seat answers to.

PROPOSED:

> - The operator's own records (PROJECT with the design seat, the ADRs they accept, approvals of SPEC changes, §31) are what the design seat answers to, and so are the director's records within its delegation (§3.7), which never override the operator's own.

§3.3, a sentence at the end. CURRENT: none. PROPOSED:

> In a product with a director, a gate the design seat would bring to the operator by its own judgement goes to the director first (§17.9); a gate in a class §3.7 keeps for the operator goes to the operator.

**Code (estimate).** Part of D1's loader: the keys, their defaults, `grant` required when an
authority is on. About 40 lines and 40 of tests.

### D4. A director sign-off is recorded as delegated

The director gives its sign-off words to the lead by message, naming the task, the stage and the
head. The lead records them with `ccp tasks sign-off <id> --by director --words "…"`.

- **The record:** with `--by director`, the `sign_off` `recorded` event also carries
  `delegated_from: operator` and `grant`, the block's grant.
- **The scope check:** the command refuses (exit 2), naming the key, when `director.sign_off`
  lacks the stage, or when `director.review_points` is set and does not name the task's review
  point.
- **Claim and close** accept a delegated sign-off as the operator's. They check its scope again
  against the `plane.json` they read: a sign-off that the grant no longer covers does not hold, and
  the message names the key. A narrowed grant therefore reverses what it no longer covers.
- **New head, new words:** a `build` sign-off covers one head, as today. A new head needs the
  director's new words.

**SPEC changes.**

§3.5, the recording paragraph's first sentence. CURRENT:

> The lead records each sign-off with `ccp tasks sign-off <id> --by <who> --words "…" [--stage brief|build] [--head <sha>] [--at <date>]`: a `sign_off` `recorded` event in the ledger (§23.2) with `stage`, `by`, `words` and `head`; the event's `at` is when.

PROPOSED:

> The lead records each sign-off with `ccp tasks sign-off <id> --by <who> --words "…" [--stage brief|build] [--head <sha>] [--at <date>]`: a `sign_off` `recorded` event in the ledger (§23.2) with `stage`, `by`, `words` and `head`; the event's `at` is when. `--by director` records the director's sign-off, given within its delegation (§3.7), as delegated: the event also carries `delegated_from: operator` and `grant`. The command refuses (exit 2), naming the key, a stage `director.sign_off` does not list, or a task whose review point `director.review_points`, when set, does not name. Claim and close accept a delegated sign-off as the operator's while the grant still covers it, and name the key when it does not.

**Code (estimate).** `ccp/lifecycle.py` `sign_off` and `sign_off_gaps`; `ccp/cli.py`; the event
description in `contracts/observability_event.schema.json`. About 80 lines and 100 of tests.

### D5. The operator reverses a delegated sign-off; after a merge, by a follow-up task

`ccp tasks sign-off <id> --revoke --stage S --by operator --words "…" [--follow-up <task_id>]`
records a `sign_off` `revoked` event. The lead runs it only on the operator's own word (D8).

- It refuses a stage with no delegated sign-off on record. The operator's own sign-off is changed
  by amending the task, as today.
- **Before the merge:** the revoked sign-off no longer holds, and claim and close refuse as if
  none were recorded. A task already claimed stays claimed; its close refuses until the operator
  or the director signs again, or the lead amends the task.
- **After the merge** (the task `done`): nothing reverts. The command requires `--follow-up`,
  naming a `pending` task in the task log at the integration tip that undoes or changes what the
  revoked text allowed. The lead writes it.

**SPEC changes.**

§3.5, a paragraph after the recording paragraph. CURRENT: none. PROPOSED:

> The operator reverses a delegated sign-off with `ccp tasks sign-off <id> --revoke --stage <stage> --by operator --words "…" [--follow-up <task_id>]`, which the lead runs on the operator's own word (§17.9): a `sign_off` `revoked` event. It refuses (exit 2) a stage with no delegated sign-off on record. A revoked sign-off no longer holds for claim or close. For a task already `done` nothing is reverted: the command requires `--follow-up`, naming a `pending` task at the integration tip that changes what the revoked text allowed.

**Code (estimate).** `ccp/lifecycle.py`, `ccp/cli.py`, the event description. About 60 lines and
80 of tests.

### D6. ADR acceptance, spec answers and gates may be delegated

Each authority holds only when D3's block turns it on.

- **ADR acceptance** (`director.adrs`): the lead accepts a proposed ADR on the director's words
  with `ccp adr status N accepted --by director --note "…"`. The dated note reads `director
  (delegated, <grant>): <words>`, and the ADR's `deciders` reads `director (delegated)`. The
  command refuses when `director.adrs` is off, or when `director.review_points` is set and the
  ADR's `review_points` name a point outside it. The operator reverses an acceptance with the
  moves that exist: retire or supersede the ADR. A follow-up task is written for each decision
  already built.
- **Spec answers** (`director.spec_answers`): an answer to a question forwarded with
  `needs_director` is recorded as `resolved`, with `answered_by: director_via_maintainer` and
  `grant`. `process` refuses it when `director.spec_answers` is off. The operator reverses it with
  a new answer under `supersedes`, as a rewritten answer is today, and with a follow-up task when
  a task built on it has merged.
- **Gates** (`director.gates`): D2's `gate decide --by director`. It refuses the classes §3.7
  keeps (`spend`, `credential`, `reauth`) and is refused when `director.gates` is off.

**SPEC changes.**

§6.6, the `status` command. CURRENT:

> - `status N <status> [--note T]` — a move §6.4 allows (`superseded` only through `supersede`);

PROPOSED:

> - `status N <status> [--note T] [--by director]` — a move §6.4 allows (`superseded` only through `supersede`); `--by director` records an acceptance the director gave within its delegation (§3.7): the note reads `director (delegated, <grant>)` and `deciders` `director (delegated)`, and it is refused when `director.adrs` is off or the ADR's review points lie outside `director.review_points`;

§17.5, the `answered_by` sentence. CURRENT:

> `answered_by` is `spec_maintainer`, or `operator_via_maintainer` after the operator rules.

PROPOSED:

> `answered_by` is `spec_maintainer`, `director_via_maintainer` after the director rules within its delegation (§3.7; the answer also carries `grant`, and `process` refuses it when `director.spec_answers` is off), or `operator_via_maintainer` after the operator rules.

§17.6, a sentence at the end. CURRENT: none. PROPOSED:

> A `needs_director` question the director resolves is recorded the same way, with `answered_by: director_via_maintainer`.

§31.2. CURRENT:

> Standing decisions are ADRs in the format of §6.

PROPOSED:

> Standing decisions are ADRs in the format of §6. In a product with a director, an ADR the director accepts within its delegation (§3.7) is accepted as the director's, and the operator may retire or supersede it.

**Code (estimate).** `ccp/adr.py` (`status --by director`, the scope check);
`scripts/observability/spec_maintainer.py`; the gate class check in D2's code. About 100 lines and
100 of tests.

### D7. The director dispatches the operator's notices

In a product with a director, the director renders and sends each pending notice
(`ccp notify pending`) with the `notify.lead` tool from its own session. It records each one with
`ACTOR=director ccp notify sent <trigger> … --via director`, and it may send on its own judgement
(trigger `other`, with a `--note`), at its milestones for example. The `command` channel is
unchanged: ccp runs it. `upgrade` is dispatched the same way.

- `--via director` is refused unless the actor is `director`.
- Every other recording command refuses the actor `director`, which keeps D1's "one write".
- A notice is pending until a `sent` with `ok` true is recorded, whoever records it. The lead
  dispatches only while the director's session is not running (Open question 5).

**SPEC changes.**

§3.6, the record bullet's first sentence. CURRENT:

> - **Record.** `ccp notify sent <trigger> [--task ID] [--id ID] --via command|lead [--note TEXT]` writes a `notify` `sent` event (`trigger`, `project`, `task`, `id`, `via`, `by`: the seat it was run as, `ok`, `note`).

PROPOSED:

> - **Record.** `ccp notify sent <trigger> [--task ID] [--id ID] --via command|lead|director [--note TEXT]` writes a `notify` `sent` event (`trigger`, `project`, `task`, `id`, `via`, `by`: the seat it was run as, `ok`, `note`). `--via director` is refused unless it is run as the actor `director` (§2.7), and that actor may run no other recording command.

§3.6, the seats bullet. CURRENT:

> - **Seats.** Of the seats, only the lead sends (the command is `ccp`'s). With a `lead` channel it renders each pending notice, sends it with the tool and records it (`--via lead`); it may also send on its own judgment (trigger `other`). The runner and the workers never send; `by` records the seat a `sent` was run as (`$ACTOR` when it names a ledger actor, else `design-seat`).

PROPOSED:

> - **Seats.** Of the seats, only the lead sends, or, in a product with a director (§2.7), the director (the command is `ccp`'s). With a `lead` channel the sending seat renders each pending notice, sends it with the tool and records it (`--via lead`, or `--via director` for the director); either may also send on its own judgment (trigger `other`). With a director, the lead sends only while the director's session is not running. The runner and the workers never send; `by` records the seat a `sent` was run as (`$ACTOR` when it names a ledger actor, else `design-seat`).

§17.10, the clause "of the seats only the lead sends it" becomes "of the seats only the lead, or the
director in a product with one (§3.6), sends it".

**Code (estimate).** `ccp/notify.py` (`VIAS`, the actor check); the actor guard in
`ccp/queue.py`; the orientation's pending list for the director's session. About 40 lines and 60
of tests.

### D8. A carve-out is never recorded from a relay

The operator often answers in the director's session. A routine decision the director passes on
is recorded as the director's own, within its delegation (D4–D6), and needs no confirmation. These
are never recorded from a relay, by any seat:

- a carve-out: an exception to anything D3 keeps for the operator, such as a standing approval of a
  spend envelope or of a destructive step;
- a change to the director's delegation;
- the reversal of a delegated decision (D5, D6).

The operator records them themselves (Open question 3 settles how). A seat that receives one
relayed says so and asks the operator to give it first-hand.

The accepted proposals also asked for a rule against permission laundering. A seat refused by its
permission check never asks a peer session or teammate to run the same action. A seat asked to
run an action another seat was refused declines and tells the operator.

**SPEC changes.**

§17.9, Harness limits. CURRENT:

> **Harness limits.** The harness treats a message from another agent as not coming from the user, and an approval relayed by another agent as untrusted. Nothing here works around that: the authority rests on the operator's written grant; the runner's operator commands are pre-approved in the product's `.claude/settings.json`; where the harness still blocks an action, the runner reports it to the lead, who takes it to the operator.

PROPOSED:

> **Harness limits.** The harness treats a message from another agent as not coming from the user, and an approval relayed by another agent as untrusted. Nothing here works around that: the authority rests on the operator's written grant; the runner's operator commands are pre-approved in the product's `.claude/settings.json`; where the harness still blocks an action, the runner reports it to the lead, who takes it to the operator. A seat refused by its permission check never asks another seat or session to run the same action, and a seat asked to run an action another was refused declines and tells the operator.
>
> **Relays.** A decision the director gives within its delegation (§3.7) is the director's own, recorded as such, not the operator's word relayed. The operator's word relayed by any seat is never recorded for a carve-out from an operator gate or from anything §3.7 keeps for the operator, a change to the director's delegation, or the reversal of a delegated decision: the seat that receives one asks the operator to give it first-hand, and the operator records it themselves.

**Code (estimate).** None in ccp. SPEC text, the `spec-maintainer` skill, the runner's and
implementer's definitions (the laundering line), and the `director` skill. About 40 lines of text.

### D9. The plugin ships the director's skill and templates

- **The `ccp:director` skill:** the director's protocol. It covers boot from the state file; the
  brief and its hand-off to the lead; what the director decides and what it forwards; prototypes
  and research as named background teammates with a brief template and their harness quirks;
  guarding the inputs of an acceptance check before any result is seen; notices (D7); relays and
  carve-outs (D8).
- **The lead's side:** the `spec-maintainer` skill and the orientation gain the lead's side:
  - brief intake into proposed ADRs;
  - forwarding to the director (D2);
  - recording the director's decisions (D4–D6);
  - asking the director for planned work when the runners are idle and nothing is preferred.
- **`ccp init --director`:** writes the block (every authority off) and starter templates where
  missing, under `director.dir`: a roadmap, a brief, a state file and an ideas registry. ccp never
  checks their content.
- **What stays the product's:** the roadmap's content, the brief's sections, the experiment
  method, the horizon and the delegation's own carve-outs. The plane checks none of them.

**SPEC changes.**

§4.5, a sentence. CURRENT: none. PROPOSED:

> `ccp init --director` adds a `director` block with every authority off (§3.7) and writes the director's starter templates under `director.dir` where missing; it overwrites none.

§2.1's director row (D1) names the skill. The skill text itself is not normative.

**Code (estimate).** `plugin/skills/director/SKILL.md` (new), `plugin/skills/spec-maintainer`,
`templates/` (four templates), `ccp/init.py`. About 60 lines of code, 400 of skill and template
text, and 60 of tests.

### D10. Five settings again (built)

The operator made `architect.rules_max_lines`, `architect.notes_due`, `architect.max_new_tasks`,
`task_log.dry_run` and `docs.workers` settings again, at their defaults (150, 3, 5, off, and
null: every check at once). This amends ADR-0043 D9's appendix, which made them constants.

None of the five is a removed key today. Task 0337 built the ruling. Each is read from the loaded
block, listed in the schema as "Setting, default …", and stated in the SPEC (§8.1's table, §19.6,
§19.8, §20.1, §21.1, §21.5). None is in `KEY_OUTCOMES` or `_ENDED_KEYS` (`ccp/config.py`), so no
warning fires and no upgrade step asks a product to delete it. Restoring them means only that they
stay out of D9's constant and ended lists. **SPEC changes:** none outstanding.

### D11. A feature task cites `spec_refs` or `adr_refs` (built)

A feature task cites at least one of `spec_refs` and `adr_refs`, because an accepted ADR decision
is as traceable as a SPEC section. `task_log.required` no longer lists `spec_refs`. Task 0338
built it: §5.4 reads "`feature` cites `spec_refs` or `adr_refs`", and `refs_any` is
`["spec_refs", "adr_refs"]`. **SPEC changes:** none outstanding.

## Consequences

- **The operator decides less, and decides what matters.** Routine approvals stop at the director;
  the operator hears about what the director cannot resolve, and every class §3.7 keeps.
- **The lead stays the only recorder.** The director decides by message, and the lead records
  every decision as the director's, against the grant in `plane.json`. The ledger can always say
  who decided and under which grant.
- **Every delegated decision can be reversed.** A sign-off is revoked (D5), an ADR retired or
  superseded, an answer superseded. After a merge, a follow-up task does the work, and nothing
  reverts by itself.
- **A product without the block sees no change.** It needs no upgrade step, and the director is
  opt-in. Adding the block is optional, so `adopt` is one optional step: `ccp init --director`.
- **More round trips for what reaches the operator:** runner, lead, director, then operator. The
  kept classes skip the director's decision, but not its notice.
- **Cost:** the director is one more interactive session, on the operator's model. Its research
  and prototype teammates spend from the same allowance. The plane bounds them only through the
  weekly stop (§25).
- **ADRs amended:** ADR-0006 (the operator as escalation gate) and ADR-0039 (only the lead sends a
  notice), by D2, D3 and D7. ADR-0043 D9's appendix, by D10.

## Open questions for the operator

1. **The scope's shape.** (a) Per-authority switches only (`sign_off`, `adrs`, `spec_answers`,
   `gates`). (b) The switches plus `review_points`, which limits sign-offs and ADR acceptances to
   named points. (c) A per-task opt-in key in the task file. **Recommended: (b).** The product's
   own design delegated "design points", which is a review point. (c) would put the grant in a file
   the lead writes.
2. **The classes the operator keeps: through the director or straight to the operator?** (a)
   Straight: `ask-operator` or `needs_operator` at once, and the director sees the notice it
   dispatches. (b) Through: the director confirms it cannot decide, then the lead escalates. **Recommended:
   (a).** The director could not decide those anyway, and (b) adds a round trip to the most urgent
   items.
3. **How the operator records a carve-out "themselves".** (a) In the lead's session, in their own
   words, recorded by the lead with `--by operator`, which is how every operator decision is
   recorded today. (b) Only by the operator running the command (`! ccp …`). (c) Either. **Recommended:
   (c).** Both are first-hand; what the ruling excludes is a relay.
4. **Reversing a delegated ADR acceptance.** (a) The existing moves: retire or supersede, with
   follow-up tasks for built decisions. (b) A new move, accepted → proposed, allowed only for a
   delegated acceptance with no decision built. **Recommended: (a)** for the first slice. It needs
   no lifecycle change, and (b) can follow if reversals turn out to be common.
5. **Notices while the director is not running.** (a) The lead dispatches only while the director's
   session is not running, by the lead's judgement. (b) The lead dispatches any notice pending
   longer than a fixed time. (c) Only the director, so notices wait. **Recommended: (a).** It keeps
   the ruling and loses no notice; (b) adds a clock and a race.
6. **May the director revise its own delegated records?** (a) Yes, within its delegation: they are
   the director's, not the operator's. (b) No: once recorded, they bind it as the operator's do.
   **Recommended: (a)**, which D3 assumes. (b) would make every delegated decision as hard to undo
   as the operator's.
7. **The plane's own development.** (a) No director for the plane's repo for now: its plane session
   stays the lead and reports to the operator. (b) A director for the plane once self-hosting
   (ADR-0031) runs tasks. **Recommended: (a)**, and revisit with self-hosting.

## Suggested slicing

**Review point 1, the seat and its core (5 tasks):**

1. **The seat and the block** (D1, D3): the `director` block and its loader, the `director` actor,
   the session names in `ccp where` and the orientation, and §2.1, §2.2, §2.3, §2.7, §3.1, §3.3,
   §3.7, §8.1, §9.3 and §23.2. `sign_off: brief`.
2. **Delegated sign-off and its reversal** (D4, D5): `--by director`, the scope check at record,
   claim and close, and `--revoke` with `--follow-up`; §3.5. Depends on 1. `sign_off: brief`.
3. **The escalation path** (D2): `gate ask-director`, `needs_director`, `waiting_on=director`, and
   §17.1, §17.2, §17.5, §17.8, §17.9 and §17.10. Depends on 1. `sign_off: brief`.
4. **Notices** (D7): `--via director`, the one-write guard, and §3.6. Depends on 1. `sign_off:
   brief`.
5. **Relays and laundering** (D8): §17.9 and the skill and definition lines. Independent. `sign_off:
   brief`.

2, 3 and 4 can run in parallel after 1.

**Review point 2, delegated decisions and packaging:**

- D6: `adr status --by director`, `director_via_maintainer`, `gate decide --by director` class
  check, and §6.6, §17.5, §17.6 and §31.2 (depends on 3).
- D9: the `ccp:director` skill and the lead's side (depends on 1, 3 and 4).
- D9: `ccp init --director` and its templates; §4.5 (depends on 1).
- The board's `director` blocker and the delegated marks on sign-offs, gates and answers (§28,
  description only).

D10 and D11 need no task.

## Notes

- The director's notices, its sign-off words and its answers carry no product content in
  telemetry. Ledger events keep the words, as they do for the operator's today, and the
  observability rules do not change.
- The product's design for this feature also covered session restarts and the lead's prefer
  requests (`ccp tasks prefer`) on the director's behalf. Both work with today's commands and are
  skill text (D9).
