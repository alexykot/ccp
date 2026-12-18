---
task_id: 0391-one-git-batch-reader-and-the-director-s-open-follow-ups
title: One helper reads files at a revision with git cat-file --batch for the director, the estimate and the task log, the director reads ADR files and runs git through what adr and queue already have, and E14's check holds it; director.at_rev falls back to the default ADR directory, a removed ADR is a change close refuses, and tests pin the director block's validation, close's operator-sign-off exemption, the no-tip refusal and an unparsable ADR; the director briefs and the probes note drop a restated default and plan numbers
status: pending
kind: feature
depends_on: []
adr_refs: ["0047 D3", "0047 D4"]
rule_refs: ["E14", "E4"]
review_refs: ["ar-20261210T152746Z-2473#F10", "ar-20261210T152746Z-2473#F13", "ar-20261210T152746Z-2473#F14"]
review_point: R46
paths: ["ccp/gitbatch.py", "ccp/CLAUDE.md", "ccp/director.py", "ccp/estimate.py", "ccp/tasklog.py", "ccp/adr.py", "docs/delivery/plane.json", "plugin/agents/director-prototype.md", "plugin/agents/director-research.md", "docs/design/harness-probes.md", "tests/test_gitbatch.py", "tests/test_director.py", "tests/test_director_sign_off.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-10
updated: 2026-12-18
---

# Task: 0391-one-git-batch-reader-and-the-director-s-open-follow-ups

## Intent

Reading files at a revision is one helper, so a fix to its parsing reaches every reader. The director judges a task
from the same ADR directory the rest of the plane reads, refuses a PR that deletes an ADR as it refuses one that
changes an ADR's status, and every refusal R45 built has a test that fails without it. The director's briefs name the
key, not its default, and the probes note names no draft task numbers.

## Context (not checked)

Findings F10, F13 and F14 of architect pass `ar-20261210T152746Z-2473`
(`docs/delivery/reviews/ar-20261210T152746Z-2473.md`), with R45's open director follow-ups the lead passed to this
triage (quoted in the record): 0384's verification follow-ups 1 and 2 and its review's MINOR-2, NIT-1, NIT-2 and
NIT-3; 0385's verification follow-ups 1 and 3 (with its implementer's and reviewer's on the same points).

The lead's rulings on the review of this triage (2026-12-10), verbatim:

> - 0391: add `ccp/CLAUDE.md` to `paths`, with a clause naming `gitbatch.py` as E14's batch-read helper. Mark `ccp/gitbatch.py` and `tests/test_gitbatch.py` `(new)` in Scope In.
> - Split 0391's doc-01 into two checks, one for F13 and one for F14, since it has a free slot.

Measured at `39bacf9e` (origin/main after 0387, which moved the lines cited here in `ccp/queue.py` and
`tests/test_director.py`, and #477, which moved none):
- This repo has a `director` block since `39bacf9e` (#477; `dir` is the default), so the refusals below judge its own
  tasks too.
- F10: `git grep -nF '"cat-file", "--batch"' -- ccp ':(exclude)ccp/gitbatch.py'` → 3 lines: `director._blobs`
  (`ccp/director.py:44-65`), `estimate._lines_at` (`ccp/estimate.py:192-211`, skips a tree's body) and
  `tasklog.statuses_at` (`ccp/tasklog.py:420-444`; on a non-blob header it skips the entry without consuming its
  body, `if len(head) != 3 or head[1] != b"blob": continue`, so a tree there misreads every later entry).
  `director._git` (:40) runs `git -C <root>` as `queue.git(cwd, *args)` (`ccp/queue.py:684`) does. NIT-2 (0384
  review): `director._adrs_at` (:68-85) repeats `adr`'s listing of ADR files at a revision (`ccp/adr.py:789-795`:
  `ls-tree -r --name-only`, `adr_file_re`, one file per number).
- E14 as this triage amends it: batch object reads go through one helper; its check, `ccp docs check --only E14`,
  passes now because `docs/delivery/plane.json`'s `E14` entry greps only for merge analysis.
- 0384 verification #1: `director.at_rev` takes `adr_dir = str(at.adr["dir"]) if at.adr is not None else None`
  (`ccp/director.py:127`), so a revision whose plane.json has no `adr` block reads no ADRs, where `adr.adr_dir`
  (`ccp/adr.py:417-418`) falls back to `docs/adr`.
- 0384 verification #2, review MINOR-2: three validation branches with no test that fails without them, each mutant
  run by hand on a scratch copy at `39bacf9e` against `tests.test_director.TheBlock` and
  `tests.test_plane_config_defaults`, each surviving: `director.review_points`' type check
  (`ccp/config.py:1663`, `if False:`); a non-string `grant` (:1659, `str(d["grant"]).strip()` in place of the type
  test); the schema's `then` requiring `grant` (`contracts/plane_config.schema.json:1451`, `"then": {}`).
- 0384 review NIT-1: an ADR whose frontmatter does not parse holds every key as None (`ccp/director.py:79-82`);
  no test. NIT-3: `tests/test_director.py:268` asserts a prose sentence ("Confirm your role with the operator before
  you act as either."), one of the 453 long-literal asserts that hold `e4-count` at its figure.
- 0385 verification #1: close's exemption for an operator sign-off when only delegated ADRs are cited
  (`ccp/director.py:308`, `and not operator_signed`) and `director_gaps`' refusal when a delegated sign-off is due
  and there is no tip (`ccp/lifecycle.py:993`, `if mine or cfg.director is not None: raise`) have no test: each
  mutant (`and True`; `if False:`) run by hand at `39bacf9e` survives `tests.test_director`,
  `tests.test_director_sign_off` and `tests.test_director_escalation` (65 tests).
- 0385 verification #3: `judging_changes` (`ccp/director.py:256-284`) walks only the ADRs at `new`, so an ADR at
  `old` that the PR deletes is named nowhere and close does not refuse it. SPEC §3.7 (`docs/spec/01-model.md:385-387`):
  "An existing ADR's `status`, `deciders`, `amends`, `supersedes` and `review_points` change only on the lead's
  record path, never in a task"; the triage reads a deletion as such a change, so no SPEC text changes.
- F13: `plugin/agents/director-prototype.md:12-13` and `director-research.md:12-13`: "plane.json `director.dir` (by
  default `docs/director/`)"; the default is `config.DIRECTOR_DEFAULTS["dir"]` (`ccp/config.py:332`).
- F14: `docs/design/harness-probes.md:6`: "Tasks 8a and 8b are written on these results." (ADR-0047's draft
  numbering; no task file has that id).

**Ruled.**
- `ccp/gitbatch.py` (new): `blobs(root, rev, rels) -> dict[str, bytes]`, one `git cat-file --batch` for all of
  `rels` at `rev`, each path's blob bytes; a path that is missing or not a blob is left out and its body, if any,
  consumed. `director`, `estimate._lines_at` (keeping its `MAX_FILE` cap) and `tasklog.statuses_at` call it.
  `docs/delivery/plane.json`'s `E14` entry gains `&& ! git grep -nF '"cat-file", "--batch"' -- ccp
  ':(exclude)ccp/gitbatch.py'`. `ccp/CLAUDE.md`'s layout names `gitbatch.py` beside `gitmerge.py`: the one batch
  reader of files at a revision (house rule E14).
- `director._git` goes; director calls `queue.git`. `ccp/adr.py` gets the one listing of ADR files at a revision
  (`{number: path}`), which its in-force check and `director._adrs_at` call.
- `at_rev` reads the ADR directory as `adr.adr_dir` does: plane.json's `adr.dir` at the revision, else `docs/adr`;
  `ScopeInputs.adr_dir` is then always a path.
- `judging_changes` names an ADR at `old` that is not at `new` as `ADR <n> removed`, and close refuses it as it
  refuses the other ADR key changes ("changes only on the lead's record path, never in a task").
- Tests, each failing without the line it pins: `TheBlock` loads a non-list `review_points` and a non-string `grant`
  (each a `ConfigError` naming its key) and checks the schema reports a missing `grant` once an authority is on;
  `AtTheTip` reads ADRs from `docs/adr` at a revision with no `adr` block, and maps an ADR with broken frontmatter
  to all-None keys; `tests/test_director_sign_off.py` closes a task with an operator `brief` sign-off whose
  `adr_refs` cite only delegated ADRs over a SPEC diff (not refused), refuses claim and close with exit 3 when a
  delegated sign-off is due and there is no tip, and refuses close of a PR that deletes an ADR. The prose assert
  at `tests/test_director.py:268` goes (the two session-name asserts above it stay).
- F13: both briefs name `director.dir` without its default. F14: the sentence goes.

**With 0387** (done, `db82f739`): measured above; no clash is recorded with a done task.
**With 0191** (on hold; its `paths` hold `contracts/plane_config.schema.json` and all of `tests/`): recorded as a clash.
**With 0388**: both extend an entry of `docs/delivery/plane.json`'s `architect.checks` (`E27` there, `E14` here) and
add a clause to `ccp/CLAUDE.md`'s layout, different lines; no clash.

## Scope

- **In:** the files in `paths`; `ccp/gitbatch.py` (new) and `tests/test_gitbatch.py` (new).
- **Out:** the SPEC (above); `selection.unsigned`'s grant re-check and `director_gaps`' `ConfigError` (0385's other
  follow-ups, the lead's to decide); which ADR statuses count as accepted (0385 implement #3); other `git` wrappers
  outside director.py; `ccp/config.py` and the schema themselves (only tests pin them).

## dod_checks

- id: `code-01`
  story: As a maintainer, files at a revision are read through one helper, director runs git through queue, and E14's check holds both.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF '"cat-file", "--batch"' -- ccp ':(exclude)ccp/gitbatch.py'`.
    2. Run `git grep -n 'def _git' -- ccp/director.py`.
    3. Run `git grep -nF 'cat-file' -- docs/delivery/plane.json`.
    4. Run `CCP_DEV=1 ./bin/ccp docs check --only E14; echo "exit $?"`.
    5. Run `git grep -nwF gitbatch.py -- ccp/CLAUDE.md`.
    6. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_gitbatch.Blobs.test_each_path_s_bytes_are_read_at_the_revision tests.test_gitbatch.Blobs.test_a_missing_path_or_a_tree_is_left_out_and_the_rest_still_read tests.test_estimate tests.test_tasks_next_tip`.
  expect: steps 1 and 2 print nothing (git grep's exit 1); step 3 prints 1 line, the `E14` entry; step 4 prints `exit 0`; step 5 prints at least 1 line; step 6 exits 0.
  dry run (`39bacf9e`): step 1 exit 0, 3 lines; step 2 exit 0, 1 line; step 3 exit 1, nothing; step 4 `exit 0` (the check does not hold the grep yet); step 5 exit 1, nothing; step 6 exit 1, 2 errors: the module does not exist.
- id: `code-02`
  story: As the director's lead, the ADRs are read where the plane reads them, a removed ADR is refused at close, and an unparsable one reads as no keys.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF 'Confirm your role with the operator' -- tests`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_director.AtTheTip.test_without_an_adr_block_the_adrs_are_read_from_the_default_dir tests.test_director.AtTheTip.test_an_adr_whose_frontmatter_does_not_parse_holds_every_key_as_none tests.test_director_sign_off.WhatJudgesATask.test_a_pr_that_removes_an_adr_is_refused_at_close tests.test_director tests.test_director_sign_off`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`39bacf9e`): step 1 exit 0, 1 line (`tests/test_director.py:268`); step 2 exit 1, 3 errors: the named tests do not exist.
- id: `mut-01`
  story: As a maintainer, each check of the director block fails a test when it is taken out.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_director.TheBlock --mutant 'ccp/config.py:if not _str_list(d["review_points"]):=>if False:'`.
    2. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_director.TheBlock --mutant 'ccp/config.py:d["grant"] is None or isinstance(d["grant"], str) and d["grant"].strip()=>d["grant"] is None or str(d["grant"]).strip()'`.
    3. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_director.TheBlock --mutant 'contracts/plane_config.schema.json:"then": {"required": ["grant"], "properties": {"grant": {"type": "string"}}}=>"then": {}'`.
  expect: each step prints its mutant `killed`.
  dry run (`39bacf9e`): steps not run (they hold `<your run>`); each fault applied by hand to a scratch copy at `39bacf9e` passes `tests.test_director.TheBlock` and `tests.test_plane_config_defaults` (7 tests; survives).
- id: `mut-02`
  story: As the operator, close's exemption for my sign-off and the refusal with no tip each fail a test when taken out.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_director_sign_off --mutant 'ccp/director.py:or delegated_adrs) and not operator_signed=>or delegated_adrs) and True'`.
    2. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_director_sign_off --mutant 'ccp/lifecycle.py:if mine or cfg.director is not None:=>if False:'`.
  expect: each step prints its mutant `killed`.
  dry run (`39bacf9e`): steps not run (they hold `<your run>`); each fault applied by hand to a scratch copy at `39bacf9e` passes `tests.test_director`, `tests.test_director_sign_off` and `tests.test_director_escalation` (65 tests; survives).
- id: `doc-01`
  story: As a reader of the director briefs, they name the key without its default.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nF 'docs/director/' -- plugin/agents`.
    2. Run `git grep -nF 'director.dir' -- plugin/agents/director-prototype.md plugin/agents/director-research.md`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 prints lines from both briefs.
  dry run (`39bacf9e`): step 1 exit 0, 2 lines; step 2 exit 0, 4 lines, 2 per brief (step 1 decides the check).
- id: `doc-02`
  story: As a reader of the probes note, it names no draft task number.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nwE '8a|8b' -- docs/design/harness-probes.md`.
  expect: step 1 prints nothing (git grep's exit 1).
  dry run (`39bacf9e`): step 1 exit 0, 1 line (`docs/design/harness-probes.md:6`).

## Implementation notes

## Verification notes
