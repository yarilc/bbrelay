"""Tasks 5.2 and 5.5: assignment, report outcomes, revocation and unit history."""

import json
import time
import unittest

from .support import NEEDS_GIT, GroupTestCase, bbrelay, git, make_repository


class AssignmentTest(GroupTestCase):
    def setUp(self):
        super().setUp()
        self.unit_add("add-foo", "--planned")

    def test_assignment_from_a_worker(self):
        before = self.tree()
        result = self.as_role("planner", "assign", "runner", "--file", self.text_file())
        self.assertExit(result, 2)
        self.assertIn("only the coordinator assigns work", result.stderr)
        self.assertEqual(before, self.tree())

    def test_assignment_with_a_deadline(self):
        result = self.cli_assign("runner", "--deadline", "90m")
        self.assertIn("Wait for the report. %s"
                      % bbrelay.wait_instruction("claude-code", "coordinator",
                                                 self.tokens["coordinator"]),
                      result.stdout)
        self.assertIn(bbrelay.WAIT_RESULTS, result.stdout)
        opened = self.state().open
        self.assertEqual(self.state().holder, "runner")
        assigned = bbrelay.parse_iso(opened.get("time"))
        deadline = bbrelay.parse_iso(opened.get("deadline"))
        self.assertEqual(deadline - assigned, 90 * 60)
        output = self.run_cli("status").stdout
        self.assertIn("Deadline: %s for the runner (in " % opened.get("deadline"), output)

    def test_invalid_deadline(self):
        for value in ("soon", "0m", "90", "-5m"):
            result = self.as_role("coordinator", "assign", "runner", "--file", self.text_file(),
                                  "--deadline=%s" % value)
            self.assertExit(result, 2)
        self.assertIsNone(self.state().open)

    def test_assignment_while_a_worker_works(self):
        self.cli_assign("runner")
        before = self.tree()
        result = self.cli_assign("verifier", code=2)
        self.assertIn("the runner holds the turn", result.stderr)
        self.assertEqual(before, self.tree())

    def test_unknown_role(self):
        result = self.cli_assign("reviewer", code=2)
        self.assertIn("planner, runner, verifier, archiver", result.stderr)

    def test_brief_from_standard_input(self):
        result = self.as_role("coordinator", "assign", "runner", "--file", "-",
                              stdin="Implement add-foo from stdin.\n")
        self.assertExit(result, 0)
        self.assertEqual(self.state().open.body, "Implement add-foo from stdin.\n")

    def test_assign_prints_harness_wait_instruction_and_fallback(self):
        for harness in ("codex", "rovodev", "mistral-vibe"):
            with self.subTest(harness=harness):
                bbrelay.remove_registration(self.board, "coordinator")
                self.tokens["coordinator"] = self.join("coordinator", harness=harness)
                result = self.cli_assign("runner")
                self.assertIn("Wait for the report. %s"
                              % bbrelay.wait_instruction(harness, "coordinator",
                                                         self.tokens["coordinator"]),
                              result.stdout)
                self.assertIn(bbrelay.WAIT_RESULTS, result.stdout)
                self.assertExit(self.as_role("coordinator", "revoke"), 0)

        for stored in ("unknown-harness", None):
            with self.subTest(stored=stored):
                path = self.board.registration_path("coordinator")
                data = json.loads(path.read_text(encoding="utf-8"))
                if stored is None:
                    data.pop("harness", None)
                else:
                    data["harness"] = stored
                path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                result = self.cli_assign("runner")
                self.assertIn(
                    "Wait for the report. Run `bbrelay wait --timeout 3600 --as coordinator:%s`."
                    % self.tokens["coordinator"],
                    result.stdout)
                self.assertIn(bbrelay.WAIT_RESULTS, result.stdout)
                self.assertExit(self.as_role("coordinator", "revoke"), 0)


