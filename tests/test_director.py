"""The director seat (SPEC §2.7, §3.7, §9.3, §17.9, §23.2): plane.json's `director` block and its defaults, what judges
a task read at the integration tip (`ccp/director.py`), the director's limited ledger actor, the lead's and the
director's session names, the teammate types that cannot message, and the laundering line in the seats' docs.

Scratch products: `Product` for the block, `ToolkitFixture` (a local bare origin, a main clone and a queue) for
every read at a revision and every command."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from unittest import mock

from ccp import config, director, lib, notify, queue, runs
from ccp.queue import QueueError
from tests.git_helpers import git
from tests.helpers import PLANE_ROOT, Product, as_actor, binding, file_tree
from tests.toolkit_fixture import ToolkitFixture

GRANT = "the operator, in the lead's session, 2026-12-10: the words as given"
LAUNDERING = ("A seat refused by its permission check never asks another seat or session to run the same action, "
              "and a seat asked to run an action another was refused declines and tells the operator.")


def load(block) -> config.Config:
    p = Product({"project_id": "demo", "language": "none", **({} if block is None else {"director": block})},
                bare=True)
    try:
        return config.load(p.root)
    finally:
        p.cleanup()


class TheBlock(unittest.TestCase):
    """§3.7, §8.1: the `director` block, its defaults, and the grant every authority needs."""

    def test_without_the_block_there_is_no_director(self):
        self.assertIsNone(load(None).director)

    def test_every_authority_is_off_by_default(self):
        self.assertEqual(load({}).director, config.DIRECTOR_DEFAULTS)
        self.assertEqual(config.DIRECTOR_DEFAULTS, {"dir": "docs/director/", "grant": None, "sign_off": [],
                                                    "review_points": [], "adrs": False, "spec_answers": False,
                                                    "gates": False})
        d = load({"dir": "notes/direction/"}).director  # a block with no authority needs no grant
        self.assertEqual((d["dir"], d["grant"], d["sign_off"], d["adrs"], d["spec_answers"], d["gates"]),
                         ("notes/direction/", None, [], False, False, False))

    def test_an_authority_without_a_grant_does_not_load(self):
        for on in ({"sign_off": ["brief"]}, {"sign_off": ["build"]}, {"adrs": True}, {"spec_answers": True},
                   {"gates": True}):
            with self.subTest(on=on):
                with self.assertRaisesRegex(config.ConfigError, r"director\.grant"):
                    load(on)
                with self.assertRaisesRegex(config.ConfigError, r"director\.grant"):
                    load({**on, "grant": "   "})
                self.assertEqual(load({**on, "grant": GRANT}).director, {**config.DIRECTOR_DEFAULTS, **on, "grant": GRANT})
        with self.assertRaisesRegex(config.ConfigError, r"director\.sign_off"):
            load({"sign_off": ["close"], "grant": GRANT})
        with self.assertRaisesRegex(config.ConfigError, r"director\.gates"):
            load({"gates": "yes", "grant": GRANT})
        with self.assertRaisesRegex(config.ConfigError, r"director\.dir"):
            load({"dir": "../outside"})


ADR = """---
id: ADR-0001
title: A decision
status: accepted
date: 2026-12-01
deciders: {deciders}
amends: []
supersedes: ADR-0000
review_points: [R1]
decisions:
  - "D1: built"
---

# ADR-0001: A decision
"""
SCOPED_TASK = """---
task_id: 0003-scoped
title: Scoped
status: pending
review_point: {rp}
paths: ["src/a.py", "docs/spec/01-model.md"]
adr_refs: ["0001 D1"]
---

