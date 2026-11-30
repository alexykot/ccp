"""SPEC §17.9: a gate's decision and its status exit code (`ccp/gateledger.py`), each branch on plain values: no
fixture repo, no `team.sh`."""
from __future__ import annotations

import unittest

from ccp import gateledger as gl
from ccp.queue import QueueError


def gate(status="open", decision=None, **kw):
    return {"escalation_id": "0001-a-1", "status": status, "decision": decision, **kw}


class StatusCode(unittest.TestCase):
    def test_closed_and_approved_is_zero(self):
        self.assertEqual(gl.status_code(gate("closed", "approved")), 0)

    def test_refused_is_four(self):
        self.assertEqual(gl.status_code(gate("closed", "refused")), 4)

    def test_a_gate_still_waiting_is_three(self):
        for status in ("open", "waiting_operator"):
            self.assertEqual(gl.status_code(gate(status)), 3)

    def test_an_approval_on_a_gate_not_closed_is_not_zero(self):
        self.assertEqual(gl.status_code(gate("open", "approved")), 3)

    def test_a_refusal_is_four_whatever_the_status(self):
        self.assertEqual(gl.status_code(gate("open", "refused")), 4)

    def test_a_record_with_no_fields_is_three(self):
        self.assertEqual(gl.status_code({}), 3)


class Closed(unittest.TestCase):
    def test_a_closed_gate_refuses_naming_its_decision(self):
        with self.assertRaises(QueueError) as cm:
            gl.closed(gate("closed", "approved"))
        self.assertEqual((cm.exception.code, str(cm.exception)), (2, "gate 0001-a-1 is already closed (approved)"))

    def test_a_gate_not_closed_passes(self):
        for status in ("open", "waiting_operator"):
            self.assertIsNone(gl.closed(gate(status)))


class Decision(unittest.TestCase):
    def refused(self, g, *a):
        with self.assertRaises(QueueError) as cm:
            gl.decision(g, *a)
        self.assertEqual(cm.exception.code, 2)
        return str(cm.exception)

    def test_an_approval_sets_the_closed_fields(self):
        self.assertEqual(gl.decision(gate(), "approved", "backup taken", "SPEC §17.9", None),
                         {"status": "closed", "decision": "approved", "decided_by": "design_seat",
                          "authority": "SPEC §17.9", "resolution": "backup taken"})

    def test_a_refusal_is_recorded_as_refused(self):
        self.assertEqual(gl.decision(gate(), "refused", "not now", "the lead", None)["decision"], "refused")

    def test_a_gate_waiting_on_the_operator_is_decided_by_the_operator_via_the_design_seat(self):
        got = gl.decision(gate("waiting_operator"), "approved", "ok", "the operator, in session", None)
        self.assertEqual(got["decided_by"], "operator_via_design_seat")

    def test_by_names_the_decider_over_the_default(self):
        self.assertEqual(gl.decision(gate(), "approved", "ok", "a", "operator_via_design_seat")["decided_by"],
                         "operator_via_design_seat")
        self.assertEqual(gl.decision(gate("waiting_operator"), "approved", "ok", "a", "design_seat")["decided_by"],
                         "design_seat")

    def test_a_gate_already_closed_refuses_first(self):
        msg = self.refused(gate("closed", "refused"), "bogus", None, None, "nobody")
        self.assertEqual(msg, "gate 0001-a-1 is already closed (refused)")

    def test_a_decision_other_than_approved_or_refused_refuses(self):
        for d in ("maybe", "", None, "Approved"):
            self.assertEqual(self.refused(gate(), d, "ok", "a", None), "--decision must be approved or refused")

    def test_the_decision_is_judged_before_the_resolution_and_the_decider(self):
        self.assertEqual(self.refused(gate(), "maybe", None, None, "nobody"), "--decision must be approved or refused")

    def test_no_resolution_or_no_authority_refuses(self):
        for res, auth in ((None, "a"), ("", "a"), ("ok", None), ("ok", ""), (None, None)):
            self.assertEqual(self.refused(gate(), "approved", res, auth, None),
                             "--resolution and --authority are required (SPEC §17.9)")

    def test_the_resolution_is_judged_before_the_decider(self):
        self.assertEqual(self.refused(gate(), "approved", None, "a", "nobody"),
                         "--resolution and --authority are required (SPEC §17.9)")

    def test_a_decider_that_is_not_known_refuses(self):
        self.assertEqual(self.refused(gate(), "approved", "ok", "a", "standing"),
                         "--by must be one of design_seat, operator_via_design_seat")

    def test_the_deciders_a_gate_takes(self):
        self.assertEqual(gl.DECIDERS, ("design_seat", "operator_via_design_seat"))


if __name__ == "__main__":
    unittest.main()
