---
task_id: 0390-a-survived-mutant-names-every-test-that-ran-and-the-worker-prompt-says-why-a-suite-run-is-not-piped
title: A mutant's row records every test that ran on it and a survived mutant's line names them all, while a killed one names the test that killed it; the worker prompt says why a suite run is not piped; the Python floor guard also reads scripts/ and plugin/hooks/, their heredocs included, and names an f-string only Python 3.12 parses; with §20.6 for the operator to sign
status: pending
kind: feature
depends_on: []
spec_refs: ["S20"]
review_refs: ["ar-20261210T152746Z-2473#F05", "ar-20261210T152746Z-2473#F11"]
review_point: R46
paths: ["ccp/mutate.py", "templates/prompts/_common.md", "docs/spec/03-quality.md", "tests/test_mutate.py", "tests/test_mutate_interface.py", "tests/test_python_floor.py"]
clashes_with: ["0191-the-grace-release-ends"]
sign_off: brief
adopt: "none"
created: 2026-12-10
updated: 2026-12-18
---

# Task: 0390-a-survived-mutant-names-every-test-that-ran-and-the-worker-prompt-says-why-a-suite-run-is-not-piped

## Intent

A reviewer or verifier who gives `ccp mutate` several tests reads, on a survived mutant's line, that every one of
them ran, and does not split the call to be sure. A worker reads in its prompt why it does not pipe
`ccp suite run`: the pipe's exit code replaces the run's. A script or hook that uses syntax the 3.9 floor cannot parse fails the suite, as a ccp module does,
before it breaks `team.sh` on the floor.

## Context (not checked)

Findings F05 and F11 of architect pass `ar-20261210T152746Z-2473`
(`docs/delivery/reviews/ar-20261210T152746Z-2473.md`).

The lead's ruling on the second review of this triage (2026-12-18), verbatim. It replaces the first review's ruling 8
(2026-12-10, quoted in the record) and the refusal this task first carried for F11:

> **1. 0390, F11: no refusal.** This replaces ruling 8 and the F11 design.
> - **Why:** the refusal misses `2>&1 | tail`, the form workers use. All 38 piped `suite run` calls the reviewer found in the 10 December transcripts had it. Covering that form would need a same-pipe test, a nested-run exemption and a change to `ccp/dryrun.py`. That costs more than a low-severity finding is worth.
> - **Instead:** no code change and no §14.2 text. Only the prompt line changes, so it states the reason: a pipe replaces the exit code, and the summary's last lines give the real one. First check in ccp/suite.py that the summary does end with the exit code in every outcome. If it doesn't, tell me before you write the line.
> - **Remove everything that served the refusal:** code-02's parts, `paths`, the title and INDEX entry, Intent, Out, and the sign-off text. 0390 then asks the operator for §20.6 only. Keep the F05 and floor-guard parts as they are.

The lead's answer on the line's wording (2026-12-18), verbatim, given the outcomes measured under F11 below:

> **(a).** Use this wording for the `_common.md` line:
>
> "Do not redirect it or pipe it: a pipe's exit code replaces the run's own. The summary gives the run's own on its `ccp suite: <id>: …, exit <N>` line, near the end; without that line you have no verdict."
>
> This replaces "the summary's last lines give the real one" in my ruling 1. Quote the two together in 0390. Your check of the outcomes belongs in its Context, including that a nested call and a log file that can't be opened print no result line. Leave both as they are: no code change.

And on `--full`, which the same prompt allows (2026-12-18), verbatim; it changes how the second sentence ends:

> Yes, cover `--full`. The sentence ends: "…, near the end; without that line, unless you used `--full`, you have no verdict." Quote this with the other two F11 rulings, and update `doc-01`'s grep and its dry run.

