#!/usr/bin/env -S python3 -I
"""Build the release archive bbrelay-<version>.tar and its SHA256SUMS (design D14).

The archive is an uncompressed POSIX ustar file. Every entry is below
bbrelay-<version>/ and holds only LICENSE, bin/bbrelay and the bbrelay skills.
Entries are sorted by name, with mtime 0, uid and gid 0, empty owner names,
mode 0755 for directories and the CLI, and 0644 for the rest. This script
writes the headers itself, rather than through `tarfile`, so that the bytes
depend only on the commit and never on the host or its Python version.

It refuses, and writes nothing, when VERSION and the CLI's version differ,
when a bbrelay skill file has no released fingerprint, or when a shipped file
has CRLF line endings or a byte order mark.
"""

import argparse
import datetime
import hashlib
import importlib.machinery
import importlib.util
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOCK = 512
RECORD = 20 * BLOCK
DIRECTORY_MODE = 0o755
EXECUTABLE_MODE = 0o755
FILE_MODE = 0o644
TAG = re.compile(r"v([0-9]+)\.([0-9]+)\.([0-9]+)\Z")
RELEASE_HEADING = re.compile(r"## \[([^\]\n]+)\] - ([0-9]{4})-([0-9]{2})-([0-9]{2})\Z")


class Refused(Exception):
    pass


