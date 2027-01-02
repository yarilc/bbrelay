"""Tasks 6.5 and 6.6: installing the bbrelay skills, their status, removal and freshness."""

import json
import os
import shutil
import unittest

from .support import (REPO, BoardTestCase, add_openspec_skills, bbrelay, clean_environment,
                      cli_copy, run_fingerprints)

SKILLS = REPO / "share" / "bbrelay" / "skills"
FOLDERS = bbrelay.SKILL_FOLDERS
RUNNER = "bbrelay-runner/SKILL.md"
EARLIER = b"---\nname: bbrelay-runner\n---\n\nThe runner skill of an earlier release.\n"


def shipped(relative):
    return (SKILLS / relative).read_bytes()


class InstallTestCase(BoardTestCase):
    def copy(self, relative, folder=".agents/skills"):
        return self.root / folder / relative

    def releases(self):
        """A CLI copy that shipped EARLIER as the runner skill, and can then ship today's."""
        cli = cli_copy(self.temporary / "release")
        skill = cli.parent.parent / "share" / "bbrelay" / "skills" / RUNNER
        skill.write_bytes(EARLIER)
        run_fingerprints(cli)
        return cli, skill

    def upgrade(self, skill):
        """The copy becomes the newer release, and the board starts again (design D15)."""
        skill.write_bytes(shipped(RUNNER))
        shutil.rmtree(str(self.board.dir))

    def skills_status(self, cli=None):
        result = self.run_cli("skills", "status", cli=cli)
        self.assertExit(result, 0)
        states = {}
        for line in result.stdout.splitlines():
            if line.startswith("  "):
                path, _, state = line.strip().rpartition(": ")
                states[path] = state
        self.assertEqual(len(states), 48)
        return states


class InstallationTest(InstallTestCase):
    def test_init_in_a_new_workspace(self):
        result = self.run_cli("init")
        self.assertExit(result, 0)
        self.assertIn("48 files written, 0 already current", result.stdout)
        self.assertIn(".agents/skills/, .claude/skills/, .rovodev/skills/, .vibe/skills/",
                      result.stdout)
        for folder in FOLDERS:
            for relative in bbrelay.skill_paths():
                path = self.copy(relative, folder)
                self.assertFalse(path.is_symlink(), path)
                for parent in (path.parent, path.parent.parent):
                    self.assertFalse(parent.is_symlink(), parent)
                self.assertTrue(path.is_file(), path)
                self.assertEqual(path.read_bytes(), shipped(relative))
                self.assertEqual(path.stat().st_nlink, 1)

    def test_no_folder_for_harnesses_that_read_the_shared_one(self):
        self.init_board(openspec=False)
        self.assertEqual(sorted(path.name for path in self.root.iterdir()),
                         [".agents", ".bbrelay", ".claude", ".rovodev", ".vibe"])
        for name in (".codex", ".opencode", ".pi", ".agent", ".gemini"):
            self.assertFalse((self.root / name).exists(), name)

    def test_invocation_hints_after_init(self):
        result = self.run_cli("init")
        self.assertExit(result, 0)
        role_heading = ("Start one harness session per role, the coordinator first, and invoke "
                        "its role skill:")
        leave_heading = ("To make a session leave its role, invoke bbrelay-leave in that "
                         "session:")
        self.assertIn(role_heading, result.stdout)
        self.assertIn(leave_heading, result.stdout)
        role_block = result.stdout.split(role_heading, 1)[1].split(leave_heading, 1)[0]
        lines = {line.strip().partition(": ")[0]: line.strip().partition(": ")[2]
                 for line in role_block.splitlines() if line.startswith("  ")}
        self.assertIn("/bbrelay-coordinator", lines["Claude Code"].split(", "))
        self.assertIn("/bbrelay-coordinator", lines["Antigravity CLI"].split(", "))
        self.assertIn("/bbrelay-coordinator", lines["Mistral Vibe"].split(", "))
        self.assertIn("$bbrelay-coordinator", lines["Codex CLI"].split(", "))
        self.assertIn("@bbrelay-coordinator", lines["OpenCode"].split(", "))
        self.assertIn("/skill:bbrelay-coordinator", lines["Pi"].split(", "))
        self.assertIn("ask for the skill by name", lines["Rovo Dev CLI"])
        self.assertIn('"use the bbrelay-coordinator skill"', lines["Rovo Dev CLI"])
        for name in ("Claude Code", "Codex CLI", "OpenCode", "Pi", "Antigravity CLI",
                     "Mistral Vibe"):
            self.assertEqual(len(lines[name].split(", ")), 5, name)
        self.assertNotIn("bbrelay-leave", role_block)

    def test_leave_hints_after_init(self):
        result = self.run_cli("init")
        self.assertExit(result, 0)
        heading = "To make a session leave its role, invoke bbrelay-leave in that session:"
        self.assertIn(heading, result.stdout)
        block = result.stdout.split(heading, 1)[1]
        expected = [
            "  Claude Code: /bbrelay-leave",
            "  Codex CLI: $bbrelay-leave",
            "  OpenCode: @bbrelay-leave",
            "  Pi: /skill:bbrelay-leave",
            "  Antigravity CLI: /bbrelay-leave",
            '  Rovo Dev CLI: ask for the skill by name in the prompt, such as '
            '"use the bbrelay-leave skill"',
            "  Mistral Vibe: /bbrelay-leave",
        ]
        self.assertEqual([line for line in block.splitlines() if line.startswith("  ")],
                         expected)

    def test_init_adds_the_leave_skill(self):
        self.assertExit(self.run_cli("init"), 0)
        for folder in FOLDERS:
            shutil.rmtree(str(self.root / folder / "bbrelay-leave"))
        shutil.rmtree(str(self.board.dir))
        result = self.run_cli("init")
        self.assertExit(result, 0)
        self.assertIn("8 files written, 40 already current", result.stdout)
        for folder in FOLDERS:
            for relative in ("bbrelay-leave/SKILL.md",
                             "bbrelay-leave/agents/openai.yaml"):
                self.assertEqual(self.copy(relative, folder).read_bytes(), shipped(relative))

    def test_init_adds_the_vibe_folder(self):
        self.assertExit(self.run_cli("init"), 0)
        shutil.rmtree(str(self.root / ".vibe"))
        shutil.rmtree(str(self.board.dir))
        result = self.run_cli("init")
        self.assertExit(result, 0)
        self.assertIn("12 files written, 36 already current", result.stdout)
        for relative in bbrelay.skill_paths():
            self.assertEqual(self.copy(relative, ".vibe/skills").read_bytes(), shipped(relative))


