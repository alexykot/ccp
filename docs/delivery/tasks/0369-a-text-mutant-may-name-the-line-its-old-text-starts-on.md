---
task_id: 0369-a-text-mutant-may-name-the-line-its-old-text-starts-on
title: A text mutant may name the line its old text starts on (<file>:<line>:<old>=><new>), so an old text that occurs more than once is placed in one try, with its signed §20.6 sentence, the ambiguity refusal naming the form, and the CLI help and the worker prompt giving it
status: done
kind: feature
depends_on: []
spec_refs: ["S20"]
review_refs: ["ar-20261203T013536Z-6c2a#F07"]
review_point: R42
paths: ["ccp/mutate.py", "ccp/cli.py", "templates/prompts/_common.md", "docs/cli/03-quality.md", "docs/spec/03-quality.md", "tests/test_mutate_refusals.py", "tests/test_mutate.py", "tests/test_mutate_interface.py"]
clashes_with: []
sign_off: brief
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0369-a-text-mutant-may-name-the-line-its-old-text-starts-on

## Intent

A worker placing a mutant whose old text occurs more than once in the file names the line it starts on and is done
in one try, instead of widening the old text until it is unique. A mutant without a line works as before.

## Context (not checked)

Finding F07 of architect pass `ar-20261203T013536Z-6c2a` (`docs/delivery/reviews/ar-20261203T013536Z-6c2a.md`): the
roadmap's trigger for this form ("a placement that takes more than one retry, or a second note of a retry; then a
signed task adds the form", deferred from `ar-20261125T184522Z-c248` F11 and restated at `ar-20261130T163933Z-c749`
F12) fired: a 0361 verifier's friction note (2026-12-03) reports "a few retries" because the old text occurred more
than once or spanned lines. Text that spans lines is already `--mutant-file`'s (§20.6), so this task adds only the
line. The form is a change to §20.6's signed grammar: the operator signed the PROPOSED below on 2026-12-03 (question
2 of triage `ar-20261203T013536Z-6c2a`, "Sign it (Recommended)"), and the lead records the brief sign-off.

Measured at `dd76bb1c`: `mutate.parse` splits a substitution at the first `:` (`target.partition(":")`), so
`calc.py:12:a + b=>a - b` reads today as the old text `12:a + b`, found nowhere; `git grep -n '<file>:<old>=><new>' --
ccp/cli.py templates/prompts/_common.md` at `dd76bb1c`: 2 lines (the `--mutant` help and the worker prompt's mutation
line).

**Ruled.**
- A substitution whose text after the file's colon starts with digits and a colon is line-anchored: the digits are
  a 1-based line number, the rest up to `=>` the old text. Only an occurrence of `old` that starts on that line
  counts, wherever else `old` occurs; none, or more than one starting on that line, refuses the call (exit 2),
  naming the line. A line past the file's end refuses the same way. Under `--together` the line is a line of the
  file as the earlier parts leave it, as the old text's count is today.
- The digest of a line-anchored mutant includes its line, so two mutants on the same text at different lines are
  two rows.
- `_once`'s refusal for an old text found more than once adds "or name its line, `<file>:<line>:<old>=><new>`".
- `--mutant-file` takes no line (out).
- `ccp/cli.py`'s `--mutant` help, `templates/prompts/_common.md`'s mutation line and `docs/cli/03-quality.md` give
  the form beside the plain one.
- New tests: `tests.test_mutate_refusals.TextMutants.test_a_line_anchored_mutant_takes_the_occurrence_on_its_line`
  (a file with `return` on two lines; `calc.py:<second line>:return=>yield` changes only the second) and
  `tests.test_mutate_refusals.TextMutants.test_a_line_anchored_mutant_with_no_occurrence_on_its_line_is_refused`
  (exit 2, the message naming the line).

**How this fits with 0191** (on hold): its `paths` hold `docs/spec/03-quality.md` and all of `tests/`, but it rules
on the grace of moved keys, not on `ccp mutate`; no clash.

