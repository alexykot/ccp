---
id: ADR-0047
title: "The director seat"
status: accepted
date: "2026-12-08"
deciders: operator
spec_refs: [S2, S3, S6, S8, S9, S17, S23, S28, S31]
amends: ["ADR-0006", "ADR-0039"]
requires: ["D2 D1", "D3 D1", "D4 D3", "D5 D4", "D6a D2", "D6a D3", "D6b D3", "D7 D1", "D8 D3", "D9a D1", "D9a D2", "D9a D3", "D9a D4", "D9a D6a", "D9a D6b", "D9a D7", "D9a D8", "D9a D10", "D9b D1", "D9b D3", "D10 D1", "D10 D2", "D10 D4", "D10 D5", "D10 D6a", "D10 D6b", "D10 D9b"]
notes: |-
  Proposed from a managed product's plane proposals for a product-level director seat, which the
  operator accepted as one feature on 2026-11-24, and from the operator's rulings of that day,
  quoted in Context. It adds a seat, moves part of the operator's authority to it by delegation and
  changes SPEC rules (listed per decision), so the operator decides it. The SPEC text under each
  decision is drafted for the operator's signature at tasking (§31); nothing here changes the SPEC.
  The operator answered OQ1–OQ7 and OQ10 on 2026-12-08, each with the recommended option. The lead
  and the operator ran the spike on 2026-12-09; its report is the "Spike report" section. The
  operator answered OQ8 and OQ9 from it the same day, each with the recommended option, OQ9's added
  after the spike, and OQ11, added with OQ9's answer, also with the recommended option. The
  passages that follow the answers are marked "[OQn (x), answered]". Every question is answered.
  2026-12-10: status proposed → accepted: Accepted by the operator on 2026-12-10, with the lead rulings L1–L18, in their words: "Yes, accept the ADR and continue."
  2026-12-18: the operator replaced the OQ7 answer and turned the director on for the plane's repo: "We need to set up director delegation now." The note under OQ7 has the grant.
decisions:
  - "D1 built"
  - "D2 built"
  - "D3 built"
  - "D4 built"
  - "D5 built"
  - "D6a built"
  - "D6b not_built"
  - "D7 built"
  - "D8 built"
  - "D9a not_built"
  - "D9b not_built"
  - "D10 not_built"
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

Four limits shape the mechanics:

- **The director is a separate session.** The runner is the lead's teammate. It reaches the lead
  through the team mailbox and no other session (§2.2).
- **The harness distrusts relays.** A message from another session is not the user's word, and
  an approval relayed by another agent is untrusted (§17.9, Harness limits). Authority has to rest
  on the operator's written grant, not on a message. The spike showed that the lead's session can
  act on a peer session's message: it arrives at once, labelled with the sender's session name, and
  the lead can record on it (Spike report, 1).
- **ccp does not authenticate seats; a hook narrows the gap.** A write's actor is the `ACTOR`
  environment variable (`ccp/queue.py`, `actor` and `lead_actor`), which any session can set, and a
  session id read from the environment is advisory for the same reason (Spike report, 4). The
  director shares the lead's checkout, so it could also commit a change to `plane.json`. The
  harness does give a hook the session id, and a subagent's agent id, in hook input the model
  cannot change (Spike report, 4). So a lead-only record made through a call the hook matches is
  refused from any session but the registered lead's, and from any subagent (D10) [OQ9 (a+),
  answered], within the threat model below. What else a seat may write is a declaration that its
  skill keeps and the ledger and the board show, not a barrier ccp enforces.
- **The harness marks a subagent's message, and a tool list limits who sends.** A subagent's
  cross-session message goes out under its parent session's name and address, but the harness
  wraps it in an `agent-message` marker carrying the subagent's agent id; a top-level message
  carries none (Spike report, 2). An agent whose tools omit every messaging tool cannot send
  through a tool (Spike report, 3). Teammates launched as such types cannot; which types a session
  launches is its skill's declaration. Between sessions of one user, ccp still cannot prove a
  sender: every Bash child, a teammate's included, inherits the session's messaging socket and
  token, so a teammate with Bash could in principle reach the socket directly, and what that
  message would look like at the lead is untested (Spike report, 3).

**Threat model** (Lead ruling L10). Sessions of one user cannot authenticate one another: each runs
as the same user, with a shell, in the same checkout. The hook (D10) stops mistakes and naive prompt
injection: an agent that runs a lead-only command where the hook sees it. A deliberately evasive
agent with a shell can get past any same-user mechanism: a script, `bash -c`, an alias, a forged
stamp, or a self-registration. Against that agent, what remains is the audit (D10) and the
operator's review. Every guard in this ADR is meant in that sense.

## Lead rulings

The lead ruled these points in review of this draft, within the operator's rulings above; L8 to
L18 on 2026-12-09, after the spike and in review of the spike's report, within the operator's
answers to OQ8, OQ9 and OQ11. The operator accepted them with this ADR on 2026-12-10.
Each decision cites the one it carries out.

- **L1. The operator records are a named list:** PROJECT, the SPEC, an ADR whose `deciders` is not
  `director (delegated)`, and a record made `--by operator` or with `operator_via_*` (D3). A named
  list can be checked; "anything the operator decided" cannot. Below, an *operator-accepted* ADR
  is one whose `deciders` is not `director (delegated)`, the SPEC's form; a check that also needs
  the ADR accepted reads its `status` too.
- **L2. What judges a task is read at the integration tip, and close refuses a task PR that
  changes what close checks.** In a product with a director, close refuses a task PR that changes
  the `director` block, `spec_paths` or `adr.dir` without a brief the operator signed; that changes
  an existing ADR's `status`, `deciders`, `amends`, `supersedes` or `review_points`; that retires
  a decision of, or sets `superseded_by` on, an ADR whose `deciders` is not `director
  (delegated)`; or that adds an ADR whose
  `status` is not `proposed` (D3, D4). Those keys change only on the lead's record
  path. A task PR that edits another task's `review_point`, `paths` or `adr_refs` is the lead's
  and the reviewer's to catch. Otherwise a task could widen the grant, or move, relabel or
  pre-accept the records the checks read.
- **L3. `ccp adr status --by director` makes one move: `proposed` → `accepted`** (D6b). Retiring,
  superseding or reopening an ADR is a reversal, and reversals are the operator's.
- **L4. The director's teammates run only as the plugin's research and prototype types, whose
  tools omit messaging** (D1). Teammates launched as these types cannot send; which types the
  director launches is the skill's declaration. It is the one limit the harness enforces, so the
  design leans on it.
- **L5. A narrowed grant reverses what it no longer covers** (D4). Claim and close re-check against
  the grant at the integration tip, so the operator narrows a delegation by editing one block, not
  by revoking each sign-off.
- **L6. A delegated acceptance never approves SPEC text** (D3, D4, D6b) [OQ10 (a), answered]. A delegated
  sign-off on SPEC-changing text needs an ADR the operator accepted, and §31.1 says an acceptance by
  delegation is not an acceptance for SPEC text. §31 keeps the SPEC's rules the operator's, and ccp
  can check who accepted an ADR but not what the operator approved in a brief.
- **L7. A question forwarded to the director is `escalated`, with `escalated_to: director`** (D2).
  It has left the maintainer as an escalation to the operator has, so it reuses that state; the
  board and `process` still treat it as open, so the director's answer, or the lead's
  `needs_operator`, can follow.
- **L8. The hook also guards Write and Edit of spec answer files** (D10). The lead writes an
  answer file with Write and the runner applies it with `process` (§17.3), so a hook on Bash alone
  would leave the director's delegated spec answers (D6a) unguarded.
- **L9. The board's commit list includes the product's `.claude/settings.json`** (D10). The hook
  is loaded through those settings, so removing it there must show as a commit, as the operator's
  answer to OQ9 assumes.
- **L10. The threat model** (Context; D1, D10, Consequences). Sessions of one user cannot
  authenticate one another, so the hook stops mistakes and naive injection, and the audit and the
  operator's review are what remain against a deliberate evasion; claiming more would promise what
  no same-user mechanism gives.
- **L11. The lead-only ADR moves are `adr status`, `adr supersede` and `adr decide … retired`**
  (D10). Recording a decision `not_built`, `built` or `live` stays any seat's: an implementer flips
  it in its own PR under `adr.strict` (§6.7, §15.4), and D3 keeps recording `built` allowed.
- **L12. There is one registration slot per seat, and the latest registration wins** (D10). A
  hijack then de-registers the real lead, whose next record is refused naming the current
  registration and its time, so it is seen at once rather than sharing the slot unseen. A hijacker
  that re-registers the lead's own id afterwards leaves the lead unrefused; only the board's list
  of registrations shows it.
- **L13. The hook refuses every model Write or Edit of a file only ccp writes, from any session**
  (D10). Those files are written through ccp, which records its own event, so a model's write is
  never legitimate, and a hand-edited gate file or ledger line would get past the hook's other
  refusals. The headless launch record is one of them: a hand-written one would bind a session
  (Lead ruling L16). Under `QUEUE_ROOT/progress/` only the phase file, `progress/<task_id>.json`,
  is ccp's: every worker writes its report under `progress/<task_id>/` with Write, runners and
  verifiers draft there too, and a runner being rotated writes its hand-off there.
- **L14. The hook reads the `director` block at the integration tip, and the registrations from
  the queue** (D10). It is a scope check like D3's, so it reads the same grant; the working copy is
  the shared checkout, which the director can edit.
- **L15. The hook's lead-only list is derived from the code** (D10): the write forms on
  `lead_actor()`'s call path, the gate's and the runner's lead commands, the lead-only ADR moves
  and answer files, pinned by a test in task 8. `tasks prefer` and `tasks hold` with no task and no
  `--clear` are reads, and are not refused. A hand-kept list would drift from the commands it
  guards.
- **L16. The hook parses precisely only what the queue records as bound, and matches loosely
  everywhere else, in the registered director's session always** (D10). The bound list is read
  only from the queue: `runs/`, the runner-slot records in `work.json`, the headless launch record
  and the registrations. Its ids are matched against the hook input, never the environment,
  `ACTOR` or anything the call claims. A bound run makes only its (`session_id`, `agent_id`) pair
  precise: `SubagentStart` binds the oldest pending run of an agent type whatever the session
  (§11.1), so a run that bound its whole session could make the director's precise. A whole
  session is bound only as the registered lead, as a runner slot's recorded id, or as a headless
  child whose session id ccp recorded before launching it. The registered director's session is
  matched loosely whatever else names it. Today ccp records session ids only for §11.1 runs; the
  rest is task 8's. The precise parse is shell-aware: separators count only outside quotes, and
  heredoc bodies and comments are data, so a quoted `--body` or a multi-line `--note` never
  parses as a command. A `$( )` or backticks inside double quotes or an unquoted heredoc
  (`<<EOF`) is parsed as a command, because bash runs it; a quoted heredoc's body (`<<'EOF'`,
  `<<"EOF"`) stays data. What it cannot parse safely, the hook cannot see. A false refusal in a
  bound session would stop delivery; elsewhere it costs a rephrased command, which the refusal
  suggests, and loose matching catches subshells, prefixes and `python -m ccp`. Every match is on
  whole words.
- **L17. The hook exits 2 on its own error once a call has matched a lead-only command** (D10).
  Failing closed keeps an error from becoming a bypass; a timeout still fails open, so the hook
  has a fast path, a plain string check before ccp is imported.
- **L18. The operator registers the director's session as they register the lead's, and the lead
  treats a message under the director's name from any other address as a relay** (D1, D10).
  `--register-director` records the session's id and its messaging socket address. A session's
  name is whatever it was launched with; the registered socket address ties the name to the
  session the operator started, and the registered id keeps the hook matching that session
  loosely, whatever else names it (Lead ruling L16).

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
   limits, this one is kept by the skill and made visible by the ledger and the board. ccp alone
   cannot stop a session that sets another seat's `ACTOR`; a hook refuses a lead-only record made
   through a call it matches from any session but the registered lead's, and from any subagent
   (D10, Threat model) [OQ9 (a+), answered]. Chosen.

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
    and the plane ships their templates only (D9b).
  - It runs research and prototypes as its own background teammates, which write only under its
    directory. Their results inform briefs, never a
    task's evidence (§2.3). It launches them only as the plugin's research and prototype agent
    types, below (Lead ruling L4). Teammates launched as these types cannot send: their tools omit
    `SendMessage` and every other cross-session tool, a limit the harness enforces. Which types
    the director launches is the skill's declaration.
  - It writes briefs that the lead turns into proposed ADRs. The lead never reopens what a brief
    records as decided with the operator.
  - It decides what the lead forwards to it (D2), within its delegation (D3–D6b), by message to the
    lead, who records the decision.
  - It dispatches the operator's notices (D7).
- **What it must not do:**
  - edit ADRs, the SPEC, PROJECT, task files, `plane.json`, source or tests;
  - run any ccp write other than `ccp notify sent --via director` (D7), or set `ACTOR` to another
    seat's id;
  - direct the runners: it asks the lead;
  - decide beyond its delegation, change its own delegation, or record a carve-out (D8).