Measured at `39bacf9e` (origin/main after 0387, which changed two of the modules and four of the heredoc scripts below,
and #477, which changed none of them; no line below moved):
- F05: `ccp/mutate.py:714` `decided = tests[-1]`; the loop (:719-723) runs the named tests in order until one fails
  and keeps the last that ran as `decided`; the row (:744) records `"test": decided` and `lines` (:573-580) prints
  `mutant <n>: <outcome> (<test id>)`. A survived mutant ran every test, and its row and line name only the last.
  On 0384 the reviewer and the verifier each read that as "only the last module ran" (friction 2026-12-10T15:17:12Z
  and 15:26:15Z) and split the mutant into two calls. No contract holds the run record's `mutation` rows; the
  readers of `test` are `lines` and the tests (`tests/test_mutate.py:142, 951`,
  `tests/test_mutate_interface.py:85-97`, among them `SeveralTests.test_a_mutant_every_test_passes_survives_named_by_the_last`).
- F11: `templates/prompts/_common.md:17`: "Do not redirect it or pipe it through `tail` or `grep`." Implementers on
  0379, 0383 and 0384 each piped a pre-gate through `tail` (friction 2026-12-10T14:09:09Z, 14:55:17Z, 15:23:07Z).
  The exit code is on the summary's result line, `ccp suite: <id>: passed|FAILED|interrupted (<signal>), exit <N>, …`
  (`suite.summary_line`), whenever there is a summary: run on a scratch queue for a pass, a failure, a command not
  found and a SIGTERM. The line is never last: the log's path follows it, then a line each for a gate's result file
  that was not used and for the failures it lists (`ccp/suite.py:1538-1548`). Some outcomes print no result line:
  - nothing ran: options that do not parse, a closed `--run`, and a busy exclusive lane (its message names the code);
  - the command ran and its code is only the call's own exit code: a log file that cannot be opened (the output
    streams, :1387), a nested call (`CCP_SUITE_ID` set), and `--full`, which streams the output instead of a summary.
