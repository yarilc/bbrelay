"""Task 5.3: the frontier, the round limit, and the operator's resume and abandon."""

import unittest

from .support import (NEEDS_GIT, GroupTestCase, bbrelay, git, make_repository,
                      run_at_terminal)

WORKERS = bbrelay.WORKERS


class FrontierTableTest(GroupTestCase):
    """Every row of the D10 table: at the frontier, one back, and one past it."""

    def assertFrontier(self, frontier):
        allowed = WORKERS[:WORKERS.index(frontier) + 1]
        state = self.state()
        self.assertEqual(state.current.allowed, allowed)
        for role in WORKERS:
            if role in allowed:
                bbrelay.check_assignment(state, "coordinator", role)
            else:
                with self.assertRaises(bbrelay.Refusal) as caught:
                    bbrelay.check_assignment(state, "coordinator", role)
                self.assertIn("Allowed: %s." % ", ".join(allowed), str(caught.exception))
        past = WORKERS.index(frontier) + 1
        if past < len(WORKERS):
            before = self.tree()
            result = self.cli_assign(WORKERS[past], code=2)
            self.assertIn("Allowed: %s." % ", ".join(allowed), result.stderr)
            self.assertEqual(before, self.tree())

    def test_unit_added_without_planned(self):
        self.unit_add("add-foo")
        self.assertFrontier("planner")
        self.cli_assign("planner")

    def test_unit_added_with_planned(self):
        self.unit_add("add-foo", "--planned")
        self.assertFrontier("runner")
        self.cli_assign("planner")

    def test_any_assignment_sets_the_assigned_role(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.step("verifier", "pass")
        self.assertFrontier("archiver")
        self.cli_assign("planner")
        self.as_role("coordinator", "revoke")
        self.assertFrontier("planner")

    def test_planner_done(self):
        self.unit_add("add-foo")
        self.step("planner", "done")
        self.assertFrontier("runner")
        self.cli_assign("planner")

    def test_runner_done(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.assertFrontier("verifier")
        self.cli_assign("runner")

    def test_verifier_pass(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.step("verifier", "pass")
        self.assertFrontier("archiver")
        self.cli_assign("verifier")

    def test_verifier_fail(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.step("verifier", "fail")
        self.assertFrontier("runner")
        self.cli_assign("planner")

    def test_blocked_report_leaves_the_frontier(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.step("verifier", "blocked")
        self.assertFrontier("verifier")
        self.cli_assign("verifier")

    def test_revocation_leaves_the_frontier(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.cli_assign("verifier")
        self.assertExit(self.as_role("coordinator", "revoke"), 0)
        self.assertFrontier("verifier")
        self.cli_assign("verifier")

    def test_archiver_done(self):
        self.unit_add("add-foo", "--planned")
        self.unit_add("fix-bar")
        for role, outcome in (("runner", "done"), ("verifier", "pass"), ("archiver", "done")):
            self.step(role, outcome)
        state = self.state()
        self.assertEqual(state.unit_by_name["add-foo"].status, "archived")
        self.assertEqual(state.current.name, "fix-bar")
        self.assertFrontier("planner")


class EnforcedTransitionsTest(GroupTestCase):
    def test_skipping_the_verification(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        before = self.tree()
        result = self.cli_assign("archiver", code=2)
        self.assertIn("Allowed: planner, runner, verifier.", result.stderr)
        self.assertEqual(before, self.tree())

    def test_going_back_after_a_pass(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.step("verifier", "pass")
        self.cli_assign("runner")
        self.cli_report("runner", "done")
        self.cli_assign("archiver", code=2)
        self.step("verifier", "pass")
        self.cli_assign("archiver")

    def test_blocked_archiver(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.step("verifier", "pass")
        self.step("archiver", "blocked")
        self.cli_assign("runner")
        self.cli_report("runner", "done")
        self.cli_assign("archiver", code=2)
        self.step("verifier", "pass")
        self.cli_assign("archiver")

    def test_fail_followed_by_a_direct_runner_assignment(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.step("verifier", "fail")
        self.cli_assign("verifier", code=2)
        self.cli_assign("runner")

    def test_start_of_an_unplanned_unit(self):
        self.unit_add("add-foo")
        for role in ("runner", "verifier", "archiver"):
            self.cli_assign(role, code=2)
        self.cli_assign("planner")

    def test_start_of_a_planned_unit(self):
        self.unit_add("add-foo", "--planned")
        self.assertEqual(self.allowed(), ("planner", "runner"))
        self.cli_assign("runner")

    def test_forward_steps(self):
        self.unit_add("add-foo")
        self.step("planner", "done")
        self.assertEqual(self.allowed()[-1], "runner")
        self.step("runner", "done")
        self.assertEqual(self.allowed()[-1], "verifier")
        self.step("verifier", "pass")
        self.assertEqual(self.allowed()[-1], "archiver")

    def test_blocked_worker(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "blocked")
        self.cli_assign("verifier", code=2)
        self.assertEqual(self.allowed(), ("planner", "runner"))
        self.cli_assign("planner")

    def test_status_names_the_next_roles(self):
        self.unit_add("add-foo", "--planned")
        self.step("runner", "done")
        self.assertIn("Next assignment: planner, runner, verifier", self.run_cli("status").stdout)


class RoundLimitTest(GroupTestCase):
    def fail_rounds(self, count):
        for _ in range(count):
            self.step("runner", "done")
            self.step("verifier", "fail")

    def test_fifth_failure(self):
        self.unit_add("add-foo", "--planned")
        self.fail_rounds(4)
        self.assertFalse(self.state().current.escalated)
        self.fail_rounds(1)
        output = self.run_cli("status").stdout
        self.assertIn("rounds used: 5 of 5, escalated", output)
        self.assertIn("bbrelay unit resume add-foo", output)
        result = self.cli_assign("planner", code=2)
        self.assertIn("unit resume", result.stderr)
        self.assertIn("unit abandon", result.stderr)

    def test_resume_after_escalation(self):
        self.unit_add("add-foo", "--planned")
        self.fail_rounds(5)
        code, output = run_at_terminal(("unit", "resume", "add-foo"), self.root, "add-foo")
        self.assertEqual(code, 0, output)
        self.assertEqual([message.kind for message in self.state().messages][-1], "resume")
        self.cli_assign("planner")
        self.cli_report("planner", "done")
        self.fail_rounds(4)
        self.assertFalse(self.state().current.escalated)
        self.fail_rounds(1)
        self.assertTrue(self.state().current.escalated)
        self.assertIn("rounds used: 10 of 10, escalated", self.run_cli("status").stdout)

    def test_resume_of_a_unit_that_is_not_escalated(self):
        self.unit_add("add-foo")
        code, output = run_at_terminal(("unit", "resume", "add-foo"), self.root, "add-foo")
        self.assertEqual(code, 2, output)
        self.assertIn("not escalated", output)


class OperatorAbandonTest(GroupTestCase):
    @NEEDS_GIT
    def test_abandon(self):
        repository = make_repository(self.root / "repo-a")
        git(repository, "switch", "-q", "-c", "add-foo")
        (repository / "foo.txt").write_text("work in progress\n", encoding="utf-8")
        git(repository, "add", "foo.txt")
        git(repository, "commit", "-q", "-m", "Start foo")
        branch = git(repository, "rev-parse", "add-foo")
        self.unit_add("add-foo", "--repos", "repo-a", "--planned")
        self.unit_add("fix-bar")
        self.cli_assign("runner")
        code, output = run_at_terminal(("unit", "abandon", "add-foo"), self.root, "add-foo")
        self.assertEqual(code, 0, output)
        self.assertIn("The current unit is now fix-bar.", output)
        state = self.state()
        self.assertEqual(state.unit_by_name["add-foo"].status, "abandoned")
        self.assertEqual(state.current.name, "fix-bar")
        self.assertIsNone(state.open)
        self.assertEqual(git(repository, "rev-parse", "add-foo"), branch)
        self.cli_report("runner", "done", code=2)

    def test_abandon_a_queued_unit(self):
        # Task 10.3: abandoning a queued unit drops it from the queue (design D9).
        self.unit_add("add-foo", "--planned")
        self.unit_add("fix-bar")
        self.cli_assign("runner")
        before = self.state()
        opened, allowed = before.open.label, before.current.allowed
        code, output = run_at_terminal(("unit", "abandon", "fix-bar"), self.root, "fix-bar")
        self.assertEqual(code, 0, output)
        self.assertIn("The current unit is now add-foo.", output)
        state = self.state()
        self.assertEqual(state.unit_by_name["fix-bar"].status, "abandoned")
        self.assertEqual(state.current.name, "add-foo")
        self.assertEqual(state.holder, "runner")
        self.assertEqual(state.open.label, opened)
        self.assertEqual(state.current.allowed, allowed)
        self.assertIn("Queue: empty", self.run_cli("status").stdout)
        self.cli_report("runner", "done")
        self.assertEqual(self.allowed(), WORKERS[:3])

    def test_wrong_confirmation_changes_nothing(self):
        self.unit_add("add-foo")
        before = self.tree()
        code, output = run_at_terminal(("unit", "abandon", "add-foo"), self.root, "fix-bar")
        self.assertEqual(code, 2, output)
        self.assertEqual(before, self.tree())

    def test_without_a_terminal(self):
        self.unit_add("add-foo", "--planned")
        for _ in range(5):
            self.step("runner", "done")
            self.step("verifier", "fail")
        before = self.tree()
        for command in ("resume", "abandon"):
            result = self.run_cli("unit", command, "add-foo", stdin="add-foo\n")
            self.assertExit(result, 2)
            self.assertIn("interactive terminal", result.stderr)
        self.assertEqual(before, self.tree())

    def test_unknown_or_closed_unit(self):
        self.unit_add("add-foo", "--planned")
        code, output = run_at_terminal(("unit", "abandon", "missing"), self.root, "missing")
        self.assertEqual(code, 2, output)
        for role, outcome in (("runner", "done"), ("verifier", "pass"), ("archiver", "done")):
            self.step(role, outcome)
        code, output = run_at_terminal(("unit", "abandon", "add-foo"), self.root, "add-foo")
        self.assertEqual(code, 2, output)
        self.assertIn("already archived", output)


if __name__ == "__main__":
    unittest.main()
