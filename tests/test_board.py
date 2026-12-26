"""Task 2.2: board creation, discovery and format compatibility."""

import json
import os
import shutil
import unittest

from .support import BoardTestCase, bbrelay, clean_environment


class BoardCreationTest(BoardTestCase):
    def test_first_init(self):
        result = self.run_cli("init")
        self.assertExit(result, 0)
        description = json.loads(self.board.board_json.read_text(encoding="utf-8"))
        self.assertEqual(description["format"], bbrelay.BOARD_FORMAT)
        self.assertEqual(description["cli_version"], bbrelay.VERSION)
        for directory in (self.board.roles, self.board.units, self.board.log, self.board.tmp):
            self.assertTrue(directory.is_dir())
            self.assertEqual(list(directory.iterdir()), [])

    def test_init_on_existing_board_changes_nothing(self):
        self.init_board()
        self.join("coordinator")
        token = self.join("runner", harness="codex")
        self.add_unit("add-foo", 1)
        self.assign("runner")
        self.assertExit(self.run_cli("leave", "--as", "runner:" + token), 0)
        self.join("runner", harness="pi")
        before = self.tree()
        result = self.run_cli("init")
        self.assertExit(result, 0)
        self.assertIn("unchanged", result.stdout)
        after = self.tree()
        for name in [name for name in before if name.endswith(".alive")]:
            before.pop(name)
            after.pop(name)
        self.assertEqual(before, after)


class BoardDiscoveryTest(BoardTestCase):
    def test_command_from_a_repository_below_the_root(self):
        self.init_board()
        below = self.root / "repo" / "src"
        below.mkdir(parents=True)
        result = self.run_cli("status", cwd=below)
        self.assertExit(result, 0)
        self.assertIn(str(self.board.dir), result.stdout)

    def test_bbrelay_root_names_the_board(self):
        self.init_board()
        elsewhere = self.temporary / "elsewhere"
        elsewhere.mkdir()
        result = self.run_cli("status", cwd=elsewhere,
                              environment=clean_environment(BBRELAY_ROOT=str(self.root)))
        self.assertExit(result, 0)
        self.assertIn(str(self.board.dir), result.stdout)

    def test_bbrelay_root_without_a_board(self):
        result = self.run_cli("status",
                              environment=clean_environment(BBRELAY_ROOT=str(self.temporary)))
        self.assertExit(result, 2)
        self.assertIn("bbrelay init", result.stderr)

    def test_no_board(self):
        result = self.run_cli("status")
        self.assertExit(result, 2)
        self.assertIn("bbrelay init", result.stderr)


class BoardVersionTest(BoardTestCase):
    """Requirement "Board version compatibility": boards are never upgraded."""

    COMMANDS = (("status",), ("init",), ("join", "runner", "--harness", "pi"),
                ("leave", "--as", "coordinator:x"),
                ("wait", "--as", "coordinator:x", "--timeout", "0"))

    def setUp(self):
        super().setUp()
        self.init_board()
        self.join("coordinator")
        self.add_unit("add-foo", 1)
        self.publish("release", "operator", role="planner")

    def rewrite_description(self, **changes):
        description = json.loads(self.board.board_json.read_text(encoding="utf-8"))
        description.update(changes)
        # Replace the file instead of rewriting it: board.json was published
        # with link(), and on some file systems (virtiofs) a linked file whose
        # temporary name was removed cannot be opened for writing.
        replacement = self.temporary / "board.json"
        replacement.write_text(json.dumps(description), encoding="utf-8")
        os.replace(str(replacement), str(self.board.board_json))

    def assertRefusedEverywhere(self, *expected):
        before = self.tree()
        for arguments in self.COMMANDS:
            result = self.run_cli(*arguments)
            self.assertExit(result, 2)
            for text in expected + ("does not upgrade boards", "remove %s" % self.board.dir,
                                    "`bbrelay init`", "not changed"):
                self.assertIn(text, result.stderr, arguments)
        self.assertEqual(before, self.tree())

    def test_board_from_another_release(self):
        self.rewrite_description(cli_version="0.0.9")
        self.assertRefusedEverywhere("bbrelay 0.0.9", "this is bbrelay %s" % bbrelay.VERSION)

    def test_board_without_a_recorded_version(self):
        self.rewrite_description(cli_version=None)
        self.assertRefusedEverywhere("an unknown bbrelay version")

    def test_board_in_another_format(self):
        self.rewrite_description(format=2)
        self.assertRefusedEverywhere("board format 2", "board format %d" % bbrelay.BOARD_FORMAT)

    def test_init_on_a_board_from_another_release(self):
        self.rewrite_description(cli_version="9.9.9")
        before = self.tree()
        self.assertTrue(any(name.startswith("roles/") for name in before))
        self.assertTrue(any(name.startswith("units/") for name in before))
        self.assertTrue(any(name.startswith("log/") for name in before))
        result = self.run_cli("init")
        self.assertExit(result, 2)
        self.assertEqual(before, self.tree())

    def test_new_board_after_removal(self):
        self.rewrite_description(cli_version="0.0.9")
        shutil.rmtree(str(self.board.dir))
        self.init_board()
        self.assertExit(self.run_cli("status"), 0)
        self.join("coordinator", harness="pi")


if __name__ == "__main__":
    unittest.main()