class OwnCopiesTest(InstallTestCase):
    def test_other_skills_untouched(self):
        add_openspec_skills(self.root, folders=(".agents/skills",))
        claude = self.root / ".claude" / "skills"
        claude.mkdir(parents=True)
        os.symlink("../../.agents/skills/openspec-apply-change",
                   str(claude / "openspec-apply-change"))
        (claude / "openspec-propose").mkdir()
        (claude / "openspec-propose" / "SKILL.md").write_text("Own text.\n", encoding="utf-8")
        before = {str(path): (os.readlink(str(path)) if path.is_symlink() else path.read_bytes())
                  for path in sorted((self.root / ".agents").rglob("*")) + sorted(claude.rglob("*"))
                  if path.is_symlink() or path.is_file()}
        self.assertExit(self.run_cli("init"), 0)
        for name, value in before.items():
            path = self.root / name
            now = os.readlink(str(path)) if path.is_symlink() else path.read_bytes()
            self.assertEqual(now, value, name)

    def test_copy_from_an_earlier_release(self):
        cli, skill = self.releases()
        self.assertExit(self.run_cli("init", cli=cli), 0)
        self.assertEqual(self.copy(RUNNER).read_bytes(), EARLIER)
        self.upgrade(skill)
        result = self.run_cli("init", cli=cli)
        self.assertExit(result, 0)
        self.assertIn("4 files written, 44 already current", result.stdout)
        self.assertNotIn("Kept", result.stdout)
        for folder in FOLDERS:
            self.assertEqual(self.copy(RUNNER, folder).read_bytes(), shipped(RUNNER))

    def test_locally_modified_copy(self):
        cli, skill = self.releases()
        self.assertExit(self.run_cli("init", cli=cli), 0)
        edited = EARLIER + b"\nA local note.\n"
        self.copy(RUNNER).write_bytes(edited)
        self.upgrade(skill)
        result = self.run_cli("init", cli=cli)
        self.assertExit(result, 0)
        self.assertIn("Kept .agents/skills/%s: it matches no bbrelay release" % RUNNER,
                      result.stdout)
        self.assertEqual(result.stdout.count("Kept"), 1)
        self.assertEqual(self.copy(RUNNER).read_bytes(), edited)
        for folder in (".claude/skills", ".rovodev/skills", ".vibe/skills"):
            self.assertEqual(self.copy(RUNNER, folder).read_bytes(), shipped(RUNNER))

    def test_board_deleted(self):
        self.assertExit(self.run_cli("init"), 0)
        shutil.rmtree(str(self.board.dir))
        result = self.run_cli("init")
        self.assertExit(result, 0)
        self.assertIn("0 files written, 48 already current", result.stdout)
        self.assertNotIn("Kept", result.stdout)

    def test_linked_copy_is_kept(self):
        self.assertExit(self.run_cli("init"), 0)
        runner = self.root / ".claude" / "skills" / "bbrelay-runner"
        shutil.rmtree(str(runner))
        os.symlink("../../.agents/skills/bbrelay-runner", str(runner))
        result = self.run_cli("init")
        self.assertExit(result, 0)
        self.assertIn("Kept .claude/skills/%s" % RUNNER, result.stdout)
        self.assertTrue(runner.is_symlink())


