"""The gate ledger's decisions, on plain values (SPEC §17.9; house rules E7, E15).

How a gate moves when the lead decides it, and what `team.sh gate status` exits with. The caller
(`scripts/observability/team.py`) finds and reads the gate record, stamps the clock, writes it and tells the
teammate; each function here takes the record (a dict) and the lead's options as values, touches no file, git,
config or process, and prints nothing. A refusal is a `QueueError` (code 2) carrying the message the caller
prints, which it turns into its own `die`.
"""
from __future__ import annotations

from typing import Any

from ccp.queue import QueueError

# Who may be recorded as the one who decided a gate.
DECIDERS = ("design_seat", "operator_via_design_seat")


def status_code(gate: dict[str, Any]) -> int:
    """`gate status`'s exit code: 0 closed and approved (do the step), 4 refused, 3 otherwise (still waiting)."""
    if gate.get("status") == "closed" and gate.get("decision") == "approved":
        return 0
    return 4 if gate.get("decision") == "refused" else 3


def closed(gate: dict[str, Any]) -> None:
    """Refuses (exit 2) a gate that is already closed: neither a decision nor `ask-operator` reopens it."""
    if gate.get("status") == "closed":
        raise QueueError(f"gate {gate.get('escalation_id')} is already closed ({gate.get('decision')})", 2)


def decision(gate: dict[str, Any], decision: str | None, resolution: str | None, authority: str | None,
             by: str | None) -> dict[str, Any]:
    """The fields `gate decide` sets on `gate`: `status`, `decision`, `decided_by`, `authority`, `resolution` (the
    caller adds `decided_at` and `updated_at`). `by` defaults to `operator_via_design_seat` for a gate waiting on the
    operator, else `design_seat`. Refuses (exit 2), in this order, a gate already closed, a `decision` other than
    `approved` or `refused`, no `resolution` or no `authority` (§17.9), and a `by` not in `DECIDERS`."""
    closed(gate)
    if decision not in ("approved", "refused"):
        raise QueueError("--decision must be approved or refused", 2)
    if not (resolution and authority):
        raise QueueError("--resolution and --authority are required (SPEC §17.9)", 2)
    by = by or ("operator_via_design_seat" if gate.get("status") == "waiting_operator" else "design_seat")
    if by not in DECIDERS:
        raise QueueError(f"--by must be one of {', '.join(DECIDERS)}", 2)
    return {"status": "closed", "decision": decision, "decided_by": by, "authority": authority,
            "resolution": resolution}