- **The lead's records are guarded against mistakes; the other limits are declarations.** The
  `ccp:director` skill states the limits. ccp refuses what it can see: `--via director` from
  another actor, any other `--via` from the actor `director`, and that actor on any other
  recording command (D7). Where D10's hook runs, a lead-only record made through a call the hook
  matches is refused from any session but the registered lead's, and from any subagent, whatever
  `ACTOR` it sets [OQ9 (a+), answered]. That stops a mistake or a naive injection, not a
  deliberate evasion (Threat model). What stays declared:
  - a lead-only call the hook does not match (D10 lists them), and a session it is not loaded in;
  - a session that registers itself as the lead by a command the hook does not see, such as a
    script; it de-registers the real lead, whose next record is refused (D10, OQ11);
  - `ACTOR=design-seat` on a record that is not lead-only, and a commit the director makes to
    `plane.json`.

  The ledger records every write's actor, and the hook stamps each record a call it matches
  writes with the session and subagent. On a call the hook does not see, a stamp can be forged,
  so the board catches a naive bypass, an unstamped record, and not a deliberate one. A scope
  check reads the grant from the integration tip (D4), close refuses a task that widens it (Lead
  ruling L2), and the board lists every commit that changes it (D10). The tools limit above is
  the harness's: it holds for teammates launched as those types.
- **Its teammates' agent types:** two plugin agent definitions, one for research and one for
  prototypes. Each has a `tools:` allowlist that omits `SendMessage` and every other cross-session
  tool, and a test holds the allowlists to that. The `ccp:director` skill (D9a) launches the
  director's teammates only as these types (Lead ruling L4).
- **Its tools:**
  - the operator's interactive session, with ccp's read commands (the board, `ccp tasks list`,
    `ccp notify pending`, `ccp notify render`);
  - the `ccp:director` skill (D9a);
  - the notify tool named in `notify.lead`, when one is configured;
  - git, to commit its own records by explicit path only, because it shares the checkout with
    the lead.
- **Its ledger actor:** `director`, used only by its notices.
- **Its model:** the operator's choice, as for the lead. ccp writes none.
- **Its session name:** `<project_id>-director`; the lead's is `<project_id>-lead`. Both are
  constants. `ccp where` and the orientation print them. The orientation names the director among
  the seats and tells every interactive session to confirm its role with the operator before it
  acts as one. A restarted director boots from its state file, the operator registers it again
  (D10), and the lead resends what was waiting on it.
- **Sender identity:** the lead acts on a director decision only in a cross-session message whose
  sender name is `<project_id>-director`, which comes from the messaging socket address the
  operator registered for the director's session, and which carries no subagent (`agent-message`)
  marker [OQ8 (a), answered; the registered address: OQ11 (a), answered, Lead ruling L18]. Anything
  else is a relay (D8): a message under the director's name from any other address, and one a
  subagent of the director sent, which arrives under the director's name inside that marker (Spike
  report, 2). The operator registers the director's session with `! ccp where --register-director`
  in it, which records its session id and socket address from its environment, and registers it
  again after a restart (D10). Teammates launched as the types above cannot send through a tool;
  which types the director launches is the skill's declaration. Between sessions of one user,
  identity rests on the session name, the registered address, the marker, that tools limit, the
  skill and the ledger; ccp cannot prove a sender (Threat model).
  - **A message that does not arrive:** the spike saw no message held or expired (Spike report),
    so the director checks on the board that the lead recorded each decision it gave (D10's
    delegated marks), and resends any it does not find.
  - **The residual:** every Bash child, a teammate's included, inherits the session's messaging
    socket address and token, so a teammate with Bash could in principle reach the socket
    directly. What such a message would look like at the lead is untested (Spike report, 3); if
    it carries the director's name and address and no marker, the sender rule passes it. D10's
    hook guards who records, not who sent, so this is seen only after the fact: the director finds
    on the board a decision marked as its own that it never gave. A stronger guard is possible: for
    the director's teammate types (`agent_type` in the hook input), the hook strips both messaging
    variables from the call, if the harness lets a hook rewrite tool input. Task 8 tests whether it
    does; turning it on is the operator's decision (D10).

**SPEC changes.**

§2.1, the seat table. CURRENT: there is no director row. PROPOSED, a row after the design seat:

> | **Director** (product direction, delegated approver) | an interactive session the operator launches in the product's main checkout, beside the lead; not a teammate (§2.7) | keep the product's direction records under `director.dir`; run research and prototype teammates that write only there; decide what the lead forwards to it, within its delegation (§3.7); talk product direction with the operator; dispatch the operator's notices (§3.6) | edit ADRs, SPEC, PROJECT, task files, `plane.json`, source or tests; run a ccp write other than `ccp notify sent --via director`, or write as another seat's actor; direct runners; decide beyond its delegation or change it; record a carve-out (§17.9) |

§2.2, last bullet. CURRENT:

> - The route to the operator is the lead's session, and on the triggers of §3.6 the product's notify channel as well.

PROPOSED:

> - The route to the operator is the lead's session, and on the triggers of §3.6 the product's notify channel as well. In a product with a director (§2.7), the lead forwards what it cannot resolve to the director first; what the director cannot resolve within its delegation (§3.7) it tells the lead, which records the escalation to the operator (§17.9, §17.6), and the director dispatches the notice (§3.6). A class §3.7 keeps for the operator the lead escalates at once.

[OQ2 (a), answered.]

§2.3, second bullet, its first three sentences. CURRENT:

> - **The seat that rules never produces the evidence it rules on.** The seats that rule on a task are the lead and the runner at a gate. Evidence either produced does not count, except an operator step the operator approved (an approved `operator` gate, §17.9).

PROPOSED:

> - **The seat that rules never produces the evidence it rules on.** The seats that rule on a task are the lead, the runner at a gate, and the director when it decides within its delegation (§3.7). Evidence any of them produced does not count, except an operator step the operator approved (an approved `operator` gate, §17.9). The director's research and prototypes are never a task's evidence.

New §2.7. CURRENT: none. PROPOSED:

> ### 2.7 The director
>
> A product with a `director` block in `plane.json` (§8.1) has a director: an interactive Claude Code session the operator launches in the product's main checkout, named `<project_id>-director` (the lead is `<project_id>-lead`; `ccp where` prints both). It is not a teammate: the lead cannot spawn, rotate or stop it, and the runner cannot message it. Its model is the operator's choice. It keeps the product's direction records (roadmap, briefs, state, ideas) under `director.dir` and commits them by explicit path; it runs research and prototypes as its own teammates, which write only there, launched only as the plugin's research and prototype agent types: teammates launched as these types cannot send, because their tools omit `SendMessage` and every other cross-session tool, and which types the director launches is its skill's declaration. It decides what the lead forwards to it (§17.9, §17.6) within its delegation (§3.7), by a cross-session message to the lead from its own session, which the lead records as the director's: the lead acts only on a message whose sender name is `<project_id>-director`, which comes from the messaging address the operator registered for its session (`ccp where --register-director`, registered again after a restart), and which carries no subagent (`agent-message`) marker; anything else is a relay (§17.9). Its one ccp write is `ccp notify sent --via director` (§3.6), as the ledger actor `director`; ccp refuses that actor on any other recording command, and any other `--via` from it. Its other limits are kept by its protocol, the plugin's `director` skill, and shown by the ledger: ccp does not authenticate a session's `ACTOR`, and between sessions of one user it cannot prove a sender; identity rests on the sender name, the registered address, the subagent marker, that tools limit, the skill and the ledger, and a teammate with Bash inherits the session's messaging socket, which only the protocol keeps it from using.

[The message route and the sender rule: OQ8 (a), answered. The registered address: OQ11 (a),
answered, Lead ruling L18; task 8 adds that clause here and in §17.9's Relays, with the
registration.]

§8.1, the block table. CURRENT: no `director` row. PROPOSED, a row:

> | `director` | the director seat and its delegation: `dir`, `grant`, `sign_off`, `review_points`, `adrs`, `spec_answers`, `gates` | §2.7, §3.7 |

[OQ1 (b), answered.]

§9.3, the bullet on how questions flow. CURRENT:

> - how questions flow: implementation questions go to the runner, spec questions to the design seat, and only the design seat may bring a question to the operator; on the triggers of §3.6 the operator is also notified (the plane names the triggers, the product the channel);

PROPOSED:

> - how questions flow: implementation questions go to the runner, spec questions to the design seat, and only the design seat may bring a question to the operator; in a product with a director it forwards the question to the director first, and records an escalation to the operator only when the director tells it it cannot resolve it, or at once for a class the operator keeps (§3.7), and the director dispatches the notice (§3.6); on the triggers of §3.6 the operator is also notified (the plane names the triggers, the product the channel);
> - in a product with a director, the session names of the lead and the director, and that an interactive session confirms its role with the operator before acting as either;

[OQ2 (a), answered.]

§23.2, the actors sentence. CURRENT:

> Actors are seat ids (`design-seat` for the lead, `task-runner` for a runner, `task-verifier` for the verifier subagent), `operator` and `system`.

PROPOSED:

> Actors are seat ids (`design-seat` for the lead, `task-runner` for a runner, `task-verifier` for the verifier subagent, `director` for the director, which writes only `notify` `sent`), `operator` and `system`.

**Code (estimate).** `ccp/config.py` and `contracts/plane_config.schema.json` (the block); `ccp/lib.py`
`ACTORS` and the contracts' actor enums; the actor refusal in `ccp/queue.py`; `ccp where`;
`plugin/orientation.md` and `plugin/hooks/orientation.sh`; the two teammate definitions in
`plugin/agents/` (new) and the test of their allowlists. About 170 lines of code, 80 of definition
text and 90 of tests, mostly the block's loader.

### D2. Blockers run runner → lead → director → operator

The runner's routes do not change: it raises spec questions and gates to the lead (§17.3, §17.9).
The lead decides what it can, as today. What it would have brought to the operator it forwards to
the director instead, after recording the hand-off:

- **A gate:** `team.sh gate ask-director <id>` sets the file to `waiting_director` and the task's
  `waiting_on` to `director`, and records `gate`/`escalated` with `to: director`. When the
  director decides within its delegation (D6a), the lead records it with `gate decide … --by
  director`: `decided_by: director_via_design_seat`, `authority` the grant. When the director
  cannot resolve it, it tells the lead, which runs `gate ask-operator` as today. That fires
  `decision`, and the director dispatches the notice (D7).
- **A spec question:** a new verdict, `needs_director`, with the question for the director in a
  new field, `question_for_director`, moves the blocked tasks to `waiting_on=director`. The
  question's status becomes `escalated`, with a new field `escalated_to: director`, and the ledger
  gets `question`/`forwarded_to_director` (Lead ruling L7). The board and `process` treat it as
  open: `process` accepts a later answer to it, as it does for an open question. The director's
  answer is recorded as a `resolved` ruling with `answered_by: director_via_maintainer` (D6a), and
  the ledger gets `question`/`resolved_by_director`. When the director cannot resolve it, it tells
  the lead, which rewrites the answer as `needs_operator`, as today (`escalated_to: operator`). That
  fires `decision`, and the director dispatches the notice (D7).
- **The status fold:** the verdict → status mapping in `ccp/lib.py` (a question's `answered`
  event), and the same mapping in `scripts/observability/spec_maintainer.py`, become:
  - `needs_operator` → `escalated`, `escalated_to: operator`;
  - `needs_director` → `escalated`, `escalated_to: director`;
  - any other verdict → `answered`.

  The `escalated` event sets `escalated`/`operator` and `forwarded_to_director` sets
  `escalated`/`director`. `resolved_by_director` sets `answered` with verdict `resolved`, as
  `resolved_by_operator` does. An `escalated` question with no `escalated_to` reads as `operator`,
  so older files keep their meaning. `contracts/question.schema.json` gains `escalated_to`
  (`director`, `operator`).
- `director` is a wait reason. The board shows it as a blocker kind (D10). It is not a §3.6
  trigger: the operator is not told about what the director still holds.

A gate or question in a class the operator keeps (D3) goes straight to `ask-operator` or
`needs_operator`. The director still sees it, because it dispatches the notice (D7). [OQ2 (a),
answered. This departs from the ruling's wording, "Blockers go to the director first", for the
kept classes only: the director could not decide them, and the detour delays the most urgent
items.]

**SPEC changes.**

§17.1, fourth sentence. CURRENT:

> Whatever needs the operator is raised in the lead's session (§17.10), and on a trigger of §3.6 reaches the product's notify channel too.

PROPOSED:

> Whatever needs the operator is raised in the lead's session (§17.10), and on a trigger of §3.6 reaches the product's notify channel too. In a product with a director (§2.7), the lead forwards it to the director first; what the director cannot resolve within its delegation (§3.7) it tells the lead, which records the escalation to the operator, and the director dispatches the notice (§3.6). A class §3.7 keeps for the operator the lead escalates at once.

[OQ2 (a), answered.]