def files_below(directory):
    """Every file below `directory`, with its bytes."""
    return {str(path.relative_to(directory)): path.read_bytes()
            for path in sorted(directory.rglob("*")) if path.is_file()}


class StatusAndRemovalTest(InstallTestCase):
    def test_status_after_an_edit(self):
        self.init_board()
        edited = self.copy("bbrelay-planner/SKILL.md", ".claude/skills")
        edited.write_bytes(edited.read_bytes() + b"\nEdited.\n")
        states = self.skills_status()
        self.assertEqual(states.pop(".claude/skills/bbrelay-planner/SKILL.md"), "modified")
        self.assertEqual(set(states.values()), {"current"})

    def test_status_outdated_and_missing(self):
        cli, skill = self.releases()
        self.assertExit(self.run_cli("init", cli=cli), 0)
        self.copy("bbrelay-verifier/agents/openai.yaml", ".rovodev/skills").unlink()
        skill.write_bytes(shipped(RUNNER))
        states = self.skills_status(cli=cli)
        for folder in FOLDERS:
            self.assertEqual(states.pop("%s/%s" % (folder, RUNNER)), "outdated")
        self.assertEqual(states.pop(".rovodev/skills/bbrelay-verifier/agents/openai.yaml"),
                         "missing")
        self.assertEqual(set(states.values()), {"current"})

    def test_status_of_the_vibe_folder(self):
        self.init_board()
        self.copy("bbrelay-verifier/agents/openai.yaml", ".vibe/skills").unlink()
        states = self.skills_status()
        self.assertEqual(states.pop(".vibe/skills/bbrelay-verifier/agents/openai.yaml"),
                         "missing")
        self.assertEqual(set(states.values()), {"current"})

    def test_status_without_a_board(self):
        self.init_board()
        shutil.rmtree(str(self.board.dir))
        self.assertEqual(set(self.skills_status().values()), {"current"})

    def test_status_on_a_board_from_another_release(self):
        # Task 10.2: the skill commands use only the board's location (design D12).
        self.init_board()
        description = json.loads(self.board.board_json.read_text(encoding="utf-8"))
        description["cli_version"] = "0.0.9"
        # Replace board.json rather than rewrite it: on virtiofs a file published
        # with link() cannot be opened for writing (docs/validation.md).
        replacement = self.temporary / "board.json"
        replacement.write_text(json.dumps(description), encoding="utf-8")
        os.replace(str(replacement), str(self.board.board_json))
        before = self.tree()
        below = self.root / "repo" / "deep"
        below.mkdir(parents=True)
        self.assertExit(self.run_cli("status", cwd=below), 2)
        result = self.run_cli("skills", "status", cwd=below)
        self.assertExit(result, 0)
        self.assertIn("bbrelay skills in %s:" % self.root, result.stdout)
        self.assertIn("48 current.", result.stdout)
        self.assertEqual(before, self.tree())

    def test_status_uses_bbrelay_root_before_the_upward_search(self):
        # Task 2.1: BBRELAY_ROOT wins over the nearest .bbrelay/ above the current directory.
        # It pins documented behavior, so it passes before and after the documentation change.
        self.init_board()
        other = self.temporary / "other"
        other.mkdir()
        self.assertExit(self.run_cli("init", cwd=other), 0)
        edited = other / ".claude/skills/bbrelay-planner/SKILL.md"
        edited.write_bytes(edited.read_bytes() + b"\nEdited.\n")
        below = other / "repo" / "deep"
        below.mkdir(parents=True)
        before = (self.tree(), files_below(other))
        result = self.run_cli("skills", "status", cwd=below,
                              environment=clean_environment(BBRELAY_ROOT=str(self.root)))
        self.assertExit(result, 0)
        self.assertIn("bbrelay skills in %s:" % self.root, result.stdout)
        self.assertIn("48 current.", result.stdout)
        self.assertNotIn("modified", result.stdout)
        self.assertEqual(before, (self.tree(), files_below(other)))

    def test_status_with_bbrelay_root_without_a_board(self):
        # Task 2.1: a root named by BBRELAY_ROOT needs no board and gets no file.
        empty = self.temporary / "empty"
        empty.mkdir()
        result = self.run_cli("skills", "status",
                              environment=clean_environment(BBRELAY_ROOT=str(empty)))
        self.assertExit(result, 0)
        self.assertIn("bbrelay skills in %s:" % empty, result.stdout)
        self.assertIn("48 missing.", result.stdout)
        self.assertEqual(list(empty.iterdir()), [])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_removal_with_one_modified_copy(self):
        self.init_board()
        edited = self.copy("bbrelay-runner/SKILL.md", ".claude/skills")
        edited.write_bytes(edited.read_bytes() + b"\nEdited.\n")
        result = self.run_cli("skills", "remove")
        self.assertExit(result, 0)
        self.assertIn("Kept .claude/skills/bbrelay-runner/SKILL.md", result.stdout)
        self.assertIn("47 bbrelay skill files removed, 1 kept.", result.stdout)
        self.assertTrue(edited.is_file())
        remaining = sorted(str(path.relative_to(self.root))
                           for folder in FOLDERS for path in (self.root / folder).rglob("*")
                           if "bbrelay-" in str(path.relative_to(self.root)))
        self.assertEqual(remaining, [".claude/skills/bbrelay-runner",
                                     ".claude/skills/bbrelay-runner/SKILL.md"])
        for name in bbrelay.OPENSPEC_SKILLS["runner"]:
            self.assertTrue((self.root / ".claude/skills" / name / "SKILL.md").is_file())
        self.assertTrue(self.board.board_json.is_file())

    def test_removal_of_the_leave_skill(self):
        self.init_board()
        result = self.run_cli("skills", "remove")
        self.assertExit(result, 0)
        self.assertIn("48 bbrelay skill files removed, 0 kept.", result.stdout)
        remaining = [str(path.relative_to(self.root))
                     for folder in FOLDERS for path in (self.root / folder).rglob("*")
                     if "bbrelay-" in str(path.relative_to(self.root))]
        self.assertEqual(remaining, [])
        for folder in FOLDERS:
            for names in bbrelay.OPENSPEC_SKILLS.values():
                for name in names:
                    self.assertTrue((self.root / folder / name / "SKILL.md").is_file())

    def test_removal_uses_bbrelay_root(self):
        # Task 2.1: the root that BBRELAY_ROOT names, not the directory the command runs in.
        self.init_board()
        outside = self.temporary / "outside"
        decoy = outside / ".claude/skills" / RUNNER
        decoy.parent.mkdir(parents=True)
        decoy.write_bytes(shipped(RUNNER))
        board_before = self.tree()
        outside_before = files_below(outside)
        result = self.run_cli("skills", "remove", cwd=outside,
                              environment=clean_environment(BBRELAY_ROOT=str(self.root)))
        self.assertExit(result, 0)
        self.assertIn("48 bbrelay skill files removed, 0 kept.", result.stdout)
        remaining = [str(path.relative_to(self.root))
                     for folder in FOLDERS for path in (self.root / folder).rglob("*")
                     if "bbrelay-" in str(path.relative_to(self.root))]
        self.assertEqual(remaining, [])
        self.assertEqual(board_before, self.tree())
        self.assertTrue(self.board.board_json.is_file())
        self.assertEqual(outside_before, files_below(outside))

    def test_removal_keeps_unrelated_files_in_a_role_skill(self):
        self.init_board()
        note = self.root / ".agents/skills/bbrelay-planner/notes.md"
        note.write_text("Mine.\n", encoding="utf-8")
        self.assertExit(self.run_cli("skills", "remove"), 0)
        self.assertTrue(note.is_file())
        self.assertFalse((self.root / ".agents/skills/bbrelay-planner/SKILL.md").exists())