## Scope

- **In:** the files in `paths`; the SPEC, signed with this brief:

  CURRENT (`docs/spec/03-quality.md` at `dd76bb1c`), §20.6:
  > - **A mutant** is `<file>:<old>=><new>`, the text `old` found exactly once in `file` (a path relative to the worktree's root, inside it) replaced by `new`, or the path of a patch `git apply` takes. A value with no `=>` is a patch.

  PROPOSED:
  > - **A mutant** is `<file>:<old>=><new>`, the text `old` found exactly once in `file` (a path relative
  >   to the worktree's root, inside it) replaced by `new`, or the path of a patch `git apply` takes. A
  >   value with no `=>` is a patch. `<file>:<line>:<old>=><new>`, with `<line>` a 1-based line number,
  >   anchors the substitution: `old` is the one occurrence that starts on that line of `file` (under
  >   `--together`, of the file as the earlier parts leave it), wherever else it occurs; none, or more
  >   than one, refuses the call (exit 2). So an old text that starts with digits and a colon is given
  >   with its line.

  The rest of the bullet (`--mutant-file`, the checks before any test runs) is unchanged.
- **Out:** a line for `--mutant-file`; `--revert`'s line ranges (unchanged); a mutant's row fields beyond its digest.

## dod_checks

- id: `spec-01`
  story: As the operator, §20.6 says what I signed.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0369`.
  expect: exit 0, the PROPOSED passage found.
  dry run (`dd76bb1c`): exit 1, the PROPOSED passage not found.
- id: `code-01`
  story: As a verifier, a mutant naming its line changes the occurrence on that line, and one with none there is refused.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_mutate_refusals.TextMutants.test_a_line_anchored_mutant_takes_the_occurrence_on_its_line tests.test_mutate_refusals.TextMutants.test_a_line_anchored_mutant_with_no_occurrence_on_its_line_is_refused tests.test_mutate_refusals tests.test_mutate tests.test_mutate_interface`.
  expect: exit 0.
  dry run (`dd76bb1c`): exit 1, 2 errors: the 2 named new tests do not exist.
- id: `doc-01`
  story: As a worker, the CLI help and my prompt give the line-anchored form.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -cE '[<]file[>]:[<]line[>]:[<]old[>]=[>][<]new[>]' -- ccp/cli.py templates/prompts/_common.md`.
  expect: `ccp/cli.py:1` and `templates/prompts/_common.md:1`.
  dry run (`dd76bb1c`): exit 1, no output.

## Implementation notes

- `mutate.parse` reads `<digits>:` at the start of the text after the file's colon as the line (`LINE_RE`); a text with
  the line and nothing after it is refused (exit 2). A `0` or a line past the file's end is a line no occurrence starts
  on, refused naming the line. The refusal reads "does not start on line N" or "starts K times on line N".
- The row's text mutant carries `line` (None for a plain one). A line-anchored digest adds `line N` between the path
  and the old text; a plain mutant's digest is unchanged. `_replaced` places the one occurrence on the line for
  `_apply` and for `--together`'s running text, so a line is a line of the file as the earlier parts leave it.
- Occurrences are those `bytes.count` counts (non-overlapping), the same as the lines `_once` lists.
- `_once`'s "more than once" refusal appends ", or name its line, `<file>:<line>:<old>=><new>`"; the absent (0 times)
  refusal is unchanged.
- `docs/cli/03-quality.md`'s row now lists the plain, the line-anchored and the patch forms of `--mutant`.

## Verification notes
- 2026-12-03 — verifier, PR #452 head `eda0419` (close's catch-up of the approved `ec4c646`, gate run st-20261203T093606Z-264cdb) (squash `2e3d6cf`): APPROVE. Passed: spec-01, code-01, doc-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0369-a-text-mutant-may-name-the-line-its-old-text-starts-on.json.

