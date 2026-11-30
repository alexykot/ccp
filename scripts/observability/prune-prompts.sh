#!/usr/bin/env bash
# prune-prompts.sh — prune prompt audits on demand. Every prompt audit is kept (SPEC §23.8) unless pruned here.
# The candidates are `ccp.promptaudit.prune_candidates`: audit files only, aged by the UTC stamp in their name.

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"

usage() {
  cat <<'EOF'
Usage:
  prune-prompts.sh [--older-than-days N] [--keep-last N] [--apply]

Every prompt audit is kept (SPEC §23.8); this script prunes on demand.
Only audit files (<UTC>_<phase>.json) are candidates, aged by the UTC stamp in their name, not by mtime.

Safety:
  - Refuses to delete unless PRUNE_PROMPTS=1 AND --apply
  - Default mode is --dry-run (prints what would be removed)
  - Never touches events.jsonl / product git

Options:
  --older-than-days N   candidates stamped more than N days ago
  --keep-last N         keep newest N audits per task_id, by stamp (default: keep all)
  --apply               actually delete (still requires PRUNE_PROMPTS=1)
  -h, --help

Env:
  QUEUE_ROOT        required
  PRUNE_PROMPTS=1   required to delete
EOF
}

OLDER=""
KEEP=""
APPLY=0

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

while [[ $# -gt 0 ]]; do
  case "$1" in
    --older-than-days) OLDER="${2:-}"; shift 2 ;;
    --keep-last) KEEP="${2:-}"; shift 2 ;;
    --apply) APPLY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "prune-prompts: unknown arg $1" >&2; usage >&2; exit 2 ;;
  esac
done

QUEUE_ROOT="${QUEUE_ROOT:?set QUEUE_ROOT to live queue dir outside product git}"
PROMPT_ROOT="${QUEUE_ROOT}/prompts"

if [[ ! -d "$PROMPT_ROOT" ]]; then
  echo "prune-prompts: no $PROMPT_ROOT (nothing to do)"
  exit 0
fi

if [[ -z "$OLDER" && -z "$KEEP" ]]; then
  echo "prune-prompts: nothing selected (every audit is kept unless pruned here: SPEC §23.8)."
  echo "prune-prompts: pass --older-than-days N and/or --keep-last N to list candidates."
  echo "prune-prompts: deletion requires PRUNE_PROMPTS=1 and --apply."
  exit 0
fi

export QUEUE_ROOT OLDER KEEP APPLY
export PRUNE_PROMPTS="${PRUNE_PROMPTS:-}"
export PYTHONPATH="$HERE/../..${PYTHONPATH:+:$PYTHONPATH}"

python3 <<'PY'
import os
from datetime import datetime, timezone
from pathlib import Path

from ccp import promptaudit

root = Path(os.environ["QUEUE_ROOT"]).expanduser() / "prompts"
older = os.environ.get("OLDER") or ""
keep = os.environ.get("KEEP") or ""
apply = os.environ.get("APPLY") == "1"
allow = os.environ.get("PRUNE_PROMPTS") == "1"

files = sorted(p for p in root.rglob("*.json") if p.is_file())
candidates = promptaudit.prune_candidates(files, int(older) if older else None, int(keep) if keep else None,
                                          datetime.now(timezone.utc))

if not candidates:
    print("prune-prompts: no candidates")
    raise SystemExit(0)

print(f"prune-prompts: {len(candidates)} candidate(s)")
for p in candidates:
    print(f"  {p}")

if not apply:
    print("prune-prompts: dry-run (pass --apply and PRUNE_PROMPTS=1 to delete)")
    raise SystemExit(0)
if not allow:
    print("prune-prompts: refusing delete — set PRUNE_PROMPTS=1 (default off)", flush=True)
    raise SystemExit(2)

for p in candidates:
    p.unlink()
    print(f"prune-prompts: removed {p}")
PY
