"""Task 6.4: the released fingerprint list and tools/fingerprints.py (design D12)."""

import hashlib
import importlib.machinery
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

from .support import REPO, bbrelay, cli_copy, run_fingerprints

SKILLS = REPO / "share" / "bbrelay" / "skills"


class NormalizationTest(unittest.TestCase):
    def test_bom_and_crlf(self):
        normalize = bbrelay.normalize_skill
        self.assertEqual(normalize(b"\xef\xbb\xbfa\r\nb\r\n"), b"a\nb\n")
        self.assertEqual(normalize(b"a\nb\n"), b"a\nb\n")

    def test_nothing_else_changes(self):
        normalize = bbrelay.normalize_skill
        for data in (b"a\rb\n", b"a\n\xef\xbb\xbfb", b"  a \t\n", b"a\n\n\n", b"a", b""):
            self.assertEqual(normalize(data), data)
        self.assertEqual(normalize(b"\xef\xbb\xbf\xef\xbb\xbfa"), b"\xef\xbb\xbfa")
        self.assertEqual(normalize(b"a\r\r\n"), b"a\r\n")

    def test_fingerprint_is_the_sha256_of_the_normalized_text(self):
        self.assertEqual(bbrelay.fingerprint(b"\xef\xbb\xbfa\r\n"),
                         hashlib.sha256(b"a\n").hexdigest())


class ReleasedListTest(unittest.TestCase):
    def assertFingerprinted(self, directory, cli=bbrelay):
        missing = cli.missing_fingerprints(cli.shipped_skills(directory))
        self.assertEqual(missing, [], "role skill files without a released fingerprint: %s; "
                                      "run tools/fingerprints.py" % ", ".join(missing))

    def test_every_skill_file_has_its_fingerprint(self):
        self.assertFingerprinted(SKILLS)

    def test_edited_skill_without_an_updated_list(self):
        temporary = Path(tempfile.mkdtemp(prefix="bbrelay-test-"))
        self.addCleanup(shutil.rmtree, str(temporary), True)
        copy = temporary / "skills"
        shutil.copytree(str(SKILLS), str(copy))
        skill = copy / "bbrelay-runner" / "SKILL.md"
        skill.write_bytes(skill.read_bytes() + b"\nAn edit.\n")
        with self.assertRaises(AssertionError) as caught:
            self.assertFingerprinted(copy)
        self.assertIn("bbrelay-runner/SKILL.md", str(caught.exception))
        self.assertNotIn("bbrelay-planner", str(caught.exception))

    def test_list_keys_are_role_skill_files(self):
        self.assertLessEqual(set(bbrelay.RELEASED_FINGERPRINTS), set(bbrelay.skill_paths()))
        for values in bbrelay.RELEASED_FINGERPRINTS.values():
            for value in values:
                self.assertRegex(value, r"\A[0-9a-f]{64}\Z")


class FingerprintsToolTest(unittest.TestCase):
    def setUp(self):
        self.temporary = Path(tempfile.mkdtemp(prefix="bbrelay-test-"))
        self.addCleanup(shutil.rmtree, str(self.temporary), True)
        self.cli = cli_copy(self.temporary / "copy")

    def test_complete_list_is_left_unchanged(self):
        before = self.cli.read_bytes()
        output = run_fingerprints(self.cli)
        self.assertIn("is unchanged", output)
        self.assertEqual(self.cli.read_bytes(), before)

    def test_running_twice_changes_nothing(self):
        skill = self.cli.parent.parent / "share" / "bbrelay" / "skills" / "bbrelay-runner" / \
            "SKILL.md"
        old = skill.read_bytes()
        skill.write_bytes(old + b"\nAn edit.\n")
        mode = self.cli.stat().st_mode
        output = run_fingerprints(self.cli)
        self.assertIn("Added the fingerprint of bbrelay-runner/SKILL.md", output)
        self.assertEqual(output.count("Added"), 1)
        self.assertEqual(self.cli.stat().st_mode, mode)
        once = self.cli.read_bytes()
        self.assertIn("is unchanged", run_fingerprints(self.cli))
        self.assertEqual(self.cli.read_bytes(), once)
        updated = load_cli_from(self.cli)
        values = updated.RELEASED_FINGERPRINTS["bbrelay-runner/SKILL.md"]
        self.assertIn(bbrelay.fingerprint(old), values)
        self.assertIn(bbrelay.fingerprint(skill.read_bytes()), values)
        self.assertEqual(list(values), sorted(values))
        self.assertEqual(updated.missing_fingerprints(
            updated.shipped_skills(skill.parent.parent)), [])


def load_cli_from(path):
    loader = importlib.machinery.SourceFileLoader("bbrelay_copy", str(path))
    spec = importlib.util.spec_from_loader("bbrelay_copy", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


if __name__ == "__main__":
    unittest.main()
