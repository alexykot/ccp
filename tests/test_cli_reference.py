"""The parser, `ccp.cli.build_parser()`, is the one source of the command surface; this is the one test that holds
the hand-written call syntax in `docs/cli/*.md` to it: every command and long flag the parser defines is written
down, and every `ccp` command and flag the docs name is one the parser defines. No module docstring holds call
syntax of its own: the docs are the one place it is written."""
from __future__ import annotations

import argparse
import ast
import re
import tempfile
import unittest
from dataclasses import dataclass, field
from pathlib import Path

from ccp import cli, lib
from tests.helpers import PLANE_ROOT

DOCS = PLANE_ROOT / "docs" / "cli"
USAGE_LINE = re.compile(r"^\s*ccp [a-z]")
# A backticked `ccp` span holding call syntax: a `<placeholder>`, a `[flag]`, a `|` alternation or an upper-case
# metavariable. A bare command name is not call syntax.
CALL_SYNTAX = re.compile(r"^\s*`ccp [^`]*(?:[<\[|]|\b[A-Z][A-Z_]+\b)")
# A command that parses its own words past the parser's first (`ccp.cli.main` hands it the rest): its name is
# held, its own subcommands and flags are `ccp otel -h`'s.
DELEGATED = ("otel",)

SPAN = re.compile(r"`([^`]+)`")
FLAG = re.compile(r"(?<![\w-])--[a-z][a-z0-9-]*")
WORDS = re.compile(r"(?<![\w./<-])ccp((?: +[a-z][a-z0-9-]*(?:\|[a-z][a-z0-9-]*)*)+)")


@dataclass
class Node:
    """One parser: its long flags, its subcommands and, for a command that takes its subcommand as a first
    `action` word, those words."""
    flags: set[str] = field(default_factory=set)
    subs: dict[str, "Node"] = field(default_factory=dict)
    actions: tuple[str, ...] = ()
    default_action: str | None = None


def node_of(parser: argparse.ArgumentParser) -> Node:
    node = Node()
    for a in parser._actions:  # noqa: SLF001  (argparse keeps no public list of a parser's arguments)
        if isinstance(a, argparse._SubParsersAction):  # noqa: SLF001
            node.subs = {name: node_of(p) for name, p in a.choices.items()}
        elif a.option_strings:
            if a.help != argparse.SUPPRESS:
                node.flags |= {o for o in a.option_strings if o.startswith("--") and o != "--help"}
        elif a.dest == "action" and a.choices:
            node.actions, node.default_action = tuple(a.choices), a.default
    return node


def units(text: str) -> list[list[str]]:
    """The doc's code, grouped as it is read together: a table row, a line of a fenced block, or a paragraph."""
    out: list[list[str]] = []
    block: list[str] = []
    fenced = False
    for line in [*text.splitlines(), ""]:
        if line.startswith("```"):
            fenced = not fenced
        elif fenced:
            out.append([line])
        elif line.startswith("|"):
            out.append(SPAN.findall(line.replace("\\|", "|")))
        elif line.strip():
            block += SPAN.findall(line)
        elif block:
            out.append(block)
            block = []
    return [u for u in out if u]


def paths_in(root: Node, code: str, problems: list[str]) -> list[tuple[str, ...]]:
    """The commands (as words, an action included) the `ccp ...` in `code` names; a word the parser does not
    define goes to `problems`."""
    found: list[tuple[str, ...]] = []
    for m in WORDS.finditer(code):
        paths: list[tuple[str, ...]] = [()]
        for alts in (w.split("|") for w in m.group(1).split()):
            nxt: list[tuple[str, ...]] = []
            for path in paths:
                node = at(root, path)
                if node.subs:
                    wanted = node.subs
                elif node.actions and path[-1:] and path[-1] not in node.actions:
                    wanted = {a: None for a in node.actions}
                else:
                    nxt.append(path)  # a leaf: what follows is an argument
                    continue
                for alt in alts:
                    if alt in wanted:
                        nxt.append((*path, alt))
                    elif node.subs or not node.default_action:
                        problems.append(f"`ccp {' '.join((*path, alt))}`: the parser has no such command")
            paths = nxt
        found += paths
    return found


def at(root: Node, path: tuple[str, ...]) -> Node:
    node = root
    for word in path:
        if word not in node.subs:
            break  # an action word: the same parser
        node = node.subs[word]
    return node


def leaves(root: Node, path: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], Node]]:
    if not root.subs:
        return [(path, root)]
    return [leaf for name, sub in root.subs.items() for leaf in leaves(sub, (*path, name))]


def delegates(paths: list[tuple[str, ...]]) -> bool:
    """Whether one of `paths` is a delegated command, whose own flags are its own."""
    return any(not p[:1] or p[0] in DELEGATED for p in paths)


