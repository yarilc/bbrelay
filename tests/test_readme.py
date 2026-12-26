"""Tasks 2.6 and 3.3: the README matches the CLI.

Every `bbrelay <command>` that the README shows in code must exist in
`bbrelay --help`, every option shown with it must exist in that command's
help, and the exit code table must match the CLI's list.
"""

import re
import unittest

from .support import REPO, BoardTestCase

CODE_SPAN = re.compile(r"`([^`\n]+)`")
FENCE = re.compile(r"```[a-z]*\n(.*?)```", re.S)
OPTION = re.compile(r"(?<![\w-])(--[a-z][a-z-]*)")
EXIT_ROW = re.compile(r"(?m)^\| ([0-9]) \|")


class ReadmeTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.readme = (REPO / "README.md").read_text(encoding="utf-8")
        self.help = {}

    def help_text(self, command=None):
        if command not in self.help:
            arguments = ("--help",) if command is None else (command, "--help")
            result = self.run_cli(*arguments)
            self.assertExit(result, 0)
            self.help[command] = result.stdout
        return self.help[command]

    def documented_command_lines(self):
        pieces = list(CODE_SPAN.findall(FENCE.sub("", self.readme)))
        for block in FENCE.findall(self.readme):
            pieces.extend(block.splitlines())
        return [piece.strip() for piece in pieces if piece.strip().startswith("bbrelay ")]

    def test_documented_commands_and_options_exist(self):
        lines = self.documented_command_lines()
        self.assertTrue(lines, "the README shows no bbrelay command")
        top = self.help_text()
        commands = set()
        for line in lines:
            words = line.split()
            command = words[1] if not words[1].startswith("-") else None
            if command is not None:
                self.assertRegex(top, r"(?m)^\s+%s\s" % re.escape(command),
                                 "README command %r is not in bbrelay --help" % line)
                commands.add(command)
            for option in OPTION.findall(line):
                self.assertIn(option, self.help_text(command),
                              "option %s of %r is not in its help" % (option, line))
        self.assertGreaterEqual(commands, {"init", "join", "leave", "release", "status", "wait"})

    def test_every_command_in_the_help_is_documented(self):
        listed = re.findall(r"(?m)^    ([a-z]+)\s{2,}\S", self.help_text())
        documented = {line.split()[1] for line in self.documented_command_lines()}
        for command in listed:
            self.assertIn(command, documented, "bbrelay %s is not in the README" % command)

    def test_exit_codes_match_the_cli(self):
        documented = EXIT_ROW.findall(self.readme)
        listed = re.findall(r"(?m)^  ([0-9])  \S", self.help_text())
        self.assertEqual(sorted(documented), sorted(listed))
        self.assertEqual(sorted(listed), ["0", "1", "2", "3", "4"])


if __name__ == "__main__":
    unittest.main()
