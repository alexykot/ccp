"""House rule E27; SPEC §3.5, §13.4, §17.5, §15.4, §10.2, §17.9, §25.3, §29.3: the write forms the SPEC gives the lead
alone are listed once (`lib.LEAD_ONLY`), and one guard (`queue.lead_actor`) refuses each to every caller whose `ACTOR`
does not name the lead (unset or unknown included): the lead's three records (a sign-off, a ruling, a follow-up's
outcome), `team.sh`'s gate and runner lead forms, `ccp allowance continue` and `ccp upgrade take` and `decline`. Every
command ccp prints for the lead to run carries the lead's `ACTOR`. A sign-off and a ruling count only when the lead
recorded them, and a ruling id is never reused."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ccp import config, lifecycle, queue, refs, runnerscope, runs, tasklog, usage
from ccp.queue import QueueError, lib
from tests.helpers import as_actor, as_lead, file_tree, PLANE_ROOT
from tests.team_hosting_fixture import TeamCase
from tests.report_helpers import MARKED_BLOCK as MARKED, MARKED_CHECK_ID as CHECK, MARKED_TASK_ID as TASK
from tests.git_helpers import git
from tests.toolkit_fixture import ToolkitFixture

TASK_FILE = "docs/delivery/tasks/0002-second.md"
RUN = "0001-first/review"


BAD_ACTORS = (None, "", lib.RUNNER, lib.VERIFIER, "operator", "task-lead", "Design-Seat", f"{lib.LEAD} ")


class TheGuard(unittest.TestCase):
    """`queue.lead_actor` on the environment alone, over `lib.LEAD_ONLY`."""

    def test_the_lead_s_actor_gives_the_lead(self):
        with as_lead():
            self.assertEqual(queue.lead_actor("ccp tasks ruling"), lib.LEAD)

    def refusal(self, value: str | None, command: str = "ccp tasks ruling") -> str:
        with as_actor(value), self.assertRaises(QueueError) as cm:
            queue.lead_actor(command)
        self.assertEqual(cm.exception.code, 2, value)
        msg = str(cm.exception)
        self.assertIn(f"only the lead records `{command}`", msg)
        self.assertIn(f"the lead runs it as ACTOR={lib.LEAD} {command} …", msg)
        self.assertIn("any other seat tells the lead", msg)
        return msg

    def test_a_command_not_in_the_list_is_a_programming_error(self):
        for command in ("a ruling", "ccp tasks claim", "team.sh gate open", "team.sh runner status", "ccp tasks rul"):
            with as_lead(), self.assertRaises(ValueError, msg=command):
                queue.lead_actor(command)
        with as_lead(), self.assertRaises(ValueError):
            lib.lead_command("team.sh gate open --task-id x")

    def test_each_listed_command_refuses_an_unset_wrong_or_unknown_actor(self):
        self.assertEqual(len(set(lib.LEAD_ONLY_COMMANDS)), len(lib.LEAD_ONLY))
        self.assertEqual({c for c, _ in lib.LEAD_ONLY}, {
            "ccp tasks sign-off", "ccp tasks ruling", "ccp tasks follow-up", "ccp tasks prefer", "ccp tasks hold",
            "team.sh gate decide", "team.sh gate ask-director", "team.sh gate ask-operator",
            "team.sh runner spawn", "team.sh runner bind",
            "team.sh runner scope", "team.sh runner rotate", "team.sh runner stop", "ccp allowance continue",
            "ccp upgrade take", "ccp upgrade decline"})
        for command in lib.LEAD_ONLY_COMMANDS:
            for value in BAD_ACTORS:
                self.assertIn(f"(ACTOR is {value or 'unset'})", self.refusal(value, command))
            with as_lead():
                self.assertEqual(queue.lead_actor(command), lib.LEAD)

    def test_another_known_actor_is_refused_with_exit_2(self):
        for value in (lib.RUNNER, lib.VERIFIER, "operator"):
            self.assertIn(f"(ACTOR is {value})", self.refusal(value))

    def test_an_unset_or_empty_actor_is_refused_with_exit_2(self):
        for value in (None, ""):
            self.assertIn("(ACTOR is unset)", self.refusal(value))

    def test_an_unknown_actor_is_refused_with_exit_2(self):
        for value in ("task-lead", "Design-Seat", f"{lib.LEAD} "):
            self.assertIn(f"(ACTOR is {value})", self.refusal(value))


class TheThreeRecords(ToolkitFixture, unittest.TestCase):
    """`ccp tasks sign-off`, `tasks ruling` and `tasks follow-up` against a git product and a queue."""

    def setUp(self):
        super().setUp()
        p = self.main / TASK_FILE  # 0002 declares a brief sign-off, so one is due
        p.write_text(p.read_text().replace("depends_on:", "sign_off: brief\ndepends_on:", 1))
        tasklog.write_index(config.load(self.main))
        git(self.main, "add", TASK_FILE, "docs/delivery/INDEX.yaml")
        git(self.main, "commit", "-q", "-m", "0002 needs a sign-off")
        git(self.main, "push", "-q", "origin", "main")
        git(self.runner, "fetch", "-q", "origin")
        git(self.runner, "checkout", "-q", "--detach", "origin/main")
        runs.save(self.q, {"run_id": RUN, "task_id": "0001-first", "phase": "review",
                           "follow_ups": [{"id": refs.follow_up_id(RUN, 1), "text": "a gap", "outcome": None}]})

    def records(self) -> dict[str, tuple]:
        """Each of the three commands, run once: the name of its event, and what `ccp` returned."""
        return {"sign_off": self.ccp("tasks", "sign-off", "0002", "--by", "op", "--words", "signed"),
                "ruling": self.ccp("tasks", "ruling", "0002", "--words", "hold the count"),
                "decided": self.ccp("tasks", "follow-up", refs.follow_up_id(RUN, 1), "--drop", "not worth it")}

    def recorded(self) -> list[tuple[str, str]]:
        """The (event op or type, actor) of each record the three commands write."""
        return [(e["type"] if e["type"] != "run" else e["op"], e["actor"]) for e in self.events()
                if (e["type"], e["op"]) in (("sign_off", "recorded"), ("ruling", "recorded"), ("run", "decided"))]

    def assert_refused_by_each(self, value: str | None) -> None:
        """Each of the three, run with `ACTOR` at `value`, exits 2 naming how the lead runs it, and writes nothing."""
        before = len(self.events())
        with as_actor(value):
            got = self.records()
        for name, (code, _, out, err) in got.items():
            self.assertEqual(code, 2, f"{name}: {out}{err}")
            self.assertIn("only the lead records", err, name)
            self.assertIn(f"ACTOR={lib.LEAD}", err, name)
        self.assertEqual(self.recorded(), [])
        self.assertEqual(len(self.events()), before)
        self.assertIsNone(runs.load(self.q, RUN)["follow_ups"][0]["outcome"])

    def test_another_seat_s_actor_is_refused_by_each_and_nothing_is_written(self):
        for value in (lib.RUNNER, lib.VERIFIER):
            self.assert_refused_by_each(value)

    def test_with_actor_unset_each_is_refused_and_nothing_is_written(self):
        self.assert_refused_by_each(None)

    def test_an_unknown_actor_is_refused_by_each_and_nothing_is_written(self):
        self.assert_refused_by_each("task-lead")

    def test_the_lead_s_actor_records_each(self):
        with as_lead():
            got = self.records()
        for name, (code, _, out, err) in got.items():
            self.assertEqual(code, 0, f"{name}: {out}{err}")
        self.assertEqual(self.recorded(), [("sign_off", lib.LEAD), ("ruling", lib.LEAD), ("decided", lib.LEAD)])
        self.assertEqual(runs.load(self.q, RUN)["follow_ups"][0]["outcome"]["by"], lib.LEAD)

    def test_a_ruling_is_numbered_past_one_another_actor_recorded(self):
        foreign = f"{TASK}-r1"
        queue.emit(self.q, config.load(self.runner), TASK, "ruling", "recorded",
                   {"id": foreign, "n": 1, "words": "a runner's own ruling"}, lib.RUNNER)
        with as_lead():
            code, body, out, err = self.ccp("tasks", "ruling", "0002", "--words", "hold the count")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(body["id"], f"{TASK}-r2")
        ids = [e["payload"]["id"] for e in self.events() if (e["type"], e["op"]) == ("ruling", "recorded")]
        self.assertEqual(ids, [foreign, f"{TASK}-r2"])
        self.assertEqual([r["id"] for r in queue.rulings(self.q, TASK)], [f"{TASK}-r2"])


class ASignOffAnotherSeatRecorded(unittest.TestCase):
    """`queue.sign_offs` reads only the `sign_off` `recorded` events the lead recorded: another actor's is no
    sign-off of the operator's."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.q = Path(tmp.name)

    def ledger(self, actor: str) -> None:
        p = queue.events_path(self.q)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"at": "2026-11-22T10:00:00Z", "project_id": "demo", "task_id": TASK, "actor": actor,
                                 "type": "sign_off", "op": "recorded",
                                 "payload": {"stage": "brief", "by": "op", "words": "signed", "head": "a" * 40}}) + "\n")

    def test_a_sign_off_another_actor_recorded_is_left_out(self):
        self.ledger(lib.RUNNER)
        self.assertNotIn("brief", queue.sign_offs(self.q, TASK))

    def test_a_sign_off_the_lead_recorded_is_read(self):
        self.ledger(lib.LEAD)
        self.assertEqual(queue.sign_offs(self.q, TASK)["brief"]["words"], "signed")


