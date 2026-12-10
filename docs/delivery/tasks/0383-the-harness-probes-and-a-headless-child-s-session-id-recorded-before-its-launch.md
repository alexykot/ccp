---
task_id: 0383-the-harness-probes-and-a-headless-child-s-session-id-recorded-before-its-launch
title: The harness questions ADR-0047's hook rests on are probed (headless by a plane script, the interactive ones as an operator checklist), and ccp chooses and records a headless child's session id before it launches it, with headless/ kept by the plane check and its §23.7 row signed
status: done
kind: feature
depends_on: []
spec_refs: ["S23", "S24", "S31"]
adr_refs: ["0047 Spike report"]
review_refs: ["sh-20261210T110724Z-217b#F09"]
review_point: R45
paths: ["ccp/headless.py", "ccp/architect.py", "ccp/estimator.py", "ccp/queue.py", "contracts/headless_launch.schema.json", "docs/spec/04-observability.md", "scripts/harness-probes.py", "scripts/CLAUDE.md", "docs/design/harness-probes.md", "tests/__init__.py", "tests/test_headless.py", "tests/test_plane_check.py", "tests/test_harness_probes.py", "tests/test_estimator.py", "tests/test_models_block.py", "tests/test_architect.py", "tests/architect_fixture.py"]
clashes_with: ["0191-the-grace-release-ends", "0382-the-rotation-hand-off-and-the-draft-verdict-go-to-the-task-s-progress-area-never-to-work-json"]
sign_off: brief
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0383-the-harness-probes-and-a-headless-child-s-session-id-recorded-before-its-launch

## Intent

What the harness does at the points ADR-0047's hook depends on is measured and written down before the hook is
designed in detail: what a headless run can show is probed by a plane-development script, and what needs an
interactive session is a checklist the operator runs. Every headless child ccp launches runs under a session id ccp
chose and recorded in the queue before the launch, so a later hook can tell ccp's own children from other sessions;
the plane check keeps those records as the plane's own.

## Context (not checked)

Preparatory task P5 of ADR-0047, and finding F09 of the shape `sh-20261210T110724Z-217b`
(`docs/delivery/reviews/sh-20261210T110724Z-217b.md`). Its results feed ADR tasks 8a and 8b, which are written after
R45 on what it finds. It cites the ADR by a section anchor, so the ADR's shape applies and no decision's `requires`
closure is pulled in. Read only these parts of `docs/adr/0047-the-director-seat.md`: the Spike report; D10's bullets
on the hook's input and the bound list, and its paragraph naming the untested points; the Suggested slicing's item 8;
and Lead rulings L13 and L17.

