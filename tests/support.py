"""Shared helpers for the bbrelay tests: temporary boards and CLI runs."""

import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BIN = REPO / "bin" / "bbrelay"
HARNESS_VARIABLES = (
    "AI_AGENT", "CLAUDECODE", "CODEX_THREAD_ID", "OPENCODE", "PI_CODING_AGENT",
    "ANTIGRAVITY_AGENT", "ROVODEV_CLI",
)


def load_cli():
    loader = importlib.machinery.SourceFileLoader("bbrelay_cli", str(BIN))
    spec = importlib.util.spec_from_loader("bbrelay_cli", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


bbrelay = load_cli()


def clean_environment(**extra):
    """The test process environment without harness or board variables."""
    environment = {
        key: value for key, value in os.environ.items()
        if key not in HARNESS_VARIABLES and not key.startswith("BBRELAY_")
    }
    environment.update(extra)
    return environment


def python_snippet(code):
    """A command that runs `code` with the CLI loaded as `bbrelay`."""
    prelude = textwrap.dedent("""\
        import importlib.machinery, importlib.util, sys
        _loader = importlib.machinery.SourceFileLoader("bbrelay_cli", %r)
        _spec = importlib.util.spec_from_loader("bbrelay_cli", _loader)
        bbrelay = importlib.util.module_from_spec(_spec)
        _loader.exec_module(bbrelay)
        """) % str(BIN)
    return [sys.executable, "-I", "-c", prelude + textwrap.dedent(code)]


class BoardTestCase(unittest.TestCase):
    """A test with a temporary workspace root at `self.root`."""

    def setUp(self):
        self.temporary = Path(tempfile.mkdtemp(prefix="bbrelay-test-"))
        self.addCleanup(shutil.rmtree, str(self.temporary), True)
        self.root = self.temporary / "ws"
        self.root.mkdir()
        self.board = bbrelay.Board(self.root)

    def run_cli(self, *arguments, cwd=None, environment=None, stdin=None, timeout=60):
        return subprocess.run(
            [sys.executable, "-I", str(BIN)] + [str(item) for item in arguments],
            cwd=str(cwd or self.root), env=environment or clean_environment(),
            input=stdin, stdin=None if stdin is not None else subprocess.DEVNULL,
            capture_output=True, text=True, timeout=timeout)

    def assertExit(self, result, code):
        self.assertEqual(result.returncode, code,
                         "exit %d, stdout:\n%s\nstderr:\n%s"
                         % (result.returncode, result.stdout, result.stderr))

    def init_board(self):
        self.assertExit(self.run_cli("init"), 0)

    def join(self, role, harness="claude-code"):
        result = self.run_cli("join", role, "--harness", harness)
        self.assertExit(result, 0)
        for line in result.stdout.splitlines():
            if line.startswith("Session token: "):
                return line[len("Session token: "):].strip()
        self.fail("join printed no token:\n" + result.stdout)

    def publish(self, kind, sender, body="", **fields):
        return bbrelay.publish(self.board, bbrelay.message_fields(kind, sender, **fields), body)

    def assign(self, role, unit="add-foo", deadline=None, body="Do the work.\n"):
        return self.publish("assign", "coordinator", body, to=role, unit=unit, deadline=deadline)

    def report(self, role, outcome, assignment, unit="add-foo", body="Report.\n"):
        return self.publish("report", role, body, outcome=outcome, unit=unit,
                            assignment="%06d" % assignment)

    def add_unit(self, name, number, **spec):
        """Queue a unit file directly (the `unit add` command comes later)."""
        description = {"name": name, "repos": [], "base": "main", "planned": False}
        description.update(spec)
        path = self.board.units / ("%04d.json" % number)
        path.write_text(json.dumps(description) + "\n", encoding="utf-8")
        return path

    def tree(self):
        """Every file below the board, with its bytes."""
        result = {}
        for path in sorted(self.board.dir.rglob("*")):
            if path.is_file():
                result[str(path.relative_to(self.board.dir))] = path.read_bytes()
        return result
