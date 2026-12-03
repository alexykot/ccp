"""SPEC §9.1, §9.5, §17.2, §19: the plane reads no managed copy. A product that still holds an agent definition,
the architect skill and the triage and spec-maintainer protocols gets the plugin's: the agent type and its pins,
the `ccp` a worker prompt names, the architect pass's skill and plugin directory, the triage protocol the lead is
sent, the lead's protocol for a spec question and the runner's agent type. This is the one test module that writes a
product copy."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ccp import architecture_review as ar, prompt, runs, seats
from tests.architect_fixture import FINDING, Harness
from tests.git_helpers import git
from tests.helpers import binding, PLANE_ROOT, Product

PLUGIN = PLANE_ROOT / "plugin"
COPIES = {
    ".claude/agents/delivery-implementer.md": "---\nname: delivery-implementer\nmodel: claude-x\neffort: low\n---\n",
    ".claude/agents/delivery-runner.md": "---\nname: delivery-runner\nmodel: opus\neffort: max\n---\n",
    ".claude/skills/architect/SKILL.md": "---\nname: architect\n---\n# Mine\n",
    "docs/delivery/REVIEW-TRIAGE.md": "# my triage\n",
    "docs/delivery/SPEC-MAINTAINER.md": "# my protocol\n",
}


def with_copies(p: Product) -> Product:
    for rel, text in COPIES.items():
        p.write(rel, text)
    return p


class AgentAndPrompt(unittest.TestCase):
    def setUp(self):
        self.mine, self.bare = with_copies(Product()), Product()
        self.addCleanup(self.mine.cleanup)
        self.addCleanup(self.bare.cleanup)

    def test_the_agent_definition_and_its_pins_are_the_plugins(self):
        want = ("ccp:delivery-implementer", PLUGIN / "agents/delivery-implementer.md")
        self.assertEqual(runs.definition(self.mine.cfg, "delivery-implementer"), want)
        self.assertEqual(runs.expected(self.mine.cfg, "delivery-implementer"),
                         runs.expected(self.bare.cfg, "delivery-implementer"))
        pins = seats.definition_pins(self.mine.cfg, "delivery-implementer")
        self.assertEqual(pins["source"], "plane:plugin/agents/delivery-implementer.md (plugin)")

    def test_the_command_a_worker_prompt_names_is_as_for_a_product_without_copies(self):
        for on_path in ("/usr/local/bin/ccp", None):
            with mock.patch("shutil.which", return_value=on_path):
                self.assertEqual(prompt.ccp_command(self.mine.cfg), prompt.ccp_command(self.bare.cfg))
        with mock.patch("shutil.which", return_value="/usr/local/bin/ccp"):
            self.assertEqual(prompt.ccp_command(self.mine.cfg), "ccp")


class ArchitectAndTriage(Harness):
    def setUp(self):
        super().setUp()
        with_copies(self.p)
        git(self.p.root, "add", "-A")
        git(self.p.root, "commit", "-qm", "copies")

    def test_the_pass_runs_the_plugins_skill_and_the_lead_triages_by_the_plugins_protocol(self):
        self.stub_report([FINDING])
        code, res, _ = self.dpj("architect", "run", "--force")
        self.assertEqual((code, res["outcome"]), (0, "reported"), res)
        argv = json.loads(Path(f"{self.report}.argv").read_text())
        self.assertEqual(argv[argv.index("--plugin-dir") + 1], str(PLUGIN))
        body = argv[argv.index("-p") + 1]
        self.assertIn(str(PLUGIN / "skills/architect/SKILL.md"), body)
        self.assertNotIn(".claude/skills", body)
        code, res, _ = self.dpj("architect", "triage", res["review_id"])
        self.assertEqual((code, res["outcome"]), (0, "sent_async"), res)
        message = res["actions"][0]["message"]
        self.assertIn(str(PLUGIN / "skills/review-triage/SKILL.md"), message)
        self.assertNotIn("REVIEW-TRIAGE.md", message)


    def test_a_missing_plugin_skill_is_refused_whatever_the_product_holds(self):
        with tempfile.TemporaryDirectory() as empty, mock.patch.object(ar, "PLUGIN_DIR", Path(empty)):
            code, _, err = self.ccp("architect", "run", "--force")
            self.assertNotEqual(code, 0)
            self.assertIn("no architect skill: the plugin's is missing", err)
            self.assertNotIn(".claude/skills", err)
        self.stub_report([FINDING])
        code, res, _ = self.dpj("architect", "run", "--force")
        with tempfile.TemporaryDirectory() as empty, mock.patch.object(ar, "PLUGIN_DIR", Path(empty)):
            code, _, err = self.ccp("architect", "triage", res["review_id"])
        self.assertNotEqual(code, 0)
        self.assertIn("the review-triage protocol (the plugin's skill)", err)
        self.assertNotIn("REVIEW-TRIAGE.md", err)


class SpecMaintainerAndRunner(unittest.TestCase):
    def test_the_lead_protocol_and_the_runner_type_are_the_plugins(self):
        sys.path.insert(0, str(PLANE_ROOT / "scripts/observability"))
        import spec_maintainer as sm
        import team
        p = with_copies(Product())
        self.addCleanup(p.cleanup)
        with tempfile.TemporaryDirectory() as q:
            Path(q, "project.yaml").write_text(binding(product_root=p.root))
            self.assertEqual(team.runner_cfg(Path(q))["agent_type"], "ccp:delivery-runner")
            asked = {"question_id": "sq-1", "task_id": "0001-a", "blocks": []}
            message = sm.lead_message_action(Path(q), asked)["message"]
        self.assertEqual(Path(sm.protocol_doc_path()), PLUGIN / "skills/spec-maintainer/SKILL.md")
        self.assertIn(str(PLUGIN / "skills/spec-maintainer/SKILL.md"), message)
        self.assertNotIn("SPEC-MAINTAINER.md", message)


if __name__ == "__main__":
    unittest.main()
