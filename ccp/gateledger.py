"""The gate ledger's decisions, on plain values (SPEC §17.9; house rules E7, E15).

How a gate moves when the lead decides it, and what `team.sh gate status` exits with. The caller
(`scripts/observability/team.py`) finds and reads the gate record, stamps the clock, writes it and tells the
teammate; each function here takes the record (a dict) and the lead's options as values, touches no file, git,
config or process, and prints nothing. A refusal is a `QueueError` (code 2) carrying the message the caller
prints, which it turns into its own `die`.
"""
from __future__ import annotations

from typing import Any

from ccp.lib import OPERATOR_GATE_CLASSES
from ccp.queue import QueueError

# Who may be recorded as the one who decided a gate: what `--by` names, and `director` (`--by director`, after
# `ask-director`, with the grant), which is recorded as `DIRECTOR_DECIDER`.
DECIDERS = ("design_seat", "operator_via_design_seat")
DIRECTOR_DECIDER = "director_via_design_seat"


def status_code(gate: dict[str, Any]) -> int:
    """`gate status`'s exit code: 0 closed and approved (do the step), 4 refused, 3 otherwise (still waiting)."""
    if gate.get("status") == "closed" and gate.get("decision") == "approved":
        return 0
    return 4 if gate.get("decision") == "refused" else 3


def closed(gate: dict[str, Any]) -> None:
    """Refuses (exit 2) a gate that is already closed: neither a decision nor `ask-operator` reopens it."""
    if gate.get("status") == "closed":
        raise QueueError(f"gate {gate.get('escalation_id')} is already closed ({gate.get('decision')})", 2)


def ask_director(gate: dict[str, Any], has_director: bool) -> dict[str, Any]:
    """The fields `gate ask-director` sets on `gate`: `status: waiting_director` (the caller adds `updated_at`).
    Refuses (exit 2), in this order, a gate already closed, a product without a director (§2.7), a class no
    delegation covers (`OPERATOR_GATE_CLASSES`, §3.7), naming `gate ask-operator`, and a gate that is not `open`."""
    closed(gate)
    if not has_director:
        raise QueueError("this product has no director (plane.json holds no `director` block, SPEC §2.7): decide "
                         "the gate, or take it to the operator with `gate ask-operator`", 2)
    kept(gate, "forward it to the director; take it to the operator with `gate ask-operator`")
    if gate.get("status") != "open":
        raise QueueError(f"gate {gate.get('escalation_id')} is {gate.get('status')}, not open: only an open gate "
                         "goes to the director", 2)
    return {"status": "waiting_director"}


def kept(gate: dict[str, Any], then: str) -> None:
    """Refuses (exit 2) a gate whose class the operator keeps (`OPERATOR_GATE_CLASSES`, §3.7); `then` is what to do."""
    if gate.get("class") in OPERATOR_GATE_CLASSES:
        raise QueueError(f"gate {gate.get('escalation_id')} is of class {gate.get('class')}, which no delegation "
                         f"covers (SPEC §3.7): do not {then}", 2)


def by_director(gate: dict[str, Any]) -> None:
    """Refuses (exit 2) what `gate decide --by director` may not do, before the grant is read: a gate that is not
    `waiting_director` (after `gate ask-director`), and one whose class the operator keeps."""
    if gate.get("status") != "waiting_director":
        raise QueueError(f"--by director decides a gate after `gate ask-director`: gate {gate.get('escalation_id')} "
                         f"is {gate.get('status')}, not waiting_director", 2)
    kept(gate, "decide it as the director")


def decision(gate: dict[str, Any], decision: str | None, resolution: str | None, authority: str | None,
             by: str | None, grant: str | None = None) -> dict[str, Any]:
    """The fields `gate decide` sets on `gate`: `status`, `decision`, `decided_by`, `authority`, `resolution` (the
    caller adds `decided_at` and `updated_at`). `by` defaults to `operator_via_design_seat` for a gate waiting on the
    operator, else `design_seat`. Refuses (exit 2), in this order, a gate already closed, a `decision` other than
    `approved` or `refused`, no `resolution` or no `authority` (§17.9), and a `by` not in `DECIDERS`.
    With `by` `director`: the checks of `by_director`, and `grant` (the director's grant at the integration tip, which
    the caller reads) is the `authority`, none being asked of the caller; a given `authority` follows it; `decided_by`
    is `DIRECTOR_DECIDER`."""
    closed(gate)
    if decision not in ("approved", "refused"):
        raise QueueError("--decision must be approved or refused", 2)
    if by == "director":
        by_director(gate)
        if not resolution:
            raise QueueError("--resolution is required (SPEC §17.9)", 2)
        if not grant:
            raise QueueError("--by director needs the director's grant at the integration tip", 2)
        return {"status": "closed", "decision": decision, "decided_by": DIRECTOR_DECIDER,
                "authority": f"{grant}; {authority}" if authority else grant, "resolution": resolution}
    if not (resolution and authority):
        raise QueueError("--resolution and --authority are required (SPEC §17.9)", 2)
    by = by or ("operator_via_design_seat" if gate.get("status") == "waiting_operator" else "design_seat")
    if by not in DECIDERS:
        raise QueueError(f"--by must be one of {', '.join((*DECIDERS, 'director'))}", 2)
    return {"status": "closed", "decision": decision, "decided_by": by, "authority": authority,
            "resolution": resolution}
