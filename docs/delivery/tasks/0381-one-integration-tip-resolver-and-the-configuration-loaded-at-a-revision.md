---
task_id: 0381-one-integration-tip-resolver-and-the-configuration-loaded-at-a-revision
title: One integration-tip resolver with an explicit fetch flag, which the worktree, verify and health resolvers and close's tip reads call, and plane.json loadable whole at a revision
status: done
kind: refactor
depends_on: []
review_refs: ["sh-20261210T110724Z-217b#F06"]
review_point: R45
paths: ["ccp/queue.py", "ccp/wt.py", "ccp/verify.py", "ccp/prompt.py", "ccp/health.py", "ccp/lifecycle.py", "ccp/config.py", "tests/test_integration_tip.py"]
clashes_with: ["0191-the-grace-release-ends"]
adopt: "none"
created: 2026-12-10
updated: 2026-12-10
---

# Task: 0381-one-integration-tip-resolver-and-the-configuration-loaded-at-a-revision

## Intent

There is one way to read the integration tip, with the caller saying whether to fetch first, and one way to load
plane.json as committed at a revision. ADR-0047's recording commands (sign-off, claim, close, the ADR moves, `gate
decide`, `process`) then read the grant at the tip through them, after a fetch, and the hook and the board read the
last-fetched tip, as the lead ruled. Nothing behaves differently.

## Context (not checked)

Finding F06 of the shape `sh-20261210T110724Z-217b` (`docs/delivery/reviews/sh-20261210T110724Z-217b.md`).
Preparatory task P3 of ADR-0047; it cites no decision, and ADR task 1 (0384) builds on it. The lead's ruling on F06,
2026-12-10:

> Every recording command that judges at the integration tip (sign-off, claim, close, `adr status`/`supersede`/`decide`, `gate decide`, `process`) reads the tip after a fetch, through the one resolver, and exits 3 when there is none. The PreToolUse hook and the board never fetch: they read the last-fetched `origin/<integration>` ref (the hook's timeout fails open, L17; a fetch would make every tool call wait on the network). A grant the hook reads stale is safe: the hook is a first line, and the recording command it guards re-reads the grant after its own fetch before it records.

This task builds the resolver and routes the readers that exist. Sign-off, claim's checks, the ADR moves, `gate
decide` and `process` read no tip today; the ADR tasks add their reads through it, with the exit 3.

Measured at `f2afab62`:
- Three resolvers: `ccp/wt.py`'s `def tip` (fetches all of `origin` in the main checkout, ignores a failed fetch,
  the full sha, exit 3 when the ref does not resolve; callers `dryrun.py` and `wt.create_baseline`);
  `ccp/verify.py`'s `def fetched_tip` (fetches `origin`; None when the fetch fails, "" when the ref does not
  resolve; callers `prompt.py`'s reuse check and `verify.py`'s skip read); `ccp/health.py`'s `def
  integration_tip` (no fetch; the ref name `origin/<integration>` when it resolves, else the local branch; callers
  `board.merge_rev` and health's orphans).
- Close's tip reads: `ccp/lifecycle.py`'s `behind_tip` (`git(cfg.root, "fetch", "-q", "origin", integ)`, a
  failure raising `Unjudged("tip")`, which close turns into "merge refused") and the catch-up loop's
  `git(cfg.root, "rev-parse", f"origin/{integ}^{{commit}}", check=True)`.
- `ccp/config.py`'s `skip_rules_at` already parses the whole plane.json at a revision (`_parse(root, text)`) and
  keeps only `verify`.
- `git grep -h 'origin/{' -- ccp scripts | wc -l` at `f2afab62`: 66. Only the readers above move; the others are
  deferred in the shaping record.

**Ruled.**
- `ccp/queue.py`, beside `integration_branch`: `integration_tip(cfg, integ, *, fetch: bool) -> str | None`. With
  `fetch`, `git fetch -q origin <integ>` in `cfg.root` first, and None when it fails. Then the full sha of
  `origin/<integ>`, or "" when it does not resolve. Without `fetch` nothing is fetched. The fetch and its failure
  are the one line `if fetch and git(cfg.root, "fetch", "-q", "origin", integ).returncode != 0:` (then `return
  None`), which `code-04`'s mutant targets: the task changes no behaviour, so a fault planted in the new code must
  fail the tests that hold the old.
- Thin callers, each keeping its behaviour: `wt.tip` (with `fetch`; on None it reads again without, as it ignored a
  failed fetch; "" stays exit 3 with its message); `health.integration_tip` (without `fetch`: the ref name when the
  resolver gives a sha, else the local branch). `verify.fetched_tip` goes: its two callers call the resolver with
  `fetch`.
- Close: `behind_tip` fetches through the resolver (None raises `Unjudged("tip")` as now) and logs against the sha
  it gives; the catch-up loop reads the tip through it without `fetch` (`behind_tip` fetched already).
- `ccp/config.py`: `load_at(root, rev) -> Config | None`, plane.json as committed at `rev`, loaded as `load` does:
  None when `rev` or the file does not exist; `ConfigError` when it does not load. `skip_rules_at` calls it and keeps
  its defaults and its reason.
- Tests, in `tests/test_integration_tip.py` (new), on a scratch repository with a local bare origin (no network).

**How this fits with 0191** (on hold; its `paths` hold `ccp/config.py`, `ccp/lifecycle.py` and all of `tests/`):
it ends ADR-0043's grace release and changes neither reader; recorded as a clash, so the two run one at a time.

## Scope

- **In:** the files in `paths`; `tests/test_integration_tip.py` (new).
- **Out:** every other `origin/{…}` reader (reconcile's and the merge checkout's fetch and checkout, `drop`'s fetch,
  `suite.py`'s skip read, `prhost`, the rest of `wt`); the tip reads the ADR tasks add.

## dod_checks

- id: `code-01`
  story: As a maintainer, the tip has one resolver, which reads after a fetch or from the last-fetched ref as its caller says.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -n 'def fetched_tip' -- ccp`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_integration_tip.TheResolver.test_with_fetch_a_pushed_tip_is_read tests.test_integration_tip.TheResolver.test_without_fetch_the_last_fetched_tip_is_read tests.test_integration_tip.TheResolver.test_a_failed_fetch_gives_none tests.test_integration_tip.TheResolver.test_no_integration_ref_gives_empty tests.test_review_tip_gate tests.test_orphans tests.test_board`.
  expect: step 1 prints nothing (git grep's exit 1); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 1 line; step 2 exit 1, 4 errors: the module does not exist (the three named modules pass).
- id: `code-02`
  story: As the runner, close reads the tip through the resolver and still refuses a merge whose tip cannot be fetched.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `git grep -nF -e '"fetch", "-q", "origin", integ)' -e 'rev-parse", f"origin/{integ}^{{commit}}", check=True' -- ccp/lifecycle.py`.
    2. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_behind_tip_catch_up tests.test_catch_up_decision tests.test_parallel_merging`.
  expect: step 1 prints 2 lines, the fetches this task leaves (`drop`'s and the merge checkout's); step 2 exits 0.
  dry run (`f2afab62`): step 1 exit 0, 4 lines (`drop`, the merge checkout, `behind_tip`, the catch-up loop); step 2 exit 0 (the modules pass at main; step 1 decides the check).