class ARulingAnotherSeatRecorded(ToolkitFixture, unittest.TestCase):
    """A `ruling` `recorded` event another actor wrote in the ledger is no lead ruling: the reader leaves it out and
    a `--waived` naming it is refused, while the lead's own ruling waives the same check."""

    def setUp(self):
        super().setUp()
        self.ccp("tasks", "claim", "0002")
        task = self.runner / TASK_FILE  # the claimed task gets a check marked `runs_on: operator-machine`
        task.write_text(task.read_text().replace("## Implementation notes", MARKED, 1))
        m = self.main
        git(m, "checkout", "-q", "-b", "feat")
        self.write("feature.txt", "built\n")
        git(m, "add", "feature.txt")
        git(m, "commit", "-q", "-m", "build it")
        self.head = git(m, "rev-parse", "HEAD")
        git(m, "checkout", "-q", "main")
        with as_lead():
            code, body, out, err = self.ccp("tasks", "ruling", "0002", "--words", "the operator waives the live check")
        self.assertEqual(code, 0, out + err)
        self.lead_ruling = body["id"]
        self.foreign = f"{TASK}-r2"
        queue.emit(self.q, config.load(self.runner), TASK, "ruling", "recorded",
                   {"id": self.foreign, "n": 2, "words": "a runner's own ruling"}, lib.RUNNER)

    def verify(self, ruling: str):
        return self.ccp("prompt", "verify", "0002", "--pr", "7", "--head", self.head, "--waived", f"{CHECK}={ruling}")

    def test_the_reader_keeps_only_the_lead_s_ruling(self):
        self.assertIn((self.foreign, lib.RUNNER), [(e["payload"].get("id"), e["actor"]) for e in self.events()])
        self.assertEqual([r["id"] for r in queue.rulings(self.q, TASK)], [self.lead_ruling])

    def test_a_waiver_naming_it_is_refused_and_opens_nothing(self):
        code, _, out, err = self.verify(self.foreign)
        self.assertNotEqual(code, 0, out + err)
        self.assertIn(self.foreign, err)
        self.assertIn(f"ACTOR={lib.LEAD} ccp tasks ruling", err)
        self.assertFalse(any(p.name.startswith("verify") for p in (self.q / "runs" / TASK).glob("*.json")))

    def test_the_lead_s_ruling_waives_the_check(self):
        code, _, out, err = self.verify(self.lead_ruling)
        self.assertEqual(code, 0, out + err)


