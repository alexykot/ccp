"""SPEC §10.2 step 4: rotation is due at 4 tasks done, whatever the runner's request context; `ccp tasks claim`
refuses the due slot a new task (exit 7) until `team.sh runner rotate` records the rotation, and from the
rotation until the lead binds the fresh runner, never a resume; `ccp health` reports the due slot and the
rotations against tasks done."""
from __future__ import annotations

import json
import time
import unittest
from tests.rotation_fixture import RotationFixture, iso



class Rotation(RotationFixture, unittest.TestCase):
    def test_a_slot_at_its_threshold_takes_no_task_until_rotated(self):
        self.slots(tasks_done=4)
        code, _, out, err = self.claim()
        self.assertEqual(code, 7, out + err)
        self.assertIn("team.sh runner rotate --slot runner-1", err)
        self.assertIn("its tasks_done 4 reached the task limit, 4", err)
        self.assertIsNone(json.loads((self.q / "tasks/0002-second.json").read_text()).get("lease_holder")
                          if (self.q / "tasks/0002-second.json").is_file() else None)
        due = self.health()["due"]
        self.assertEqual([(d["slot"], d["trigger"]) for d in due], [("runner-1", "tasks")])
        code, _, out, err = self.ccp("health", root=self.main)  # the text view names the rotation to run
        self.assertEqual(code, 0, err)
        self.assertIn("team.sh runner rotate --slot runner-1", out)
        code, out, err = self.team("runner", "rotate", "--slot", "runner-1")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.health()["due"], [])  # recorded: no longer reported as due
        code, out, err = self.team("runner", "spawn", "--slot", "runner-1")
        self.assertEqual(code, 0, out + err)
        code, out, err = self.team("runner", "bind", "--name", "runner-1", "--as", "runner-1")
        self.assertEqual(code, 0, out + err)
        code, _, out, err = self.claim()
        self.assertEqual(code, 0, out + err)

    def test_below_four_tasks_a_slot_takes_a_task_and_at_four_it_does_not(self):
        self.slots(tasks_done=3)
        code, _, out, err = self.claim()
        self.assertEqual(code, 0, out + err)
        self.ccp("tasks", "release", "0002", "--reason", "t", root=self.main)
        self.slots(tasks_done=4)
        self.assertEqual(self.claim()[0], 7)

    def test_a_resume_is_never_refused(self):
        self.slots(tasks_done=0)
        self.assertEqual(self.claim()[0], 0)
        w = self.work()
        w["runners"]["runner-1"]["tasks_done"] = 4
        (self.q / "work.json").write_text(json.dumps(w))
        code, body, out, err = self.claim()
        self.assertEqual((code, body["resumed"]), (0, True), out + err)

    def test_one_runner_is_held_to_it_too(self):
        spawned = iso(time.time() - 3600)
        (self.q / "work.json").write_text(json.dumps({"status": "running", "scope": ["0002-second"], "runner": "runner",
                                                      "runner_spawned_at": spawned, "runner_tasks_done": 4}))
        code, _, out, err = self.ccp("tasks", "claim", "0002", root=self.main)
        self.assertEqual(code, 7, out + err)
        self.assertIn("`team.sh runner rotate`", err)
        code, out, err = self.team("runner", "rotate")
        self.assertEqual(code, 0, out + err)
        code, _, out, err = self.ccp("tasks", "claim", "0002", root=self.main)  # rotated: held until the bind
        self.assertEqual(code, 7, out + err)
        self.assertIn("`team.sh runner spawn`", err)

    def test_a_large_request_context_never_makes_rotation_due(self):
        self.slots(tasks_done=0)
        self.span("runner-1", 900000, time.time() - 60)
        self.assertEqual(self.health()["due"], [])
        self.assertEqual(self.claim()[0], 0)

    def test_a_rotation_limit_a_binding_sets_is_ignored(self):
        self.binding(rotate_after_tasks=1, rotate_at_context_tokens=100000)
        self.slots(tasks_done=3)
        self.span("runner-1", 900000, time.time() - 60)
        code, _, out, err = self.claim()
        self.assertEqual(code, 0, out + err)  # 3 tasks done is below 4, whatever the binding says
        self.slots(tasks_done=4)
        self.ccp("tasks", "release", "0002", "--reason", "t", root=self.main)
        self.assertEqual(self.claim()[0], 7)

    def test_health_counts_rotations_against_tasks_done(self):
        self.slots(tasks_done=1)
        evs = [{"type": "runner", "op": "rotate", "payload": {"name": "runner-1"}},
               {"type": "phase", "op": "transition", "task_id": "0001-first", "payload": {"from": "merging", "to": "done"}},
               {"type": "phase", "op": "transition", "task_id": "0003-x", "payload": {"from": "merging", "to": "done"}},
               {"type": "phase", "op": "transition", "task_id": "0003-x", "payload": {"from": "merging", "to": "done"}},
               {"type": "phase", "op": "transition", "task_id": "0004-y", "payload": {"from": "leased", "to": "implementing"}}]
        (self.q / "observability").mkdir(exist_ok=True)
        (self.q / "observability" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in evs))
        r = self.health()
        self.assertEqual((r["rotations"], r["tasks_done"], r["due"]), (1, 2, []))