def load_cli(root):
    loader = importlib.machinery.SourceFileLoader("bbrelay_cli", str(root / "bin" / "bbrelay"))
    spec = importlib.util.spec_from_loader("bbrelay_cli", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def octal(value, width):
    """A numeric ustar field: zero-padded octal digits and a NUL."""
    text = "%0*o" % (width - 1, value)
    if len(text) != width - 1:
        raise Refused("value %d does not fit a ustar field" % value)
    return text.encode("ascii") + b"\0"


def text_field(value, width):
    data = value.encode("utf-8")
    if len(data) > width:
        raise Refused("%r is too long for a ustar field of %d bytes" % (value, width))
    return data + b"\0" * (width - len(data))


def header(name, mode, size, directory):
    fields = [
        text_field(name, 100),
        octal(mode, 8),
        octal(0, 8),                     # uid
        octal(0, 8),                     # gid
        octal(size, 12),
        octal(0, 12),                    # mtime
        b" " * 8,                        # checksum, computed below
        b"5" if directory else b"0",     # typeflag
        b"\0" * 100,                     # linkname
        b"ustar\0",                      # magic
        b"00",                           # version
        b"\0" * 32,                      # uname
        b"\0" * 32,                      # gname
        octal(0, 8),                     # devmajor
        octal(0, 8),                     # devminor
        b"\0" * 155,                     # prefix
        b"\0" * 12,                      # padding
    ]
    block = b"".join(fields)
    assert len(block) == BLOCK
    checksum = ("%06o" % sum(block)).encode("ascii") + b"\0 "
    return block[:148] + checksum + block[156:]


def entries(root, cli, prefix):
    """The archive's entries: (name, mode, data or None for a directory)."""
    files = {"LICENSE": (root / "LICENSE").read_bytes(),
             "bin/bbrelay": (root / "bin" / "bbrelay").read_bytes()}
    skills = cli.shipped_skills(root / "share" / "bbrelay" / "skills")
    for relative, data in skills.items():
        files["share/bbrelay/skills/" + relative] = data
    directories = {""}
    for relative in files:
        parts = relative.split("/")[:-1]
        for index in range(1, len(parts) + 1):
            directories.add("/".join(parts[:index]))
    result = []
    for relative in directories:
        name = prefix + "/" + (relative + "/" if relative else "")
        result.append((name, DIRECTORY_MODE, None))
    for relative, data in files.items():
        mode = EXECUTABLE_MODE if relative == "bin/bbrelay" else FILE_MODE
        result.append((prefix + "/" + relative, mode, data))
    return sorted(result, key=lambda entry: entry[0]), files


def check(root, cli):
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    if version != cli.VERSION:
        raise Refused("VERSION holds %s, but bin/bbrelay reports %s: update both to the same "
                      "version" % (version, cli.VERSION))
    missing = cli.missing_fingerprints(cli.shipped_skills(root / "share" / "bbrelay" / "skills"))
    if missing:
        raise Refused("these skill files have no released fingerprint: %s. Run "
                      "`python3 -I tools/fingerprints.py` and commit the CLI"
                      % ", ".join("share/bbrelay/skills/" + path for path in missing))
    return version


def changelog_lines(root):
    path = root / "CHANGELOG.md"
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise Refused("cannot read CHANGELOG.md: %s" % (error.strerror or error)) from None


def changelog_sections(lines):
    """The top-level `## [name] ...` sections as (heading, name, start, end) tuples."""
    headings = []
    for index, line in enumerate(lines):
        if line.startswith("## ["):
            closing = line.find("]")
            if closing == -1:
                headings.append((line, None, index))
            else:
                headings.append((line, line[4:closing], index))
    sections = []
    for position, (heading, name, start) in enumerate(headings):
        end = headings[position + 1][2] if position + 1 < len(headings) else len(lines)
        sections.append((heading, name, start, end))
    return sections


def release_body(lines, heading, start, end):
    body = [line for line in lines[start + 1:end]]
    while body and not body[0].strip():
        body.pop(0)
    while body and not body[-1].strip():
        body.pop()
    if not any(line.strip() for line in body):
        raise Refused("CHANGELOG.md section %r is empty" % heading)
    return "\n".join(body)


def require_changelog_order(lines):
    sections = changelog_sections(lines)
    unreleased = [index for index, section in enumerate(sections)
                  if section[1] == "Unreleased"]
    if not unreleased:
        raise Refused("CHANGELOG.md has no ## [Unreleased] section before its releases")
    first_release = next((index for index, section in enumerate(sections)
                          if section[1] != "Unreleased"), len(sections))
    if len(unreleased) != 1 or unreleased[0] > first_release:
        raise Refused("CHANGELOG.md must hold ## [Unreleased] before its first release section")


def check_tag(root, cli, tag):
    if not TAG.fullmatch(tag):
        raise Refused("tag %r is not v<major>.<minor>.<patch>" % tag)
    version = check(root, cli)
    if tag != "v" + version:
        raise Refused("tag %s names version %s, but VERSION holds %s"
                      % (tag, tag[1:], version))
    lines = changelog_lines(root)
    require_changelog_order(lines)
    matches = []
    for heading, name, start, end in changelog_sections(lines):
        if name != version:
            continue
        if not RELEASE_HEADING.fullmatch(heading):
            continue
        match = RELEASE_HEADING.fullmatch(heading)
        try:
            datetime.date(int(match.group(2)), int(match.group(3)), int(match.group(4)))
        except ValueError:
            continue
        matches.append((heading, start, end))
    if len(matches) != 1:
        raise Refused("CHANGELOG.md needs exactly one dated ## [%s] - YYYY-MM-DD section"
                      % version)
    heading, start, end = matches[0]
    release_body(lines, heading, start, end)


def extract_notes(root, version):
    lines = changelog_lines(root)
    matches = []
    for heading, name, start, end in changelog_sections(lines):
        if name == version and RELEASE_HEADING.fullmatch(heading):
            match = RELEASE_HEADING.fullmatch(heading)
            try:
                datetime.date(int(match.group(2)), int(match.group(3)), int(match.group(4)))
            except ValueError:
                continue
            matches.append((heading, start, end))
    if len(matches) != 1:
        raise Refused("CHANGELOG.md needs exactly one dated ## [%s] - YYYY-MM-DD section"
                      % version)
    heading, start, end = matches[0]
    return release_body(lines, heading, start, end)


def build(root, output):
    cli = load_cli(root)
    version = check(root, cli)
    prefix = "bbrelay-%s" % version
    listed, files = entries(root, cli, prefix)
    for relative, data in sorted(files.items()):
        if data.startswith(b"\xef\xbb\xbf") or b"\r\n" in data:
            raise Refused("%s has a byte order mark or CRLF line endings. The release ships "
                          "LF text, as .gitattributes keeps it: run `git add --renormalize .` "
                          "and check out the file again" % relative)
    chunks = []
    for name, mode, data in listed:
        chunks.append(header(name, mode, len(data or b""), data is None))
        if data:
            chunks.append(data + b"\0" * (-len(data) % BLOCK))
    chunks.append(b"\0" * (2 * BLOCK))
    archive = b"".join(chunks)
    archive += b"\0" * (-len(archive) % RECORD)
    name = prefix + ".tar"
    digest = hashlib.sha256(archive).hexdigest()
    output.mkdir(parents=True, exist_ok=True)
    for target, data in ((output / name, archive),
                         (output / "SHA256SUMS", ("%s  %s\n" % (digest, name)).encode("ascii"))):
        temporary = output / (".%s.tmp" % target.name)
        temporary.write_bytes(data)
        os.replace(str(temporary), str(target))
    return output / name, digest


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build bbrelay-<version>.tar and SHA256SUMS.")
    parser.add_argument("--output", type=Path, default=ROOT / "dist", metavar="DIR",
                        help="the folder for the archive and SHA256SUMS (default: dist/)")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check-tag", metavar="TAG",
                       help="check TAG against VERSION, the CLI and CHANGELOG.md without writing")
    modes.add_argument("--extract-notes", metavar="VERSION",
                       help="print the CHANGELOG.md section of VERSION without writing")
    arguments = parser.parse_args(argv)
    try:
        if arguments.check_tag is not None:
            check_tag(ROOT, load_cli(ROOT), arguments.check_tag)
            return 0
        if arguments.extract_notes is not None:
            body = extract_notes(ROOT, arguments.extract_notes)
            sys.stdout.write(body + "\n")
            return 0
        path, digest = build(ROOT, arguments.output)
    except Refused as error:
        sys.stderr.write("pack.py: %s. Nothing was written.\n" % str(error).rstrip("."))
        return 2
    except Exception as error:
        sys.stderr.write("pack.py: %s. Nothing was written.\n" % str(error).rstrip("."))
        return 1
    print("Wrote %s" % path)
    print("SHA-256 %s" % digest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
