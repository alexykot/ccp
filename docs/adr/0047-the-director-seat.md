---
id: ADR-0047
title: "The director seat"
status: proposed
date: "2026-12-08"
deciders: operator
spec_refs: [S2, S3, S6, S8, S9, S17, S23, S31]
amends: ["ADR-0006", "ADR-0039"]
requires: ["D2 D1", "D3 D1", "D4 D3", "D5 D4", "D6 D2", "D6 D3", "D7 D1", "D8 D3", "D9 D1", "D9 D2", "D9 D3", "D9 D4", "D9 D6", "D9 D7", "D9 D8"]
notes: |-
  Proposed from a managed product's plane proposals for a product-level director seat, which the
  operator accepted as one feature on 2026-11-24, and from the operator's rulings of that day,
  quoted in Context. It adds a seat, moves part of the operator's authority to it by delegation and
  changes SPEC rules (listed per decision), so the operator decides it. The SPEC text under each
  decision is drafted for the operator's signature at tasking (§31); nothing here changes the SPEC.
  Where a decision depends on an open question, the passage is marked "[per OQn (x)]" and follows
  the recommended answer; the SPEC text is settled by the operator's answer.
---
# ADR-0047 — The director seat

## Context

A managed product ran a "director" session beside its lead for some weeks and proposed it as a
standard seat. The director plans ahead, keeps the product's roadmap, runs prototypes and research
through its own teammates, and writes briefs that the lead turns into ADRs and tasks. The proposals
asked for three things the plane does not have:

- **A seat between the lead and the operator.** Today only the design seat brings a decision to
  the operator (§3.1), and the operator decides every escalation personally.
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

In the same message the operator also made five ADR-0043 constants settings again and let a
feature task cite `adr_refs` in place of `spec_refs` (§5.4). Both are built, and ADR-0043's notes
record them (tasks 0337 and 0338). This ADR does not repeat them.

Three limits shape the mechanics:

- **The director is a separate session.** The runner is the lead's teammate. It reaches the lead
  through the team mailbox and no other session (§2.2).
- **The harness distrusts relays.** A message from another session is not the user's word, and
  an approval relayed by another agent is untrusted (§17.9, Harness limits). Authority has to rest
  on the operator's written grant, not on a message. Whether the lead's session may record on a
  peer session's message at all is not yet known (OQ8).
- **ccp does not authenticate seats.** A write's actor is the `ACTOR` environment variable
  (`ccp/queue.py`, `actor` and `lead_actor`), which any session can set. The director shares the
  lead's checkout, so it could also commit a change to `plane.json`. What a seat may write is a
  declaration that its skill and an audit keep, not a barrier ccp enforces.
- **The harness does not tell a session from its subagents.** A subagent's cross-session message
  goes out under its parent session's address, so a teammate of the director that could send
  would look like the director to the lead. Between sessions of one user, ccp cannot prove a
  sender. The one real limit is a tool list: an agent whose tools omit every messaging tool cannot
  send at all.

## Options considered

1. **The director as a role inside the lead's session.** No new seat. The lead's context would
   carry planning and prototypes as well as delivery, and §2.3 forbids combined seats. Rejected.
2. **The director as a teammate of the lead.** The lead could message it. But a teammate is not
   restored on `/resume` (§2.2), and the operator talks to the director directly, for long
   stretches. Rejected.
3. **A peer interactive session with its own ccp writes** (sign-off, gate decide, adr status). It
   is the most direct. But it makes two seats the recorders of the task log's decisions, against
   the operator's "one write" ruling, and it splits the records the lead answers for between two
   sessions. Rejected.
4. **A peer interactive session whose decisions the lead records.** The director decides by
   message, the lead records the decision as the director's, and the plane checks it against the
   operator's written grant. The director's only ccp write is its notices. Like every seat's
   limits, this one is kept by the skill and made visible by the ledger and an audit (OQ9). ccp
   cannot stop a session that sets another seat's `ACTOR`. Chosen.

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
    directory, outside its decisions subdirectory (OQ8). Their results inform briefs, never a
    task's evidence (§2.3). It launches them only as the plugin's research and prototype agent
    types (D9). Those types' tools lists omit `SendMessage` and every other cross-session tool,
    so they cannot message the lead or any other session. This is a real limit, set by the
    harness, not a declaration.
  - It writes briefs that the lead turns into proposed ADRs. The lead never reopens what a brief
    records as decided with the operator.
  - It decides what the lead forwards to it (D2), within its delegation (D3–D6), by message to the
    lead, who records the decision.
  - It dispatches the operator's notices (D7).
- **What it must not do:**
  - edit ADRs, the SPEC, PROJECT, task files, `plane.json`, source or tests;
  - run any ccp write other than `ccp notify sent --via director` (D7), or set `ACTOR` to another
    seat's id;
  - direct the runners: it asks the lead;
  - decide beyond its delegation, change its own delegation, or record a carve-out (D8).
- **These limits are declarations.** The `ccp:director` skill states them. ccp refuses what it can
  see: `--via director` from another actor, and the actor `director` on any other recording
  command. It cannot see a session that sets `ACTOR=design-seat`, or a commit the director makes to
  `plane.json`. The ledger records every write's actor. A scope check reads the grant from the
  integration tip (D4) and refuses a task that widens it. An audit of who wrote the lead's records
  is OQ9. The exception is the teammates' tools limit above, which the harness enforces.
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
- **Sender identity:** the lead acts on a director decision only when the message comes from the
  `<project_id>-director` session's address [per OQ8 (a); under (b), only on a decision file
  committed under the decisions subdirectory]. A message from any other address is a relay (D8).
  The director's teammates cannot send one, because their tools omit messaging. Between sessions
  of one user, identity rests on that tools limit, the director's skill and the audit (OQ9). ccp
  cannot prove a sender.

**SPEC changes.**

§2.1, the seat table. CURRENT: there is no director row. PROPOSED, a row after the design seat:

> | **Director** (product direction, delegated approver) | an interactive session the operator launches in the product's main checkout, beside the lead; not a teammate (§2.7) | keep the product's direction records under `director.dir`; run research and prototype teammates that write only there; decide what the lead forwards to it, within its delegation (§3.7); talk product direction with the operator; dispatch the operator's notices (§3.6) | edit ADRs, SPEC, PROJECT, task files, `plane.json`, source or tests; run a ccp write other than `ccp notify sent --via director`, or write as another seat's actor; direct runners; decide beyond its delegation or change it; record a carve-out (§17.9) |