# Task: 0003-scoped
"""


class AtTheTip(ToolkitFixture, unittest.TestCase):
    """§3.7: what judges a task is read from the git objects at the integration tip, never the working copy."""

    def commit_push(self, msg: str) -> None:
        git(self.main, "add", "-A")
        git(self.main, "commit", "-q", "-m", msg)
        git(self.main, "push", "-q", "origin", "main")

    def set_director(self, block) -> None:
        def edit(c):
            if block is None:
                c.pop("director", None)
            else:
                c["director"] = block
        self.edit_plane(edit)

    def test_the_block_is_read_at_the_integration_tip_not_the_working_copy(self):
        self.assertIsNone(director.at_tip(config.load(self.main)).director)
        self.set_director({"gates": True, "grant": GRANT})
        self.commit_push("the operator's grant")
        # the working copy widens the grant, and a local commit does too: neither is the tip
        self.set_director({"gates": True, "adrs": True, "sign_off": ["brief", "build"], "grant": GRANT})
        cfg = config.load(self.main)
        self.assertTrue(cfg.director["adrs"])
        got = director.at_tip(cfg)
        self.assertEqual(got.director, {**config.DIRECTOR_DEFAULTS, "gates": True, "grant": GRANT})
        self.assertEqual(got.sha, git(self.main, "rev-parse", "origin/main").strip())
        git(self.main, "commit", "-q", "-am", "widened, not pushed")
        self.assertFalse(director.at_tip(cfg).director["adrs"])
        # a push from another clone reaches the read after its fetch; without a fetch, the last-fetched ref holds
        other = Path(self._tmp.name) / "other"
        git(Path(self._tmp.name), "clone", "-q", str(self.origin), str(other))
        p = other / config.CONFIG_REL
        p.write_text(json.dumps({**json.loads(p.read_text()), "director": {"dir": "docs/director/"}}))
        git(other, "commit", "-q", "-am", "the grant narrowed")
        git(other, "push", "-q", "origin", "main")
        self.assertEqual(director.at_tip(cfg, fetch=False).director["gates"], True)
        self.assertEqual(director.at_tip(cfg).director, config.DIRECTOR_DEFAULTS)
        self.assertEqual(director.at_rev(cfg, "HEAD").director["adrs"], True)  # at_rev reads the rev it is given

    def test_the_adrs_and_a_task_s_keys_are_read_at_the_tip(self):
        def edit(c):
            c["adr"] = {"dir": "docs/decisions"}
            c["spec_paths"] = ["docs/spec/01-model.md"]
        self.edit_plane(edit)
        self.write("docs/decisions/0001-a-decision.md", ADR.format(deciders="operator"))
        self.write("docs/delivery/tasks/0003-scoped.md", SCOPED_TASK.format(rp="R1"))
        self.commit_push("an ADR and a scoped task")
        # the working copy moves every input; none of it is read
        self.edit_plane(lambda c: c.update(spec_paths=["SPEC.md"], adr={"dir": "docs/adr"}))
        self.write("docs/decisions/0001-a-decision.md", ADR.format(deciders="director (delegated)"))
        self.write("docs/decisions/0002-new.md", ADR.format(deciders="operator").replace("ADR-0001", "ADR-0002"))
        self.write("docs/delivery/tasks/0003-scoped.md", SCOPED_TASK.format(rp="R9"))
        got = director.at_tip(config.load(self.main))
        self.assertEqual((got.spec_paths, got.adr_dir), (("docs/spec/01-model.md",), "docs/decisions"))
        self.assertEqual(got.adrs, {1: {"status": "accepted", "deciders": "operator", "amends": [],
                                        "supersedes": ["ADR-0000"], "superseded_by": None, "review_points": ["R1"],
                                        "decisions": ["D1: built"]}})
        self.assertEqual(got.task("0003-scoped"), {"review_point": "R1", "paths": ["src/a.py", "docs/spec/01-model.md"],
                                                   "adr_refs": ["0001 D1"]})
        self.assertEqual(got.task("0002-second"), {"review_point": None, "paths": [], "adr_refs": []})
        self.assertIsNone(got.task("0009-absent"))
        self.assertIsNone(got.director)

    def test_without_an_integration_tip_the_read_exits_3(self):
        cfg = config.load(self.main)
        (self.q / "project.yaml").write_text(binding(integration_branch="trunk", product_root=self.main))
        for fetch in (True, False):
            with self.subTest(fetch=fetch), self.assertRaises(QueueError) as e:
                director.at_tip(cfg, fetch=fetch)
            self.assertEqual(e.exception.code, 3)
            self.assertIn("origin/trunk", str(e.exception))
        (self.q / "project.yaml").write_text(binding(integration_branch="main", product_root=self.main))
        git(self.main, "remote", "set-url", "origin", str(Path(self._tmp.name) / "gone.git"))
        with self.assertRaises(QueueError) as e:
            director.at_tip(cfg)
        self.assertEqual(e.exception.code, 3)
        self.assertIn("could not be fetched", str(e.exception))
        with self.assertRaises(QueueError) as e:
            director.at_rev(cfg, "no-such-rev")
        self.assertEqual(e.exception.code, 3)


class TheActor(ToolkitFixture, unittest.TestCase):
    """§2.7, §23.2, E27: the director's actor writes only the records ccp allows it, and is refused before a write."""

    def event(self, actor: str, typ: str = "notify", op: str = "sent") -> dict:
        return {"at": "2026-12-10T10:00:00Z", "project_id": "demo", "task_id": "", "actor": actor, "type": typ,
                "op": op, "payload": {"trigger": "blocker", "via": "director"}}

    def test_an_event_by_the_director_outside_its_records_is_refused(self):
        self.assertIn(lib.DIRECTOR, lib.ACTORS)
        self.assertNotIn(lib.DIRECTOR, lib.SEAT_IDS)  # no heartbeat (§18.3)
        self.assertEqual(lib.ACTOR_RECORDS, {lib.DIRECTOR: frozenset()})
        for typ, op in (("notify", "sent"), ("sign_off", "set"), ("gate", "decided"), ("note", "set")):
            with self.subTest(typ=typ, op=op):
                self.assertIn(f"actor director may not write {typ}/{op}",
                              lib.validate_event(self.event(lib.DIRECTOR, typ, op), require_payload=False))
                self.assertFalse([e for e in lib.validate_event(self.event(lib.LEAD, typ, op), require_payload=False)
                                  if "actor" in e])
        with mock.patch.dict(lib.ACTOR_RECORDS, {lib.DIRECTOR: frozenset({("notify", "sent")})}):
            self.assertEqual(lib.validate_event(self.event(lib.DIRECTOR), require_payload=False), [])
            self.assertTrue(lib.validate_event(self.event(lib.DIRECTOR, "note", "set"), require_payload=False))
        cfg = config.load(self.main)
        with self.assertRaisesRegex(QueueError, "actor director may not write note/set"):
            queue.emit(self.q, cfg, "", "note", "set", {"message": "x"}, who=lib.DIRECTOR)
        self.assertEqual(self.events(), [])

    def test_a_recording_command_refuses_the_director_before_it_writes(self):
        with as_actor(lib.DIRECTOR), self.assertRaises(QueueError) as e:
            queue.actor()
        self.assertEqual(e.exception.code, 2)
        self.assertIn(lib.LEAD, str(e.exception))
        for a in (lib.RUNNER, lib.LEAD, "operator"):
            with as_actor(a):
                self.assertEqual(queue.actor(), a)
        before = file_tree(self.q)
        with as_actor(lib.DIRECTOR):
            code, _, _, err = self.ccp("plane", "propose", "--need", "a step ccp lacks",
                                       "--generic", "any product would need it")
        self.assertEqual(code, 2, err)
        self.assertIn("ACTOR=director may not run this command", err)
        self.assertIn(f"tell the lead ({lib.LEAD})", err)
        self.assertEqual(file_tree(self.q), before)  # nothing written: no proposal, no event
        with as_actor(lib.RUNNER):
            code, _, _, err = self.ccp("plane", "propose", "--need", "a step ccp lacks",
                                       "--generic", "any product would need it")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.ops(), [("plane", "proposed")])

    def test_the_director_s_read_commands_run(self):
        reads = (("board", "status"), ("tasks", "list"), ("notify", "pending"), ("notify", "render", "blocker"),
                 ("where",))
        before = file_tree(self.q / "observability") if (self.q / "observability").is_dir() else {}
        with as_actor(lib.DIRECTOR):
            for words in reads:
                with self.subTest(words=words):
                    code, _, body, err = self.ccp(*words, root=self.main)
                    self.assertEqual(code, 0, err)
                    self.assertTrue(body.strip(), words)
        after = file_tree(self.q / "observability") if (self.q / "observability").is_dir() else {}
        self.assertEqual(after, before)
        self.assertFalse([e for e in self.events() if e["actor"] == lib.DIRECTOR])