def problems_of(docs: Path, parser: argparse.ArgumentParser | None = None) -> list[str]:
    """What `docs` (a directory of `*.md` parts) and `parser` (else `ccp`'s) disagree on."""
    root = node_of(cli.build_parser() if parser is None else parser)
    problems: list[str] = []
    named: set[tuple[str, ...]] = set()
    credited: dict[tuple[str, ...], set[str]] = {}
    every_flag: set[str] = set()
    for f in sorted(docs.glob("*.md")):
        for unit in units(f.read_text()):
            spans = [(FLAG.findall(code), paths_in(root, code, problems)) for code in unit]
            flags = {fl for fls, _ in spans for fl in fls}
            every_flag |= flags
            here = [p for _, ps in spans for p in ps]
            named |= set(here)
            nodes = [at(root, p) for p in here] if not delegates(here) else []
            allowed = root.flags | {"--help"}
            for fls, ps in spans:
                if not ps:  # a span that names no command is read against its unit's, unless one of them is delegated
                    if delegates(here):
                        continue
                    for p in here:
                        credited.setdefault(strip_action(root, p), set()).update(fls)
                    for fl in sorted(set(fls) - allowed - {fl for n in nodes for fl in n.flags}) if nodes else []:
                        problems.append(f"{f.name}: `{fl}` is no flag of {' / '.join('`ccp ' + ' '.join(p) + '`' for p in here)}")
                    continue
                if delegates(ps):
                    continue
                for p in ps:  # a span that names commands holds its flags to each of them, and credits only them
                    credited.setdefault(strip_action(root, p), set()).update(fls)
                    for fl in sorted(set(fls) - allowed - at(root, p).flags):
                        problems.append(f"{f.name}: `{fl}` is no flag of `ccp {' '.join(p)}`")
    for path, node in leaves(root):
        shown = " ".join(path)
        if not node.actions:
            if path not in named:
                problems.append(f"docs/cli names no `ccp {shown}`")
        else:
            for a in node.actions:
                if (*path, a) not in named and not (a == node.default_action and path in named):
                    problems.append(f"docs/cli names no `ccp {shown} {a}`")
        if path[0] not in DELEGATED:
            for fl in sorted(node.flags - credited.get(path, set())):
                problems.append(f"docs/cli gives `ccp {shown}` no `{fl}`")
    for fl in sorted(root.flags - every_flag):
        problems.append(f"docs/cli names no global `{fl}`")
    return problems


def strip_action(root: Node, path: tuple[str, ...]) -> tuple[str, ...]:
    node = at(root, path)
    return path[:-1] if node.actions and path[-1:] and path[-1] in node.actions else path


# A lead-only form's command, as `lib.LEAD_ONLY` writes it: the program, a word, and a word or an alternation of them.
LEAD_FORM = re.compile(r"^((?:ccp|team\.sh) [a-z][a-z-]*) ([a-z][a-z-]*(?:\|[a-z][a-z-]*)*)")


def lead_only_rows(docs: Path) -> set[str]:
    """E27: the commands the docs' table rows give the lead alone: each row whose Who cell holds `ACTOR=<lead>`, the
    commands its first cell's spans name, an alternation expanded."""
    found: set[str] = set()
    for path in sorted(docs.glob("*.md")):
        for line in path.read_text().splitlines():
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]] if line.startswith("|") else []
            if len(cells) < 2 or f"ACTOR={lib.LEAD}" not in cells[1]:
                continue
            for span in SPAN.findall(cells[0].replace("\\|", "|")):
                if m := LEAD_FORM.match(span):
                    found |= {f"{m.group(1)} {w}" for w in m.group(2).split("|")}
    return found


def module_docstrings() -> list[tuple[Path, str]]:
    """Each ccp module's docstring, as written."""
    paths = sorted([*(PLANE_ROOT / "ccp").glob("*.py"), *(PLANE_ROOT / "ccp" / "doclang").glob("*.py")])
    return [(p, ast.get_docstring(ast.parse(p.read_text()), clean=False) or "") for p in paths]


class CliReference(unittest.TestCase):
    def test_the_docs_hold_the_parsers_commands_and_flags_and_no_others(self):
        self.assertEqual(problems_of(DOCS), [])

    def test_the_who_column_names_exactly_the_lead_only_forms(self):
        self.assertEqual(lead_only_rows(DOCS), set(lib.LEAD_ONLY_COMMANDS))

    def test_no_module_docstring_carries_a_usage_line(self):
        found = []
        for path, doc in module_docstrings():
            found += [f"{path.relative_to(PLANE_ROOT)}: {l.strip()}" for l in doc.splitlines() if USAGE_LINE.match(l)]
        self.assertEqual(found, [])

    def test_no_module_docstring_opens_with_call_syntax(self):
        found = [f"{path.relative_to(PLANE_ROOT)}: {doc.splitlines()[0]}" for path, doc in module_docstrings()
                 if doc.splitlines() and CALL_SYNTAX.match(doc.splitlines()[0])]
        self.assertEqual(found, [])


