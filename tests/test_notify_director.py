"""The director dispatches the operator's notices (SPEC §3.6, §17.10, §2.7, ADR-0047 D7): it records each send with
`ccp notify sent … --via director`, its one write; `--via director` is refused to any other actor, the director may use
no other `--via`, and every other command and script that records refuses it before it writes (E27). ccp's entry
(`queue.entry_refusal`) runs only the director's reads and that write; the session tail names the director's call.

Scratch products: `ToolkitFixture` (a local origin, a main clone and a queue) for every `ccp` call, run in-process
through `cli.main`; `TeamCase` (a product and a queue) for the scripts, run as their seats run them."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

from ccp import architecture_review, cli, config, health, lib, notify, queue
from ccp.queue import QueueError
from tests.helpers import PLANE_ROOT, as_actor, file_tree
from tests.report_helpers import done_report
from tests.team_hosting_fixture import TeamCase
from tests.toolkit_fixture import ToolkitFixture

LEAD_TOOL = {"tool": "mail-send", "to": "operator@example.invalid"}
OBS = PLANE_ROOT / "scripts" / "observability"
ASK = PLANE_ROOT / "scripts" / "spec-maintainer-ask.sh"


class DirectorProduct(ToolkitFixture):
    """A scratch product with a `director` block and a `lead` notify channel; no tests of its own."""

    PLANE_JSON = {**ToolkitFixture.PLANE_JSON, "notify": {"lead": LEAD_TOOL}, "director": {}}

    def notify(self, *args: str, actor: str | None):
        with as_actor(actor):
            return self.ccp("notify", *args, root=self.main)

    def sent(self) -> list[dict]:
        return [e for e in self.events() if (e["type"], e["op"]) == ("notify", "sent")]

    def pending(self) -> list[tuple[str, str, str]]:
        code, body, _, err = self.notify("pending", actor=lib.DIRECTOR)
        self.assertEqual(code, 0, err)
        return [(n["trigger"], n["task"], n["id"]) for n in body["pending"]]


class Record(DirectorProduct, unittest.TestCase):
    """§3.6: the director's send is recorded `via: director` as the actor `director`, and no other way."""

    def test_the_director_records_a_sent_via_director(self):
        code, body, _, err = self.notify("sent", "decision", "--task", "0002", "--id", "0002-second-1", "--via",
                                         "director", actor=lib.DIRECTOR)
        self.assertEqual(code, 0, err)
        self.assertEqual(body["recorded"]["by"], lib.DIRECTOR)
        [ev] = self.sent()
        self.assertEqual(ev["actor"], lib.DIRECTOR)
        self.assertEqual(ev["payload"], {"trigger": "decision", "project": "demo", "task": "0002-second",
                                         "id": "0002-second-1", "via": "director", "by": lib.DIRECTOR, "ok": True})
        code, _, _, err = self.notify("sent", "other", "--note", "milestone R1 reached", "--via=director",
                                      actor=lib.DIRECTOR)
        self.assertEqual(code, 0, err)
        self.assertEqual([e["payload"]["trigger"] for e in self.sent()], ["decision", "other"])

    def test_via_director_is_refused_to_any_other_actor(self):
        for by in (lib.LEAD, lib.RUNNER, lib.VERIFIER, "operator"):
            with self.subTest(by=by):
                self.assertIsNotNone(notify.via_refusal("director", by, True))
                self.assertIsNone(notify.via_refusal("lead", by, True))
        for actor in (lib.LEAD, lib.RUNNER, None):
            with self.subTest(actor=actor):
                code, _, _, err = self.notify("sent", "blocker", "--task", "0002", "--via", "director", actor=actor)
                self.assertEqual(code, 2, err)
        self.assertEqual(self.sent(), [])
        self.assertEqual(self.notify("sent", "blocker", "--task", "0002", "--via", "lead", actor=lib.LEAD)[0], 0)

    def test_the_director_may_use_no_other_via(self):
        for via in ("lead", "command"):
            with self.subTest(via=via):
                self.assertIsNotNone(notify.via_refusal(via, lib.DIRECTOR, True))
                with as_actor(lib.DIRECTOR), self.assertRaises(ValueError):
                    notify.record_sent(self.q, config.load(self.main), "blocker", "0002-second", via=via)
                code, _, _, err = self.notify("sent", "blocker", "--task", "0002", "--via", via, actor=lib.DIRECTOR)
                self.assertEqual(code, 2, err)
        self.assertIsNone(notify.via_refusal("director", lib.DIRECTOR, True))
        self.assertEqual(self.sent(), [])

    def test_via_director_without_a_director_is_refused(self):
        self.assertIsNotNone(notify.via_refusal("director", lib.DIRECTOR, False))
        self.edit_plane(lambda c: c.pop("director"))
        code, _, _, err = self.notify("sent", "blocker", "--task", "0002", "--via", "director", actor=lib.DIRECTOR)
        self.assertEqual(code, 2, err)
        self.assertIn("director", err)
        self.assertEqual(self.sent(), [])

    def test_a_sent_by_either_seat_clears_the_pending_notice(self):
        with as_actor(lib.RUNNER):
            for tid in ("0001", "0002"):
                self.assertEqual(self.ccp("tasks", "wait", tid, "operator_decision", root=self.main)[0], 0)
        self.assertEqual(self.pending(), [("decision", "0001-first", ""), ("decision", "0002-second", "")])
        self.assertEqual(self.notify("sent", "decision", "--task", "0001", "--via", "director",
                                     actor=lib.DIRECTOR)[0], 0)
        self.assertEqual(self.pending(), [("decision", "0002-second", "")])
        self.assertEqual(self.notify("sent", "decision", "--task", "0002", "--via", "lead", actor=lib.LEAD)[0], 0)
        self.assertEqual(self.pending(), [])