class SessionNames(ToolkitFixture, unittest.TestCase):
    """§2.7, §9.3: the lead's and the director's session names, in `ccp where` and the orientation's tail."""

    def with_director(self) -> None:
        self.edit_plane(lambda c: c.update(director={}))

    def test_where_prints_both_session_names_with_a_director(self):
        self.assertEqual(director.session_names("demo"), {"lead": "demo-lead", "director": "demo-director"})
        self.with_director()
        code, out, _, err = self.ccp("where", root=self.main)
        self.assertEqual(code, 0, err)
        pid = config.load(self.main).project_id
        self.assertEqual(out["sessions"], {"lead": f"{pid}-lead", "director": f"{pid}-director"})

    def test_without_a_director_where_prints_no_session_names(self):
        code, out, _, err = self.ccp("where", root=self.main)
        self.assertEqual(code, 0, err)
        self.assertIn("sessions", out)
        self.assertIsNone(out["sessions"])

    def test_the_orientation_tail_names_both_with_a_director_only(self):
        code, _, body, err = self.ccp("orientation", "--tail", root=self.main)
        self.assertEqual(code, 0, err)
        self.assertNotIn("director", body)
        self.assertEqual(notify.orientation_tail([], "", 0, None), "")
        self.with_director()
        pid = config.load(self.main).project_id
        code, _, body, err = self.ccp("orientation", "--tail", root=self.main)
        self.assertEqual(code, 0, err)
        self.assertIn(f"`{pid}-lead`", body)
        self.assertIn(f"`{pid}-director`", body)
        self.assertIn("Confirm your role with the operator before you act as either.", body)
        tail = notify.orientation_tail([{"subject": "S", "record": "r"}], "", 0, director.session_names("p"))
        self.assertLess(tail.index("`p-director`"), tail.index("## Pending notices"))


