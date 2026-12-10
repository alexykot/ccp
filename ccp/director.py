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
        return ScopeInputs(cfg.root, sha, None, config.SPEC_PATHS_DEFAULT, None, {}, cfg.rel(cfg.tasks_dir))
    adr_dir = str(at.adr["dir"]) if at.adr is not None else None
    adrs = _adrs_at(cfg.root, sha, adr_dir, refs.ids(at)) if adr_dir is not None else {}
    return ScopeInputs(cfg.root, sha, at.director, tuple(at.spec_paths), adr_dir, adrs, cfg.rel(cfg.tasks_dir))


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
