"""The one integration-tip resolver, `queue.integration_tip`, and plane.json loaded whole at a revision,
`config.load_at`: on a scratch repository with a local bare origin (no network)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ccp import config, health, queue, wt
from ccp.queue import QueueError
from tests.git_helpers import git

PLANE = {"project_id": "demo", "verify": {"skip_review": {"paths": ["docs/"], "proof": "true"}}}


class Repo(unittest.TestCase):
    """A work repository on `main` with a plane.json, and a bare origin it pushed `main` to."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.origin, self.work, self.other = base / "origin.git", base / "work", base / "other"
        git(base, "init", "-q", "--bare", "-b", "main", str(self.origin))
        git(base, "init", "-q", "-b", "main", str(self.work))
        self.commit(self.work, config.CONFIG_REL, json.dumps(PLANE))
        git(self.work, "remote", "add", "origin", str(self.origin))
        git(self.work, "push", "-q", "origin", "main")
        git(base, "clone", "-q", str(self.origin), str(self.other))

    def commit(self, repo: Path, name: str, text: str) -> str:
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        git(repo, "add", name)
        git(repo, "commit", "-q", "-m", f"add {name}")
        return git(repo, "rev-parse", "HEAD")

    def push_from_other(self, name: str = "more.txt") -> str:
        """A commit pushed to origin's `main` by another clone: this repository does not have it until it fetches."""
        sha = self.commit(self.other, name, "more\n")
        git(self.other, "push", "-q", "origin", "main")
        return sha

    def cfg(self) -> config.Config:
        return config.load(self.work)


class TheResolver(Repo):
    def test_with_fetch_a_pushed_tip_is_read(self):
        pushed = self.push_from_other()
        self.assertEqual(queue.integration_tip(self.cfg(), "main", fetch=True), pushed)

    def test_without_fetch_the_last_fetched_tip_is_read(self):
        old = git(self.work, "rev-parse", "origin/main")
        self.push_from_other()
        self.assertEqual(queue.integration_tip(self.cfg(), "main", fetch=False), old)
        self.assertEqual(git(self.work, "rev-parse", "origin/main"), old)  # nothing was fetched

    def test_a_failed_fetch_gives_none(self):
        git(self.work, "remote", "set-url", "origin", str(self.origin) + "-gone")
        self.assertIsNone(queue.integration_tip(self.cfg(), "main", fetch=True))
        self.assertTrue(queue.integration_tip(self.cfg(), "main", fetch=False))  # the last-fetched ref still reads

    def test_no_integration_ref_gives_empty(self):
        self.assertEqual(queue.integration_tip(self.cfg(), "trunk", fetch=False), "")
        self.assertEqual(queue.integration_tip(self.cfg(), "trunk", fetch=True), None)  # origin has no such branch

    def test_the_sha_is_the_full_one(self):
        self.assertRegex(queue.integration_tip(self.cfg(), "main", fetch=False), r"^[0-9a-f]{40}$")


class TheCallers(Repo):
    def binding(self, integ: str) -> Path:
        q = self.work.parent / "queue"
        q.mkdir(exist_ok=True)
        (q / "project.yaml").write_text(f"project_id: demo\nintegration_branch: {integ}\n")
        return q

    def test_the_worktree_tip_fetches_and_reads_the_new_tip(self):
        pushed = self.push_from_other()
        self.assertEqual(wt.tip(self.cfg(), self.binding("main")), pushed)

    def test_the_worktree_tip_ignores_a_failed_fetch(self):
        old = git(self.work, "rev-parse", "origin/main")
        git(self.work, "remote", "set-url", "origin", str(self.origin) + "-gone")
        self.assertEqual(wt.tip(self.cfg(), self.binding("main")), old)

    def test_the_worktree_tip_refuses_with_exit_3_when_there_is_none(self):
        with self.assertRaises(QueueError) as cm:
            wt.tip(self.cfg(), self.binding("trunk"))
        self.assertEqual(cm.exception.code, 3)
        self.assertIn("origin/trunk", str(cm.exception))

    def test_the_health_tip_is_the_ref_name_or_the_local_branch_and_fetches_nothing(self):
        old = git(self.work, "rev-parse", "origin/main")
        self.push_from_other()
        self.assertEqual(health.integration_tip(self.cfg(), self.binding("main")), "origin/main")
        self.assertEqual(git(self.work, "rev-parse", "origin/main"), old)
        self.assertEqual(health.integration_tip(self.cfg(), self.binding("trunk")), "trunk")


class ConfigAtARevision(Repo):
    def test_load_at_reads_plane_json_as_committed(self):
        rev = git(self.work, "rev-parse", "HEAD")
        (self.work / config.CONFIG_REL).write_text(json.dumps({"project_id": "changed"}))  # the checkout differs
        cfg = config.load_at(self.work, rev)
        self.assertEqual((cfg.project_id, cfg.verify["skip_review"]), ("demo", PLANE["verify"]["skip_review"]))
        self.assertEqual(config.skip_rules_at(self.work, rev), (cfg.verify, ""))

    def test_load_at_gives_none_without_the_file(self):
        self.assertIsNone(config.load_at(self.work, "no-such-rev"))
        git(self.work, "rm", "-q", config.CONFIG_REL)
        git(self.work, "commit", "-q", "-m", "no plane.json")
        self.assertIsNone(config.load_at(self.work, "HEAD"))
        self.assertEqual(config.skip_rules_at(self.work, "HEAD"), (config.VERIFY_DEFAULTS, ""))

    def test_load_at_raises_when_it_does_not_load(self):
        self.commit(self.work, config.CONFIG_REL, "{not json")
        with self.assertRaises(config.ConfigError):
            config.load_at(self.work, "HEAD")
        rules, why = config.skip_rules_at(self.work, "HEAD", "origin/main")
        self.assertEqual(rules, config.VERIFY_DEFAULTS)
        self.assertIn("plane.json on origin/main does not load", why)


if __name__ == "__main__":
    unittest.main()