class ReportOutcomesTest(GroupTestCase):
    def setUp(self):
        super().setUp()
        self.unit_add("add-foo", "--planned")

    def test_verifier_reports_done(self):
        self.step("runner", "done")
        self.cli_assign("verifier")
        before = self.tree()
        result = self.cli_report("verifier", "done", code=2)
        for outcome in ("pass", "fail", "blocked"):
            self.assertIn(outcome, result.stderr)
        self.assertEqual(self.state().holder, "verifier")
        self.assertEqual(before, self.tree())

    def test_outcomes_of_each_role(self):
        self.cli_assign("runner")
        for outcome in ("pass", "fail", "maybe"):
            self.cli_report("runner", outcome, code=2)
        self.cli_report("runner", "done")
        self.cli_assign("verifier")
        self.cli_report("verifier", "blocked")
        self.assertEqual(self.state().holder, "coordinator")

    def test_runner_reports_blocked(self):
        self.cli_assign("runner")
        result = self.cli_report("runner", "blocked",
                                 text="Which base branch should the fix target?\n")
        self.assertIn("The turn is back with the coordinator", result.stdout)
        self.assertIn("Wait for your next assignment. %s"
                      % bbrelay.wait_instruction("claude-code", "runner", self.tokens["runner"]),
                      result.stdout)
        self.assertIn(bbrelay.WAIT_RESULTS, result.stdout)
        waited = self.as_role("coordinator", "wait", "--timeout", "5")
        self.assertExit(waited, 0)
        self.assertIn("blocked report from the runner on add-foo", waited.stdout)
        self.assertIn("Which base branch should the fix target?", waited.stdout)

    def test_report_out_of_turn(self):
        self.cli_assign("runner")
        before = self.tree()
        result = self.cli_report("planner", "done", code=2)
        self.assertIn("the runner holds the turn, not the planner", result.stderr)
        self.assertEqual(before, self.tree())

    def test_coordinator_does_not_report(self):
        self.cli_assign("runner")
        result = self.cli_report("coordinator", "done", code=2)
        self.assertIn("the coordinator does not report", result.stderr)

    def test_report_prints_harness_wait_instruction_and_fallback(self):
        for harness in ("codex", "rovodev", "mistral-vibe"):
            with self.subTest(harness=harness):
                bbrelay.remove_registration(self.board, "runner")
                self.tokens["runner"] = self.join("runner", harness=harness)
                self.cli_assign("runner")
                result = self.cli_report("runner", "blocked")
                self.assertIn("Wait for your next assignment. %s"
                              % bbrelay.wait_instruction(harness, "runner", self.tokens["runner"]),
                              result.stdout)
                self.assertIn(bbrelay.WAIT_RESULTS, result.stdout)

        for stored in ("unknown-harness", None):
            with self.subTest(stored=stored):
                path = self.board.registration_path("runner")
                data = json.loads(path.read_text(encoding="utf-8"))
                if stored is None:
                    data.pop("harness", None)
                else:
                    data["harness"] = stored
                path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                self.cli_assign("runner")
                result = self.cli_report("runner", "blocked")
                self.assertIn(
                    "Wait for your next assignment. Run `bbrelay wait --timeout 3600 "
                    "--as runner:%s`." % self.tokens["runner"],
                    result.stdout)
                self.assertIn(bbrelay.WAIT_RESULTS, result.stdout)


class RevocationTest(GroupTestCase):
    def setUp(self):
        super().setUp()
        self.unit_add("add-foo", "--planned")

    def test_deadline_expired_turn_revoked(self):
        self.cli_assign("runner", "--deadline", "1s")
        time.sleep(1.2)
        waited = self.as_role("coordinator", "wait", "--timeout", "10")
        self.assertExit(waited, 4)
        result = self.as_role("coordinator", "revoke", "--file", self.text_file("Too slow.\n"))
        self.assertExit(result, 0)
        state = self.state()
        self.assertEqual(state.holder, "coordinator")
        self.assertEqual(state.current.allowed, ("planner", "runner"))
        late = self.cli_report("runner", "done", code=2)
        self.assertIn("the coordinator holds the turn, not the runner", late.stderr)
        self.cli_assign("runner")

    def test_revoked_worker_assigned_again(self):
        self.cli_assign("runner", "--deadline", "1s")
        revoked = self.open_label()
        self.assertExit(self.as_role("coordinator", "revoke"), 0)
        self.cli_assign("runner")
        current = self.open_label()
        self.assertNotEqual(revoked, current)
        before = self.tree()
        late = self.cli_report("runner", "done", code=2, assignment=revoked)
        self.assertIn("assignment %s is not open" % revoked, late.stderr)
        self.assertIn("the runner's open assignment is %s" % current, late.stderr)
        self.assertIn("bbrelay wait", late.stderr)
        self.assertEqual(before, self.tree())
        self.assertEqual(self.state().holder, "runner")
        self.assertEqual(self.state().open.label, current)
        self.cli_report("runner", "done", assignment=current)
        self.assertEqual(self.state().messages[-1].get("assignment"), current)

    def test_assignment_number_forms(self):
        self.cli_assign("runner")
        for value in ("abc", "0", "-3", "7a", ""):
            result = self.cli_report("runner", "done", code=2, assignment=value or " ")
            self.assertIn("--assignment", result.stderr)
        self.cli_report("runner", "done", assignment=str(int(self.open_label())))

    def test_revoke_without_an_open_assignment(self):
        result = self.as_role("coordinator", "revoke")
        self.assertExit(result, 2)
        self.assertIn("no assignment is open", result.stderr)

    def test_only_the_coordinator_revokes(self):
        self.cli_assign("runner")
        result = self.as_role("runner", "revoke")
        self.assertExit(result, 2)
        self.assertEqual(self.state().holder, "runner")