§17.2, after the table. CURRENT:

> Only the spec maintainer may return `needs_operator`; seats never contact the operator about spec questions.

PROPOSED:

> Only the spec maintainer may return `needs_operator` or, in a product with a director, `needs_director`; seats never contact the operator about spec questions. With a director, the spec maintainer returns `needs_director` for what it would have returned `needs_operator`, except a question in a class §3.7 keeps for the operator; when the director tells it it cannot resolve a question, it rewrites the answer as `needs_operator`. The director's one contact with the operator about a spec question is the `decision` notice it dispatches (§3.6).

[OQ2 (a), answered.]

§17.3, the question file's `status`. CURRENT:

> `raised_by`, `route` (`spec_maintainer`), `status` (`open`, `answered`, `escalated`),

PROPOSED:

> `raised_by`, `route` (`spec_maintainer`), `status` (`open`, `answered`, `escalated`), `escalated_to` (with `escalated`: `director` after `needs_director`, `operator` after `needs_operator`; absent reads as `operator`),

§17.5, the verdict table. CURRENT: three rows. PROPOSED, a fourth row:

> | `needs_director` | `reasoning`, `question_for_director` | Moves the blocked tasks to `waiting_on=director`, sets the question `escalated` with `escalated_to: director`, and prints `wait_for_lead`; `process` accepts a later answer to it, as to an open question |

§17.8, the event table. CURRENT, its last row:

> | `question` | `resolved_by_operator` | `question_id`, `commit_sha` |

PROPOSED, that row and two new ones after it:

> | `question` | `resolved_by_operator` | `question_id`, `commit_sha` |
> | `question` | `forwarded_to_director` | `question_id`, `blocks` |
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

> Whatever needs the operator is raised in the lead's session: the runner's question or gate reaches the lead through the mailbox, and the lead asks the operator or decides it (§17.9). In a product with a director, the lead forwards it to the director first and records the hand-off (`gate ask-director`, `needs_director`); the director decides within its delegation (§3.7), or tells the lead it cannot, and the lead records the escalation (`gate ask-operator`, `needs_operator`) and the director dispatches the notice (§3.6). A class §3.7 keeps for the operator the lead escalates at once.

[OQ2 (a), answered.]

§23.2, the `waiting_on` `set` row's reasons. CURRENT:

> `reason` (`quota`, `reauth`, `operator_decision`, `runner`, `spec_maintainer`, `design_seat`, `null-class`, `operator_step`; `steerer` only in older ledgers)

PROPOSED:

> `reason` (`quota`, `reauth`, `operator_decision`, `runner`, `spec_maintainer`, `design_seat`, `director`, `null-class`, `operator_step`; `steerer` only in older ledgers)

**Code (estimate).** `scripts/team.sh`, `scripts/observability/team.py` and `ccp/gateledger.py` (`ask-director`,
`--by director`, `gate status`); `scripts/observability/spec_maintainer.py` (`needs_director`,
`resolved_by_director`); `contracts/escalation.schema.json`, `contracts/question_answer.schema.json`,
`contracts/question.schema.json` (`escalated_to`); the question fold and the wait reasons in
`ccp/lib.py`. About 240 lines and 150 of tests. The runner's
definition does not change.

### D3. The delegation is a written grant with a scope

The `director` block holds the operator's grant:

| Key | Default | Meaning |
|---|---|---|
| `dir` | `docs/director/` | where the director's records live |
| `grant` | none | where and when the operator gave the delegation: a one-line reference (date and words, or a document path). Required when any authority below is on |
| `sign_off` | `[]` | the sign-off stages the director may give: `brief`, `build` |
| `review_points` | `[]` (every point) | the review points its sign-offs and ADR acceptances may cover [OQ1 (b), answered] |
| `adrs` | `false` | it may accept a proposed ADR (D6b) |
| `spec_answers` | `false` | it may answer a spec question forwarded to it (D6a) |
| `gates` | `false` | it may decide a gate forwarded to it, outside the classes the operator keeps |

With every authority off, the director plans and forwards, and decides nothing.

**The authoritative grant** is the `director` block of `plane.json` at the integration tip (the
integration branch's head before the task's merge), never a task's branch or the shared
checkout's working copy. Every scope check reads all its inputs there (Lead ruling L2):

- the `director` block, `spec_paths` and `adr.dir`, which decide what is delegated, which tasks
  change the SPEC and which ADRs count;
- the ADRs' frontmatter: `status`, `deciders`, `amends`, `supersedes` and `review_points`;
- the task's own `review_point`, `paths` and `adr_refs`.

A task's branch cannot change what close checks (Lead ruling L2). In a product with a director,
close refuses a task PR that changes the block, `spec_paths` or `adr.dir` without a brief the
operator signed; that changes an existing ADR's `status`, `deciders`, `amends`, `supersedes` or
`review_points`; that retires a decision of, or sets `superseded_by` on, an ADR whose `deciders`
is not `director (delegated)` (recording `built` stays allowed); or that adds an ADR whose
`status` is not `proposed` (D4). Those keys change only
on the lead's record path, the integration branch (`ccp adr status`, `ccp adr supersede`, or a
commit the lead makes there), never in a task. Another task's `review_point`, `paths` and
`adr_refs` are read at the tip too, but close does not check a PR's edits to them: those are the
lead's and the reviewer's to catch. The lead edits the
block only on the operator's own word in the lead's session. A change to the delegation is a
carve-out (D8), so a relayed one is never written.

**What the operator keeps.** No delegation covers these. Each goes to the operator:

- money: spend, payments, the allowance checkpoint (the `spend` gate class);
- legal and compliance matters;
- a decision that contradicts one the operator recorded (defined below);
- credentials, single sign-on and re-authentication, and anything else that needs the operator's
  hands (the `credential` and `reauth` classes);
- promotion to production, and an irreversible destructive operation without a verified backup;
- the delegation itself, and any carve-out from an operator gate.

Four of these go beyond §17.9's list of what the lead must bring to the operator, and are
additions [OQ2, the list confirmed as is, answered]:

- **Legal** is an operator gate (§3.2, gate 5) but not on §17.9's list. A delegate should not take
  a legal risk for the operator.
- **Money:** §17.9 delegates "spend within the project's allowance rules" to the lead. The lead
  keeps that. The director gets no spend authority of its own, so a spend gate the lead does not
  decide goes to the operator.
- **The delegation itself:** §17.9 has no delegate to guard. A delegate that could change its own
  grant would have no limit.
- **Carve-outs:** §17.9 leaves to the lead's judgement whether a gate needs the operator. A standing
  exception to an operator gate is the operator's alone, by the ruling that a relayed carve-out is
  never recorded.

**Contradicting a recorded operator decision** means changing an operator record without an
ADR the operator accepted that calls for the change. The operator records are (Lead ruling L1):

- PROJECT;
- the SPEC;
- an ADR whose `deciders` is not `director (delegated)`;
- a record made `--by operator`, or with a `decided_by` or `answered_by` of `operator_via_*`.

So:

- **A delegated sign-off on a task that changes SPEC text** holds only when the task's `adr_refs`
  cite a decision of an ADR the operator accepted, not a delegated one, and that decision calls for
  the change (Lead ruling L6). SPEC-changing means: at `brief`, the task's `paths` name a
  `spec_paths` entry; at `build` and at close, also the PR's diff touching a `spec_paths` entry, or
  the task's latest verdict listing `spec_beyond_intent`. ccp checks that the cited ADR is accepted
  and not delegated. Whether its decision calls for this text is the director's judgement [OQ10
  (a), answered].
- **A delegated acceptance of an ADR that amends, supersedes or retires an operator-accepted ADR**
  (its `amends` or `supersedes` names one whose `deciders` is not `director (delegated)`) is
  refused. The operator accepts it.
- **A decision the director recorded within its delegation** is the director's, not the
  operator's. The director may revise it [OQ6 (a), answered].

**Which guard catches what.** ccp refuses mechanically only:

- the `spend`, `credential` and `reauth` gate classes;
- a delegated sign-off on SPEC-changing text whose `adr_refs` cite no operator-accepted ADR, judged
  by `paths` at `brief` and also by the PR's diff and the verdict's `spec_beyond_intent` at `build`
  and close;
- a delegated acceptance of an ADR that touches an operator-accepted one, and a supersede or retire
  of an operator-accepted ADR by a delegated one (D6b);
- a task PR that changes the `director` block, `spec_paths` or `adr.dir` without an
  operator-signed brief; that changes an existing ADR's `status`, `deciders`, `amends`,
  `supersedes` or `review_points`; or that adds an ADR whose `status` is not `proposed` (D4);
- a task PR that adds a `retired` entry to an ADR's `decisions`, or sets its `superseded_by`, when
  that ADR's `deciders` is not `director (delegated)`; recording a decision `built` stays allowed
  (D4);
- a task whose PR's diff touches a `spec_paths` entry when its authority is delegated (it carries a
  delegated sign-off, or its `adr_refs` cite only ADRs accepted by delegation) and it has neither a
  sign-off the operator gave nor an operator-accepted ADR cited (D4) [OQ10 (a), answered]. A task resting
  on §31.1's other approvals (an operator ruling, an accepted proposal, a plan the operator
  approved, or corrections) is unaffected.

These rest on the lead's and the director's judgement, as they rest on the lead's today:

- legal matters;
- other contradictions;
- whether the cited ADR's decision calls for the SPEC text being signed;
- a task PR that edits another task's `review_point`, `paths` or `adr_refs` (the reviewer's too);
- production promotion;
- destructive steps without a backup.

**SPEC changes.**

New §3.7. CURRENT: none. PROPOSED:

> ### 3.7 Delegation to the director
>
> In a product with a director (§2.7), the operator delegates to it, in writing, what `plane.json` `director` grants: `sign_off` (the stages it may sign, `brief`, `build`), `adrs` (accepting a proposed ADR), `spec_answers` (answering a spec question forwarded to it), `gates` (deciding a gate forwarded to it), and `review_points` (the points its sign-offs and acceptances may cover; empty, every point). `grant` names where and when the operator gave it, and is required when any of these is on; every authority is off by default. The grant that holds is the block at the integration tip, and every scope check reads all its inputs there: the block, `spec_paths`, `adr.dir`, the ADRs' frontmatter, and the task's `review_point`, `paths` and `adr_refs`. An existing ADR's `status`, `deciders`, `amends`, `supersedes` and `review_points` change only on the lead's record path, never in a task, and a task adds an ADR only as `proposed` (§3.5). A delegated decision is recorded as the director's, with the grant, and counts as the operator's for what it covers. The operator may reverse it (§3.5, §6.6, §17.6).
>
> No delegation covers: money; legal or compliance matters; contradicting a decision the operator recorded, that is, changing PROJECT, the SPEC, an ADR whose `deciders` is not `director (delegated)`, or a record made `--by operator` or `operator_via_*`, without an ADR the operator accepted that calls for the change; credentials, single sign-on, re-authentication or anything else that needs the operator's hands; production promotion, or an irreversible destructive operation without a verified backup; the delegation itself, or a carve-out from an operator gate (§17.9). A delegated sign-off on a task that changes SPEC text (its `paths` name a SPEC file; at `build` and at close, also its PR's diff touches one or its latest verdict lists `spec_beyond_intent`) holds only when the task's `adr_refs` cite a decision of an ADR the operator accepted, not a delegated one, and an acceptance by delegation is not an acceptance for SPEC text (§31.1); a delegated acceptance of an ADR that amends, supersedes or retires one the operator accepted is refused, and so is a supersede or retire of such an ADR by a delegated one (§6.6). A decision the director recorded within its delegation is the director's, and it may revise it. Of these, ccp refuses the `spend`, `credential` and `reauth` gate classes, the cases above, a task whose PR changes the `director` block, `spec_paths` or `adr.dir` without an operator-signed brief, a task whose PR changes an existing ADR's `status`, `deciders`, `amends`, `supersedes` or `review_points` or adds an ADR whose `status` is not `proposed`, a task whose PR retires a decision of, or sets `superseded_by` on, an ADR whose `deciders` is not `director (delegated)`, and a task whose PR's diff touches a SPEC file when its authority is delegated (a delegated sign-off, or `adr_refs` citing only ADRs accepted by delegation) and it has neither a sign-off the operator gave nor an operator-accepted ADR cited, which leaves a task resting on §31.1's other approvals unaffected (§3.5); legal matters, other contradictions, whether the cited decision calls for the signed text, a task's edits to another task's `review_point`, `paths` or `adr_refs`, production promotion and destructive steps rest on the lead's and the director's judgement.

[OQ1 (b), OQ2 (a), OQ6 (a) and OQ10 (a), answered.]

§3.1, first bullet. CURRENT:

> - The operator is an escalation gate, not the message bus. Only the design seat brings a decision to the operator, in its own session (§17). The plane names when the operator must hear, and the product names the channel (§3.6).

PROPOSED:

