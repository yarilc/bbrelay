"""Task 3.1: the blocking `wait`."""

import os
import subprocess
import sys
import time
import unittest

from .support import BIN, BoardTestCase, bbrelay, clean_environment, python_snippet

LINUX = sys.platform.startswith("linux")

REPORTER = """
import sys, time
from pathlib import Path
board = bbrelay.Board(Path(sys.argv[1]))
fields = bbrelay.message_fields("report", "runner", outcome="done", unit="add-foo",
                                assignment=sys.argv[2])
print("%.6f" % time.time(), flush=True)
bbrelay.publish(board, fields, "Runner report from another process.\\n")
"""


class WaitTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()
        self.add_unit("add-foo", 1)
        self.coordinator = self.join("coordinator")
        self.runner = self.join("runner", harness="codex")

    def start_wait(self, role, token, timeout, **environment):
        return subprocess.Popen(
            [sys.executable, "-I", str(BIN), "wait", "--as", "%s:%s" % (role, token),
             "--timeout", str(timeout)],
            cwd=str(self.root), env=clean_environment(**environment),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def report_from_another_process(self, assignment):
        result = subprocess.run(
            python_snippet(REPORTER) + [str(self.root), "%06d" % assignment],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return float(result.stdout.strip())

    def blocked_report_latency(self, **environment):
        assignment = self.assign("runner")
        waiter = self.start_wait("coordinator", self.coordinator, 60, **environment)
        time.sleep(1.5)
        self.assertIsNone(waiter.poll(), "wait returned before the report")
        published = self.report_from_another_process(assignment)
        stdout, stderr = waiter.communicate(timeout=30)
        returned = time.time()
        self.assertEqual(waiter.returncode, 0, stderr)
        self.assertIn("done report from the runner on add-foo", stdout)
        self.assertIn("Runner report from another process.", stdout)
        return returned - published

    def test_open_assignment_returns_at_once(self):
        self.assign("runner", body="Implement add-foo.\n")
        started = time.time()
        result = self.run_cli("wait", "--as", "runner:" + self.runner, "--timeout", "30")
        self.assertExit(result, 0)
        self.assertLess(time.time() - started, 5)
        self.assertIn("Your turn: message 000001, assignment for the runner on add-foo.",
                      result.stdout)
        self.assertIn("Implement add-foo.", result.stdout)

    @unittest.skipUnless(LINUX, "inotify exists only on Linux")
    def test_report_from_another_process_returns_within_one_second(self):
        self.assertTrue(bbrelay.Watcher(self.board.log).active, "inotify is not available")
        self.assertLess(self.blocked_report_latency(), 1.0)

    def test_report_without_inotify_returns_within_five_seconds(self):
        self.assertLess(self.blocked_report_latency(BBRELAY_NO_INOTIFY="1"), 5.0)

    def test_idle_timeout_exits_3_with_one_line(self):
        result = self.run_cli("wait", "--as", "runner:" + self.runner, "--timeout", "1")
        self.assertExit(result, 3)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertIn("run the same bbrelay wait command again", result.stdout)

    def test_expired_deadline_exits_4_for_the_coordinator(self):
        deadline = bbrelay.iso(time.time() + 2)
        self.assign("runner", deadline=deadline)
        started = time.time()
        result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                              "--timeout", "30")
        self.assertExit(result, 4)
        self.assertLess(time.time() - started, 10)
        self.assertIn("the runner's assignment on add-foo", result.stdout)
        self.assertIn(deadline, result.stdout)
        self.assertIn("`bbrelay revoke`", result.stdout)
        again = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                             "--timeout", "30")
        self.assertExit(again, 4)

    def test_wait_again_after_a_deadline_exits_4_at_once(self):
        self.assign("runner", deadline=bbrelay.iso(time.time() - 1))
        for _ in range(2):
            started = time.time()
            result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                                  "--timeout", "60")
            self.assertExit(result, 4)
            self.assertLess(time.time() - started, 10)
            self.assertIn("until a report or `bbrelay revoke` closes it", result.stdout)
            self.assertNotIn("wait again", result.stdout)

    def test_late_report_closes_an_expired_assignment(self):
        assignment = self.assign("runner", deadline=bbrelay.iso(time.time() - 1))
        self.assertExit(self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                                     "--timeout", "5"), 4)
        self.report("runner", "done", assignment)
        result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                              "--timeout", "5")
        self.assertExit(result, 0)
        self.assertIn("done report from the runner on add-foo", result.stdout)

    def test_deadline_does_not_wake_the_worker(self):
        self.assign("planner", deadline=bbrelay.iso(time.time() - 60))
        result = self.run_cli("wait", "--as", "runner:" + self.runner, "--timeout", "1")
        self.assertExit(result, 3)

    def test_coordinator_holding_the_turn_gets_the_last_report(self):
        result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                              "--timeout", "5")
        self.assertExit(result, 0)
        self.assertIn("no report or revocation for you yet", result.stdout)
        assignment = self.assign("runner")
        self.report("runner", "blocked", assignment, body="Which base branch?\n")
        result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                              "--timeout", "5")
        self.assertExit(result, 0)
        self.assertIn("blocked report from the runner on add-foo", result.stdout)
        self.assertIn("Which base branch?", result.stdout)

    def test_released_registration_ends_the_wait(self):
        waiter = self.start_wait("runner", self.runner, 30)
        time.sleep(1.0)
        bbrelay.remove_registration(self.board, "runner")
        stdout, stderr = waiter.communicate(timeout=30)
        self.assertEqual(waiter.returncode, 2, stdout + stderr)
        self.assertIn("registration changed while waiting", stderr)

    def test_leave_ends_the_own_wait(self):
        waiter = self.start_wait("runner", self.runner, 30)
        time.sleep(1.0)
        result = self.run_cli("leave", "--as", "runner:" + self.runner)
        self.assertExit(result, 0)
        left = time.time()
        stdout, stderr = waiter.communicate(timeout=30)
        self.assertEqual(waiter.returncode, 2, stdout + stderr)
        self.assertLess(time.time() - left, 5)
        self.assertIn("registration changed while waiting", stderr)

    def test_leave_ends_the_own_wait_without_inotify(self):
        waiter = self.start_wait("runner", self.runner, 30, BBRELAY_NO_INOTIFY="1")
        time.sleep(1.0)
        result = self.run_cli("leave", "--as", "runner:" + self.runner)
        self.assertExit(result, 0)
        left = time.time()
        stdout, stderr = waiter.communicate(timeout=30)
        self.assertEqual(waiter.returncode, 2, stdout + stderr)
        self.assertLess(time.time() - left, 5)
        self.assertIn("registration changed while waiting", stderr)

    def test_open_assignment_survives_a_leave(self):
        assignment = self.assign("runner", body="Implement add-foo.\n")
        self.assertExit(self.run_cli("leave", "--as", "runner:" + self.runner), 0)
        token = self.join("runner", harness="pi")
        result = self.run_cli("wait", "--as", "runner:" + token, "--timeout", "5")
        self.assertExit(result, 0)
        self.assertIn("Your turn: message %06d, assignment for the runner on add-foo."
                      % assignment, result.stdout)



