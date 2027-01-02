"""Task 2.1: the CLI entry point, its version and its exit codes."""

import contextlib
import io
import os
import subprocess
import unittest
from unittest import mock

from .support import BIN, REPO, BoardTestCase, bbrelay, clean_environment


class CliTest(BoardTestCase):
    def test_version_matches_version_file(self):
        expected = (REPO / "VERSION").read_text(encoding="utf-8").strip()
        result = self.run_cli("--version")
        self.assertExit(result, 0)
        self.assertEqual(result.stdout.strip(), "bbrelay " + expected)
        self.assertEqual(bbrelay.VERSION, expected)

    def test_unknown_command_exits_2(self):
        result = self.run_cli("frobnicate")
        self.assertExit(result, 2)
        self.assertIn("invalid choice", result.stderr)

    def test_missing_command_exits_2(self):
        self.assertExit(self.run_cli(), 2)

    def test_help_lists_every_exit_code(self):
        result = self.run_cli("--help")
        self.assertExit(result, 0)
        for code in ("0", "1", "2", "3", "4", "5", "130"):
            self.assertRegex(result.stdout, r"(?m)^\s+%s\s+\S" % code)

    def test_shebang_runs_python_isolated(self):
        first_line = BIN.read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(first_line, "#!/usr/bin/env -S python3 -I")

    def test_planted_module_is_not_imported(self):
        marker = self.temporary / "imported"
        (self.root / "json.py").write_text(
            "open(%r, 'w').close()\nraise SystemExit(97)\n" % str(marker), encoding="utf-8")
        self.init_board()
        environment = clean_environment(PYTHONPATH=str(self.root))
        result = subprocess.run([str(BIN), "status"], cwd=str(self.root), env=environment,
                                capture_output=True, text=True, timeout=60)
        self.assertExit(result, 0)
        self.assertIn("Turn: coordinator", result.stdout)
        self.assertFalse(marker.exists(), "the planted json.py was imported")

    def test_refusal_exits_2_and_internal_error_exits_1(self):
        os.chdir(str(self.root))
        self.addCleanup(os.chdir, str(REPO))
        self.init_board()
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with mock.patch.object(bbrelay, "command_status",
                                   side_effect=bbrelay.Refusal("no")):
                self.assertEqual(bbrelay.main(["status"]), 2)
            with mock.patch.object(bbrelay, "command_status",
                                   side_effect=RuntimeError("boom")):
                self.assertEqual(bbrelay.main(["status"]), 1)
        self.assertEqual(stderr.getvalue().splitlines(),
                         ["bbrelay: no", "bbrelay: internal error: RuntimeError: boom"])


if __name__ == "__main__":
    unittest.main()
