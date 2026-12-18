---
task_id: 0390-a-survived-mutant-names-every-test-that-ran-and-suite-run-refuses-a-pipe-that-would-hide-its-summary
title: A mutant's row records every test that ran on it and a survived mutant's line names them all, while a killed one names the test that killed it; ccp suite run in summary mode refuses a stdout piped while stderr is a terminal or a file, before anything runs, and the worker prompt drops its no-pipe clause; the Python floor guard also reads scripts/ and plugin/hooks/, their heredocs included, and names an f-string only Python 3.12 parses; with §20.6 and §14.2 for the operator to sign
status: pending
kind: feature
depends_on: []
spec_refs: ["S14", "S20"]
rule_refs: ["E13"]
review_refs: ["ar-20261210T152746Z-2473#F05", "ar-20261210T152746Z-2473#F11"]
review_point: R46
paths: ["ccp/mutate.py", "ccp/suite.py", "templates/prompts/_common.md", "docs/spec/02-delivery.md", "docs/spec/03-quality.md", "tests/test_mutate.py", "tests/test_mutate_interface.py", "tests/test_suite.py", "tests/test_python_floor.py"]
clashes_with: ["0191-the-grace-release-ends"]
sign_off: brief
adopt: "none"
created: 2026-12-10
updated: 2026-12-18
---

# Task: 0390-a-survived-mutant-names-every-test-that-ran-and-suite-run-refuses-a-pipe-that-would-hide-its-summary

## Intent

A reviewer or verifier who gives `ccp mutate` several tests reads, on a survived mutant's line, that every one of
them ran, and does not split the call to be sure. A worker who pipes `ccp suite run` through `tail` or `grep` is told
so at once, before the suite runs, instead of by a sentence in its prompt it then confesses to breaking. A script
or hook that uses syntax the 3.9 floor cannot parse fails the suite, as a ccp module does, before it breaks
`team.sh` on the floor.

## Context (not checked)

Findings F05 and F11 of architect pass `ar-20261210T152746Z-2473`
(`docs/delivery/reviews/ar-20261210T152746Z-2473.md`).

The lead's ruling on the review of this triage (2026-12-10), verbatim:

> **8, 0390.** `_common.md:17` becomes "Do not redirect it." Only the pipe clause goes, since ccp now refuses pipes.

Measured at `39bacf9e` (origin/main after 0387, which changed §17.10's text in `docs/spec/02-delivery.md`, and two of
the modules and four of the heredoc scripts below, and #477, which changed none of them; no line below moved):
- F05: `ccp/mutate.py:714` `decided = tests[-1]`; the loop (:719-723) runs the named tests in order until one fails
  and keeps the last that ran as `decided`; the row (:744) records `"test": decided` and `lines` (:573-580) prints
  `mutant <n>: <outcome> (<test id>)`. A survived mutant ran every test, and its row and line name only the last.
  On 0384 the reviewer and the verifier each read that as "only the last module ran" (friction 2026-12-10T15:17:12Z
  and 15:26:15Z) and split the mutant into two calls. No contract holds the run record's `mutation` rows; the
  readers of `test` are `lines` and the tests (`tests/test_mutate.py:142, 951`,
  `tests/test_mutate_interface.py:85-97`, among them `SeveralTests.test_a_mutant_every_test_passes_survives_named_by_the_last`).
- F11: `templates/prompts/_common.md:17`: "Do not redirect it or pipe it through `tail` or `grep`." Implementers on
  0379, 0383 and 0384 each piped a pre-gate through `tail` (friction 2026-12-10T14:09:09Z, 14:55:17Z, 15:23:07Z).
  In a worker's Bash tool, stdout is a regular file; under `| tail` it is a pipe while stderr stays the file;
  under a test's `capture_output` both are pipes (measured in this session: `os.fstat(1)` is a regular file in the
  Bash tool and a FIFO behind `| cat`). So "stdout a pipe, stderr a terminal or a file" tells a shell pipe from a captured run (or one whose stderr is
  discarded).
  §14.2 already refuses bad options before anything runs (exit 2, naming the problem); the summary ends with the
  verdict, the exit code and the log's path, which a pipe can cut and whose exit code it replaces with its own.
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
- F11: in summary mode (`--summary`, or stdin not a terminal), `ccp suite run` refuses when stdout is a pipe (a
  FIFO) and stderr is a terminal or a regular file: exit 2, nothing run or recorded, the message naming the pipe and
  that the summary is the run's verdict. `--full` runs as now. `_common.md:17` becomes "Do not redirect it.": only the pipe clause goes,
  and its other lines on the summary and the log stay (E13: the command's refusal names the condition, the prompt
  does not restate it).