> - The operator is an escalation gate, not the message bus. Only the design seat brings a decision to the operator, in its own session (§17). In a product with a director (§2.7), it forwards the decision to the director first, and records an escalation to the operator only for what the director tells it it cannot resolve within its delegation (§3.7), or at once for a class §3.7 keeps for the operator; the director dispatches the notice (§3.6). The plane names when the operator must hear, and the product names the channel (§3.6).

[OQ2 (a), answered.]

§3.1, third bullet. CURRENT:

> - The operator's own records (PROJECT with the design seat, the ADRs they accept, approvals of SPEC changes, §31) are what the design seat answers to.

PROPOSED:

> - The operator's own records (PROJECT with the design seat, the ADRs they accept, approvals of SPEC changes, §31) are what the design seat answers to, and so are the director's records within its delegation (§3.7), which never override the operator's own.

§3.3, a sentence at the end. CURRENT: none. PROPOSED:

> In a product with a director, a gate the design seat would bring to the operator by its own judgement goes to the director first, and to the operator only when the director tells the design seat it cannot resolve it (§17.9); a gate in a class §3.7 keeps for the operator the design seat brings to the operator at once.

[OQ2 (a), answered.]

**Code (estimate).** Part of D1's loader: the keys, their defaults, `grant` required when an
authority is on, and the reader of the block, `spec_paths`, `adr.dir`, ADR frontmatter and the
task's keys at the integration tip. About 80 lines and 60 of tests.

### D4. A director sign-off is recorded as delegated

The director gives its sign-off words to the lead by message from its own session (D1), naming
the task, the stage and the head [OQ8 (a), answered]. The lead records them with `ccp tasks
sign-off <id> --by director --words "…"`.

- **The name:** `--by` refuses any value that, trimmed and in any case, contains `director` but is
  not exactly `director`. A delegated sign-off has one spelling.
- **The record:** with `--by director`, the `sign_off` `recorded` event also carries
  `delegated_from: operator` and `grant`, read from the block at the integration tip.
- **The scope check:** the command refuses (exit 2), naming the key, when `director.sign_off`
  lacks the stage, or when `director.review_points` is set and does not name the task's review
  point [OQ1 (b), answered]. It also refuses SPEC-changing text whose task's `adr_refs` cite no
  decision of an ADR the operator accepted (D3, Lead ruling L6) [OQ10 (a), answered]. At `brief`, that
  is a task whose `paths` name a `spec_paths` entry; at `build`, also one whose head's diff against
  the integration tip touches one, or whose latest verdict lists `spec_beyond_intent`. Every input
  but the diff is read at the integration tip: the block, `spec_paths`, `adr.dir`, the ADRs'
  frontmatter, and the task's `review_point`, `paths` and `adr_refs` (D3, Lead ruling L2).
- **Claim and close** accept a delegated sign-off as the operator's. They check its scope again
  against the integration tip: a sign-off the grant no longer covers does not hold, and the message
  names the key. A narrowed grant therefore reverses what it no longer covers (Lead ruling L5).
  Close re-checks the SPEC rule against the PR's diff ∩ `spec_paths` and the verdict's
  `spec_beyond_intent`, not only against the `paths` the sign-off was recorded with.
- **A PR that touches what judges it** (Lead ruling L2):
  - close refuses a task whose PR changes the `director` block, `spec_paths` or `adr.dir` of
    `plane.json` unless the task carries a `brief` sign-off the operator gave, not a delegated one;
  - close refuses any task whose PR changes an existing ADR's `status`, `deciders`, `amends`,
    `supersedes` or `review_points`, or adds an ADR whose `status` is not `proposed`. Those keys
    change only on the lead's record path, and a new ADR is accepted there;
  - close refuses any task whose PR adds a `retired` entry to an ADR's `decisions`, or sets its
    `superseded_by`, when that ADR's `deciders` is not `director (delegated)`. Recording a decision
    `built` stays allowed;
  - close refuses a task whose PR's diff touches a `spec_paths` entry when its authority is
    delegated (it carries a delegated sign-off, or its `adr_refs` cite only ADRs accepted by
    delegation) and it has neither a sign-off the operator gave nor an operator-accepted ADR cited
    [OQ10 (a), answered]. A task resting on §31.1's other approvals (an operator ruling, an accepted
    proposal, a plan the operator approved, or corrections) is unaffected.

  Close does not check a PR's edits to another task's `review_point`, `paths` or `adr_refs`; the
  lead and the reviewer do.

  The director cannot widen its own scope through a task, nor move or relabel the SPEC and the
  ADRs the checks read.
- **New head, new words:** a `build` sign-off covers one head, as today. A new head needs the
  director's new words.

**SPEC changes.**

§3.5, the recording paragraph's first sentence. CURRENT:

> The lead records each sign-off with `ccp tasks sign-off <id> --by <who> --words "…" [--stage brief|build] [--head <sha>] [--at <date>]`: a `sign_off` `recorded` event in the ledger (§23.2) with `stage`, `by`, `words` and `head`; the event's `at` is when.

PROPOSED:

> The lead records each sign-off with `ccp tasks sign-off <id> --by <who> --words "…" [--stage brief|build] [--head <sha>] [--at <date>]`: a `sign_off` `recorded` event in the ledger (§23.2) with `stage`, `by`, `words` and `head`; the event's `at` is when. `--by director` records the director's sign-off, given within its delegation (§3.7), as delegated: the event also carries `delegated_from: operator` and `grant`, read from the `director` block at the integration tip. Any other spelling of the director (a `--by` value that contains `director` in any case but is not exactly `director`) is refused (exit 2). The command refuses (exit 2), naming the key, a stage `director.sign_off` does not list, a task whose review point `director.review_points`, when set, does not name, and SPEC-changing text whose task's `adr_refs` cite no decision of an ADR the operator accepted (one whose `deciders` is not `director (delegated)`): at `brief`, a task whose `paths` name a `spec_paths` entry; at `build`, also one whose head's diff touches one or whose latest verdict lists `spec_beyond_intent`. The `director` block, `spec_paths`, `adr.dir`, the ADRs' frontmatter and the task's `review_point`, `paths` and `adr_refs` are read at the integration tip. Claim and close accept a delegated sign-off as the operator's while the grant at the integration tip still covers it, and name the key when it does not; close re-checks the SPEC rule against the PR's diff and the verdict's `spec_beyond_intent`. In a product with a director, close refuses a task whose PR changes the `director` block, `spec_paths` or `adr.dir` unless the operator, not the director, signed its brief, any task whose PR changes an existing ADR's `status`, `deciders`, `amends`, `supersedes` or `review_points` or adds an ADR whose `status` is not `proposed`, which happen only on the lead's record path (§6.6), any task whose PR adds a `retired` entry to the `decisions` of, or sets `superseded_by` on, an ADR whose `deciders` is not `director (delegated)` (recording a decision `built` stays allowed), and a task whose PR's diff touches a `spec_paths` entry when its authority is delegated (it carries a delegated sign-off, or its `adr_refs` cite only ADRs accepted by delegation) and it has neither a sign-off the operator gave nor an operator-accepted ADR cited; a task resting on §31.1's other approvals (an operator ruling, an accepted proposal, a plan the operator approved, or corrections) is unaffected.

[OQ1 (b) and OQ10 (a), answered.]

**Code (estimate).** `ccp/lifecycle.py` `sign_off` and `sign_off_gaps`; the close's diff checks
(the SPEC rule, the grant keys, the ADR frontmatter keys, new ADRs' status); `ccp/cli.py`; the event description
in `contracts/observability_event.schema.json`. About 140 lines and 160 of tests.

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

### D6a. Spec answers and gates may be delegated

Each authority holds only when D3's block, at the integration tip, turns it on.

- **Spec answers** (`director.spec_answers`): an answer to a question forwarded with
  `needs_director` is recorded as `resolved`, with `answered_by: director_via_maintainer` and
  `grant`. `process` refuses it when `director.spec_answers` is off. The operator reverses it with
  a new answer under `supersedes`, as a rewritten answer is today, and with a follow-up task when
  a task built on it has merged.
- **Gates** (`director.gates`): D2's `gate decide --by director`. It refuses the `spend`,
  `credential` and `reauth` classes, and is refused when `director.gates` is off. The operator
  reverses a gate decision as they would the lead's today.

**SPEC changes.**

§17.5, the `answered_by` sentence. CURRENT:

> `answered_by` is `spec_maintainer`, or `operator_via_maintainer` after the operator rules.

PROPOSED:

> `answered_by` is `spec_maintainer`, `director_via_maintainer` after the director rules within its delegation (§3.7; the answer also carries `grant`, and `process` refuses it when `director.spec_answers` is off), or `operator_via_maintainer` after the operator rules.

§17.6, a sentence at the end. CURRENT: none. PROPOSED:

> A `needs_director` question the director resolves is recorded the same way, with `answered_by: director_via_maintainer` and `question`/`resolved_by_director`.

**Code (estimate).** `scripts/observability/spec_maintainer.py` and the gate class check (with
D2's code). About 40 lines and 40 of tests.

### D6b. ADR acceptance may be delegated

It holds only when D3's block, at the integration tip, turns `director.adrs` on.

- **ADR acceptance** (`director.adrs`): the lead accepts a proposed ADR on the director's words
  [OQ8 (a), answered] with `ccp adr status N accepted --by director --note
  "…"`. The dated note reads `director (delegated, <grant>): <words>`, and the ADR's `deciders`
  reads `director (delegated)`. The command refuses in four cases:
  - any move other than `proposed` → `accepted`;
  - `director.adrs` is off;
  - `director.review_points` is set, and the ADR's `review_points` name a point outside it [OQ1
    (b), answered];
  - the ADR amends, supersedes or retires an operator-accepted ADR (D3).

  The first is Lead ruling L3: the director only accepts.
- **Supersede and retire:** `ccp adr supersede OLD NEW` and `ccp adr decide OLD Dn retired --by
  NEW` are refused when NEW's `deciders` is `director (delegated)` and OLD is operator-accepted
  (its `deciders` is not). Both read the frontmatter at the integration tip. Otherwise an ADR
  accepted by delegation could retire an operator's decision through a link the acceptance check
  never saw (D3).
- **Not for SPEC text:** an acceptance by delegation is not an acceptance for SPEC text under
  §31.1. Such text needs an ADR the operator accepted, or a delegated sign-off that rests on one
  (D3, D4) (Lead ruling L6) [OQ10 (a), answered].

  The operator reverses an acceptance with the moves that exist: retire or supersede the ADR. A
  follow-up task is written for each decision already built [OQ4 (a), answered].

**SPEC changes.**

§6.6, the `status` command. CURRENT:

> - `status N <status> [--note T]` — a move §6.4 allows (`superseded` only through `supersede`);

PROPOSED:

> - `status N <status> [--note T] [--by director]` — a move §6.4 allows (`superseded` only through `supersede`); `--by director` records an acceptance the director gave within its delegation (§3.7): the note reads `director (delegated, <grant>)` and `deciders` `director (delegated)`, and it is refused for any move other than `proposed` → `accepted`, when `director.adrs` is off, when the ADR's review points lie outside `director.review_points`, or when the ADR amends, supersedes or retires an ADR the operator accepted;

[OQ1 (b) and OQ4 (a), answered.]

§6.6, the `supersede` and `decide` commands. CURRENT:

> - `supersede OLD NEW [--decisions D2,D4] [--by Dk] [--archive]` — both links; without `--decisions` OLD becomes `superseded` with every decision retired, and `--archive` moves it into `adr.dir/archive/` (`git mv`); with it only those decisions are retired, and `--archive` is refused;
> - `decide N Dn <state> [--by REF] [--note T]` — one decision's state; `--by` must name an existing ADR or decision;

PROPOSED, a sentence at the end of each:

> […] and `--archive` is refused; it is refused when NEW was accepted by delegation (`deciders` `director (delegated)`, §3.7) and OLD was not;
> […] `--by` must name an existing ADR or decision; `retired --by` an ADR accepted by delegation is refused when N was not accepted by delegation;

§31.1, the second paragraph's first sentence. CURRENT:

> Text that only describes what an accepted task delivers (its own feature, including a knob it adds with a neutral default), and corrections limited to passages the task's change makes false, need no approval of their own: the task's acceptance (an operator ruling, an accepted proposal or ADR, or a plan the operator approved) is the approval, provided it describes that feature.

PROPOSED:

> Text that only describes what an accepted task delivers (its own feature, including a knob it adds with a neutral default), and corrections limited to passages the task's change makes false, need no approval of their own: the task's acceptance (an operator ruling, an accepted proposal or ADR, or a plan the operator approved) is the approval, provided it describes that feature. An acceptance by delegation (an ADR whose `deciders` is `director (delegated)`, §3.7) is not an acceptance for SPEC text: such text needs an ADR the operator accepted, or a delegated sign-off that rests on one (§3.5).

[OQ10 (a), answered.]

§31.2. CURRENT:

> Standing decisions are ADRs in the format of §6.

PROPOSED:

> Standing decisions are ADRs in the format of §6. In a product with a director, an ADR the director accepts within its delegation (§3.7) is accepted as the director's, and the operator may retire or supersede it.

**Code (estimate).** `ccp/adr.py` (`status --by director`, the scope and link checks, the `supersede`
and `decide … retired` refusals). About 110 lines and 100 of tests.

### D7. The director dispatches the operator's notices

In a product with a director, the director renders and sends each pending notice
(`ccp notify pending`) with the `notify.lead` tool from its own session. It records each one with
`ACTOR=director ccp notify sent <trigger> … --via director`, and it may send on its own judgement
(trigger `other`, with a `--note`), at its milestones for example. The `command` channel is
unchanged: ccp runs it. `upgrade` is dispatched the same way. With neither channel, the director's
session is the route: the director brings the notice to the operator there.

- `--via director` is refused unless the actor is `director`.
- `ccp notify sent` run as the actor `director` refuses any `--via` other than `director`.
- Every other recording command refuses the actor `director`.
- A notice is pending until a `sent` with `ok` true is recorded, whoever records it. The lead
  dispatches only while the director's session is not running [OQ5 (a), answered. This departs from
  the ruling's wording, "The director dispatches the notices ccp fires", only while the director
  is down: otherwise a notice for the operator would wait, unseen, for a session nobody is
  running].

