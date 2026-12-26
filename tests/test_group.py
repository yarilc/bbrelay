"""Task 8.1: a full group of five sessions, each a separate process (design D16).

Each session runs tests/group_session.py, which uses only the CLI's commands
and follows its role card. The workspace has two Git repositories. The
scenario takes four units through the cycle:
- add-alpha: a failed round with a plan update, then a pass and an archive;
- fix-beta: a blocked runner answered by the coordinator, then a failed
  round fixed by the runner without a plan update;
- tune-gamma: a planned unit without a planner, whose first runner
  assignment is revoked after its deadline while the runner is still working;
- drop-delta: five failed rounds, so the unit is escalated.
"""

import json
import re
import subprocess
import sys
import time
import unittest

from .support import (BIN, NEEDS_GIT, BoardTestCase, add_openspec_skills, git,
                      git_environment, make_repository)

SESSION = BIN.parent.parent / "tests" / "group_session.py"
HARNESSES = {"coordinator": "claude-code", "planner": "codex", "runner": "opencode",
             "verifier": "pi", "archiver": "rovodev"}
BOTH = ["repo-a", "repo-b"]
FAIL_CODE = {"verdict": "fail", "problem": "code", "reason": "An off-by-one."}
SCENARIO = {"units": [
    {"name": "add-alpha", "repos": BOTH, "planned": False, "directives": {
        "planner": [{"plan": "Plan alpha, first version."}, {"plan": "Plan alpha, revised."}],
        "runner": [{"code": "alpha 1"}, {"code": "alpha 2"}],
        "verifier": [{"verdict": "fail", "problem": "plan", "reason": "The plan misses a case."},
                     {"verdict": "pass"}],
        "archiver": [{}]}},
    {"name": "fix-beta", "repos": BOTH, "planned": False, "directives": {
        "planner": [{"plan": "Plan beta."}],
        "runner": [{"outcome": "blocked", "question": "Which file name?"}, {"code": "beta 1"},
                   {"code": "beta 2"}],
        "verifier": [FAIL_CODE, {"verdict": "pass"}],
        "archiver": [{}]}},
    {"name": "tune-gamma", "repos": ["repo-a"], "planned": True, "directives": {
        "runner": [{"code": "gamma late", "stall": 4, "deadline": "1s"}, {"code": "gamma 1"}],
        "verifier": [{"verdict": "pass"}],
        "archiver": [{}]}},
    {"name": "drop-delta", "repos": ["repo-b"], "planned": True, "directives": {
        "runner": [{"code": "delta %d" % number} for number in range(1, 6)],
        "verifier": [FAIL_CODE] * 5,
        "archiver": []}},
]}


def assigned(role):
    return ("coordinator", "assign", "the " + role)


def reported(role, outcome):
    return (role, "report", outcome)


ROUND = [assigned("runner"), reported("runner", "done"), assigned("verifier")]
EXPECTED = {
    "add-alpha": [
        assigned("planner"), reported("planner", "done"), *ROUND,
        reported("verifier", "fail"),
        assigned("planner"), reported("planner", "done"), *ROUND,
        reported("verifier", "pass"),
        assigned("archiver"), reported("archiver", "done")],
    "fix-beta": [
        assigned("planner"), reported("planner", "done"),
        assigned("runner"), reported("runner", "blocked"), *ROUND,
        reported("verifier", "fail"), *ROUND, reported("verifier", "pass"),
        assigned("archiver"), reported("archiver", "done")],
    "tune-gamma": [
        assigned("runner"), ("coordinator", "revoke", "the runner's"), *ROUND,
        reported("verifier", "pass"), assigned("archiver"), reported("archiver", "done")],
    "drop-delta": (ROUND + [reported("verifier", "fail")]) * 5,
}


