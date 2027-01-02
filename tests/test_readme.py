"""Tasks 2.6, 3.3, 5.6, 6.7 and 7.3: the README matches the CLI.

Every `bbrelay <command>` that the README shows in code must exist in
`bbrelay --help`, every option shown with it must exist in that command's
help, and the exit code table must match the CLI's list.
"""

import re
import unittest

from .support import REPO, BoardTestCase, bbrelay

CODE_SPAN = re.compile(r"`([^`\n]+)`")
FENCE = re.compile(r"```[a-z]*\n(.*?)```", re.S)
OPTION = re.compile(r"(?<![\w-])(--[a-z][a-z-]*)")
EXIT_ROW = re.compile(r"(?m)^\| ([0-9]+) \|")
GROUPS = {"unit": ["abandon", "add", "resume"], "skills": ["remove", "status"]}


class ReadmeTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.readme = (REPO / "README.md").read_text(encoding="utf-8")
        self.help = {}

    def help_text(self, command=None):
        """The help of `bbrelay`, of a command, or of a command tuple like ("unit", "add")."""
        words = () if command is None else (command,) if isinstance(command, str) else command
        if words not in self.help:
            result = self.run_cli(*(words + ("--help",)))
            self.assertExit(result, 0)
            self.help[words] = result.stdout
        return self.help[words]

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
            target = command
            if command is not None:
                self.assertRegex(top, r"(?m)^\s+%s\s" % re.escape(command),
                                 "README command %r is not in bbrelay --help" % line)
                commands.add(command)
            if command in GROUPS and len(words) > 2 and not words[2].startswith("-"):
                self.assertRegex(self.help_text(command), r"(?m)^\s+%s\s" % re.escape(words[2]),
                                 "README command %r is not in bbrelay %s --help"
                                 % (line, command))
                target = (command, words[2])
            for option in OPTION.findall(line):
                self.assertIn(option, self.help_text(target),
                              "option %s of %r is not in its help" % (option, line))
        self.assertGreaterEqual(commands, {"init", "join", "leave", "heartbeat", "release",
                                           "status", "wait", "unit", "assign", "report",
                                           "revoke", "log", "skills"})

    def test_every_command_in_the_help_is_documented(self):
        listed = re.findall(r"(?m)^    ([a-z]+)\s{2,}\S", self.help_text())
        lines = self.documented_command_lines()
        documented = {line.split()[1] for line in lines}
        for command in listed:
            self.assertIn(command, documented, "bbrelay %s is not in the README" % command)
        for group, expected in GROUPS.items():
            commands = re.findall(r"(?m)^    ([a-z]+)\s{2,}\S", self.help_text(group))
            self.assertEqual(sorted(commands), expected)
            documented = {line.split()[2] for line in lines
                          if line.split()[1] == group and len(line.split()) > 2}
            for command in commands:
                self.assertIn(command, documented,
                              "bbrelay %s %s is not in the README" % (group, command))

    def test_leaving_a_role_is_documented(self):
        section = self.section("## Setting up a group")
        text = " ".join(section.split())
        leave_section = section.split("\n### Leaving a role\n", 1)[1]
        for identifier, profile in bbrelay.HARNESSES.items():
            self.assertIn(bbrelay.skill_invocation(identifier, "bbrelay-leave"), text,
                          identifier)
            self.assertRegex(leave_section, r"(?m)^\| %s \|" % re.escape(profile["name"]))
        for expected in ("`bbrelay leave --as <role>:<token>`",
                         "`bbrelay release <role>`",
                         "`bbrelay revoke`"):
            self.assertIn(expected, text)

    def test_group_setup_is_documented(self):
        section = self.section("## Setting up a group")
        setup_section = section.split("\n### Leaving a role\n", 1)[0]
        text = " ".join(section.split())
        self.assertIn("bbrelay init", text)
        self.assertIn("Trust the workspace", text)
        for identifier, profile in bbrelay.HARNESSES.items():
            self.assertRegex(setup_section, r"(?m)^   \| %s \|" % re.escape(profile["name"]))
            for role in bbrelay.ROLES:
                invocation = bbrelay.skill_invocation(identifier, "bbrelay-" + role)
                self.assertIn(invocation, text, (identifier, role))
        positions = [text.index("`/bbrelay-%s`" % role) for role in bbrelay.ROLES]
        self.assertEqual(positions, sorted(positions), "the skills are not listed in order")
        for name in sorted({name for names in bbrelay.OPENSPEC_SKILLS.values()
                            for name in names}):
            self.assertIn("`%s`" % name, text)

    def test_release_names_match_version(self):
        version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
        archives = re.findall(r"bbrelay-([0-9][0-9A-Za-z.+-]*?)\.tar\b", self.readme)
        tags = re.findall(r"/download/v([0-9][0-9A-Za-z.+-]*)", self.readme)
        folders = re.findall(r"opt/bbrelay-([0-9][0-9A-Za-z.+-]*?)/", self.readme)
        self.assertTrue(archives and tags and folders)
        self.assertEqual(set(archives + tags + folders), {version})
        text = " ".join(self.section("## Installation").split())
        self.assertIn("sha256sum -c SHA256SUMS", text)
        self.assertIn("bbrelay skills remove", text)
        releasing = " ".join(self.section("## Releasing").split())
        for step in ("`VERSION`", "`CHANGELOG.md`", "`README.md`", "python3 -I tools/fingerprints.py",
                     "python3 -m unittest", "python3 -I tools/pack.py", "Tag `v<version>`",
                     "`SHA256SUMS`", "A published asset is never replaced"):
            self.assertIn(step, releasing)
        upgrades = " ".join(self.section("## Upgrades").split())
        self.assertIn("Remove `.bbrelay/` at the workspace root and run `bbrelay init` there",
                      upgrades)

    def test_ci_release_verification_and_pack_flags_are_documented(self):
        install = " ".join(self.section("## Installation").split())
        self.assertIn("gh attestation verify bbrelay-<version>.tar --repo yarilc/bbrelay",
                      install)
        self.assertIn("integrity only, not its provenance", install)
        development = " ".join(self.section("## Development").split())
        self.assertIn(".github/workflows/ci.yml", development)
        self.assertIn("required status check of `main`", development)
        self.assertIn("Python 3.9 and 3.12", development)
        releasing = " ".join(self.section("## Releasing").split())
        for text in ("--check-tag", "--extract-notes", ".github/workflows/release.yml",
                     "gh release create --verify-tag", "build provenance"):
            self.assertIn(text, releasing)

    def test_exit_codes_match_the_cli(self):
        documented = [int(code) for code in EXIT_ROW.findall(self.readme)]
        listed = [int(code) for code in re.findall(r"(?m)^  ([0-9]+) +\S", self.help_text())]
        self.assertEqual(sorted(documented), sorted(listed))
        self.assertEqual(sorted(listed), [0, 1, 2, 3, 4, 5, 130])

    def section(self, heading):
        start = self.readme.index("\n%s\n" % heading)
        end = self.readme.find("\n## ", start + len(heading) + 2)
        return self.readme[start:end if end != -1 else len(self.readme)]

    def test_harness_table_matches_the_profiles(self):
        rows = {}
        for line in self.section("## Harnesses").splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) == 7 and cells[1].startswith("`"):
                rows[cells[1].strip("`")] = cells
        self.assertEqual(sorted(rows), sorted(bbrelay.HARNESSES))
        for identifier, profile in bbrelay.HARNESSES.items():
            name, _, identified, folder, invocation, strategy, timeout = rows[identifier]
            self.assertEqual(name, profile["name"])
            expected = (["`AI_AGENT=%s`" % profile["ai_agent"]] if profile["ai_agent"] else [])
            expected += ["`%s`" % variable for variable in profile["variables"]]
            self.assertEqual(identified, ", ".join(expected), identifier)
            self.assertEqual(folder, "`%s`" % profile["skills"], identifier)
            self.assertEqual(invocation,
                             "`%s`" % bbrelay.skill_invocation(identifier, "bbrelay-<role>"))
            self.assertEqual(strategy, profile["strategy"], identifier)
            self.assertEqual(int(timeout), profile["timeout"], identifier)

    def test_wait_instructions_and_setup_match_the_profiles(self):
        text = " ".join(self.section("## Harnesses").split())
        self.assertIn("`join`, `assign` and `report`", text)
        for identifier, profile in bbrelay.HARNESSES.items():
            instruction = bbrelay.wait_instruction(identifier, "<role>", "<token>")
            self.assertIn("**%s:** %s" % (profile["name"], instruction), text, identifier)
            if profile["setup"]:
                self.assertIn("**%s:** %s" % (profile["name"], profile["setup"]), text, identifier)
        extra = " ".join(self.section("### Extra setup").split())
        self.assertIn("background_terminal_max_timeout", extra)
        self.assertIn("Trust the workspace in each Pi session", extra)
        self.assertIn("Trust the workspace in each Mistral Vibe session", extra)

    def test_init_section_names_every_skill_folder(self):
        start = self.readme.index("\n### `bbrelay init`\n")
        end = self.readme.find("\n### ", start + len("\n### `bbrelay init`\n"))
        text = self.readme[start:end if end != -1 else len(self.readme)]
        for folder in bbrelay.SKILL_FOLDERS:
            self.assertIn("`%s/`" % folder, text, folder)

    def test_join_and_wait_sections_match_harnesses(self):
        join_start = self.readme.index("\n### `bbrelay join ")
        join_end = self.readme.find("\n### ", join_start + 10)
        join_text = self.readme[join_start:join_end]
        for identifier in bbrelay.HARNESSES:
            self.assertIn("`%s`" % identifier, join_text, identifier)
        wait_start = self.readme.index("\n### `bbrelay wait ")
        wait_end = self.readme.find("\n### ", wait_start + 10)
        wait_text = " ".join(self.readme[wait_start:wait_end].split())
        self.assertIn("290 for Mistral Vibe", wait_text)


if __name__ == "__main__":
    unittest.main()