§2.2, last bullet. CURRENT:

> - The route to the operator is the lead's session, and on the triggers of §3.6 the product's notify channel as well.

PROPOSED:

> - The route to the operator is the lead's session, and on the triggers of §3.6 the product's notify channel as well. In a product with a director (§2.7) the route runs through it: the lead forwards what it cannot resolve to the director, which brings to the operator what it cannot resolve.

[per OQ2 (a); under (b) the sentence ends "…forwards everything it cannot resolve to the director, the classes §3.7 keeps included, which brings to the operator what it cannot resolve".]

§2.3, second bullet, its first three sentences. CURRENT:

> - **The seat that rules never produces the evidence it rules on.** The seats that rule on a task are the lead and the runner at a gate. Evidence either produced does not count, except an operator step the operator approved (an approved `operator` gate, §17.9).

PROPOSED:

> - **The seat that rules never produces the evidence it rules on.** The seats that rule on a task are the lead, the runner at a gate, and the director when it decides within its delegation (§3.7). Evidence any of them produced does not count, except an operator step the operator approved (an approved `operator` gate, §17.9). The director's research and prototypes are never a task's evidence.

New §2.7. CURRENT: none. PROPOSED:

> ### 2.7 The director
>
> A product with a `director` block in `plane.json` (§8.1) has a director: an interactive Claude Code session the operator launches in the product's main checkout, named `<project_id>-director` (the lead is `<project_id>-lead`; `ccp where` prints both). It is not a teammate: the lead cannot spawn, rotate or stop it, and the runner cannot message it. Its model is the operator's choice. It keeps the product's direction records (roadmap, briefs, state, ideas) under `director.dir` and commits them by explicit path; it runs research and prototypes as its own teammates, which write only there and only as the plugin's research and prototype agent types, whose tools omit `SendMessage` and every other cross-session tool, so they cannot message any session. It decides what the lead forwards to it (§17.9, §17.6) within its delegation (§3.7), by message to the lead from its own session's address, which the lead records as the director's; a message from any other address is a relay (§17.9). Its one ccp write is `ccp notify sent --via director` (§3.6), as the ledger actor `director`; ccp refuses that actor on any other recording command. Its other limits are kept by its protocol, the plugin's `director` skill, and shown by the ledger: ccp does not authenticate a session's `ACTOR`, and between sessions of one user it cannot prove a sender; identity rests on the teammates' tools limit, the skill and the ledger.

[the message route per OQ8 (a); under (b) the director's decisions reach the lead only as decision files committed under `director.dir`'s decisions subdirectory, which its teammates may not write.]

§8.1, the block table. CURRENT: no `director` row. PROPOSED, a row:

> | `director` | the director seat and its delegation: `dir`, `grant`, `sign_off`, `review_points`, `adrs`, `spec_answers`, `gates` | §2.7, §3.7 |

[`review_points` per OQ1 (b); under (a) the key is not added.]

§9.3, the bullet on how questions flow. CURRENT:

> - how questions flow: implementation questions go to the runner, spec questions to the design seat, and only the design seat may bring a question to the operator; on the triggers of §3.6 the operator is also notified (the plane names the triggers, the product the channel);

PROPOSED:

> - how questions flow: implementation questions go to the runner, spec questions to the design seat, and only the design seat may bring a question to the operator; in a product with a director it brings it to the director, which escalates to the operator what it cannot resolve, and a class the operator keeps (§3.7) goes to the operator; on the triggers of §3.6 the operator is also notified (the plane names the triggers, the product the channel);
> - in a product with a director, the session names of the lead and the director, and that an interactive session confirms its role with the operator before acting as either;

[the kept-class clause per OQ2 (a); under (b) it is dropped.]

§23.2, the actors sentence. CURRENT:

> Actors are seat ids (`design-seat` for the lead, `task-runner` for a runner, `task-verifier` for the verifier subagent), `operator` and `system`.

PROPOSED:

> Actors are seat ids (`design-seat` for the lead, `task-runner` for a runner, `task-verifier` for the verifier subagent, `director` for the director, which writes only `notify` `sent`), `operator` and `system`.

**Code (estimate).** `ccp/config.py` and `contracts/plane_config.schema.json` (the block); `ccp/lib.py`
`ACTORS` and the contracts' actor enums; the actor refusal in `ccp/queue.py`; `ccp where`;
`plugin/orientation.md` and `plugin/hooks/orientation.sh`. About 170 lines of code and 70 of
tests, mostly the block's loader.

### D2. Blockers run runner → lead → director → operator

The runner's routes do not change: it raises spec questions and gates to the lead (§17.3, §17.9).
The lead decides what it can, as today. What it would have brought to the operator it forwards to
the director instead, after recording the hand-off:

- **A gate:** `team.sh gate ask-director <id>` sets the file to `waiting_director` and the task's
  `waiting_on` to `director`, and records `gate`/`escalated` with `to: director`. When the
  director decides within its delegation (D6), the lead records it with `gate decide … --by
  director`: `decided_by: director_via_design_seat`, `authority` the grant. When the director
  cannot resolve it, the lead runs `gate ask-operator`, as today, which fires `decision`.
