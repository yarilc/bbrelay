"""Task 2.5: the single turn token and `status`."""

import time
import unittest

from .support import BoardTestCase, bbrelay


class SingleTurnTokenTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()
        self.add_unit("add-foo", 1)

    def holder(self):
        return bbrelay.derive(self.board).holder

    def test_turn_follows_assignments_reports_and_revocations(self):
        self.assertEqual(self.holder(), "coordinator")
        first = self.assign("planner")
        self.assertEqual(self.holder(), "planner")
        self.report("planner", "done", first)
        self.assertEqual(self.holder(), "coordinator")
        second = self.assign("runner")
        self.assertEqual(self.holder(), "runner")
        self.publish("revoke", "coordinator", to="runner", unit="add-foo",
                     assignment="%06d" % second)
        self.assertEqual(self.holder(), "coordinator")

    def test_operator_events_do_not_move_the_turn(self):
        self.assign("runner")
        self.publish("release", "operator", role="planner")
        self.publish("leave", "verifier")
        self.assertEqual(self.holder(), "runner")

    def test_assignment_while_a_worker_works(self):
        self.assign("runner")
        before = self.tree()
        with self.assertRaises(bbrelay.Refusal) as caught:
            bbrelay.publish(self.board, bbrelay.message_fields(
                "assign", "coordinator", to="verifier", unit="add-foo"),
                check=bbrelay.require_turn("coordinator"))
        self.assertIn("the runner holds the turn", str(caught.exception))
        self.assertEqual(before, self.tree())

    def test_report_out_of_turn(self):
        self.assign("runner")
        before = self.tree()
        with self.assertRaises(bbrelay.Refusal):
            bbrelay.publish(self.board, bbrelay.message_fields(
                "report", "planner", outcome="done", unit="add-foo"),
                check=bbrelay.require_turn("planner"))
        self.assertEqual(before, self.tree())

    def test_messages_written_out_of_turn_are_ignored(self):
        assignment = self.assign("runner")
        self.report("planner", "done", assignment)
        self.publish("assign", "coordinator", to="verifier", unit="add-foo")
        state = bbrelay.derive(self.board)
        self.assertEqual(state.holder, "runner")
        self.assertEqual(len(state.ignored), 2)
        result = self.run_cli("status")
        self.assertIn("000002.md: ignored", result.stdout)
        self.assertIn("000003.md: ignored", result.stdout)


class BoardStatusTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def test_status_during_a_runner_turn(self):
        harnesses = ("claude-code", "codex", "opencode", "pi", "rovodev")
        for role, harness in zip(bbrelay.ROLES, harnesses):
            self.join(role, harness=harness)
        self.add_unit("add-foo", 1)
        self.add_unit("fix-bar", 2)
        planning = self.assign("planner")
        self.report("planner", "done", planning)
        deadline = bbrelay.iso(time.time() + 90 * 60)
        self.assign("runner", deadline=deadline)
        result = self.run_cli("status")
        self.assertExit(result, 0)
        output = result.stdout
        self.assertIn("Turn: runner (assignment 000003 on add-foo)", output)
        self.assertIn("Current unit: add-foo (stage: runner working, rounds used: 0 of 5)",
                      output)
        self.assertIn("Deadline: %s for the runner (in " % deadline, output)
        self.assertIn("Queue: fix-bar", output)
        for role, harness in zip(bbrelay.ROLES, harnesses):
            self.assertRegex(output, r"%s\s+%s\s+token \w+\.\.\.\s+heartbeat \d+ s ago"
                             % (role, harness))

    def test_rounds_and_escalation_are_shown(self):
        self.add_unit("add-foo", 1)
        for _ in range(5):
            run = self.assign("runner")
            self.report("runner", "done", run)
            check = self.assign("verifier")
            self.report("verifier", "fail", check)
        output = self.run_cli("status").stdout
        self.assertIn("stage: verifier fail, rounds used: 5 of 5, escalated", output)

    def test_foreign_file_in_the_log(self):
        (self.board.log / "000001.md").write_text("not a message\n", encoding="utf-8")
        (self.board.log / "scratch.txt").write_text("x\n", encoding="utf-8")
        result = self.run_cli("status")
        self.assertExit(result, 0)
        self.assertIn("Not written by bbrelay", result.stdout)
        self.assertIn("log/000001.md: no blank line after the header", result.stdout)
        self.assertIn("log/scratch.txt: not a message file name", result.stdout)

    def test_empty_board(self):
        output = self.run_cli("status").stdout
        self.assertIn("Turn: coordinator", output)
        self.assertIn("Current unit: none", output)
        self.assertIn("Queue: empty", output)

    def test_status_shows_active_heartbeat_note_and_ignores_malformed(self):
        token = self.join("runner", harness="codex")
        without = self.run_cli("status").stdout
        self.assertNotIn("note:", without)
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + token,
                                     "--note", "building Rocky Linux 9 check"), 0)
        with_note = self.run_cli("status").stdout
        self.assertRegex(
            with_note,
            r"runner\s+codex\s+token \w+\.\.\.\s+heartbeat \d+ s ago  "
            r"note: building Rocky Linux 9 check")
        # Malformed or empty .note files are safely ignored.
        note_path = self.board.roles / "runner.note"
        for raw in (b"", b"   \n", b"bad\x07note\n", b"\xff\xfe"):
            with self.subTest(raw=raw):
                note_path.write_bytes(raw)
                result = self.run_cli("status")
                self.assertExit(result, 0)
                self.assertNotIn("note:", result.stdout)


if __name__ == "__main__":
    unittest.main()
