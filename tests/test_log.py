"""Task 2.3: message publication with link() and the header format."""

import json
import subprocess
import time
import unittest

from .support import BoardTestCase, bbrelay, python_snippet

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


if __name__ == "__main__":
    unittest.main()