class OtherRecords(DirectorProduct, unittest.TestCase):
    """§2.7, E27: every ccp reader of `ACTOR` refuses the director before it writes, and a step that fires a notice
    refuses it too; every other actor records as before."""

    def test_each_reader_of_actor_refuses_the_director(self):
        for given, env in ((None, lib.DIRECTOR), (lib.DIRECTOR, None), (lib.RUNNER, lib.DIRECTOR)):
            with self.subTest(given=given, env=env), as_actor(env):
                with self.assertRaises(QueueError) as e:
                    queue.actor_env(given)
                self.assertEqual(e.exception.code, 2)
                with self.assertRaises(QueueError):
                    architecture_review.actor_of(given)
                code = health.main(config.load(self.main), argparse.Namespace(action="note", text="a note",
                                                                               task=None, by=given))
                self.assertEqual(code, 2)
                if env:  # `tasks next --allow-overdue` takes no actor of its own: ACTOR alone
                    with mock.patch("ccp.architect.queue_root", return_value=self.q), \
                            mock.patch("ccp.architect.gate", return_value={"notices": [], "blocked": "a pass is due"}):
                        got = cli._architect_gate(config.load(self.main), argparse.Namespace(allow_overdue="go on"),
                                                  None, None)
                    self.assertEqual(got, 2)
        self.assertFalse((self.q / "health").exists())  # no note written
        with as_actor(lib.LEAD):
            self.assertEqual(queue.actor_env(), lib.LEAD)
            self.assertEqual(queue.actor_env(lib.RUNNER), lib.RUNNER)
            self.assertEqual(architecture_review.actor_of(None), lib.LEAD)
        with as_actor(None):
            self.assertIsNone(queue.actor_env())
            self.assertEqual(architecture_review.actor_of(None), lib.RUNNER)

    def test_a_step_that_fires_a_notice_still_refuses_the_director(self):
        before = file_tree(self.q)
        with as_actor(lib.DIRECTOR):
            for words in (("tasks", "wait", "0002", "operator_decision"), ("tasks", "claim", "0002")):
                with self.subTest(words=words):
                    code, _, _, err = self.ccp(*words, root=self.main)
                    self.assertEqual(code, 2, err)
            with self.assertRaises(QueueError) as e:
                notify.fire(config.load(self.main), self.q, "decision", "0002-second")
            self.assertEqual(e.exception.code, 2)
        self.assertEqual(file_tree(self.q), before)
        self.assertEqual(self.pending(), [])