class RoleCardTest(BoardTestCase):
    """Task 6.3: every delivery of `wait` ends with the caller's role card (design D8)."""

    def setUp(self):
        super().setUp()
        self.init_board()
        self.add_unit("add-foo", 1)
        self.tokens = {role: self.join(role, harness="opencode") for role in bbrelay.ROLES}

    def wait(self, role, code=0):
        result = self.run_cli("wait", "--as", "%s:%s" % (role, self.tokens[role]),
                              "--timeout", "5")
        self.assertExit(result, code)
        return result.stdout

    def assertCard(self, output, role, assignment=None):
        token = self.tokens[role]
        label = "%06d" % assignment if assignment else None
        card = bbrelay.role_card(role, "opencode", token, "add-foo", label)
        self.assertTrue(output.endswith(card), output)
        self.assertIn("Role card: %s, skill bbrelay-%s." % (role, role), card)
        self.assertIn("`bbrelay wait --timeout 3600 --as %s:%s`" % (role, token), card)
        if role == "coordinator":
            self.assertIn("`bbrelay assign <role> --file <brief> --as coordinator:%s`" % token,
                          card)
            self.assertIn("- Stale: pass `--stale <duration>` to `bbrelay wait` to wake with "
                          "exit code 5", card)
            self.assertIn("- After `bbrelay assign`, start `bbrelay wait` immediately in the "
                          "same turn to wait for the report.", card)
        else:
            self.assertIn("- Turn: act on the delivered assignment immediately; do not end your "
                          "turn to announce that you are starting work.", card)
            self.assertIn("- Heartbeat: during long tasks, run `bbrelay heartbeat --as %s:%s "
                          "[--note <text>]` periodically" % (role, token), card)
            self.assertIn("`bbrelay report <outcome> --file <report> --as %s:%s "
                          "--assignment %s`" % (role, token, label), card)
            self.assertIn("- After `bbrelay report`, start `bbrelay wait` immediately in the "
                          "same turn for your next turn.", card)
            self.assertIn("- Outcomes: %s." % ", ".join(bbrelay.OUTCOMES[role]), card)
            self.assertIn("- Skills: %s." % ", ".join(bbrelay.OPENSPEC_SKILLS[role]), card)
        self.assertIn("- " + bbrelay.WAIT_RESULTS, card)
        self.assertIn("never push", card)

    def test_each_worker_delivery_ends_with_its_card(self):
        for role in bbrelay.WORKERS:
            with self.subTest(role=role):
                assignment = self.assign(role, unit="add-foo", body="Step for the %s.\n" % role)
                output = self.wait(role)
                self.assertIn("Step for the %s." % role, output)
                self.assertIn("Your turn: message %06d" % assignment, output)
                self.assertCard(output, role, assignment)
                self.report(role, "blocked", assignment, unit="add-foo")

    def test_card_names_the_unit(self):
        self.assign("runner", unit="add-foo")
        self.assertIn("commit on branch `add-foo`", self.wait("runner"))

    def test_card_names_the_unit_change(self):
        for role in ("runner", "verifier", "archiver"):
            with self.subTest(role=role):
                assignment = self.assign(role, unit="add-foo", body="Step for the %s.\n" % role)
                output = self.wait(role)
                try:
                    self.assertIn("`openspec/changes/add-foo/`", output)
                    if role == "archiver":
                        self.assertIn("merge `add-foo` into the base branch with "
                                      "`git merge --no-ff` in every repository", output)
                finally:
                    self.report(role, "blocked", assignment, unit="add-foo")

    def test_coordinator_deliveries_end_with_its_card(self):
        self.assertCard(self.wait("coordinator"), "coordinator")
        assignment = self.assign("planner", unit="add-foo")
        self.report("planner", "done", assignment, unit="add-foo")
        output = self.wait("coordinator")
        self.assertIn("done report from the planner on add-foo", output)
        self.assertCard(output, "coordinator")

    def test_expired_deadline_ends_with_the_card(self):
        self.assign("runner", unit="add-foo", deadline=bbrelay.iso(time.time() - 1))
        output = self.wait("coordinator", code=4)
        self.assertIn("Deadline expired", output)
        self.assertCard(output, "coordinator")

    def test_idle_timeout_has_no_card(self):
        result = self.run_cli("wait", "--as", "runner:" + self.tokens["runner"],
                              "--timeout", "1")
        self.assertExit(result, 3)
        self.assertNotIn("Role card", result.stdout)

    def test_codex_worker_delivery_includes_codex_wait_warning(self):
        bbrelay.remove_registration(self.board, "runner")
        token = self.join("runner", harness="codex")
        assignment = self.assign("runner", unit="add-foo", body="Implement add-foo.\n")
        result = self.run_cli("wait", "--as", "runner:" + token, "--timeout", "5")
        self.assertExit(result, 0)
        self.assertIn(bbrelay.wait_instruction("codex", "runner", token), result.stdout)
        self.assertIn("Codex never notifies when a background terminal exits", result.stdout)
        self.assertIn("NEVER end your turn while `bbrelay wait` is still running", result.stdout)
        self.assertIn("- " + bbrelay.WAIT_RESULTS, result.stdout)
        self.assertIn("--assignment %06d" % assignment, result.stdout)

    def test_unregistered_and_stale_deliveries_end_with_the_card(self):
        assignment = self.assign("runner", unit="add-foo")
        old = time.time() - 60
        os.utime(str(self.board.heartbeat_path("runner")), (old, old))
        stale_out = self.run_cli("wait", "--as", "coordinator:" + self.tokens["coordinator"],
                                 "--timeout", "5", "--stale", "30s")
        self.assertExit(stale_out, 5)
        self.assertIn("Worker stale", stale_out.stdout)
        self.assertIn("message %06d" % assignment, stale_out.stdout)
        self.assertCard(stale_out.stdout, "coordinator")
        bbrelay.remove_registration(self.board, "runner")
        unreg_out = self.wait("coordinator", code=5)
        self.assertIn("Worker unregistered", unreg_out)
        self.assertCard(unreg_out, "coordinator")


class LivenessWaitTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()
        self.add_unit("add-foo", 1, planned=True)
        self.coordinator = self.join("coordinator")
        self.runner = self.join("runner", harness="codex")

    def start_wait(self, role, token, *extra, **environment):
        return subprocess.Popen(
            [sys.executable, "-I", str(BIN), "wait", "--as", "%s:%s" % (role, token)]
            + list(extra),
            cwd=str(self.root), env=clean_environment(**environment),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    @unittest.skipUnless(LINUX, "inotify exists only on Linux")
    def test_assigned_worker_leave_wakes_coordinator_with_inotify(self):
        assignment = self.assign("runner")
        waiter = self.start_wait("coordinator", self.coordinator, "--timeout", "60")
        time.sleep(1.0)
        self.assertIsNone(waiter.poll())
        left = time.time()
        self.assertExit(self.run_cli("leave", "--as", "runner:" + self.runner), 0)
        stdout, stderr = waiter.communicate(timeout=30)
        elapsed = time.time() - left
        self.assertEqual(waiter.returncode, 5, stdout + stderr)
        self.assertLess(elapsed, 1.0)
        self.assertIn("Worker unregistered", stdout)
        self.assertIn("runner", stdout)
        self.assertIn("add-foo", stdout)
        self.assertIn("%06d" % assignment, stdout)
        self.assertIn("`bbrelay status`", stdout)
        self.assertIn("`bbrelay revoke`", stdout)
        self.assertIn("Role card: coordinator", stdout)
        self.assertEqual(bbrelay.derive(self.board).holder, "runner")

    def test_assigned_worker_leave_wakes_coordinator_without_inotify(self):
        self.assign("runner")
        waiter = self.start_wait("coordinator", self.coordinator, "--timeout", "60",
                                 BBRELAY_NO_INOTIFY="1")
        time.sleep(1.0)
        self.assertIsNone(waiter.poll())
        left = time.time()
        self.assertExit(self.run_cli("leave", "--as", "runner:" + self.runner), 0)
        stdout, stderr = waiter.communicate(timeout=30)
        elapsed = time.time() - left
        self.assertEqual(waiter.returncode, 5, stdout + stderr)
        self.assertLess(elapsed, 5.0)
        self.assertIn("Worker unregistered", stdout)
        self.assertEqual(bbrelay.derive(self.board).holder, "runner")

    def test_absent_registration_exits_5_at_once_and_is_stateless(self):
        self.assign("runner")
        bbrelay.remove_registration(self.board, "runner")
        for _ in range(2):
            started = time.time()
            result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                                  "--timeout", "30")
            self.assertExit(result, 5)
            self.assertLess(time.time() - started, 5)
            self.assertIn("Worker unregistered", result.stdout)
            self.assertIn("Role card: coordinator", result.stdout)
        self.assertEqual(bbrelay.derive(self.board).holder, "runner")

    def test_stale_with_and_without_note_and_stateless_repeat(self):
        assignment = self.assign("runner")
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + self.runner,
                                     "--note", "running rocky9 check"), 0)
        old = time.time() - 10
        os.utime(str(self.board.heartbeat_path("runner")), (old, old))
        for _ in range(2):
            result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                                  "--timeout", "30", "--stale", "5s")
            self.assertExit(result, 5)
            self.assertIn("Worker stale", result.stdout)
            self.assertIn("runner", result.stdout)
            self.assertIn("add-foo", result.stdout)
            self.assertIn("%06d" % assignment, result.stdout)
            self.assertIn("Last note: running rocky9 check.", result.stdout)
            self.assertIn("`bbrelay status`", result.stdout)
            self.assertIn("`bbrelay revoke`", result.stdout)
            self.assertIn("Role card: coordinator", result.stdout)
        self.assertEqual(bbrelay.derive(self.board).holder, "runner")
        # Without a note, "Last note:" is omitted.
        (self.board.roles / "runner.note").unlink()
        no_note = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                               "--timeout", "30", "--stale", "5s")
        self.assertExit(no_note, 5)
        self.assertNotIn("Last note:", no_note.stdout)

    def test_missing_alive_file_with_stale_exits_5_at_once(self):
        self.assign("runner")
        self.board.heartbeat_path("runner").unlink()
        result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                              "--timeout", "30", "--stale", "5m")
        self.assertExit(result, 5)
        self.assertIn("no heartbeat recorded", result.stdout)
        self.assertIn("Role card: coordinator", result.stdout)

    def test_heartbeat_resets_stale_timer_and_allows_report(self):
        assignment = self.assign("runner")
        waiter = self.start_wait("coordinator", self.coordinator, "--timeout", "30",
                                 "--stale", "3s")
        time.sleep(1.5)
        self.assertIsNone(waiter.poll())
        self.assertExit(self.run_cli("heartbeat", "--as", "runner:" + self.runner,
                                     "--note", "still working"), 0)
        time.sleep(1.5)
        self.assertIsNone(waiter.poll())
        self.report("runner", "done", assignment)
        stdout, stderr = waiter.communicate(timeout=30)
        self.assertEqual(waiter.returncode, 0, stdout + stderr)
        self.assertIn("done report from the runner on add-foo", stdout)

    def test_deadline_takes_precedence_over_stale_and_unregistered(self):
        self.assign("runner", deadline=bbrelay.iso(time.time() - 1))
        bbrelay.remove_registration(self.board, "runner")
        result = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                              "--timeout", "30", "--stale", "1s")
        self.assertExit(result, 4)
        self.assertIn("Deadline expired", result.stdout)

    def test_worker_stale_refused_and_invalid_stale_refused(self):
        worker_res = self.run_cli("wait", "--as", "runner:" + self.runner, "--stale", "15m")
        self.assertExit(worker_res, 2)
        self.assertIn("--stale", worker_res.stderr)
        self.assertIn("coordinator", worker_res.stderr)
        for bad in ("soon", "0m", "-5m", ""):
            with self.subTest(bad=bad):
                res = self.run_cli("wait", "--as", "coordinator:" + self.coordinator,
                                   "--stale=" + bad)
                self.assertExit(res, 2)
                self.assertIn("--stale", res.stderr)


if __name__ == "__main__":
    unittest.main()