PLANE_BIN = PLANE_ROOT / "bin" / "ccp"
PREFIX = f"ACTOR={lib.LEAD} "
REFUSAL = "only the lead records"


def refusal(command: str) -> tuple[str, str]:
    """What the guard's refusal of `command` says: whose it is, and how the lead runs it."""
    return f"{REFUSAL} `{command}`", f"{PREFIX}{command} …"


class TeamLeadForms(TeamCase):
    """`team.sh`'s lead forms (`lib.LEAD_ONLY`: gate decide, ask-director and ask-operator; runner spawn without --dry-run, bind,
    scope, rotate, stop, on the single-runner and the slots paths) refuse every `ACTOR` but the lead's, exit 2, with
    nothing in the queue or the product written; the runner's gate forms and the reads need no `ACTOR`."""

    def gate(self, actor: str | None = None) -> str:
        code, g, err = self.team_as(actor, "gate", "open", "--task-id", "0001-a", "--class", "operator", "--brief", "x")
        self.assertEqual(code, 0, err)
        return g["escalation_id"]

    def assert_refused(self, *argv: str) -> None:
        command = f"team.sh {argv[0]} {argv[1]}"
        for value in BAD_ACTORS:
            before = file_tree(self.q, self.prod.root)
            code, out, err = self.team_as(value, *argv)
            self.assertEqual(code, 2, (argv, value, out, err))
            for words in refusal(command):
                self.assertIn(words, err, (argv, value))
            self.assertIn(f"(ACTOR is {value or 'unset'})", err)
            self.assertEqual(file_tree(self.q, self.prod.root), before, (argv, value))

    def slots(self) -> None:
        """Two runner slots, spawned by the lead."""
        self.prod.write("docs/delivery/plane.json", json.dumps({"project_id": "demo", "parallel": {"max_in_flight": 2}}))
        code, _, err = self.team("runner", "spawn", "--scope", "0001-a,0002-b", "--count", "2")
        self.assertEqual(code, 0, err)

    def test_gate_decide_and_ask_operator_refuse_an_unset_wrong_or_unknown_actor(self):
        eid = self.gate()
        self.assert_refused("gate", "decide", eid, "--decision", "approved", "--resolution", "ok", "--authority", "a rule")
        self.assert_refused("gate", "ask-director", eid)
        self.assert_refused("gate", "ask-operator", eid)
        self.assertEqual(self.team("gate", "status", eid)[1]["status"], "open")

    def test_gate_decide_and_ask_operator_record_as_the_lead(self):
        eid = self.gate()
        code, res, err = self.team_as(lib.LEAD, "gate", "ask-operator", eid)
        self.assertEqual((code, res["outcome"]), (0, "waiting_operator"), err)
        code, res, err = self.team_as(lib.LEAD, "gate", "decide", eid, "--decision", "approved", "--resolution", "ok",
                                      "--authority", "the operator, in session")
        self.assertEqual((code, res["outcome"]), (0, "approved"), err)
        self.assertEqual([(e["op"], e["actor"]) for e in self.events() if e["type"] == "gate"],
                         [("opened", lib.RUNNER), ("escalated", lib.LEAD), ("decided", lib.LEAD)])
        self.assertEqual(self.team("gate", "status", eid)[0], 0)

    def test_gate_open_and_status_need_no_actor(self):
        for value in (None, lib.RUNNER, "task-lead"):
            eid = self.gate(value)
            code, res, err = self.team_as(value, "gate", "status", eid)
            self.assertEqual((code, res["status"]), (3, "open"), err)
            code, res, err = self.team_as(value, "gate", "list", "--open")
            self.assertEqual(code, 0, err)
            self.assertIn(eid, [g["escalation_id"] for g in res["gates"]])
            self.assertNotIn(REFUSAL, err)

    def test_runner_spawn_bind_scope_rotate_and_stop_refuse_an_unset_wrong_or_unknown_actor(self):
        self.assert_refused("runner", "spawn", "--scope", "0001-a")  # no runner yet: nothing made either
        self.assertEqual(self.team("runner", "spawn", "--scope", "0001-a")[0], 0)
        for argv in (("spawn", "--scope", "0001-a"), ("bind", "--name", "runner-2"), ("scope", "--add", "0002-b"),
                     ("rotate",), ("stop",), ("stop", "--drain")):
            self.assert_refused("runner", *argv)
        self.assertEqual(self.team("runner", "stop")[0], 0)
        self.slots()
        for argv in (("spawn", "--slot", "runner-1"), ("spawn", "--scope", "0001-a", "--count", "2"),
                     ("bind", "--name", "x", "--as", "runner-1"), ("scope", "--remove", "0002-b"),
                     ("rotate", "--slot", "runner-1"), ("stop", "--slot", "runner-1"), ("stop",)):
            self.assert_refused("runner", *argv)

    def test_runner_spawn_dry_run_and_status_need_no_actor(self):
        for value in (None, lib.RUNNER, "task-lead"):
            code, res, err = self.team_as(value, "runner", "spawn", "--dry-run", "--scope", "0001-a")
            self.assertIn(code, (0, 1), err)
            self.assertNotIn(REFUSAL, err)
            self.assertIn("checks", res)
            code, res, err = self.team_as(value, "runner", "status")
            self.assertEqual(code, 0, err)
            code, out, err = self.team_as(value, "runner", "prompt", "--scope", "0001-a")
            self.assertEqual(code, 0, err)
        self.assertEqual(self.events(), [])
        self.slots()
        for value in (None, lib.RUNNER):
            code, res, err = self.team_as(value, "runner", "spawn", "--dry-run", "--slot", "runner-1")
            self.assertIn(code, (0, 1), err)
            self.assertNotIn(REFUSAL, err)
            self.assertEqual(self.team_as(value, "runner", "status")[0], 0)


