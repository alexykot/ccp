"""The architect tests' harness: a committed product, a team-lead queue and a stub claude.
A fixture module: it holds no tests."""
from __future__ import annotations

import io
import json
import os
import signal
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from ccp import architect, cli, headless
from ccp.queue import lib

from tests.git_helpers import git
from tests.helpers import Product, binding


STUB = """#!/usr/bin/env bash
# Stub claude: answer with the report in $CCP_ARCHITECT_STUB_REPORT, as `claude -p --output-format json` would.
python3 - "$@" <<'PY'
import json, os, re, subprocess, sys, time
prompt = sys.argv[sys.argv.index("-p") + 1]
R = os.environ["CCP_ARCHITECT_STUB_REPORT"]
open(R + ".argv", "w").write(json.dumps(sys.argv[1:]))
open(R + ".cwd", "w").write(os.getcwd())
L = os.environ.get("CCP_ARCHITECT_STUB_LAUNCHES")  # the launch records already in the queue as the child starts
open(R + ".launches", "w").write(json.dumps(sorted(os.listdir(L)) if L and os.path.isdir(L) else []))
open(R + ".head", "w").write(subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
if os.environ.get("CCP_ARCHITECT_STUB_LINK"):  # is this path a symlink in the pass's cwd
    open(R + ".link", "w").write(str(os.path.islink(os.environ["CCP_ARCHITECT_STUB_LINK"])))
if os.environ.get("CCP_ARCHITECT_STUB_WATCH"):  # read a file, wait for the test's go, read it again
    first = open(os.environ["CCP_ARCHITECT_STUB_WATCH"]).read()
    open(R + ".started", "w").write("")
    for _ in range(400):
        if os.path.exists(R + ".go"):
            break
        time.sleep(0.05)
    open(R + ".reads", "w").write(json.dumps([first, open(os.environ["CCP_ARCHITECT_STUB_WATCH"]).read()]))
open(os.environ["CCP_ARCHITECT_STUB_REPORT"] + ".otel", "w").write(os.environ.get("OTEL_RESOURCE_ATTRIBUTES", ""))
rid = re.search(r"review_id=(\\S+)", prompt).group(1)
rep = json.loads(open(os.environ["CCP_ARCHITECT_STUB_REPORT"]).read())
rep["review_id"] = rid
print(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                  "result": "Done.\\n```json\\n" + json.dumps(rep) + "\\n```", "session_id": "stub"}))
PY
"""
FINDING = {"id": "F01", "title": "Two registries for one concept", "category": "duplication", "severity": "medium",
           "confidence": "high", "what": "Arms are listed twice.", "evidence": ["app/a.py:1 — ARMS", "app/b.py:1 — ARMS"],
           "fix": "merge", "proposal": "Keep app/a.py's list.", "touches": ["code"]}


class Harness(unittest.TestCase):
    """A committed product, a team-lead runtime queue and a stub claude."""

    ARCHITECT: dict = {"shape_from_task": "0001"}
    TASKS = 8
    PLANE_EXTRA: dict = {}  # more plane.json blocks, over the harness's own (a test of a product's `ids`)
    DETACHED_WAIT = 30  # seconds tearDown waits for each detached pass before it removes the queue it writes to

    def setUp(self):
        self.p = Product({"architect": self.ARCHITECT, **self.PLANE_EXTRA})
        for i in range(1, self.TASKS + 1):
            self.p.task(f"{i:04d}-t{i}")
        self.p.index()
        git(self.p.root, "init", "-q")
        git(self.p.root, "add", "-A")
        git(self.p.root, "commit", "-qm", "init")
        self._q = tempfile.TemporaryDirectory()
        self.q = Path(self._q.name)
        (self.q / "project.yaml").write_text(binding(product_root=self.p.root))
        stub = self.q / "claude-stub"
        stub.write_text(STUB)
        stub.chmod(0o755)
        self.report = self.q / "stub-report.json"
        self.env = mock.patch.dict(os.environ, {"QUEUE_ROOT": str(self.q), "PROJECT_YAML": str(self.q / "project.yaml"),
                                                "CCP_ARCHITECT_CLAUDE_BIN": str(stub), "CCP_ARCHITECT_STUB_REPORT": str(self.report),
                                                "CCP_ARCHITECT_STUB_LAUNCHES": str(self.q / headless.LAUNCH_DIR),
                                                "ACTOR": lib.RUNNER})
        self.env.start()
        self.detached: list[subprocess.Popen] = []  # each detached pass's child, kept for tearDown to wait on
        spawn = architect.spawn_detached

        def keep(*a, **k):
            p = spawn(*a, **k)
            self.detached.append(p)
            return p

        self.spawn = mock.patch.object(architect, "spawn_detached", keep)
        self.spawn.start()

    def tearDown(self):
        # a detached pass writes to the queue and the product (its log, the ledger, its lock, its worktree) after
        # the status the test waits for: wait for it before anything is removed
        late = []
        for p in self.detached:
            try:
                p.wait(self.DETACHED_WAIT)
            except subprocess.TimeoutExpired:
                late.append(p.pid)
                os.killpg(p.pid, signal.SIGKILL)  # its own session (spawn_detached): the pass and what it started
                p.wait()
        self.spawn.stop()
        self.env.stop()
        self.p.cleanup()
        self._q.cleanup()
        if late:
            self.fail("; ".join(f"detached pass {pid} still running after {self.DETACHED_WAIT} s" for pid in late))

    def ccp(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli.main(["--root", str(self.p.root), *args])
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 2
                err.write(str(e.code))
        return code, out.getvalue(), err.getvalue()

    def dpj(self, *args):
        code, out, err = self.ccp(*args)
        return code, json.loads(out), err

    def merge(self, n: int, kind: str | None = None, review_refs: list[str] | None = None):
        """Mark task n done, as a reconcile after its merge would, and commit; `review_refs`, the findings it cites."""
        tid = f"{n:04d}-t{n}"
        f = self.p.task(tid, "done")
        if kind:
            f.write_text(f.read_text().replace("status: done", f"status: done\nkind: {kind}"))
        if review_refs:
            f.write_text(f.read_text().replace("status: done", f"status: done\nreview_refs: {json.dumps(review_refs)}"))
        self.p.index()
        git(self.p.root, "add", "-A")
        git(self.p.root, "commit", "-qm", f"Reconcile {tid}")

    def stub_report(self, findings, **extra):
        self.report.write_text(json.dumps({"schema_version": 1, "project_id": "demo", "head": "x",
                                           "summary": "A look.", "findings": findings, **extra}))

    def state(self):
        return json.loads((self.q / "architect.json").read_text())
