"""The standalone publication privacy script: Git, documents, archives and hooks."""

import importlib.machinery
import importlib.util
import io
import os
import subprocess
import sys
import tarfile
import unittest
from pathlib import Path

from .support import REPO, NEEDS_GIT, BoardTestCase, clean_environment, git

SCRIPT = REPO / ".github" / "scripts" / "privacy.py"
BASELINE = "daa8aa4badc7e2c3b81d318cbe818fb7dffa4bc8"


def load_privacy():
    loader = importlib.machinery.SourceFileLoader("bbrelay_privacy", str(SCRIPT))
    spec = importlib.util.spec_from_loader("bbrelay_privacy", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def run_privacy(cwd, *arguments):
    return subprocess.run(
        [sys.executable, "-I", "-B", str(SCRIPT)] + list(arguments),
        cwd=str(cwd), env=clean_environment(), stdin=subprocess.DEVNULL,
        capture_output=True, text=True, timeout=60)


@NEEDS_GIT
class PrivacyScriptTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.repo = self.temporary / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.name", "bbrelay test")
        git(self.repo, "config", "user.email", "1+bbrelay@users.noreply.github.com")

    def stage(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        git(self.repo, "add", name)

    def test_clean_commit_passes_the_staged_check(self):
        self.stage("README.md", "# Clean notes\n\nNothing personal.\n")
        result = run_privacy(self.repo, "staged")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_personal_address_in_a_document_is_named(self):
        self.stage("README.md", "Contact someone@private-company.com for access.\n")
        result = run_privacy(self.repo, "staged")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("README.md", result.stderr)
        self.assertIn("personal mailbox", result.stderr)

    def test_home_path_in_a_document_is_named(self):
        self.stage("docs/notes.md", "Copied from /home/jdoe/private/notes.md.\n")
        result = run_privacy(self.repo, "staged")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("docs/notes.md", result.stderr)
        self.assertIn("personal profile path", result.stderr)

    def test_files_checks_text_files_and_tar_members(self):
        clean = self.temporary / "clean.tar"
        with tarfile.open(str(clean), "w") as tar:
            data = b"Clean release notes.\n"
            info = tarfile.TarInfo("bbrelay-0.1.0/README.md")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        result = run_privacy(self.repo, "files", str(clean))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

        dirty = self.temporary / "dirty.tar"
        with tarfile.open(str(dirty), "w") as tar:
            data = b"Copied from /Users/jdoe/Desktop/notes.md.\n"
            info = tarfile.TarInfo("bbrelay-0.1.0/README.md")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        result = run_privacy(self.repo, "files", str(dirty))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("bbrelay-0.1.0/README.md", result.stderr)
        self.assertIn("personal profile path", result.stderr)

        text = self.temporary / "RELEASE_NOTES.md"
        text.write_text("Release notes for everyone.\n", encoding="utf-8")
        self.assertEqual(run_privacy(self.repo, "files", str(text)).returncode, 0)
        text.write_text("From /home/jdoe/notes.\n", encoding="utf-8")
        result = run_privacy(self.repo, "files", str(text))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("RELEASE_NOTES.md", result.stderr)

    def test_hooks_use_the_bbrelay_names(self):
        privacy = load_privacy()
        self.assertEqual(privacy.HOOK_SCRIPT, "bbrelay-privacy.py")
        self.assertEqual(privacy.HOOK_MANIFEST, "bbrelay-privacy.json")
        result = run_privacy(self.repo, "hooks", "install")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("installed", result.stdout)
        hooks = self.repo / ".git" / "hooks"
        self.assertTrue((hooks / "bbrelay-privacy.py").is_file())
        self.assertTrue((hooks / "bbrelay-privacy.json").is_file())
        result = run_privacy(self.repo, "hooks", "status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("current", result.stdout)

    def test_baseline_and_absence_of_other_projects(self):
        privacy = load_privacy()
        self.assertEqual(privacy.BOUNDARIES, frozenset({BASELINE}))
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("hull", text.lower())
        self.assertNotIn("release-smoke.json", text)
        self.assertNotIn("test_launcher", text)

    def test_real_repository_history_from_the_baseline(self):
        result = run_privacy(REPO, "check", "--ref", "HEAD")
        if "Expected exactly one public baseline" in result.stderr:
            self.skipTest("the clone lacks the public baseline commit")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