The spike (2026-12-09) showed the PreToolUse hook input carries `session_id`, and `agent_id` and `agent_type` on a
subagent's call. D10 leaves untested: `/clear`, resume, the `!` shell's environment, whether a `!` command fires
PreToolUse, a runner teammate's `session_id` and `agent_id`, `--session-id` for headless children, and whether a hook
may rewrite tool input. `claude --help` (CLI 2.1.341) lists `--session-id <uuid>` ("Use a specific session ID for
the conversation (must be a valid UUID)").

Measured at `f2afab62`: the headless children are the architect's (`ccp/architect.py`, `headless.claude_argv
("CCP_ARCHITECT_CLAUDE_BIN", …)`) and the estimator's (`ccp/estimator.py`'s `argv_for`, with
`--no-session-persistence`); neither passes a session id, and nothing records one. `tests/test_plane_check.py`
restates `queue.QUEUE_OWNED` as the literal `OWNED` (29 names).

**Ruled.**
- **The launch record.** `ccp/headless.py`: `record_launch(q, *, seat, project_id, ref) -> str` chooses
  `str(uuid.uuid4())`, writes `QUEUE_ROOT/headless/<session_id>.json` (`session_id`, `seat`, `project_id`,
  `launched_at`, `ref`: ids and a time only), checked against `contracts/headless_launch.schema.json` (new) through
  `ccp/schema.py`, and returns the id. `claude_argv` takes a required keyword `session_id` and passes
  `--session-id <id>` after the prompt. The architect records its launch (`seat` `architect-<mode>`, `ref` the review
  id) and the estimator its call (`seat` `estimator`, `ref` the run id) before argv is built, so the record exists
  before the child starts. A failed write refuses the launch as a failed prompt audit does. The records are kept;
  pruning them is task 8a's to decide with the hook's read.
- **The plane check.** `QUEUE_OWNED` gains `"headless"` (§23.7: the headless launch records). In
  `tests/test_plane_check.py`, `OWNED` goes and `Listing.test_every_leftover_is_named_and_no_plane_entry_is` iterates
  `queue.QUEUE_OWNED`; a new `Archive.test_the_plane_s_own_entries_stay_where_they_are` iterates it under
  `--archive`. The behavioural checks that an unknown entry is reported and archived stay as they are.
- **The probe script.** `scripts/harness-probes.py`, a plane-development program (E7: it holds its own program, and
  reads and writes no queue). Each probe runs `claude -p` in a fresh temporary directory: `env -u` of
  `headless.STRIP_KEYS`'s three keys; the binary from `CCP_PROBE_CLAUDE_BIN` (else `claude`); `--settings` with a
  PreToolUse hook on Bash that appends to a log in that directory only the input keys `session_id`, `agent_id`,
  `agent_type`, `hook_event_name` and `tool_name`; `--model` (its `--model` option, default `haiku`);
  `--max-budget-usd 0.25`; `--output-format json`; `--allowedTools Bash`. The probes:
  - `session-id`: with `--session-id <uuid>`, the hook input's and the result's `session_id` equal it;
  - `session-id-unpersisted`: the same with `--no-session-persistence`, as the estimator launches;
  - `resume`: a second call with `--resume <uuid>` of the first: the hook input's `session_id`, the same or new;
  - `rewrite`: the hook answers `hookSpecificOutput.updatedInput` with a command that writes a second marker file;
    which marker exists says whether the rewrite took;
  - `bash-env`: the names, never the values, of the `CLAUDE_CODE_*` variables a Bash child sees.
  `--list` prints the probe names, one a line, and launches nothing. A run prints `claude --version` and one JSON
  object a probe (`probe`, `ok`, `observed`) on stdout. `tests/__init__.py` fences `CCP_PROBE_CLAUDE_BIN` to a
  nonexistent path, as it does the seats' binaries.
- **The results.** The implementer runs the script once and records, in `docs/design/harness-probes.md` (new,
  non-normative), the CLI version, the date and a table `| probe | question | how | result |` with a row for each
  probe above and for each interactive one: `clear` (does `/clear` change the hook input's `session_id`),
  `interactive-resume` (`claude --resume` and `/resume`), `bang-env` (the `CLAUDE_CODE_*` names a `!` command sees),
  `bang-pretooluse` (does a `!` command fire PreToolUse), `teammate-ids` (a runner teammate's `session_id` and
  `agent_id` in its hook input, and whether they hold across its turns). Each interactive row gives its steps for the
  operator and reads `open` until the operator runs it. A headless result that contradicts this task's launch record
  (the hook sees another id than `--session-id` passed) is a spec question to the lead before the PR is opened. If
  the script cannot run for want of a login, the implementer asks the lead, who runs it.
- Tests (fenced, no real `claude`): `tests/test_headless.py`'s `TheLaunchRecord`, with a stub binary named by the
  seats' override variables; `tests/test_harness_probes.py` with a stub named by `CCP_PROBE_CLAUDE_BIN`.

**How this fits with 0191** (on hold; its `paths` hold all of `tests/` and the SPEC): it ends ADR-0043's grace
release and touches neither the headless launches nor §23.7; recorded as a clash, so the two run one at a time.
**With 0382:** both add rows to §23.7's table; recorded as a clash. Whichever lands second places its rows so that
the table reads hand-off, draft verdict, headless launch record, after the `progress/<id>/<phase>-report.md` row. The
row names §9.1 for the session id's use, which task 8b's §9.1 text (the hook's) supplies.

## Scope

- **In:** the files in `paths`, the passage below among them.
- **For the operator to sign** (ADR-0047, D10's §23.7 rows), in the SPEC:

  CURRENT (`docs/spec/04-observability.md` at `f2afab62`), §23.7, the table of queue-file writers: none; a row after the rows for `progress/` (D10's row for the headless launch record; the table's header is unchanged).

  PROPOSED:
  > | `headless/<session_id>.json`, the headless launch record | `ccp`, before it launches a headless child (§24.3), with the session id it chose for it (§9.1) |

  The rest of §23.7 is unchanged.
- **Out:** the hook and its bound list (tasks 8a, 8b); a runner slot's session or agent id at the runner bind (8a,
  after the `teammate-ids` probe); the interactive probes' results (the operator's); pruning the launch records;
  §23.7's other rows and sentences (0382, 8b).

## dod_checks

- id: `spec-01`
  story: As the operator, §23.7 says what I signed: ccp records a headless child's session id before the launch.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0383`.
  expect: exit 0, the PROPOSED passage found.
  dry run (`f2afab62`, with this brief): exit 1, the PROPOSED passage not found.
- id: `code-01`
  story: As the author of the hook (task 8a), every headless child ccp launches runs under a session id ccp recorded in the queue before it started.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_headless.TheLaunchRecord.test_the_record_exists_before_the_child_starts tests.test_headless.TheLaunchRecord.test_the_architect_s_child_runs_under_the_recorded_id tests.test_headless.TheLaunchRecord.test_the_estimator_s_child_runs_under_the_recorded_id tests.test_headless.TheLaunchRecord.test_the_record_matches_its_contract tests.test_headless tests.test_architect tests.test_estimator tests.test_models_block`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 4 errors: `TheLaunchRecord` does not exist (the named modules pass).
- id: `code-02`
  story: As the operator, `ccp plane check` neither lists the launch records as unknown nor archives them, and its test reads the plane's names from ccp.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -n '^OWNED = ' -- tests/test_plane_check.py`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_plane_check.Archive.test_the_plane_s_own_entries_stay_where_they_are tests.test_plane_check`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 1 line; step 2 exit 1, 1 error: the test does not exist (the module passes).
- id: `doc-01`
  story: As the author of tasks 8a and 8b, each harness question D10 left open has a recorded headless result or an operator step.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `python3 scripts/harness-probes.py --list`.
    2. Run `` grep -cE '^\| `(session-id|session-id-unpersisted|resume|rewrite|bash-env|clear|interactive-resume|bang-env|bang-pretooluse|teammate-ids)` \|' docs/design/harness-probes.md ``.
    3. Run `` grep -cE '^\| `(session-id|session-id-unpersisted|resume|rewrite|bash-env)` \|.*\| open \|$' docs/design/harness-probes.md ``.
    4. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_harness_probes`.
  expect: step 1 prints the five headless probe names and exits 0; step 2 prints 10; step 3 prints 0 (exit 1: every headless row has a result); step 4 exits 0.
  dry run (`f2afab62`): step 1 exit 2 (no such file); step 2 exit 2 (no such file); step 3 exit 2 (no such file); step 4 exit 1, 1 error: the module does not exist.

## Implementation notes

- **Re-measured at `0874b8ac`:** the premises hold. The headless children are still the architect's and the
  estimator's, neither passing a session id; `OWNED` in `tests/test_plane_check.py` still held 29 names
  (`QUEUE_OWNED` 30, `scripts` the one it left out). 0382 has landed its two §23.7 rows; the new row follows them.
- **The launch record:** `ccp/headless.py`'s `record_launch` and `launch_record` (the plain-value record),
  `LAUNCH_DIR` and `LAUNCH_SCHEMA`; `claude_argv` takes the required keyword `session_id`. The architect and
  `estimator.call` record before argv is built; a refused or failed record raises `RuntimeError` as a failed prompt
  audit does (the pass fails, the estimator call raises). `estimator.argv_for` takes the same required keyword. Each
  estimator attempt (a retry included) is its own launch and record. No ledger event is added: the record is the
  queue's own (narrowest reading; the architect's existing `launch` event is unchanged).
