"""SPEC §17.3, §17.5: a spec question's life, written once in ccp: the status an answer's verdict gives it, the
waits an answer clears, the tasks an open question or an undecided lead gate holds, and what an answer or a
question file may hold; and `process` sending a refused new answer back to the lead while an answer already
recorded in the queue reads as before."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ccp.queue import lib
from tests.helpers import PLANE_ROOT, Product, binding

sys.path.insert(0, str(PLANE_ROOT / "scripts" / "observability"))
import spec_maintainer as sm  # noqa: E402

ASK = PLANE_ROOT / "scripts" / "spec-maintainer-ask.sh"
QID = "sm-20261210T110000Z-abcd"


def contract_answer() -> dict:
    return json.loads((PLANE_ROOT / "contracts" / "question_answer.example.json").read_text())


def answer(verdict: str = "resolved", **over) -> dict:
    """An answer to QID the contract accepts at `verdict`, with `over` laid on it."""
    rec = {**contract_answer(), "question_id": QID, "verdict": verdict}
    if verdict == "needs_operator":
        rec.update(ruling=None, commit_sha=None, files_changed=[], question_for_operator="A or B?")
    return {**rec, **over}


class TheFold(unittest.TestCase):
    def test_needs_operator_escalates_and_every_other_verdict_answers(self):
        self.assertEqual(lib.question_fold("needs_operator"), {"status": "escalated", "escalated_to": "operator"})
        for verdict in ("resolved", "not_a_spec_question", None):
            self.assertEqual(lib.question_fold(verdict), {"status": "answered"}, verdict)
        # The ledger's fold applies it.
        for verdict in ("needs_operator", "resolved"):
            extra: dict = {}
            lib.apply_spec_maintainer_event(extra, {"type": "question", "op": "answered", "at": "2026-12-10T11:00:00Z",
                                                    "payload": {"question_id": QID, "verdict": verdict}})
            self.assertEqual(extra["questions"][QID]["status"], lib.question_fold(verdict)["status"], verdict)

    def test_an_answer_clears_the_maintainer_operator_director_and_steerer_waits(self):
        self.assertEqual(set(lib.ANSWER_CLEARS), {"spec_maintainer", "operator_decision", "director", "steerer"})
        self.assertLessEqual(set(lib.ANSWER_CLEARS), set(lib.WAIT_REASONS + lib.WAIT_READ_ONLY))

    def test_the_ledger_records_an_answer_at_its_verdict(self):
        ev = {"type": "question", "op": "answered", "payload": {"question_id": QID, "verdict": "needs_operator"}}
        self.assertTrue(sm.answer_recorded([ev], QID, "needs_operator"))
        self.assertFalse(sm.answer_recorded([ev], QID, "resolved"))
        self.assertFalse(sm.answer_recorded([ev], "sm-20261210T110000Z-ffff", "needs_operator"))
        self.assertFalse(sm.answer_recorded([{**ev, "op": "raised"}], QID, "needs_operator"))


class TheHeldSet(unittest.TestCase):
    def test_an_open_or_escalated_question_holds_what_it_blocks(self):
        qs = [{"status": "open", "blocks": ["0001-a", "0002-b"]}, {"status": "escalated", "blocks": ["0003-c"]}]
        self.assertEqual(lib.held_tasks(qs, []), {"0001-a", "0002-b", "0003-c"})
        self.assertEqual({s for s in lib.OPEN_QUESTION_STATUSES}, {"open", "escalated"})

    def test_an_undecided_lead_gate_holds_its_task(self):
        gates = [{"to": "design_seat", "status": status, "task_id": tid}
                 for status, tid in zip(lib.OPEN_GATE_STATUSES, ("0001-a", "0002-b"))]
        self.assertEqual(lib.held_tasks([], gates), {"0001-a", "0002-b"})
        self.assertEqual(lib.held_tasks([], [{"to": "operator", "status": "open", "task_id": "0001-a"}]), set())

    def test_an_answered_question_and_a_closed_gate_hold_nothing(self):
        qs = [{"status": "answered", "blocks": ["0001-a"]}, None, ["not", "an", "object"]]
        gates = [{"to": "design_seat", "status": "approved", "task_id": "0002-b"}, None]
        self.assertEqual(lib.held_tasks(qs, gates), set())


class TheAnswerFile(unittest.TestCase):
    def test_the_contract_example_and_each_verdict_are_accepted(self):
        for verdict in ("resolved", "needs_operator", "not_a_spec_question"):
            self.assertEqual(sm.validate_answer(answer(verdict), QID), [], verdict)

    def test_an_answered_at_with_no_zone_is_refused_with_the_form_it_expects(self):
        self.assertEqual(sm.validate_answer(answer(answered_at="2026-12-10T11:00:00"), QID),
                         ["answer.answered_at: '2026-12-10T11:00:00' is not an RFC 3339 date-time with a zone, "
                          "e.g. 2026-12-10T11:00:00Z"])

    def test_each_other_form_the_contract_refuses_names_its_field(self):
        forms = {"answer.answered_at": {"answered_at": "2026-12-10 11:00:00Z"},
                 "answer.project_id": {"project_id": ""},
                 "answer.ruling": {"ruling": 3},
                 "answer.files_changed[0]": {"files_changed": [3]},
                 "answer.schema_version": {"schema_version": True}}
        for field, over in forms.items():
            errs = sm.validate_answer(answer(**over), QID)
            self.assertTrue(errs, field)
            self.assertTrue(all(e.startswith(f"{field}:") for e in errs), errs)
        errs = sm.validate_answer({k: v for k, v in answer().items() if k != "reasoning"}, QID)
        self.assertEqual([e.split(":")[0] for e in errs], ["answer"])  # a missing key is named on `answer`
        self.assertIn("reasoning", errs[0])

    def test_a_mismatched_question_id_a_blank_reasoning_and_a_secret_are_refused(self):
        cases = {"answer.question_id": answer(question_id="sm-20261210T110000Z-ffff"),
                 "answer.reasoning": answer(reasoning="   "),
                 "answer.ruling": answer(ruling=" \n"),
                 "answer.question_for_operator": answer("needs_operator", question_for_operator="  "),
                 "answer": answer(guidance="ghp_" + "A" * 36)}
        for field, rec in cases.items():
            errs = sm.validate_answer(rec, QID)
            self.assertEqual([e.split(":")[0] for e in errs], [field], errs)
        self.assertTrue(sm.validate_answer(["not an object"], QID))

    def test_a_question_of_another_class_is_refused(self):
        built = {"task_id": "0001-a", "project_id": "demo", "question_id": QID, "class": "spec", "route": "spec_maintainer",
                 "text": "Which?", "inconsistency": "x", "spec_refs": [], "tried": "", "blocks": ["0001-a"],
                 "raised_by": lib.RUNNER, "status": "open", "dispatch": "pending", "answer_ref": None,
                 "asked_at": "2026-12-10T11:00:00Z", "updated_at": "2026-12-10T11:00:00Z"}
        self.assertEqual(sm.validate_question(built), [])
        errs = sm.validate_question({**built, "class": "implementation"})
        self.assertEqual([e.split(":")[0] for e in errs], ["question.class"])  # once, though both clauses ask it
        self.assertEqual([e.split(":")[0] for e in sm.validate_question({**built, "status": "closed"})],
                         ["question.status"])
        # An id the contract asks no spec-question keys of: what it cannot say is still refused.
        other = {k: v for k, v in built.items() if k not in ("route", "raised_by", "blocks", "dispatch")}
        other.update({"question_id": "q-1", "class": "implementation"})
        errs = sm.validate_question(other)
        for token in ("question.class:", "question.question_id:", "missing route", "missing raised_by",
                      "missing blocks", "missing dispatch"):
            self.assertTrue(any(token in e for e in errs), (token, errs))
        self.assertEqual(len(errs), len(set(errs)))
        self.assertTrue(sm.validate_question({**built, "text": "ghp_" + "A" * 36}))

    def test_a_recorded_answer_is_held_only_to_its_question_and_verdict(self):
        old = answer(answered_at="2026-12-10T11:00:00", project_id="", ruling=3, reasoning="  ")
        self.assertEqual(sm.validate_answer(old, QID, recorded=True), [])
        self.assertEqual([e.split(":")[0] for e in sm.validate_answer({**old, "question_id": "sm-x"}, QID, recorded=True)],
                         ["answer.question_id"])
        self.assertEqual([e.split(":")[0] for e in sm.validate_answer({**old, "verdict": "maybe"}, QID, recorded=True)],
                         ["answer.verdict"])
        self.assertTrue(sm.validate_answer(["not an object"], QID, recorded=True))


class TheProcess(unittest.TestCase):
    """`spec-maintainer-ask.sh process` in a temporary queue."""

    def setUp(self):
        self.prod = Product()
        self.addCleanup(self.prod.cleanup)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.q = Path(tmp.name)
        (self.q / "project.yaml").write_text(binding(product_root=self.prod.root))
        (self.q / "work.json").write_text(json.dumps({"project_id": "demo", "status": "idle"}))
        self.env = {k: v for k, v in os.environ.items() if k not in ("PROJECT_YAML", "ACTOR")}
        self.env["QUEUE_ROOT"] = str(self.q)
        self.prod.task("0001-a")
        r = self.ask("raise", "--raised-by", lib.RUNNER, "--task-id", "0001-a", "--text", "Which?",
                     "--inconsistency", "task vs SPEC", "--spec-refs", "S1", "--tried", "read both")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.qid = json.loads(r.stdout)["question_id"]

    def ask(self, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run(["bash", str(ASK), *argv], capture_output=True, text=True, env=self.env)

    def write_answer(self, verdict: str = "resolved", **over) -> Path:
        p = self.q / "questions" / f"{self.qid}.answer.json"
        p.write_text(json.dumps({**answer(verdict, **over), "question_id": self.qid}))
        return p

    def process(self, code: int = 0) -> dict:
        r = self.ask("process", self.qid)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def wait(self, tid: str = "0001-a"):
        """The task's wait as the ledger folds it."""
        return (sm.fold_tasks(self.q).get(tid) or {}).get("waiting_on")

    def state(self) -> tuple[str, str]:
        return ((self.q / "questions" / f"{self.qid}.json").read_text(),
                (self.q / "observability" / "events.jsonl").read_text())

    def test_a_new_answer_the_contract_refuses_goes_back_to_the_lead_and_nothing_is_recorded(self):
        before = self.state()
        path = self.write_answer(answered_at="2026-12-10T11:00:00")
        got = self.process(2)
        want = ("answer.answered_at: '2026-12-10T11:00:00' is not an RFC 3339 date-time with a zone, "
                "e.g. 2026-12-10T11:00:00Z")
        self.assertEqual((got["outcome"], got["errors"]), ("answer_refused", [want]))
        self.assertEqual([a["action"] for a in got["actions"]], ["send_message_to_lead"])
        self.assertIn(str(path), got["actions"][0]["message"])
        self.assertIn(want, got["actions"][0]["message"])
        self.assertEqual(self.state(), before)
        self.assertEqual(self.wait(), "spec_maintainer")
        # Unreadable JSON is refused the same way.
        path.write_text("{not json")
        got = self.process(2)
        self.assertEqual((got["outcome"], len(got["errors"])), ("answer_refused", 1))
        self.assertEqual(self.state(), before)
        # With no answer file it still waits on the lead.
        path.unlink()
        self.assertEqual(self.process()["outcome"], "waiting_on_lead")

    def test_a_recorded_answer_with_no_zone_still_reads(self):
        path = self.write_answer()
        self.assertEqual(self.process()["outcome"], "answered")
        self.assertIsNone(self.wait())
        # The queue holds the answer as it was recorded, before answers were held to a zone.
        path.write_text(json.dumps({**json.loads(path.read_text()), "answered_at": "2026-12-10T11:00:00"}))
        self.assertEqual(self.process()["outcome"], "already_answered")

    def test_an_escalated_question_s_recorded_answer_with_no_zone_still_waits_on_the_operator(self):
        path = self.write_answer("needs_operator")
        self.assertEqual(self.process()["outcome"], "answered")
        self.assertEqual(self.wait(), "operator_decision")
        path.write_text(json.dumps({**json.loads(path.read_text()), "answered_at": "2026-12-10T11:00:00"}))
        self.assertEqual(self.process()["outcome"], "escalated_waiting_on_operator")
        self.assertEqual(self.wait(), "operator_decision")


if __name__ == "__main__":
    unittest.main()
