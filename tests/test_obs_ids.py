"""The ids the observability scripts check (SPEC §7, §17, §19): an architect pass's id (`architecture_review.RID_RE`)
takes its shape from ccp/refs.py; a spec question's is held by the question contract (`validate_question`) and
read by ccp/refs.py's shape."""
from __future__ import annotations

import re
import secrets
import sys
import unittest
from datetime import datetime, timezone

from ccp import architect, refs
from ccp import architecture_review as ar
from tests.helpers import PLANE_ROOT

sys.path.insert(0, str(PLANE_ROOT / "scripts" / "observability"))

import spec_maintainer as sm  # noqa: E402


class PassId(unittest.TestCase):
    def test_a_fresh_pass_or_shape_id_matches(self):
        for mode in ("pass", "shape"):
            with self.subTest(mode=mode):
                self.assertRegex(architect._new_rid(mode), ar.RID_RE)  # noqa: SLF001

    def test_a_three_hex_digit_suffix_does_not(self):
        self.assertNotRegex(architect._new_rid("pass")[:-1], ar.RID_RE)  # noqa: SLF001


class QuestionId(unittest.TestCase):
    @staticmethod
    def fresh() -> str:
        """A question id made as spec_maintainer's `raise` makes one."""
        return f"sm-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(2)}"

    @staticmethod
    def refused(qid: str) -> list[str]:
        """The fields `validate_question` refuses on a question `raise` would build with id `qid`."""
        q = {"task_id": "0001-a", "project_id": "demo", "question_id": qid, "class": "spec", "route": "spec_maintainer",
             "text": "Which?", "blocks": ["0001-a"], "raised_by": sm.RUNNER, "status": "open", "dispatch": "pending",
             "asked_at": "2026-12-10T11:00:00Z"}
        return [e.split(":")[0] for e in sm.validate_question(q)]

    def test_a_fresh_question_id_matches(self):
        self.assertEqual(self.refused(self.fresh()), [])
        self.assertRegex(self.fresh(), re.compile(rf"^{refs.QUESTION_ID}$"))

    def test_a_three_hex_digit_suffix_does_not(self):
        self.assertEqual(self.refused(self.fresh()[:-1]), ["question.question_id"])
        self.assertNotRegex(self.fresh()[:-1], re.compile(rf"^{refs.QUESTION_ID}$"))


if __name__ == "__main__":
    unittest.main()