class OtherLeadForms(TeamCase):
    """`ccp allowance continue` (§25.3) and `ccp upgrade take` and `decline` (§29.3) refuse every `ACTOR` but the
    lead's, exit 2, before anything is read or written."""

    def ccp(self, actor: str | None, *argv: str):
        env = {k: v for k, v in self.env.items() if k != "ACTOR"} | ({} if actor is None else {"ACTOR": actor})
        r = self.run_cmd(PLANE_BIN, "--root", self.prod.root, *argv, env=env)
        return r.returncode, r.stdout, r.stderr

    def assert_refused(self, *argv: str) -> None:
        command = "ccp " + " ".join(argv[:2])
        for value in BAD_ACTORS:
            before = file_tree(self.q, self.prod.root)
            code, out, err = self.ccp(value, *argv)
            self.assertEqual(code, 2, (argv, value, out, err))
            for words in refusal(command):
                self.assertIn(words, err, (argv, value))
            self.assertEqual(file_tree(self.q, self.prod.root), before, (argv, value))

    def test_allowance_continue_refuses_an_unset_wrong_or_unknown_actor(self):
        self.assert_refused("allowance", "continue", "--to", "90", "--reason", "the operator: go on")
        self.assert_refused("allowance", "continue", "--to", "90")  # the guard comes before the reason's check
        code, _, err = self.ccp(lib.LEAD, "allowance", "continue", "--to", "90", "--reason", "the operator: go on")
        self.assertEqual(code, 3, err)  # past the guard: no sample yet, so no window to decide in
        self.assertIn("no allowance sample", err)

    def test_upgrade_take_and_decline_refuse_an_unset_wrong_or_unknown_actor(self):
        for verb in ("take", "decline"):
            self.assert_refused("upgrade", verb, "0001-alpha", "--reason", "done by hand")
            self.assert_refused("upgrade", verb, "0001-alpha")
            code, _, err = self.ccp(lib.LEAD, "upgrade", verb, "0001-alpha")
            self.assertEqual(code, 2, err)  # past the guard: the reason is the next refusal
            self.assertIn("--reason", err)
            self.assertNotIn(REFUSAL, err)


