"""Task 5.1: `unit add`, the queue and the current unit."""

import json
import unittest

from .support import NEEDS_GIT, GroupTestCase, make_repository


class UnitQueueTest(GroupTestCase):
    def test_two_units_queued(self):
        self.unit_add("add-foo")
        self.unit_add("fix-bar")
        output = self.run_cli("status").stdout
        self.assertIn("Current unit: add-foo (stage: not started", output)
        self.assertIn("Queue: fix-bar", output)
        self.assertEqual([unit.name for unit in self.state().units], ["add-foo", "fix-bar"])

    def test_unit_file_records_the_options(self):
        self.as_role("coordinator", "unit", "add", "fix-bar", "--file", "-", "--base", "develop",
                     "--planned", stdin="Fix the bar.\n")
        description = json.loads((self.board.units / "0001.json").read_text(encoding="utf-8"))
        self.assertEqual(description["name"], "fix-bar")
        self.assertEqual(description["base"], "develop")
        self.assertIs(description["planned"], True)
        self.assertEqual(description["repos"], [])
        self.assertEqual(description["brief"], "Fix the bar.\n")
        self.assertIn("added", description)

    def test_invalid_or_duplicate_name(self):
        self.unit_add("add-foo")
        before = self.tree()
        for name in ("Add_Foo", "add--foo", "-add", "add-foo-", "1-add", "add foo", "add-foo"):
            result = self.as_role("coordinator", "unit", "add", name, "--file", self.text_file())
            self.assertExit(result, 2)
            if name == "Add_Foo":
                self.assertIn("the name of the unit's OpenSpec change when it has one",
                              result.stderr)
        self.assertEqual(before, self.tree())

    def test_only_the_coordinator_queues_units(self):
        before = self.tree()
        result = self.as_role("runner", "unit", "add", "add-foo", "--file", self.text_file())
        self.assertExit(result, 2)
        self.assertIn("only the coordinator queues units", result.stderr)
        self.assertEqual(before, self.tree())

    def test_missing_brief(self):
        result = self.as_role("coordinator", "unit", "add", "add-foo", "--file",
                              str(self.temporary / "missing.md"))
        self.assertExit(result, 2)
        self.assertEqual(list(self.board.units.iterdir()), [])

    def test_repository_that_is_not_a_git_checkout(self):
        (self.root / "notes").mkdir()
        for value, named in (("notes", "notes"), ("missing", "missing"),
                             ("../elsewhere", "../elsewhere"), ("/abs", "/abs"),
                             ("notes,notes", "notes")):
            result = self.as_role("coordinator", "unit", "add", "add-foo", "--file",
                                  self.text_file(), "--repos", value)
            self.assertExit(result, 2)
            self.assertIn(named, result.stderr)
        self.assertEqual(list(self.board.units.iterdir()), [])

    @NEEDS_GIT
    def test_repositories_must_be_working_tree_tops(self):
        make_repository(self.root / "repo-a")
        (self.root / "repo-a" / "src").mkdir()
        result = self.as_role("coordinator", "unit", "add", "add-foo", "--file",
                              self.text_file(), "--repos", "repo-a/src")
        self.assertExit(result, 2)
        self.assertIn("repo-a/src", result.stderr)
        make_repository(self.root / "repo-b")
        self.unit_add("add-foo", "--repos", "repo-a, ./repo-b")
        self.assertEqual(self.state().current.repos, ["repo-a", "repo-b"])


class OneUnitInProgressTest(GroupTestCase):
    def test_unit_archived(self):
        self.unit_add("add-foo")
        self.unit_add("fix-bar")
        for role, outcome in (("planner", "done"), ("runner", "done"),
                              ("verifier", "pass"), ("archiver", "done")):
            self.step(role, outcome)
        state = self.state()
        self.assertEqual(state.unit_by_name["add-foo"].status, "archived")
        self.assertEqual(state.current.name, "fix-bar")
        self.assertIsNone(state.open)
        output = self.run_cli("status").stdout
        self.assertIn("Current unit: fix-bar (stage: not started", output)
        self.assertIn("Next assignment: planner", output)
        self.assertIn("Queue: empty", output)

    def test_assignments_apply_to_the_current_unit(self):
        self.unit_add("add-foo")
        self.unit_add("fix-bar")
        self.cli_assign("planner")
        self.assertEqual(self.state().open.get("unit"), "add-foo")

    def test_no_unit_queued(self):
        result = self.cli_assign("planner", code=2)
        self.assertIn("bbrelay unit add", result.stderr)


if __name__ == "__main__":
    unittest.main()