- R45 follow-up (0386's runner; the lead passed it to this triage as test work): `tests/test_python_floor.py`'s
  `guard` reads only `ccp/` (`PKG`), and only for union annotations. 0386's fix round 1 (its Implementation notes):
  "`team.py` used a quote inside an f-string's braces (Python 3.12 only; the floor is 3.9)", which broke `team.sh`
  on the floor and which the floor test did not see. `scripts/` holds 6 modules (`gate_parallel.py`,
  `gate_result.py`, `harness-probes.py`, `house_checks.py`, `observability/spec_maintainer.py`,
  `observability/team.py`). `plugin/hooks/` holds none, but 7 shell scripts across both run Python from a quoted
  `<<'PY'` heredoc (`orientation.sh`, `runner-idle.sh`, and five under `scripts/observability/`). Measured on
  Python 3.15: `ast.parse(src, feature_version=(3, 9))` refuses `match` but parses `f"{x["a"]}"`, so
  `feature_version` alone misses the 0386 case. A `tokenize` walk (3.12+ yields `FSTRING_START`/`FSTRING_END`)
  finds a string in a replacement field that reuses the enclosing quote. At `39bacf9e` the 6 modules and 7
  heredocs parse with `feature_version=(3, 9)`, the walk finds nothing, and none holds a union annotation without
  the future import. §29.2 ("every module imports on 3.9") already covers them, so the SPEC does not change.

**Ruled.**
- F05: each row gains `tests`, the ids of the tests that ran on the mutant, in order (through the one that failed,
  for a killed or unbuilt mutant). `test` stays the test that decided it. `lines` prints a killed or unbuilt
  mutant's deciding test, with its kinds, as now, and a survived mutant's `tests`, comma-separated.
  `SeveralTests.test_a_mutant_every_test_passes_survives_named_by_the_last` is replaced by the new test below.
- F11: `ccp suite run` does not change: no refusal, as ruled (absorbing the quirk in the command, as E13 prefers, costs
  more than the finding is worth), and a nested call and a log file that cannot be opened still print no result line.
  `templates/prompts/_common.md:17` becomes two lines, one sentence each (E13), in the lead's wording:

  ```
    Do not redirect it or pipe it: a pipe's exit code replaces the run's own.
    The summary gives the run's own on its `ccp suite: <id>: …, exit <N>` line, near the end; without that line, unless you used `--full`, you have no verdict.
  ```

  Tried at `39bacf9e` in a scratch clone: E13's command check exits 0, and the 15 test modules that read the templates
  or the rules pass, so none pins the old sentence.
- R45 follow-up: the floor guard reads every `.py` under `ccp/` and `scripts/`, and the body of each `<<'PY'`
  heredoc in a `.sh` under `scripts/` and `plugin/hooks/`, named `<file>:<line>` with the heredoc's lines counted
  in the file. Each source must:
  - parse with `ast.parse(..., feature_version=floor)`;
  - hold no union annotation without the future import (as now);
  - hold no f-string whose replacement field contains a string that reuses the enclosing quote, or a backslash.

  The token check runs only on Python 3.12 or newer. An older interpreter refuses that syntax itself when it
  imports the file. `python3 -c` one-liners are left out.
- SPEC: §20.6's row and line sentences, below, for the operator to sign.

**Who signs.** The operator. This repo has a director since `39bacf9e` (#477), and its grant covers brief sign-offs, but
not SPEC text whose task cites no decision of an ADR the operator accepted (§3.7). This task cites none, so ccp refuses
the director's sign-off on it.

**With 0387** (done, `db82f739`): measured above; no clash is recorded with a done task.
**With 0392** (R46): different passages of `docs/spec/03-quality.md`, so no clash.
**With 0191** (on hold; its `paths` hold the SPEC and all of `tests/`): recorded as a clash.

## Scope

- **In:** the files in `paths`; the SPEC, for the operator to sign:

  CURRENT (`docs/spec/03-quality.md` at `39bacf9e`), §20.6, "Bound to the calling seat's run", the row's first fields:
  > Each mutant adds a row to the run record's `mutation` list: the id of the test whose run decided its outcome (the one that failed, else the last),

  PROPOSED:
  > Each mutant adds a row to the run record's `mutation` list: the ids of the tests that ran on it, in order (`tests`), the id of the test whose run decided its outcome (the one that failed, else the last),

  CURRENT (`docs/spec/03-quality.md` at `39bacf9e`), §20.6, the same bullet's last sentence:
  > The call ends with one `run`/`recorded` event (run id and the counts) and prints on stderr one line per mutant, `mutant <n>: <outcome> (<test id>)`, the test that decided it, with the failing tests' kinds after the id when the row has them (`mutant <n>: killed (<test id>, ERROR)`).

  PROPOSED:
  > The call ends with one `run`/`recorded` event (run id and the counts) and prints on stderr one line per mutant, `mutant <n>: <outcome> (<test id>)`: for a killed or unbuilt mutant the test that decided it, with the failing tests' kinds after the id when the row has them (`mutant <n>: killed (<test id>, ERROR)`), and for a survived one every test that ran on it (`mutant <n>: survived (<test id>, <test id>)`).

  The rest of §20.6 is unchanged.
- **Out:** `ccp suite run` itself (no refusal, as ruled); how a mutant is decided (the order and the stop at the
  first failure); `_common.md`'s other lines; §29.2 and the declared floor; `python3 -c` one-liners in the shell scripts.

## dod_checks

- id: `spec-01`
  story: As the operator, the SPEC text I signed is the text that landed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0390`.
  expect: exit 0.
  dry run (`39bacf9e`): exit 1: each PROPOSED is not in the SPEC.
- id: `code-01`
  story: As a reviewer, a survived mutant's line names every test it ran, and a killed one the test that killed it.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_mutate_interface.SeveralTests.test_a_survived_mutant_s_row_and_line_name_every_test_that_ran tests.test_mutate_interface.SeveralTests.test_a_killed_mutant_s_row_names_the_tests_that_ran_through_the_one_that_killed_it tests.test_mutate_interface tests.test_mutate.Outcomes`.
  expect: exit 0.
  dry run (`39bacf9e`): exit 1, 2 errors: the named tests do not exist.
- id: `doc-01`
  story: As a worker, my prompt tells me why I do not pipe a suite run, so I read the run's own exit code.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nF 'pipe it through' -- templates/prompts`.
    2. Run `git grep -nE -e "Do not redirect it or pipe it: a pipe's exit code replaces the run's own\.$" -e "line, near the end; without that line, unless you used .--full., you have no verdict\.$" -- templates/prompts`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 prints 2 lines, `templates/prompts/_common.md:17` and `:18`,
    which are the two lines under Ruled, F11.
  dry run (`39bacf9e`): step 1 exit 0, 1 line (`templates/prompts/_common.md:17`); step 2 exit 1, nothing.
- id: `test-01`
  story: As the operator, a script or hook that the 3.9 floor cannot parse fails the suite before it breaks team.sh.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_python_floor.TheGuardCatchesUnionAnnotations.test_an_f_string_reusing_its_quote_in_braces_is_named_by_file_and_line tests.test_python_floor.TheGuardCatchesUnionAnnotations.test_a_heredoc_s_python_is_read_and_named_by_its_line_in_the_file tests.test_python_floor.EveryModuleImportsOnTheDeclaredFloor.test_scripts_and_hooks_parse_on_the_declared_floor tests.test_python_floor`.
  expect: exit 0.
  dry run (`39bacf9e`): exit 1, 3 errors: the named tests do not exist.

## Implementation notes

## Verification notes