class ScriptWriters(TeamCase):
    """§2.7, E27: each script that records refuses the director (`queue.actor_env`, exit 2) and the queue holds what it
    held before; every other actor records as before."""

    def script(self, name: str, *argv: str, actor: str | None = lib.DIRECTOR) -> subprocess.CompletedProcess:
        env = {k: v for k, v in self.env.items() if k != "ACTOR"} | ({} if actor is None else {"ACTOR": actor})
        path = PLANE_ROOT / "scripts" / name if name.endswith("team.sh") or name.startswith("spec-") else OBS / name
        return subprocess.run(["bash", str(path), *argv], capture_output=True, text=True, env=env)

    def refused(self, name: str, *argv: str, actor: str | None = lib.DIRECTOR) -> None:
        before = file_tree(self.q)
        r = self.script(name, *argv, actor=actor)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn(f"tell the lead ({lib.LEAD})", r.stderr)
        self.assertEqual(file_tree(self.q), before)

    def test_emit_event_refuses_the_director(self):
        sent = ["--type", "notify", "--op", "sent", "--project-id", "demo", "--payload",
                json.dumps({"trigger": "other", "via": "director"})]
        self.refused("emit-event.sh", *sent)
        self.refused("emit-event.sh", *sent, "--actor", lib.DIRECTOR, actor=None)
        self.refused("emit-event.sh", *sent, "--actor", lib.RUNNER)
        self.refused("emit-event.sh", "--json", json.dumps({"at": "2026-12-10T10:00:00Z", "project_id": "demo",
                                                            "task_id": "", "actor": lib.DIRECTOR, "type": "notify",
                                                            "op": "sent", "payload": {}}), actor=None)
        note = ["--type", "note", "--op", "set", "--project-id", "demo", "--payload", '{"message": "x"}']
        for actor, argv, want in ((lib.RUNNER, [], lib.RUNNER), (None, [], "system"),
                                  (lib.RUNNER, ["--actor", lib.LEAD], lib.LEAD)):
            with self.subTest(actor=actor, argv=argv):
                r = self.script("emit-event.sh", *note, *argv, actor=actor)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(self.events()[-1]["actor"], want)

    def test_set_waiting_on_refuses_the_director(self):
        self.refused("set-waiting-on.sh", "set", "0001-a", "operator_step", "--project-id", "demo")
        self.refused("set-waiting-on.sh", "set", "0001-a", "operator_step", "--actor", lib.DIRECTOR, actor=None)
        r = self.script("set-waiting-on.sh", "set", "0001-a", "operator_step", "--project-id", "demo",
                        actor=lib.RUNNER)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.events()[-1]["actor"], lib.RUNNER)

    def test_write_prompt_audit_refuses_the_director(self):
        prompt = self.q.parent / f"{self.q.name}-prompt.txt"
        prompt.write_text("the prompt\n")
        self.addCleanup(prompt.unlink)
        argv = ["--task-id", "0001-a", "--phase", "implement", "--prompt-file", str(prompt), "--project-id", "demo"]
        self.refused("write-prompt-audit.sh", *argv)
        self.refused("write-prompt-audit.sh", *argv, "--actor", lib.DIRECTOR, actor=None)
        for actor, want in ((None, lib.RUNNER), (lib.LEAD, lib.LEAD)):
            with self.subTest(actor=actor):
                r = self.script("write-prompt-audit.sh", *argv, actor=actor)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(json.loads((self.q / r.stdout.strip()).read_text())["actor"], want)

    def test_heartbeat_refuses_the_director(self):
        self.refused("heartbeat.sh", lib.LEAD)
        self.refused("heartbeat.sh", lib.LEAD, "--actor", lib.DIRECTOR, actor=None)
        r = self.script("heartbeat.sh", lib.LEAD, actor=lib.RUNNER)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.events()[-1]["actor"], lib.LEAD)

    def test_spec_maintainer_raise_and_process_refuse_the_director(self):
        self.prod.task("0001-a")
        raise_ = ["raise", "--task-id", "0001-a", "--text", "which rule holds", "--inconsistency", "two rules",
                  "--raised-by", lib.RUNNER]
        self.refused("spec-maintainer-ask.sh", *raise_)
        qid = "sm-20261210T000000Z-abcd"
        (self.q / "questions").mkdir()
        (self.q / "questions" / f"{qid}.json").write_text(json.dumps(
            {"question_id": qid, "project_id": "demo", "status": "open", "blocks": ["0001-a"], "task_id": "0001-a",
             "raised_by": lib.RUNNER}))
        self.refused("spec-maintainer-ask.sh", "process", qid)
        self.refused("spec-maintainer-ask.sh", "process", qid, "--actor", lib.DIRECTOR, actor=None)
        r = self.script("spec-maintainer-ask.sh", "process", qid, actor=lib.RUNNER)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads((self.q / "questions" / f"{qid}.json").read_text()).get("lead_messaged_at"))

    def test_team_sh_gate_open_refuses_the_director(self):
        argv = ["gate", "open", "--task-id", "0001-a", "--class", "operator", "--brief", "apply the schema"]
        self.refused("team.sh", *argv)
        code, res, err = self.team_as(lib.RUNNER, *argv)
        self.assertEqual(code, 0, err)
        self.assertEqual(res["escalation_id"], "0001-a-1")


