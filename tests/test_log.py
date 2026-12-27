"""Task 2.3: message publication with link() and the header format."""

import json
import os
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time
import unittest
from unittest import mock
from pathlib import Path

from .support import (
    BIN, BoardTestCase, GroupTestCase, bbrelay, clean_environment, python_snippet,
)

LINUX = sys.platform.startswith("linux")

ITERATIONS = 200

WRITER = """
import json, os, sys, time
from pathlib import Path
board = bbrelay.Board(Path(sys.argv[1]))
writer, start = sys.argv[2], Path(sys.argv[3])
while not start.exists():
    time.sleep(0.001)
for index in range(%(iterations)d):
    body = ("%%s-%%d " %% (writer, index)) * 2000 + "\\n"
    fields = bbrelay.message_fields("release", "operator", role="runner",
                                    writer=writer, index=index, size=len(body))
    bbrelay.publish(board, fields, body)
"""

CLAIMER = """
import os, sys, time
from pathlib import Path
board = bbrelay.Board(Path(sys.argv[1]))
writer, start = sys.argv[2], Path(sys.argv[3])
while not start.exists():
    time.sleep(0.001)
won = 0
for index in range(%(iterations)d):
    def check(state, index=index):
        if any(message.get("claim") == str(index) for message in state.messages):
            raise bbrelay.Refusal("claimed")
    fields = bbrelay.message_fields("release", "operator", role="runner",
                                    writer=writer, claim=index)
    try:
        bbrelay.publish(board, fields, "", check=check)
        won += 1
    except bbrelay.Refusal:
        pass
print(won)
"""

READER = """
import sys, time
from pathlib import Path
log = Path(sys.argv[1]) / ".bbrelay" / "log"
stop = Path(sys.argv[2])
seen, partial = 0, 0
while not stop.exists():
    for path in sorted(log.iterdir()):
        data = path.read_bytes()
        header, _, body = data.decode("utf-8").partition("\\n\\n")
        fields = dict(line.split(": ", 1) for line in header.split("\\n")[1:])
        seen += 1
        if len(body) != int(fields["size"]):
            partial += 1
print(seen, partial)
"""


class PublicationRaceTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()
        self.start = self.temporary / "start"

    def start_writers(self, code):
        script = python_snippet(code % {"iterations": ITERATIONS})
        processes = [
            subprocess.Popen(script + [str(self.root), name, str(self.start)],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for name in ("a", "b")
        ]
        time.sleep(0.5)
        self.start.touch()
        return processes

    def finish(self, processes):
        outputs = []
        for process in processes:
            stdout, stderr = process.communicate(timeout=300)
            self.assertEqual(process.returncode, 0, stderr)
            outputs.append(stdout)
        return outputs

    def test_two_writers_get_one_complete_message_per_number(self):
        self.finish(self.start_writers(WRITER))
        snapshot = bbrelay.snapshot(self.board)
        self.assertEqual(snapshot.foreign, [])
        numbers = [message.number for message in snapshot.messages]
        self.assertEqual(numbers, list(range(1, 2 * ITERATIONS + 1)))
        seen = set()
        for message in snapshot.messages:
            key = (message.get("writer"), int(message.get("index")))
            self.assertNotIn(key, seen)
            seen.add(key)
            expected = ("%s-%d " % key) * 2000 + "\n"
            self.assertEqual(message.body, expected)
        self.assertEqual(len(seen), 2 * ITERATIONS)
        self.assertEqual(list(self.board.tmp.iterdir()), [])

    def test_loser_rechecks_its_right_before_retrying(self):
        outputs = self.finish(self.start_writers(CLAIMER))
        wins = sum(int(output.strip()) for output in outputs)
        self.assertEqual(wins, ITERATIONS)
        claims = [message.get("claim") for message in bbrelay.snapshot(self.board).messages]
        self.assertEqual(sorted(claims, key=int), [str(index) for index in range(ITERATIONS)])

    def test_reader_never_sees_a_partial_message(self):
        stop = self.temporary / "stop"
        reader = subprocess.Popen(python_snippet(READER) + [str(self.root), str(stop)],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.finish(self.start_writers(WRITER))
        stop.touch()
        stdout, stderr = reader.communicate(timeout=120)
        self.assertEqual(reader.returncode, 0, stderr)
        seen, partial = (int(item) for item in stdout.split())
        self.assertGreater(seen, 0)
        self.assertEqual(partial, 0)


class HeaderFormatTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def write(self, name, data):
        (self.board.log / name).write_bytes(data)

    def test_published_message_round_trips(self):
        number = self.publish("release", "operator", "Body text", role="runner")
        path = self.board.log / ("%06d.md" % number)
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("bbrelay: 1\nkind: release\nfrom: operator\n"))
        message = bbrelay.snapshot(self.board).messages[0]
        self.assertEqual(message.get("role"), "runner")
        self.assertEqual(message.body, "Body text\n")

    def test_malformed_headers_are_reported_not_parsed(self):
        valid = bbrelay.render_message(bbrelay.message_fields("leave", "runner"), "ok")
        cases = {
            "000001.md": b"no header at all\n",
            "000002.md": b"bbrelay: 2\nkind: leave\nfrom: runner\ntime: 2026-12-26T00:00:00+00:00\n\n",
            "000003.md": b"bbrelay: 1\nKind: leave\n\n",
            "000004.md": (b"bbrelay: 1\nkind: leave\nkind: leave\nfrom: runner\n"
                          b"time: 2026-12-26T00:00:00+00:00\n\n"),
            "000005.md": b"bbrelay: 1\nfrom: runner\ntime: 2026-12-26T00:00:00+00:00\n\n",
            "000006.md": b"bbrelay: 1\nkind: leave\nfrom: runner\ntime: yesterday\n\n",
            "000007.md": b"bbrelay: 1\nkind: leave\nfrom: runner\n\xff\n\n",
            "000008.md": valid.encode("utf-8").replace(b"\n\n", b"\n"),
            "00009.md": valid.encode("utf-8"),
            "notes.txt": b"hello\n",
        }
        for name, data in cases.items():
            self.write(name, data)
        self.write("000010.md", valid.encode("utf-8"))
        snapshot = bbrelay.snapshot(self.board)
        self.assertEqual([message.name for message in snapshot.messages], ["000010.md"])
        self.assertEqual(sorted(name for name, _ in snapshot.foreign), sorted(cases))
        self.assertEqual(snapshot.next_number, 11)
        result = self.run_cli("status")
        self.assertExit(result, 0)
        for name in cases:
            self.assertIn(name, result.stdout)

    def test_next_number_skips_a_foreign_numbered_file(self):
        self.write("000005.md", b"garbage\n")
        self.assertEqual(self.publish("leave", "runner"), 6)

    def test_header_values_cannot_hold_line_breaks(self):
        for value in ("two\nlines", "carriage\rreturn", "nul\x00"):
            with self.assertRaises(ValueError):
                bbrelay.render_message([("kind", "leave"), ("note", value)])
        with self.assertRaises(ValueError):
            bbrelay.render_message([("Bad Key", "x")])


class WatcherTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    @unittest.skipUnless(LINUX, "inotify exists only on Linux")
    def test_watcher_on_two_directories_wakes_for_either(self):
        watcher = bbrelay.Watcher(self.board.log, self.board.units)
        self.addCleanup(watcher.close)
        self.assertTrue(watcher.active, "inotify is not available")
        for index, directory in enumerate((self.board.log, self.board.units)):
            (directory / ("probe-%d.tmp" % index)).write_text("probe\n", encoding="utf-8")
            started = time.monotonic()
            watcher.wait(5)
            self.assertLess(time.monotonic() - started, 1.0,
                            "watcher did not wake for %s" % directory.name)

    @unittest.skipUnless(LINUX, "inotify exists only on Linux")
    def test_watcher_falls_back_to_sleep_when_a_watch_fails(self):
        watcher = bbrelay.Watcher(self.board.log, self.board.units / "missing")
        self.addCleanup(watcher.close)
        self.assertFalse(watcher.active)
        started = time.monotonic()
        watcher.wait(0.1)
        self.assertGreaterEqual(time.monotonic() - started, 0.08)


class FakeWatcher:
    """A watcher whose waits run the given actions in order."""

    def __init__(self, *actions):
        self.actions = list(actions)

    def wait(self, seconds):
        if not self.actions:
            raise AssertionError("unexpected extra wait in FakeWatcher")
        action = self.actions.pop(0)
        if action is not None:
            action()

    def close(self):
        pass


class FollowCheckTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()
        self.add_unit("add-foo", 1)
        self.identity = bbrelay.board_identity(self.board)

    def scan(self):
        bbrelay.check_follow_board(self.board, self.identity)
        return bbrelay.derive_follow(self.board)

    def assertRemoved(self):
        with self.assertRaises(bbrelay.Refusal) as caught:
            self.scan()
        self.assertEqual(str(caught.exception),
                         "the board at %s was removed while following" % self.board.dir)
        return caught.exception

    def rewrite_board(self, **changes):
        data = json.loads(self.board.board_json.read_text(encoding="utf-8"))
        data.update(changes)
        replacement = self.board.board_json.with_name("board.json.new")
        replacement.write_text(json.dumps(data), encoding="utf-8")
        os.replace(str(replacement), str(self.board.board_json))

    def test_removal_after_the_identity_lookup_reads_as_removed(self):
        fired = []
        original_stat = Path.stat
        original_fstat = os.fstat

        def remove_after(result):
            if not fired and (result.st_dev, result.st_ino) == self.identity:
                fired.append(True)
                shutil.rmtree(str(self.board.dir))
            return result

        def path_stat(path, *args, **kwargs):
            return remove_after(original_stat(path, *args, **kwargs))

        def fstat(descriptor):
            return remove_after(original_fstat(descriptor))

        with mock.patch.object(Path, "stat", path_stat), mock.patch.object(os, "fstat", fstat):
            with self.assertRaises(bbrelay.Refusal) as caught:
                self.scan()
        self.assertTrue(fired)
        self.assertEqual(str(caught.exception),
                         "the board at %s was removed while following" % self.board.dir)

    def test_removed_board_json_reads_as_removed(self):
        self.board.board_json.unlink()
        self.assertRemoved()

    def test_removed_board_directory_reads_as_removed(self):
        shutil.rmtree(str(self.board.dir))
        self.assertRemoved()

    def test_board_directory_replaced_by_file_reads_as_removed(self):
        shutil.rmtree(str(self.board.dir))
        self.board.dir.write_text("not a directory\n", encoding="utf-8")
        self.assertRemoved()

    def test_replaced_board_reads_as_replaced(self):
        replacement = self.board.board_json.with_name("board.json.new")
        replacement.write_bytes(self.board.board_json.read_bytes())
        os.replace(str(replacement), str(self.board.board_json))
        with self.assertRaises(bbrelay.Refusal) as caught:
            self.scan()
        self.assertEqual(str(caught.exception),
                         "the board at %s was replaced while following" % self.board.dir)

    def test_replacement_from_another_version_gives_version_refusal(self):
        self.rewrite_board(cli_version="0.0.9")
        with self.assertRaises(bbrelay.Refusal) as caught:
            self.scan()
        message = str(caught.exception)
        self.assertIn("bbrelay 0.0.9", message)
        self.assertIn("does not upgrade boards", message)
        self.assertNotIn("replaced", message)

    def test_replacement_in_another_format_gives_version_refusal(self):
        self.rewrite_board(format=bbrelay.BOARD_FORMAT + 1)
        with self.assertRaises(bbrelay.Refusal) as caught:
            self.scan()
        message = str(caught.exception)
        self.assertIn("board format %d" % (bbrelay.BOARD_FORMAT + 1), message)
        self.assertIn("does not upgrade boards", message)
        self.assertNotIn("replaced", message)

    def test_corrupt_json_reads_as_cannot_read(self):
        self.board.board_json.write_bytes(b"{not json\n")
        with self.assertRaises(bbrelay.Refusal) as caught:
            self.scan()
        self.assertIn("cannot read %s" % self.board.board_json, str(caught.exception))

    def test_json_that_is_not_an_object_is_refused(self):
        self.board.board_json.write_text("[]\n", encoding="utf-8")
        with self.assertRaises(bbrelay.Refusal) as caught:
            self.scan()
        self.assertEqual(str(caught.exception),
                         "%s is not a board description" % self.board.board_json)

    def test_unreadable_board_json_reads_as_cannot_read(self):
        if os.geteuid() == 0:
            self.skipTest("root reads a file without read permission")
        self.board.board_json.chmod(0)
        self.addCleanup(self.board.board_json.chmod, 0o644)
        with self.assertRaises(bbrelay.Refusal) as caught:
            self.scan()
        message = str(caught.exception)
        self.assertIn("cannot read %s" % self.board.board_json, message)
        self.assertIn("Permission denied", message)

    def test_unit_follow_scan_during_a_removal_reads_as_removed(self):
        def empty_units():
            for path in self.board.units.iterdir():
                path.unlink()

        watcher = FakeWatcher(empty_units, lambda: shutil.rmtree(str(self.board.dir)))
        with self.assertRaises(bbrelay.Refusal) as caught:
            bbrelay.follow_unit_log(self.board, "add-foo", self.identity, watcher, 0)
        self.assertEqual(str(caught.exception),
                         "the board at %s was removed while following" % self.board.dir)

    def test_unit_missing_from_two_scans_of_the_same_board_is_refused(self):
        def remove_unit():
            (self.board.units / "0001.json").unlink()

        watcher = FakeWatcher(remove_unit, None)
        with self.assertRaises(bbrelay.Refusal) as caught:
            bbrelay.follow_unit_log(self.board, "add-foo", self.identity, watcher, 0)
        self.assertEqual(str(caught.exception),
                         "no unit named 'add-foo' is on the board")


class BoardLogTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def test_empty_board_log_names_the_board_and_no_units(self):
        result = self.run_cli("log")
        self.assertExit(result, 0)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout.splitlines(), [
            "Board: %s (format %d)" % (self.board.dir, bbrelay.BOARD_FORMAT),
            "Units: none",
        ])

    def test_board_log_lists_units_and_every_message(self):
        self.add_unit("add-foo", 1)
        self.add_unit("add-bar", 2)
        self.publish("assign", "coordinator", "Archive it.\n", to="archiver", unit="add-foo")
        self.report("archiver", "done", 1, unit="add-foo")
        self.assign("planner", unit="add-bar")
        self.publish("report", "planner", "Planned.\n", outcome="done", assignment="000003")
        self.publish("leave", "runner", harness="claude-code")
        self.publish("release", "operator", role="runner", harness="claude-code")
        result = self.run_cli("log")
        self.assertExit(result, 0)
        self.assertEqual(result.stderr, "")
        lines = result.stdout.splitlines()
        self.assertEqual(lines[0], "Board: %s (format %d)"
                         % (self.board.dir, bbrelay.BOARD_FORMAT))
        self.assertTrue(lines[1].startswith("Unit add-foo: archived;"), lines[1])
        self.assertTrue(lines[2].startswith("Unit add-bar: open;"), lines[2])
        self.assertEqual(len(lines), 9, result.stdout)
        messages = [line.split() for line in lines[3:]]
        self.assertEqual([fields[0] for fields in messages],
                         ["000001", "000002", "000003", "000004", "000005", "000006"])
        self.assertEqual([fields[2:5] for fields in messages], [
            ["coordinator", "assign", "add-foo"],
            ["archiver", "report", "add-foo"],
            ["coordinator", "assign", "add-bar"],
            ["planner", "report", "add-bar"],
            ["runner", "leave", "-"],
            ["operator", "release", "-"],
        ])
        self.assertIn("to the archiver", lines[3])
        self.assertIn("done", lines[4])
        self.assertIn("to the planner", lines[5])
        self.assertEqual(len(messages[4]), 5, lines[7])
        self.assertIn("the runner role", lines[8])

    def test_board_log_marks_ignored_messages(self):
        self.add_unit("add-foo", 1)
        self.assign("runner")
        self.publish("report", "planner", "Late.\n", outcome="done", unit="add-foo",
                     assignment="000001")
        result = self.run_cli("log")
        self.assertExit(result, 0)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 4, result.stdout)
        self.assertEqual(lines[3].split()[4], "add-foo")
        self.assertIn("(ignored: report from a worker without the turn)", lines[3])


