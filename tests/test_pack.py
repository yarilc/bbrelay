"""Task 7.1: the release archive that tools/pack.py builds (design D14)."""

import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import unittest

from .support import REPO, BoardTestCase, bbrelay, clean_environment, cli_copy, run_pack

VERSION = (REPO / "VERSION").read_text(encoding="utf-8").strip()
PREFIX = "bbrelay-%s" % VERSION
ARCHIVE = PREFIX + ".tar"
FILES = ["LICENSE", "bin/bbrelay"] + ["share/bbrelay/skills/" + relative
                                      for relative in bbrelay.skill_paths()]
SOURCES = FILES + ["VERSION", "tools/pack.py"]


def gnu_tar():
    path = shutil.which("tar")
    if path is None:
        return None
    result = subprocess.run([path, "--version"], capture_output=True, text=True)
    return path if "GNU tar" in result.stdout else None


def expected_names():
    directories = {""}
    for relative in FILES:
        parts = relative.split("/")[:-1]
        for index in range(1, len(parts) + 1):
            directories.add("/".join(parts[:index]))
    names = [PREFIX + "/" + (name + "/" if name else "") for name in directories]
    names += [PREFIX + "/" + relative for relative in FILES]
    return sorted(names)


class PackTest(BoardTestCase):
    def pack(self, root=REPO, name="out"):
        output = self.temporary / name
        run_pack(root, output)
        return output

    def other_checkout(self):
        """The same files, written in reverse order, with other modes and timestamps."""
        root = self.temporary / "other"
        for index, relative in enumerate(sorted(SOURCES, reverse=True)):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((REPO / relative).read_bytes())
            os.chmod(str(path), 0o600 if relative.startswith("share/") else 0o644)
            os.utime(str(path), (1000000 + index * 3600, 1700000000 - index * 7))
        for directory in sorted({path.parent for path in root.rglob("*")}, reverse=True):
            if directory != root:
                os.chmod(str(directory), 0o700)
        self.assertEqual((root / "bin" / "bbrelay").stat().st_mode & 0o777, 0o644)
        return root

    def test_entries_modes_and_owners(self):
        archive = self.pack() / ARCHIVE
        with tarfile.open(str(archive)) as tar:
            members = tar.getmembers()
            self.assertEqual([member.name.rstrip("/") for member in members],
                             [name.rstrip("/") for name in expected_names()])
            for member in members:
                with self.subTest(member=member.name):
                    self.assertTrue(member.isdir() or member.isfile())
                    self.assertEqual((member.uid, member.gid, member.uname, member.gname),
                                     (0, 0, "", ""))
                    self.assertEqual(member.mtime, 0)
                    relative = member.name[len(PREFIX) + 1:].rstrip("/")
                    if member.isdir():
                        self.assertEqual(member.mode, 0o755)
                    else:
                        self.assertEqual(member.mode, 0o755 if relative == "bin/bbrelay"
                                         else 0o644)
                        self.assertEqual(tar.extractfile(member).read(),
                                         (REPO / relative).read_bytes())
        data = archive.read_bytes()
        self.assertEqual(len(data) % 10240, 0)
        self.assertTrue(data.endswith(b"\0" * 1024))

    def test_archive_holds_the_leave_skill(self):
        archive = self.pack() / ARCHIVE
        with tarfile.open(str(archive)) as tar:
            members = {member.name: member for member in tar.getmembers()}
            base = PREFIX + "/share/bbrelay/skills/bbrelay-leave"
            for directory in (base, base + "/agents"):
                self.assertTrue(members[directory].isdir(), directory)
                self.assertEqual(members[directory].mode, 0o755, directory)
            for relative in ("SKILL.md", "agents/openai.yaml"):
                name = base + "/" + relative
                self.assertTrue(members[name].isfile(), name)
                self.assertEqual(members[name].mode, 0o644, name)
            skill_files = [name for name, member in members.items()
                           if name.startswith(PREFIX + "/share/bbrelay/skills/")
                           and member.isfile()]
            self.assertEqual(len(skill_files), 12)

    def test_sha256sums(self):
        output = self.pack()
        digest = hashlib.sha256((output / ARCHIVE).read_bytes()).hexdigest()
        self.assertEqual((output / "SHA256SUMS").read_text(encoding="ascii"),
                         "%s  %s\n" % (digest, ARCHIVE))
        self.assertEqual(sorted(path.name for path in output.iterdir()),
                         sorted([ARCHIVE, "SHA256SUMS"]))

    def test_two_checkouts_give_the_same_bytes(self):
        first = (self.pack() / ARCHIVE).read_bytes()
        second = (self.pack(self.other_checkout(), "other-out") / ARCHIVE).read_bytes()
        self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest())
        again = (self.pack(name="again") / ARCHIVE).read_bytes()
        self.assertEqual(first, again)

    def test_checkout_without_executable_bits(self):
        root = self.other_checkout()
        with tarfile.open(str(self.pack(root, "plain") / ARCHIVE)) as tar:
            self.assertEqual(tar.getmember(PREFIX + "/bin/bbrelay").mode, 0o755)

    @unittest.skipUnless(gnu_tar(), "GNU tar is not installed on this host")
    def test_gnu_tar_lists_and_extracts_the_archive(self):
        archive = self.pack() / ARCHIVE
        listing = subprocess.run([gnu_tar(), "-tvf", str(archive)], capture_output=True,
                                 text=True, env=clean_environment(LC_ALL="C"), timeout=60)
        self.assertEqual(listing.returncode, 0, listing.stderr)
        self.assertEqual(listing.stderr, "")
        rows = [line.split() for line in listing.stdout.splitlines()]
        self.assertEqual([row[-1] for row in rows], expected_names())
        for row in rows:
            self.assertEqual(row[1], "0/0", row)
            relative = row[-1][len(PREFIX) + 1:]
            expected = ("drwxr-xr-x" if row[-1].endswith("/") else
                        "-rwxr-xr-x" if relative == "bin/bbrelay" else "-rw-r--r--")
            self.assertEqual(row[0], expected, row)
        target = self.temporary / "extracted"
        target.mkdir()
        extracted = subprocess.run([gnu_tar(), "-xf", str(archive), "-C", str(target)],
                                   capture_output=True, text=True, timeout=60)
        self.assertEqual(extracted.returncode, 0, extracted.stderr)
        for relative in FILES:
            self.assertEqual((target / PREFIX / relative).read_bytes(),
                             (REPO / relative).read_bytes())

    def test_extracted_cli_reports_its_version(self):
        archive = self.pack() / ARCHIVE
        target = self.temporary / "extracted"
        with tarfile.open(str(archive)) as tar:
            if hasattr(tarfile, "data_filter"):
                tar.extractall(str(target), filter="data")
            else:
                tar.extractall(str(target))
        result = subprocess.run([sys.executable, "-I", str(target / PREFIX / "bin" / "bbrelay"),
                                 "--version"], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(VERSION, result.stdout)

    def test_double_pack_is_byte_identical_and_checksums_verify(self):
        first = self.pack(name="first")
        second = self.pack(name="second")
        self.assertEqual((first / ARCHIVE).read_bytes(), (second / ARCHIVE).read_bytes())
        self.assertEqual((first / "SHA256SUMS").read_bytes(),
                         (second / "SHA256SUMS").read_bytes())
        for output in (first, second):
            digest = hashlib.sha256((output / ARCHIVE).read_bytes()).hexdigest()
            self.assertEqual((output / "SHA256SUMS").read_text(encoding="ascii"),
                             "%s  %s\n" % (digest, ARCHIVE))


class PackRefusalTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.copy = cli_copy(self.temporary / "copy").parent.parent
        self.output = self.temporary / "out"
        self.output.mkdir()

    def refused(self, *texts):
        result = run_pack(self.copy, self.output, code=2)
        for text in texts:
            self.assertIn(text, result.stderr)
        self.assertIn("Nothing was written.", result.stderr)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_version_mismatch(self):
        (self.copy / "VERSION").write_text("9.9.9\n", encoding="utf-8")
        self.refused("VERSION holds 9.9.9", "bin/bbrelay reports %s" % bbrelay.VERSION)

    def test_skill_without_fingerprint(self):
        skill = self.copy / "share" / "bbrelay" / "skills" / "bbrelay-runner" / "SKILL.md"
        skill.write_bytes(skill.read_bytes() + b"\nAn edit.\n")
        self.refused("share/bbrelay/skills/bbrelay-runner/SKILL.md", "tools/fingerprints.py")

    def test_leave_skill_without_fingerprint(self):
        skill = (self.copy / "share" / "bbrelay" / "skills" / "bbrelay-leave" /
                 "SKILL.md")
        skill.write_bytes(skill.read_bytes() + b"\nAn edit.\n")
        self.refused("share/bbrelay/skills/bbrelay-leave/SKILL.md", "tools/fingerprints.py")

    def test_crlf_line_endings(self):
        license_file = self.copy / "LICENSE"
        license_file.write_bytes(license_file.read_bytes().replace(b"\n", b"\r\n"))
        self.refused("LICENSE has a byte order mark or CRLF line endings")


class ReleaseMetadataFlagsTest(BoardTestCase):
    DEFAULT_CHANGELOG = (
        "# Changelog\n\n## [Unreleased]\n\n- Pending.\n\n"
        "## [%s] - 2026-12-26\n\n### Added\n\n- First release.\n" % VERSION)

    def setUp(self):
        super().setUp()
        self.copy = cli_copy(self.temporary / "copy").parent.parent
        self.changelog = self.copy / "CHANGELOG.md"
        self.changelog.write_text(self.DEFAULT_CHANGELOG, encoding="utf-8")

    def run_args(self, *arguments, cwd=None):
        return subprocess.run(
            [sys.executable, "-I", str((cwd or self.copy) / "tools" / "pack.py")] + list(arguments),
            cwd=str(cwd or self.copy), env=clean_environment(), stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=60)

    def refused(self, arguments, *texts):
        result = self.run_args(*arguments)
        self.assertEqual(result.returncode, 2, result.stderr)
        for text in texts:
            self.assertIn(text, result.stderr)
        self.assertIn("Nothing was written.", result.stderr)
        self.assertFalse((self.copy / "dist").exists())
        return result

    def test_valid_tag(self):
        result = self.run_args("--check-tag", "v" + VERSION)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_wrong_version_names_both_versions(self):
        self.refused(("--check-tag", "v9.9.9"), "9.9.9", VERSION)

    def test_malformed_tags(self):
        for tag in ("v0.1", VERSION, "v%s-rc.1" % VERSION):
            with self.subTest(tag=tag):
                self.refused(("--check-tag", tag), tag, "major")

    def test_missing_unreleased(self):
        self.changelog.write_text(
            "# Changelog\n\n## [%s] - 2026-12-26\n\n- First release.\n" % VERSION,
            encoding="utf-8")
        self.refused(("--check-tag", "v" + VERSION), "CHANGELOG.md", "Unreleased")

    def test_missing_section(self):
        self.changelog.write_text(
            "# Changelog\n\n## [Unreleased]\n\n- Pending.\n", encoding="utf-8")
        self.refused(("--check-tag", "v" + VERSION), "CHANGELOG.md", VERSION)

    def test_undated_section(self):
        self.changelog.write_text(
            "# Changelog\n\n## [Unreleased]\n\n- Pending.\n\n"
            "## [%s]\n\n- First release.\n" % VERSION, encoding="utf-8")
        self.refused(("--check-tag", "v" + VERSION), "CHANGELOG.md", VERSION)

    def test_empty_section(self):
        self.changelog.write_text(
            "# Changelog\n\n## [Unreleased]\n\n- Pending.\n\n"
            "## [%s] - 2026-12-26\n\n## [0.0.1] - 2026-12-01\n\n- Old.\n" % VERSION,
            encoding="utf-8")
        self.refused(("--check-tag", "v" + VERSION), "CHANGELOG.md", "empty")

    def test_extract_notes_prints_the_section_body(self):
        self.changelog.write_text(
            "# Changelog\n\n## [Unreleased]\n\n- Pending.\n\n"
            "## [%s] - 2026-12-26\n\n### Added\n\n- First line.\n\n- Second line.\n\n"
            "## [0.0.1] - 2026-12-01\n\n- Old.\n" % VERSION, encoding="utf-8")
        result = self.run_args("--extract-notes", VERSION)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "### Added\n\n- First line.\n\n- Second line.\n")

    def test_extract_notes_missing_section_is_refused(self):
        self.changelog.write_text(
            "# Changelog\n\n## [Unreleased]\n\n- Pending.\n", encoding="utf-8")
        self.refused(("--extract-notes", VERSION), "CHANGELOG.md", VERSION)

    def test_flags_are_mutually_exclusive(self):
        result = self.run_args("--check-tag", "v" + VERSION,
                               "--extract-notes", VERSION)
        self.assertEqual(result.returncode, 2)
        self.assertIn("not allowed with argument", result.stderr)
        self.assertFalse((self.copy / "dist").exists())

    def test_repository_extract_notes_and_check_tag(self):
        notes = self.run_args("--extract-notes", "0.1.0", cwd=REPO)
        self.assertEqual(notes.returncode, 0, notes.stderr)
        self.assertTrue(notes.stdout.startswith("### Added\n\n- Repository scaffolding"))
        self.assertNotIn("## [0.1.0]", notes.stdout)
        self.assertEqual(notes.stdout.count("\n## ["), 0)
        self.assertTrue(notes.stdout.endswith("\n"))
        notes = self.run_args("--extract-notes", VERSION, cwd=REPO)
        self.assertEqual(notes.returncode, 0, notes.stderr)
        self.assertTrue(notes.stdout.strip())
        self.assertFalse(notes.stdout.startswith("## "))
        self.assertNotIn("## [%s]" % VERSION, notes.stdout)
        self.assertEqual(notes.stdout.count("\n## ["), 0)
        self.assertTrue(notes.stdout.endswith("\n"))
        result = self.run_args("--check-tag", "v" + VERSION, cwd=REPO)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
