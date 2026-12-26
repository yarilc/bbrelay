"""One simulated harness session of a bbrelay group, for tests/test_group.py.

Usage: group_session.py <role> <harness> <cli> <workspace> <home>

The session uses bbrelay only through its commands, as an agent that follows
its role skill and its role card would: it joins, waits as `join` says, acts
on each delivery, and reports with the exact command of its role card. The
coordinator follows the scenario in <home>/scenario.json, and decides each
next step from the delivered report, as its skill states. A worker does what
the `directive:` line of its assignment says.

Everything a session does goes to <home>/transcript.txt. A worker leaves the
board when <home>/stop exists. The coordinator leaves after its scenario.
This file is not a test module: unittest does not collect it.
"""

import json
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

IDLE_TIMEOUT = "5"


class Session:
    def __init__(self, role, harness, cli, root, home):
        self.role = role
        self.harness = harness
        self.cli = cli
        self.root = Path(root)
        self.home = Path(home)
        self.reports = 0
        self.wait_arguments = None
        self.session = None

    def note(self, text):
        with open(str(self.home / "transcript.txt"), "a", encoding="utf-8") as transcript:
            transcript.write(text.rstrip("\n") + "\n")

    def run(self, *arguments, stdin=None):
        result = subprocess.run([sys.executable, "-I", self.cli] + [str(item) for item in arguments],
                                cwd=str(self.root), input=stdin, capture_output=True, text=True,
                                timeout=120)
        self.note("$ bbrelay %s -> exit %d" % (" ".join(str(item) for item in arguments),
                                               result.returncode))
        if result.stderr:
            self.note("  stderr: " + result.stderr.strip())
        return result

    def git(self, repository, *arguments):
        result = subprocess.run(["git", "-C", str(self.root / repository)] + list(arguments),
                                capture_output=True, text=True, timeout=60)
        if result.returncode != 0:
            raise SystemExit("git %s failed in %s: %s"
                             % (" ".join(arguments), repository, result.stderr))
        return result.stdout.strip()

    def write(self, name, text):
        self.reports += 1
        path = self.home / ("%03d-%s.md" % (self.reports, name))
        path.write_text(text, encoding="utf-8")
        return path

    def join(self):
        result = self.run("join", self.role, "--harness", self.harness)
        if result.returncode != 0:
            raise SystemExit("join failed: " + result.stderr)
        token = re.search(r"(?m)^Session token: ([0-9a-f]+)$", result.stdout).group(1)
        self.session = "%s:%s" % (self.role, token)
        command = re.search(r"`(bbrelay wait [^`]*)`", result.stdout).group(1)
        self.wait_arguments = self.command(command)
        self.note("joined; wait command: " + command)

    def command(self, text, **replacements):
        """The arguments of a bbrelay command that the CLI printed."""
        words = shlex.split(text)
        assert words[0] == "bbrelay", text
        words = [replacements.get(word, word) for word in words[1:]]
        if "--timeout" in words:
            # A short idle timeout, so that a waiting worker sees the stop file.
            words[words.index("--timeout") + 1] = IDLE_TIMEOUT
        return words

    def wait(self):
        """Wait as `join` said, running it again after an idle timeout (exit code 3)."""
        while True:
            if self.role != "coordinator" and (self.home / "stop").exists():
                return None
            result = self.run(*self.wait_arguments)
            if result.returncode == 3:
                continue
            if result.returncode in (0, 4):
                self.note(result.stdout)
                return result
            raise SystemExit("wait failed: " + result.stderr)

    def leave(self):
        self.run("leave", "--as", self.session)


def parse_delivery(output):
    """The number, the header fields and the body of the delivered message."""
    match = re.search(r"(?m)^Your turn: message ([0-9]+), ", output)
    label = match.group(1) if match else None
    fields = {}
    body = ""
    start = output.find("bbrelay: 1\n")
    if start != -1:
        text = output[start:output.find("\nRole card: ", start)]
        header, _, body = text.partition("\n\n")
        for line in header.splitlines():
            key, _, value = line.partition(": ")
            fields[key] = value
    return label, fields, body


def card_command(output, name):
    match = re.search(r"- %s: `([^`]+)`" % name, output)
    if match is None:
        raise SystemExit("the role card has no %s command:\n%s" % (name, output))
    return match.group(1)


# Workers ---------------------------------------------------------------------


def plan(session, unit, directive):
    change = session.root / directive["repos"][0] / "openspec" / "changes" / unit
    change.mkdir(parents=True, exist_ok=True)
    (change / "proposal.md").write_text(directive["plan"] + "\n", encoding="utf-8")
    return "done", "The plan is in openspec/changes/%s/.\n" % unit


def implement(session, unit, directive):
    if directive.get("stall"):
        time.sleep(directive["stall"])
    if directive.get("outcome") == "blocked":
        return "blocked", "question: %s\n" % directive["question"]
    for repository in directive["repos"]:
        if session.git(repository, "branch", "--show-current") != unit:
            if session.git(repository, "branch", "--list", unit):
                session.git(repository, "switch", "-q", unit)
            else:
                session.git(repository, "switch", "-q", "-c", unit, directive["base"])
        source = session.root / repository / "src" / (unit + ".txt")
        source.parent.mkdir(exist_ok=True)
        source.write_text(directive["code"] + "\n", encoding="utf-8")
        session.git(repository, "add", "-A")
        session.git(repository, "commit", "-q", "-m", "Implement %s: %s" % (unit, directive["code"]))
    return "done", "Committed: %s.\n" % directive["code"]