class TheEntry(DirectorProduct, unittest.TestCase):
    """§2.7, E27: run as the director (`ACTOR`, or an `--actor` value), ccp runs only `lib.LIMITED_READS` and its
    `lib.ACTOR_FORMS`, and refuses every other command (exit 2) before anything is written."""

    def refused(self, *words: str, actor: str | None = lib.DIRECTOR) -> None:
        before = file_tree(self.q)
        with as_actor(actor):
            code, _, _, err = self.ccp(*words, root=self.main)
        self.assertEqual(code, 2, err)
        self.assertIn(f"actor {lib.DIRECTOR} may not run", err)
        self.assertIn(f"tell the lead ({lib.LEAD})", err)
        self.assertEqual(file_tree(self.q), before)

    def test_report_as_the_director_is_refused_with_no_queue_change(self):
        with as_actor(lib.RUNNER):
            self.assertEqual(self.ccp("tasks", "claim", "0002")[0], 0)
            code, body, out, err = self.ccp("prompt", "implement", "0002", "--base", "abc1234")
            self.assertEqual(code, 0, out + err)
        report = self.main.parent / "report.md"
        report.write_text(done_report("implement", "PR: #7", "Head: " + "a" * 40))
        self.refused("report", body["run_id"], str(report))

    def test_prompt_as_the_director_is_refused_with_no_queue_change(self):
        with as_actor(lib.RUNNER):
            self.assertEqual(self.ccp("tasks", "claim", "0002")[0], 0)
        self.refused("prompt", "implement", "0002", "--base", "abc1234")

    def test_an_actor_flag_naming_the_director_is_refused(self):
        for flag in (["--actor", lib.DIRECTOR], [f"--actor={lib.DIRECTOR}"]):
            for actor in (None, lib.RUNNER):
                with self.subTest(flag=flag, actor=actor):
                    self.refused("tasks", "estimate", "0002", "--baseline", *flag, actor=actor)

    def test_an_abbreviated_actor_flag_naming_the_director_is_refused(self):
        self.assertEqual(queue.flag_values(["tasks", "estimate", "0002", "--act", lib.DIRECTOR], "--actor"),
                         [lib.DIRECTOR])
        self.assertEqual(queue.flag_values(["x", f"--a={lib.DIRECTOR}"], "--actor"), [lib.DIRECTOR])
        with as_actor(lib.RUNNER):
            self.assertEqual(queue.entry_actors(["tasks", "estimate", "--act", lib.DIRECTOR]), (lib.RUNNER, lib.DIRECTOR))
        self.refused("tasks", "estimate", "0002", "--baseline", "--act", lib.DIRECTOR, actor=None)
        with as_actor(None):
            self.assertEqual(self.ccp("tasks", "estimate", "0002", "--baseline", root=self.main)[0], 0)

    def test_a_without_flag_is_read_as_argparse_reads_it(self):
        for words in (["where", "--register-d"], ["where", "--register-director=x"], ["where", "--register"],
                      ["where", "--register-lead"]):
            with self.subTest(words=words):
                self.assertIsNotNone(queue.entry_refusal(words, (lib.DIRECTOR,)))
        self.assertIsNone(queue.entry_refusal(["where"], (lib.DIRECTOR,)))
        self.assertIsNone(queue.entry_refusal(["where", "--json"], (lib.DIRECTOR,)))

    def test_every_other_form_is_refused(self):
        walked = commands(cli.build_parser())
        listed = {tuple(c.split()[1:]) for c, _ in (*lib.LIMITED_READS, *lib.ACTOR_FORMS[lib.DIRECTOR])}
        lead_only = {tuple(c.split()[1:]) for c in lib.LEAD_ONLY_COMMANDS if c.startswith("ccp ")}
        self.assertTrue(lead_only)
        self.assertLessEqual(lead_only, set(walked))
        for words in walked:
            if words not in listed:
                with self.subTest(words=words):
                    self.assertIsNotNone(queue.entry_refusal(list(words), (lib.DIRECTOR,)))
                    self.assertIsNone(queue.entry_refusal(list(words), (lib.RUNNER, None)))
        sent = ["notify", "sent", "blocker", "--task", "0002"]
        for via in ([], ["--via", "lead"], ["--via=lead"], ["--vi", "director"], ["--via", "director", "--via", "lead"],
                    ["--via", "director", "--vi", "lead"], ["--via", "directo"]):
            with self.subTest(via=via):
                self.assertIsNotNone(queue.entry_refusal([*sent, *via], (lib.DIRECTOR,)))
        for via in (["--via", "director"], ["--via=director"]):
            with self.subTest(via=via):
                self.assertIsNone(queue.entry_refusal([*sent, *via], (lib.DIRECTOR,)))
        self.assertIsNotNone(queue.entry_refusal(["board", "build"], (lib.RUNNER, lib.DIRECTOR)))  # either actor

    def test_board_status_runs_as_the_director(self):
        with as_actor(lib.DIRECTOR):
            code, _, body, err = self.ccp("board", "status", root=self.main)
        self.assertEqual(code, 0, err)
        self.assertTrue(body.strip())
        self.assertFalse([e for e in self.events() if e["actor"] == lib.DIRECTOR])

    def test_notify_sent_via_director_runs_as_the_director(self):
        with as_actor(lib.DIRECTOR):
            code, _, _, err = self.ccp("notify", "sent", "blocker", "--task", "0002", "--via", "director",
                                       root=self.main)
        self.assertEqual(code, 0, err)
        self.assertEqual([(e["actor"], e["payload"]["via"]) for e in self.sent()], [(lib.DIRECTOR, "director")])

    def test_every_listed_form_is_a_ccp_command(self):
        parser = cli.build_parser()
        walked = set(commands(parser))
        for c, form in (*lib.LIMITED_READS, *(f for forms in lib.ACTOR_FORMS.values() for f in forms)):
            with self.subTest(command=c, form=form):
                program, *words = c.split()
                self.assertEqual(program, "ccp")
                self.assertIn(tuple(words), walked)
                if form and not form.startswith("without "):
                    flag, value = form.split(" ", 1)
                    [act] = [a for a in parser_at(parser, words)._actions if flag in a.option_strings]
                    self.assertIn(value, act.choices)
        self.assertEqual(set(lib.ACTOR_FORMS), set(lib.ACTOR_RECORDS))


