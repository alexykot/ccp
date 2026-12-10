"""A director sign-off (SPEC §3.5, §3.7, ADR-0047 D4, D5): recorded as delegated, in one spelling, only within the grant
at the integration tip; re-checked there at claim and close; what judges a task out of a task's own PR's reach; and the
operator's revocation.

Scratch products on `ToolkitFixture` (a local bare origin, a main clone, a runner worktree and a queue), with a
`director` block committed at the tip."""
from __future__ import annotations

import json
import os
import time
import unittest
from pathlib import Path
from unittest import mock

from ccp import adr, config, director, lifecycle, queue
from ccp.queue import lib
from tests.git_helpers import git
from tests.helpers import PLANE_ROOT, as_lead
from tests.toolkit_fixture import ToolkitFixture

GRANT = "the operator, in the lead's session, 2026-12-10: the words as given"
TASK_FILE = "docs/delivery/tasks/0002-second.md"
SPEC = "docs/spec/01-model.md"
BLOCK = {"grant": GRANT, "sign_off": ["brief", "build"]}

ADR_TEXT = """---
id: ADR-{n:04d}
title: Decision {n}
status: {status}
date: 2026-12-01
deciders: {deciders}
{extra}decisions:
  - "D1 {state}"
---

# ADR-{n:04d}: Decision {n}
"""


def adr_text(n: int, status: str = "accepted", deciders: str = "operator", state: str = "not_built",
             extra: str = "") -> str:
    return ADR_TEXT.format(n=n, status=status, deciders=deciders, state=state, extra=extra)


class Base(ToolkitFixture, unittest.TestCase):
    """A product with a director, a SPEC file, an ADR 1 the operator accepted and an ADR 2 the director did, and the
    pending task 0002 at the tip."""

    PLANE_JSON = {**ToolkitFixture.PLANE_JSON, "director": BLOCK, "adr": {"dir": "docs/adr"},
                  "spec_paths": ["docs/spec/"]}

    def setUp(self):
        super().setUp()
        self.write(SPEC, "# Model\n")
        self.write("docs/adr/0001-operator-decision.md", adr_text(1))
        self.write("docs/adr/0002-delegated-decision.md", adr_text(2, deciders="director (delegated)"))
        self.push("a SPEC file and two ADRs", SPEC, "docs/adr/0001-operator-decision.md",
                  "docs/adr/0002-delegated-decision.md")

    # ------------------------------------------------------------------ the product

    def push(self, msg: str, *paths: str) -> str:
        """Commit `paths` on the main clone, push, and bring the runner worktree to the new tip: the tip."""
        git(self.main, "pull", "-q", "--ff-only", "origin", "main")  # a close reconciles on the origin
        git(self.main, "add", *paths)
        git(self.main, "commit", "-q", "-m", msg)
        git(self.main, "push", "-q", "origin", "main")
        git(self.runner, "fetch", "-q", "origin")
        git(self.runner, "checkout", "-q", "--detach", "origin/main")
        return git(self.main, "rev-parse", "HEAD")

    def task(self, **fm: object) -> None:
        """Give 0002 these frontmatter keys (a list as JSON), commit and push."""
        lines = "".join(f"{k}: {json.dumps(v) if isinstance(v, list) else v}\n" for k, v in fm.items())
        p = self.main / TASK_FILE
        p.write_text(p.read_text().replace("depends_on:", f"{lines}depends_on:", 1))
        self.push("0002's keys", TASK_FILE)

    def pending(self, tid: str) -> None:
        """A pending task at the tip, `tid`."""
        text = (self.main / TASK_FILE).read_text().replace("0002-second", tid).replace('depends_on: ["0001-first"]',
                                                                                        "depends_on: []")
        self.write(f"docs/delivery/tasks/{tid}.md", text)
        self.push(f"{tid} written", f"docs/delivery/tasks/{tid}.md")

    def plane(self, edit) -> str:
        """Change plane.json on the main clone, commit and push: the tip."""
        self.edit_plane(edit)
        return self.push("plane.json", config.CONFIG_REL)

    def block(self, **changes: object) -> None:
        self.plane(lambda c: c.__setitem__("director", {**BLOCK, **changes}))

    def lead(self, *args: str):
        with as_lead():
            return self.ccp(*args)

    def sign(self, *extra: str, by: str = "director", words: str = "the director signs it"):
        return self.lead("tasks", "sign-off", "0002", "--by", by, "--words", words, *extra)

    def recorded(self, op: str = "recorded") -> list[dict]:
        return [e for e in self.events() if (e["type"], e["op"]) == ("sign_off", op)]

    def commit_in_runner(self, files: dict[str, str], base: str = "origin/main") -> str:
        """A commit of `files` over `base` in the runner worktree, left there: its sha; the worktree goes back to the tip."""
        git(self.runner, "checkout", "-q", "--detach", base)
        for rel, text in files.items():
            p = self.runner / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        git(self.runner, "add", *files)
        git(self.runner, "commit", "-q", "-m", "a head")
        sha = git(self.runner, "rev-parse", "HEAD")
        git(self.runner, "checkout", "-q", "--detach", "origin/main")
        return sha

    def gaps(self, head: str, stages: list[str] | None = None) -> list[str]:
        """`lifecycle.director_gaps` for 0002 as close asks it, at PR head `head`."""
        cfg = config.load(self.runner)
        return lifecycle.director_gaps(cfg, self.q, queue.task_meta(cfg, "0002"), stages or ["brief", "build"],
                                       (self.PR, head))

    def to_pr(self, files: dict[str, str] | None = None, beyond: list[str] | None = None) -> str:
        """Claim 0002, commit `files` and a work file on its branch, push, open its PR, verify it: the PR head."""
        code, _, out, err = self.ccp("tasks", "claim", "0002")
        self.assertEqual(code, 0, out + err)
        wt = self.main / config.WORKTREES_DIR / "impl-0002"
        (wt / "feature.txt").write_text("built\n")
        for rel, text in (files or {}).items():
            p = wt / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        git(wt, "add", "feature.txt", *(files or {}))
        git(wt, "commit", "-q", "-m", "Task 0002: build it")
        git(wt, "push", "-q", "-u", "origin", "task/0002-second")
        self.open_pr()
        head = git(wt, "rev-parse", "HEAD")
        self.ccp("prompt", "verify", "0002", "--pr", self.PR, "--head", head)
        self.verdict(head, beyond)
        return head

    def verdict(self, head: str, beyond: list[str] | None = None) -> None:
        rec = json.loads((PLANE_ROOT / "contracts/verification.example.json").read_text())
        rec.update(task_id="0002-second", head_sha=head, spec_beyond_intent=beyond or [])
        rec.pop("checked_at", None)
        rec["checks"] = [{"dod_check_id": "cmd-01", "pass": True, "evidence": "ran it", "produced_by": "verifier"}]
        f = Path(self._tmp.name) / "verdict.json"
        f.write_text(json.dumps(rec))
        code, _, out, err = self.ccp("verify", "record", str(f))
        self.assertEqual(code, 0, out + err)

    def close(self):
        return self.ccp("tasks", "close", "0002", "--pr", self.PR)


