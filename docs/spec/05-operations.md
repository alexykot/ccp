# Part V — Operations

How the plane is released and run, how credentials are kept apart, and how its own rules change.

## 29. Releases and the run checkout

ADR-0023 and ADR-0024 carry the reasons.

### 29.1 Merged is released

- Products run the plane's `main`. There is no separate stable branch and no second promotion step:
  the gate is the pull request — the suite green, an independent review, and the operator's recorded
  approval for any change to a § rule (§31.1).
- A rollback is a revert pull request on `main`, then a release (§29.2). Products run `main`; there is
  no plane pin.

### 29.2 The run checkout

- The run checkout is a clean clone of the plane that tracks `origin/main` and is moved only by
  `git pull --ff-only`. `ccp` on PATH is a link to its `bin/ccp` (`scripts/run-checkout.sh install`); the bindings and headless runs
  (`--plugin-dir`) name it. Its path is a knob (§29.5).
- No one develops in the run checkout. Development happens in the development clone and its
  worktrees, which no product runs.
- **After a merge** the plane session runs the release, which pulls the run checkout. `ccp` warns on
  stderr when the run checkout has local changes, is not on `main`, or is behind `origin/main`; a
  `ccp wt exec` child, which runs a worktree's head on purpose (§12.1), gives no such warning.
- The per-product bindings (`projects/<project_id>.yaml`) are local and gitignored in the run
  checkout; a release never loses them.
- The plane runs on Python 3.9 or newer, standard library only (`requires-python` in
  `pyproject.toml`). launchd runs the receiver and the board through `bin/ccp`, whose
  `#!/usr/bin/env python3` finds the system `python3` (3.9 on macOS), so every module imports on 3.9.
  A module with a union annotation (`int | None`) postpones annotations
  (`from __future__ import annotations`); the suite fails on one that does not, naming the module and line.

### 29.3 Compatibility across a release

A release can land while a task is in flight, so:

- Runtime formats (queue files, run records, events, reports) only gain optional fields. A change
  beyond that carries a `schema_version`, and the new code still reads the old version.
- `plane.json`'s schema only gains optional keys, except through an upgrade step (a task's `adopt`,
  §5.2) that comes with a **grace release**. During it a command that will refuse without a required
  key warns instead and behaves as before; a removed key is ignored with a warning naming it; a moved
  or merged key is still read at its old place, with a warning naming the new one, when the new place
  is unset; and `ccp upgrade status` names each step. The release that ends the grace refuses without
  the required key and no longer reads the old places. A key that becomes a constant in code is never
  dropped silently: a value other than the constant still applies, with a warning, until no bound
  product sets the key or the plane takes a proposal to keep it; the release after that removes its
  readers, and a value set later is ignored with a warning naming the key.
- A release that changes the runner's contract (its brief, or what a command expects of it) says so
  in its pull request and is followed by a runner rotation in each live product, because workers'
  prompts render per launch while the runner's brief loads at spawn.
- A plane change that would make a conforming product fail a check (a renamed generator, a tightened
  check) ships its own fix-up (a migrate or regenerate command) and names that command in its pull
  request, which is the release's note. The fix-up names its end in the plane's roadmap: it is retired,
  with any compatibility reading it serves, once no bound product's dry run changes anything. The pull
  request template asks whether the change breaks conforming products.
- Every release checks the bound products: `scripts/run-checkout.sh update` runs the new
  `ccp docs check`, `ccp tasks check` and, when the product's `plane.json` has an `adr` block,
  `ccp adr check` on each binding's integration branch (`origin/<branch>` as the product last
  fetched it, else its local branch) in a temporary clone. A branch without
  `docs/delivery/plane.json` (a product that has not adopted `ccp`) is not checked. It prints each
  product as clean or stale, with the checks that failed and their output, and records in each product's queue an `upgrade` notice (§3.6) listing the `adopt` steps of the release's tasks that the product has not taken (`ccp upgrade status`), or none when there are none. It writes nothing to a product's repository and does not fail the release. The plane session tells a stale product's lead.
