"""A command on a task's merge base (SPEC §12.1): `ccp wt create --kind base --task ID --sha HEAD -- COMMAND`."""
from __future__ import annotations

import json
import os
import signal
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from ccp import config, wt
from tests.git_helpers import git
from tests.wt_fixture import WtFixture

FEATURE_TEST = """import unittest


class Feature(unittest.TestCase):
    def test_feature(self):
        from feature import answer
        self.assertEqual(answer(), 42)
"""


class OnTheMergeBase(WtFixture, unittest.TestCase):
    """A task branch that adds a test and the code it needs; the integration branch moved on since."""

    def setUp(self):
        super().setUp()
        self.base = self.head()
        work = Path(self._tmp.name) / "work"
        git(self.main, "worktree", "add", "-q", "-b", "task/0002-second", str(work), "origin/main")
        (work / "feature.py").write_text("def answer():\n    return 42\n")
        (work / "tests").mkdir()
        (work / "tests" / "test_feature.py").write_text(FEATURE_TEST)
        git(work, "add", "feature.py", "tests/test_feature.py")
        git(work, "commit", "-q", "-m", "Task 0002: the feature and its test")
        git(work, "push", "-q", "-u", "origin", "task/0002-second")
        self.pr_head = git(work, "rev-parse", "HEAD")
        self.write("later.txt", "the integration branch moved on\n")
        git(self.main, "add", "later.txt")
        git(self.main, "commit", "-q", "-m", "later")
        git(self.main, "push", "-q", "origin", "main")
        self.tip = self.head()

    def base_run(self, *command: str, sha: str | None = None, extra: tuple[str, ...] = ()):
        args = ["create", "--kind", "base", "--task", "0002", *(["--sha", sha or self.pr_head]), *extra]
        code, _, body, err = self.wt(*args, *(["--", *command] if command else []))
        i = body.rfind("\n{")
        result = json.loads(body[i + 1 if i >= 0 else 0:]) if "{" in body else None
        return code, result, body, err

    def assert_nothing_left(self, name: str = "base-0002") -> None:
        self.assertFalse((self.main / config.WORKTREES_DIR / name).exists())
        self.assertFalse((self.q / "worktrees" / f"{name}.json").exists())
        self.assertNotIn(name, git(self.main, "worktree", "list"))

    def test_the_heads_test_fails_on_the_merge_base_and_nothing_is_left(self):
        code, res, body, err = self.base_run(
            "sh", "-c", f"git checkout -q {self.pr_head} -- tests/test_feature.py && "
                        f"{sys.executable} -B -m unittest tests.test_feature")
        self.assertEqual(code, 1, err)
        self.assertIn("No module named 'feature'", body)
        self.assertIn("FAILED", body)
        self.assertEqual((res["exit"], res["ok"], res["removed"]), (1, False, True))
        self.assertEqual((res["merge_base"], res["head"], res["name"]), (self.base, self.pr_head, "base-0002"))
        self.assert_nothing_left()

    def test_it_runs_detached_at_the_merge_base_and_passes_the_commands_exit_code(self):
        code, res, body, err = self.base_run("git", "rev-parse", "HEAD")
        self.assertEqual(code, 0, err)
        self.assertIn(self.base, body)
        self.assertNotEqual(self.base, self.tip)
        self.assertEqual((res["exit"], res["ok"], res["integration"]), (0, True, "origin/main"))
        self.assertEqual(self.base_run("sh", "-c", "exit 5")[0], 5)
        self.assert_nothing_left()

    def test_it_is_recorded_while_its_command_runs(self):
        code, _, body, err = self.base_run("cat", str(self.q / "worktrees" / "base-0002.json"))
        self.assertEqual(code, 0, err)
        st = json.loads(body[:body.rfind("\n{") + 1])
        self.assertEqual((st["kind"], st["seat"], st["tag"], st["sha"], st["head"]),
                         ("base", "ver", "base", self.base, self.pr_head))
        self.assertIsNone(st["branch"])
        self.assert_nothing_left()

    def test_setup_and_teardown_run_around_the_command(self):
        log = Path(self._tmp.name) / "hooks.log"
        self.plane(env={"setup": f"echo setup {{kind}} >> {log}", "teardown": f"echo teardown {{name}} >> {log}"})
        code, _, _, err = self.base_run("sh", "-c", f"echo command >> {log}")
        self.assertEqual(code, 0, err)
        self.assertEqual(log.read_text().split("\n")[:3], ["setup base", "command", "teardown base-0002"])
        self.assert_nothing_left()

    def test_a_command_that_cannot_be_found_is_127_and_its_worktree_is_removed(self):
        code, res, _, err = self.base_run("no-such-command-anywhere")
        self.assertEqual((code, res["exit"]), (127, 127), err)
        self.assert_nothing_left()

    def test_a_signal_ending_the_command_is_128_plus_the_signal(self):
        code, _, _, _ = self.base_run("sh", "-c", "kill -TERM $$")
        self.assertEqual(code, 143)
        self.assert_nothing_left()

    def test_refusals(self):
        code, _, _, err = self.base_run()
        self.assertEqual(code, 125, err)  # no command
        self.assertIn("not its command's exit code", err)
        code, _, _, err = self.wt("create", "--kind", "base", "--task", "0002", "--", "true")
        self.assertEqual(code, 125, err)  # no --sha
        code, _, _, err = self.wt("create", "--kind", "ver", "--task", "0002", "--sha", self.pr_head, "--", "true")
        self.assertEqual(code, 2, err)  # only a base worktree runs a command
        self.assertFalse((self.main / config.WORKTREES_DIR / "ver-0002").exists())
        code, _, _, err = self.base_run("true", sha="f" * 40)
        self.assertEqual(code, 125, err)
        self.assertIn("no merge base", err)
        other = self.wt("create", "--kind", "ver", "--task", "0002", "--sha", self.pr_head)[1]["path"]
        code, _, _, err = self.base_run("true", extra=("--name", "base-0002"))
        self.assertEqual(code, 0, err)
        (self.main / config.WORKTREES_DIR / "base-0002").mkdir()
        code, res, _, err = self.base_run("true", extra=("--name", "base-0002"))
        self.assertEqual(code, 125, err)  # never one it did not make
        self.assertIsNone(res)  # a refusal prints no result: nothing ran
        self.assertTrue((self.main / config.WORKTREES_DIR / "base-0002").is_dir())
        self.assertTrue(Path(other).is_dir())

    def test_head_is_the_callers_own_head_and_a_sha_naming_no_commit_is_its_own_refusal(self):
        work = Path(self._tmp.name) / "work"  # the task branch's checkout; the main checkout is at the tip
        self.assertNotEqual(git(self.main, "rev-parse", "HEAD"), self.pr_head)
        code, _, body, err = self.ccp("wt", "create", "--kind", "base", "--task", "0002", "--sha", "HEAD", "--",
                                      "git", "rev-parse", "HEAD", root=work)
        self.assertEqual(code, 0, err)
        res = json.loads(body[body.rfind("\n{") + 1:])
        self.assertEqual((res["head"], res["merge_base"]), (self.pr_head, self.base))
        self.assert_nothing_left()
        code, _, body, err = self.ccp("wt", "create", "--kind", "base", "--task", "0002", "--sha", "nope", "--", "true",
                                      root=work)
        self.assertEqual(code, 125, err)
        self.assertIn("nope", err)
        self.assert_nothing_left()

    def test_its_own_refusal_differs_from_a_command_exiting_2_or_3(self):
        self.assertEqual(self.base_run("sh", "-c", "exit 2")[0], 2)
        self.assertEqual(self.base_run("sh", "-c", "exit 3")[0], 3)
        self.assertEqual(self.base_run("true", sha="f" * 40)[0], 125)
        self.assertEqual(self.wt("create", "--kind", "base", "--task", "0099", "--sha", self.pr_head, "--", "true")[0],
                         125)  # no such task
        self.assert_nothing_left()

    def test_a_failure_saving_its_record_leaves_nothing(self):
        real = wt.save

        def save(q, st):
            if "head" in st:
                raise OSError("disk full")
            real(q, st)

        with mock.patch.object(wt, "save", save):
            code, res, _, err = self.base_run("true")
        self.assertEqual(code, 125, err)
        self.assertIn("disk full", err)
        self.assertIsNone(res)
        self.assert_nothing_left()

    def test_a_failure_after_the_worktree_is_added_leaves_nothing(self):
        with mock.patch.object(wt, "save", side_effect=OSError("disk full")):
            code, _, _, err = self.base_run("true")
        self.assertEqual(code, 125, err)
        self.assert_nothing_left()

    def test_a_command_that_outlives_the_timeout_is_killed_with_its_children(self):
        started = time.monotonic()
        code, res, _, err = self.base_run("sh", "-c", "sleep 30 & sleep 30", extra=("--timeout", "1"))
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual((code, res["exit"], res["timed_out"], res["ok"]), (124, 124, True, False), err)
        self.assertIn("--timeout 1 s", err)
        self.assert_nothing_left()
        code, res, _, err = self.base_run("true", extra=("--timeout", "60"))
        self.assertEqual((code, res["timed_out"]), (0, False), err)

    def test_the_timeout_defaults_to_the_hook_time_limit(self):
        started = time.monotonic()
        with mock.patch.dict(config.ENV_DEFAULTS, {"timeout_seconds": 1}):
            code, res, _, err = self.base_run("sleep", "30")
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual((code, res["timed_out"]), (124, True), err)
        self.assert_nothing_left()

    def test_timeout_refusals(self):
        for bad in ("0", "-1", "soon", "\u00b2", "1.5"):  # a digit that is not ASCII, too: a refusal, no traceback
            code, _, _, err = self.base_run("true", extra=("--timeout", bad))
            self.assertEqual(code, 125, err)
        code, _, _, err = self.wt("create", "--kind", "ver", "--task", "0002", "--sha", self.pr_head, "--timeout", "5")
        self.assertEqual(code, 2, err)
        self.assertFalse((self.main / config.WORKTREES_DIR / "ver-0002").exists())
        self.assert_nothing_left()

    def test_a_sigterm_to_ccp_stops_the_command_and_leaves_nothing(self):
        got: list[int] = []
        previous = signal.signal(signal.SIGTERM, lambda n, _f: got.append(n))  # never the test process's death
        self.addCleanup(signal.signal, signal.SIGTERM, previous)
        mine = signal.getsignal(signal.SIGTERM)
        started = time.monotonic()
        code, res, _, err = self.base_run("sh", "-c", "kill -TERM $PPID; sleep 30")
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual((code, res["exit"], res["signal"], res["removed"]), (143, 143, 15, True), err)
        self.assertEqual(got, [])  # ccp's own handler took it
        self.assertIs(signal.getsignal(signal.SIGTERM), mine)  # and gave the caller's back
        self.assert_nothing_left()

    def sigterm_inside(self, attr: str) -> tuple[int, dict | None, str]:
        """Run a base run whose `wt.<attr>` sends this process SIGTERM as it returns."""
        got: list[int] = []
        previous = signal.signal(signal.SIGTERM, lambda n, _f: got.append(n))  # never the test process's death
        self.addCleanup(signal.signal, signal.SIGTERM, previous)
        real = getattr(wt, attr)

        def then_sigterm(*a, **k):
            out = real(*a, **k)
            os.kill(os.getpid(), signal.SIGTERM)
            return out

        with mock.patch.object(wt, attr, then_sigterm):
            code, res, _, err = self.base_run("sh", "-c", "echo ran > ran.txt")
        self.assertEqual(got, [])  # ccp's own handler took it
        return code, res, err

    def test_a_sigterm_before_the_worktree_is_made_still_gives_a_result(self):
        code, res, err = self.sigterm_inside("merge_base")
        self.assertEqual(code, 143, err)
        self.assertIsNotNone(res, err)
        self.assertEqual((res["exit"], res["signal"], res["name"], res["ok"]), (143, 15, None, False))
        self.assert_nothing_left()

    def test_a_sigterm_as_the_worktree_is_made_leaves_nothing(self):
        code, res, err = self.sigterm_inside("create")
        self.assertEqual(code, 143, err)
        self.assertEqual((res["exit"], res["signal"], res["name"], res["removed"]), (143, 15, "base-0002", True))
        self.assertFalse(list((self.main / config.WORKTREES_DIR).glob("base-0002/ran.txt")))  # the command never ran
        self.assert_nothing_left()

    def test_a_sigterm_as_git_worktree_add_returns_leaves_nothing(self):
        got: list[int] = []
        previous = signal.signal(signal.SIGTERM, lambda n, _f: got.append(n))
        self.addCleanup(signal.signal, signal.SIGTERM, previous)
        real = wt.git

        def then_sigterm(cwd, *a, **k):
            out = real(cwd, *a, **k)
            if a[:2] == ("worktree", "add"):
                os.kill(os.getpid(), signal.SIGTERM)
            return out

        with mock.patch.object(wt, "git", then_sigterm):
            code, res, _, err = self.base_run("sh", "-c", "echo ran > ran.txt")
        self.assertEqual(got, [])
        self.assertEqual(code, 143, err)
        self.assertEqual((res["exit"], res["signal"], res["name"], res["removed"]), (143, 15, "base-0002", True))
        self.assert_nothing_left()

    def test_a_sigterm_while_git_worktree_add_runs_leaves_nothing(self):
        got: list[int] = []
        previous = signal.signal(signal.SIGTERM, lambda n, _f: got.append(n))
        self.addCleanup(signal.signal, signal.SIGTERM, previous)
        hooks = Path(self._tmp.name) / "hooks"
        hooks.mkdir()
        (hooks / "post-checkout").write_text(f"#!/bin/sh\nkill -TERM {os.getpid()}\nsleep 1\n")
        (hooks / "post-checkout").chmod(0o755)
        git(self.main, "config", "core.hooksPath", str(hooks))  # git worktree add runs it before it exits
        code, res, _, err = self.base_run("sh", "-c", "echo ran > ran.txt")
        self.assertEqual(got, [])
        self.assertEqual(code, 143, err)
        self.assertEqual((res["exit"], res["signal"], res["name"], res["removed"]), (143, 15, "base-0002", True))
        self.assertFalse(list((self.main / config.WORKTREES_DIR).glob("base-0002/ran.txt")))  # the command never ran
        self.assert_nothing_left()

    def test_a_sigterm_while_git_worktree_add_hangs_is_acted_on_after_the_hold_and_leaves_nothing(self):
        self.assertEqual(wt.SIGTERM_HOLD_SECONDS, 30)
        got: list[int] = []
        previous = signal.signal(signal.SIGTERM, lambda n, _f: got.append(n))
        self.addCleanup(signal.signal, signal.SIGTERM, previous)
        hooks = Path(self._tmp.name) / "hooks"
        hooks.mkdir()
        pid_file = Path(self._tmp.name) / "hook.pid"
        (hooks / "post-checkout").write_text(f"#!/bin/sh\necho $$ > {pid_file}\nkill -TERM {os.getpid()}\n"
                                             "exec sleep 120\n")
        (hooks / "post-checkout").chmod(0o755)
        self.addCleanup(lambda: pid_file.is_file() and _kill_quietly(int(pid_file.read_text())))
        git(self.main, "config", "core.hooksPath", str(hooks))  # git worktree add waits on it: a hung add
        started = time.monotonic()
        with mock.patch.object(wt, "SIGTERM_HOLD_SECONDS", 2):
            code, res, _, err = self.base_run("sh", "-c", "echo ran > ran.txt")
        took = time.monotonic() - started
        self.assertEqual(got, [])
        self.assertEqual(code, 143, err)
        self.assertGreaterEqual(took, 2)  # held for the bound first
        self.assertLess(took, 40)
        self.assertEqual((res["exit"], res["signal"], res["removed"]), (143, 15, True))
        self.assert_nothing_left()

    def test_a_failed_fetch_warns_that_the_base_may_be_stale(self):
        git(self.main, "remote", "set-url", "origin", str(Path(self._tmp.name) / "gone.git"))
        code, res, body, err = self.base_run("git", "rev-parse", "HEAD")
        self.assertEqual(code, 0, err)
        self.assertIn("git fetch origin failed", err)
        self.assertIn("may be stale", err)
        self.assertTrue(any("may be stale" in w for w in res["warnings"]))
        self.assertIn(self.base, body)
        self.assert_nothing_left()

    def test_a_fetch_that_works_warns_of_nothing(self):
        code, res, _, err = self.base_run("true")
        self.assertEqual((code, res["warnings"]), (0, []), err)


def _kill_quietly(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass


if __name__ == "__main__":
    unittest.main()