# ----------------------------------------------------------------------------- the two single sources

class SingleSources(unittest.TestCase):
    """§3.7, ADR-0047 L1, L2: `adr.operator_accepted` and `director.judging_changes`, each defined once."""

    def inputs(self, adrs=None, block=None, spec_paths=("docs/spec/",), adr_dir="docs/adr") -> director.ScopeInputs:
        return director.ScopeInputs(Path("."), "x", block, spec_paths, adr_dir, adrs or {})

    def meta(self, **kw) -> dict:
        return {"status": "accepted", "deciders": "operator", "amends": [], "supersedes": [], "superseded_by": [],
                "review_points": [], "decisions": ["D1 not_built", "D2 built"], **kw}

    def test_operator_accepted_reads_deciders(self):
        self.assertEqual(adr.DELEGATED_DECIDERS, "director (delegated)")
        for deciders, want in (("operator", True), ("operator, lead", True), (None, True), ("", True),
                               ("director (delegated)", False), ("  director (delegated)  ", False),
                               ("director", True), ("Director (delegated)", True)):
            with self.subTest(deciders=deciders):
                self.assertIs(adr.operator_accepted({"deciders": deciders}), want)
        self.assertTrue(adr.operator_accepted({}))
        self.assertFalse(adr.operator_accepted(adr.parse("id: ADR-0001\nstatus: accepted\ndeciders: director (delegated)")))

    def test_judging_changes_names_each_change_between_two_revisions(self):
        old = self.inputs({1: self.meta(), 2: self.meta(deciders="director (delegated)")}, block={"gates": False})
        self.assertEqual(director.judging_changes(old, old), [])
        # the block, spec_paths and adr.dir, in that order
        new = self.inputs({1: self.meta(), 2: self.meta(deciders="director (delegated)")}, block={"gates": True},
                          spec_paths=("SPEC.md",), adr_dir="docs/decisions")
        self.assertEqual(director.judging_changes(old, new), ["director", "spec_paths", "adr.dir"])
        # a block added or removed is a change too; a spec_paths list in another order is not
        self.assertEqual(director.judging_changes(self.inputs(), self.inputs(block={})), ["director"])
        self.assertEqual(director.judging_changes(self.inputs(spec_paths=("a", "b")), self.inputs(spec_paths=("b", "a"))), [])
        # each existing ADR key, one at a time
        for key, value in (("status", "retired"), ("deciders", "director (delegated)"), ("amends", ["ADR-0009"]),
                           ("supersedes", ["ADR-0009"]), ("review_points", ["R1"])):
            with self.subTest(key=key):
                self.assertEqual(director.judging_changes(old, self.inputs({**old.adrs, 1: self.meta(**{key: value})},
                                                                           block={"gates": False})), [f"ADR 1 {key}"])
        # the same list in another order is no change
        two = self.inputs({1: self.meta(review_points=["R1", "R2"])}, block=None)
        self.assertEqual(director.judging_changes(two, self.inputs({1: self.meta(review_points=["R2", "R1"])})), [])
        # an added ADR holds only as proposed
        added = lambda status: self.inputs({**old.adrs, 3: self.meta(status=status)}, block={"gates": False})  # noqa: E731
        self.assertEqual(director.judging_changes(old, added("accepted")), ["ADR 3 added as accepted"])
        self.assertEqual(director.judging_changes(old, added("proposed")), [])
        self.assertEqual(director.judging_changes(old, self.inputs({**old.adrs, 3: self.meta(status=None)},
                                                                   block={"gates": False})), ["ADR 3 added as no status"])
        # a decision retired, or superseded_by set, on an operator-accepted ADR; neither on a delegated one; built is none
        retired = lambda n, st, **kw: self.inputs({**old.adrs, n: self.meta(  # noqa: E731
            **{"deciders": "operator" if n == 1 else "director (delegated)"}, **kw,
            decisions=[f"D1 {st}", "D2 built"])}, block={"gates": False})
        self.assertEqual(director.judging_changes(old, retired(1, "retired by ADR-0003 D1")), ["ADR 1 decisions retired D1"])
        self.assertEqual(director.judging_changes(old, retired(2, "retired")), [])
        self.assertEqual(director.judging_changes(old, retired(1, "built")), [])
        self.assertEqual(director.judging_changes(old, self.inputs({**old.adrs, 1: self.meta(superseded_by=["ADR-0003"])},
                                                                   block={"gates": False})), ["ADR 1 superseded_by"])
        self.assertEqual(director.judging_changes(old, self.inputs({**old.adrs, 2: self.meta(
            deciders="director (delegated)", superseded_by=["ADR-0003"])}, block={"gates": False})), [])
        # a decision already retired stays retired: not an added entry
        was = self.inputs({1: self.meta(decisions=["D1 retired", "D2 built"])})
        self.assertEqual(director.judging_changes(was, self.inputs({1: self.meta(decisions=["D1 retired", "D2 built"])})), [])