class FollowProcess:
    """A `bbrelay log --follow` subprocess with a timed line reader."""

    def __init__(self, root, arguments, **environment):
        self.process = subprocess.Popen(
            [sys.executable, "-I", str(BIN), "log"] + list(arguments),
            cwd=str(root), env=clean_environment(**environment),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.lines = queue.Queue()
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        try:
            for line in self.process.stdout:
                self.lines.put(line)
        finally:
            self.lines.put(None)

    def line(self, timeout=5.0):
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self.stop()
                raise AssertionError("log --follow printed no line within %g s: %s"
                                     % (timeout, self.stderr()))
            try:
                line = self.lines.get(timeout=remaining)
            except queue.Empty:
                continue
            if line is None:
                code, error = self.finish()
                raise AssertionError("log --follow exited early with code %d: %s"
                                     % (code, error))
            return line.rstrip("\n")

    def stderr(self):
        if self.process.poll() is None:
            return "(still running; stderr not read)"
        return self.process.stderr.read()

    def finish(self, timeout=5.0):
        try:
            code = self.process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.stop()
            raise
        return code, self.process.stderr.read()

    def stop(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        for stream in (self.process.stdout, self.process.stderr):
            if stream is not None and not stream.closed:
                try:
                    stream.close()
                except OSError:
                    pass


class FollowMixin:
    def start_follow(self, *arguments, **environment):
        follow = FollowProcess(self.root, arguments, **environment)
        self.addCleanup(follow.stop)
        return follow

    def stop_process(self, process):
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        for stream in (process.stdout, process.stderr):
            if stream is not None and not stream.closed:
                try:
                    stream.close()
                except OSError:
                    pass

    def assertOneRefusalLine(self, code, error, fragment):
        self.assertEqual(code, 2, error)
        lines = error.splitlines()
        self.assertEqual(len(lines), 1, error)
        self.assertTrue(lines[0].startswith("bbrelay: "), error)
        self.assertNotIn("Traceback", error)
        self.assertIn(fragment, lines[0])
        return lines[0]


class UnitFollowTest(FollowMixin, BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()
        self.add_unit("add-foo", 1)
        self.add_unit("add-bar", 2)

    def test_unit_follow_streams_new_messages_until_archive(self):
        first = self.assign("runner", unit="add-foo", body="Fix it.\n")
        follow = self.start_follow("--unit", "add-foo", "--follow")
        collected = [follow.line(), follow.line()]
        self.assertTrue(collected[0].startswith("Unit add-foo: open;"), collected[0])
        self.assertTrue(collected[1].startswith("000001  "), collected[1])
        runner_done = self.report("runner", "done", first, unit="add-foo")
        collected.append(follow.line())
        self.assertTrue(collected[-1].startswith("000002  "), collected[-1])
        verifier_assigned = self.assign("verifier", unit="add-foo")
        collected.append(follow.line())
        self.assertTrue(collected[-1].startswith("000003  "), collected[-1])
        self.assertTrue(self.report("verifier", "pass", verifier_assigned, unit="add-foo") == 4)
        collected.append(follow.line())
        self.assertTrue(collected[-1].startswith("000004  "), collected[-1])
        archiver_assigned = self.assign("archiver", unit="add-foo")
        collected.append(follow.line())
        self.assertTrue(collected[-1].startswith("000005  "), collected[-1])
        self.report("archiver", "done", archiver_assigned, unit="add-foo")
        collected.append(follow.line())
        self.assertTrue(collected[-1].startswith("000006  "), collected[-1])
        code, error = follow.finish(5)
        self.assertEqual((code, error), (0, ""))
        expected = self.run_cli("log", "--unit", "add-foo")
        self.assertExit(expected, 0)
        self.assertEqual(collected[1:], expected.stdout.splitlines()[1:])
        self.assertEqual(runner_done, 2)

    def test_unit_follow_exits_after_abandon(self):
        follow = self.start_follow("--unit", "add-foo", "-f")
        header = follow.line()
        self.assertTrue(header.startswith("Unit add-foo: open;"), header)
        self.publish("abandon", "operator", unit="add-foo")
        line = follow.line()
        self.assertTrue(line.startswith("000001  "), line)
        self.assertEqual(line.split()[2:4], ["operator", "abandon"])
        code, error = follow.finish(5)
        self.assertEqual((code, error), (0, ""))
        expected = self.run_cli("log", "--unit", "add-foo")
        self.assertEqual([line], expected.stdout.splitlines()[1:])

    def test_unit_follow_already_closed_prints_history_and_exits_at_once(self):
        self.assign("archiver", unit="add-foo")
        self.report("archiver", "done", 1, unit="add-foo")
        self.publish("abandon", "operator", unit="add-bar")
        for name in ("add-foo", "add-bar"):
            with self.subTest(unit=name):
                expected = self.run_cli("log", "--unit", name)
                self.assertExit(expected, 0)
                started = time.monotonic()
                result = self.run_cli("log", "--unit", name, "--follow", timeout=5)
                elapsed = time.monotonic() - started
                self.assertExit(result, 0)
                self.assertEqual(result.stdout, expected.stdout)
                self.assertEqual(result.stderr, "")
                self.assertLess(elapsed, 2.0)

    def test_unit_follow_skips_other_units_leave_and_release(self):
        follow = self.start_follow("--unit", "add-foo", "--follow")
        collected = [follow.line()]
        self.assertTrue(collected[0].startswith("Unit add-foo: open;"), collected[0])
        other = self.assign("planner", unit="add-bar")
        self.report("planner", "done", other, unit="add-bar")
        self.publish("leave", "runner", harness="claude-code")
        self.publish("release", "operator", role="runner", harness="claude-code")
        self.publish("abandon", "operator", unit="add-foo")
        collected.append(follow.line())
        self.assertTrue(collected[-1].startswith("000005  "), collected[-1])
        self.assertEqual(collected[-1].split()[3], "abandon")
        code, error = follow.finish(5)
        self.assertEqual((code, error), (0, ""))
        expected = self.run_cli("log", "--unit", "add-foo")
        self.assertEqual(collected[1:], expected.stdout.splitlines()[1:])

    def test_unknown_unit_with_follow_is_refused_without_output(self):
        result = self.run_cli("log", "--unit", "missing", "--follow", timeout=5)
        self.assertExit(result, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("no unit named 'missing' is on the board", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def unit_follow_latency(self, **environment):
        follow = self.start_follow("--unit", "add-foo", "--follow", **environment)
        header = follow.line(5)
        self.assertTrue(header.startswith("Unit add-foo: open;"), header)
        started = time.monotonic()
        self.publish("assign", "coordinator", "Work.\n", to="runner", unit="add-foo")
        line = follow.line(10)
        elapsed = time.monotonic() - started
        self.assertTrue(line.startswith("000001  "), line)
        self.assertIsNone(follow.process.poll(), "follow exited before the line was read")
        self.publish("abandon", "operator", unit="add-foo")
        self.assertTrue(follow.line(10).startswith("000002  "))
        code, error = follow.finish(5)
        self.assertEqual((code, error), (0, ""))
        return elapsed

    @unittest.skipUnless(LINUX, "inotify exists only on Linux")
    def test_unit_follow_latency_with_inotify(self):
        self.assertTrue(bbrelay.Watcher(self.board.log).active, "inotify is not available")
        self.assertLess(self.unit_follow_latency(), 1.0)

    def test_unit_follow_latency_without_inotify(self):
        self.assertLess(self.unit_follow_latency(BBRELAY_NO_INOTIFY="1"), 5.0)


class BoardFollowTest(FollowMixin, GroupTestCase):
    def message_line(self, line, number, sender, kind, unit, detail=""):
        fields = line.split()
        self.assertEqual(fields[0], "%06d" % number, line)
        self.assertEqual(fields[2], sender, line)
        self.assertEqual(fields[3], kind, line)
        self.assertEqual(fields[4], unit, line)
        if detail:
            self.assertEqual(" ".join(fields[5:]), detail, line)
        else:
            self.assertEqual(len(fields), 5, line)

    def new_unit_line(self, line, name):
        self.assertTrue(line.startswith("Unit %s: open;" % name), line)
        self.assertTrue(line.endswith(" planned."), line)

    def step(self, follow, limit, action):
        action()
        started = time.monotonic()
        line = follow.line(limit + 5)
        self.assertLess(time.monotonic() - started, limit, line)
        return line

    def stream_activity(self, limit, **environment):
        follow = self.start_follow("--follow", **environment)
        self.assertEqual(follow.line(), "Board: %s (format %d)"
                         % (self.board.dir, bbrelay.BOARD_FORMAT))
        self.assertEqual(follow.line(), "Units: none")
        line = self.step(follow, limit, lambda: self.unit_add("add-foo", "--planned"))
        self.new_unit_line(line, "add-foo")
        line = self.step(follow, limit, lambda: self.cli_assign("runner"))
        self.message_line(line, 1, "coordinator", "assign", "add-foo", "to the runner")
        line = self.step(follow, limit, lambda: self.cli_report("runner", "done"))
        self.message_line(line, 2, "runner", "report", "add-foo", "done")
        line = self.step(follow, limit, lambda: self.cli_assign("verifier"))
        self.message_line(line, 3, "coordinator", "assign", "add-foo", "to the verifier")
        line = self.step(follow, limit, lambda: self.cli_report("verifier", "pass"))
        self.message_line(line, 4, "verifier", "report", "add-foo", "pass")
        line = self.step(follow, limit, lambda: self.cli_assign("archiver"))
        self.message_line(line, 5, "coordinator", "assign", "add-foo", "to the archiver")
        line = self.step(follow, limit, lambda: self.cli_report("archiver", "done"))
        self.message_line(line, 6, "archiver", "report", "add-foo", "done")
        line = self.step(follow, limit, lambda: self.unit_add("add-bar", "--planned"))
        self.new_unit_line(line, "add-bar")
        line = self.step(follow, limit, lambda: self.cli_assign("runner"))
        self.message_line(line, 7, "coordinator", "assign", "add-bar", "to the runner")
        line = self.step(follow, limit, lambda: self.cli_report("runner", "done"))
        self.message_line(line, 8, "runner", "report", "add-bar", "done")

        def leave():
            self.assertExit(self.as_role("runner", "leave"), 0)

        line = self.step(follow, limit, leave)
        self.message_line(line, 9, "runner", "leave", "-")
        line = self.step(follow, limit,
                         lambda: self.publish("release", "operator", role="planner",
                                              harness="claude-code"))
        self.message_line(line, 10, "operator", "release", "-", "the planner role")
        self.assertIsNone(follow.process.poll(), "board follow ended before Ctrl-C")
        follow.process.send_signal(signal.SIGINT)
        code, error = follow.finish(5)
        self.assertEqual(code, 130, error)
        self.assertEqual(error, "")

    @unittest.skipUnless(LINUX, "inotify exists only on Linux")
    def test_board_follow_streams_activity_with_inotify(self):
        self.assertTrue(bbrelay.Watcher(self.board.log, self.board.units).active,
                        "inotify is not available")
        self.stream_activity(1.0)

    def test_board_follow_streams_activity_without_inotify(self):
        self.stream_activity(5.0, BBRELAY_NO_INOTIFY="1")


class FollowEndTest(FollowMixin, BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()
        self.add_unit("add-foo", 1)

    def start_board_follow(self):
        follow = self.start_follow("--follow")
        self.assertEqual(follow.line(), "Board: %s (format %d)"
                         % (self.board.dir, bbrelay.BOARD_FORMAT))
        self.assertTrue(follow.line().startswith("Unit add-foo: open;"))
        return follow

    def test_removed_board_exits_2_with_one_bbrelay_line(self):
        follow = self.start_board_follow()
        started = time.monotonic()
        shutil.rmtree(str(self.board.dir))
        code, error = follow.finish(5)
        self.assertLess(time.monotonic() - started, 5.0)
        self.assertOneRefusalLine(code, error, str(self.board.dir))
        self.assertIn("removed", error)

    def test_removed_board_ends_a_unit_follow_with_the_removal_refusal(self):
        follow = self.start_follow("--unit", "add-foo", "--follow")
        self.assertTrue(follow.line().startswith("Unit add-foo: open;"))
        started = time.monotonic()
        shutil.rmtree(str(self.board.dir))
        code, error = follow.finish(5)
        self.assertLess(time.monotonic() - started, 5.0)
        self.assertOneRefusalLine(code, error, str(self.board.dir))
        self.assertIn("removed", error)

    def test_replaced_board_exits_2_with_one_bbrelay_line(self):
        follow = self.start_board_follow()
        started = time.monotonic()
        temporary = self.board.board_json.with_name("board.json.new")
        temporary.write_bytes(self.board.board_json.read_bytes())
        os.replace(str(temporary), str(self.board.board_json))
        code, error = follow.finish(5)
        self.assertLess(time.monotonic() - started, 5.0)
        self.assertOneRefusalLine(code, error, str(self.board.dir))
        self.assertIn("replaced", error)

    def rewrite_board(self, **changes):
        data = json.loads(self.board.board_json.read_text(encoding="utf-8"))
        data.update(changes)
        temporary = self.board.board_json.with_name("board.json.new")
        temporary.write_text(json.dumps(data), encoding="utf-8")
        os.replace(str(temporary), str(self.board.board_json))

    def test_board_from_another_version_exits_2_with_version_refusal(self):
        follow = self.start_board_follow()
        started = time.monotonic()
        self.rewrite_board(cli_version="0.0.9")
        code, error = follow.finish(5)
        self.assertLess(time.monotonic() - started, 5.0)
        self.assertOneRefusalLine(code, error, "bbrelay 0.0.9")
        self.assertIn("does not upgrade boards", error)

    def test_board_from_another_format_exits_2_with_version_refusal(self):
        follow = self.start_board_follow()
        started = time.monotonic()
        self.rewrite_board(format=bbrelay.BOARD_FORMAT + 1)
        code, error = follow.finish(5)
        self.assertLess(time.monotonic() - started, 5.0)
        self.assertOneRefusalLine(code, error, "board format %d" % (bbrelay.BOARD_FORMAT + 1))

    def test_reader_closing_the_pipe_exits_0_quietly(self):
        process = subprocess.Popen(
            [sys.executable, "-I", str(BIN), "log", "--unit", "add-foo", "--follow"],
            cwd=str(self.root), env=clean_environment(),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(self.stop_process, process)
        header = process.stdout.readline()
        self.assertTrue(header.startswith("Unit add-foo: open;"), header)
        process.stdout.close()
        self.publish("assign", "coordinator", "Work.\n", to="runner", unit="add-foo")
        code = process.wait(timeout=5)
        error = process.stderr.read()
        self.assertEqual(code, 0, error)
        self.assertEqual(error, "")

    def test_sigint_exits_130_without_traceback(self):
        follow = self.start_follow("--follow")
        self.assertEqual(follow.line(), "Board: %s (format %d)"
                         % (self.board.dir, bbrelay.BOARD_FORMAT))
        self.assertTrue(follow.line().startswith("Unit add-foo: open;"))
        follow.process.send_signal(signal.SIGINT)
        code, error = follow.finish(5)
        self.assertEqual(code, 130, error)
        self.assertEqual(error, "")


if __name__ == "__main__":
    unittest.main()
