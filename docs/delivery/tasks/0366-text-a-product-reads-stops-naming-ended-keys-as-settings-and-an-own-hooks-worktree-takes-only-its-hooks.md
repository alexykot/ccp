---
task_id: 0366-text-a-product-reads-stops-naming-ended-keys-as-settings-and-an-own-hooks-worktree-takes-only-its-hooks
title: Errors, docstrings, contract descriptions, design notes and skills stop naming ended keys as plane.json or binding settings and name the plane's constant instead, the runner hook stops naming a second rotation trigger, and §12.2 stops giving an own-hooks worktree its own hook timeout
status: done
kind: feature
depends_on: []
spec_refs: ["S12", "S29"]
review_refs: ["ar-20261203T013536Z-6c2a#F06"]
review_point: R42
paths: ["ccp/adr.py", "ccp/lib.py", "ccp/reviewpoints.py", "ccp/health.py", "ccp/tasklog.py", "ccp/models.py", "ccp/prompt.py", "ccp/board.py", "ccp/architect.py", "ccp/upgrade.py", "plugin/hooks/runner-idle.sh", "plugin/skills/writing-tasks/SKILL.md", "plugin/skills/review-triage/SKILL.md", "contracts/plane_config.schema.json", "contracts/task.schema.json", "contracts/task_file.schema.json", "docs/design/allowance.md", "docs/design/board.md", "docs/design/observability.md", "docs/design/architect.md", "docs/spec/02-delivery.md", "tests/test_adr.py", "tests/test_upgrade.py"]
clashes_with: ["0191-the-grace-release-ends", "0370-ended-constants-are-read-from-one-place-and-the-tests-derive-the-ended-keys-from-the-registry"]
adopt: "none"
created: 2026-12-03
updated: 2026-12-03
---

# Task: 0366-text-a-product-reads-stops-naming-ended-keys-as-settings-and-an-own-hooks-worktree-takes-only-its-hooks

## Intent

Every error, docstring, contract description, design note and skill line that a product or a seat reads names
what applies now: the plane's constant (its figure, or the code name of its constant), never a plane.json or binding
key that R41 ended and the loader ignores. The runner's idle hook describes the one rotation trigger left, and
§12.2 no longer says an own-hooks worktree takes a hook timeout from its plane.json, which 0362 made a constant.

## Context (not checked)

Finding F06 of architect pass `ar-20261203T013536Z-6c2a` (`docs/delivery/reviews/ar-20261203T013536Z-6c2a.md`), with
the R41 follow-ups the lead passed to that triage: the post-R41 sweep of stale lines for 0361's and 0364's ended
keys, 0364's two review NITs (the runner hook's "either trigger", the binding upgrade step's "made constants"),
0363's design-note line on a null park, and the §12.2 clause 0364 did not carry. The text in `ccp/config.py` (the two
removed-key reasons, the `_workers_problems` docstring, the ended keys' constants printed as Python values) is 0367's,
which rewrites that file; this task does not touch it.

**The lines.** Measured at `dd76bb1c` with `code-01`'s and `doc-01`'s commands: 21 lines in code, contracts, the hook
and the binding upgrade step (`code-01`), 7 in the design notes and 3 in the skills (`doc-01`). They are:
- `ccp/adr.py`: two errors ending `(adr.statuses)` and one `(adr.transitions: …)`;
- `ccp/lib.py` `DERIVED_KEYS["durable_docs_path"]`: "the task log is plane.json task_log.dir, its default unless it
  sets one";
- `ccp/reviewpoints.py`'s module docstring ("The register is `review_points.file` in plane.json");
- `ccp/health.py`'s module docstring (`architect.drift_ratio`) and `gate_finding`'s ("plane.json `gate`'s cut line");
- `ccp/tasklog.py`: the `REFACTOR_REFS` comment and the `kind_refs` and `_check_kind` docstrings
  (`task_log.kinds`);