# ----------------------------------------------------------------------------- the record

class Record(Base):
    """§3.5 `ccp tasks sign-off --by director`."""

    def test_by_director_records_delegated_from_and_the_grant(self):
        self.task(sign_off="brief", review_point="R1", paths=["feature.txt"])
        code, body, out, err = self.sign(by=" director ")
        self.assertEqual(code, 0, out + err)
        ev = self.recorded()[-1]["payload"]
        self.assertEqual((ev["by"], ev["stage"], ev["delegated_from"], ev["grant"]), ("director", "brief", "operator", GRANT))
        self.assertEqual(body["sign_off"]["grant"], GRANT)
        # the operator's own, by any other name, carries neither
        code, _, out, err = self.sign(by="op", words="the operator signs it")
        self.assertEqual(code, 0, out + err)
        got = self.recorded()[-1]["payload"]
        self.assertNotIn("delegated_from", got)
        self.assertNotIn("grant", got)
        self.assertEqual(queue.sign_offs(self.q, "0002-second")["brief"]["by"], "op")

    def test_any_other_spelling_of_the_director_is_refused(self):
        self.task(sign_off="brief", paths=["feature.txt"])
        for by in ("Director", "DIRECTOR", "director-seat", "the director", "directors", "  Director ", "op/director",
                   "director (delegated)"):
            with self.subTest(by=by):
                code, _, _, err = self.sign(by=by)
                self.assertEqual(code, 2, err)
                self.assertIn("one spelling", err)
        self.assertEqual(self.recorded(), [])
        # in a product without a director block, `director` is refused too, and so is any other spelling
        self.plane(lambda c: c.pop("director"))
        for by in ("director", "Director"):
            with self.subTest(by=by, product="no director"):
                code, _, _, err = self.sign(by=by)
                self.assertEqual(code, 2, err)
        self.assertIn("no `director` block", self.sign()[3])
        self.assertEqual(self.recorded(), [])
        self.assertEqual(self.sign(by="op")[0], 0)  # the operator's own is as before

    def test_a_stage_or_review_point_the_grant_does_not_cover_is_refused_naming_the_key(self):
        head = git(self.main, "rev-parse", "HEAD")
        self.task(sign_off="[brief, build]", review_point="R1", paths=["feature.txt"])
        self.block(sign_off=["brief"])
        code, _, _, err = self.sign("--stage", "build", "--head", head)
        self.assertEqual(code, 2, err)
        self.assertIn("`director.sign_off` does not list build", err)
        self.block(sign_off=["brief", "build"], review_points=["R2", "R3"])
        for stage, extra in (("brief", []), ("build", ["--head", head])):
            with self.subTest(stage=stage):
                code, _, _, err = self.sign("--stage", stage, *extra)
                self.assertEqual(code, 2, err)
                self.assertIn("review_points` (R2, R3) does not name", err)
        self.assertEqual(self.recorded(), [])
        self.block(review_points=["R1"])
        self.assertEqual(self.sign("--stage", "brief")[0], 0)
        # the grant is the tip's: a widened working copy, not pushed, does not cover what the tip does not
        self.block(sign_off=[])
        self.edit_plane(lambda c: c.__setitem__("director", {**BLOCK}))
        code, _, _, err = self.sign("--stage", "brief")
        self.assertEqual(code, 2, err)
        self.assertIn("does not list brief (it lists none)", err)
        # no tip, no grant: exit 3
        git(self.main, "remote", "set-url", "origin", str(Path(self._tmp.name) / "gone.git"))
        git(self.runner, "remote", "set-url", "origin", str(Path(self._tmp.name) / "gone.git"))
        self.assertEqual(self.sign("--stage", "brief")[0], 3)

    def test_spec_changing_text_needs_an_operator_accepted_adr_cited(self):
        head = self.commit_in_runner({SPEC: "# Model\nchanged\n"})
        self.task(sign_off="[brief, build]", review_point="R1", paths=[SPEC])  # at brief: paths name a SPEC file
        for refs in ([], ["0002 D1"], ["0001"], ["0009 D1"]):  # none; delegated-accepted; ADR whole; not an ADR
            with self.subTest(adr_refs=refs):
                self.task(**{"adr_refs": refs})
                code, _, _, err = self.sign("--stage", "brief")
                self.assertEqual(code, 2, err)
                self.assertIn("cite no decision of an ADR the operator", err)
        self.assertEqual(self.recorded(), [])
        # a decision of an accepted ADR whose deciders is not `director (delegated)`: recorded
        self.task(adr_refs=["0002 D1", "0001 D1"])
        self.assertEqual(self.sign("--stage", "brief")[0], 0)
        # an operator ADR that is not accepted is no acceptance
        self.write("docs/adr/0001-operator-decision.md", adr_text(1, status="proposed"))
        self.push("ADR 1 proposed", "docs/adr/0001-operator-decision.md")
        self.assertEqual(self.sign("--stage", "brief")[0], 2)
        self.write("docs/adr/0001-operator-decision.md", adr_text(1))
        self.push("ADR 1 accepted", "docs/adr/0001-operator-decision.md")
        # at build: a task whose paths do not name the SPEC, whose head's diff does
        p = self.main / TASK_FILE
        p.write_text(p.read_text().replace(f'paths: ["{SPEC}"]', 'paths: ["feature.txt"]').replace(
            'adr_refs: ["0002 D1", "0001 D1"]', "adr_refs: []"))
        self.push("0002 no longer names the SPEC", TASK_FILE)
        self.assertEqual(self.sign("--stage", "brief")[0], 0)  # paths name none
        code, _, _, err = self.sign("--stage", "build", "--head", head)
        self.assertEqual(code, 2, err)
        self.assertIn("diff docs/spec/01-model.md", err)
        plain = self.commit_in_runner({"feature.txt": "x\n"})
        self.assertEqual(self.sign("--stage", "build", "--head", plain)[0], 0)
        # or whose latest verdict lists spec_beyond_intent
        self.verdict(plain, ["docs/spec/01-model.md §3.5: more than the brief calls for"])
        code, _, _, err = self.sign("--stage", "build", "--head", plain)
        self.assertEqual(code, 2, err)
        self.assertIn("spec_beyond_intent", err)
        self.assertEqual(self.sign("--stage", "build", "--head", plain, by="op")[0], 0)