def verify(session, unit, directive):
    for repository in directive["repos"]:
        source = session.root / repository / "src" / (unit + ".txt")
        if not source.is_file():
            return "fail", "problem: code\nThe change is missing in %s.\n" % repository
    if directive["verdict"] == "fail":
        return "fail", "problem: %s\n%s\n" % (directive["problem"], directive["reason"])
    return "pass", "Every check passes.\n"


def archive(session, unit, directive):
    for repository in directive["repos"]:
        session.git(repository, "switch", "-q", unit)
        change = session.root / repository / "openspec" / "changes" / unit
        if change.is_dir():
            (change.parent / "archive").mkdir(exist_ok=True)
            session.git(repository, "mv", "openspec/changes/" + unit,
                        "openspec/changes/archive/" + unit)
            session.git(repository, "commit", "-q", "-m", "Archive %s" % unit)
        session.git(repository, "switch", "-q", directive["base"])
        session.git(repository, "merge", "-q", "--no-ff", "-m", "Merge %s" % unit, unit)
    return "done", "Archived and merged.\n"


ACTIONS = {"planner": plan, "runner": implement, "verifier": verify, "archiver": archive}


def worker(session):
    while True:
        result = session.wait()
        if result is None:
            session.leave()
            return 0
        label, fields, body = parse_delivery(result.stdout)
        directive = json.loads(re.search(r"(?m)^directive: (.*)$", body).group(1))
        report = card_command(result.stdout, "Report")
        outcome, text = ACTIONS[session.role](session, fields["unit"], directive)
        path = session.write("report", text)
        answered = session.run(*session.command(report, **{"<outcome>": outcome,
                                                           "<report>": str(path)}))
        if answered.returncode == 2:
            # A refused report: the role card says to read the open assignment with wait.
            session.note("report refused for assignment %s" % label)
        elif answered.returncode != 0:
            raise SystemExit("report failed: " + answered.stderr)


# Coordinator -----------------------------------------------------------------


def next_role(fields, body):
    """The next step after a report, as the coordinator skill states."""
    sender, outcome = fields.get("from"), fields.get("outcome")
    if outcome == "blocked":
        return sender
    if sender == "planner":
        return "runner"
    if sender == "runner":
        return "verifier"
    if sender == "verifier":
        if outcome == "pass":
            return "archiver"
        return "planner" if "problem: plan" in body else "runner"
    return None


def coordinator(session):
    scenario = json.loads((session.home / "scenario.json").read_text(encoding="utf-8"))
    first = session.wait()
    assert "no report or revocation for you yet" in first.stdout
    for unit in scenario["units"]:
        brief = session.write("unit", "Unit %s.\n" % unit["name"])
        extra = ["--repos", ",".join(unit["repos"])] + (["--planned"] if unit["planned"] else [])
        added = session.run("unit", "add", unit["name"], "--file", brief, "--as",
                            session.session, *extra)
        if added.returncode != 0:
            raise SystemExit("unit add failed: " + added.stderr)
    for unit in scenario["units"]:
        name = unit["name"]
        directives = {role: list(items) for role, items in unit["directives"].items()}
        role = "runner" if unit["planned"] else "planner"
        answer = None
        while role is not None:
            # After the fifth failure the next assignment is refused, so it needs no directive.
            planned = directives[role].pop(0) if directives[role] else {}
            directive = dict(planned, repos=unit["repos"], base="main")
            if answer:
                directive["answer"] = answer
                answer = None
            deadline = directive.pop("deadline", None)
            brief = session.write("brief", "The %s's step on %s.\n\ndirective: %s\n"
                                  % (role, name, json.dumps(directive, sort_keys=True)))
            arguments = ["assign", role, "--file", brief, "--as", session.session]
            if deadline:
                arguments += ["--deadline", deadline]
            assigned = session.run(*arguments)
            if assigned.returncode == 2 and "unit resume" in assigned.stderr:
                session.note("ESCALATED %s: tell the operator to run `bbrelay unit resume %s` "
                             "or `bbrelay unit abandon %s`" % (name, name, name))
                session.leave()
                return 0
            if assigned.returncode != 0:
                raise SystemExit("assign failed: " + assigned.stderr)
            result = session.wait()
            if result.returncode == 4:
                note = session.write("revoke", "The deadline passed.\n")
                revoked = session.run("revoke", "--as", session.session, "--file", note)
                if revoked.returncode != 0:
                    raise SystemExit("revoke failed: " + revoked.stderr)
                continue
            _, fields, body = parse_delivery(result.stdout)
            if fields.get("outcome") == "blocked":
                answer = "Use the name in the brief."
            role = next_role(fields, body)
    session.leave()
    return 0


def main():
    role, harness, cli, root, home = sys.argv[1:6]
    session = Session(role, harness, cli, root, home)
    session.join()
    return coordinator(session) if role == "coordinator" else worker(session)


if __name__ == "__main__":
    sys.exit(main())