- `ccp/models.py` (`role_model`'s docstring) and `ccp/prompt.py` (the model docstring):
  `workers.small_estimate_minutes`;
- `ccp/board.py`'s module docstring ("every `board.refresh_minutes`") and `ccp/architect.py` `gate`'s ("The two
  graces are the knobs");
- `ccp/upgrade.py` `binding_step`'s title, "binding keys the plane removed or made constants" (no binding key is a
  constant since 0364);
- `plugin/hooks/runner-idle.sh`: two comments naming "either trigger";
- `contracts/plane_config.schema.json`'s `models` and `implementer_small` descriptions
  (`workers.small_estimate_minutes`), `contracts/task.schema.json`'s and `contracts/task_file.schema.json`'s `kind`
  descriptions (`plane.json task_log.kinds`);
- `docs/design/allowance.md`: "reach `session_park_pct` before its end" and "With `session_park_pct` null, nothing is
  modelled"; `docs/design/board.md`'s "every `board.refresh_minutes`"; `docs/design/architect.md`'s three lines
  naming `grace_tasks` and `triage_grace_tasks`; `docs/design/observability.md`'s "`prompts.keep_body` and
  `prompts.audit_keep_days` are constants (ADR-0043 D9)", the mechanism 0361 replaced;
- `plugin/skills/writing-tasks/SKILL.md` (two lines) and `plugin/skills/review-triage/SKILL.md` (one): `max_checks` as
  a knob.

**Ruled.**
- Each line names the constant by its figure or its code name: the ADR statuses and transitions are "the plane's"
  (`ADR_DEFAULTS`), the task log is `docs/delivery`, the register is `docs/delivery/review-points.yaml`, the drift
  limit is 1.5, the cut line is 90% of the gate limit, the kinds are the plane's (`TASK_LOG_DEFAULTS["kinds"]`), the
  small-task bound is 30 minutes, the board refreshes every 5 minutes, the graces are 1 and 2 merges, a task has at
  most 6 checks. The binding step's title is "binding keys the plane removed". The hook's comments say rotation is
  due at the task count (`ccp tasks rotation-due`). The allowance note says the forecast pauses at the session park
  (95%) and drops the null case, which no product can set. The observability note says the two prompt keys are
  removed keys (§29.3): no audit keeps the body and `ccp prompt` prunes none.
- `docs/design/allowance.md`'s dated history lines (the `FORECAST_V` entries) keep their dates and versions.
- `ccp/models.py`'s and `ccp/prompt.py`'s sentences on the deprecated `workers.implementer_model` arm stay: that
  arm is 0191's.
- A test that asserts one of these texts follows it; at `dd76bb1c` none does (`git grep -n 'adr.statuses\|removed or
  made\|task_log.dir' -- tests` at `dd76bb1c`: 0 lines outside `tests/test_plane_json_constants.py`'s registry copy,
  which this task does not change). `tests/test_adr.py` and `tests/test_upgrade.py` are in `paths` in case
  one does at the base.
- §12.2 (§31.1: it describes 0362's signed change, which made the hook timeout a constant, so it takes no new
  signature).

**How this fits with 0191** (on hold; its `paths` hold `ccp/models.py`, `ccp/prompt.py`, `ccp/upgrade.py`, both
contracts it shares with this task, `docs/spec/02-delivery.md` and all of `tests/`): it ends the grace of moved keys,
the deprecated `workers.implementer_model` arm among them, in the same docstrings and in the upgrade steps; recorded
as a clash because both rewrite those docstrings and the upgrade step's text. **With 0370**: both edit
`docs/design/allowance.md` (this task its null-park text, 0370 the three lines naming the estimate constants); recorded
as a clash, so they run one at a time, in either order.

## Scope

- **In:** the files in `paths`, at the lines above; the SPEC, §31.1:

  CURRENT (`docs/spec/02-delivery.md` at `dd76bb1c`), §12.2:
  > - A worktree made with `ccp wt create … --own-hooks` (recorded `own_hooks: true`) takes its hooks and their timeout from its own plane.json, not the caller's, so a hook naming its scripts relative to the worktree runs the head's own.

  PROPOSED:
  > - A worktree made with `ccp wt create … --own-hooks` (recorded `own_hooks: true`) takes its hooks from its
  >   own plane.json, not the caller's, so a hook naming its scripts relative to the worktree runs the head's own.

- **Out:** `ccp/config.py` (0367); reading an ended constant in one way, and the fallback literals (0370); the
  history table in `docs/ROADMAP.md`; `docs/adr/` (decision records keep the keys they decided on); ending the
  null-park branches themselves (triage `ar-20261203T013536Z-6c2a` question 1, F01).

## dod_checks

- id: `spec-01`
  story: As the operator, §12.2 says an own-hooks worktree takes only its hooks from its own plane.json.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `CCP_DEV=1 ./bin/ccp verify spec-text 0366`.
  expect: exit 0, the PROPOSED passage found.
  dry run (`dd76bb1c`): exit 1, the PROPOSED passage not found.
- id: `code-01`
  story: As a product's lead, no error, docstring, contract description, hook comment or upgrade title points me at an ended key as a setting.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nP '\(adr\.(statuses|transitions)|plane\.json task_log\.(dir|kinds)|task_log\.kinds|review_points\.file|workers\.small_estimate_minutes|architect\.drift_ratio|board\.refresh_minutes|plane\.json .gate..s cut line|the knobs .grace_tasks|either trigger|removed or made constants' -- ccp plugin/hooks contracts ':(exclude)ccp/config.py'`.
  expect: no output (git grep's exit 1).
  dry run (`dd76bb1c`): exit 0, 21 lines (the list in Context).
- id: `doc-01`
  story: As a reader of the design notes and the skills, they name the constants, not ended keys.
  setup: A checkout of the PR head (any seat).
  steps:
    1. Run `git grep -nP 'session_park_pct|board\.refresh_minutes|\b(triage_)?grace_tasks\b|are constants \(ADR-0043 D9\)' -- docs/design`.
    2. Run `git grep -n 'max_checks' -- plugin/skills`.
  expect: steps 1 and 2 each print nothing (git grep's exit 1).
  dry run (`dd76bb1c`): step 1 exit 0, 7 lines (`docs/design/allowance.md` 265 and 270, `docs/design/architect.md` 41, 42 and 97, `docs/design/board.md` 15, `docs/design/observability.md` 64); step 2 exit 0, 3 lines (two in `plugin/skills/writing-tasks/SKILL.md`, one in `plugin/skills/review-triage/SKILL.md`).

## Implementation notes

- Re-measured at `a849d873` (0370's e7d97060 since `dd76bb1c`): `code-01` 21 lines, `doc-01` 7 and 3, the same
  sites as Context lists; no test asserted any of the texts.
- Each line names the constant as ruled: by its figure (30 minutes, 5 minutes, 1.5, 90% of the limit, 1 and 2
  merges, 6 checks, 95%, `docs/delivery`, `docs/delivery/review-points.yaml`) or its code name (`ADR_DEFAULTS`,
  `TASK_LOG_DEFAULTS["kinds"]`, `ARCHITECT_DEFAULTS`, `WORKERS_DEFAULTS`, `BOARD_DEFAULTS`, `gate_limits`).
- `_check_kind`'s docstring drops "By default" with the key: the kinds are the plane's, so a refactor always
  changes no rule.
- `docs/design/observability.md`: the paragraph's opening now says the two prompt keys are removed keys (§29.3)
  and what holds instead; its later "every audit is kept, and `ccp prompt` prunes none" clause, which repeated
  that, is folded into the opening.
- §12.2 takes the PROPOSED text exactly; `verify spec-text 0366` finds it.

## Verification notes
- 2026-12-03 — verifier, PR #449 head `4011e58` (squash `f46ded8`): APPROVE. Passed: spec-01, code-01, doc-01. Gate: `scripts/gate.sh` exit 0, `ccp tasks check` exit 0, `ccp docs check` exit 0. Record: verification/0366-text-a-product-reads-stops-naming-ended-keys-as-settings-and-an-own-hooks-worktree-takes-only-its-hooks.json.

