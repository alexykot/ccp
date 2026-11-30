"""The prompt audit (SPEC §23.8): `ccp.promptaudit.write`, the one function every prompt audit is written through, run
against a scratch queue; the writer's audit, redacted by the writer alone and holding the hash and the length, never
the text; `ccp prompt`'s audit and the keys that are ended; the audits an on-demand prune lists, aged by their name;
and a writer that fails."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from ccp import estimator, health, promptaudit
from ccp.queue import OBS, QueueError, lib
from tests.helpers import Product
from tests.toolkit_fixture import ToolkitFixture


class Write(unittest.TestCase):
    PROMPT = "Do the task.\nThen report."
    ARGV = ["claude", "-p", PROMPT, "--x"]

    def setUp(self):
        q = tempfile.TemporaryDirectory()
        self.addCleanup(q.cleanup)
        self.q = Path(q.name)

    def audit(self, ref: str) -> dict:
        return json.loads((self.q / ref).read_text())

    def test_the_ref_names_the_audit_written_with_the_fields_given(self):
        ref = promptaudit.write(self.q, task_id="t1", phase="estimate", argv=self.ARGV, prompt=self.PROMPT,
                                actor=lib.LEAD, project_id="demo", git_head="abc1234", notes="a note", worktree=None)
        self.assertTrue(ref.startswith("prompts/t1/") and ref.endswith("_estimate.json"), ref)
        audit = self.audit(ref)
        self.assertEqual((audit["task_id"], audit["phase"], audit["actor"], audit["project_id"]),
                         ("t1", "estimate", lib.LEAD, "demo"))
        self.assertEqual((audit["git_head"], audit["notes"]), ("abc1234", "a note"))
        self.assertIsNone(audit["worktree"])  # a field given as None is not passed
        self.assertEqual(audit["prompt_chars"], len(self.PROMPT))
        self.assertNotIn("prompt_body", audit)
        self.assertEqual(audit["argv"], ["claude", "-p", "<prompt>", "--x"])  # the writer redacts, the caller passes it whole

    def test_a_named_prompt_file_is_the_prompt_and_a_field_keeps_its_dashes(self):
        f = self.q / "prompt.txt"
        f.write_text(self.PROMPT)
        ref = promptaudit.write(self.q, task_id="t1", phase="implement", argv=["Agent", "x"], prompt_file=f,
                                actor=lib.LEAD, project_id="demo", durable_task_path="docs/delivery/tasks/t1.md", spec_refs='["S1"]')
        audit = self.audit(ref)
        self.assertEqual(audit["prompt_chars"], len(self.PROMPT))
        self.assertEqual((audit["durable_task_path"], audit["spec_refs"]), ("docs/delivery/tasks/t1.md", ["S1"]))
        with self.assertRaises(ValueError):
            promptaudit.write(self.q, task_id="t1", phase="implement", argv=[])
        with self.assertRaises(ValueError):
            promptaudit.write(self.q, task_id="t1", phase="implement", argv=[], prompt="x", prompt_file=f)

    def test_a_writer_that_fails_raises_with_its_message(self):
        with self.assertRaises(QueueError) as ctx:
            promptaudit.write(self.q, task_id="t1", phase="estimate", argv=self.ARGV, prompt=self.PROMPT,
                              actor="nobody", project_id="demo")
        self.assertTrue(str(ctx.exception).startswith("write-prompt-audit failed: "), str(ctx.exception))
        self.assertIn("invalid actor", str(ctx.exception))
        self.assertEqual(ctx.exception.code, 1)
        self.assertEqual([p for p in self.q.rglob("*") if p.is_file()], [])



def stamp(days_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y%m%dT%H%M%SZ")


class PromptAudit(ToolkitFixture, unittest.TestCase):
    def plane(self, **prompts) -> None:
        pj = dict(self.PLANE_JSON, prompts={**self.PLANE_JSON["prompts"], **prompts})
        (self.runner / "docs/delivery/plane.json").write_text(json.dumps(pj))

    def render(self) -> tuple[dict, dict, str]:
        code, _, out, err = self.ccp("tasks", "claim", "0002")
        self.assertEqual(code, 0, out + err)
        code, body, out, err = self.ccp("prompt", "implement", "0002", "--base", "abc1234")
        self.assertEqual(code, 0, out + err)
        audit = json.loads((self.q / body["prompt_ref"]).read_text())
        return body, audit, Path(body["prompt_path"]).read_text()

    def test_an_audit_has_the_hash_and_no_text(self):
        body, audit, text = self.render()
        self.assertNotIn("prompt_body", audit)
        self.assertEqual(audit["prompt_sha256"], hashlib.sha256(text.encode()).hexdigest())
        self.assertEqual(audit["prompt_chars"], len(text))
        self.assertEqual((audit["task_id"], audit["session_id"]), ("0002-second", body["run_id"]))
        run = json.loads((self.q / "runs/0002-second/implement.json").read_text())
        self.assertEqual(run["prompt_ref"], body["prompt_ref"])  # the run binds without the text

    def test_the_ended_keys_a_product_still_sets_keep_no_text_and_prune_no_audit(self):
        d = self.q / "prompts" / "0001-first"
        d.mkdir(parents=True)
        old = d / f"{stamp(30)}_implement.json"
        old.write_text(json.dumps({"prompt_sha256": "0" * 64}))
        self.plane(keep_body=True, audit_keep_days=7)
        _, audit, _ = self.render()
        self.assertNotIn("prompt_body", audit)
        self.assertTrue(old.exists())

    def test_the_audit_matches_its_schema(self):
        schema = json.loads((OBS.parent.parent / "contracts/prompt_audit.schema.json").read_text())
        _, audit, _ = self.render()
        self.assertLessEqual(set(audit), set(schema["properties"]))
        self.assertLessEqual(set(schema["required"]), set(audit))
        self.assertNotIn("prompt_body", schema["required"])

    def test_a_stray_actor_in_the_env_audits_as_the_runner(self):
        with mock.patch.dict(os.environ, {"ACTOR": "nobody"}):
            _, audit, _ = self.render()
        self.assertEqual(audit["actor"], lib.RUNNER)

    def test_an_unknown_estimate_actor_falls_back(self):
        with mock.patch.object(estimator, "run", return_value={"ok": True}) as run:
            self.ccp("tasks", "estimate", "0001", "--actor", "nobody")
            self.assertEqual(run.call_args.args[6], "system")
            run.reset_mock()
            self.ccp("tasks", "estimate", "0001", "--actor", lib.LEAD)
            self.assertEqual(run.call_args.args[6], lib.LEAD)


class Prune(unittest.TestCase):
    NOW = datetime(2026, 11, 9, 12, 0, tzinfo=timezone.utc)

    def test_candidates_are_aged_by_the_stamp_and_only_audits_count(self):
        a, b = Path("prompts/0001-a"), Path("prompts/0002-b")
        old, mid, new = a / "20261001T000000Z_implement.json", a / "20261105T000000Z_review.json", a / "20261108T000000Z_verify.json"
        other_old = b / "20261002T000000Z_implement.json"
        not_audits = [a / "implement-prompt.md", a / "notes.json", a / "20261399T000000Z_bad.json",  # not a date
                      a / "20261001T000000Z.json", a / "implement-env.json", Path("prompts/_runner/x/y.txt")]
        every = [new, old, mid, other_old, *not_audits]  # no file exists: only names and the clock count
        got = promptaudit.prune_candidates(every, 7, None, self.NOW)
        self.assertEqual(sorted(got), sorted([old, other_old]))  # stamped before 2 Nov; 5 Nov is inside the age
        self.assertEqual(promptaudit.prune_candidates(every, 0, None, self.NOW), [old, mid, new, other_old])
        self.assertEqual(promptaudit.prune_candidates(every, None, 1, self.NOW), [mid, old])  # newest of a/ stays; b/ has one
        self.assertEqual(promptaudit.prune_candidates(every, None, 0, self.NOW), [new, mid, old, other_old])
        self.assertEqual(sorted(promptaudit.prune_candidates(every, 7, 2, self.NOW)), sorted([old, other_old]))
        self.assertEqual(promptaudit.prune_candidates(every, None, None, self.NOW), [])
        self.assertEqual(promptaudit.prune_candidates([], 1, 1, self.NOW), [])
        for path in not_audits:  # whatever the selection, a name that is no audit's is never listed
            self.assertEqual(promptaudit.prune_candidates([path], 0, 0, self.NOW), [])
        self.assertEqual(promptaudit.prune_candidates([str(old)], 7, None, self.NOW), [old])  # a str path is read as a Path

    def run_script(self, qd: Path, env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
        base = {k: v for k, v in os.environ.items() if k != "PRUNE_PROMPTS"}
        return subprocess.run(["bash", str(OBS / "prune-prompts.sh"), *args], capture_output=True, text=True,
                              env={**base, "QUEUE_ROOT": str(qd), **env})

    def test_the_script_lists_the_candidates_and_deletes_only_with_both_guards(self):
        with tempfile.TemporaryDirectory() as td:
            q = Path(td)
            d = q / "prompts" / "0001-a"
            d.mkdir(parents=True)
            old, new = d / "20200101T000000Z_implement.json", d / f"{stamp(1)}_review.json"
            rendered, notes = d / "implement-prompt.md", d / "notes.json"
            for f in (old, new, rendered, notes):
                f.write_text("{}")
            recent = datetime.now(timezone.utc).timestamp()
            for f in (old, new, rendered, notes):  # a copied queue: every mtime is new, the stamp still says how old
                os.utime(f, (recent, recent))
            os.utime(notes, (0, 0))  # an old mtime on a file that is no audit
            r = self.run_script(q, {}, "--older-than-days", "30")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("1 candidate(s)", r.stdout)
            self.assertIn(str(old), r.stdout)
            self.assertNotIn(str(notes), r.stdout)
            self.assertIn("dry-run", r.stdout)
            r = self.run_script(q, {}, "--older-than-days", "30", "--apply")  # --apply alone refuses
            self.assertEqual(r.returncode, 2, r.stdout)
            r = self.run_script(q, {"PRUNE_PROMPTS": "1"}, "--older-than-days", "30")  # the variable alone lists only
            self.assertIn("dry-run", r.stdout)
            self.assertEqual(sorted(p.name for p in d.iterdir()), sorted(f.name for f in (old, new, rendered, notes)))
            r = self.run_script(q, {"PRUNE_PROMPTS": "1"}, "--older-than-days", "30", "--apply")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(f"removed {old}", r.stdout)
            self.assertEqual(sorted(p.name for p in d.iterdir()), sorted(f.name for f in (new, rendered, notes)))
            self.assertEqual(self.run_script(q, {}, "--keep-body").returncode, 2)  # the unknown option stays unknown


class Writer(unittest.TestCase):
    PROMPT = "Do the task.\nThen report."

    def run_writer(self, qd: str, env: dict, *extra: str) -> subprocess.CompletedProcess[str]:
        base = {k: v for k, v in os.environ.items() if k != "ACTOR"}
        return subprocess.run(
            ["bash", str(OBS / "write-prompt-audit.sh"), "--task-id", "t1", "--phase", "estimate", "--prompt-file", "-",
             "--project-id", "demo", "--argv", json.dumps(["claude", "-p", self.PROMPT, "--x"]), *extra],
            input=self.PROMPT, capture_output=True, text=True, env={**base, "QUEUE_ROOT": qd, **env})

    def write(self, *extra: str) -> dict:
        with tempfile.TemporaryDirectory() as qd:
            r = self.run_writer(qd, {}, *extra)
            self.assertEqual(r.returncode, 0, r.stderr)
            return json.loads((Path(qd) / r.stdout.strip().splitlines()[-1]).read_text())

    def test_the_argv_prompt_is_replaced_and_no_text_is_kept(self):
        audit = self.write()
        self.assertNotIn("prompt_body", audit)
        self.assertEqual(audit["argv"], ["claude", "-p", "<prompt>", "--x"])
        self.assertEqual(audit["prompt_chars"], len(self.PROMPT))
        self.assertNotIn("Then report", json.dumps(audit))

    def test_keep_body_is_an_unknown_option(self):
        with tempfile.TemporaryDirectory() as qd:
            r = self.run_writer(qd, {}, "--keep-body")
            self.assertEqual(r.returncode, 2, r.stdout)
            self.assertIn("unknown arg --keep-body", r.stderr)
            self.assertEqual([p for p in Path(qd).rglob("*") if p.is_file()], [])

    def test_an_actor_the_ledger_refuses_writes_no_audit(self):
        retired = lib.LEGACY_ACTORS[0]
        with tempfile.TemporaryDirectory() as qd:
            for env, args in (({"ACTOR": retired}, ()), ({}, ("--actor", "nobody"))):
                r = self.run_writer(qd, env, *args)
                self.assertNotEqual(r.returncode, 0, r.stdout)
                self.assertIn("invalid actor", r.stderr)
                self.assertEqual([p for p in Path(qd).rglob("*") if p.is_file()], [])
            r = self.run_writer(qd, {}, "--actor", lib.LEAD)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads((Path(qd) / r.stdout.strip().splitlines()[-1]).read_text())["actor"], lib.LEAD)


class HealthSizes(unittest.TestCase):
    def test_prompt_sizes_come_from_the_length_without_a_body(self):
        with tempfile.TemporaryDirectory() as qd:
            q = Path(qd)
            pd = q / "prompts" / "0003-t3"
            pd.mkdir(parents=True)
            (pd / "20251009T094000Z_implement.json").write_text(json.dumps({"prompt_chars": 250}))
            (pd / "20251009T095000Z_review.json").write_text(json.dumps({"prompt_body": "x" * 40}))  # from before
            r = health._task_queue(q, "0003-t3", {})
        self.assertEqual((r["prompts"], r["prompt_chars"], r["implement_prompt_chars"]), (2, 290, 250))


class EstimatorAudit(unittest.TestCase):
    def test_the_estimator_passes_its_argv_whole_and_the_writer_redacts_it(self):
        p = Product({})
        self.addCleanup(p.cleanup)
        with tempfile.TemporaryDirectory() as qd:
            stub = Path(qd) / "claude-stub"
            stub.write_text("#!/bin/sh\necho '{}'\n")
            stub.chmod(0o755)
            q = Path(qd) / "queue"
            q.mkdir()
            with mock.patch.dict(os.environ, {"CCP_ESTIMATOR_CLAUDE_BIN": str(stub)}), \
                    mock.patch.object(promptaudit, "write", wraps=promptaudit.write) as write:
                estimator.call(p.cfg, q, "Estimate this task.", "r1", "0003-t3")
            argv = write.call_args.kwargs["argv"]
            self.assertEqual(argv[argv.index("-p") + 1], "Estimate this task.")  # whole: the writer does the redacting
            audit = json.loads(next((q / "prompts").rglob("*_estimate.json")).read_text())
        self.assertEqual(audit["argv"][audit["argv"].index("-p") + 1], "<prompt>")
        self.assertNotIn("prompt_body", audit)


if __name__ == "__main__":
    unittest.main()
