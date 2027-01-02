"""Task 2.4: registration, session tokens, heartbeats, leave and release."""

import os
import pty
import select
import subprocess
import sys
import time
import unittest

from .support import BIN, BoardTestCase, bbrelay, clean_environment, python_snippet

JOINER = """
import os, sys, time
from pathlib import Path
os.chdir(sys.argv[1])
start = Path(sys.argv[2])
while not start.exists():
    time.sleep(0.0005)
sys.stdout = open(os.devnull, "w")
sys.exit(bbrelay.main(["join", "runner", "--harness", sys.argv[3]]))
"""


class OneSessionPerRoleTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def test_second_coordinator(self):
        self.join("coordinator", harness="codex")
        before = self.board.registration_path("coordinator").read_bytes()
        result = self.run_cli("join", "coordinator", "--harness", "pi")
        self.assertExit(result, 2)
        self.assertIn("codex", result.stderr)
        self.assertIn("heartbeat", result.stderr)
        self.assertIn("token", result.stderr)
        self.assertEqual(before, self.board.registration_path("coordinator").read_bytes())

    def test_concurrent_joins(self):
        script = python_snippet(JOINER)
        for attempt in range(20):
            start = self.temporary / ("start-%d" % attempt)
            processes = [
                subprocess.Popen(script + [str(self.root), str(start), harness],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                for harness in ("codex", "pi")
            ]
            time.sleep(0.4)
            start.touch()
            codes = sorted(process.wait(timeout=60) for process in processes)
            for process in processes:
                process.stdout.close()
                process.stderr.close()
            self.assertEqual(codes, [0, 2], "attempt %d" % attempt)
            registration = bbrelay.read_registration(self.board, "runner")
            self.assertIn(registration["harness"], ("codex", "pi"))
            bbrelay.remove_registration(self.board, "runner")

    def test_unknown_role(self):
        result = self.run_cli("join", "reviewer", "--harness", "pi")
        self.assertExit(result, 2)
        for role in bbrelay.ROLES:
            self.assertIn(role, result.stderr)
        self.assertEqual(list(self.board.roles.iterdir()), [])

    def test_leave_is_not_a_role(self):
        before = self.tree()
        for arguments in (("join", "leave", "--harness", "pi"), ("release", "leave")):
            with self.subTest(arguments=arguments):
                result = self.run_cli(*arguments)
                self.assertExit(result, 2)
                for role in bbrelay.ROLES:
                    self.assertIn(role, result.stderr)
        self.assertEqual(before, self.tree())
        self.assertEqual(list(self.board.roles.iterdir()), [])

    def test_join_wait_instruction_matches_recorded_harness(self):
        for harness in ("codex", "rovodev", "mistral-vibe"):
            with self.subTest(harness=harness):
                result = self.run_cli("join", "runner", "--harness", harness)
                self.assertExit(result, 0)
                token = next(line.split(": ", 1)[1] for line in result.stdout.splitlines()
                             if line.startswith("Session token: "))
                registration = bbrelay.read_registration(self.board, "runner")
                self.assertEqual(registration["harness"], harness)
                self.assertIn("Wait for your turn. %s"
                              % bbrelay.wait_instruction(registration["harness"], "runner", token),
                              result.stdout)
                self.assertIn(bbrelay.WAIT_RESULTS, result.stdout)
                self.assertExit(self.run_cli("leave", "--as", "runner:" + token), 0)


class SessionTokenTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def test_token_is_stored_as_a_digest(self):
        token = self.join("runner")
        stored = self.board.registration_path("runner").read_text(encoding="utf-8")
        self.assertNotIn(token, stored)
        self.assertIn(bbrelay.token_digest(token), stored)

    def test_wrong_token(self):
        token = self.join("runner")
        before = self.tree()
        for arguments in (("leave", "--as", "runner:" + "0" * 32),
                          ("wait", "--as", "runner:" + "0" * 32, "--timeout", "0")):
            result = self.run_cli(*arguments)
            self.assertExit(result, 2)
            self.assertIn("token does not match", result.stderr)
            self.assertNotIn(token[:6], result.stderr)
        self.assertEqual(before, self.tree())

    def test_unregistered_role(self):
        result = self.run_cli("leave", "--as", "planner:abc")
        self.assertExit(result, 2)
        self.assertIn("not registered", result.stderr)

    def test_malformed_session_value(self):
        for value in ("runner", "runner:", "boss:abc"):
            result = self.run_cli("leave", "--as", value)
            self.assertExit(result, 2)


class HeartbeatTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def age(self, role):
        return bbrelay.heartbeat_age(self.board, role)

    def test_session_command_records_a_heartbeat(self):
        token = self.join("runner")
        old = time.time() - 300
        os.utime(str(self.board.heartbeat_path("runner")), (old, old))
        self.assertGreater(self.age("runner"), 250)
        self.assertExit(self.run_cli("wait", "--as", "runner:" + token, "--timeout", "0"), 3)
        self.assertLess(self.age("runner"), 60)

    def test_worker_blocked_in_wait_keeps_a_fresh_heartbeat(self):
        token = self.join("runner")
        waiter = subprocess.Popen(
            python_snippet("""
                import os, sys
                os.chdir(sys.argv[1])
                bbrelay.HEARTBEAT_INTERVAL = 0.5
                sys.exit(bbrelay.main(["wait", "--as", sys.argv[2], "--timeout", "4"]))
                """) + [str(self.root), "runner:" + token],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            time.sleep(1.0)
            old = time.time() - 300
            os.utime(str(self.board.heartbeat_path("runner")), (old, old))
            time.sleep(1.5)
            self.assertLess(self.age("runner"), 60)
            status = self.run_cli("status")
            self.assertRegex(status.stdout, r"runner\s+claude-code\s+token \w+\.\.\.\s+"
                                            r"heartbeat \d+ s ago")
        finally:
            stdout, stderr = waiter.communicate(timeout=30)
        self.assertEqual(waiter.returncode, 3, stderr)


class LeaveAndReleaseTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def log_kinds(self):
        return [(message.kind, message.sender, message.get("role"))
                for message in bbrelay.snapshot(self.board).messages]

    def test_leave_removes_the_own_registration(self):
        token = self.join("planner")
        result = self.run_cli("leave", "--as", "planner:" + token)
        self.assertExit(result, 0)
        self.assertIsNone(bbrelay.read_registration(self.board, "planner"))
        self.assertFalse(self.board.heartbeat_path("planner").exists())
        self.assertEqual(self.log_kinds(), [("leave", "planner", None)])
        self.join("planner", harness="pi")

    def release_at_terminal(self, role, answer):
        pid, descriptor = pty.fork()
        if pid == 0:
            os.chdir(str(self.root))
            os.execve(sys.executable, [sys.executable, "-I", str(BIN), "release", role],
                      clean_environment())
        output = b""
        answered = False
        deadline = time.time() + 30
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

    def test_operator_frees_a_stale_coordinator(self):
        self.join("coordinator", harness="codex")
        code, output = self.release_at_terminal("coordinator", "coordinator")
        self.assertEqual(code, 0, output)
        self.assertIsNone(bbrelay.read_registration(self.board, "coordinator"))
        self.assertEqual(self.log_kinds(), [("release", "operator", "coordinator")])
        self.join("coordinator", harness="pi")

    def test_wrong_confirmation_changes_nothing(self):
        self.join("coordinator", harness="codex")
        before = self.tree()
        code, output = self.release_at_terminal("coordinator", "runner")
        self.assertEqual(code, 2, output)
        self.assertEqual(before, self.tree())

    def test_release_from_a_harness_tool_call(self):
        self.join("runner")
        before = self.tree()
        result = self.run_cli("release", "runner", stdin="runner\n")
        self.assertExit(result, 2)
        self.assertIn("interactive terminal", result.stderr)
        self.assertEqual(before, self.tree())


class WorkingHeartbeatTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def test_heartbeat_refreshes_alive_without_creating_note(self):
        token = self.join("runner")
        old = time.time() - 300
        os.utime(str(self.board.heartbeat_path("runner")), (old, old))
        self.assertGreater(bbrelay.heartbeat_age(self.board, "runner"), 250)
        result = self.run_cli("heartbeat", "--as", "runner:" + token)
        self.assertExit(result, 0)
        self.assertIn("Heartbeat recorded for runner.", result.stdout)
        self.assertLess(bbrelay.heartbeat_age(self.board, "runner"), 60)
        self.assertFalse((self.board.roles / "runner.note").exists())

    def test_heartbeat_with_note_trims_and_preserves_when_omitted(self):
        token = self.join("runner")
        old = time.time() - 300
        os.utime(str(self.board.heartbeat_path("runner")), (old, old))
        result = self.run_cli("heartbeat", "--as", "runner:" + token,
                              "--note", "  running test suite  ")
        self.assertExit(result, 0)
        self.assertIn("Heartbeat recorded for runner: running test suite.", result.stdout)
        self.assertLess(bbrelay.heartbeat_age(self.board, "runner"), 60)
        self.assertEqual((self.board.roles / "runner.note").read_text(encoding="utf-8"),
                         "running test suite\n")
        os.utime(str(self.board.heartbeat_path("runner")), (old, old))
        again = self.run_cli("heartbeat", "--as", "runner:" + token)
        self.assertExit(again, 0)
        self.assertIn("Heartbeat recorded for runner.", again.stdout)
        self.assertLess(bbrelay.heartbeat_age(self.board, "runner"), 60)
        self.assertEqual((self.board.roles / "runner.note").read_text(encoding="utf-8"),
                         "running test suite\n")

    def test_invalid_notes_refused_without_touching_alive_or_note(self):
        token = self.join("runner")
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + token,
                                     "--note", "initial note"), 0)
        old = time.time() - 300
        os.utime(str(self.board.heartbeat_path("runner")), (old, old))
        before_mtime = self.board.heartbeat_path("runner").stat().st_mtime
        bad_notes = ("", "   ", "line1\nline2", "a\rb", "a\tb", "bell\x07", "x" * 201)
        for bad in bad_notes:
            with self.subTest(bad=bad):
                result = self.run_cli("heartbeat", "--as", "runner:" + token, "--note", bad)
                self.assertExit(result, 2)
                self.assertIn("--note", result.stderr)
                self.assertEqual(self.board.heartbeat_path("runner").stat().st_mtime, before_mtime)
                self.assertEqual((self.board.roles / "runner.note").read_text(encoding="utf-8"),
                                 "initial note\n")

    def test_heartbeat_wrong_token_and_unregistered_role(self):
        self.join("runner")
        before = self.tree()
        wrong = self.run_cli("heartbeat", "--as", "runner:" + "0" * 32, "--note", "ok")
        self.assertExit(wrong, 2)
        self.assertIn("token does not match", wrong.stderr)
        unreg = self.run_cli("heartbeat", "--as", "planner:abc", "--note", "ok")
        self.assertExit(unreg, 2)
        self.assertIn("not registered", unreg.stderr)
        self.assertEqual(before, self.tree())

    def test_note_cleared_on_lifecycle_events_and_kept_on_refused_report(self):
        coordinator = self.join("coordinator")
        runner = self.join("runner")
        self.add_unit("add-foo", 1, planned=True)
        note_file = self.board.roles / "runner.note"

        # Accepted report clears note; refused report keeps note.
        assignment = self.assign("runner")
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + runner,
                                     "--note", "implementing"), 0)
        self.assertTrue(note_file.exists())
        refused = self.run_cli("report", "pass", "--file", "-", "--as", "runner:" + runner,
                               "--assignment", "%06d" % assignment, stdin="bad outcome\n")
        self.assertExit(refused, 2)
        self.assertTrue(note_file.exists())
        accepted = self.run_cli("report", "blocked", "--file", "-", "--as", "runner:" + runner,
                                "--assignment", "%06d" % assignment, stdin="question\n")
        self.assertExit(accepted, 0)
        self.assertFalse(note_file.exists())

        # Revoke clears note.
        self.assign("runner")
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + runner,
                                     "--note", "slow step"), 0)
        self.assertTrue(note_file.exists())
        self.assertExit(self.run_cli("revoke", "--as", "coordinator:" + coordinator), 0)
        self.assertFalse(note_file.exists())

        # Leave clears note.
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + runner,
                                     "--note", "leaving soon"), 0)
        self.assertExit(self.run_cli("leave", "--as", "runner:" + runner), 0)
        self.assertFalse(note_file.exists())

        # Join clears leftover note.
        note_file.write_text("stale leftover\n", encoding="utf-8")
        runner = self.join("runner")
        self.assertFalse(note_file.exists())

        # remove_registration (release path) clears note.
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + runner,
                                     "--note", "before release"), 0)
        bbrelay.remove_registration(self.board, "runner")
        self.assertFalse(note_file.exists())

        # unit abandon closing an open assignment clears worker note.
        runner = self.join("runner")
        self.assign("runner")
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + runner,
                                     "--note", "before abandon"), 0)
        self.assertTrue(note_file.exists())
        pid, descriptor = pty.fork()
        if pid == 0:
            os.chdir(str(self.root))
            os.execve(sys.executable, [sys.executable, "-I", str(BIN),
                                       "unit", "abandon", "add-foo"],
                      clean_environment())
        output = b""
        answered = False
        deadline = time.time() + 30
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
                os.write(descriptor, b"add-foo\n")
                answered = True
        _, status = os.waitpid(pid, 0)
        os.close(descriptor)
        self.assertEqual(os.WEXITSTATUS(status), 0, output.decode("utf-8", "replace"))
        self.assertFalse(note_file.exists())


if __name__ == "__main__":
    unittest.main()
