"""SPEC §10.1, §17, §23.2, ADR-0047 D2 and D6a: in a product with a director, a gate (`gate ask-director`) or a spec
question (`needs_director`) goes to the director first; the lead records its decision or answer as the director's,
with the grant read at the integration tip, only while that grant turns the authority on and never for a class the
operator keeps; what the director cannot resolve goes to the operator as before. A task the director holds waits on
`director`.

`TeamCase` gives a product with a bare origin and a queue; `set_director` commits the `director` block to the
product's `main` and pushes it, which is the integration tip the grant is read at."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from ccp import lib
from tests.git_helpers import git
from tests.helpers import PLANE_ROOT, idle_hook
from tests.team_hosting_fixture import TeamCase

ASK = PLANE_ROOT / "scripts" / "spec-maintainer-ask.sh"
GRANT = "the operator, in the lead's session, 2026-12-10: the words as given"
ON = {"gates": True, "spec_answers": True, "grant": GRANT}


class DirectorCase(TeamCase):
    def set_director(self, block, *, push: bool = True) -> None:
        """plane.json's `director` block as `block` (None: no block), committed, and pushed to the origin's `main`."""
        p = self.prod.root / "docs" / "delivery" / "plane.json"
        plane = json.loads(p.read_text())
        plane.pop("director", None)
        if block is not None:
            plane["director"] = block
        p.write_text(json.dumps(plane))
        git(self.prod.root, "add", "docs/delivery/plane.json")
        git(self.prod.root, "commit", "-q", "-m", "the director block")
        if push:
            git(self.prod.root, "push", "-q", "origin", "main")

    def gate(self, cls: str = "merge", task: str = "0001-a") -> str:
        code, res, err = self.team("gate", "open", "--task-id", task, "--class", cls, "--brief", "do the step")
        self.assertEqual(code, 0, err)
        return res["escalation_id"]

    def gate_file(self, eid: str = "0001-a-1") -> dict:
        task, _, n = eid.rpartition("-")
        return json.loads((self.q / "escalations" / task / f"{n}.json").read_text())

    def ops(self, typ: str, op: str) -> list[dict]:
        return [e for e in self.events() if (e["type"], e["op"]) == (typ, op)]


class Gates(DirectorCase):
    def decide(self, eid: str, *extra: str):
        return self.team("gate", "decide", eid, "--decision", "approved", "--resolution", "within the grant", *extra)

    def test_ask_director_sets_waiting_director_and_the_wait(self):
        self.set_director(ON)
        eid = self.gate()
        code, res, err = self.team("gate", "ask-director", eid)
        self.assertEqual(code, 0, err)
        self.assertEqual(res["outcome"], "waiting_director")
        self.assertEqual(res["actions"][0]["to"], "demo-director")
        self.assertEqual(self.gate_file(eid)["status"], "waiting_director")
        self.assertEqual(self.task_wait("0001-a"), "director")
        (esc,) = self.ops("gate", "escalated")
        self.assertEqual((esc["actor"], esc["payload"]), (lib.LEAD, {"escalation_id": eid, "to": "director"}))
        (wait,) = [e for e in self.ops("waiting_on", "set") if e["payload"]["reason"] == "director"]
        self.assertEqual(wait["payload"]["detail"], eid)
        self.assertEqual(self.ops("notify", "pending"), [])  # the director is no §3.6 trigger

    def test_ask_director_is_the_leads_and_refused_in_a_product_without_a_director(self):
        self.set_director(ON)
        eid = self.gate()
        code, _, err = self.team_as(None, "gate", "ask-director", eid)
        self.assertEqual(code, 2, err)
        self.assertEqual(self.gate_file(eid)["status"], "open")
        self.set_director(None)
        code, _, err = self.team("gate", "ask-director", eid)
        self.assertEqual(code, 2)
        self.assertIn("no director", err)
        self.assertIn("gate ask-operator", err)
        self.assertEqual((self.gate_file(eid)["status"], self.task_wait("0001-a")), ("open", "design_seat"))
        self.assertEqual(self.ops("gate", "escalated"), [])

    def test_ask_director_goes_only_to_an_open_gate(self):
        self.set_director(ON)
        eid = self.gate()
        self.assertEqual(self.team("gate", "ask-director", eid)[0], 0)
        code, _, err = self.team("gate", "ask-director", eid)  # again: it is waiting_director already
        self.assertEqual(code, 2)
        self.assertIn("not open", err)
        self.assertEqual(self.team("gate", "ask-operator", eid)[0], 0)
        self.assertEqual(self.team("gate", "ask-director", eid)[0], 2)  # and never back from the operator
        self.assertEqual(len(self.ops("gate", "escalated")), 2)

    def test_decide_by_director_records_the_grant(self):
        self.set_director(ON)
        eid = self.gate()
        self.team("gate", "ask-director", eid)
        code, res, err = self.decide(eid, "--by", "director")
        self.assertEqual(code, 0, err)
        g = self.gate_file(eid)
        self.assertEqual((g["status"], g["decision"], g["decided_by"], g["authority"], g["resolution"]),
                         ("closed", "approved", "director_via_design_seat", GRANT, "within the grant"))
        (ev,) = self.ops("gate", "decided")
        self.assertEqual((ev["actor"], ev["payload"]["decided_by"], ev["payload"]["authority"]),
                         (lib.LEAD, "director_via_design_seat", GRANT))
        self.assertIsNone(self.task_wait("0001-a"))
        self.assertEqual(self.team("gate", "status", eid)[0], 0)
        self.assertEqual(res["actions"][0]["action"], "message_teammate")

    def test_an_authority_given_with_the_director_follows_the_grant(self):
        self.set_director(ON)
        eid = self.gate()
        self.team("gate", "ask-director", eid)
        self.assertEqual(self.decide(eid, "--by", "director", "--authority", "SPEC §17.9")[0], 0)
        self.assertEqual(self.gate_file(eid)["authority"], f"{GRANT}; SPEC §17.9")

    def test_decide_by_director_is_refused_when_gates_is_off(self):
        self.set_director({**ON, "gates": False})
        eid = self.gate()
        self.team("gate", "ask-director", eid)
        before = self.events()
        code, _, err = self.decide(eid, "--by", "director")
        self.assertEqual(code, 2)
        self.assertIn("director.gates", err)
        self.assertEqual((self.gate_file(eid)["status"], self.task_wait("0001-a")), ("waiting_director", "director"))
        self.assertEqual(self.events(), before)
        self.set_director(None)  # no block at the tip: the same refusal
        code, _, err = self.decide(eid, "--by", "director")
        self.assertEqual(code, 2)
        self.assertIn("director.gates", err)

    def test_the_grant_is_read_at_the_tip_not_the_working_copy(self):
        self.set_director({**ON, "gates": False})
        eid = self.gate()
        self.team("gate", "ask-director", eid)
        self.set_director(ON, push=False)  # the working copy and a local commit turn it on; the tip does not
        self.assertEqual(self.decide(eid, "--by", "director")[0], 2)
        git(self.prod.root, "push", "-q", "origin", "main")  # the tip turns it on
        self.set_director({"grant": GRANT}, push=False)  # and the working copy turns everything off again
        self.assertEqual(self.decide(eid, "--by", "director")[0], 0)

    def test_decide_by_director_with_no_integration_tip_is_exit_3(self):
        self.set_director(ON)
        eid = self.gate()
        self.team("gate", "ask-director", eid)
        git(self.prod.root, "remote", "remove", "origin")
        code, _, err = self.decide(eid, "--by", "director")
        self.assertEqual(code, 3, err)
        self.assertEqual(self.gate_file(eid)["status"], "waiting_director")

    def test_a_kept_class_is_refused(self):
        self.set_director(ON)
        for n, cls in enumerate(lib.OPERATOR_GATE_CLASSES, 1):
            with self.subTest(cls=cls):
                task = ("0001-a", "0002-b")[n % 2]
                eid = self.gate(cls, task)
                code, _, err = self.team("gate", "ask-director", eid)
                self.assertEqual(code, 2)
                self.assertIn("gate ask-operator", err)
                self.assertEqual(self.gate_file(eid)["status"], "open")
                # nor does a decision --by director cover it, even on a file forced to waiting_director
                p = self.q / "escalations" / task / f"{eid.rpartition('-')[2]}.json"
                p.write_text(json.dumps({**self.gate_file(eid), "status": "waiting_director"}))
                code, _, err = self.decide(eid, "--by", "director")
                self.assertEqual(code, 2)
                self.assertIn(cls, err)
                self.assertEqual(self.gate_file(eid)["status"], "waiting_director")
        self.assertEqual(self.ops("gate", "escalated"), [])
        self.assertEqual(self.ops("gate", "decided"), [])
        self.assertEqual(lib.OPERATOR_GATE_CLASSES, ("spend", "credential", "reauth"))

    def test_decide_by_director_needs_a_waiting_director_gate_and_no_other_director_decider(self):
        self.set_director(ON)
        eid = self.gate()
        code, _, err = self.decide(eid, "--by", "director")  # still open: never forwarded
        self.assertEqual(code, 2)
        self.assertIn("ask-director", err)
        self.team("gate", "ask-director", eid)
        self.assertEqual(self.decide(eid, "--by", "director_via_design_seat")[0], 2)  # the recorded name is no input
        self.assertEqual(self.gate_file(eid)["status"], "waiting_director")
        code, _, err = self.team("gate", "decide", eid, "--decision", "approved", "--by", "director")
        self.assertEqual(code, 2)  # a resolution is asked
        self.assertIn("--resolution", err)

    def test_gate_status_reads_waiting_director_as_open(self):
        self.set_director(ON)
        eid = self.gate()
        self.team("gate", "ask-director", eid)
        code, res, _ = self.team("gate", "status", eid)
        self.assertEqual((code, res["status"]), (3, "waiting_director"))
        code, res, _ = self.team("gate", "list", "--open")
        self.assertEqual([g["escalation_id"] for g in res["gates"]], [eid])
        self.assertIn(eid, self.team("runner", "status")[1]["open_gates"])

    def test_ask_operator_moves_a_waiting_director_gate_on_as_from_open(self):
        self.set_director(ON)
        eid = self.gate()
        self.team("gate", "ask-director", eid)
        code, res, err = self.team("gate", "ask-operator", eid)
        self.assertEqual(code, 0, err)
        self.assertEqual(res["outcome"], "waiting_operator")
        self.assertEqual(self.gate_file(eid)["status"], "waiting_operator")
        self.assertEqual(self.task_wait("0001-a"), "operator_decision")
        self.assertEqual([e["payload"].get("to") for e in self.ops("gate", "escalated")], ["director", None])
        self.assertEqual(len(self.ops("notify", "pending")), 1)  # the §3.6 decision notice, as from open
        self.assertEqual(self.team("gate", "decide", eid, "--decision", "refused", "--resolution", "no",
                                   "--authority", "the operator")[0], 0)
        self.assertEqual(self.gate_file(eid)["decided_by"], "operator_via_design_seat")

    def test_the_runner_idle_hook_holds_the_task_the_director_has(self):
        self.set_director(ON)
        self.prod.task("0001-a")
        self.prod.task("0002-b")
        self.prod.index()
        (self.q / "work.json").write_text(json.dumps({"status": "running", "scope": ["0001-a", "0002-b"],
                                                      "runner": "runner", "runner_tasks_done": 1,
                                                      "in_flight": ["0001-a"]}))
        eid = self.gate()
        self.team("gate", "ask-director", eid)
        hook = {"hook_event_name": "TeammateIdle", "teammate_name": "runner", "cwd": str(self.prod.root)}
        r = idle_hook(self.q, self.prod.root, hook, env=self.env)
        self.assertEqual((r.returncode, "0002-b" in r.stderr), (0, False), r.stderr)
        self.assertEqual(self.decide(eid, "--by", "director")[0], 0)
        r = idle_hook(self.q, self.prod.root, hook, env=self.env)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("0001-a", r.stderr)


def answer_file(q: Path, qid: str, verdict: str, **over) -> Path:
    """An answer to `qid` the contract accepts at `verdict`, written to the queue."""
    rec = json.loads((PLANE_ROOT / "contracts" / "question_answer.example.json").read_text())
    rec.update(question_id=qid, project_id="demo", verdict=verdict)
    if verdict == "needs_director":
        rec.update(ruling=None, commit_sha=None, files_changed=[], question_for_director="A or B?")
    elif verdict == "needs_operator":
        rec.update(ruling=None, commit_sha=None, files_changed=[], question_for_operator="A or B?")
    rec.update(over)
    p = q / "questions" / f"{qid}.answer.json"
    p.write_text(json.dumps(rec))
    return p


class Questions(DirectorCase):
    def setUp(self):
        super().setUp()
        r = self.run_cmd("bash", ASK, "raise", "--raised-by", lib.RUNNER, "--task-id", "0001-a", "--text", "Which?",
                         "--inconsistency", "task vs SPEC", "--spec-refs", "S1", "--tried", "read both")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.qid = json.loads(r.stdout)["question_id"]

    def answer(self, verdict: str, **over) -> Path:
        return answer_file(self.q, self.qid, verdict, **over)

    def process(self, code: int = 0) -> dict:
        r = self.run_cmd("bash", ASK, "process", self.qid)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def question(self) -> dict:
        return json.loads((self.q / "questions" / f"{self.qid}.json").read_text())

    def fold(self) -> dict:
        """The question as the ledger's fold gives it, from the recorded events alone."""
        extra: dict = {}
        for ev in self.events():
            lib.apply_spec_maintainer_event(extra, ev)
        return extra["questions"][self.qid]

    def director_answer(self, **over) -> Path:
        return self.answer("resolved", answered_by="director_via_maintainer", grant=GRANT,
                           supersedes={"verdict": "needs_director"}, **over)

    def test_needs_director_escalates_to_the_director_and_waits(self):
        self.set_director(ON)
        self.answer("needs_director")
        got = self.process()
        self.assertEqual(got["outcome"], "answered")
        self.assertEqual(got["waiting_on_director"], ["0001-a"])
        self.assertEqual(got["actions"][-1]["action"], "wait_for_lead")
        self.assertIn("demo-director", got["actions"][-1]["detail"])
        q = self.question()
        self.assertEqual((q["status"], q["escalated_to"]), ("escalated", "director"))
        self.assertEqual(self.task_wait("0001-a"), "director")
        (fwd,) = self.ops("question", "forwarded_to_director")
        self.assertEqual(fwd["payload"], {"question_id": self.qid, "blocks": ["0001-a"]})
        self.assertEqual([e["payload"]["verdict"] for e in self.ops("question", "answered")], ["needs_director"])
        self.assertEqual(self.ops("notify", "pending"), [])  # the director is no §3.6 trigger
        self.assertEqual({k: self.fold()[k] for k in ("status", "escalated_to", "verdict")},
                         {"status": "escalated", "escalated_to": "director", "verdict": "needs_director"})
        # the question is open to the board and to `blocked`
        r = self.run_cmd("bash", ASK, "blocked")
        self.assertEqual(json.loads(r.stdout)["blocked"], ["0001-a"])
        # processing it again changes nothing
        before = self.events()
        self.assertEqual(self.process()["outcome"], "escalated_waiting_on_director")
        self.assertEqual(self.events(), before)

    def test_needs_director_is_refused_in_a_product_without_a_director(self):
        self.answer("needs_director")
        before = (self.events(), self.question())
        got = self.process(2)
        self.assertEqual(got["outcome"], "answer_refused")
        self.assertIn("needs_director needs a director", got["errors"][0])
        self.assertEqual((self.events(), self.question()), before)
        self.assertEqual(self.task_wait("0001-a"), "spec_maintainer")
        self.answer("needs_director", question_for_director="  ")  # and the question is more than blanks
        self.set_director(ON)
        got = self.process(2)
        self.assertIn("answer.question_for_director", got["errors"][0])
        self.assertEqual(self.ops("question", "forwarded_to_director"), [])

    def test_process_accepts_a_later_answer(self):
        self.set_director(ON)
        self.answer("needs_director")
        self.process()
        self.director_answer()
        got = self.process()
        self.assertEqual((got["outcome"], got["cleared"]), ("answered", ["0001-a"]))
        self.assertEqual(self.question()["status"], "answered")
        self.assertIsNone(self.task_wait("0001-a"))
        # not_a_spec_question is a later answer too
        self.setUp()
        self.set_director(ON)
        self.answer("needs_director")
        self.process()
        self.answer("not_a_spec_question", reasoning="an implementation choice")
        self.assertEqual(self.process()["outcome"], "answered")
        self.assertIsNone(self.task_wait("0001-a"))

    def test_a_director_answer_records_resolved_by_director(self):
        self.set_director(ON)
        self.answer("needs_director")
        self.process()
        self.director_answer()
        self.process()
        (ev,) = self.ops("question", "resolved_by_director")
        self.assertEqual(ev["payload"], {"question_id": self.qid, "commit_sha": "0123456789abcdef0123456789abcdef01234567",
                                         "grant": GRANT})
        self.assertEqual([e["payload"]["verdict"] for e in self.ops("question", "answered")],
                         ["needs_director", "resolved"])
        q = self.question()
        self.assertEqual(q["status"], "answered")
        self.assertNotIn("escalated_to", q)
        self.assertEqual({k: self.fold().get(k) for k in ("status", "escalated_to", "verdict")},
                         {"status": "answered", "escalated_to": None, "verdict": "resolved"})
        self.assertEqual(self.ops("question", "resolved_by_operator"), [])
        # a second process records nothing more
        before = self.events()
        self.assertEqual(self.process()["outcome"], "already_answered")
        self.assertEqual(self.events(), before)

    def test_a_director_answer_stands_when_the_grant_is_withdrawn_after_it(self):
        self.set_director(ON)
        self.answer("needs_director")
        self.process()
        self.director_answer()
        self.process()
        self.set_director({"grant": GRANT})
        self.assertEqual(self.process()["outcome"], "already_answered")
        self.assertEqual(len(self.ops("question", "resolved_by_director")), 1)

    def test_a_director_answer_is_refused_when_spec_answers_is_off(self):
        self.set_director({**ON, "spec_answers": False})
        self.answer("needs_director")
        self.process()
        self.director_answer()
        before = (self.events(), self.question())
        got = self.process(2)
        self.assertEqual(got["outcome"], "answer_refused")
        self.assertIn("director.spec_answers", got["errors"][0])
        self.assertEqual((self.events(), self.question()), before)
        self.assertEqual(self.task_wait("0001-a"), "director")
        self.assertEqual(self.ops("question", "resolved_by_director"), [])
        # no block at the tip is the same, and with no tip the grant cannot be read: exit 3
        self.set_director(None)
        self.assertIn("director.spec_answers", self.process(2)["errors"][0])
        self.set_director(ON)
        git(self.prod.root, "remote", "remove", "origin")
        self.assertEqual(self.process(3)["outcome"], "answer_refused")
        self.assertEqual(self.ops("question", "resolved_by_director"), [])

    def test_a_director_answer_needs_its_grant_and_a_resolved_verdict(self):
        self.set_director(ON)
        self.answer("needs_director")
        self.process()
        self.director_answer().write_text(json.dumps({
            **json.loads(self.director_answer().read_text()), "grant": None}))
        self.assertIn("answer.grant", self.process(2)["errors"][0])
        self.answer("not_a_spec_question", answered_by="director_via_maintainer", grant=GRANT)
        self.assertTrue(any("answer.verdict" in e for e in self.process(2)["errors"]))
        self.assertEqual(self.ops("question", "resolved_by_director"), [])

    def test_a_director_answer_is_refused_when_its_grant_is_not_the_tips(self):
        self.set_director(ON)
        self.answer("needs_director")
        self.process()
        before = (self.events(), self.question())
        self.answer("resolved", answered_by="director_via_maintainer", grant="a grant the tip never held",
                    supersedes={"verdict": "needs_director"})
        got = self.process(2)
        self.assertEqual(got["outcome"], "answer_refused")
        self.assertIn("answer.grant", got["errors"][0])
        self.assertEqual((self.events(), self.question()), before)
        self.assertEqual(self.task_wait("0001-a"), "director")
        self.assertEqual(self.ops("question", "resolved_by_director"), [])
        # the tip's own grant is taken, and the ledger records that grant
        self.director_answer()
        self.process()
        (ev,) = self.ops("question", "resolved_by_director")
        self.assertEqual(ev["payload"]["grant"], GRANT)

    def test_a_director_answer_is_refused_on_a_question_not_forwarded_to_the_director(self):
        self.set_director(ON)
        # an open question: the director never had it
        before = (self.events(), self.question())
        self.director_answer()
        got = self.process(2)
        self.assertEqual(got["outcome"], "answer_refused")
        self.assertIn("answer.answered_by", got["errors"][0])
        self.assertIn("not forwarded to the director", got["errors"][0])
        self.assertEqual((self.events(), self.question()), before)
        self.assertEqual(self.task_wait("0001-a"), "spec_maintainer")
        self.assertEqual(self.ops("question", "resolved_by_director"), [])
        # one the maintainer sent straight to the operator is the operator's
        self.answer("needs_operator")
        self.process()
        before = (self.events(), self.question())
        self.director_answer()
        got = self.process(2)
        self.assertEqual(got["outcome"], "answer_refused")
        self.assertIn("not forwarded to the director", got["errors"][0])
        self.assertEqual((self.events(), self.question()), before)
        self.assertEqual(self.task_wait("0001-a"), "operator_decision")
        self.assertEqual(self.ops("question", "resolved_by_director"), [])

    def test_needs_operator_after_the_director_escalates_to_the_operator(self):
        self.set_director(ON)
        self.answer("needs_director")
        self.process()
        self.assertEqual(self.fold()["escalated_to"], "director")
        self.answer("needs_operator")
        got = self.process()
        self.assertEqual((got["outcome"], got["waiting_on_operator"]), ("answered", ["0001-a"]))
        self.assertEqual((self.fold()["status"], self.fold()["escalated_to"]), ("escalated", "operator"))
        self.assertEqual(self.question()["escalated_to"], "operator")
        self.assertEqual(self.task_wait("0001-a"), "operator_decision")
        self.assertEqual(len(self.ops("notify", "pending")), 1)  # the §3.6 decision notice
        # it is the operator's now: neither verdict sends it back
        self.assertEqual(self.process()["outcome"], "escalated_waiting_on_operator")
        self.answer("needs_director")
        self.assertEqual(self.process()["outcome"], "escalated_waiting_on_operator")
        self.assertEqual(self.fold()["escalated_to"], "operator")

    def test_the_operator_s_answer_resolves_a_question_the_director_could_not(self):
        self.set_director(ON)
        self.answer("needs_director")
        self.process()
        self.answer("needs_operator")
        self.process()
        self.answer("resolved", answered_by="operator_via_maintainer", supersedes={"verdict": "needs_operator"})
        self.process()
        self.assertEqual(len(self.ops("question", "resolved_by_operator")), 1)
        self.assertEqual({k: self.fold().get(k) for k in ("status", "escalated_to")},
                         {"status": "answered", "escalated_to": None})
        self.assertIsNone(self.task_wait("0001-a"))