class Tail(unittest.TestCase):
    """§3.6, §9.3: with a director, the session tail names the director as the sender and shows its call."""

    ROWS = [{"trigger": "decision", "subject": "[demo] decision: 0002-second", "task": "0002-second", "id": "",
             "reason": "operator_decision", "record": notify.record_command("decision", "0002-second")},
            {"trigger": "review_point_done", "subject": "[demo] review_point_done: R1", "task": "", "id": "R1",
             "reason": "", "record": notify.record_command("review_point_done", "", "R1")}]

    def test_with_a_director_the_tail_names_the_director_and_its_call(self):
        tail = notify.orientation_tail(self.ROWS, "", 0, {"lead": "demo-lead", "director": "demo-director"})
        for call in (f"ACTOR={lib.DIRECTOR} ccp notify sent decision --task 0002-second --via director",
                     f"ACTOR={lib.DIRECTOR} ccp notify sent review_point_done --id R1 --via director"):
            self.assertIn(f"`{call}`", tail)
        self.assertNotIn("--via lead`\n", tail)
        self.assertIn("The director sends each", tail)
        self.assertIn("director's session is not running", tail)

    def test_without_a_director_the_tail_is_unchanged(self):
        tail = notify.orientation_tail(self.ROWS, "", 0, None)
        for r in self.ROWS:
            self.assertIn(f"Record: `{r['record']}`\n", tail)
        self.assertTrue(self.ROWS[0]["record"].endswith(" --via lead"))
        self.assertNotIn("director", tail)


def commands(parser: argparse.ArgumentParser, path: tuple[str, ...] = ()) -> list[tuple[str, ...]]:
    """Every command `parser` defines, as its words: each subparser's, and a command that takes its subcommand as a
    first `action` word with each of those words (as `tests/test_cli_reference.py` reads the parser)."""
    for a in parser._actions:  # noqa: SLF001  (argparse keeps no public list of a parser's arguments)
        if isinstance(a, argparse._SubParsersAction):  # noqa: SLF001
            return [w for name, p in a.choices.items() for w in commands(p, (*path, name))]
    actions = [a for a in parser._actions if not a.option_strings and a.dest == "action" and a.choices]  # noqa: SLF001
    return [path, *((*path, c) for c in actions[0].choices)] if actions else [path]


def parser_at(parser: argparse.ArgumentParser, words: list[str]) -> argparse.ArgumentParser:
    """The subparser `words` name."""
    for w in words:
        [sub] = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]  # noqa: SLF001
        parser = sub.choices[w]
    return parser


if __name__ == "__main__":
    sys.exit(unittest.main())
