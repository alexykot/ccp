"""A plane-launched `claude -p` (SPEC §24.3, house rule E8): its environment, the session id recorded before its
launch (§23.7), its JSON, its quota stop."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from ccp import estimator, headless, schema
from ccp.queue import QueueError

from tests.architect_fixture import Harness

# A stub `claude` for the estimator seat: it writes its argv and the launch records already in the queue as it starts.
ESTIMATOR_STUB = """#!/usr/bin/env python3
import json, os, sys
out, launches = os.environ["CCP_TEST_STUB_OUT"], os.environ["CCP_TEST_STUB_LAUNCHES"]
open(out + ".argv", "w").write(json.dumps(sys.argv[1:]))
open(out + ".launches", "w").write(json.dumps(sorted(os.listdir(launches)) if os.path.isdir(launches) else []))
print(json.dumps({"type": "result", "is_error": False, "result": "{}", "session_id": "stub"}))
"""


class HeadlessEnv(unittest.TestCase):
    def test_tags_project_and_seat_and_keeps_other_attributes(self):
        keys = {k: "k" for k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
        with mock.patch.dict(os.environ, {"OTEL_RESOURCE_ATTRIBUTES": "team=x,ccp.project_id=old", **keys}):
            env = headless.headless_env("demo", "docs-audit")
        self.assertEqual(env["OTEL_RESOURCE_ATTRIBUTES"], "team=x,ccp.project_id=demo,ccp.seat=docs-audit")
        for k in keys:
            self.assertNotIn(k, env)


class ClaudeArgv(unittest.TestCase):
    def test_the_keys_are_stripped_and_the_seat_s_override_is_the_binary(self):
        sid = str(uuid.uuid4())
        with mock.patch.dict(os.environ, {"CCP_TEST_SEAT_CLAUDE_BIN": "/opt/stub-claude"}):
            argv = headless.claude_argv("CCP_TEST_SEAT_CLAUDE_BIN", "Do it.", ["--output-format", "json"], session_id=sid)
        self.assertEqual(argv, ["env", "-u", "ANTHROPIC_API_KEY", "-u", "CLAUDE_API_KEY", "-u", "ANTHROPIC_AUTH_TOKEN",
                                "/opt/stub-claude", "-p", "Do it.", "--session-id", sid, "--output-format", "json"])
        with mock.patch.dict(os.environ, {"CCP_TEST_SEAT_CLAUDE_BIN": ""}):  # empty counts as unset
            self.assertEqual(headless.claude_argv("CCP_TEST_SEAT_CLAUDE_BIN", "x", [], session_id=sid)[7:],
                             ["claude", "-p", "x", "--session-id", sid])


class TheLaunchRecord(Harness):
    """§23.7: every headless child runs under a session id ccp chose and recorded in QUEUE_ROOT/headless/ before it
    launched it; the architect's pass and the estimator's call, each with a stub named by the seat's override."""

    def records(self) -> dict[str, dict]:
        d = self.q / headless.LAUNCH_DIR
        return {f.name: json.loads(f.read_text()) for f in sorted(d.glob("*.json"))} if d.is_dir() else {}

    def estimate(self, run_id: str = "r1") -> tuple[list[str], list[str]]:
        """One estimator call against the stub: (its argv, the launch records in the queue as it started)."""
        stub = self.q / "estimator-stub"
        stub.write_text(ESTIMATOR_STUB)
        stub.chmod(0o755)
        out = str(self.q / "estimator-stub-out")
        with mock.patch.dict(os.environ, {"CCP_ESTIMATOR_CLAUDE_BIN": str(stub), "CCP_TEST_STUB_OUT": out,
                                          "CCP_TEST_STUB_LAUNCHES": str(self.q / headless.LAUNCH_DIR)}):
            estimator.call(self.p.cfg, self.q, "Estimate this task.", run_id, "0003-t3")
        return json.loads(Path(out + ".argv").read_text()), json.loads(Path(out + ".launches").read_text())

    @staticmethod
    def session_id(argv: list[str]) -> str:
        return argv[argv.index("--session-id") + 1]

    def test_the_record_exists_before_the_child_starts(self):
        argv, seen = self.estimate()
        self.assertEqual(seen, [f"{self.session_id(argv)}.json"])

    def test_the_architect_s_child_runs_under_the_recorded_id(self):
        self.stub_report([])
        code, res, _ = self.dpj("architect", "run", "--force")
        self.assertEqual(code, 0, res)
        argv = json.loads(Path(f"{self.report}.argv").read_text())
        sid = self.session_id(argv)
        self.assertEqual(argv.index("--session-id"), argv.index("-p") + 2)  # after the prompt
        self.assertEqual(json.loads(Path(f"{self.report}.launches").read_text()), [f"{sid}.json"])
        rec = self.records()[f"{sid}.json"]
        self.assertEqual((rec["session_id"], rec["seat"], rec["project_id"], rec["ref"]),
                         (sid, "architect-pass", self.p.cfg.project_id, res["review_id"]))

    def test_the_estimator_s_child_runs_under_the_recorded_id(self):
        argv, _ = self.estimate("r7")
        sid = self.session_id(argv)
        self.assertEqual(argv.index("--session-id"), argv.index("-p") + 2)  # after the prompt
        recs = self.records()
        self.assertEqual(list(recs), [f"{sid}.json"])
        rec = recs[f"{sid}.json"]
        self.assertEqual((rec["session_id"], rec["seat"], rec["project_id"], rec["ref"]),
                         (sid, estimator.SEAT, self.p.cfg.project_id, "r7"))
        argv2, _ = self.estimate("r7")  # each call is its own launch, under its own id
        self.assertNotEqual(self.session_id(argv2), sid)
        self.assertEqual(len(self.records()), 2)

    def test_the_record_matches_its_contract(self):
        with tempfile.TemporaryDirectory() as qd:
            sid = headless.record_launch(Path(qd), seat="estimator", project_id="demo", ref="r1")
            rec = json.loads((Path(qd) / headless.LAUNCH_DIR / f"{sid}.json").read_text())
        contract = json.loads(headless.LAUNCH_SCHEMA.read_text())
        self.assertEqual(str(uuid.UUID(sid)), sid)
        self.assertEqual(schema.schema_errors(rec, contract), [])
        self.assertEqual(sorted(rec), ["launched_at", "project_id", "ref", "seat", "session_id"])  # ids and a time only
        self.assertTrue(schema.schema_errors({**rec, "prompt": "x"}, contract))
        self.assertTrue(schema.schema_errors({**rec, "session_id": "stub"}, contract))
        at = datetime(2026, 12, 10, 11, 0, tzinfo=timezone.utc)
        self.assertEqual(headless.launch_record(sid, "estimator", "demo", "r1", at)["launched_at"], "2026-12-10T11:00:00Z")

    def test_a_record_that_breaks_its_contract_is_refused_and_not_written(self):
        with tempfile.TemporaryDirectory() as qd:
            with self.assertRaises(QueueError):
                headless.record_launch(Path(qd), seat="", project_id="demo", ref="r1")
            self.assertFalse((Path(qd) / headless.LAUNCH_DIR).exists())

    def test_a_failed_write_refuses_the_launch(self):
        (self.q / headless.LAUNCH_DIR).write_text("a file where the records' directory would go\n")
        with self.assertRaises(RuntimeError):
            self.estimate()
        self.stub_report([])
        code, res, _ = self.dpj("architect", "run", "--force")
        self.assertEqual((code, res["outcome"]), (1, "failed"), res)
        self.assertFalse(Path(f"{self.report}.argv").exists())  # neither seat launched
        self.assertFalse((self.q / "estimator-stub-out.argv").exists())


class ClaudeJson(unittest.TestCase):
    def test_the_result_entry_of_a_list_or_the_last_object_line(self):
        res = {"type": "result", "result": "done"}
        self.assertEqual(headless.parse_claude_json(json.dumps([{"type": "system"}, res])), res)
        self.assertEqual(headless.parse_claude_json(f"noise\n{json.dumps(res)}\n"), res)
        self.assertEqual(headless.parse_claude_json(""), {})


class Quota(unittest.TestCase):
    def test_a_limit_error_is_a_session_stop_with_its_reset(self):
        res = {"is_error": True, "result": "5-hour limit reached; resets at 2026-11-22T10:00:00+00:00"}
        self.assertEqual(headless.detect_quota(res, "", ""), (True, "session", "2026-11-22T10:00:00Z"))

    def test_a_credit_error_and_a_clean_result(self):
        self.assertEqual(headless.detect_quota({"is_error": True, "result": "credit balance too low"}, "", "")[:2],
                         (True, "credit"))
        self.assertEqual(headless.detect_quota({"result": "ok"}, "", ""), (False, None, None))


if __name__ == "__main__":
    unittest.main()