- `ccp upgrade notes [--since <commit>]` lists the plane's tasks merged since that commit (default: the previous release of the run checkout), each with its title, its `adopt` step and the proposals it answers. `ccp upgrade status`, run in a product, lists each `adopt` step of a merged plane task that the product's plane.json, binding and `.claude/settings.json` do not show taken, with the task, whether the step is `required` or `optional`, the product's own proposal for it when there is one, and the change to make, and names the plane checkout's commit it read; plane.json `upgrade.declined` (task ids, each with a reason) leaves a step out; `upgrade.taken` (task ids, each with a reason) leaves out a step the product took in a way the command cannot see, and `ccp upgrade status` lists it under `taken` with its reason. `ccp upgrade decline <task> --reason R` and `ccp upgrade take <task> --reason R` write those entries (each removing the task from the other), and `ccp upgrade status` lists under `detected` each step it found taken in the product's files. `ccp plane built <proposal> --task <id>` closes an accepted proposal as built by a merged task and copies the task's `adopt` step into the proposal's record, which `ccp plane list` shows.
- `ccp sandbox create [DIR] [-- <ccp init options>]` makes a throwaway adopted product for end-to-end checks of init, adoption, close and upgrade: under `DIR` (default a new temporary directory, refused when it exists and is not empty) a git repository with one commit, `ccp init` run there with the options given and its binding and queue written inside `DIR`, never in the installation's bindings directory (§8.3), what init wrote committed, and a marker file. It prints JSON: `root`, `binding`, `queue_root` and `env`, the `PROJECT_YAML` and `QUEUE_ROOT` lines that point `ccp` at the sandbox. It refuses (exit 2) `--queue-root` and the init flags that adopt nothing, and removes what it made when init fails. `ccp sandbox remove DIR` removes a directory holding the marker and refuses (exit 2) any other. Under the test fence (`tests/__init__.py`, `CCP_SANDBOX_ROOT`) `create` works only below the fence's temporary root. Inside a sandbox (a directory whose main checkout sits beside the marker), `ccp init`, `--force` or not, and every other command use the sandbox's binding and queue: `CCP_BINDINGS_DIR` is replaced by the sandbox's own, an exported `PROJECT_YAML` or a `QUEUE_ROOT` or `--queue-root` naming a path outside it is refused (exit 2), and nothing is written to the installation's bindings directory or the default queue directory (§8.3). `ccp notify fire <trigger> [--task ID] [--id ID] [--reason R]` fires a test notice there as a step would (§3.6), and is refused outside a sandbox.

### 29.4 `ccp` on PATH

- Templates, briefs, prompts and product docs say `ccp`, never a path to the plane. `ccp prompt` and
  the agent definitions do not print the plane's path.
- `.control-plane/` and the old `vendor` command are retired: no product carries a vendored copy of
  the plane.

### 29.5 Knobs

| Knob | Default |
|---|---|
| The run checkout's path (`CCP_RUN_CHECKOUT`) | `control-plane-run` beside the development clone |
| The prefix of the plane's launchd labels (`CCP_LAUNCHD_PREFIX`) | `dev.ccp` (`<prefix>.control-plane.otel`, `<prefix>.control-plane.board.<project_id>`) |
| A product's marketplace `autoUpdate` | `true`; a product may set `autoUpdate: false` and update the plugin by hand |

## 30. Security: keys and wallets

ADR-0026 carries the reasons.

### 30.1 Credential checks

- The product declares its credential checks as `plane.json` `auth_check.probes` (`[{id, cmd}]`;
  exit 0 means the credential works; a probe never prints a secret). They run before each new task.
- `ccp tasks claim` runs the probes before each new task and refuses with exit 8 when one fails: no
  task is taken, the claim fires the operator's `blocker` notice with the reason `reauth` (§3.6), and
  the runner raises it to the lead as a `reauth` gate. `ccp auth check` runs them on demand.
- The status is kept in the runtime `auth/status.json`; a probe's output is withheld when it looks
  like a credential.
- An expired credential sets `waiting_on=reauth`, raised to the lead.
- The plane checks only what a product's probes check, so a product's probes should cover both the
  Claude login (valid) **and** forbidden ambient API keys (absent from the checked shell and the
  `launchctl` environment). An ambient key present means `degraded` (or delivery launches fail) until
  it is cleared; it is never "auth OK for implement".

### 30.2 Two wallets

| Wallet | Pays for | Allowed |
|---|---|---|
| **Prepaid Claude allowance** (CLI login / subscription quota) | The runner's workers: the implementer and the PR it opens, the clean review, fix loops, the verifier | **Development only** |
| **API credits** (`ANTHROPIC_API_KEY` and similar) | The product's own runtime model calls (app, staging) | **Product only** — never Claude Code or `claude -p` |

### 30.3 No ambient keys

