"""A prompt audit written (SPEC §23.8): the one function every seat that launches or sends a prompt calls,
`ccp prompt`, the architect, the estimator and the team host's runner spawn and scope audits. It runs
`scripts/observability/write-prompt-audit.sh`, the writer, and returns the audit's `prompt_ref`. `prune_candidates`
is the audits an on-demand prune (`scripts/observability/prune-prompts.sh`) lists."""
from __future__ import annotations

import json
import os
import re
import subprocess
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ccp.queue import OBS, QueueError

WRITER = OBS / "write-prompt-audit.sh"
AUDIT_RE = re.compile(r"^(\d{8}T\d{6}Z)_.+\.json$")  # §23.8: prompts/<task_id>/<UTC>_<phase>.json
STAMP_FORMAT = "%Y%m%dT%H%M%SZ"


def write(q: Path, *, task_id: str, phase: str, argv: list[str],
          prompt: str | None = None, prompt_file: Path | str | None = None, **fields: str | None) -> str:
    """The audit's `prompt_ref`, the writer's last stdout line, under the queue `q`. The prompt is `prompt`, sent on
    stdin, or the file `prompt_file`; `argv` is what the seat launched or sent. Each `fields` entry that is not None
    is the writer's option of that name (`project_id` is `--project-id`). The writer replaces an `argv` entry that is
    the prompt with `<prompt>` and keeps no prompt text (§23.8). A writer that fails raises
    `QueueError("write-prompt-audit failed: <stderr>")`."""
    if (prompt is None) == (prompt_file is None):
        raise ValueError("write takes the prompt or a prompt file, one of them")
    cmd = ["bash", str(WRITER), "--task-id", task_id, "--phase", phase,
           "--prompt-file", "-" if prompt_file is None else str(prompt_file), "--argv", json.dumps(argv)]
    for name, value in fields.items():
        if value is not None:
            cmd += [f"--{name.replace('_', '-')}", str(value)]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, env={**os.environ, "QUEUE_ROOT": str(q)})
    if r.returncode != 0:
        raise QueueError(f"write-prompt-audit failed: {r.stderr.strip()}", 1)
    out = r.stdout.strip().splitlines()
    return out[-1].strip() if out else ""


def stamp(path: Path | str) -> datetime | None:
    """The UTC time in an audit's file name, or None when the name is no audit's (the rendered prompts and env files
    beside the audits, a name whose stamp is no date)."""
    m = AUDIT_RE.match(Path(path).name)
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), STAMP_FORMAT).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def prune_candidates(paths: Iterable[Path | str], older_than_days: int | None, keep_last: int | None,
                     now: datetime) -> list[Path]:
    """§23.8: the audits among `paths` an on-demand prune removes, on plain values (no file is read; `now` is the
    clock). Only a name the audit stamp pattern matches counts, and its age and its order come from that stamp, not
    from the file's mtime (a copied queue rewrites mtimes): an audit is a candidate when its stamp is older than
    `older_than_days` days before `now`, or when it is past the newest `keep_last` of its task directory (its parent).
    None for either selects nothing by it. Newest first within a directory, directories in name order."""
    audits = [(Path(p), at) for p in paths if (at := stamp(p)) is not None]
    gone: dict[Path, None] = {}
    if older_than_days is not None:
        cutoff = now - timedelta(days=older_than_days)
        for p, at in sorted(audits, key=lambda x: str(x[0])):
            if at < cutoff:
                gone[p] = None
    if keep_last is not None:
        by_dir: dict[Path, list[tuple[Path, datetime]]] = {}
        for p, at in audits:
            by_dir.setdefault(p.parent, []).append((p, at))
        for d in sorted(by_dir):
            newest_first = sorted(by_dir[d], key=lambda x: (x[1], x[0].name), reverse=True)
            for p, _ in newest_first[keep_last:]:
                gone[p] = None
    return list(gone)
