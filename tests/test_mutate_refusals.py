"""`ccp mutate`'s refusals (SPEC §20.6) on plain values: the arguments, the mutants and the worktree, each refused
(exit 2) before any test runs, read from plain bytes and a temp directory of plain files."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from ccp import mutate, wt
from ccp.queue import QueueError

CALC = "def add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n"
TASK = "0002-second"


class PlainFiles(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="ccp-mutate-refusals-")).resolve()
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "calc.py").write_text(CALC)

    def refused(self, fn, *a) -> str:
        with self.assertRaises(QueueError) as cm:
            fn(*a)
        self.assertEqual(cm.exception.code, 2)
        return str(cm.exception)

    def mfile(self, old: str, new: str, name: str = "m.txt") -> str:
        (self.root / name).write_text(f"calc.py\n=== old\n{old}=== new\n{new}")
        return name


class Arguments(PlainFiles):
    def test_no_test_a_blank_test_or_no_mutant_is_refused(self):
        for tests in ([], [" "], ["test_calc", ""]):
            self.assertIn("--test", self.refused(mutate._usage, tests, ["calc.py:a=>b"], [], []))
        self.assertIn("--mutant", self.refused(mutate._usage, ["test_calc"], [], [], []))
        mutate._usage(["test_calc", "test_other"], [], ["calc.py"], [])  # a revert alone is a mutant


class TextMutants(PlainFiles):
    def test_a_substitution_whose_new_text_is_its_old_text_changes_nothing(self):
        msg = self.refused(mutate.parse, self.root, "calc.py:a + b=>a + b", self.root)
        self.assertIn("changes nothing", msg)
        # unchecked counts (a --together part) are refused the same way, at the first such part
        self.assertIn("changes nothing", self.refused(mutate.parse, self.root, "calc.py:sub=>sub", self.root, False))

    def test_a_mutant_file_whose_new_text_is_its_old_text_changes_nothing(self):
        name = self.mfile("    return a + b\n", "    return a + b\n")
        self.assertIn("changes nothing", self.refused(mutate.parse_file, self.root, name, self.root))
        differs = mutate.parse_file(self.root, self.mfile("    return a + b\n", "    return a + b \n"), self.root)
        self.assertEqual(differs["kind"], "text")  # one byte apart is a mutant

    def test_old_text_absent_or_ambiguous(self):
        self.assertIn("0 times", self.refused(mutate.parse, self.root, "calc.py:a / b=>a - b", self.root))
        self.assertIn("2 times", self.refused(mutate.parse, self.root, "calc.py:def =>fed ", self.root))
        self.assertIn("2 times", self.refused(mutate._once, "m", "calc.py", CALC.encode(), b"return", False))
        mutate._once("m", "calc.py", CALC.encode(), b"a + b", False)  # once: no refusal

    def test_an_ambiguous_old_text_names_the_lines_it_is_on(self):
        self.assertIn("2 times, at lines 2 and 6;", self.refused(mutate._once, "m", "calc.py", CALC.encode(),
                                                                  b"return", False))
        three = (CALC + "\n\ndef mul(a, b):\n    return a * b\n").encode()
        self.assertIn("3 times, at lines 2, 6 and 10;", self.refused(mutate._once, "m", "calc.py", three, b"return",
                                                                      False))
        self.assertIn("2 times, at lines 1 and 5;", self.refused(mutate.parse, self.root, "calc.py:def =>fed ",
                                                                 self.root))
        # the lines of the text as checked: what the earlier parts leave
        msg = self.refused(mutate.together, [mutate.parse(self.root, s, self.root, False) for s in
                                             ("calc.py:def add(a, b):\n=>", "calc.py:return=>yield")],
                           {"calc.py": CALC.encode()})
        self.assertIn("leave it 2 times, at lines 1 and 5;", msg)
        self.assertNotIn("at line", self.refused(mutate._once, "m", "calc.py", CALC.encode(), b"a / b", False))

    def test_an_old_text_found_many_times_names_ten_lines_and_counts_the_rest(self):
        text = ("x\n" * 12).encode()
        msg = self.refused(mutate._once, "m", "calc.py", text, b"x", False)
        self.assertIn("is in calc.py 12 times, at lines 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 and 2 more; a mutant names one "
                      "place", msg)
        ten = self.refused(mutate._once, "m", "calc.py", ("x\n" * 10).encode(), b"x", False)
        self.assertIn("10 times, at lines 1, 2, 3, 4, 5, 6, 7, 8, 9 and 10;", ten)  # ten or fewer read as before
        eleven = self.refused(mutate._once, "m", "calc.py", ("x\n" * 11).encode(), b"x", False)
        self.assertIn("at lines 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 and 1 more;", eleven)

    def test_a_line_anchored_mutant_takes_the_occurrence_on_its_line(self):
        for line, want in ((2, CALC.replace("return a + b", "yield a + b")),
                           (6, CALC.replace("return a - b", "yield a - b"))):
            m = mutate.parse(self.root, f"calc.py:{line}:return=>yield", self.root)
            self.assertEqual((m["kind"], m["line"], m["old"]), ("text", line, b"return"))
            mutate._apply(self.root, m)
            self.assertEqual((self.root / "calc.py").read_text(), want)
            (self.root / "calc.py").write_text(CALC)
        # a plain mutant has no line and reads as before, its old text's digits and colon kept whole
        self.assertIsNone(mutate.parse(self.root, "calc.py:a + b=>a - b", self.root)["line"])
        (self.root / "calc.py").write_text("x = 'a'\n12:a + b\n")
        self.assertEqual(mutate.parse(self.root, "calc.py:2:12:a + b=>x", self.root)["old"], b"12:a + b")

    def test_a_line_anchored_mutant_with_no_occurrence_on_its_line_is_refused(self):
        msg = self.refused(mutate.parse, self.root, "calc.py:3:return=>yield", self.root)
        self.assertIn("line 3", msg)
        self.assertIn("does not start on", msg)
        # past the file's end
        self.assertIn("line 99", self.refused(mutate.parse, self.root, "calc.py:99:return=>yield", self.root))
        self.assertIn("line 0", self.refused(mutate.parse, self.root, "calc.py:0:return=>yield", self.root))
        (self.root / "calc.py").write_text("a = a\n")
        self.assertIn("starts 2 times on line 1", self.refused(mutate.parse, self.root, "calc.py:1:a=>b", self.root))
        self.assertIn("<file>:<line>:<old>=><new>", self.refused(mutate.parse, self.root, "calc.py:1:=>b", self.root))

    def test_a_line_of_more_than_nine_digits_is_refused_with_exit_2(self):
        for digits in ("1" * 10, "9" * 5000):
            with self.subTest(digits=len(digits)):
                for count in (True, False):  # a --together part is parsed without the count
                    with self.assertRaises(QueueError) as cm:
                        mutate.parse(self.root, f"calc.py:{digits}:return=>yield", self.root, count)
                    self.assertEqual(cm.exception.code, 2)
                    self.assertIn(f"does not start on line {digits} of calc.py", str(cm.exception))
        nine = "9" * 9  # nine digits is a line the file does not have, refused after the lookup as before
        self.assertIn(f"line {nine}", self.refused(mutate.parse, self.root, f"calc.py:{nine}:return=>yield", self.root))
        # leading zeros are not digits of the line: line 2 written with ten of them still names line 2
        self.assertEqual(mutate.parse(self.root, "calc.py:0000000002:return=>yield", self.root)["line"], 2)
        # a run of zeros longer than int() reads is no line digits either: parsed as line 2, or refused with exit 2
        self.assertEqual(mutate.parse(self.root, f"calc.py:{'0' * 5001}2:return=>yield", self.root)["line"], 2)
        for count in (True, False):
            with self.assertRaises(QueueError) as cm:
                mutate.parse(self.root, f"calc.py:{'0' * 5000}12345678901:return=>yield", self.root, count)
            self.assertEqual(cm.exception.code, 2)

    def test_a_line_anchored_mutant_is_one_row_of_its_own_and_works_under_together(self):
        two = mutate.parse(self.root, "calc.py:2:return=>yield", self.root)
        six = mutate.parse(self.root, "calc.py:6:return=>yield", self.root)
        plain = mutate.parse(self.root, "calc.py:a + b=>yield", self.root)
        self.assertEqual(len({two["digest"], six["digest"], plain["digest"]}), 3)
        self.assertEqual(two["digest"], mutate.parse(self.root, "calc.py:2:return=>yield", self.root)["digest"])
        # under --together the line is a line of the file as the earlier parts leave it
        parts = [mutate.parse(self.root, s, self.root, False)
                 for s in ("calc.py:def add(a, b):\n=>", "calc.py:5:return=>yield")]
        mutate.together(parts, {"calc.py": CALC.encode()})
        self.assertIn("line 6", self.refused(mutate.together, [mutate.parse(self.root, s, self.root, False) for s in (
            "calc.py:def add(a, b):\n=>", "calc.py:6:return=>yield")], {"calc.py": CALC.encode()}))
        # an earlier anchored part leaves the other occurrence where it was
        both = [mutate.parse(self.root, s, self.root, False)
                for s in ("calc.py:6:return=>yield", "calc.py:2:return=>raise")]
        mutate.together(both, {"calc.py": CALC.encode()})
        m = mutate.together(parts, {"calc.py": CALC.encode()})
        mutate._apply(self.root, m)
        self.assertEqual((self.root / "calc.py").read_text(), "    return a + b\n\n\ndef sub(a, b):\n    yield a - b\n")

    def test_an_ambiguous_old_text_refusal_names_the_line_anchored_form(self):
        msg = self.refused(mutate.parse, self.root, "calc.py:return=>yield", self.root)
        self.assertIn("a mutant names one place, or name its line, `<file>:<line>:<old>=><new>`", msg)
        self.assertNotIn("name its line", self.refused(mutate.parse, self.root, "calc.py:a / b=>x", self.root))

    def test_a_mutant_that_is_no_file_or_leaves_the_worktree(self):
        for spec in ("no-such.patch", "../calc.py:a + b=>a - b", "missing.py:a=>b", "/etc/hosts:a=>b",
                     "calc.py=>x", "calc.py:=>x"):
            self.refused(mutate.parse, self.root, spec, self.root)

    def test_a_mutant_file_whose_old_text_or_target_is_not_there(self):
        for text in ("calc.py\n=== old\nreturn a / b\n=== new\nx\n", "missing.py\n=== old\na + b\n=== new\nx\n",
                     "../calc.py\n=== old\na + b\n=== new\nx\n", "/etc/hosts\n=== old\na + b\n=== new\nx\n"):
            (self.root / "m.txt").write_text(text)
            self.refused(mutate.parse_file, self.root, "m.txt", self.root)

    def test_a_mutant_file_with_a_part_missing(self):
        for text in ("calc.py\n=== old\n    return a + b\n", "calc.py\n=== new\nx\n", "\n=== old\na\n=== new\nb\n",
                     "=== old\n    return a + b\n=== new\nx\n",  # no file, the marker first
                     "calc.py\n=== new\nx\n=== old\n    return a + b\n",  # the markers swapped
                     "calc.py\n=== old\n=== new\nx\n", ""):
            (self.root / "m.txt").write_text(text)
            self.refused(mutate.parse_file, self.root, "m.txt", self.root)
        self.assertIn("not a file", self.refused(mutate.parse_file, self.root, "no-such.txt", self.root))


class Together(PlainFiles):
    def parts(self, *specs: str) -> list[dict]:
        return [mutate.parse(self.root, s, self.root, False) for s in specs]

    def test_one_part_a_patch_sharing_a_file_or_an_old_text_an_earlier_part_removed(self):
        texts = {"calc.py": CALC.encode()}
        self.assertIn("at least two", self.refused(mutate.together, self.parts("calc.py:a + b=>a - b"), texts))
        patch = {"kind": "patch", "files": ["calc.py"], "digest": "0" * 12}
        self.assertIn("only substitutions", self.refused(mutate.together, [patch, *self.parts("calc.py:sub=>add")],
                                                         texts))
        msg = self.refused(mutate.together, self.parts("calc.py:a + b=>a * b", "calc.py:a + b=>a - b"), texts)
        self.assertIn("as the earlier parts on it leave it 0 times", msg)


class Worktree(unittest.TestCase):
    def setUp(self):
        t = Path(tempfile.mkdtemp(prefix="ccp-mutate-wt-")).resolve()
        self.addCleanup(shutil.rmtree, t, True)
        self.q, self.here = t / "queue", t / "here"
        self.here.mkdir()
        self.cfg = SimpleNamespace(root=self.here)

    def record(self, kind: str, task: str = TASK) -> None:
        wt.save(self.q, {"name": f"{kind}-0002", "kind": kind, "task_id": task, "path": str(self.here)})

    def test_an_unrecorded_or_other_kind_of_worktree_is_refused(self):
        with self.assertRaises(QueueError) as cm:
            mutate._worktree(self.cfg, self.q, TASK)
        self.assertEqual(cm.exception.code, 2)
        self.record("mac")
        with self.assertRaises(QueueError) as cm:
            mutate._worktree(self.cfg, self.q, TASK)
        self.assertIn("mac", str(cm.exception))

    def test_each_seat_s_worktree_of_the_task_is_taken_and_another_task_s_is_refused(self):
        for kind in mutate.WORKTREE_KINDS:
            self.record(kind)
            self.assertEqual(mutate._worktree(self.cfg, self.q, TASK)["kind"], kind)
            wt.state_path(self.q, f"{kind}-0002").unlink()
        self.record("rev", task="0001-first")
        with self.assertRaises(QueueError) as cm:
            mutate._worktree(self.cfg, self.q, TASK)
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
