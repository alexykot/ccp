"""The director seat (SPEC §2.7, §3.7): what judges a task, read as committed at a revision or at the integration tip,
and the lead's and the director's session names.

The grant that holds is plane.json's `director` block at the integration tip, never a task's branch or the shared
checkout's working copy, and every scope check reads all its inputs there (§3.7): the block, `spec_paths`,
`adr.dir`, the ADRs' frontmatter, and the task's `review_point`, `paths` and `adr_refs`. `at_rev` reads them at a
revision, from the git objects only; `at_tip` at the integration tip, through the one resolver
(`queue.integration_tip`).
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ccp import adr, config, lib, queue, refs, tasklog
from ccp.config import Config
from ccp.queue import QueueError

# §3.7: the ADR frontmatter keys a scope check reads; the list-valued ones are read as lists.
ADR_KEYS = ("status", "deciders", "amends", "supersedes", "superseded_by", "review_points", "decisions")
ADR_LIST_KEYS = ("amends", "supersedes", "superseded_by", "review_points", "decisions")
# §3.7: the task frontmatter keys a scope check reads; the list-valued ones are read as lists.
TASK_KEYS = ("review_point", "paths", "adr_refs")
TASK_LIST_KEYS = ("paths", "adr_refs")


def session_names(project_id: str) -> dict[str, str]:
    """§2.7: the lead's and the director's session names, the one place they are formed."""
    return {"lead": f"{project_id}-lead", "director": f"{project_id}-director"}


def _list(v: Any) -> list[str]:
    """A frontmatter value read as a list: a list as it is, a scalar as one item, empty or absent as none."""
    return [str(x) for x in v] if isinstance(v, list) else ([] if v in (None, "") else [str(v)])


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def _blobs(root: Path, sha: str, rels: list[str]) -> dict[str, str]:
    """Each file's text at `sha` (one `git cat-file --batch`), by path; a path that is no file there is left out."""
    if not rels:
        return {}
    r = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"],
                       input="".join(f"{sha}:{p}\n" for p in rels).encode(), capture_output=True)
    if r.returncode != 0:
        return {}
    out: dict[str, str] = {}
    buf, i = r.stdout, 0
    for rel in rels:
        nl = buf.find(b"\n", i)
        if nl == -1:
            break
        head = buf[i:nl].split()
        i = nl + 1
        if len(head) == 3 and head[2].isdigit():
            n = int(head[2])
            if head[1] == b"blob":
                out[rel] = buf[i:i + n].decode("utf-8", "replace")
            i += n + 1
    return out


def _adrs_at(root: Path, sha: str, adr_dir: str, ids: refs.Ids) -> dict[int, dict[str, Any]]:
    """Each ADR under `adr_dir` at `sha`, by number: its `ADR_KEYS` (absent: None; the list-valued ones as lists).
    An ADR whose frontmatter does not parse holds every key as None (`ccp adr check` names it)."""
    listed = _git(root, "ls-tree", "-r", "--name-only", sha, "--", adr_dir.rstrip("/") or ".")
    names = sorted(n for n in listed.stdout.splitlines() if ids.adr_file_re.match(Path(n).name)) \
        if listed.returncode == 0 else []
    texts = _blobs(root, sha, names)
    out: dict[int, dict[str, Any]] = {}
    for name in names:
        num = int(ids.adr_file_re.match(Path(name).name).group(1))
        try:
            fm = adr.split(texts.get(name, "").replace("\r\n", "\n"))[0]
            meta = adr.parse(fm) if fm is not None else {}
        except adr.ParseError:
            meta = {}
        out.setdefault(num, {k: (_list(meta.get(k)) if k in ADR_LIST_KEYS else meta.get(k))
                             if k in meta else None for k in ADR_KEYS})
    return out