# ----------------------------------------------------------------------------- claim and close

class ClaimAndClose(Base):
    """§3.5, §3.7, ADR-0047 L5: a delegated sign-off counts as the operator's only while the grant at the tip covers it."""

    def test_claim_accepts_a_covered_delegated_sign_off(self):
        self.task(sign_off="brief", review_point="R1", paths=["feature.txt"])
        code, _, _, err = self.ccp("tasks", "claim", "0002")
        self.assertEqual(code, 3)
        self.assertIn("no brief sign-off", err)
        self.assertEqual(self.sign()[0], 0)
        code, _, out, err = self.ccp("tasks", "claim", "0002")
        self.assertEqual(code, 0, out + err)

    def test_a_narrowed_grant_reverses_what_it_no_longer_covers(self):
        self.task(sign_off="brief", review_point="R1", paths=["feature.txt"])
        self.assertEqual(self.sign()[0], 0)
        for change, key in (({"sign_off": ["build"]}, "`director.sign_off` does not list brief"),
                            ({"review_points": ["R2"]}, "`director.review_points` (R2) does not name"),
                            (None, "no `director` block at the integration tip")):
            with self.subTest(key=key):
                if change is None:
                    self.plane(lambda c: c.pop("director"))
                else:
                    self.block(**change)
                code, _, _, err = self.ccp("tasks", "claim", "0002")
                self.assertEqual(code, 3, err)
                self.assertIn(key, err)
                self.assertIn("no longer", err)
                self.assertFalse((self.q / "tasks/0002-second.json").exists())
                self.plane(lambda c: c.__setitem__("director", {**BLOCK}))
        # a working copy that widens the grant, not pushed, changes nothing
        self.block(sign_off=[])
        self.edit_plane(lambda c: c.__setitem__("director", {**BLOCK}))
        self.assertEqual(self.ccp("tasks", "claim", "0002")[0], 3)
        # an operator's own sign-off is unaffected by any grant
        self.assertEqual(self.sign(by="op", words="the operator signs it")[0], 0)
        self.assertEqual(self.ccp("tasks", "claim", "0002")[0], 0)

    def test_a_narrowed_grant_stops_close(self):
        self.task(sign_off="brief", review_point="R1", paths=["feature.txt"])
        self.assertEqual(self.sign()[0], 0)
        self.to_pr()
        self.block(sign_off=["build"])
        code, _, _, err = self.close()
        self.assertEqual(code, 1, err)
        self.assertIn("`director.sign_off` does not list brief", err)
        self.assert_pr_not_merged()
        self.block(sign_off=["brief"])  # restored: the PR head is behind the tip only by plane.json, as the grant
        code, _, out, err = self.close()
        self.assertEqual(code, 0, out + err)

    def test_a_merged_pr_s_reconcile_is_not_held_by_a_grant_narrowed_since(self):
        self.task(sign_off="brief", review_point="R1", paths=["feature.txt"])
        self.assertEqual(self.sign()[0], 0)
        head = self.to_pr()
        time.sleep(1.2)  # the approval is recorded before the merge, to the second
        code, _, out, err = self.ccp("pr", "merge", self.PR, "--head", head, "--task", "0002-second")
        self.assertEqual(code, 0, out + err)
        self.block(sign_off=[])
        code, _, out, err = self.close()
        self.assertEqual(code, 0, out + err)  # the merge stands: nothing is left to refuse

    def test_close_rechecks_the_spec_rule_against_the_diff_and_the_verdict(self):
        self.task(sign_off="brief", review_point="R1", paths=["feature.txt"])
        p = self.main / TASK_FILE
        self.assertEqual(self.sign()[0], 0)  # at brief: the paths name no SPEC file, so none is changing
        head = self.to_pr({SPEC: "# Model\nchanged\n"})
        code, _, _, err = self.close()
        self.assertEqual(code, 1, err)
        self.assertIn("diff docs/spec/01-model.md", err)
        self.assertIn("cite no decision of an ADR the operator", err)
        self.assert_pr_not_merged()
        # the verdict's spec_beyond_intent: a PR whose diff is no SPEC file
        self.commit_in_runner({"feature.txt": "x\n"})
        self.verdict(head, ["docs/spec/01-model.md §3.5: beyond the brief"])
        code, _, _, err = self.close()
        self.assertEqual(code, 1, err)
        self.assertIn("no build sign-off", err)  # build is due, whoever signs it
        self.assertIn("spec_beyond_intent", self.gaps(self.commit_in_runner({"feature.txt": "y\n"}))[0])
        # an operator ADR cited holds both
        p.write_text(p.read_text().replace('depends_on:', 'adr_refs: ["0001 D1"]\ndepends_on:', 1))
        self.push("0002 cites ADR 1", TASK_FILE)
        self.assertEqual(self.gaps(self.commit_in_runner({SPEC: "z\n"})), [])  # the diff and the verdict both name it