@NEEDS_GIT
class UnitHistoryTest(GroupTestCase):
    def test_history_of_a_unit_with_one_failed_round(self):
        repository = make_repository(self.root / "repo-a")
        self.unit_add("add-foo", "--repos", "repo-a")
        change = repository / "openspec" / "changes" / "add-foo"

        self.cli_assign("planner")
        change.mkdir(parents=True)
        (change / "proposal.md").write_text("Plan.\n", encoding="utf-8")
        self.cli_report("planner", "done")

        self.cli_assign("runner")
        git(repository, "switch", "-q", "-c", "add-foo")
        (repository / "foo.txt").write_text("foo, first try\n", encoding="utf-8")
        git(repository, "add", "-A")
        git(repository, "commit", "-q", "-m", "Add foo")
        first = git(repository, "rev-parse", "HEAD")
        self.cli_report("runner", "done")

        self.step("verifier", "fail")

        self.cli_assign("planner")
        (change / "proposal.md").write_text("Plan, revised.\n", encoding="utf-8")
        self.cli_report("planner", "done")

        self.cli_assign("runner")
        git(repository, "add", "-A")
        git(repository, "commit", "-q", "-m", "Update the add-foo plan")
        (repository / "foo.txt").write_text("foo, fixed\n", encoding="utf-8")
        git(repository, "commit", "-q", "-am", "Fix foo")
        second = git(repository, "rev-parse", "HEAD")
        self.cli_report("runner", "done")

        self.step("verifier", "pass")

        self.cli_assign("archiver")
        git(repository, "switch", "-q", "main")
        git(repository, "merge", "-q", "--no-ff", "-m", "Merge add-foo", "add-foo")
        self.cli_report("archiver", "done")

        result = self.run_cli("log", "--unit", "add-foo")
        self.assertExit(result, 0)
        lines = result.stdout.splitlines()
        self.assertTrue(lines[0].startswith("Unit add-foo: archived;"), lines[0])
        steps = [line.split()[2:5] for line in lines[1:]]
        self.assertEqual([step[:3] for step in steps], [
            ["coordinator", "assign", "to"], ["planner", "report", "done"],
            ["coordinator", "assign", "to"], ["runner", "report", "done,"],
            ["coordinator", "assign", "to"], ["verifier", "report", "fail"],
            ["coordinator", "assign", "to"], ["planner", "report", "done"],
            ["coordinator", "assign", "to"], ["runner", "report", "done,"],
            ["coordinator", "assign", "to"], ["verifier", "report", "pass"],
            ["coordinator", "assign", "to"], ["archiver", "report", "done"],
        ])
        assigned = [line.split()[-1] for line in lines[1:] if " assign " in line]
        self.assertEqual(assigned, ["planner", "runner", "verifier", "planner", "runner",
                                    "verifier", "archiver"])
        runs = [line for line in lines if " runner " in line and " report " in line]
        self.assertIn("commits repo-a %s" % first, runs[0])
        self.assertIn("commits repo-a %s" % second, runs[1])
        numbers = [int(line.split()[0]) for line in lines[1:]]
        self.assertEqual(numbers, sorted(numbers))

    def test_unknown_unit(self):
        result = self.run_cli("log", "--unit", "missing")
        self.assertExit(result, 2)


if __name__ == "__main__":
    unittest.main()