@dataclass(frozen=True)
class ScopeInputs:
    """§3.7: what judges a task, as committed at `sha`: the `director` block (None without one), `spec_paths`,
    `adr.dir` (None without an `adr` block, and then no ADRs), each ADR's frontmatter keys by number, and through
    `task` a task file's keys. Read from the git objects at `sha`, never the working copy."""

    root: Path
    sha: str
    director: dict[str, Any] | None
    spec_paths: tuple[str, ...]
    adr_dir: str | None
    adrs: dict[int, dict[str, Any]] = field(default_factory=dict)
    tasks_dir: str = "docs/delivery/tasks"
    ids: refs.Ids = refs.DEFAULT

    def task(self, task_id: str) -> dict[str, Any] | None:
        """The task file `<tasks_dir>/<task_id>.md` at `sha`: its `TASK_KEYS` (`review_point` a string or None,
        `paths` and `adr_refs` lists); None when it is not there."""
        text = _blobs(self.root, self.sha, [f"{self.tasks_dir}/{task_id}.md"]).get(f"{self.tasks_dir}/{task_id}.md")
        if text is None:
            return None
        fm = tasklog.frontmatter(text.replace("\r\n", "\n"))
        return {"review_point": str(fm.get("review_point") or "") or None,
                **{k: _list(fm.get(k)) for k in TASK_LIST_KEYS}}


def at_rev(cfg: Config, rev: str) -> ScopeInputs:
    """§3.7: what judges a task as committed at `rev` in `cfg.root`'s repository, plane.json loaded there
    (`config.load_at`; ConfigError when it does not load). A `rev` that does not resolve to a commit raises
    QueueError, exit 3: nothing can be judged."""
    r = _git(cfg.root, "rev-parse", "--verify", "-q", f"{rev}^{{commit}}")
    sha = r.stdout.strip()
    if r.returncode != 0 or not sha:
        raise QueueError(f"{rev} does not resolve to a commit here: the director's grant cannot be read "
                         "(SPEC §3.7)", 3)
    at = config.load_at(cfg.root, sha)
    if at is None:  # no plane.json at that commit: no block, the defaults
        return ScopeInputs(cfg.root, sha, None, config.SPEC_PATHS_DEFAULT, None, {}, cfg.rel(cfg.tasks_dir),
                           refs.ids(cfg))
    adr_dir = str(at.adr["dir"]) if at.adr is not None else None
    ids = refs.ids(at)
    adrs = _adrs_at(cfg.root, sha, adr_dir, ids) if adr_dir is not None else {}
    return ScopeInputs(cfg.root, sha, at.director, tuple(at.spec_paths), adr_dir, adrs, cfg.rel(cfg.tasks_dir), ids)


def at_tip(cfg: Config, *, fetch: bool = True, queue_root: Path | None = None) -> ScopeInputs:
    """§3.7: `at_rev` at the integration tip, `origin/<integration branch>` of the binding at QUEUE_ROOT (or at
    `queue_root`, when the caller has it), fetched first unless `fetch` is false (a hook or the board reads the
    last-fetched ref). No tip (the fetch failed, or the ref does not resolve) raises QueueError, exit 3."""
    integ = queue.integration_branch(queue_root or queue.root())
    tip = queue.integration_tip(cfg, integ, fetch=fetch)
    if not tip:
        why = "could not be fetched" if tip is None else "does not resolve"
        raise QueueError(f"no integration tip: origin/{integ} {why}, so the director's grant cannot be read "
                         "(SPEC §3.7); fetch it and run this again", 3)
    return at_rev(cfg, tip)


def product(q: Path) -> Config | None:
    """The loaded plane.json of the product the binding at queue `q` names, or None when it names none. A plane.json
    that does not load raises QueueError, exit 2: whether the product has a director cannot be told."""
    try:
        return lib.product_config(q, strict=True)
    except Exception as e:  # noqa: BLE001  (a ConfigError or an unreadable file: the same refusal)
        raise QueueError(f"the product's plane.json does not load ({e}): whether it has a director cannot be "
                         "told", 2) from e


def has_director(q: Path) -> bool:
    """§2.7: the product of queue `q` has a director: its plane.json holds a `director` block."""
    cfg = product(q)
    return cfg is not None and cfg.director is not None


def grant_for(q: Path, key: str) -> str:
    """§3.7, D6a: the grant that lets the director use the authority `key` (`gates`, `spec_answers`) in the product
    of queue `q`: the `director` block at the integration tip must have it on. No tip raises QueueError, exit 3; no
    block or the authority off raises QueueError, exit 2, naming `director.<key>`."""
    cfg = product(q)
    if cfg is None:
        raise QueueError(f"no product here (the binding names none): director.{key} cannot be read (SPEC §3.7)", 2)
    at = at_tip(cfg, queue_root=q)
    block = at.director
    if block is None or block.get(key) is not True:
        raise QueueError(f"director.{key} is not on in plane.json at the integration tip ({at.sha[:12]}): the "
                         "director's grant does not cover it (SPEC §3.7)", 2)
    return str(block["grant"])