- id: `code-03`
  story: As a maintainer, plane.json loads whole at a revision, and the skip rules read through that load as before.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp suite run --lane part --summary -- python3 -B -m unittest tests.test_integration_tip.ConfigAtARevision.test_load_at_reads_plane_json_as_committed tests.test_integration_tip.ConfigAtARevision.test_load_at_gives_none_without_the_file tests.test_integration_tip.ConfigAtARevision.test_load_at_raises_when_it_does_not_load tests.test_review_skip_provers tests.test_suite_stages`.
  expect: exit 0.
  dry run (`f2afab62`): exit 1, 3 errors: the module does not exist (the two named modules pass).
- id: `code-04`
  story: As a maintainer, a resolver that gives no tip after a good fetch fails close's tests and the review-reuse tests, so the move is held by the tests that held the old readers.
  setup: A checkout of the PR head, in your own worktree, with your open run (a delivery-verifier seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_behind_tip_catch_up --mutant 'ccp/queue.py:if fetch and git(cfg.root, "fetch", "-q", "origin", integ).returncode != 0:=>if fetch and git(cfg.root, "fetch", "-q", "origin", integ).returncode == 0:'`.
    2. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_review_tip_gate --mutant 'ccp/queue.py:if fetch and git(cfg.root, "fetch", "-q", "origin", integ).returncode != 0:=>if fetch and git(cfg.root, "fetch", "-q", "origin", integ).returncode == 0:'`.
    3. Run `CCP_DEV=1 ./bin/ccp mutate --run <your run> --test tests.test_review_skip --mutant 'ccp/queue.py:if fetch and git(cfg.root, "fetch", "-q", "origin", integ).returncode != 0:=>if fetch and git(cfg.root, "fetch", "-q", "origin", integ).returncode == 0:'`.
  expect: each step prints its mutant `killed` (a good fetch gives None: close refuses the merge as unjudged, and the reuse and skip reads find no tip).
  dry run (`f2afab62`): steps not run (they hold `<your run>`, and the line they mutate is this task's); run by hand on the two readers the resolver replaces, each fault applied to a scratch clone at `f2afab62`: `behind_tip`'s fetch read as failed after a good fetch fails `tests.test_behind_tip_catch_up` (11 failures, 1 error), `tests.test_review_tip_gate` (8 failures) and `tests.test_parallel_merging` (11 failures, 2 errors); `verify.fetched_tip` giving None after a good fetch fails `tests.test_review_skip` (17 failures), `tests.test_review_skip_provers` (15) and `tests.test_review_skip_clean` (2), and passes `tests.test_behind_tip_catch_up` and `tests.test_review_tip_gate`. `tests.test_catch_up_decision` and `tests.test_run_abandon` pass under both faults, so neither is named.

## Implementation notes

- `queue.integration_tip(cfg, integ, *, fetch)` is as ruled. `wt.tip` runs it on `dataclasses.replace(cfg, root=main_checkout(cfg))`, as it fetched in the main checkout before; it fetches `origin <integ>` only now, not all of `origin`, as the ruling's one line gives.
- `behind_tip`'s "tip could not be fetched" message no longer carries git's stderr (the resolver returns None, not the process); the refusal and its wording up to that point are as before. The log reads `<head>..<sha>` against the sha the resolver gave (the ref name if it did not resolve, as the log then fails as before). The catch-up loop raises the QueueError (exit 1) it raised when the ref did not resolve.
- `config.load_at` parses through `_parse` as `skip_rules_at` did, so it gives no `load`-style warnings for a historical revision; `skip_rules_at` calls it and keeps its defaults and reason.
- `verify.fetched_tip` is gone; `prompt`'s reuse check and `verify.review_proof` call the resolver with `fetch=True`.

## Verification notes
- 2026-12-10 — verifier, PR #467 head `d21476d` (close's catch-up of the approved `76a843e`, gate run st-20261210T142225Z-97bc8a) (squash `e3a69b0`): APPROVE. Passed: code-01, code-02, code-03, code-04. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0381-one-integration-tip-resolver-and-the-configuration-loaded-at-a-revision.json.