# ----------------------------------------------------------------------------- what judges a task

class WhatJudgesATask(Base):
    """§3.5, §3.7, ADR-0047 L2: close refuses a task PR that changes what judges it."""

    def setUp(self):
        super().setUp()
        self.task(sign_off="brief", review_point="R1", paths=["feature.txt"])

    def plane_text(self, edit) -> str:
        cfg = json.loads((self.main / config.CONFIG_REL).read_text())
        edit(cfg)
        return json.dumps(cfg)

    def sign_as(self, by: str) -> None:
        self.assertEqual(self.sign(by=by, words=f"{by} signs it")[0], 0)

    def test_a_pr_changing_the_block_spec_paths_or_adr_dir_needs_an_operator_brief(self):
        edits = {
            "director": lambda c: c["director"].update(gates=True),
            "spec_paths": lambda c: c.update(spec_paths=["docs/spec/", "other/"]),
            "adr.dir": lambda c: c.update(adr={"dir": "docs/decisions"}),
        }
        self.sign_as("director")
        for key, edit in edits.items():
            with self.subTest(key=key):
                head = self.commit_in_runner({config.CONFIG_REL: self.plane_text(edit)})
                got = self.gaps(head)
                self.assertEqual(len(got), 1, got)
                self.assertIn(f"`{key}`", got[0])
                self.assertIn("no `brief` sign-off the operator gave", got[0])
        # all three at once name all three
        all_three = self.commit_in_runner({config.CONFIG_REL: self.plane_text(lambda c: [e(c) for e in edits.values()])})
        self.assertIn("`director`, `spec_paths`, `adr.dir`", self.gaps(all_three)[0])
        # the operator's own brief sign-off lets them through
        self.sign_as("op")
        for key, edit in edits.items():
            with self.subTest(key=key, signed="operator"):
                self.assertEqual(self.gaps(self.commit_in_runner({config.CONFIG_REL: self.plane_text(edit)})), [])
        # a plane.json change that is none of the three is nothing to it
        self.sign_as("director")
        self.assertEqual(self.gaps(self.commit_in_runner({config.CONFIG_REL: self.plane_text(
            lambda c: c.update(suite={"lanes": {"gate": ["true"], "x": ["true"]}}))})), [])

    def test_the_block_edit_closes_only_under_an_operator_brief(self):
        self.sign_as("director")
        head = self.to_pr({config.CONFIG_REL: self.plane_text(lambda c: c["director"].update(gates=True))})
        code, _, _, err = self.close()
        self.assertEqual(code, 1, err)
        self.assertIn("the PR changes `director`", err)
        self.assert_pr_not_merged()
        self.sign_as("op")
        code, _, out, err = self.close()
        self.assertEqual(code, 0, out + err)
        self.assertTrue(json.loads(git(self.main, "show", "origin/main:" + config.CONFIG_REL))["director"]["gates"])
        self.assertEqual(self.pr_record()["state"], "merged")
        self.assertTrue(head)

    def test_a_pr_changing_an_existing_adr_s_judging_keys_is_refused(self):
        self.write("docs/adr/0003-third.md", adr_text(3, extra="review_points: [R1]\n"))
        self.push("ADR 3", "docs/adr/0003-third.md")
        files = {
            "docs/adr/0001-operator-decision.md": adr_text(1, status="retired", deciders="director (delegated)"),
            "docs/adr/0002-delegated-decision.md": adr_text(2, deciders="director (delegated)",
                                                            extra="amends: [ADR-0001]\nsupersedes: [ADR-0004]\n"),
            "docs/adr/0003-third.md": adr_text(3, extra="review_points: [R1, R2]\n"),
        }
        self.sign_as("op")  # even the operator's brief covers no ADR frontmatter change
        got = self.gaps(self.commit_in_runner(files))
        self.assertEqual(len(got), 5, got)
        for named in ("ADR 1 status", "ADR 1 deciders", "ADR 2 amends", "ADR 2 supersedes", "ADR 3 review_points"):
            self.assertTrue(any(f"changes {named}:" in g for g in got), (named, got))
        self.assertTrue(all("only on the lead's record path" in g for g in got))
        # a decision recorded built is not a change; the body is none either
        self.assertEqual(self.gaps(self.commit_in_runner({
            "docs/adr/0001-operator-decision.md": adr_text(1, state="built") + "\nMore words.\n"})), [])

    def test_an_added_adr_must_be_proposed(self):
        self.sign_as("op")
        for status in ("accepted", "retired"):
            got = self.gaps(self.commit_in_runner({"docs/adr/0005-new.md": adr_text(5, status=status)}))
            self.assertEqual(len(got), 1, got)
            self.assertIn(f"ADR 5 added as {status}", got[0])
        self.assertEqual(self.gaps(self.commit_in_runner({"docs/adr/0005-new.md": adr_text(5, status="proposed")})), [])

    def test_retiring_or_superseding_an_operator_accepted_adr_is_refused_and_built_is_not(self):
        self.sign_as("op")
        one, two = "docs/adr/0001-operator-decision.md", "docs/adr/0002-delegated-decision.md"
        got = self.gaps(self.commit_in_runner({one: adr_text(1, state="retired by ADR-0009 D1")}))
        self.assertEqual(len(got), 1, got)
        self.assertIn("ADR 1 decisions retired D1", got[0])
        got = self.gaps(self.commit_in_runner({one: adr_text(1, extra="superseded_by: [ADR-0009]\n")}))
        self.assertEqual(len(got), 1, got)
        self.assertIn("ADR 1 superseded_by", got[0])
        # a delegated ADR's own retire and superseded_by are free, and built is free everywhere
        self.assertEqual(self.gaps(self.commit_in_runner({
            two: adr_text(2, deciders="director (delegated)", state="retired", extra="superseded_by: [ADR-0009]\n")})), [])
        self.assertEqual(self.gaps(self.commit_in_runner({one: adr_text(1, state="built")})), [])

    def test_a_spec_diff_on_delegated_authority_alone_is_refused(self):
        spec = {SPEC: "# Model\nchanged\n"}
        p = self.main / TASK_FILE
        def rewrite(old: str, new: str, msg: str) -> None:
            p.write_text(p.read_text().replace(old, new, 1))
            self.push(msg, TASK_FILE)
        # a task resting on §31.1's other approvals cites no ADR and carries no delegated sign-off: unaffected
        rewrite("sign_off: brief\n", "", "0002 rests on a ruling")
        self.assertEqual(self.gaps(self.commit_in_runner(spec)), [])
        # `adr_refs` citing only ADRs accepted by delegation, and no sign-off at all
        rewrite("depends_on:", 'adr_refs: ["0002 D1"]\ndepends_on:', "0002 rests on a delegated ADR")
        got = self.gaps(self.commit_in_runner(spec))
        self.assertEqual(len(got), 1, got)
        self.assertIn("diff touches a SPEC file (`spec_paths`) on delegated", got[0])
        self.assertEqual(self.gaps(self.commit_in_runner({"feature.txt": "x\n"})), [])  # no SPEC file in the diff
        # an operator-accepted ADR cited too holds
        rewrite('adr_refs: ["0002 D1"]', 'adr_refs: ["0002 D1", "0001 D1"]', "0002 cites an operator ADR too")
        self.assertEqual(self.gaps(self.commit_in_runner(spec)), [])
        # a delegated sign-off, no ADR cited: the diff names a SPEC file the paths did not
        rewrite('adr_refs: ["0002 D1", "0001 D1"]', "sign_off: brief", "0002 rests on a delegated sign-off")
        self.sign_as("director")
        got = self.gaps(self.commit_in_runner(spec))
        self.assertTrue(any("on delegated authority" in g for g in got), got)
        self.assertTrue(any("diff docs/spec/01-model.md" in g for g in got), got)  # the grant check names it too
        # a sign-off the operator gave holds
        self.sign_as("op")
        self.assertEqual(self.gaps(self.commit_in_runner(spec)), [])

    def test_without_a_director_close_is_unchanged(self):
        self.plane(lambda c: c.pop("director"))
        self.sign_as("op")
        files = {config.CONFIG_REL: self.plane_text(lambda c: c.update(spec_paths=["docs/spec/", "other/"])),
                 "docs/adr/0001-operator-decision.md": adr_text(1, status="retired"),
                 "docs/adr/0005-new.md": adr_text(5), SPEC: "# Model\nchanged\n"}
        self.assertEqual(self.gaps(self.commit_in_runner(files)), [])
        head = self.to_pr(files)
        code, _, out, err = self.close()
        self.assertEqual(code, 0, out + err)
        self.assertTrue(head)
        # no tip to read, and no director here: nothing to judge
        git(self.runner, "remote", "set-url", "origin", str(Path(self._tmp.name) / "gone.git"))
        self.assertEqual(self.gaps(head), [])