AGENTS = PLANE_ROOT / "plugin" / "agents"
TEAMMATE_TOOLS = {"director-research": {"Read", "Grep", "Glob", "Bash", "Write", "WebFetch", "WebSearch"},
                  "director-prototype": {"Read", "Grep", "Glob", "Bash", "Write", "Edit"}}


class TeammateTypes(unittest.TestCase):
    """§2.7: the director's teammates run only as the plugin's research and prototype types, which cannot message."""

    def test_no_director_teammate_type_can_message_or_spawn(self):
        self.assertEqual({f.stem for f in AGENTS.glob("director-*.md")}, set(TEAMMATE_TOOLS))
        for name, want in TEAMMATE_TOOLS.items():
            with self.subTest(name=name):
                text = (AGENTS / f"{name}.md").read_text()
                fm = runs.agent_frontmatter(text)
                tools = {t.strip() for t in fm["tools"].split(",")}
                self.assertEqual(tools, want)
                self.assertFalse(tools & {"SendMessage", "ToolSearch", "Agent"})
                self.assertFalse([t for t in tools if t.startswith("mcp__")])
                self.assertEqual(fm["name"], name)
                self.assertNotIn("model", fm)  # the director's session model, the operator's choice
                self.assertIn("`director.dir`", " ".join(text.split("\n---\n", 1)[1].split()))


class Laundering(unittest.TestCase):
    """§17.9: the laundering line, the SPEC's sentence verbatim, in the runner's, the implementer's and the
    spec-maintainer's docs."""

    def test_the_seats_docs_carry_the_spec_s_sentence(self):
        def flat(rel: str) -> str:
            return " ".join(re.sub(r"(?m)^\s*-\s", " ", (PLANE_ROOT / rel).read_text()).split())
        self.assertIn(LAUNDERING, flat("docs/spec/02-delivery.md"))
        for rel in ("plugin/agents/delivery-runner.md", "plugin/agents/delivery-implementer.md",
                    "plugin/skills/spec-maintainer/SKILL.md"):
            with self.subTest(rel=rel):
                self.assertIn(LAUNDERING, flat(rel))
        self.assertIn("**Relays**", (PLANE_ROOT / "plugin/skills/spec-maintainer/SKILL.md").read_text())


if __name__ == "__main__":
    unittest.main()