- Product API keys never live in the user's `launchctl` environment, login-shell exports, or any
  ambient environment that agent shells inherit. They reach the product only through process
  configuration the product loads (for example an app's `.env`), never exported for the whole user
  session.
- **Launch hygiene.** Before every Claude Code launch, the plane strips `ANTHROPIC_API_KEY`,
  `CLAUDE_API_KEY`, `ANTHROPIC_AUTH_TOKEN` (and equivalents) from that process's environment, so the
  CLI uses the prepaid login. Automation never relies on an interactive "use custom API key?" prompt.
- **Misuse, or credit running low on the API pool during CLI work:** set `waiting_on=quota` (or
  `operator_decision`), stop retrying, and raise it to the lead as a gate, without secrets.

## 31. Governance: SPEC changes, ADRs and tool proposals

### 31.1 Changing the SPEC

A change that adds, changes or retires a § rule reaches `main` as a pull request, never as a direct
push, and merges only with the operator's approval recorded in the pull request. The PR body names
the decision it implements (the operator's words and the date) and, for each changed rule, the
text it replaces. ADR-0024 and ADR-0030 carry the reasons.

Except as follows. Text that only describes what an accepted task delivers (its own feature, including
a knob it adds with a neutral default), and corrections limited to passages the task's change makes
false, need no approval of their own: the task's acceptance (an operator ruling, an accepted proposal
or ADR, or a plan the operator approved) is the approval, provided it describes that feature. The PR
body cites it and quotes the text each edit replaces. Text that adds a § rule is not description: a
new rule the acceptance does not describe, or a change to an existing rule it does not name, still
waits for the operator's approval.

### 31.2 ADRs

Standing decisions are ADRs in the format of §6.

### 31.3 No local automation

This rule is in every seat brief and in the plugin's orientation (§9).

- **No seat writes an executable file to automate a plane step**, whether in the queue, the product or
  anywhere else. Product helpers belong in the product repository, reviewed as product code, and are
  called through an env hook (§12) or `reconcile.hooks`.
- There is **no settings deny** on the queue's `scripts/`.
- **Checks:**
  - The board warns of an unknown or drifted file in `QUEUE_ROOT/scripts/`.
  - `ccp tasks claim` prints the same warning on stderr, so the runner sees it on its next task.
  - `ccp plane check` lists the files in `QUEUE_ROOT/scripts/` that are not the plane's copy
    (`scripts`) and each top-level entry of the queue the plane does not keep (`root`, a directory once,
    with a trailing `/`), and exits 1 when either list is non-empty; a byte-identical copy of a plane
    script, an atomic write's
    `*.tmp`, and the `.DS_Store` macOS Finder drops in a folder, are not listed.
    `ccp plane check --archive` moves every entry it lists to
    `QUEUE_ROOT/_legacy/<YYYY-MM-DD>/<its path relative to QUEUE_ROOT>`,
    the date in UTC, and never deletes or overwrites: an entry whose target already exists stays where
    it is, listed under `not_moved` with the reason. When anything moved or failed to move, it records
    the archive in the ledger as `plane`/`archived` (§23.2). It then checks again and exits as the
    check does.
    `ccp init` on a queue holding such entries warns with their count and `ccp plane check --archive`,
    and moves nothing.

### 31.4 Proposing a tool

- **Plane or product? Decide before proposing.** A need belongs to the plane only if **any product
  would need it, whatever its language, domain or conventions**: the delivery mechanisms the plane
  owns (lifecycle, queue, records, gates, prompts, and the formats of §5–§7). Everything else is
  product work: built in the product repository, reviewed as product code, wired in through
  `docs.checks` (§21), an env hook (§12), `architect.checks` (§20) or `reconcile.hooks`, and written
  as a product task by the product's lead. **It is never a plane proposal.**
  - *Plane:* a lease or claim rule every runner hits; a field a verdict record cannot express for
    any product; a gate or prompt step every task goes through; a check over a plane-owned format.
  - *Product:* a lint over the product's own writing conventions; a tool over its data, stores or
    domain; a prover for its language; a check over its own directory layout or runtime files.
- **When a seat needs a plane tool `ccp` does not have, or a change to one, it proposes it:**
  `ccp plane propose --need "…" --generic "<why any product needs this>" [--task <id>] [--workaround "…"] [--frequency per-task|per-run|once]`.
  `ccp` refuses a proposal without `--generic`. This appends to `QUEUE_ROOT/plane/proposals.jsonl`
  and emits `plane/proposed`.
- Until the tool exists, the seat does the step by hand and records each repeat with
  `ccp plane propose --again <id>`, so the cost shows.
- A proposal untriaged for 7 days is flagged: `ccp plane list` and the board mark it `stale`. Its age
  counts from its last `--again` or its creation, whichever is later.

### 31.5 Triage

- **The plane session triages.** The session that develops the plane reviews each proposal, takes the
  decision to the operator where it needs them, and records it itself with
  `ccp plane triage <id> --accept|--merge-into <id>|--decline --reason "…"`, whose actor is
  `plane-session` (a non-seat actor beside `operator` and `system`).
- The triage — its row in `plane/proposals.jsonl` and its `plane/triaged` event — is the one write a
  plane session makes to a product's queue.
- An accepted proposal becomes plane work. Anything that changes a § rule goes to the operator
  (§31.1).
- The product's lead is told the decisions and what changes for the product; it does not record them.