**SPEC changes.**

§3.6, the sentence before the bullets. CURRENT:

> The plane owns the trigger, the content and the record; the lead dispatches; the channel is configuration.

PROPOSED:

> The plane owns the trigger, the content and the record; the lead dispatches, or in a product with a director (§2.7) the director; the channel is configuration.

§3.6, the record bullet's first sentence. CURRENT:

> - **Record.** `ccp notify sent <trigger> [--task ID] [--id ID] --via command|lead [--note TEXT]` writes a `notify` `sent` event (`trigger`, `project`, `task`, `id`, `via`, `by`: the seat it was run as, `ok`, `note`).

PROPOSED:

> - **Record.** `ccp notify sent <trigger> [--task ID] [--id ID] --via command|lead|director [--note TEXT]` writes a `notify` `sent` event (`trigger`, `project`, `task`, `id`, `via`, `by`: the seat it was run as, `ok`, `note`). `--via director` is refused unless it is run as the actor `director` (§2.7); run as that actor, `notify sent` refuses any other `--via`, and that actor may run no other recording command.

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

[OQ5 (a), answered.]

§3.6, the channels bullet's last item. CURRENT:

> - With neither, the lead's session is the route: the lead brings the notice to the operator there (§17.10).

PROPOSED:

> - With neither, the lead's session is the route: the lead brings the notice to the operator there (§17.10). In a product with a director, the director's session is the route, and the director brings it.

§3.6, the seats bullet. CURRENT:

