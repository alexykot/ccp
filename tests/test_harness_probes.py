"""scripts/harness-probes.py, the plane-development probes of what a headless `claude -p` shows at the points
ADR-0047's hook rests on, against a stub `claude` named by CCP_PROBE_CLAUDE_BIN (the fence names none)."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from tests.helpers import PLANE_ROOT

SCRIPT = PLANE_ROOT / "scripts" / "harness-probes.py"
_spec = importlib.util.spec_from_file_location("harness_probes_under_test", SCRIPT)
probes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(probes)

SECRET = "stub-secret-value"
# A stub `claude`: `--version`, or one `-p` call that feeds its settings' PreToolUse hook the Bash command (the
# prompt's last line), runs what the hook leaves, and prints a result. It logs its argv and which stripped keys it saw.
STUB = f"""#!/usr/bin/env python3
import json, os, subprocess, sys, uuid
a = sys.argv[1:]
log = os.environ["CCP_PROBE_STUB_LOG"]
with open(log, "a") as fh:
    fh.write(json.dumps({{"argv": a, "keys": sorted(k for k in {list(probes.STRIP_KEYS)!r} if k in os.environ)}}) + "\\n")
if a == ["--version"]:
    print("9.9.9 (stub)")
    sys.exit(0)
def opt(name):
    return a[a.index(name) + 1] if name in a else None
sid = opt("--session-id") or opt("--resume") or str(uuid.uuid4())
command = opt("-p").strip().splitlines()[-1]
hook = json.load(open(opt("--settings")))["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
tool_input = {{"command": command, "description": "probe"}}
event = {{"session_id": sid, "transcript_path": "/stub/t.jsonl", "cwd": os.getcwd(), "hook_event_name": "PreToolUse",
         "tool_name": "Bash", "tool_input": tool_input, "permission_mode": "default"}}
out = subprocess.run(hook, shell=True, input=json.dumps(event), capture_output=True, text=True).stdout
if out.strip():
    tool_input = json.loads(out)["hookSpecificOutput"]["updatedInput"]
subprocess.run(["bash", "-c", tool_input["command"]], capture_output=True, env={{**os.environ, "CLAUDE_CODE_STUB_SECRET": "{SECRET}"}})
other = os.environ.get("CCP_PROBE_STUB_OTHER_ID")
print(json.dumps({{"type": "result", "is_error": False, "result": "done", "session_id": str(uuid.uuid4()) if other else sid}}))
"""


class HarnessProbes(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.d = Path(self._d.name)
        self.stub = self.d / "claude-stub"
        self.stub.write_text(STUB)
        self.stub.chmod(0o755)
        self.log = self.d / "stub-log.jsonl"
        self.env = {**os.environ, "CCP_PROBE_CLAUDE_BIN": str(self.stub), "CCP_PROBE_STUB_LOG": str(self.log),
                    **{k: "k" for k in probes.STRIP_KEYS}}

    def tearDown(self):
        self._d.cleanup()

    def run_script(self, *args, **env) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(SCRIPT), *args], capture_output=True, text=True,
                              env={**self.env, **env}, cwd=self.d, timeout=120)

    def calls(self) -> list[dict]:
        return [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.is_file() else []

    def results(self, r: subprocess.CompletedProcess) -> dict[str, dict]:
        return {o["probe"]: o for o in map(json.loads, r.stdout.splitlines()[1:])}

    def test_list_prints_the_probe_names_and_launches_nothing(self):
        r = self.run_script("--list")
        self.assertEqual((r.returncode, r.stdout.splitlines()), (0, list(probes.PROBES)), r.stderr)
        self.assertEqual(self.calls(), [])

    def test_a_run_prints_the_version_then_one_answer_a_probe(self):
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], "9.9.9 (stub)")
        res = self.results(r)
        self.assertEqual(list(res), list(probes.PROBES))
        self.assertTrue(all(o["ok"] for o in res.values()), res)
        for name in ("session-id", "session-id-unpersisted"):
            seen = res[name]["observed"]
            self.assertEqual((seen["hook_session_ids"], seen["result_session_id"]),
                             ([seen["session_id"]], seen["session_id"]))
        resume = res["resume"]["observed"]
        self.assertEqual((resume["resumed_hook_session_ids"], resume["same"]), ([resume["session_id"]], True))
        self.assertEqual((res["rewrite"]["observed"]["original_ran"], res["rewrite"]["observed"]["rewritten_ran"]),
                         (False, True))
        self.assertIn("CLAUDE_CODE_STUB_SECRET", res["bash-env"]["observed"]["names"])
        self.assertNotIn(SECRET, r.stdout)  # names, never values

    def test_each_call_strips_the_keys_and_carries_the_probe_flags(self):
        self.run_script("--model", "sonnet")
        calls = [c for c in self.calls() if c["argv"] != ["--version"]]
        self.assertEqual(len(calls), 6)  # one call a probe, two for resume
        for c in self.calls():
            self.assertEqual(c["keys"], [])
        for c in calls:
            a = c["argv"]
            self.assertEqual((a[a.index("--model") + 1], a[a.index("--max-budget-usd") + 1],
                              a[a.index("--output-format") + 1], a[a.index("--allowedTools") + 1]),
                             ("sonnet", "0.25", "json", "Bash"))
        by = [c["argv"] for c in calls]
        self.assertNotIn("--no-session-persistence", by[0])
        self.assertIn("--no-session-persistence", by[1])
        self.assertEqual(by[3][by[3].index("--resume") + 1], by[2][by[2].index("--session-id") + 1])
        self.assertEqual(self.run_script("--list").returncode, 0)
        self.run_script()
        self.assertEqual(self.calls()[-1]["argv"][self.calls()[-1]["argv"].index("--model") + 1], "haiku")

    def test_another_session_id_than_the_one_passed_is_not_ok(self):
        r = self.run_script(CCP_PROBE_STUB_OTHER_ID="1")
        res = self.results(r)
        self.assertEqual(r.returncode, 1)
        self.assertEqual((res["session-id"]["ok"], res["session-id-unpersisted"]["ok"]), (False, False))
        seen = res["session-id"]["observed"]
        self.assertNotEqual(seen["result_session_id"], seen["session_id"])

    def test_no_claude_runs_no_probe(self):
        r = self.run_script(CCP_PROBE_CLAUDE_BIN=str(self.d / "missing"))
        self.assertEqual((r.returncode, r.stdout), (1, ""))

    def test_the_hook_logs_only_the_ids_and_answers_a_rewrite(self):
        log = self.d / "hook.jsonl"
        event = {"session_id": "s1", "agent_id": "a1", "agent_type": "t1", "hook_event_name": "PreToolUse",
                 "tool_name": "Bash", "tool_input": {"command": "echo secret", "timeout": 5},
                 "transcript_path": "/x", "cwd": "/y"}
        self.assertEqual(probes.hook(log, None, json.dumps(event)), "")
        out = json.loads(probes.hook(log, "touch b", json.dumps(event)))
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"], {"command": "touch b", "timeout": 5})
        rows = [json.loads(x) for x in log.read_text().splitlines()]
        self.assertEqual(rows, [{k: event[k] for k in probes.HOOK_KEYS}] * 2)
        self.assertNotIn("secret", log.read_text())

    def test_the_session_ids_are_uuids(self):
        r = self.run_script()
        sid = self.results(r)["session-id"]["observed"]["session_id"]
        self.assertEqual(str(uuid.UUID(sid)), sid)


if __name__ == "__main__":
    unittest.main()