# ----------------------------------------------------------------------------- what a delegated sign-off needs

def delegated(sign_off: dict[str, Any]) -> bool:
    """§3.5: whether a recorded sign-off (a `queue.sign_offs` entry) is the director's, given within its delegation:
    it carries `delegated_from`, or it was recorded `--by director` (the one spelling, §3.5)."""
    return bool(sign_off.get("delegated_from")) or str(sign_off.get("by") or "").strip().lower() == "director"


def names_spec(inp: ScopeInputs, path: str) -> bool:
    """§3.5: whether `path` names a SPEC file at `inp` (an entry of its `spec_paths`, or under one ending in `/`)."""
    return tasklog._names_spec(path, list(inp.spec_paths))


def spec_changing(inp: ScopeInputs, task: dict[str, Any], files: tuple[str, ...] | list[str] = (),
                  beyond: bool = False) -> list[str]:
    """§3.7, ADR-0047 L6: what shows that the task's text changes the SPEC, [] when nothing does: a `paths` entry that
    names a `spec_paths` entry; with the PR's changed `files`, one that does; with `beyond`, the latest verdict
    listing `spec_beyond_intent`."""
    out = [f"paths {p}" for p in task["paths"] if names_spec(inp, str(p))]
    out += [f"diff {f}" for f in files if names_spec(inp, str(f))]
    return out + (["the verdict's spec_beyond_intent"] if beyond else [])


def cited_adrs(inp: ScopeInputs, task: dict[str, Any]) -> list[tuple[int, dict[str, Any], bool]]:
    """The ADRs at `inp` that the task's `adr_refs` name, one tuple per ref that names one: its number, its keys, and
    whether the ref cites one of its decisions (not the ADR whole, or a section)."""
    out: list[tuple[int, dict[str, Any], bool]] = []
    for ref in task["adr_refs"]:
        r = inp.ids.parse_adr_ref(ref)
        if r is not None and r.number in inp.adrs:
            out.append((r.number, inp.adrs[r.number], r.decision is not None))
    return out


def operator_adr_cited(inp: ScopeInputs, task: dict[str, Any]) -> bool:
    """§3.7, ADR-0047 L1, L6: whether the task's `adr_refs` cite a decision of an `accepted` ADR whose `deciders` is not
    `director (delegated)`. A ref to the ADR whole, or to a section, cites no decision."""
    return any(dec and str(meta.get("status") or "").strip().lower() == "accepted" and adr.operator_accepted(meta)
               for _, meta, dec in cited_adrs(inp, task))


def grant_gap(inp: ScopeInputs, tid: str, stage: str, files: tuple[str, ...] | list[str] = (),
              beyond: bool = False) -> str | None:
    """§3.5, §3.7: why the grant at `inp` (the integration tip) does not cover the director's sign-off at `stage` on task
    `tid`, naming the key, or None when it does: no `director` block; `director.sign_off` without the stage;
    `director.review_points`, when set, without the task's review point; SPEC-changing text (`spec_changing`)
    whose `adr_refs` cite no operator-accepted decision (`operator_adr_cited`). `files` and `beyond` are what a
    build sign-off and close add to the task's `paths`."""
    d = inp.director
    if d is None:
        return "plane.json has no `director` block at the integration tip"
    if stage not in (d.get("sign_off") or []):
        return f"`director.sign_off` does not list {stage} (it lists {', '.join(d.get('sign_off') or []) or 'none'})"
    task = inp.task(tid)
    if task is None:
        return (f"{tid} is not in the task log at the integration tip, so its review_point, paths and adr_refs "
                "cannot be read")
    points = d.get("review_points") or []
    if points and task["review_point"] not in points:
        return (f"`director.review_points` ({', '.join(points)}) does not name the task's review_point "
                f"({task['review_point'] or 'none'})")
    if (shown := spec_changing(inp, task, files, beyond)) and not operator_adr_cited(inp, task):
        return (f"the task changes SPEC text ({'; '.join(shown[:3])}) and its `adr_refs` cite no decision of an "
                "ADR the operator accepted (`deciders` not `director (delegated)`)")
    return None


# ----------------------------------------------------------------------------- what judges a task, between revisions