- **The plane check:** `QUEUE_OWNED` gains `headless`. `OWNED` is gone; both tests build the plane's entries from
  `queue.QUEUE_OWNED` (`own_entries`), with `scripts/` made empty, since a file there is checked against the plane's
  copy. As a test iterating `QUEUE_OWNED` cannot see an entry dropped from it, the new Archive test also writes a live
  launch record with `record_launch` and checks it stays.
- **The probes:** `scripts/harness-probes.py`; its PreToolUse hook is the script itself (`--hook <log>`, with
  `--rewrite-to` for the `rewrite` probe), so the interactive checklist reuses it. It imports `STRIP_KEYS` and
  `parse_claude_json` from `ccp.headless`. `ok` is whether the probe got its answer; for the two session-id probes, also
  whether both ids equal the one passed. Exit 1 when a probe is not ok or `claude --version` fails.
- **The run (2026-12-10, CLI 2.1.341, haiku):** all five ok; the hook and the result carry the id passed with
  `--session-id`, with and without `--no-session-persistence`, so nothing contradicts the launch record. Results in
  `docs/design/harness-probes.md`; the five interactive rows read `open`.

## Verification notes
- 2026-12-10 — verifier, PR #471 head `b61f21f` (squash `a165335`): APPROVE. Passed: spec-01, code-01, code-02, doc-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0383-the-harness-probes-and-a-headless-child-s-session-id-recorded-before-its-launch.json.