def small_parser() -> argparse.ArgumentParser:
    """A parser of a few commands, a delegated one and a global flag, for the checker's own tests."""
    p = argparse.ArgumentParser(prog="ccp")
    p.add_argument("--root")
    sub = p.add_subparsers(dest="cmd")
    tasks = sub.add_parser("tasks").add_subparsers(dest="sub")
    nxt = tasks.add_parser("next")
    nxt.add_argument("--json", action="store_true")
    nxt.add_argument("--allow-overdue")
    tasks.add_parser("index").add_argument("--stdout", action="store_true")
    for name in ("wait", "resume"):
        t = tasks.add_parser(name)
        t.add_argument("id")
        t.add_argument("--detail")
    tasks.add_parser("sync").add_argument("--dry-run", action="store_true")
    adr = sub.add_parser("adr").add_subparsers(dest="sub")
    adr.add_parser("index").add_argument("--stdout", action="store_true")
    lst = adr.add_parser("list")
    lst.add_argument("--json", action="store_true")
    lst.add_argument("--dir")
    sub.add_parser("otel").add_argument("rest", nargs="*")
    sub.add_parser("where")
    return p


HEAD = "| Command | Who | SPEC |\n|---|---|---|\n"
SMALL_DOCS = {
    "01-model.md": HEAD + "| `ccp adr index [--stdout]` | any seat | §1 |\n"
                          "| `ccp adr list [--json] [--dir DIR]` | any seat | §1 |\n"
                          "| `ccp where` | any seat | §1 |\n\nGlobal: `--root DIR`.\n",
    "02-delivery.md": HEAD + "| `ccp tasks next [--json] [--allow-overdue REASON]` | runner | §2 |\n"
                             "| `ccp tasks index [--stdout]` | lead | §2 |\n"
                             "| `ccp tasks wait <id> [--detail …]` / `ccp tasks resume <id> [--detail …]` | runner | §2 |\n"
                             "| `ccp tasks sync [--dry-run]` | lead | §2 |\n"
                             "| `ccp otel serve [--port N]` | operator | §2 |\n",
}


class Checker(unittest.TestCase):
    """The checker on a docs directory and parser of its own, so rewording a real row breaks none of these."""

    def docs_with(self, old: str, new: str) -> Path:
        """The small docs, in a temporary directory, with `old` (which they hold) replaced by `new`."""
        self.assertTrue(any(old in text for text in SMALL_DOCS.values()), old)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        for name, text in SMALL_DOCS.items():
            (d / name).write_text(text.replace(old, new), encoding="utf-8")
        return d

    def problems(self, old: str, new: str) -> list[str]:
        return problems_of(self.docs_with(old, new), small_parser())

    def test_the_small_docs_hold_the_small_parser(self):
        self.assertEqual(self.problems("", ""), [])

    def test_a_flag_the_docs_leave_out_is_found(self):
        self.assertEqual(self.problems(" [--allow-overdue REASON]", ""),
                         ["docs/cli gives `ccp tasks next` no `--allow-overdue`"])

    def test_a_flag_the_parser_does_not_define_is_found(self):
        self.assertEqual(self.problems("`ccp tasks index [--stdout]` | lead", "`ccp tasks index [--stdout] [--no-such-flag]` | lead"),
                         ["02-delivery.md: `--no-such-flag` is no flag of `ccp tasks index`"])

    def test_a_joined_row_giving_an_action_its_siblings_flags_is_found(self):
        found = self.problems("`ccp adr index [--stdout]` | any seat | §1 |\n| `ccp adr list [--json] [--dir DIR]` | any seat |",
                              "`ccp adr index\\|list [--stdout] [--json] [--dir DIR]` | any seat |")
        self.assertEqual(sorted(found), [
            "01-model.md: `--dir` is no flag of `ccp adr index`",
            "01-model.md: `--json` is no flag of `ccp adr index`",
            "01-model.md: `--stdout` is no flag of `ccp adr list`",
        ])

    def test_a_flag_left_out_of_one_span_is_not_credited_from_its_siblings(self):
        self.assertEqual(self.problems("`ccp tasks resume <id> [--detail …]`", "`ccp tasks resume <id>`"),
                         ["docs/cli gives `ccp tasks resume` no `--detail`"])

    def test_a_row_with_a_delegated_span_is_still_checked_in_its_other_spans(self):
        self.assertEqual(self.problems("`ccp tasks index [--stdout]` | lead",
                                       "`ccp otel serve [--port N]` / `ccp tasks index [--stdout] [--no-such-flag]` | lead"),
                         ["02-delivery.md: `--no-such-flag` is no flag of `ccp tasks index`"])

    def test_a_command_the_parser_does_not_define_is_found(self):
        self.assertEqual(self.problems("`ccp tasks sync [--dry-run]` | lead |", "`ccp tasks sync [--dry-run]` | lead |\n| `ccp tasks no-such [--json]` | lead |"),
                         ["`ccp tasks no-such`: the parser has no such command"])

    def test_a_command_the_docs_leave_out_is_found(self):
        self.assertIn("docs/cli names no `ccp where`", self.problems("`ccp where`", "`ccp were`"))


if __name__ == "__main__":
    unittest.main()
