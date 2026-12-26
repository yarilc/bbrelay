"""Task 6.2: the CLI finds its role skills from its own resolved path (design D14)."""

import os
import shutil
import tarfile
import unittest

from .support import BIN, REPO, BoardTestCase, bbrelay, cli_copy

EDITED = b"\nA line that only this copy has.\n"


class SkillPathsTest(BoardTestCase):
    def installed(self, folder=".agents/skills"):
        return {relative: (self.root / folder / relative).read_bytes()
                for relative in bbrelay.skill_paths()}

    def assertInstalled(self, skills):
        expected = {relative: (skills / relative).read_bytes()
                    for relative in bbrelay.skill_paths()}
        for folder in bbrelay.SKILL_FOLDERS:
            self.assertEqual(self.installed(folder), expected, folder)

    def edited_copy(self, name):
        """A copy whose runner skill differs from the checkout's, to tell them apart."""
        cli = cli_copy(self.temporary / name)
        skill = cli.parent.parent / "share" / "bbrelay" / "skills" / "bbrelay-runner" / "SKILL.md"
        skill.write_bytes(skill.read_bytes() + EDITED)
        return cli

    def test_from_the_checkout(self):
        self.assertEqual(bbrelay.SKILLS_DIR, REPO / "share" / "bbrelay" / "skills")
        self.init_board()
        self.assertInstalled(REPO / "share" / "bbrelay" / "skills")

    def test_from_an_extracted_release(self):
        source = self.edited_copy("source").parent.parent
        archive = self.temporary / ("bbrelay-%s.tar" % bbrelay.VERSION)
        prefix = "bbrelay-%s" % bbrelay.VERSION
        with tarfile.open(str(archive), "w") as tar:
            tar.add(str(REPO / "LICENSE"), arcname=prefix + "/LICENSE")
            tar.add(str(source / "bin"), arcname=prefix + "/bin")
            tar.add(str(source / "share"), arcname=prefix + "/share")
        extracted = self.temporary / "opt"
        with tarfile.open(str(archive)) as tar:
            for member in tar.getmembers():
                self.assertTrue(member.name.startswith(prefix + "/"), member.name)
            if hasattr(tarfile, "data_filter"):
                tar.extractall(str(extracted), filter="data")
            else:
                tar.extractall(str(extracted))
        shutil.rmtree(str(source))
        home = extracted / prefix
        result = self.run_cli("init", cli=home / "bin" / "bbrelay")
        self.assertExit(result, 0)
        self.assertInstalled(home / "share" / "bbrelay" / "skills")
        self.assertTrue(self.installed()["bbrelay-runner/SKILL.md"].endswith(EDITED))

    def test_through_a_symbolic_link(self):
        cli = self.edited_copy("checkout")
        link = self.temporary / "home" / ".local" / "bin" / "bbrelay"
        link.parent.mkdir(parents=True)
        os.symlink(str(cli), str(link))
        # The interpreter gets the link's path, as through the shebang; the test does not
        # execute the link itself, since a temporary folder may be mounted noexec.
        result = self.run_cli("init", cli=link)
        self.assertExit(result, 0)
        self.assertInstalled(cli.parent.parent / "share" / "bbrelay" / "skills")
        self.assertTrue(self.installed()["bbrelay-runner/SKILL.md"].endswith(EDITED))

    def test_cli_without_its_skills(self):
        alone = self.temporary / "alone" / "bin" / "bbrelay"
        alone.parent.mkdir(parents=True)
        shutil.copy2(str(BIN), str(alone))
        result = self.run_cli("init", cli=alone)
        self.assertExit(result, 2)
        self.assertIn("share/bbrelay/skills/", result.stderr)
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