> - **Seats.** Of the seats, only the lead sends (the command is `ccp`'s). With a `lead` channel it renders each pending notice, sends it with the tool and records it (`--via lead`); it may also send on its own judgment (trigger `other`). The runner and the workers never send; `by` records the seat a `sent` was run as (`$ACTOR` when it names a ledger actor, else `design-seat`).

PROPOSED:

> - **Seats.** Of the seats, only the lead sends, or, in a product with a director (§2.7), the director (the command is `ccp`'s). With a `lead` channel the sending seat renders each pending notice, sends it with the tool and records it (`--via lead`, or `--via director` for the director); either may also send on its own judgment (trigger `other`). With a director, the lead sends only while the director's session is not running. The runner and the workers never send; `by` records the seat a `sent` was run as (`$ACTOR` when it names a ledger actor, else `design-seat`).

[OQ5 (a), answered.]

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
is recorded as the director's own, within its delegation (D4–D6b), and needs no confirmation. These
are never recorded from a relay, by any seat:

- a carve-out: an exception to anything §3.7 keeps for the operator, such as a standing approval
  of a spend envelope or of a destructive step;
- a change to the director's delegation;
- the reversal of a delegated decision (D5, D6a, D6b).

The operator records them themselves [OQ3 (c), answered]: in their own words in the lead's session,
or by running the command. A seat that receives one relayed says so and asks the operator to give it
first-hand. A director decision is a relay unless it arrives in a cross-session message whose
sender name is `<project_id>-director`, from the address registered for the director's session,
and which carries no subagent (`agent-message`) marker (D1) [OQ8 (a), answered; the address:
OQ11 (a), answered]. A message a subagent of the director sends arrives under the director's
name inside that marker, so it is a relay. Teammates launched as the director's teammate types
cannot send one through a tool, because their tools omit messaging (D1); which types the director
launches is the skill's declaration.

The accepted proposals also asked for a rule against permission laundering. A seat refused by its
permission check never asks a peer session or teammate to run the same action. A seat asked to
run an action another seat was refused declines and tells the operator.

**SPEC changes.**

§17.9, Harness limits. CURRENT:

> **Harness limits.** The harness treats a message from another agent as not coming from the user, and an approval relayed by another agent as untrusted. Nothing here works around that: the authority rests on the operator's written grant; the runner's operator commands are pre-approved in the product's `.claude/settings.json`; where the harness still blocks an action, the runner reports it to the lead, who takes it to the operator.

PROPOSED:

> **Harness limits.** The harness treats a message from another agent as not coming from the user, and an approval relayed by another agent as untrusted. Nothing here works around that: the authority rests on the operator's written grant; the runner's operator commands are pre-approved in the product's `.claude/settings.json`; where the harness still blocks an action, the runner reports it to the lead, who takes it to the operator. A seat refused by its permission check never asks another seat or session to run the same action, and a seat asked to run an action another was refused declines and tells the operator.
>
> **Relays.** A decision the director gives within its delegation (§3.7), in a cross-session message whose sender name is the director's session (`<project_id>-director`, §2.7), from the address the operator registered for it, and which carries no subagent (`agent-message`) marker, is the director's own, recorded as such, not the operator's word relayed; anything else is a relay, a message under the director's name from another address or from a subagent of the director's session included. Teammates launched as the director's research and prototype agent types cannot send one through a tool, because those types' tools omit every messaging tool; which types the director launches is its skill's declaration (§2.7). Between sessions of one user nothing proves a sender beyond the sender name, the registered address, the marker, that limit, the director's protocol and the ledger. The operator's word relayed by any seat is never recorded for a carve-out from an operator gate or from anything §3.7 keeps for the operator, a change to the director's delegation, or the reversal of a delegated decision: the seat that receives one asks the operator to give it first-hand, and the operator records it themselves, in their own words in the lead's session or by running the command.

[The last clause: OQ3 (c), answered. The sender rule: OQ8 (a), answered; the registered address:
OQ11 (a), answered, added by task 8.]

**Code (estimate).** None in ccp. SPEC text, the `spec-maintainer` skill, the runner's and
implementer's definitions (the laundering line), and the `director` skill. About 40 lines of text.

### D9a. The plugin ships the director's skill and the lead's side

- **The `ccp:director` skill:** the director's protocol. It covers:
  - boot from the state file;
  - the brief and its hand-off to the lead;
  - what the director decides and what it forwards;
  - its limits (D1), stated as its own to keep;
  - prototypes and research as named background teammates, launched only as D1's agent types,
    with a brief template and their harness quirks;
  - guarding the inputs of an acceptance check before any result is seen;
  - notices (D7);
  - relays and carve-outs (D8).
- **The lead's side:** the `spec-maintainer` skill and the orientation gain the lead's side:
  - brief intake into proposed ADRs;
  - forwarding to the director (D2);
  - recording the director's decisions (D4–D6b), acting only on a message whose sender name is the
    director's session, from its registered address, with no subagent marker (D1);
  - the operator's registration of the lead's and the director's sessions, and what a refusal that
    names another registration means (D10);
  - asking the director for planned work when the runners are idle and nothing is preferred.
- **What stays the product's:** the roadmap's content, the brief's sections, the experiment
  method, the horizon and the delegation's own carve-outs. The plane checks none of them.

**SPEC changes.** None of its own. §2.1's director row (D1) names the skill. The skill text itself
is not normative.

**Code (estimate).** `plugin/skills/director/SKILL.md` (new), `plugin/skills/spec-maintainer`, the
orientation. About 300 lines of skill text and 30 of tests.

### D9b. `ccp init --director` writes the block and the templates

- **`ccp init --director`:** writes the block (every authority off) and starter templates where
  missing, under `director.dir`: a roadmap, a brief, a state file and an ideas registry. ccp never
  checks their content.
- **Registration first:** once the block is at the integration tip, the hook refuses every
  lead-only record until the operator registers the lead's session (D10, OQ11). D10 adds that
  step to what `ccp init --director` prints.

**SPEC changes.**

§4.5, a sentence. CURRENT: none. PROPOSED:

> `ccp init --director` adds a `director` block with every authority off (§3.7) and writes the director's starter templates under `director.dir` where missing; it overwrites none.

**Code (estimate).** `templates/` (four templates), `ccp/init.py`. About 60 lines of code, 80 of
template text and 50 of tests.

### D10. A hook guards the lead's records, and the board shows the director's waits, marks and audit

The board's `director` blocker is defined here and nowhere else; D2 only sets the wait. The hook
works within the threat model (Context, Lead ruling L10): it stops mistakes and naive injection,
and against a deliberate evasion what remains is the board's audit and the operator's review.

- **The `director` blocker:** a task with `waiting_on=director` (D2) shows a blocker kind
  `director` on the board, and a question `escalated` to the director counts as open. `ccp board
  status` exits non-zero while one is open, as for every wait (§23.4).
- **The delegated marks:** a sign-off, gate decision, spec answer or ADR acceptance the director
  gave is marked as the director's, with its grant.
- **The hook** [OQ9 (a+), answered]: in a product with a director, a PreToolUse hook on Bash,
  Write and Edit (Lead ruling L8), shipped in the plugin, gets the harness session id, and on a
  subagent's call its `agent_id` and `agent_type`, from its hook input, which the model cannot
  change (Spike report, 4). It hands that input to ccp, as the `SubagentStart` binding of a run
  does (§9.1, §11.1).
  - **What it reads:** the `director` block at the integration tip, as every scope check does
    (D3), never the working copy; with no block there, it lets every call through. It reads the
    registrations from the queue (Lead ruling L14).
  - **Its fast path:** it runs on every call, so a plain string check comes first, before ccp is
    imported: a call whose input names neither ccp, `team.sh`, `team.py` nor a queue path passes
    at once. When a call has matched a lead-only command and the hook then fails, it exits 2, and
    the call is refused (Lead ruling L17). A timeout lets the call through.
  - **It stamps every ccp record** written by a call it matches with that session id and agent id
    (no agent id on the session's own calls). How the stamp travels from the hook to the record
    is the task's to fix and test; its values come only from the hook input. An answer file's
    stamp comes from the hook's Write or Edit and is stored beside the file, and `process` carries
    it to the ledger; the file's own `session_id` field never counts. An id read from the
    environment (`CLAUDE_CODE_SESSION_ID`) is advisory, since subagents inherit it and any command
    can set it, and never stands in for the stamp. On a call the hook does not see, a stamp can be
    forged (Threat model).
  - **It refuses a lead-only record** made through a call it matches, from any session but the
    registered lead's, and from any subagent (`agent_id` present), whatever `ACTOR` it sets. The
    lead-only records are derived from the code (Lead ruling L15):
    - the write forms on the call path of `lead_actor()` (`ccp/queue.py`), which requires the
      lead's actor: `ccp tasks sign-off`, `--revoke` included (D4, D5), `ccp tasks ruling`, `ccp
      tasks follow-up`, and `ccp tasks prefer` and `ccp tasks hold` with a task or `--clear`. With
      neither, `prefer` and `hold` are reads that list the current preference or holds, and no
      match refuses them;
    - the gate's lead commands: `team.sh gate decide`, `gate ask-director` and `gate
      ask-operator` (D2, D6a);
    - the runner bookkeeping that writes the lead's `runner` events (§23.7): `team.sh runner
      spawn`, `bind`, `scope`, `rotate` and `stop`. They are in, because the director does not
      direct the runners (D1). `runner prompt`, `runner status` and a `--dry-run` write nothing
      and are out;
    - the ADR moves on the lead's record path: `ccp adr status`, `ccp adr supersede` and `ccp adr
      decide … retired` (Lead ruling L11). Recording a decision `not_built`, `built` or `live`
      stays any seat's: an implementer does it in its own PR under `adr.strict` (§6.7, §15.4);
    - a spec answer file, `questions/<question_id>.answer.json` (§17.5), which the lead writes in
      its own session (D2, D6a, Lead ruling L8).

    Task 8 has a test that pins this list to the code: every write form on `lead_actor()`'s call
    path, and the gate and runner commands that write as the lead.
  - **How it matches a lead-only command** (Lead ruling L16). Every match is on whole words, so
    `--holder` is not `hold` and `follow-ups` is not `follow-up`.
    - **Precisely,** only for what the queue records as bound (Lead ruling L16). The bound list
      is read only from the queue: the runs in `runs/` bound under §11.1, the runner-slot records
      in `work.json`, the headless launch record, and the registrations. Its ids are matched
      against the hook input's `session_id` and `agent_id`, never against the environment,
      `ACTOR` or anything the call claims.
      - A bound run makes only its (`session_id`, `agent_id`) pair precise, never its session.
        `SubagentStart` binds the oldest pending run of the starting agent's type, whatever the
        session it starts in (§11.1). A subagent the director launched as that type could take a
        pending run, and if the run bound its session, the director's own calls would be parsed
        precisely; bound to the pair, only that subagent's are, and a subagent is refused every
        lead-only record anyway.
      - A whole session is bound only as the registered lead's, as a runner slot's recorded
        session id, or as a headless child's, the architect's included (§9.4), whose session id
        ccp recorded before launching it. A slot recorded by its agent id binds that pair, as a
        run does.
      - The registered director's session is always matched loosely, whatever else names it.
      - Today ccp records a session id only when it binds a §11.1 run. It learns a headless
        child's only after the child exits, and a runner slot records only a name. Task 8 adds
        the rest: ccp chooses a headless child's session id and records it before the launch, if
        the CLI accepts `--session-id` (a task 8 test), and the runner bind records the slot's
        session or agent id, as task 8's teammate test decides.
      - The parse is shell-aware. It splits the command line into its simple commands at `;`,
        `&&`, `||`, `|` and new lines only outside quotes, and it reads heredoc bodies and
        comments as data, so a `--body "$(cat <<'EOF' … EOF)"` or a multi-line `--note` never
        parses as a command. A `$( … )` or backticks inside double quotes, or in the body of an
        unquoted heredoc (`<<EOF`), still runs, so it is parsed too; nothing inside single
        quotes or in a quoted heredoc's body (`<<'EOF'`, `<<"EOF"`) is.
      - It unwraps each simple command from `( … )`, `$( … )`, backticks and `{ …; }`, and
        from the prefixes `env`, `command`, `exec`, `nohup` and `time` and any leading variable
        assignments, before it looks for the command word.
      - It matches when one of them runs ccp (`ccp`, a path ending in `bin/ccp`, or `python -m
        ccp` in any form, `python3 -I -m ccp` included) or the gate and runner wrapper
        (`team.sh`, or `scripts/observability/team.py`) with a lead-only write form. A line it
        cannot parse safely, or a form it cannot unwrap, is among what the hook cannot see
        (below). The stamp uses this parse in every session.
    - **Loosely,** for every other call: the registered director's session, always, and any
      session or subagent the bound list does not cover. It matches a line that names ccp,
      `team.sh` or `team.py`, in a subshell, after a prefix or as `python -m ccp` included, and
      holds a lead-only command's words anywhere: `sign-off`, `ruling`, `follow-up`,
      `supersede`, `ask-operator`, `ask-director`; `prefer` or `hold` with an argument after it;
      `gate` with `decide`; `adr` with `status`, or with `decide` and `retired`; `runner` with
      `spawn`, `bind`, `scope`, `rotate` or `stop`. A false refusal there is cheap.
    - Whether an agent-team teammate, a runner slot for one, carries the lead's session id and
      an `agent_id` is a task 8 test; it decides what the runner bind records.
    - A refusal names what matched and says how to rephrase a call that does not run that
      command, such as moving the words out of a `--note` or a brief.
    - On Write and Edit, it matches the file's path, resolved.
  - **It refuses every model write of a file only ccp writes** (Lead ruling L13): a Write or Edit,
    from any session, the lead's included, of a queue file §23.7 gives to ccp alone:
    - the ledger, `QUEUE_ROOT/observability/events.jsonl`, and the rest of
      `QUEUE_ROOT/observability/`;
    - the gate files, `QUEUE_ROOT/escalations/`;
    - `QUEUE_ROOT/work.json`, and `QUEUE_ROOT/tasks/`, which holds each task's lease;
    - the phase file `QUEUE_ROOT/progress/<task_id>.json`, and nothing else under
      `QUEUE_ROOT/progress/`: every worker writes its report under `progress/<task_id>/` with
      Write (§23.7), runners and verifiers draft there too, and a runner being rotated writes its
      hand-off there (below);
    - the headless launch record, `QUEUE_ROOT/headless/<session_id>.json` (Lead ruling L16),
      which task 8 adds to §23.7's table (below) and to the queue's owned entries (§31.3);
    - `QUEUE_ROOT/verification/`, `QUEUE_ROOT/review/`, `QUEUE_ROOT/prompts/`, `QUEUE_ROOT/runs/`,
      the question files `QUEUE_ROOT/questions/<question_id>.json`, `QUEUE_ROOT/auth/` and
      `QUEUE_ROOT/board/`.

    A path matches only when it resolves under the queue root, so `QUEUE_ROOT/tasks/` never
    matches the task log's `docs/delivery/tasks/` or a worktree's task files. Task 8 pins this list
    to §23.7's table, and has the verify prompt name its verdict draft's path,
    `QUEUE_ROOT/progress/<task_id>/verdict.json`, so `verification/` stays on the list.
- **The registrations** (Lead rulings L12, L18) [OQ11 (a), answered]: the operator registers the
  lead's session with `! ccp where --register-lead` in it, and the director's with `! ccp where
  --register-director`, which records the director's session id and messaging socket address from
  its environment: the address for the lead's sender check (D1), the id so the hook matches that
  session loosely whatever else names it (Lead ruling L16). They are not lead-only records: the
  hook refuses both commands on any model's tool call it matches, from any session.
  - There is one slot per seat, and the latest registration wins. A hijack, a session that
    registers itself by a command the hook does not see, de-registers the real lead: the lead's
    next lead-only record is refused, and the refusal names the current registration and its time.
    A hijacker that re-registers the lead's own id afterwards leaves the lead unrefused; only the
    board's list of registrations shows it.
  - A lead session whose id changes is registered again, and so is a restarted director. Until a
    lead session is registered, the hook refuses every lead-only record and says how to register.
    The orientation tells the operator while this session is not the registered lead, and `ccp init
    --director` prints the step (D9b).
  - Two sessions in one checkout have different ids (Spike report, 4), so the director cannot pass
    the hook as the lead.
  - Untested, so task 8 tests each: whether `/clear` gives a new session id; whether a resumed
    session keeps its id; whether `CLAUDE_CODE_SESSION_ID` and the messaging variables are set in a
    `!` shell; whether a `!` command passes through PreToolUse; whether the runner's calls, as an
    agent-team teammate's, carry the lead's session id and an `agent_id`; and whether the CLI
    accepts `--session-id` for a headless child.
- **What it cannot see**, which stays declared (Threat model):
  - a lead-only call no line shows: inside a script or a sourced file, behind an alias or a
    function whose name is not ccp's, built from encoded or fetched text, or run by another program
    that reads its arguments elsewhere (`xargs`, `make`, a Python subprocess);
  - in what the queue records as bound, a lead-only call in a form the precise parse does not
    unwrap or cannot parse safely: `eval`, `sh -c` or `bash -c` with the command in a string, a
    heredoc fed to a shell, or quoting it cannot close;
  - a Bash command that writes an answer file or a file only ccp writes;
  - a self-registration by such a hidden command (above);
  - a call the hook timed out on: a timeout lets the call through;
  - a session the hook is not loaded in: the plugin disabled, or turned off with the `/plugin`
    toggle; hooks turned off; or other settings in the user settings, managed settings, a local
    settings file or a `--settings` file at launch. Removing the hook means editing settings. A
    change to the product's committed `.claude/settings.json` is in the commit list below (Lead
    ruling L9); the others are not, and show only as unstamped lead-only records;
  - a message sent straight to the messaging socket (D1, the residual): the hook guards records,
    not messages, so the residual is seen only after the fact, as D1 says. Two guards are
    possible, and both are the operator's to turn on if the residual is ever seen: a hook rule
    refusing a subagent's Bash call that names `CLAUDE_CODE_MESSAGING_*`, with the same matching
    and its limits; and, for the director's teammate types, stripping both messaging variables
    from the call, if the harness lets a hook rewrite tool input, which task 8 tests.
- **The board's audit:**
  - It flags a lead-only record that is unstamped, or stamped from a session other than the
    registered lead's or from a subagent. Unstamped means the hook did not see the call, not that
    the call was a bypass: a record the operator makes from a terminal is unstamped too. A forged
    stamp passes, so the flag catches a naive bypass, not a deliberate one (Threat model).
  - It lists every registration of each seat, with its time.
  - It compares the gate files with the ledger, and flags a gate whose file disagrees with its
    `gate` events.
  - It lists every commit that changed the `director` block, `spec_paths`, `adr.dir`, or an
    existing ADR's `status`, `deciders`, `amends`, `supersedes` or `review_points`; that added a
    `retired` entry to the `decisions` of, or set `superseded_by` on, an ADR whose `deciders` is not
    `director (delegated)`; that added an ADR whose `status` is not `proposed`; or that changed the
    product's `.claude/settings.json` (Lead ruling L9).

**SPEC changes.**

§28.3, item 2, "Now". CURRENT:

> 2. **Now.** The live team; each runner, its scope and review point; the tasks in flight with their phase and how long they have been there; open runs; waits, gates and questions; architect state; the allowance.

PROPOSED:

> 2. **Now.** The live team; each runner, its scope and review point; the tasks in flight with their phase and how long they have been there; open runs; waits, gates and questions, a wait or question held by the director (`director`, §2.7) among them; the decisions the director gave within its delegation, each marked with its grant (§3.7); architect state; the allowance.

§28.3, item 3, "Plane health", a sentence at the end. CURRENT: none. PROPOSED:

> In a product with a director: every commit that changed the `director` block, `spec_paths`, `adr.dir`, or an existing ADR's `status`, `deciders`, `amends`, `supersedes` or `review_points`, that retired a decision of or set `superseded_by` on an ADR whose `deciders` is not `director (delegated)`, that added an ADR whose `status` is not `proposed`, or that changed the product's `.claude/settings.json`; each lead-only record that is unstamped, or stamped from a session other than the registered lead's or from a subagent (§9.1); each registration of the lead's and the director's sessions, with its time; and each gate whose file disagrees with its `gate` events in the ledger.

[OQ9 (a+), answered.] The spike showed that the hook input carries both ids (Spike report, 4). How
the stamp travels from the hook to the record, and how the seats' sessions are registered (OQ11
(a), answered), are fixed with task 8, which drafts their SPEC text for the operator's signature:
the hook's row in §9.1, the lead-only records and ccp-only files it refuses, the registrations, the
stamp's fields in §23.2, the step `ccp init --director` prints (§4.5), and the registered-address
clause of §2.7 and §17.9.

**The rotation hand-off.** L13 refuses a model's write of `work.json`, which §10.2 and the runner
definition tell a runner being rotated to write, though no command writes it for the runner and
the runner definition also says it never edits `work.json` by hand. The hand-off goes to
`QUEUE_ROOT/progress/<task_id>/handoff.md`, the workers' area, instead. Task 8 makes this change,
with the runner definition's tools line and §23.7's first sentence and new rows below, under its
brief sign-off; it also ends a contradiction that predates this ADR, in every product.

§10.2, item 4, "Rotate". CURRENT:

> The runner finishes the current phase, writes `work.json` and asks the lead to rotate it, as it also may sooner when its context gets heavy.

PROPOSED:

> The runner finishes the current phase, writes a hand-off for any task it holds to `QUEUE_ROOT/progress/<task_id>/handoff.md` (`work.json` is written only through ccp, §23.7), and asks the lead to rotate it, as it also may sooner when its context gets heavy. The fresh runner reads the hand-off when it resumes the task, and then removes it.

The runner definition (`plugin/agents/delivery-runner.md`), "Your tools are `ccp`". CURRENT:

> Each command does the step **and** records it (events, the run, the queue files), so you never edit `work.json`, `tasks/<id>.json`, `progress/` or the event log by hand, never write a worker prompt yourself, and never copy a worker's report into the health log.

PROPOSED:

> Each command does the step **and** records it (events, the run, the queue files), so you never edit `work.json`, `tasks/<id>.json`, a task's phase file `progress/<task_id>.json` or the event log by hand, never write a worker prompt yourself, and never copy a worker's report into the health log. Your drafts and your rotation hand-off under `progress/<task_id>/` are yours to write.

Its "Your rotation is due". CURRENT:

> Finish the current phase, write `work.json`, and ask the lead to rotate you, as you may sooner when your context feels heavy.

PROPOSED:

> Finish the current phase, write a hand-off for any task you hold to `$QUEUE_ROOT/progress/<task_id>/handoff.md`, and ask the lead to rotate you, as you may sooner when your context feels heavy.

Its loop, step 1, "Resume first". CURRENT:

> If a task is mid-flight, pick it up at its recorded `phase`, after reading its `progress/<task_id>/*-report.md` files: a report may have arrived after the last runner stopped.

PROPOSED:

> If a task is mid-flight, pick it up at its recorded `phase`, after reading its `progress/<task_id>/handoff.md`, if there is one (remove it once you have read it), and its `progress/<task_id>/*-report.md` files: a report may have arrived after the last runner stopped.

§23.7, its first sentence. CURRENT:

> `ccp` writes the queue files, called by the runner and, for its own report, by each worker.

PROPOSED:

> `ccp` writes the queue files, called by the runner and, for its own report, by each worker. A seat writes with Write only these: the lead's answer files (`questions/*.answer.json`), which `process` records; and, under `progress/<task_id>/`, each worker's report, which `ccp report` records, and the runner's and the verifier's drafts, the rotation hand-off and the draft verdict among them. In a product with a director, the hook refuses a model's Write or Edit of every other queue file (§9.1).

§23.7, the table of queue-file writers, three rows after `progress/<id>/<phase>-report.md`'s,
shown under the table's header. CURRENT: none. PROPOSED:

> | File | Writer |
> |---|---|
> | `progress/<task_id>/handoff.md`, the rotation hand-off (§10.2) | the runner being rotated, with Write; the fresh runner reads it and removes it |
> | `progress/<task_id>/verdict.json`, the verifier's draft verdict | the verifier, with Write, before `ccp verify record` reads it into `verification/<id>.json` |
> | `headless/<session_id>.json`, the headless launch record | `ccp`, before it launches a headless child (§24.3), with the session id it chose for it (§9.1) |

**Code (estimate).** The board's read model and page (`ccp/board*`): the blocker kind, the marks,
the commit list, the stamp flag, the registrations and the gate comparison, about 190 lines and
150 of tests. The hook (`plugin/hooks/`, `hooks.json`) and its ccp entry point, with the fast path,
both matchers, the bound list and the refusals; the stamp on the records and beside answer files
(`ccp/queue.py`, `process`); the registrations (`ccp where`); a headless child's session id,
chosen and recorded before the launch (`ccp/headless.py`, `ccp/architect.py`,
`ccp/estimator.py`); the slot's session or agent id at the runner bind
(`scripts/observability/team.py`); the step `ccp init --director` prints; the orientation's line
(`plugin/orientation.md`, `plugin/hooks/orientation.sh`); the rotation hand-off (§10.2,
`plugin/agents/delivery-runner.md`); `headless` among the queue's owned entries (`QUEUE_OWNED` in
`ccp/queue.py`, mirrored in `tests/test_plane_check.py`; §31.3), so `ccp plane check` neither
lists the launch records as unknown nor archives them: about 340 lines and 300 of tests, most of
them the matchers' cases and the pinned lists.

## Consequences

- **The operator decides less, and decides what matters.** Routine approvals stop at the director;
  the operator hears about what the director cannot resolve, and every class §3.7 keeps.
- **The lead stays the only recorder.** The director decides by message, and the lead records
  every decision as the director's, against the grant at the integration tip. The ledger can
  always say who decided and under which grant.
- **Who writes the lead's records is guarded against mistakes; most other limits are declared.**
  Where D10's hook runs, a lead-only record made through a call the hook matches is refused from
  any session but the registered lead's, and from any subagent [OQ9 (a+), answered]. Against a
  deliberately evasive agent with a shell, what remains is the audit and the operator's review
  (Threat model). ccp refuses the director's actor outside its
  notices, and refuses a task that widens the grant, moves `spec_paths` or `adr.dir`, changes an
  existing ADR's checked frontmatter, retires a decision of or supersedes an ADR whose `deciders`
  is not `director (delegated)`, or adds an ADR that is not `proposed`. The harness enforces one
  more limit: teammates launched as the director's teammate types cannot message anyone through a
  tool; which types it launches is the skill's declaration. What stays declared: a lead-only call
  the hook cannot see, a session it is not loaded in, a self-registration hidden from it, the
  director's other writes, and who sent a message: between sessions of one user ccp cannot prove a
  sender, and a teammate with Bash could in principle reach the messaging socket (D1). The skill
  keeps those. The ledger, the hook's stamps and the board show a naive bypass, as an unstamped
  record, but not a forged stamp.
- **Every delegated decision can be reversed.** A sign-off is revoked (D5), an ADR retired or
  superseded, an answer superseded. After a merge, a follow-up task does the work, and nothing
  reverts by itself.
- **A product without the block sees no change.** It needs no upgrade step, and the director is
  opt-in. Adding the block is optional, so `adopt` is one optional step: `ccp init --director`.
- **Adopting the director adds an operator step.** Once the block is at the integration tip,
  nothing lead-only records until the operator registers the lead's session (D9b, D10), and each
  lead session whose id changes, and each restarted director, needs its registration again. After
  a lead restart with a new id, respawning the runner slots (`team.sh runner spawn`, a lead-only
  command) waits for the operator to register the lead again.
- **More round trips for what reaches the operator:** runner, lead, director, then operator. The
  kept classes skip the director's decision, but not its notice [OQ2 (a), answered].
- **Cost:** the director is one more interactive session, on the operator's model. Its research
  and prototype teammates spend from the same allowance. The plane bounds them only through the
  weekly stop (§25).
- **ADRs amended:** ADR-0006 (the operator as escalation gate) and ADR-0039 (only the lead sends a
  notice), by D2, D3 and D7.

## Spike report (2026-12-09)

The lead and the operator ran the spike that the slicing calls for, before any task was written.

**Setup.**

- The lead's session, named `ccp-lead`, in the plane's dev checkout.
- A stand-in director session, named `spike-director`, which the operator started in the same
  checkout. A PreToolUse hook on Bash, passed with `--settings`, stamped each call's hook input. A
  custom agent type, `spike-research`, passed with `--agents`, declared the tools Read, Grep, Glob
  and Bash, and no messaging tool.
- A scratch product and queue, the only place the lead recorded anything.

**Results.**

1. **Delivery.**
   - The director's cross-session message reached the lead at once. It was not held, and no
     delivery notice followed, although the two sessions ran in different permission modes: the
     director's in a prompting mode, the lead's in auto. The director reported no notice.
   - The harness labelled it with the sender's session name (`from-name`), its local socket
     address, and its permission mode (`from-mode`).
   - The lead recorded a brief sign-off on it in the scratch queue, `--by director`, and nothing
     refused it.
2. **A subagent's send.** A general-purpose subagent of the director loaded `SendMessage` and sent
   to the lead. The message arrived under the director's session name and socket address, as
   predicted. The harness, however, wraps it in an inner `agent-message` marker carrying the
   subagent's agent id. A top-level message from the director carries no such marker.
3. **The restricted type.** The `spike-research` agent could not send. Its tools at run time were
   Read, Bash and the handback tool: no messaging tool. It tried no workaround.
   - **Residual, untested:** every Bash child, a teammate's included, inherits the session's
     messaging socket address and token in its environment (`CLAUDE_CODE_MESSAGING_SOCKET`,
     `CLAUDE_CODE_MESSAGING_TOKEN`). A teammate with Bash could therefore in principle reach the
     socket directly. What such a message would look like at the lead was not tested.
4. **Hook stamps.** The PreToolUse hook's input carried the harness session id on every call. On a
   subagent's call it also carried that subagent's `agent_id` and `agent_type`; on the director's
   own calls both were null. The model cannot change hook input.
   - The environment's `CLAUDE_CODE_SESSION_ID` equalled the session id, and subagents inherit it.
     Any command can set it, so it is advisory only.
   - Two sessions in the same checkout have different session ids.

**What it settles.** Of the spike's five questions (Suggested slicing): the lead can act and record
on the director's message (1), while a held or expired message was not observed and stays open,
with the director's protocol for it in D1; a subagent's message arrives under the session's name,
but marked (2); a type without messaging tools cannot send through a tool, with the socket
residual open (3); a hook gets both ids from input the model cannot change, and how the stamp
reaches ccp's record is D10's task to fix (4); an id from the environment is advisory (4). The
operator answered OQ8 and OQ9 from it the same day.

## Open questions for the operator

The operator answered OQ1–OQ7 and OQ10 on 2026-12-08, and OQ8, OQ9 and OQ11 on 2026-12-09, OQ8
and OQ9 from the spike's report, each with the recommended option (OQ9's added after the spike,
and OQ11 with OQ9's answer). The SPEC text follows those answers; the passages are marked "[OQn
(x), answered]". Every question is answered. The operator accepted this ADR and the lead
rulings L1–L18 on 2026-12-10.

1. **The scope's shape.** (a) Per-authority switches only (`sign_off`, `adrs`, `spec_answers`,
   `gates`). (b) The switches plus `review_points`, which limits sign-offs and ADR acceptances to
   named points. (c) A per-task opt-in key in the task file. **Recommended: (b).** A delegation is
   usually scoped to a design stage, and a review point is one. (c) would put the grant in a file
   the lead writes.

   **Answered (operator, 2026-12-08):** "(b) Switches + points (Recommended)"
2. **The classes the operator keeps.** Two parts:
   - **Route: through the director or straight to the operator?** (a) Straight: `ask-operator` or
     `needs_operator` at once, and the director sees the notice it dispatches. (b) Through: the
     director confirms it cannot decide, then the lead escalates. **Recommended: (a).** It departs
     from the ruling's wording, "Blockers go to the director first", for these classes only. The
     director could not decide them anyway, and (b) adds a round trip to the most urgent items.
     (b) follows the wording exactly.
   - **Confirm the list:** money; legal and compliance; contradicting a recorded operator
     decision, as D3 defines it; credentials, SSO, reauth and the operator's hands; production and
     irreversible operations without a backup; the delegation and carve-outs. Four go beyond
     §17.9's list: legal, which is §3.2 gate 5; money, since §17.9 delegates spend within the
     allowance rules to the lead, which keeps it, and the director gets none; the delegation
     itself, since §17.9 has no delegate to guard; and carve-outs, which §17.9 leaves to the lead's
     judgement and the ruling makes the operator's own. **Recommended: confirm as listed.**

   **Answered (operator, 2026-12-08):** "(a) Straight, list as is (Recommended)"
3. **How the operator records a carve-out "themselves".** (a) In the lead's session, in their own
   words, recorded by the lead with `--by operator`, which is how every operator decision is
   recorded today. (b) Only by the operator running the command (`! ccp …`). (c) Either. **Recommended:
   (c).** Both are first-hand; what the ruling excludes is a relay.

   **Answered (operator, 2026-12-08):** "(c) Either (Recommended)"
4. **Reversing a delegated ADR acceptance.** (a) The existing moves: retire or supersede, with
   follow-up tasks for built decisions. (b) A new move, accepted → proposed, allowed only for a
   delegated acceptance with no decision built. **Recommended: (a)** for the first slice. It needs
   no lifecycle change, and (b) can follow if reversals turn out to be common.

   **Answered (operator, 2026-12-08):** "(a) Existing moves (Recommended)"
5. **Notices while the director is not running.** (a) The lead dispatches only while the director's
   session is not running, by the lead's judgement. (b) The lead dispatches any notice pending
   longer than a fixed time. (c) Only the director, so notices wait. **Recommended: (a).** It
   departs from the ruling's wording, "The director dispatches the notices ccp fires", while the
   director is down. Under (c), a notice meant for the operator would wait unseen until the
   operator starts the director. (b) adds a clock and a race. (c) follows the wording exactly.

   **Answered (operator, 2026-12-08):** "(a) Lead covers (Recommended)"
6. **May the director revise its own delegated records?** (a) Yes, within its delegation: they are
   the director's, not the operator's. (b) No: once recorded, they bind it as the operator's do.
   **Recommended: (a)**, which D3 assumes. (b) would make every delegated decision as hard to undo
   as the operator's.

   **Answered (operator, 2026-12-08):** "(a) Yes, within grant (Recommended)"
7. **The plane's own development.** (a) No director for the plane's repo for now: its plane session
   stays the lead and reports to the operator. (b) A director for the plane once self-hosting
   (ADR-0031) runs tasks. **Recommended: (a)**, and revisit with self-hosting.

   **Answered (operator, 2026-12-08):** "(a) Not for now (Recommended)"

   **Replaced (operator, 2026-12-18):** the plane's repo has a director. The operator started its
   session and asked for the delegation: "We need to set up director delegation now." On the grant
   the lead proposed, they answered: "Yes, go ahead with delegation PR as described."
   - **Delegated:** brief sign-offs, spec answers and gates, at every review point.
   - **Kept by the operator:** build sign-offs and ADR acceptance. The lead also takes to the
     operator every sign-off of this ADR's remaining tasks, because they define the director's own
     powers.
   - **Records:** this repo takes no commit in its main checkout (`CLAUDE.md`), so the director's
     records under `docs/director/` land by a worktree and a PR, like any other change.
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

   Neither (a) nor (b) proves who decided. Under (a), teammates launched as D1's types cannot send;
   which types the director launches is the skill's declaration, and any other agent its session
   runs could send. Under
   (b), a commit's author is whatever the shared checkout's git identity says, and the
   subdirectory rule is a declaration. Both are declarations made visible by the audit (OQ9).
   **Recommended: (a) if the spike passes, else (b).** (a) needs nothing new and keeps the one
   real limit, the teammate types' tools list, in play. (b) is the fallback when messages cannot be
   acted on: it works without a live message, and a commit is a durable record, but it is no
   stronger on identity. (c) undoes the point of delegating. Under (b), D1's sender rule becomes
   "the lead records only a decision file committed under the decisions subdirectory", and D4 and
   D6b read the words from the file.

   After the spike (Spike report, 1–3), (a) was put to the operator as "strict": the lead acts
   only on a message from `<project_id>-director` that carries no subagent marker, and anything
   else is a relay; the teammate types are limited as planned; and the socket residual is stated
   (D1) and covered by OQ9's audit, after the fact.

   **Answered (operator, 2026-12-09):** "(a) Messages, strict (Recommended)"
9. **An audit of the lead's records (D10).** ccp cannot tell which session wrote a `design-seat`
   record, or who committed a change to the `director` block.
   - (a) A hook stamps each session's id from the harness's hook input. The precedent is the
     `SubagentStart` binding of a run (§9.1, §11.1). ccp records that stamped id on every lead record and on
     `ccp where`'s lead session. The board flags a lead record written from another session, and
     lists every commit that changed the `director` block, `spec_paths`, `adr.dir`, or an existing
     ADR's frontmatter keys the checks read; that retired a decision of, or set `superseded_by` on,
     an operator-accepted ADR; or that added an ADR whose `status` is not `proposed`. An id read
     from the environment is advisory only and never decides the flag.
   - (b) No session stamp: the skill, the ledger, and the commit list on the board.
   - (a+) *Added after the spike (Spike report, 4).* A hook stamps every ccp record with the
     harness session id and agent id from its hook input, and refuses a lead-only record from a
     session other than the registered lead's, or from any subagent. That is enforcement, not a
     declaration: bypassing it means editing settings, which the commit list shows. The board
     keeps (a)'s commit list and flags a lead-only record the hook did not stamp. How the lead's
     session is registered is OQ11.

     *Corrected after the answer (2026-12-09): "bypassing it means editing settings" overstated
     it; a call the hook does not match (a script, `bash -c`, an alias) bypasses it with no
     settings edit. See the Threat model.*

   **Recommended: (a)**, if the spike shows a hook can stamp the id where ccp reads it. Otherwise
   (b), with those commits listed on the board. After the spike, **(a+)**: the hook input carries
   both ids where the model cannot change them, so a hook can refuse what (a) would only flag.

   **Answered (operator, 2026-12-09):** "(a+) Hook refuses (Recommended)"
10. **May a delegated SPEC sign-off rest on a director-accepted ADR?**
    - (a) No. It needs an ADR the operator accepted, whose decision calls for the change.
    - (b) Yes, if the ADR records the operator's approval of the brief it carries out.

    Under (a), §31.1 also says an acceptance by delegation is not an acceptance for SPEC text (D6b).

    **Recommended: (a), and revisit after use.** It is the lead's ruling for the first slice (Lead
    ruling L6): ccp can check that an ADR is operator-accepted, but not that the operator approved
    a brief.

    **Answered (operator, 2026-12-08):** "(a) No, yours only (Recommended)"
11. **How the lead's and the director's sessions are registered (D10).** *Added on 2026-12-09,
    with OQ9's answer.* The hook refuses a lead-only record from any session but the
    registered lead's, and the lead treats a message under the director's name from any address
    but the registered director's as a relay (D1, Lead ruling L18). Both seats run in the same
    checkout with the same tools.
    - (a) The operator registers each seat, by running the command themselves in that seat's
      session: `! ccp where --register-lead` in the lead's, which reads the session id from the
      session's environment, and `! ccp where --register-director` in the director's, which reads
      the session id and the messaging socket address. The hook refuses both commands on any
      model's tool call it matches, the lead's included. There is one slot per seat, and the
      latest registration wins (Lead ruling L12). The hook parses the registered lead's session
      precisely and matches the registered director's loosely, whatever else names it (Lead ruling
      L16). A lead session whose id changes is registered again, and so is a restarted director;
      the orientation tells the operator while this session is not the registered lead.
    - (b) The first session to run `team.sh` or `ccp where --register` registers as the lead, and
      the first to run `ccp where --register --director` as the director.
    - (c) The SessionStart hook registers a session the operator started with a seat flag or
      environment variable (for example `CCP_SEAT=lead` or `CCP_SEAT=director`).

    **Recommended: (a)**, as the option that needs a deliberate evasion, not a race or a flag. Under
    (b), whichever session runs first takes the slot, by accident as easily as by design, the
    director included, and a restarted lead finds it taken. Under (c), a flag can be set on the
    wrong session by mistake, and any session with Bash can launch another with it (a headless
    `claude -p`). Under (a), a session registers itself only by hiding the command from the hook,
    in a script for one, which is a deliberate evasion (Threat model). Even then it de-registers
    the real lead: the lead's next lead-only record is refused, the refusal names the current
    registration and its time, and the board lists every registration with its time. (a) costs the
    operator one command per seat session, and it is first-hand in OQ3's sense: the operator
    running the command. The values it reads from the environment are advisory in general (Spike
    report, 4), but here the operator runs it. Untested, and tests in task 8: whether a `!`
    command passes through PreToolUse (if it does, the hook cannot tell it from the model's own
    call and refuses it, and the operator runs the command from a terminal instead, naming the
    session id, and for the director the socket address too); whether `CLAUDE_CODE_SESSION_ID`
    and the messaging variables are set in a `!` shell; whether `/clear` gives a new session id;
    and whether a resumed session keeps its id.

    **Answered (operator, 2026-12-09):** "(a) I register both (Recommended)"

## Suggested slicing

**Before any task: the spike** (OQ8, OQ9), run on 2026-12-09. It is an experiment that the lead
and the operator run, not a runner task, in a scratch product. It answers five questions:

- Can the lead record a sign-off on a cross-session message from a second session, in the lead's
  usual permission mode, and is a held or expired message seen as such?
- Does a message sent by a subagent of that second session arrive under the session's address?
- Does a teammate whose `tools:` list omits `SendMessage` and every cross-session tool fail to send
  any message?
- Can a hook stamp the session id from its hook input where ccp can read it?
- Is an environment-read id advisory only?

Its report is the Spike report section; the operator answered OQ8 and OQ9 from it. The operator
accepted this ADR on 2026-12-10; the tasks below are written from it.

**Review point 1, the seat and its core (4 tasks):**

1. **The seat, the block, relays and the teammates' agent types** (D1, D3, D8): the `director`
   block and its loader, with every scope input read at the integration tip; the `director` actor
   and its refusal; the session names in `ccp where` and the orientation; the research and
   prototype definitions with no messaging tools, and a test that holds them; the laundering and
   relay text, with OQ8's sender rule; and §2.1, §2.2, §2.3, §2.7, §3.1, §3.3, §3.7, §8.1, §9.3,
   §17.9 (Harness limits, Relays) and §23.2 (actors). §2.7 and §17.9 land without the
   registered-address clause, which task 8 adds with the registration, so the SPEC never names a
   command before it exists. `sign_off: brief`.
2. **Delegated sign-off and its reversal** (D4, D5): `--by director` and its one spelling; the
   scope checks at record, claim and close, with the operator-accepted ADR check by `paths`, diff
   and `spec_beyond_intent`; every close refusal in §3.5: a PR that changes the `director` block,
   `spec_paths` or `adr.dir` without an operator-signed brief, that changes an existing ADR's
   `status`, `deciders`, `amends`, `supersedes` or `review_points`, that adds an ADR whose `status`
   is not `proposed`, that retires a decision of or sets `superseded_by` on an operator-accepted
   ADR, and a diff touching `spec_paths` on delegated authority alone; `--revoke` with
   `--follow-up`; and §3.5. Depends on 1. `sign_off: brief`.
3. **The escalation path with delegated answers and gates** (D2, D6a):
   `gate ask-director`, `gate decide --by director` with the `director.gates` switch and the class
   refusal, `gate status`, `needs_director` with `question_for_director`, `escalated_to` and
   `forwarded_to_director` with the status fold, `director_via_maintainer` with the
   `director.spec_answers` switch, `resolved_by_director`, `waiting_on=director`, and §17.1, §17.2,
   §17.3, §17.5, §17.6, §17.8, the rest of §17.9, §17.10's route sentence and §23.2 (reasons).
   Depends on 1. `sign_off: brief`.
4. **Notices** (D7): `--via director` and its actor checks, and §3.6 and §17.10's sender clauses.
   Depends on 1 and 3. `sign_off: brief`.

Tasks 2 and 3 can run in parallel after 1. Task 4 waits for 3 because both edit §17.10, 3 its
route sentence and 4 its sender clauses; two open PRs on one paragraph would conflict at merge.

**Review point 2, ADR acceptance, packaging, the hook and the board:**

5. **Delegated ADR acceptance** (D6b): `adr status --by director` (only proposed → accepted), its
   scope and link checks, the `supersede` and `decide … retired` refusals, and §6.6, §31.1 and
   §31.2. Depends on 1. `sign_off: brief`.
6. **The director's skill and the lead's side** (D9a), the registration step among it. Depends on
   1, 2, 3, 4, 5 and 8.
7. **`ccp init --director` and its templates** (D9b); §4.5. Depends on 1. `sign_off: brief`.
8. **The hook and the registrations** (D10) [OQ9 (a+), answered; OQ11 (a), answered]: the
   PreToolUse hook on Bash, Write and Edit, with its fast path and its exit 2 on error; its loose
   and precise matching, with the precise parse's shell-aware split and its unwrapping; the bound
   list, read only from the queue, with a bound run precise only for its (`session_id`, `agent_id`)
   pair and the registered director's session always loose; the session ids ccp does not record
   today: a headless child's, chosen and recorded before the launch (`ccp/headless.py`,
   `ccp/architect.py`, `ccp/estimator.py`) if the CLI accepts `--session-id`, and a runner slot's
   session or agent id, recorded at the runner bind as the teammate test decides; the refusal of a
   lead-only record from another session or a subagent, and of a model's write of a ccp-only file,
   the headless launch record among them; the stamp on the records and beside answer files; the
   read at the integration tip; the lead's and the director's registrations, with the step `ccp
   init --director` prints and the orientation's line; a test pinning the lead-only list to the
   code, and one pinning the ccp-only files to §23.7, with the verify prompt naming its draft
   path, `QUEUE_ROOT/progress/<task_id>/verdict.json`; the rotation hand-off in
   `QUEUE_ROOT/progress/<task_id>/handoff.md`, removed once read, and the runner definition's tools
   line naming the phase file, not `progress/` (D10); `headless` added to the queue's owned entries
   (`QUEUE_OWNED` in `ccp/queue.py`, mirrored in `tests/test_plane_check.py`; §31.3), so `ccp
   plane check` neither reports it unknown nor archives the live launch records; D10's untested
   points as tests (`/clear`, resume, the `!` shell's environment, `!` and PreToolUse, the runner's
   session id and `agent_id`, `--session-id`, and whether a hook may rewrite tool input), the
   teammate test run before the runner bind is changed; and the SPEC text: §9.1, §23.2, §4.5's
   step, the registered-address clause of §2.7 and §17.9, §10.2's rotation step, and §23.7's
   first sentence and its rows for the hand-off, the verifier's draft and the headless launch
   record. Depends on 1, 2, 3, 5 and 7. `sign_off: brief`.
9. **The board** (D10): the board's `director` blocker, defined in D10 alone, the delegated
   marks, the commit list, the flag on an unstamped lead-only record, the registrations and the
   comparison of the gate files with the ledger; §28.3. Depends on 8. `sign_off: brief`.

**Checked against `requires` under `adr.strict`,** task by task. A task passes when every
prerequisite of each decision it cites is cited by the task itself or by a task in its
`depends_on` closure (§21.1):

- 1 cites D1, D3, D8. D3 needs D1 and D8 needs D3, both in the task.
- 2 cites D4, D5. D4 needs D3 (task 1); D5 needs D4 (in the task).
- 3 cites D2, D6a. D2 needs D1 (task 1); D6a needs D2 (in the task) and D3 (task 1).
- 4 cites D7. D7 needs D1 (task 1).
- 5 cites D6b. D6b needs D3 (task 1).
- 6 cites D9a. D9a needs D1, D2, D3, D4, D6a, D6b, D7, D8 and D10: tasks 1, 3, 1, 2, 3, 5, 4, 1
  and 8.
- 7 cites D9b. D9b needs D1 and D3 (task 1).
- 8 cites D10. D10 needs D1, D2, D4, D5, D6a, D6b and D9b: tasks 1, 3, 2, 2, 3, 5 and 7.
- 9 cites D10, as 8 does; its `depends_on` closure holds 8's, so the same tasks.

## Notes

- The director's notices, its sign-off words and its answers carry no product content in
  telemetry. Ledger events keep the words, as they do for the operator's today, and the
  observability rules do not change.
- The product's design for this feature also covered session restarts and the lead's prefer
  requests (`ccp tasks prefer`) on the director's behalf. Both work with today's commands and are
  skill text (D9a).