class FreshnessTest(InstallTestCase):
    def assertJoinRefused(self, role, harness, *texts):
        result = self.run_cli("join", role, "--harness", harness)
        self.assertExit(result, 2)
        for text in texts:
            self.assertIn(text, result.stderr)
        self.assertIn("Nothing was registered.", result.stderr)
        self.assertEqual(sorted(path.name for path in self.board.roles.iterdir()), [])
        return result

    def test_outdated_copy(self):
        # The installed CLI ships today's runner skill and knows EARLIER as a release.
        cli, skill = self.releases()
        skill.write_bytes(shipped(RUNNER))
        self.assertExit(self.run_cli("init", cli=cli), 0)
        add_openspec_skills(self.root)
        # After that board's `init`, the copy goes back to the earlier release's text.
        self.copy(RUNNER).write_bytes(EARLIER)
        result = self.run_cli("join", "runner", "--harness", "codex", cli=cli)
        self.assertExit(result, 2)
        self.assertIn("%s (outdated)" % RUNNER, result.stderr)
        self.assertIn(str(self.root / ".agents/skills"), result.stderr)
        self.assertIn("bbrelay init", result.stderr)
        self.assertEqual(list(self.board.roles.iterdir()), [])
        self.assertExit(self.run_cli("init", cli=cli), 0)
        self.assertExit(self.run_cli("join", "runner", "--harness", "codex", cli=cli), 0)

    def test_cli_updated_without_skill_changes(self):
        self.init_board()
        copies = [self.copy(relative, folder)
                  for folder in FOLDERS for relative in bbrelay.skill_paths()]
        before = [(path.stat().st_ino, path.stat().st_mtime_ns, path.read_bytes())
                  for path in copies]
        newer = cli_copy(self.temporary / "newer", version="0.1.1")
        # The newer release refuses the earlier board (design D15).
        refused = self.run_cli("join", "runner", "--harness", "claude-code", cli=newer)
        self.assertExit(refused, 2)
        shutil.rmtree(str(self.board.dir))
        result = self.run_cli("init", cli=newer)
        self.assertExit(result, 0)
        self.assertIn("0 files written, 48 already current", result.stdout)
        after = [(path.stat().st_ino, path.stat().st_mtime_ns, path.read_bytes())
                 for path in copies]
        self.assertEqual(after, before)
        description = json.loads(self.board.board_json.read_text(encoding="utf-8"))
        self.assertEqual(description["cli_version"], "0.1.1")
        result = self.run_cli("join", "runner", "--harness", "claude-code", cli=newer)
        self.assertExit(result, 0)

    def test_windows_line_endings(self):
        self.init_board()
        for relative in bbrelay.skill_paths():
            path = self.copy(relative, ".claude/skills")
            path.write_bytes(b"\xef\xbb\xbf" + shipped(relative).replace(b"\n", b"\r\n"))
        self.assertExit(self.run_cli("join", "runner", "--harness", "claude-code"), 0)
        states = self.skills_status()
        self.assertEqual(set(states.values()), {"current"})
        result = self.run_cli("init")
        self.assertIn("0 files written, 48 already current", result.stdout)
        self.assertTrue(self.copy(RUNNER, ".claude/skills").read_bytes().startswith(
            b"\xef\xbb\xbf"))

    def test_modified_or_missing_copy(self):
        self.init_board()
        edited = self.copy("bbrelay-planner/SKILL.md", ".rovodev/skills")
        edited.write_bytes(edited.read_bytes() + b"\nEdited.\n")
        self.copy("bbrelay-runner/agents/openai.yaml", ".rovodev/skills").unlink()
        self.assertJoinRefused("coordinator", "rovodev",
                               "bbrelay-planner/SKILL.md (modified)",
                               "bbrelay-runner/agents/openai.yaml (missing)",
                               "restore it or remove it first")
        self.assertExit(self.run_cli("join", "coordinator", "--harness", "claude-code"), 0)

    def test_verifier_without_its_skill(self):
        self.init_board(openspec=False)
        add_openspec_skills(self.root, skip=("openspec-verify-change",))
        self.assertJoinRefused("verifier", "claude-code", "openspec-verify-change",
                               str(self.root / ".claude/skills"))

    def test_skills_in_another_folder_do_not_count(self):
        self.init_board(openspec=False)
        add_openspec_skills(self.root, folders=(".claude/skills",))
        result = self.assertJoinRefused("archiver", "pi", "openspec-sync-specs and "
                                        "openspec-archive-change",
                                        str(self.root / ".agents/skills"))
        self.assertIn("which are missing", result.stderr)
        self.assertExit(self.run_cli("join", "archiver", "--harness", "claude-code"), 0)

    def test_required_skills_of_each_worker(self):
        self.init_board(openspec=False)
        for role in bbrelay.WORKERS:
            with self.subTest(role=role):
                result = self.run_cli("join", role, "--harness", "opencode")
                self.assertExit(result, 2)
                for name in bbrelay.OPENSPEC_SKILLS[role]:
                    self.assertIn(name, result.stderr)
        self.assertExit(self.run_cli("join", "coordinator", "--harness", "opencode"), 0)

    def test_leave_skill_missing(self):
        self.init_board()
        (self.root / ".claude" / "skills" / "bbrelay-leave" / "SKILL.md").unlink()
        self.assertJoinRefused("coordinator", "claude-code",
                               "bbrelay-leave/SKILL.md (missing)", "bbrelay init")
        self.assertExit(self.run_cli("init"), 0)
        self.assertExit(self.run_cli("join", "coordinator", "--harness", "claude-code"), 0)

    def test_linked_openspec_skills(self):
        self.init_board(openspec=False)
        add_openspec_skills(self.root, folders=(".agents/skills",))
        claude = self.root / ".claude" / "skills"
        for name in bbrelay.OPENSPEC_SKILLS["planner"]:
            os.symlink("../../.agents/skills/" + name, str(claude / name))
        self.assertExit(self.run_cli("join", "planner", "--harness", "claude-code"), 0)

    def test_mistral_vibe_openspec_skills_in_shared_folder(self):
        self.init_board(openspec=False)
        add_openspec_skills(self.root, folders=(".agents/skills",))
        self.assertExit(self.run_cli("join", "planner", "--harness", "mistral-vibe"), 0)

    def test_mistral_vibe_openspec_skills_in_vibe_folder(self):
        self.init_board(openspec=False)
        add_openspec_skills(self.root, folders=(".vibe/skills",))
        self.assertExit(self.run_cli("join", "runner", "--harness", "mistral-vibe"), 0)

    def test_mistral_vibe_openspec_skills_split_across_folders(self):
        self.init_board(openspec=False)
        for folder, skill in ((".vibe/skills", "openspec-sync-specs"),
                              (".agents/skills", "openspec-archive-change")):
            path = self.root / folder / skill / "SKILL.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("---\nname: %s\n---\n" % skill, encoding="utf-8")
        self.assertExit(self.run_cli("join", "archiver", "--harness", "mistral-vibe"), 0)

    def test_mistral_vibe_openspec_skills_in_neither_folder(self):
        self.init_board(openspec=False)
        add_openspec_skills(self.root, folders=(".claude/skills",))
        result = self.assertJoinRefused(
            "archiver", "mistral-vibe",
            "openspec-sync-specs and openspec-archive-change",
            str(self.root / ".vibe/skills"),
            str(self.root / ".agents/skills"),
        )
        self.assertIn("which are missing", result.stderr)

    def test_pi_verifier_does_not_accept_vibe_folder_openspec_skill(self):
        self.init_board(openspec=False)
        add_openspec_skills(self.root, folders=(".vibe/skills",))
        result = self.assertJoinRefused(
            "verifier", "pi",
            "openspec-verify-change",
            str(self.root / ".agents/skills"),
        )
        self.assertNotIn(".vibe/skills", result.stderr)

    def test_mistral_vibe_outdated_copy_in_vibe_folder_refuses(self):
        cli, skill = self.releases()
        skill.write_bytes(shipped(RUNNER))
        self.assertExit(self.run_cli("init", cli=cli), 0)
        add_openspec_skills(self.root)
        self.copy(RUNNER, ".vibe/skills").write_bytes(EARLIER)
        result = self.run_cli("join", "runner", "--harness", "mistral-vibe", cli=cli)
        self.assertExit(result, 2)
        self.assertIn("%s (outdated)" % RUNNER, result.stderr)
        self.assertIn(str(self.root / ".vibe/skills"), result.stderr)
        self.assertIn("bbrelay init", result.stderr)
        self.assertEqual(list(self.board.roles.iterdir()), [])

    def test_mistral_vibe_modified_shared_copy_does_not_block_join(self):
        self.init_board()
        edited = self.copy("bbrelay-planner/SKILL.md", ".agents/skills")
        edited.write_bytes(edited.read_bytes() + b"\nEdited.\n")
        self.assertExit(self.run_cli("join", "planner", "--harness", "mistral-vibe"), 0)


if __name__ == "__main__":
    unittest.main()
