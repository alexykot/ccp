"""SPEC §10.2 step 4 and §23.7: a runner due for rotation, or being drained, is told to write a hand-off for the
task it holds to `progress/<task_id>/handoff.md`, never `work.json`, which only `ccp` writes; the verifier's prompt
names `progress/<task_id>/verdict.json` as the draft that `ccp verify record` reads."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from tests.report_helpers import REPORT_HEAD as HEAD
from tests.rotation_fixture import RotationFixture
from tests.toolkit_fixture import ToolkitFixture

HANDOFF = "$QUEUE_ROOT/progress/<task_id>/handoff.md"


class TheHandOff(RotationFixture, unittest.TestCase):
    def test_a_claim_refused_for_rotation_names_the_hand_off(self):
        self.slots(tasks_done=4)
        code, _, out, err = self.claim()
        self.assertEqual(code, 7, out + err)
        self.assertIn(f"write a hand-off for any task you hold to `{HANDOFF}`", err)
        self.assertNotIn("work.json", err)

    def test_a_drain_asks_for_the_hand_off(self):
        """The single runner's drain: with runner slots, each slot's drain asks it to finish its task instead."""
        (self.q / "work.json").write_text(json.dumps({"status": "running", "scope": ["0002-second"],
                                                      "runner": "runner"}))
        code, out, err = self.team("runner", "stop", "--drain")
        self.assertEqual(code, 0, out + err)
        [act] = json.loads(out)["actions"]
        self.assertEqual(act["action"], "message_teammate")
        self.assertIn(f"write a hand-off for the task you hold to {HANDOFF}", act["message"])
        self.assertNotIn("work.json", act["message"])


class TheDraftVerdict(ToolkitFixture, unittest.TestCase):
    def test_the_verify_prompt_names_the_draft_path(self):
        self.ccp("tasks", "claim", "0002")
        code, body, out, err = self.ccp("prompt", "verify", "0002", "--pr", "7", "--head", HEAD)
        self.assertEqual(code, 0, out + err)
        text = Path(body["prompt_path"]).read_text()
        draft = f"{self.q}/progress/0002-second/verdict.json"
        self.assertIn(f"Draft your verdict with Write at `{draft}`", text)
        self.assertIn(f"verify record {draft}`", text)


if __name__ == "__main__":
    unittest.main()
