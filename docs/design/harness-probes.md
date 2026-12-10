# Harness probes

Non-normative. What Claude Code does at the points ADR-0047's hook rests on (its Spike report, and the points D10
leaves untested), measured before the hook is designed in detail. The headless probes are a plane-development
program, `scripts/harness-probes.py`; the interactive ones need a session at a terminal and are a checklist the
operator runs. Tasks 8a and 8b are written on these results.

**Headless run:** Claude Code CLI `2.1.341`, 2026-12-10, model `haiku`, from inside an interactive Claude Code
session (a worker's Bash), so the child inherited that session's environment.

`python3 scripts/harness-probes.py [--model <m>]` runs each probe as `claude -p` in a fresh temporary directory,
without the three stripped API keys (§24.3), with `--max-budget-usd 0.25`, `--output-format json`, `--allowedTools
Bash` and, through `--settings`, a PreToolUse hook on Bash that logs only the input's `session_id`, `agent_id`,
`agent_type`, `hook_event_name` and `tool_name`. It prints `claude --version`, then one JSON object a probe:
`probe`, `ok`, `observed`. `--list` names the probes and launches nothing; `CCP_PROBE_CLAUDE_BIN` names another
binary.

| probe | question | how | result |
|---|---|---|---|
| `session-id` | Does `claude -p --session-id <uuid>` run under that id? | one call with a fresh UUID; compare the hook input's `session_id` and the result's | yes: the hook input's and the result's `session_id` both equal the UUID passed; `agent_id` is null on the session's own call |
| `session-id-unpersisted` | The same with `--no-session-persistence`, as the estimator launches | as `session-id`, with `--no-session-persistence` | yes: both equal the UUID passed |
| `resume` | Does `--resume <uuid>` keep the session id, or start a new one? | a call with `--session-id <uuid>`, then a second with `--resume <uuid>` | the same: the resumed call's hook input and result carry the first call's id (a resume does not fork unless `--fork-session` is given, which was not probed) |
| `rewrite` | May a PreToolUse hook rewrite the tool input? | the hook answers `hookSpecificOutput.updatedInput` (with `permissionDecision: allow`) with a command touching a second marker | yes: only the rewritten command's marker exists; the original command did not run |
| `bash-env` | Which `CLAUDE_CODE_*` variables does a headless child's Bash see? (names only) | the Bash command writes the names to a file the script reads | `CLAUDE_CODE_CHILD_NOTES_DIR`, `CLAUDE_CODE_CHILD_SESSION`, `CLAUDE_CODE_ENABLE_TELEMETRY`, `CLAUDE_CODE_ENHANCED_TELEMETRY_BETA`, `CLAUDE_CODE_ENTRYPOINT`, `CLAUDE_CODE_EXECPATH`, `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`, `CLAUDE_CODE_MESSAGING_SOCKET`, `CLAUDE_CODE_MESSAGING_TOKEN`, `CLAUDE_CODE_SESSION_ATTENDED`, `CLAUDE_CODE_SESSION_ID`, `CLAUDE_CODE_STARTER_READS_FOLDER_SETTINGS`; every one was also in the launching session's environment, so a child ccp launches from a session's Bash inherits that session's messaging socket and token (names only: whether the child overwrote a value was not probed) |
| `clear` | Does `/clear` change the hook input's `session_id`? | start `claude --settings <file>` with the probe's logging hook; ask for `echo one`; run `/clear`; ask for `echo two`; compare the two log lines' `session_id` | open |
| `interactive-resume` | Do `claude --resume` and `/resume` keep the session id? | with the logging hook, run `echo one` in a session and quit; start `claude --resume`, pick it, run `echo two`; in another session, `/resume` it and run `echo three`; compare the `session_id`s | open |
| `bang-env` | Which `CLAUDE_CODE_*` names does a `!` command see? | from a plain terminal (no parent session), start `claude` and type `` !env \| cut -d= -f1 \| grep '^CLAUDE_CODE_' \| sort -u ``; record the names, never the values | open |
| `bang-pretooluse` | Does a `!` command fire PreToolUse? | with the logging hook on Bash, type `!echo bang`; see whether the log gained a line | open |
| `teammate-ids` | What `session_id` and `agent_id` does a runner teammate's hook input carry, and do they hold across its turns? | in a lead session with the logging hook, spawn a runner teammate; have it run `echo one`, idle, then `echo two` on a later turn; compare its lines with the lead's | open |

**For the interactive probes,** the logging hook is the script's own: a settings file with
`{"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "python3
<checkout>/scripts/harness-probes.py --hook <log>"}]}]}}`, passed with `--settings`. Each row's `open` is replaced
with what the operator saw.