@NEEDS_GIT
class GroupSimulationTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        for name in BOTH:
            make_repository(self.root / name)
        self.init_board(openspec=False)
        add_openspec_skills(self.root)
        self.homes = {}
        for role in HARNESSES:
            home = self.temporary / ("session-" + role)
            home.mkdir()
            self.homes[role] = home
        (self.homes["coordinator"] / "scenario.json").write_text(json.dumps(SCENARIO),
                                                                encoding="utf-8")
        self.processes = {}
        self.addCleanup(self.stop_all)

    def start(self, role):
        self.processes[role] = subprocess.Popen(
            [sys.executable, "-I", str(SESSION), role, HARNESSES[role], str(BIN),
             str(self.root), str(self.homes[role])],
            env=git_environment(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True)

    def stop_all(self):
        for process in self.processes.values():
            if process.poll() is None:
                process.kill()
            process.communicate()

    def transcripts(self):
        parts = []
        for role, home in self.homes.items():
            path = home / "transcript.txt"
            text = path.read_text(encoding="utf-8") if path.exists() else "(none)"
            parts.append("== %s ==\n%s" % (role, text[-6000:]))
        return "\n".join(parts)

    def finish(self, role, timeout):
        process = self.processes[role]
        try:
            output, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            output, _ = process.communicate()
            self.fail("the %s did not finish within %d s:\n%s\n%s"
                      % (role, timeout, output, self.transcripts()))
        self.assertEqual(process.returncode, 0, "the %s failed:\n%s\n%s"
                         % (role, output, self.transcripts()))

    def history(self, unit):
        result = self.run_cli("log", "--unit", unit)
        self.assertExit(result, 0)
        lines = result.stdout.splitlines()
        steps = []
        for line in lines[1:]:
            label, _, sender, kind, detail = re.split(r"\s{2,}", line.strip(), maxsplit=4)
            if kind == "assign":
                short = detail.split(",")[0].replace("to ", "", 1)
            elif kind == "report":
                short = detail.split(",")[0]
            else:
                short = " ".join(detail.split()[:2])
            steps.append(((sender, kind, short), label, detail))
        return lines[0], steps

    def test_full_group(self):
        for role in ("planner", "runner", "verifier", "archiver"):
            self.start(role)
        deadline = time.time() + 60
        while len(list(self.board.roles.glob("*.json"))) < 4:
            self.assertLess(time.time(), deadline, "the workers did not join:\n"
                            + self.transcripts())
            time.sleep(0.2)
        self.start("coordinator")
        self.finish("coordinator", 400)
        for role in ("planner", "runner", "verifier", "archiver"):
            (self.homes[role] / "stop").write_text("", encoding="utf-8")
        for role in ("planner", "runner", "verifier", "archiver"):
            self.finish(role, 60)
        context = self.transcripts()

        for unit, expected in EXPECTED.items():
            header, steps = self.history(unit)
            self.assertEqual([step for step, _, _ in steps], expected,
                             "%s\n%s" % (unit, context))
            status = "escalated" if unit == "drop-delta" else "archived"
            if unit == "drop-delta":
                self.assertTrue(header.startswith("Unit drop-delta: open;"), header)
            else:
                self.assertTrue(header.startswith("Unit %s: %s;" % (unit, status)), header)

        status = self.run_cli("status").stdout
        self.assertIn("Current unit: drop-delta (", status)
        self.assertIn("rounds used: 5 of 5, escalated", status)
        self.assertIn("bbrelay unit resume drop-delta", status)
        self.assertEqual(list(self.board.roles.glob("*.json")), [], status)
        coordinator = (self.homes["coordinator"] / "transcript.txt").read_text(encoding="utf-8")
        self.assertIn("ESCALATED drop-delta", coordinator)

        # The revoked runner's late report was refused, and the new assignment got its report.
        _, steps = self.history("tune-gamma")
        first, second = steps[0][1], steps[2][1]
        self.assertIn("due at", steps[0][2])
        runner = (self.homes["runner"] / "transcript.txt").read_text(encoding="utf-8")
        self.assertIn("report refused for assignment %s" % first, runner)
        report = self.board.log / ("%s.md" % steps[3][1])
        self.assertIn("assignment: %s\n" % second, report.read_text(encoding="utf-8"))

        # The repositories hold what the archiver merged, and every branch is still there.
        for name, units in (("repo-a", ["add-alpha", "fix-beta", "tune-gamma"]),
                            ("repo-b", ["add-alpha", "fix-beta"])):
            subjects = git(self.root / name, "log", "--format=%s", "main").splitlines()
            self.assertEqual([subject for subject in subjects if subject.startswith("Merge ")],
                             ["Merge %s" % unit for unit in reversed(units)], name)
            self.assertEqual(git(self.root / name, "status", "--porcelain"), "", name)
            for unit in units:
                git(self.root / name, "rev-parse", "--verify", "refs/heads/" + unit)
        archived = self.root / "repo-a" / "openspec" / "changes" / "archive"
        self.assertEqual((archived / "add-alpha" / "proposal.md").read_text(encoding="utf-8"),
                         "Plan alpha, revised.\n")
        self.assertTrue((archived / "fix-beta" / "proposal.md").is_file())
        self.assertEqual((self.root / "repo-a" / "src" / "fix-beta.txt").read_text(
            encoding="utf-8"), "beta 2\n")
        self.assertEqual(git(self.root / "repo-b", "branch", "--show-current"), "drop-delta")


if __name__ == "__main__":
    unittest.main()