# ----------------------------------------------------------------------------- revoke

class Revoke(Base):
    """§3.5, ADR-0047 D5: the operator's reversal of a delegated sign-off."""

    def setUp(self):
        super().setUp()
        self.task(sign_off="brief", review_point="R1", paths=["feature.txt"])

    def revoke(self, *extra: str, by: str = "operator", stage: str | None = "brief"):
        return self.lead("tasks", "sign-off", "0002", "--revoke", *(["--stage", stage] if stage else []),
                         "--by", by, "--words", "the operator reverses it", *extra)

    def test_a_revoked_sign_off_no_longer_holds(self):
        self.assertEqual(self.sign()[0], 0)
        code, body, out, err = self.revoke()
        self.assertEqual(code, 0, out + err)
        ev = self.recorded("revoked")[-1]
        self.assertEqual(ev["payload"], {"stage": "brief", "by": "operator", "words": "the operator reverses it"})
        self.assertEqual(ev["actor"], lib.LEAD)
        self.assertEqual(body["revoked"]["stage"], "brief")
        self.assertEqual(lib.validate_event(ev), [])
        self.assertEqual(queue.sign_offs(self.q, "0002-second"), {})
        self.assertIn("brief", queue.sign_offs_revoked(self.q, "0002-second"))
        code, _, _, err = self.ccp("tasks", "claim", "0002")
        self.assertEqual(code, 3)
        self.assertIn("operator revoked it", err)
        # signed again, it holds
        self.assertEqual(self.sign()[0], 0)
        self.assertEqual(queue.sign_offs_revoked(self.q, "0002-second"), {})
        self.assertIn("brief", queue.sign_offs(self.q, "0002-second"))
        # before the merge, a claimed task stays claimed and its close refuses
        self.assertEqual(self.ccp("tasks", "claim", "0002")[0], 0)
        self.to_pr_claimed()
        self.assertEqual(self.revoke()[0], 0)
        code, _, _, err = self.close()
        self.assertEqual(code, 1, err)
        self.assertIn("no brief sign-off", err)
        self.assert_pr_not_merged()

    def to_pr_claimed(self) -> None:
        wt = self.main / config.WORKTREES_DIR / "impl-0002"
        (wt / "feature.txt").write_text("built\n")
        git(wt, "add", "feature.txt")
        git(wt, "commit", "-q", "-m", "Task 0002: build it")
        git(wt, "push", "-q", "-u", "origin", "task/0002-second")
        self.open_pr()
        head = git(wt, "rev-parse", "HEAD")
        self.ccp("prompt", "verify", "0002", "--pr", self.PR, "--head", head)
        self.verdict(head)

    def test_revoking_a_stage_with_no_delegated_sign_off_is_refused(self):
        self.assertEqual(self.revoke()[0], 2)  # none on record
        self.assertEqual(self.sign(by="op", words="the operator signs it")[0], 0)
        code, _, _, err = self.revoke()
        self.assertEqual(code, 2)
        self.assertIn("no delegated brief sign-off on record", err)
        self.assertEqual(self.sign()[0], 0)
        for kw, want in ((dict(by="director"), "--by operator"), (dict(by="op"), "--by operator"),
                         (dict(stage=None), "--stage"), (dict(stage="build"), "no delegated build sign-off")):
            with self.subTest(**kw):
                code, _, _, err = self.revoke(**kw)
                self.assertEqual(code, 2, err)
                self.assertIn(want, err)
        for extra in (("--head", "abcdef1"), ("--at", "2026-12-01")):
            self.assertEqual(self.revoke(*extra)[0], 2)
        self.assertEqual(self.recorded("revoked"), [])
        self.assertEqual(self.revoke(by="Operator")[0], 0)
        self.assertEqual(self.revoke()[0], 2)  # already revoked: none holds
        # the lead's alone, like any form of sign-off
        with mock.patch.dict(os.environ, {"ACTOR": lib.RUNNER}):
            self.assertEqual(self.ccp("tasks", "sign-off", "0002", "--revoke", "--stage", "brief", "--by", "operator",
                                      "--words", "x")[0], 2)
        self.assertEqual(len(self.recorded("revoked")), 1)
        # --follow-up belongs to a revocation
        self.assertEqual(self.sign()[0], 0)
        self.assertEqual(self.sign("--follow-up", "0003")[0], 2)

    def test_after_the_merge_a_pending_follow_up_is_required(self):
        self.assertEqual(self.sign()[0], 0)
        self.to_pr()
        code, _, out, err = self.close()
        self.assertEqual(code, 0, out + err)
        self.assertIn("status: done", git(self.main, "show", f"origin/main:{TASK_FILE}"))
        # nothing reverts on its own: the revocation names a follow-up
        code, _, _, err = self.revoke()
        self.assertEqual(code, 2)
        self.assertIn("is done", err)
        self.assertIn("--follow-up", err)
        for given in ("0001-first", "0009-absent", "0003-later"):  # done, none, and one not yet at the tip
            with self.subTest(follow_up=given):
                code, _, _, err = self.revoke("--follow-up", given)
                self.assertEqual(code, 2, err)
                self.assertIn("names no pending task in the task log", err)
        self.assertEqual(self.recorded("revoked"), [])
        self.pending("0003-later")
        git(self.main, "fetch", "-q", "origin")
        code, body, out, err = self.revoke("--follow-up", "0003")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.recorded("revoked")[-1]["payload"]["follow_up"], "0003-later")
        self.assertEqual(body["revoked"]["follow_up"], "0003-later")
        self.assertEqual(queue.sign_offs(self.q, "0002-second"), {})


if __name__ == "__main__":
    unittest.main()
