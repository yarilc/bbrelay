"""Shared helpers for the bbrelay tests: temporary boards and CLI runs."""

import importlib.machinery
import importlib.util
import json
import os
import pty
import select
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BIN = REPO / "bin" / "bbrelay"
HARNESS_VARIABLES = (
    "AI_AGENT", "CLAUDECODE", "CODEX_THREAD_ID", "OPENCODE", "PI_CODING_AGENT",
    "ANTIGRAVITY_AGENT", "ROVODEV_CLI", "VIBE_SESSION",
)
GIT = shutil.which("git")
NEEDS_GIT = unittest.skipUnless(GIT, "git is not installed on this host")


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


def cli_copy(destination, version=None):
    """A copy of the files that the tools need: the CLI, share/, the tools and their inputs."""
    destination.mkdir(parents=True)
    shutil.copytree(str(REPO / "share"), str(destination / "share"))
    for relative in ("bin/bbrelay", "tools/fingerprints.py", "tools/pack.py", "LICENSE",
                     "VERSION"):
        (destination / relative).parent.mkdir(exist_ok=True)
        shutil.copy2(str(REPO / relative), str(destination / relative))
    cli = destination / "bin" / "bbrelay"
    if version is not None:
        text = cli.read_text(encoding="utf-8")
        old = 'VERSION = "%s"\n' % bbrelay.VERSION
        assert text.count(old) == 1
        cli.write_text(text.replace(old, 'VERSION = "%s"\n' % version), encoding="utf-8")
    return cli


def run_pack(root, output, code=0):
    """Run tools/pack.py of the copy `root` into `output`."""
    result = subprocess.run([sys.executable, "-I", str(root / "tools" / "pack.py"), "--output",
                             str(output)], env=clean_environment(), stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, timeout=60)
    if result.returncode != code:
        raise AssertionError("pack.py exited %d, not %d: %s%s"
                             % (result.returncode, code, result.stdout, result.stderr))
    return result


def run_fingerprints(cli):
    """Run tools/fingerprints.py of a copy made by cli_copy()."""
    result = subprocess.run([sys.executable, "-I", str(cli.parent.parent / "tools" /
                                                        "fingerprints.py")],
                            env=clean_environment(), stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise AssertionError("fingerprints.py failed: %s" % result.stderr)
    return result.stdout


def add_openspec_skills(root, folders=None, skip=()):
    """Stand-ins for the OpenSpec skills that `join` requires of the workers."""
    for folder in folders or bbrelay.SKILL_FOLDERS:
        for names in bbrelay.OPENSPEC_SKILLS.values():
            for name in names:
                if name in skip:
                    continue
                path = root / folder / name / "SKILL.md"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("---\nname: %s\n---\n\nStand-in.\n" % name, encoding="utf-8")


class BoardTestCase(unittest.TestCase):
    """A test with a temporary workspace root at `self.root`."""

    def setUp(self):
        self.temporary = Path(tempfile.mkdtemp(prefix="bbrelay-test-"))
        self.addCleanup(shutil.rmtree, str(self.temporary), True)
        self.root = self.temporary / "ws"
        self.root.mkdir()
        self.board = bbrelay.Board(self.root)

    def run_cli(self, *arguments, cwd=None, environment=None, stdin=None, timeout=60, cli=None):
        """Run the CLI, or the copy `cli`; `stdin` is text for its standard input."""
        return subprocess.run(
            [sys.executable, "-I", str(cli or BIN)] + [str(item) for item in arguments],
            cwd=str(cwd or self.root), env=environment or clean_environment(),
            input=stdin, stdin=None if stdin is not None else subprocess.DEVNULL,
            capture_output=True, text=True, timeout=timeout)

    def assertExit(self, result, code):
        self.assertEqual(result.returncode, code,
                         "exit %d, stdout:\n%s\nstderr:\n%s"
                         % (result.returncode, result.stdout, result.stderr))

    def init_board(self, openspec=True):
        """Run `bbrelay init`, and add the workers' OpenSpec skills unless told not to."""
        self.assertExit(self.run_cli("init"), 0)
        if openspec:
            add_openspec_skills(self.root)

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


def git_environment():
    """A Git environment for the tests' own commits, without the user's config."""
    return clean_environment(
        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.invalid",
        GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.invalid")


def git(path, *arguments):
    result = subprocess.run(["git", "-C", str(path)] + list(arguments), env=git_environment(),
                            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise AssertionError("git %s failed: %s" % (" ".join(arguments), result.stderr))
    return result.stdout.strip()


def make_repository(path):
    """A Git repository on `main` with one commit."""
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    (path / "README.md").write_text("Example repository.\n", encoding="utf-8")
    git(path, "add", "README.md")
    git(path, "commit", "-q", "-m", "Initial commit")
    return path


def run_at_terminal(arguments, cwd, answer, timeout=30):
    """Run the CLI in a pseudo-terminal, typing `answer` at its confirmation."""
    pid, descriptor = pty.fork()
    if pid == 0:
        os.chdir(str(cwd))
        os.execve(sys.executable, [sys.executable, "-I", str(BIN)] + list(arguments),
                  clean_environment())
    output = b""
    answered = False
    deadline = time.time() + timeout
    while time.time() < deadline:
        ready, _, _ = select.select([descriptor], [], [], 0.5)
        if not ready:
            continue
        try:
            chunk = os.read(descriptor, 4096)
        except OSError:
            break
        if not chunk:
            break
        output += chunk
        if not answered and b"to confirm:" in output:
            os.write(descriptor, answer.encode() + b"\n")
            answered = True
    _, status = os.waitpid(pid, 0)
    os.close(descriptor)
    return os.WEXITSTATUS(status), output.decode("utf-8", "replace")


class GroupTestCase(BoardTestCase):
    """A board with all five roles joined, driven through the CLI."""

    def setUp(self):
        super().setUp()
        self.init_board()
        self.tokens = {role: self.join(role) for role in bbrelay.ROLES}
        self.files = 0

    def text_file(self, text="Brief.\n"):
        self.files += 1
        path = self.temporary / ("file-%d.md" % self.files)
        path.write_text(text, encoding="utf-8")
        return path

    def as_role(self, role, *arguments, **options):
        return self.run_cli(*(arguments + ("--as", "%s:%s" % (role, self.tokens[role]))),
                            **options)

    def unit_add(self, name, *extra):
        result = self.as_role("coordinator", "unit", "add", name, "--file", self.text_file(),
                              *extra)
        self.assertExit(result, 0)
        return result

    def cli_assign(self, role, *extra, code=0):
        result = self.as_role("coordinator", "assign", role, "--file", self.text_file(), *extra)
        self.assertExit(result, code)
        return result

    def open_label(self):
        """The open assignment's number, or 000001 when none is open."""
        opened = self.state().open
        return opened.label if opened is not None else "000001"

    def cli_report(self, role, outcome, text="Report.\n", code=0, assignment=None):
        """Report through the CLI, on the open assignment unless `assignment` names one."""
        result = self.as_role(role, "report", outcome, "--file", self.text_file(text),
                              "--assignment", assignment or self.open_label())
        self.assertExit(result, code)
        return result

    def step(self, role, outcome):
        self.cli_assign(role)
        self.cli_report(role, outcome)

    def state(self):
        return bbrelay.derive(self.board)

    def allowed(self):
        return self.state().current.allowed