def _decision_states(meta: dict[str, Any]) -> dict[str, str]:
    """An ADR's frontmatter `decisions` as {decision id: state}; an entry that does not parse is left out."""
    out: dict[str, str] = {}
    for d in meta.get("decisions") or []:
        got = adr.parse_decision(d)
        if got:
            out[got["id"]] = got["state"]
    return out


def judging_changes(old: ScopeInputs, new: ScopeInputs) -> list[str]:
    """§3.7, ADR-0047 L2: each change between two revisions that changes what judges a task, named by its key, in this
    order: `director` (the block), `spec_paths`, `adr.dir`; then, per ADR by number, an existing ADR's `status`,
    `deciders`, `amends`, `supersedes` or `review_points` (`ADR <n> <key>`), an added `retired` entry in, or a set
    `superseded_by` on, one that `adr.operator_accepted` holds (`ADR <n> decisions retired D<id>`, `ADR <n>
    superseded_by`), and an added ADR whose `status` is not `proposed` (`ADR <n> added as <status>`). A decision
    moved to `built` is not a change, and neither is a list in another order."""
    out = [k for k, a, b in (("director", old.director, new.director),
                             ("spec_paths", sorted(old.spec_paths), sorted(new.spec_paths)),
                             ("adr.dir", old.adr_dir, new.adr_dir)) if a != b]
    for n in sorted(new.adrs):
        b = new.adrs[n]
        a = old.adrs.get(n)
        if a is None:
            status = str(b.get("status") or "").strip().lower()
            if status != "proposed":
                out.append(f"ADR {n} added as {status or 'no status'}")
            continue
        for key in ("status", "deciders", "amends", "supersedes", "review_points"):
            x, y = a.get(key), b.get(key)
            if (sorted(x or []) != sorted(y or [])) if key in ADR_LIST_KEYS else (x != y):
                out.append(f"ADR {n} {key}")
        if adr.operator_accepted(a):
            was, now = _decision_states(a), _decision_states(b)
            out += [f"ADR {n} decisions retired D{d}" for d, st in now.items()
                    if st == "retired" and was.get(d) != "retired"]
            if set(b.get("superseded_by") or []) - set(a.get("superseded_by") or []):
                out.append(f"ADR {n} superseded_by")
    return out


def close_refusals(old: ScopeInputs, new: ScopeInputs, tip: ScopeInputs, tid: str,
                   signs: dict[str, dict[str, Any]], files: list[str]) -> list[str]:
    """§3.5, §3.7, ADR-0047 D4: why close refuses the task's PR in a product with a director: what it changes of what
    judges it (`judging_changes(old, new)`: `old` the revision the PR branched from, the tip when its head holds
    it, `new` the PR head), the `director` block, `spec_paths` or `adr.dir` without a `brief` sign-off the operator
    gave, any other change it names, and a diff over a `spec_paths` entry on delegated authority with neither an
    operator sign-off nor an operator-accepted ADR cited. `signs` are the task's sign-offs that hold
    (`queue.sign_offs`), `files` the PR's changed paths; the task's `adr_refs` and the ADRs are read at `tip`."""
    out: list[str] = []
    changes = judging_changes(old, new)
    operator_signed = {s for s, v in signs.items() if not delegated(v)}
    block = [c for c in changes if c in ("director", "spec_paths", "adr.dir")]
    if block and "brief" not in operator_signed:
        out.append(f"the PR changes {', '.join(f'`{c}`' for c in block)}, which judges what a director may sign, and "
                   f"{tid} carries no `brief` sign-off the operator gave (a director's does not count)")
    out += [f"the PR changes {c}: that changes only on the lead's record path, never in a task"
            for c in changes if c not in ("director", "spec_paths", "adr.dir")]
    task = tip.task(tid)
    if task is not None and any(names_spec(tip, f) for f in files):
        cited = cited_adrs(tip, task)
        delegated_adrs = bool(cited) and not any(adr.operator_accepted(m) for _, m, _ in cited)
        if (any(delegated(v) for v in signs.values()) or delegated_adrs) and not operator_signed \
                and not operator_adr_cited(tip, task):
            out.append("the PR's diff touches a SPEC file (`spec_paths`) on delegated authority, and the task has no "
                       "sign-off the operator gave and cites no decision of an ADR the operator accepted")
    return out
