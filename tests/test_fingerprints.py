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
EARLIER = {
    "bbrelay-archiver/SKILL.md": (
        "011e054cfe01d7cb99d27d44a5ae6bbce635ab01f5a793d131a5c36d64091878",
        "b2dcdb298ee811ee465e6c6346755056295c9c58f953829555c54bc648a13e27"),
    "bbrelay-coordinator/SKILL.md": (
        "1e42a48472856f82e41a31d421230f0939ef1f124e31567890c89595699bca2a",),
    "bbrelay-planner/SKILL.md": (
        "ef2de69071a60fb9dd0e6e22fc480501ec02e49be6fab95bf5f8f4668f12916c",),
    "bbrelay-runner/SKILL.md": (
        "b9460d40fa36342b03c4260cc70bc72304d463ae0c69b814fc001027b1680c47",
        "ca7cb2b87e2762005a7d34b6911ed07480076e6e4b46f89334ec8e8718ee17b5"),
    "bbrelay-verifier/SKILL.md": (
        "7dc8ee82bf22e6b24bdb1944d531da24d607c45196e38afd200495da322f10ee",
        "ebcf304cd73bf04aa613b6b872ab84ae205c0361ef4f8e41834fcac878320371"),
}
EARLIER.update({"bbrelay-%s/agents/openai.yaml" % role: (
    "a1499d95abd8447558c535fe5554adcc3c9b988a0a39264a6283d430effe1e94",)
    for role in ("coordinator", "planner", "runner", "verifier", "archiver")})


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
        self.assertEqual(missing, [], "bbrelay skill files without a released fingerprint: %s; "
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

    def test_list_keys_are_bbrelay_skill_files(self):
        self.assertLessEqual(set(bbrelay.RELEASED_FINGERPRINTS), set(bbrelay.skill_paths()))
        for values in bbrelay.RELEASED_FINGERPRINTS.values():
            for value in values:
                self.assertRegex(value, r"\A[0-9a-f]{64}\Z")

    def test_earlier_fingerprints_are_kept(self):
        for relative, values in EARLIER.items():
            with self.subTest(file=relative):
                for value in values:
                    self.assertIn(value, bbrelay.RELEASED_FINGERPRINTS.get(relative, ()))

    def test_leave_skill_files_have_fingerprints(self):
        for relative in ("bbrelay-leave/SKILL.md", "bbrelay-leave/agents/openai.yaml"):
            with self.subTest(file=relative):
                self.assertIn(relative, bbrelay.RELEASED_FINGERPRINTS)
                self.assertIn(bbrelay.fingerprint((SKILLS / relative).read_bytes()),
                              bbrelay.RELEASED_FINGERPRINTS[relative])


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