class RotationReadsItsRecordSafely(RotationFixture, unittest.TestCase):
    """A `tasks_done` that is no whole number reads as 0, warned."""

    def test_a_tasks_done_that_is_no_number_reads_as_zero_with_a_warning(self):
        self.slots(tasks_done="x")
        code, _, out, err = self.claim()
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("Traceback", err)
        self.assertIn("warning:", err)
        self.assertIn("runners.runner-1.tasks_done", err)

    def test_one_runners_tasks_done_that_is_no_number_reads_as_zero_too(self):
        (self.q / "work.json").write_text(json.dumps({"status": "running", "scope": ["0002-second"], "runner": "runner",
                                                      "runner_spawned_at": iso(time.time() - 60),
                                                      "runner_tasks_done": [3]}))
        code, _, out, err = self.ccp("tasks", "claim", "0002", root=self.main)
        self.assertEqual(code, 0, out + err)
        self.assertIn("runner_tasks_done", err)

    def test_a_whole_number_written_as_text_still_counts(self):
        self.slots(tasks_done="4")
        code, _, out, err = self.claim()
        self.assertEqual(code, 7, out + err)
        self.assertNotIn("not a whole number", err)


class RotationDueCommand(RotationFixture, unittest.TestCase):
    """`ccp tasks rotation-due`: the rule claim enforces, asked without claiming."""

    def due(self, *holder):
        code, body, out, err = self.ccp("tasks", "rotation-due", *holder, root=self.main)
        return code, body, out + err

    def test_it_answers_due_at_four_tasks_and_not_due_below_them(self):
        self.slots(tasks_done=3)
        code, body, out = self.due("--holder", "runner-1")
        self.assertEqual((code, body["due"], body["slot"]), (0, False, "runner-1"), out)
        self.span("runner-1", 900000, time.time() - 60)  # a large request context does not make it due
        code, body, out = self.due("--holder", "runner-1")
        self.assertEqual((code, body["due"]), (0, False), out)
        self.slots(tasks_done=4)
        code, body, out = self.due("--holder", "runner-1")
        self.assertEqual((code, body["due"], body["trigger"]), (0, True, "tasks"), out)
        self.assertEqual(body["rotate"], "team.sh runner rotate --slot runner-1")

    def test_a_rotated_slot_is_not_due(self):
        self.slots(tasks_done=4, rotated_at=iso(time.time()))
        code, body, out = self.due("--holder", "runner-1")
        self.assertEqual((code, body["due"]), (0, False), out)

    def test_one_runner_needs_no_holder(self):
        (self.q / "work.json").write_text(json.dumps({"status": "running", "scope": ["0002-second"], "runner": "runner",
                                                      "runner_spawned_at": iso(time.time() - 60), "runner_tasks_done": 4}))
        code, body, out = self.due()
        self.assertEqual((code, body["due"], body["trigger"]), (0, True, "tasks"), out)

    def test_a_holder_that_is_no_slot_is_refused(self):
        self.slots(tasks_done=0)
        code, body, out = self.due("--holder", "runner-9")
        self.assertEqual((code, body), (2, None), out)
        self.assertIn("runner-1", out)


if __name__ == "__main__":
    unittest.main()