class TheFold(unittest.TestCase):
    def fold(self, *events: tuple[str, dict]) -> dict:
        extra: dict = {}
        for n, (op, payload) in enumerate(events):
            lib.apply_spec_maintainer_event(extra, {"type": "question", "op": op, "at": f"2026-12-10T11:00:0{n}Z",
                                                    "payload": {"question_id": "sm-1", **payload}})
        return extra["questions"]["sm-1"]

    def test_the_verdict_gives_the_status_and_who_the_question_waits_on(self):
        self.assertEqual(lib.question_fold("needs_director"), {"status": "escalated", "escalated_to": "director"})
        self.assertEqual(lib.question_fold("needs_operator"), {"status": "escalated", "escalated_to": "operator"})
        for verdict in ("resolved", "not_a_spec_question", None):
            self.assertEqual(lib.question_fold(verdict), {"status": "answered"}, verdict)
        for verdict, to in (("needs_director", "director"), ("needs_operator", "operator")):
            q = self.fold(("answered", {"verdict": verdict}))
            self.assertEqual((q["status"], q["escalated_to"]), ("escalated", to), verdict)

    def test_escalated_without_escalated_to_reads_as_operator(self):
        self.assertEqual(lib.escalated_to({"status": "escalated"}), "operator")
        self.assertEqual(lib.escalated_to({"status": "escalated", "escalated_to": "operator"}), "operator")
        self.assertEqual(lib.escalated_to({"status": "escalated", "escalated_to": "director"}), "director")
        self.assertIsNone(lib.escalated_to({"status": "open"}))
        self.assertIsNone(lib.escalated_to({"status": "answered", "escalated_to": "director"}))
        q = self.fold(("escalated", {"blocks": ["0001-a"]}))  # the older event, which carries no `to`
        self.assertEqual((q["status"], q["escalated_to"], q["verdict"]), ("escalated", "operator", "needs_operator"))

    def test_each_event_sets_what_the_question_waits_on(self):
        fwd = self.fold(("forwarded_to_director", {"blocks": ["0001-a"]}))
        self.assertEqual((fwd["status"], fwd["escalated_to"]), ("escalated", "director"))
        self.assertEqual(self.fold(("forwarded_to_director", {}), ("escalated", {}))["escalated_to"], "operator")
        for op in ("resolved_by_director", "resolved_by_operator"):
            done = self.fold(("forwarded_to_director", {}), (op, {}))
            self.assertEqual((done["status"], done["verdict"], "escalated_to" in done), ("answered", "resolved", False), op)
        later = self.fold(("answered", {"verdict": "needs_director"}), ("answered", {"verdict": "resolved"}))
        self.assertEqual((later["status"], "escalated_to" in later), ("answered", False))

    def test_a_task_the_director_holds_is_not_ready(self):
        self.assertIn("waiting_director", lib.OPEN_GATE_STATUSES)
        gate = {"to": "design_seat", "status": "waiting_director", "task_id": "0001-a"}
        question = {"status": "escalated", "escalated_to": "director", "blocks": ["0002-b"]}
        self.assertEqual(lib.held_tasks([question], [gate]), {"0001-a", "0002-b"})
        self.assertEqual(lib.held_tasks([{**question, "status": "answered"}], [{**gate, "status": "closed"}]), set())

    def test_director_is_a_wait_an_answer_clears(self):
        self.assertIn("director", lib.WAIT_REASONS)
        self.assertIn("director", lib.ANSWER_CLEARS)

    def test_the_event_registry_knows_the_two_ops(self):
        for op, keys in (("forwarded_to_director", ("question_id", "blocks")),
                         ("resolved_by_director", ("question_id", "commit_sha", "grant"))):
            self.assertEqual(lib.REQUIRED_PAYLOAD[("question", op)], keys)
            self.assertIn(op, lib.EVENT_OPS)
            self.assertEqual(lib.validate_event({"at": "2026-12-10T11:00:00Z", "project_id": "demo", "task_id": "0001-a",
                                                 "actor": lib.LEAD, "type": "question", "op": op,
                                                 "payload": {k: "x" for k in keys}}), [])
        self.assertTrue(lib.validate_event({"at": "2026-12-10T11:00:00Z", "project_id": "demo", "task_id": "0001-a",
                                            "actor": lib.LEAD, "type": "question", "op": "resolved_by_director",
                                            "payload": {"question_id": "x"}}))


if __name__ == "__main__":
    unittest.main()