- **A spec question:** a new verdict, `needs_director`, with the question for the director in a
  new field, `question_for_director`, moves the blocked tasks to `waiting_on=director`. The
  director's answer is recorded as a `resolved` ruling with `answered_by:
  director_via_maintainer` (D6), and the ledger gets `question`/`resolved_by_director`. When the
  director cannot resolve it, the lead rewrites the answer as `needs_operator`, as today.
- `director` is a blocker kind on the board. It is not a §3.6 trigger: the operator is not told
  about what the director still holds.

A gate or question in a class the operator keeps (D3) goes straight to `ask-operator` or
`needs_operator`. The director still sees it, because it dispatches the notice (D7). [per OQ2 (a).
This departs from the ruling's wording, "Blockers go to the director first", for the kept classes
only: the director could not decide them, and the detour delays the most urgent items. Under (b)
these too go to `ask-director` first, and the director tells the lead to escalate.]

**SPEC changes.**

§17.1, third sentence. CURRENT:

> Whatever needs the operator is raised in the lead's session (§17.10), and on a trigger of §3.6 reaches the product's notify channel too.

PROPOSED:

> Whatever needs the operator is raised in the lead's session (§17.10), and on a trigger of §3.6 reaches the product's notify channel too. In a product with a director (§2.7), the lead forwards it to the director first, which brings to the operator what it cannot resolve; a class §3.7 keeps for the operator goes to the operator.

[last clause per OQ2 (a); under (b) it is dropped.]

§17.2, after the table. CURRENT:

> Only the spec maintainer may return `needs_operator`; seats never contact the operator about spec questions.

PROPOSED:

> Only the spec maintainer may return `needs_operator` or, in a product with a director, `needs_director`; seats never contact the operator about spec questions. With a director, the spec maintainer returns `needs_director` for what it would have returned `needs_operator`, except a question in a class §3.7 keeps for the operator.

[the exception per OQ2 (a); under (b) it is dropped.]

§17.5, the verdict table. CURRENT: three rows. PROPOSED, a fourth row:

> | `needs_director` | `reasoning`, `question_for_director` | Moves the blocked tasks to `waiting_on=director` and prints `wait_for_lead` |

§17.8, the event table. CURRENT, its last row:

> | `question` | `resolved_by_operator` | `question_id`, `commit_sha` |

PROPOSED, that row and a new one after it:

> | `question` | `resolved_by_operator` | `question_id`, `commit_sha` |
> | `question` | `resolved_by_director` | `question_id`, `commit_sha`, `grant` |

§17.8, the waits sentence. CURRENT:

> `waiting_on` is `spec_maintainer` while a question is open and `operator_decision` once escalated, `detail` naming the `question_id`; both are blocker kinds.

PROPOSED:

> `waiting_on` is `spec_maintainer` while a question is open, `director` once forwarded to the director, and `operator_decision` once escalated, `detail` naming the `question_id`; all three are blocker kinds.

§17.9, the gate command table. CURRENT: no `ask-director` row. PROPOSED, a row before `gate ask-operator`:

> | `gate ask-director <id>` | lead | file `waiting_director`; `waiting_on=director`; `gate`/`escalated` with `to: director` |

In the `gate decide` row. CURRENT:

> `decided_by` (`design_seat`, or `operator_via_design_seat` after `ask-operator`)

PROPOSED:

> `decided_by` (`design_seat`, `director_via_design_seat` with `--by director` after `ask-director`, or `operator_via_design_seat` after `ask-operator`)

The `gate status` row. CURRENT:

> | `gate status <id>` | runner | exit 0 approved, 3 open or waiting on the operator, 4 refused |

PROPOSED:

> | `gate status <id>` | runner | exit 0 approved, 3 open or waiting on the director or the operator, 4 refused |

§17.10, first sentence. CURRENT:

> Whatever needs the operator is raised in the lead's session: the runner's question or gate reaches the lead through the mailbox, and the lead asks the operator or decides it (§17.9).

PROPOSED:

> Whatever needs the operator is raised in the lead's session: the runner's question or gate reaches the lead through the mailbox, and the lead asks the operator or decides it (§17.9). In a product with a director, the lead forwards it to the director instead, and records the hand-off (`gate ask-director`, `needs_director`); the director decides within its delegation (§3.7) or tells the lead to take it to the operator. A class §3.7 keeps for the operator goes to the operator.

[the last sentence per OQ2 (a); under (b) it is dropped.]

§23.2, the `waiting_on` `set` row's reasons. CURRENT:

> `reason` (`quota`, `reauth`, `operator_decision`, `runner`, `spec_maintainer`, `design_seat`, `null-class`, `operator_step`; `steerer` only in older ledgers)

PROPOSED:

> `reason` (`quota`, `reauth`, `operator_decision`, `runner`, `spec_maintainer`, `design_seat`, `director`, `null-class`, `operator_step`; `steerer` only in older ledgers)

**Code (estimate).** `scripts/team.sh`, `scripts/observability/team.py` and `ccp/gateledger.py` (`ask-director`,
`--by director`, `gate status`); `scripts/observability/spec_maintainer.py` (`needs_director`,
`resolved_by_director`); `contracts/escalation.schema.json`, `contracts/question_answer.schema.json`;
the wait reasons in `ccp/lib.py` and the board. About 220 lines and 130 of tests. The runner's
definition does not change.

### D3. The delegation is a written grant with a scope

The `director` block holds the operator's grant:

| Key | Default | Meaning |
|---|---|---|
| `dir` | `docs/director/` | where the director's records live |
| `grant` | none | where and when the operator gave the delegation: a one-line reference (date and words, or a document path). Required when any authority below is on |
| `sign_off` | `[]` | the sign-off stages the director may give: `brief`, `build` |
| `review_points` | `[]` (every point) | the review points its sign-offs and ADR acceptances may cover [per OQ1 (b)] |
| `adrs` | `false` | it may accept a proposed ADR (D6) |
| `spec_answers` | `false` | it may answer a spec question forwarded to it (D6) |
| `gates` | `false` | it may decide a gate forwarded to it, outside the classes the operator keeps |

With every authority off, the director plans and forwards, and decides nothing.

**The authoritative grant** is the `director` block of `plane.json` at the integration tip (the
integration branch's head before the task's merge), never a task's branch or the shared
checkout's working copy. The scope checks read `spec_paths` and `adr.dir` from the same place,
because they decide which tasks change the SPEC and which ADRs count. The lead edits the block only on the operator's own word in the lead's
session. A change to the delegation is a carve-out (D8), so a relayed one is never written.

**What the operator keeps.** No delegation covers these. Each goes to the operator:

- money: spend, payments, the allowance checkpoint (the `spend` gate class);
- legal and compliance matters;
- a decision that contradicts one the operator recorded (defined below);
- credentials, single sign-on and re-authentication, and anything else that needs the operator's
  hands (the `credential` and `reauth` classes);
- promotion to production, and an irreversible destructive operation without a verified backup;
- the delegation itself, and any carve-out from an operator gate.

Two of these go beyond §17.9's list of what the lead must bring to the operator, and are additions
[the list per OQ2, which asks the operator to confirm it]:

- **Legal** is an operator gate (§3.2, gate 5) but not on §17.9's list. A delegate should not take
  a legal risk for the operator.
- **Money:** §17.9 delegates "spend within the project's allowance rules" to the lead. The lead
  keeps that. The director gets no spend authority of its own, so a spend gate the lead does not
  decide goes to the operator.

**Contradicting a recorded operator decision** means changing an operator record without an
ADR the operator accepted that calls for the change. The operator records are:

- PROJECT;
- the SPEC;
- an ADR whose `deciders` is not `director (delegated)`;
- a record made `--by operator`, or with a `decided_by` or `answered_by` of `operator_via_*`.

So:

- **A delegated sign-off on a task that changes SPEC text** (`paths` naming a `spec_paths` entry)
  holds only when the task's `adr_refs` cite a decision of an ADR the operator accepted, not a
  delegated one, and that decision calls for the change. ccp checks that the cited ADR is accepted
  and not delegated. Whether its decision calls for this text is the director's judgement [per
  OQ10 (a); under (b), an ADR the director accepted also qualifies when it records the operator's
  approval of the brief it carries out].
- **A delegated acceptance of an ADR that amends, supersedes or retires an operator-accepted ADR**
  (its `amends` or `supersedes` names one whose `deciders` is not `director (delegated)`) is
  refused. The operator accepts it.
- **A decision the director recorded within its delegation** is the director's, not the
  operator's. The director may revise it [per OQ6 (a)].

**Which guard catches what.** ccp refuses mechanically only:

- the `spend`, `credential` and `reauth` gate classes;
- a delegated sign-off on SPEC-changing text whose `adr_refs` cite no operator-accepted ADR;
- a delegated acceptance of an ADR that touches an operator-accepted one;
- a task PR that changes the `director` block, `spec_paths` or `adr.dir` without an
  operator-signed brief (D4).

These rest on the lead's and the director's judgement, as they rest on the lead's today:

- legal matters;
- other contradictions;
- whether the cited ADR's decision calls for the SPEC text being signed;
- production promotion;
- destructive steps without a backup.

**SPEC changes.**

New §3.7. CURRENT: none. PROPOSED:

> ### 3.7 Delegation to the director
>
> In a product with a director (§2.7), the operator delegates to it, in writing, what `plane.json` `director` grants: `sign_off` (the stages it may sign, `brief`, `build`), `adrs` (accepting a proposed ADR), `spec_answers` (answering a spec question forwarded to it), `gates` (deciding a gate forwarded to it), and `review_points` (the points its sign-offs and acceptances may cover; empty, every point). `grant` names where and when the operator gave it, and is required when any of these is on; every authority is off by default. The grant that holds is the block at the integration tip, and the scope checks read `spec_paths` and `adr.dir` there too. A delegated decision is recorded as the director's, with the grant, and counts as the operator's for what it covers. The operator may reverse it (§3.5, §6.6, §17.6).
>
> No delegation covers: money; legal or compliance matters; contradicting a decision the operator recorded, that is, changing PROJECT, the SPEC, an ADR whose `deciders` is not `director (delegated)`, or a record made `--by operator` or `operator_via_*`, without an ADR the operator accepted that calls for the change; credentials, single sign-on, re-authentication or anything else that needs the operator's hands; production promotion, or an irreversible destructive operation without a verified backup; the delegation itself, or a carve-out from an operator gate (§17.9). A delegated sign-off on a task whose `paths` name a SPEC file holds only when the task's `adr_refs` cite a decision of an ADR the operator accepted, not a delegated one; a delegated acceptance of an ADR that amends, supersedes or retires one the operator accepted is refused. A decision the director recorded within its delegation is the director's, and it may revise it. Of these, ccp refuses the `spend`, `credential` and `reauth` gate classes, the two cases above, and a task whose PR changes the `director` block, `spec_paths` or `adr.dir` without an operator-signed brief (§3.5); legal matters, other contradictions, whether the cited decision calls for the signed text, production promotion and destructive steps rest on the lead's and the director's judgement.

[`review_points` per OQ1 (b); the kept list per OQ2; the SPEC sign-off clause per OQ10 (a), under (b) it adds "or of an ADR the director accepted that records the operator's approval of the brief it carries out"; the last-but-one sentence per OQ6 (a), under (b) it reads "A decision the director recorded within its delegation binds it as the operator's do."]

§3.1, first bullet. CURRENT:

> - The operator is an escalation gate, not the message bus. Only the design seat brings a decision to the operator, in its own session (§17). The plane names when the operator must hear, and the product names the channel (§3.6).

PROPOSED:

> - The operator is an escalation gate, not the message bus. Only the design seat brings a decision to the operator, in its own session (§17); in a product with a director (§2.7), the design seat brings it to the director, and the director brings to the operator what it cannot resolve within its delegation (§3.7); a class §3.7 keeps for the operator goes to the operator. The plane names when the operator must hear, and the product names the channel (§3.6).

[the kept-class clause per OQ2 (a); under (b) it is dropped.]

§3.1, third bullet. CURRENT:

> - The operator's own records (PROJECT with the design seat, the ADRs they accept, approvals of SPEC changes, §31) are what the design seat answers to.

PROPOSED:

> - The operator's own records (PROJECT with the design seat, the ADRs they accept, approvals of SPEC changes, §31) are what the design seat answers to, and so are the director's records within its delegation (§3.7), which never override the operator's own.

§3.3, a sentence at the end. CURRENT: none. PROPOSED:

> In a product with a director, a gate the design seat would bring to the operator by its own judgement goes to the director first (§17.9); a gate in a class §3.7 keeps for the operator goes to the operator.

[per OQ2 (a); under (b) the clause after the semicolon is dropped.]

**Code (estimate).** Part of D1's loader: the keys, their defaults, `grant` required when an
authority is on, and the reader of the block at the integration tip. About 60 lines and 50 of
tests.

### D4. A director sign-off is recorded as delegated

The director gives its sign-off words to the lead by message from its own session (D1), naming
the task, the stage and the head [per OQ8 (a); under (b), in a committed decision file that names
them]. The lead records them with `ccp tasks sign-off <id> --by
director --words "…"`.

- **The name:** `--by` refuses any value that, trimmed and in any case, contains `director` but is
  not exactly `director`. A delegated sign-off has one spelling.
- **The record:** with `--by director`, the `sign_off` `recorded` event also carries
  `delegated_from: operator` and `grant`, read from the block at the integration tip.
- **The scope check:** the command refuses (exit 2), naming the key, when `director.sign_off`
  lacks the stage, or when `director.review_points` is set and does not name the task's review
  point [per OQ1 (b)]. It also refuses a task whose `paths` name a SPEC file and whose `adr_refs`
  cite no decision of an ADR the operator accepted (D3) [per OQ10 (a)]. `spec_paths` and
  `adr.dir` are read at the integration tip.
- **Claim and close** accept a delegated sign-off as the operator's. They check its scope again
  against the block at the integration tip: a sign-off the grant no longer covers does not hold,
  and the message names the key. A narrowed grant therefore reverses what it no longer covers.
- **A PR that touches the grant:** close refuses a task whose PR changes the `director` block,
  `spec_paths` or `adr.dir` of `plane.json` unless the task carries a `brief` sign-off the
  operator gave, not a delegated one. The director cannot widen its own scope through a task, nor
  move the SPEC or the ADRs out from under the checks. [Under OQ8 (b), close also refuses a task
  PR that touches the decisions subdirectory.]
- **New head, new words:** a `build` sign-off covers one head, as today. A new head needs the
  director's new words.

**SPEC changes.**

§3.5, the recording paragraph's first sentence. CURRENT:

> The lead records each sign-off with `ccp tasks sign-off <id> --by <who> --words "…" [--stage brief|build] [--head <sha>] [--at <date>]`: a `sign_off` `recorded` event in the ledger (§23.2) with `stage`, `by`, `words` and `head`; the event's `at` is when.

PROPOSED:

> The lead records each sign-off with `ccp tasks sign-off <id> --by <who> --words "…" [--stage brief|build] [--head <sha>] [--at <date>]`: a `sign_off` `recorded` event in the ledger (§23.2) with `stage`, `by`, `words` and `head`; the event's `at` is when. `--by director` records the director's sign-off, given within its delegation (§3.7), as delegated: the event also carries `delegated_from: operator` and `grant`, read from the `director` block at the integration tip. Any other spelling of the director (a `--by` value that contains `director` in any case but is not exactly `director`) is refused (exit 2). The command refuses (exit 2), naming the key, a stage `director.sign_off` does not list, a task whose review point `director.review_points`, when set, does not name, and a task whose `paths` name a SPEC file and whose `adr_refs` cite no decision of an ADR the operator accepted (one whose `deciders` is not `director (delegated)`); `spec_paths` and `adr.dir` are read at the integration tip. Claim and close accept a delegated sign-off as the operator's while the grant at the integration tip still covers it, and name the key when it does not. Close refuses a task whose PR changes the `director` block, `spec_paths` or `adr.dir` unless the operator, not the director, signed its brief.

[the review-point clause per OQ1 (b); the SPEC clause per OQ10 (a); under OQ8 (b), close also refuses a task PR that touches `director.dir`'s decisions subdirectory.]

**Code (estimate).** `ccp/lifecycle.py` `sign_off` and `sign_off_gaps`; the close's diff check;
`ccp/cli.py`; the event description in `contracts/observability_event.schema.json`. About 110
lines and 130 of tests.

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

Each authority holds only when D3's block, at the integration tip, turns it on.

- **Spec answers** (`director.spec_answers`): an answer to a question forwarded with
  `needs_director` is recorded as `resolved`, with `answered_by: director_via_maintainer` and
  `grant`. `process` refuses it when `director.spec_answers` is off. The operator reverses it with
  a new answer under `supersedes`, as a rewritten answer is today, and with a follow-up task when
  a task built on it has merged.
- **Gates** (`director.gates`): D2's `gate decide --by director`. It refuses the `spend`,
  `credential` and `reauth` classes, and is refused when `director.gates` is off. The operator
  reverses a gate decision as they would the lead's today.
- **ADR acceptance** (`director.adrs`): the lead accepts a proposed ADR on the director's words
  [per OQ8 (a); under (b), its decision file] with `ccp adr status N accepted --by director --note
  "…"`. The dated note reads `director (delegated, <grant>): <words>`, and the ADR's `deciders`
  reads `director (delegated)`. The command refuses in four cases:
  - any move other than `proposed` → `accepted`;
  - `director.adrs` is off;
  - `director.review_points` is set, and the ADR's `review_points` name a point outside it [per
    OQ1 (b)];
  - the ADR amends, supersedes or retires an operator-accepted ADR (D3).

  The operator reverses an acceptance with the moves that exist: retire or supersede the ADR. A
  follow-up task is written for each decision already built [per OQ4 (a); under (b) a new move,
  accepted → proposed, is added for a delegated acceptance with no decision built].

**SPEC changes.**

§6.6, the `status` command. CURRENT:

> - `status N <status> [--note T]` — a move §6.4 allows (`superseded` only through `supersede`);

PROPOSED:

> - `status N <status> [--note T] [--by director]` — a move §6.4 allows (`superseded` only through `supersede`); `--by director` records an acceptance the director gave within its delegation (§3.7): the note reads `director (delegated, <grant>)` and `deciders` `director (delegated)`, and it is refused for any move other than `proposed` → `accepted`, when `director.adrs` is off, when the ADR's review points lie outside `director.review_points`, or when the ADR amends, supersedes or retires an ADR the operator accepted;

[the review-point clause per OQ1 (b). Under OQ4 (b), §6.4 also gains the move `accepted` → `proposed` for an acceptance recorded `--by director` with no decision `built` or `live`.]

§17.5, the `answered_by` sentence. CURRENT:

> `answered_by` is `spec_maintainer`, or `operator_via_maintainer` after the operator rules.

PROPOSED:

> `answered_by` is `spec_maintainer`, `director_via_maintainer` after the director rules within its delegation (§3.7; the answer also carries `grant`, and `process` refuses it when `director.spec_answers` is off), or `operator_via_maintainer` after the operator rules.

§17.6, a sentence at the end. CURRENT: none. PROPOSED:

> A `needs_director` question the director resolves is recorded the same way, with `answered_by: director_via_maintainer` and `question`/`resolved_by_director`.

§31.2. CURRENT:

> Standing decisions are ADRs in the format of §6.

PROPOSED:

> Standing decisions are ADRs in the format of §6. In a product with a director, an ADR the director accepts within its delegation (§3.7) is accepted as the director's, and the operator may retire or supersede it.

**Code (estimate).** `scripts/observability/spec_maintainer.py` and the gate class check (with
D2's code); `ccp/adr.py` (`status --by director`, the scope and link checks). About 120 lines and
110 of tests.

### D7. The director dispatches the operator's notices

In a product with a director, the director renders and sends each pending notice
(`ccp notify pending`) with the `notify.lead` tool from its own session. It records each one with
`ACTOR=director ccp notify sent <trigger> … --via director`, and it may send on its own judgement
(trigger `other`, with a `--note`), at its milestones for example. The `command` channel is
unchanged: ccp runs it. `upgrade` is dispatched the same way. With neither channel, the director's
session is the route: the director brings the notice to the operator there.

- `--via director` is refused unless the actor is `director`.
- Every other recording command refuses the actor `director`.
- A notice is pending until a `sent` with `ok` true is recorded, whoever records it. The lead
  dispatches only while the director's session is not running [per OQ5 (a). This departs from the
  ruling's wording, "The director dispatches the notices ccp fires", only while the director is
  down: otherwise a notice for the operator would wait, unseen, for a session nobody is running.
  Under (c) the lead never dispatches in a product with a director, and the clauses on the lead
  below are dropped].

**SPEC changes.**

§3.6, the sentence before the bullets. CURRENT:

> The plane owns the trigger, the content and the record; the lead dispatches; the channel is configuration.

PROPOSED:

> The plane owns the trigger, the content and the record; the lead dispatches, or in a product with a director (§2.7) the director; the channel is configuration.

§3.6, the record bullet's first sentence. CURRENT:

> - **Record.** `ccp notify sent <trigger> [--task ID] [--id ID] --via command|lead [--note TEXT]` writes a `notify` `sent` event (`trigger`, `project`, `task`, `id`, `via`, `by`: the seat it was run as, `ok`, `note`).

PROPOSED:

> - **Record.** `ccp notify sent <trigger> [--task ID] [--id ID] --via command|lead|director [--note TEXT]` writes a `notify` `sent` event (`trigger`, `project`, `task`, `id`, `via`, `by`: the seat it was run as, `ok`, `note`). `--via director` is refused unless it is run as the actor `director` (§2.7), and that actor may run no other recording command.

§3.6, the record bullet's trigger `other` sentence. CURRENT:

> A notice the lead sends on its own judgment is trigger `other` with a one-line `--note` (ids and a short reason, no content); `other` without one is refused (exit 2).

PROPOSED:

> A notice the lead, or the director in a product with one, sends on its own judgment is trigger `other` with a one-line `--note` (ids and a short reason, no content); `other` without one is refused (exit 2).

§3.6, the record bullet's last sentence. CURRENT:

> `ccp notify pending` lists every notice fired with no later `sent` event for the same trigger, task and id with `ok` true, once however often it fired, so a trigger that fired while the lead was idle is still found.

PROPOSED:

> `ccp notify pending` lists every notice fired with no later `sent` event for the same trigger, task and id with `ok` true, once however often it fired, so a trigger that fired while the dispatching seat (the lead, or the director in a product with one) was idle or not running is still found.

§3.6, the `command` channel item. CURRENT:

> the unattended channel `ccp` runs on each trigger but `upgrade`, which is only recorded for the lead to dispatch,

PROPOSED:

> the unattended channel `ccp` runs on each trigger but `upgrade`, which is only recorded for the lead, or the director in a product with one, to dispatch,

§3.6, the `lead` channel item. CURRENT:

> - `lead`, `{"tool": …, "to": …}`, both non-empty, single-line strings: the lead sends each notice with that tool from its own session (a tool that exists only there, such as an MCP mail or chat server).

PROPOSED:

> - `lead`, `{"tool": …, "to": …}`, both non-empty, single-line strings: the lead, or the director in a product with one, sends each notice with that tool from its own session (a tool that exists only there, such as an MCP mail or chat server). In a product with a director the tool must exist in the director's session, and in the lead's too while the lead dispatches for it.

[the last clause per OQ5 (a); under (c) the tool need exist only in the director's session.]

§3.6, the channels bullet's last item. CURRENT:

> - With neither, the lead's session is the route: the lead brings the notice to the operator there (§17.10).

PROPOSED:

> - With neither, the lead's session is the route: the lead brings the notice to the operator there (§17.10). In a product with a director, the director's session is the route, and the director brings it.

§3.6, the seats bullet. CURRENT:

> - **Seats.** Of the seats, only the lead sends (the command is `ccp`'s). With a `lead` channel it renders each pending notice, sends it with the tool and records it (`--via lead`); it may also send on its own judgment (trigger `other`). The runner and the workers never send; `by` records the seat a `sent` was run as (`$ACTOR` when it names a ledger actor, else `design-seat`).

PROPOSED:

> - **Seats.** Of the seats, only the lead sends, or, in a product with a director (§2.7), the director (the command is `ccp`'s). With a `lead` channel the sending seat renders each pending notice, sends it with the tool and records it (`--via lead`, or `--via director` for the director); either may also send on its own judgment (trigger `other`). With a director, the lead sends only while the director's session is not running. The runner and the workers never send; `by` records the seat a `sent` was run as (`$ACTOR` when it names a ledger actor, else `design-seat`).

[the sentence on the lead per OQ5 (a); under (c) it reads "With a director, the lead does not send."]

§3.6, the best-effort bullet. CURRENT:

> - Sending is best effort: a command that fails or overruns its timeout is a `notify:` warning on the step, which has happened all the same, and its notice stays pending for the lead.

PROPOSED:

> - Sending is best effort: a command that fails or overruns its timeout is a `notify:` warning on the step, which has happened all the same, and its notice stays pending for the lead, or the director in a product with one.

§17.10. CURRENT:

> With neither, the lead's session is the route.

PROPOSED:

> With neither, the lead's session is the route, or the director's in a product with one.

and, in the same paragraph, CURRENT "of the seats only the lead sends it", PROPOSED "of the seats only the lead, or the director in a product with one (§3.6), sends it".

**Code (estimate).** `ccp/notify.py` (`VIAS`, the actor check); the actor refusal in
`ccp/queue.py` (with D1); the orientation's pending list for the director's session. About 40 lines
and 60 of tests.

### D8. A carve-out is never recorded from a relay

The operator often answers in the director's session. A routine decision the director passes on
is recorded as the director's own, within its delegation (D4–D6), and needs no confirmation. These
are never recorded from a relay, by any seat:

- a carve-out: an exception to anything §3.7 keeps for the operator, such as a standing approval
  of a spend envelope or of a destructive step;
- a change to the director's delegation;
- the reversal of a delegated decision (D5, D6).

The operator records them themselves [per OQ3 (c): in their own words in the lead's session, or by
running the command]. A seat that receives one relayed says so and asks the operator to give it
first-hand. A director decision that arrives from any address but the director's own session
(D1) is a relay. The director's teammates cannot send one, because their tools omit messaging
(D1, D9).

The accepted proposals also asked for a rule against permission laundering. A seat refused by its
permission check never asks a peer session or teammate to run the same action. A seat asked to
run an action another seat was refused declines and tells the operator.

**SPEC changes.**

§17.9, Harness limits. CURRENT:

> **Harness limits.** The harness treats a message from another agent as not coming from the user, and an approval relayed by another agent as untrusted. Nothing here works around that: the authority rests on the operator's written grant; the runner's operator commands are pre-approved in the product's `.claude/settings.json`; where the harness still blocks an action, the runner reports it to the lead, who takes it to the operator.

PROPOSED:

> **Harness limits.** The harness treats a message from another agent as not coming from the user, and an approval relayed by another agent as untrusted. Nothing here works around that: the authority rests on the operator's written grant; the runner's operator commands are pre-approved in the product's `.claude/settings.json`; where the harness still blocks an action, the runner reports it to the lead, who takes it to the operator. A seat refused by its permission check never asks another seat or session to run the same action, and a seat asked to run an action another was refused declines and tells the operator.
>
> **Relays.** A decision the director gives within its delegation (§3.7), in a message from its own session's address, is the director's own, recorded as such, not the operator's word relayed; a message from any other address is a relay. The director's teammates cannot send one: they run only as agent types whose tools omit every messaging tool (§2.7). Between sessions of one user nothing proves a sender beyond that limit, the director's protocol and the ledger. The operator's word relayed by any seat is never recorded for a carve-out from an operator gate or from anything §3.7 keeps for the operator, a change to the director's delegation, or the reversal of a delegated decision: the seat that receives one asks the operator to give it first-hand, and the operator records it themselves, in their own words in the lead's session or by running the command.

[the last clause per OQ3 (c); under (a) it reads "in their own words in the lead's session", under (b) "by running the command". The sender rule per OQ8 (a); under (b) a director decision reaches the lead only as a committed decision file.]

**Code (estimate).** None in ccp. SPEC text, the `spec-maintainer` skill, the runner's and
implementer's definitions (the laundering line), and the `director` skill. About 40 lines of text.

### D9. The plugin ships the director's skill and templates

- **The `ccp:director` skill:** the director's protocol. It covers:
  - boot from the state file;
  - the brief and its hand-off to the lead;
  - what the director decides and what it forwards;
  - its limits (D1), stated as its own to keep;
  - prototypes and research as named background teammates, launched only as the agent types
    below, with a brief template and their harness quirks;
  - guarding the inputs of an acceptance check before any result is seen;
  - notices (D7);
  - relays and carve-outs (D8).
- **The director's teammate agent types:** two plugin agent definitions, one for research and one
  for prototypes. Each has a `tools:` allowlist that omits `SendMessage` and every other
  cross-session tool. A test holds the allowlists to that. The skill launches the director's
  teammates only as these types.
- **The lead's side:** the `spec-maintainer` skill and the orientation gain the lead's side:
  - brief intake into proposed ADRs;
  - forwarding to the director (D2);
  - recording the director's decisions (D4–D6), acting only on messages from the director's own
    session;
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

**Code (estimate).** `plugin/skills/director/SKILL.md` (new), two definitions in `plugin/agents/`
(new), `plugin/skills/spec-maintainer`, `templates/` (four templates), `ccp/init.py`. About 60
lines of code, 450 of skill, definition and template text, and 80 of tests.

## Consequences

- **The operator decides less, and decides what matters.** Routine approvals stop at the director;
  the operator hears about what the director cannot resolve, and every class §3.7 keeps.
- **The lead stays the only recorder.** The director decides by message, and the lead records
  every decision as the director's, against the grant at the integration tip. The ledger can
  always say who decided and under which grant.
- **The limits are mostly declared, not enforced.** ccp refuses the director's actor outside its
  notices, and refuses a task that widens the grant or moves `spec_paths` or `adr.dir`. The
  harness enforces one limit: the director's teammates cannot message anyone. ccp cannot stop a
  session that writes as another seat, and between sessions of one user it cannot prove a
  sender. The teammates' tools limit, the skill, the ledger and, if the operator chooses, an audit
  (OQ9) are what keep the rest.
- **Every delegated decision can be reversed.** A sign-off is revoked (D5), an ADR retired or
  superseded, an answer superseded. After a merge, a follow-up task does the work, and nothing
  reverts by itself.
- **A product without the block sees no change.** It needs no upgrade step, and the director is
  opt-in. Adding the block is optional, so `adopt` is one optional step: `ccp init --director`.
- **More round trips for what reaches the operator:** runner, lead, director, then operator. The
  kept classes skip the director's decision, but not its notice [per OQ2 (a)].
- **Cost:** the director is one more interactive session, on the operator's model. Its research
  and prototype teammates spend from the same allowance. The plane bounds them only through the
  weekly stop (§25).
- **ADRs amended:** ADR-0006 (the operator as escalation gate) and ADR-0039 (only the lead sends a
  notice), by D2, D3 and D7.

## Open questions for the operator

The SPEC text under each decision follows the recommended answer, and each dependent passage is
marked "[per OQn (x)]". The text the operator signs at tasking follows the operator's answer.

1. **The scope's shape.** (a) Per-authority switches only (`sign_off`, `adrs`, `spec_answers`,
   `gates`). (b) The switches plus `review_points`, which limits sign-offs and ADR acceptances to
   named points. (c) A per-task opt-in key in the task file. **Recommended: (b).** A delegation is
   usually scoped to a design stage, and a review point is one. (c) would put the grant in a file
   the lead writes.
2. **The classes the operator keeps.** Two parts:
   - **Route: through the director or straight to the operator?** (a) Straight: `ask-operator` or
     `needs_operator` at once, and the director sees the notice it dispatches. (b) Through: the
     director confirms it cannot decide, then the lead escalates. **Recommended: (a).** It departs
     from the ruling's wording, "Blockers go to the director first", for these classes only. The
     director could not decide them anyway, and (b) adds a round trip to the most urgent items.
     (b) follows the wording exactly.
   - **Confirm the list:** money; legal and compliance; contradicting a recorded operator
     decision, as D3 defines it; credentials, SSO, reauth and the operator's hands; production and
     irreversible operations without a backup; the delegation and carve-outs. Legal and money go
     beyond §17.9's list: legal is §3.2 gate 5, and §17.9 delegates spend within the allowance
     rules to the lead, which keeps it. **Recommended: confirm as listed.**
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
   longer than a fixed time. (c) Only the director, so notices wait. **Recommended: (a).** It
   departs from the ruling's wording, "The director dispatches the notices ccp fires", while the
   director is down. Under (c), a notice meant for the operator would wait unseen until the
   operator starts the director. (b) adds a clock and a race. (c) follows the wording exactly.
6. **May the director revise its own delegated records?** (a) Yes, within its delegation: they are
   the director's, not the operator's. (b) No: once recorded, they bind it as the operator's do.
   **Recommended: (a)**, which D3 assumes. (b) would make every delegated decision as hard to undo
   as the operator's.
7. **The plane's own development.** (a) No director for the plane's repo for now: its plane session
   stays the lead and reports to the operator. (b) A director for the plane once self-hosting
   (ADR-0031) runs tasks. **Recommended: (a)**, and revisit with self-hosting.
8. **How a director decision reaches the lead.** The lead's session may hold a peer session's
   message for approval, or let it expire, depending on its permission mode. It is not yet known
   whether the lead may record a sign-off on such a message.
   - (a) A cross-session message from the director's own session address (D1), if the spike shows
     the lead can act on it.
   - (b) The director commits a decision file under a decisions subdirectory of `director.dir`. The
     lead reads it at the integration tip and records it, citing the commit. Under (b):
     - close refuses a task PR that touches the decisions subdirectory;
     - the director's teammates may not write there.
   - (c) The operator confirms each decision in the lead's session.

   Neither (a) nor (b) proves who decided. Under (a), the director's teammates cannot send, because
   their tools omit messaging (D1), but any other agent the director session runs could. Under
   (b), a commit's author is whatever the shared checkout's git identity says, and the
   subdirectory rule is a declaration. Both are declarations made visible by the audit (OQ9).
   **Recommended: (a) if the spike passes, else (b).** (a) needs nothing new and keeps the one
   real limit, the teammates' tools list, in play. (b) is the fallback when messages cannot be
   acted on: it works without a live message, and a commit is a durable record, but it is no
   stronger on identity. (c) undoes the point of delegating. Under (b), D1's sender rule becomes
   "the lead records only a decision file committed under the decisions subdirectory", and D4 and
   D6 read the words from the file.
9. **An audit of the lead's records.** ccp cannot tell which session wrote a `design-seat` record,
   or who committed a change to the `director` block.
   - (a) A hook stamps each session's id from the harness's hook input. The precedent is the
     `SubagentStart` binding of a run (§9.1, §11.1). ccp records that stamped id on every lead record and on
     `ccp where`'s lead session. The board flags a lead record written from another session, and
     lists every commit that changed the `director` block, `spec_paths` or `adr.dir`. An id read
     from the environment is advisory only and never decides the flag.
   - (b) No audit: the skill and the ledger only.

   **Recommended: (a)**, if the spike shows a hook can stamp the id where ccp reads it. Otherwise
   (b), with those commits listed on the board.
10. **May a delegated SPEC sign-off rest on a director-accepted ADR?**
    - (a) No. It needs an ADR the operator accepted, whose decision calls for the change.
    - (b) Yes, if the ADR records the operator's approval of the brief it carries out.

    **Recommended: (a), and revisit after use.** It is the lead's ruling for the first slice: ccp
    can check that an ADR is operator-accepted, but not that the operator approved a brief.

## Suggested slicing

**Before any task: the spike** (OQ8, OQ9). It is an experiment that the lead and the operator run,
not a runner task, in a scratch product. It answers five questions:

- Can the lead record a sign-off on a cross-session message from a second session, in the lead's
  usual permission mode, and is a held or expired message seen as such?
- Does a message sent by a subagent of that second session arrive under the session's address?
- Does a teammate whose `tools:` list omits `SendMessage` and every cross-session tool fail to send
  any message?
- Can a hook stamp the session id from its hook input where ccp can read it?
- Is an environment-read id advisory only?

Its deliverable is a report, recorded in this ADR's notes. The operator answers OQ8 and OQ9 from
it, and the tasks below are written after that.

**Review point 1, the seat and its core (4 tasks), following the spike's result:**

1. **The seat, the block, relays and the teammates' agent types** (D1, D3, D8, and D9's two
   agent definitions): the `director` block and its loader, with the grant, `spec_paths` and
   `adr.dir` read at the integration tip; the `director` actor and its refusal; the session names
   in `ccp where` and the orientation; the research and prototype definitions with no messaging
   tools, and a test that holds them; the laundering and relay text; and §2.1, §2.2, §2.3, §2.7,
   §3.1, §3.3, §3.7, §8.1, §9.3, §17.9 (Harness limits, Relays) and §23.2 (actors). `sign_off:
   brief`.
2. **Delegated sign-off and its reversal** (D4, D5): `--by director` and its one spelling; the
   scope checks at record, claim and close, with the operator-accepted ADR check; the close refusal
   for a PR that changes the `director` block, `spec_paths` or `adr.dir`; `--revoke` with
   `--follow-up`; and §3.5. Depends on 1. `sign_off: brief`.
3. **The escalation path with delegated answers and gates** (D2, and D6's spec answers and gates):
   `gate ask-director`, `gate decide --by director` with the `director.gates` switch and the class
   refusal, `gate status`, `needs_director` with `question_for_director`,
   `director_via_maintainer` with the `director.spec_answers` switch, `resolved_by_director`,
   `waiting_on=director`, and §17.1, §17.2, §17.5, §17.6, §17.8, the rest of §17.9, §17.10 and
   §23.2 (reasons). Depends on 1. `sign_off: brief`.
4. **Notices** (D7): `--via director`, and §3.6 and §17.10's sender clauses. Depends on 1.
   `sign_off: brief`.

Tasks 2, 3 and 4 can run in parallel after 1. Under OQ8 (b), task 1 also adds the decisions
subdirectory and task 2 its close refusal.

**Review point 2, ADR acceptance, packaging and audit:**

- D6's ADR acceptance: `adr status --by director` (only proposed → accepted), its scope and link
  checks, and §6.6 and §31.2 (depends on 1).
- D9: the `ccp:director` skill and the lead's side (depends on 1, 2, 3 and 4, and on the ADR
  acceptance task).
- D9: `ccp init --director` and its templates; §4.5 (depends on 1).
- The audit, if OQ9 is (a).
- The board's `director` blocker and the delegated marks on sign-offs, gates and answers (§28,
  description only).

## Notes

- The director's notices, its sign-off words and its answers carry no product content in
  telemetry. Ledger events keep the words, as they do for the operator's today, and the
  observability rules do not change.
- The product's design for this feature also covered session restarts and the lead's prefer
  requests (`ccp tasks prefer`) on the director's behalf. Both work with today's commands and are
  skill text (D9).
