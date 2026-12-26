#!/usr/bin/env -S python3 -I
"""Build the release archive bbrelay-<version>.tar and its SHA256SUMS (design D14).

The archive is an uncompressed POSIX ustar file. Every entry is below
bbrelay-<version>/ and holds only LICENSE, bin/bbrelay and the role skills.
Entries are sorted by name, with mtime 0, uid and gid 0, empty owner names,
mode 0755 for directories and the CLI, and 0644 for the rest. This script
writes the headers itself, rather than through `tarfile`, so that the bytes
depend only on the commit and never on the host or its Python version.

It refuses, and writes nothing, when VERSION and the CLI's version differ,
when a role skill file has no released fingerprint, or when a shipped file
has CRLF line endings or a byte order mark.
"""

import argparse
import hashlib
import importlib.machinery
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOCK = 512
RECORD = 20 * BLOCK
DIRECTORY_MODE = 0o755
EXECUTABLE_MODE = 0o755
FILE_MODE = 0o644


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
        raise Refused("these role skill files have no released fingerprint: %s. Run "
                      "`python3 -I tools/fingerprints.py` and commit the CLI"
                      % ", ".join("share/bbrelay/skills/" + path for path in missing))
    return version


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
    arguments = parser.parse_args(argv)
    try:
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