class ThePrintedCommands(TeamCase):
    """Every command ccp prints for the lead to run that the guard refuses unprefixed carries `ACTOR=<lead>`, so the
    lead can run it as printed."""

    def test_the_rotation_and_runner_steps_carry_the_prefix(self):
        slots = {"runners": {"runner-1": {"tasks_done": 99}}}
        self.assertEqual(lifecycle.rotation_due(self.q, "runner-1", slots)["rotate"],
                         PREFIX + "team.sh runner rotate --slot runner-1")
        self.assertEqual(lifecycle.rotation_due(self.q, "runner", {"runner": "runner", "runner_tasks_done": 99})["rotate"],
                         PREFIX + "team.sh runner rotate")
        steps = ((({"runners": {"runner-1": {"rotated_at": "2026-12-10T10:00:00Z"}}}, "runner-1"),
                  "team.sh runner spawn --slot runner-1"),
                 (({"runners": {"runner-1": {"bind_pending": True}}}, "runner-1"),
                  "team.sh runner bind --name <name> --as runner-1"),
                 (({"runner": "runner", "runner_rotated_at": "2026-12-10T10:00:00Z",
                    "runner_spawned_at": "2026-12-10T09:00:00Z"}, "runner"), "team.sh runner spawn"),
                 (({"runner": "runner", "runner_bind_pending": True}, "runner"), "team.sh runner bind --name <name>"))
        for (w, slot), cmd in steps:
            self.assertEqual(lifecycle.rotation_step_left(w, slot)["cmd"], PREFIX + cmd)
        # the claim refused at rotation prints the step as `rotation_due` gives it
        (self.q / "work.json").write_text(json.dumps({"status": "running", "runner": "runner", "runner_tasks_done": 99}))
        self.prod.task("0001-a")
        with mock.patch.dict(os.environ, {"QUEUE_ROOT": str(self.q)}), self.assertRaises(QueueError) as cm:
            lifecycle.claim(self.prod.cfg, "0001-a", "runner")
        self.assertIn(f"(`{PREFIX}team.sh runner rotate`)", str(cm.exception))

    def test_each_refusal_and_hint_that_names_a_lead_form_carries_the_prefix(self):
        self.prod.task("0001-a")
        self.prod.task("0002-b")
        (self.q / "work.json").write_text(json.dumps({"status": "running", "scope": ["0001-a"]}))
        with mock.patch.dict(os.environ, {"QUEUE_ROOT": str(self.q), "ACTOR": lib.LEAD}):
            with self.assertRaises(QueueError) as cm:
                lifecycle.prefer(self.prod.cfg, ["0002-b"], "next", False)
            self.assertIn(f"`{PREFIX}team.sh runner scope --add 0002-b`", str(cm.exception))
            (self.q / "work.json").write_text(json.dumps({"status": "running", "runners": {"runner-1": {}}}))
            with self.assertRaises(QueueError) as cm:
                lifecycle.runner_worktree(self.prod.cfg, "runner-9")
            self.assertIn(f"`{PREFIX}team.sh runner spawn --count`", str(cm.exception))
        refusals = ((lambda: runnerscope.orphans(["0001-a"], {"0001-a": {"lease_holder": "runner"}}, [], ["runner-1"]),
                     "team.sh runner stop --drain"),
                    (lambda: runnerscope.scope_request(["0002-b"], [], "idle"), "team.sh runner spawn --scope ..."),
                    (lambda: runnerscope.scope_change(["0001-a"], [], ["0001-a"], [], None, None), "team.sh runner stop"))
        for call, cmd in refusals:
            with self.assertRaises(QueueError) as cm:
                call()
            self.assertIn(f"`{PREFIX}{cmd}`", str(cm.exception))
        self.assertIn(f"`{PREFIX}team.sh runner rotate`", usage.CONTEXT_SETTING["runner"])
        over = ({"name": "seven_day", "pct": 85, "resets_at": None}, 80.0)
        with mock.patch.object(usage, "usage_read", return_value=True), \
                mock.patch.object(usage, "weekly_over", return_value=over):
            stop = usage.checkpoint_stop(self.prod.cfg, self.q, {})
        self.assertIn(f"`{PREFIX}ccp allowance continue --to <percent>", str(stop))

    def test_team_sh_s_actions_and_gate_messages_carry_the_prefix(self):
        code, res, err = self.team_as(lib.LEAD, "runner", "bind", "--name", "x")  # no runner yet
        self.assertEqual(code, 2)
        self.assertIn(f"`{PREFIX}team.sh runner spawn` first", err)
        code, res, err = self.team("runner", "spawn", "--scope", "0001-a")
        self.assertEqual(code, 0, err)
        self.assertIn(f"`{PREFIX}team.sh runner bind --name <that name>`", res["actions"][-1]["detail"])
        code, res, err = self.team("runner", "rotate")
        self.assertEqual(code, 0, err)
        self.assertEqual(res["actions"][1]["cmd"], PREFIX + "team.sh runner spawn")
        self.assertIn(f"`{PREFIX}team.sh runner bind --name <that name>`", res["actions"][1]["detail"])
        _, g, _ = self.team("gate", "open", "--task-id", "0002-b", "--class", "operator", "--brief", "x")
        eid = g["escalation_id"]
        self.assertIn(f"Decide with: {PREFIX}team.sh gate decide {eid} --decision", g["actions"][0]["message"])
        _, res, _ = self.team("gate", "ask-operator", eid)
        self.assertIn(f"then {PREFIX}team.sh gate decide {eid} --by operator_via_design_seat",
                      res["actions"][0]["detail"])
        self.assertEqual(self.team("runner", "stop")[0], 0)
        # the slots
        self.prod.write("docs/delivery/plane.json", json.dumps({"project_id": "demo", "parallel": {"max_in_flight": 2}}))
        code, res, err = self.team("runner", "spawn", "--scope", "0001-a,0002-b", "--count", "2")
        self.assertEqual(code, 0, err)
        self.assertIn(f"`{PREFIX}team.sh runner bind --name <the name the Agent result gave> --as runner-1`",
                      res["actions"][0]["detail"])
        code, res, err = self.team("runner", "rotate", "--slot", "runner-1")
        self.assertEqual(code, 0, err)
        self.assertEqual(res["actions"][1]["cmd"], PREFIX + "team.sh runner spawn --slot runner-1")
        self.assertIn(f"`{PREFIX}team.sh runner bind --name <the Agent result's name> --as runner-1`",
                      res["actions"][1]["detail"])
        self.assertIn(f"`{PREFIX}team.sh runner stop --slot runner-1`", res["actions"][1]["detail"])
        (self.q / "tasks/0002-b.json").write_text(json.dumps({"task_id": "0002-b", "lease_holder": "runner-2"}))
        w = json.loads((self.q / "work.json").read_text())
        (self.q / "work.json").write_text(json.dumps({**w, "in_flight": ["0002-b"]}))
        code, _, err = self.team("runner", "stop", "--slot", "runner-2")
        self.assertEqual(code, 2)
        self.assertIn(f"`{PREFIX}team.sh runner stop --slot runner-2 --drain`", err)
        code, res, err = self.team("runner", "stop")
        self.assertEqual(code, 0, err)
        self.assertIn(f"`{PREFIX}team.sh runner spawn --slot <slot>`", res["warnings"][0])


if __name__ == "__main__":
    unittest.main()