- R45 follow-up: the floor guard reads every `.py` under `ccp/` and `scripts/`, and the body of each `<<'PY'`
  heredoc in a `.sh` under `scripts/` and `plugin/hooks/`, named `<file>:<line>` with the heredoc's lines counted
  in the file. Each source must:
  - parse with `ast.parse(..., feature_version=floor)`;
  - hold no union annotation without the future import (as now);
  - hold no f-string whose replacement field contains a string that reuses the enclosing quote, or a backslash.

  The token check runs only on Python 3.12 or newer. An older interpreter refuses that syntax itself when it
  imports the file. `python3 -c` one-liners are left out.
- SPEC: §20.6's row and line sentences and §14.2's options bullet, below, for the operator to sign.

**Who signs.** The operator. This repo has a director since `39bacf9e` (#477), and its grant covers brief sign-offs, but
not SPEC text whose task cites no decision of an ADR the operator accepted (§3.7). This task cites none, so ccp refuses
the director's sign-off on it.

**With 0387** (done, `db82f739`): it changed §17.10's notice text in `docs/spec/02-delivery.md`, none of the passages
below; no clash is recorded with a done task.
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

  CURRENT (`docs/spec/02-delivery.md` at `39bacf9e`), §14.2, the options bullet:
  > - When the options do not parse (an unknown flag, an option missing its value or given a bad one, `--full` with `--summary`), nothing runs: `ccp` exits 2, naming the problem, even with a command after `--`.

  PROPOSED:
  > - When the options do not parse (an unknown flag, an option missing its value or given a bad one, `--full` with `--summary`), or in summary mode stdout is a pipe while stderr is a terminal or a file (a pipe through `tail` or `grep`, which would hide the summary and replace the exit code), nothing runs: `ccp` exits 2, naming the problem, even with a command after `--`.

  The rest of §20.6 and §14.2 is unchanged.
- **Out:** `ccp suite wait`; `--full`; how a mutant is decided (the order and the stop at the first failure);
  `_common.md`'s other lines; §29.2 and the declared floor; `python3 -c` one-liners in the shell scripts.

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
- id: `code-02`
  story: As a worker, a pipe on suite run's stdout is refused before the suite runs, and a captured run is not.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF 'pipe it through' -- templates/prompts`.
    2. Run `git grep -nF 'Do not redirect it.' -- templates/prompts/_common.md`.
    3. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_suite.Summary.test_a_pipe_on_stdout_alone_is_refused_before_anything_runs tests.test_suite.Summary.test_a_run_with_both_streams_captured_is_not_refused tests.test_suite.Summary tests.test_suite.RenderSummary`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 prints 1 line, `templates/prompts/_common.md:17`; step 3 exits 0.
  dry run (`39bacf9e`): step 1 exit 0, 1 line (`templates/prompts/_common.md:17`); step 2 exit 1, nothing; step 3 exit 1, 2 errors: the named tests do not exist.
- id: `test-01`
  story: As the operator, a script or hook that the 3.9 floor cannot parse fails the suite before it breaks team.sh.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_python_floor.TheGuardCatchesUnionAnnotations.test_an_f_string_reusing_its_quote_in_braces_is_named_by_file_and_line tests.test_python_floor.TheGuardCatchesUnionAnnotations.test_a_heredoc_s_python_is_read_and_named_by_its_line_in_the_file tests.test_python_floor.EveryModuleImportsOnTheDeclaredFloor.test_scripts_and_hooks_parse_on_the_declared_floor tests.test_python_floor`.
  expect: exit 0.
  dry run (`39bacf9e`): exit 1, 3 errors: the named tests do not exist.

## Implementation notes

## Verification notes
