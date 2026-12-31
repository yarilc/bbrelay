#!/usr/bin/env -S python3 -I
"""Add the fingerprints of the current bbrelay skills to bin/bbrelay (design D12).

The CLI embeds the SHA-256 of the normalized text of every bbrelay skill file
that bbrelay has shipped, so that `init` and `skills remove` recognize their
own copies from any release. This script adds the files in
share/bbrelay/skills/ to that list. It never removes an entry, and a second
run changes nothing.
"""

import ast
import importlib.machinery
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "bin" / "bbrelay"
BEGIN = "# BEGIN RELEASED FINGERPRINTS\n"
END = "# END RELEASED FINGERPRINTS\n"
NAME = "RELEASED_FINGERPRINTS = "


def load_cli():
    loader = importlib.machinery.SourceFileLoader("bbrelay_cli", str(CLI))
    spec = importlib.util.spec_from_loader("bbrelay_cli", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def render(fingerprints):
    lines = [BEGIN, NAME + "{\n"]
    for relative in sorted(fingerprints):
        lines.append('    "%s": (\n' % relative)
        for value in sorted(fingerprints[relative]):
            lines.append('        "%s",\n' % value)
        lines.append("    ),\n")
    lines.append("}\n")
    lines.append(END)
    return "".join(lines)


def main():
    text = CLI.read_text(encoding="utf-8")
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        sys.exit("fingerprints.py: %s needs exactly one fingerprint block" % CLI)
    start = text.index(BEGIN)
    end = text.index(END) + len(END)
    block = text[start + len(BEGIN):end - len(END)]
    if not block.startswith(NAME):
        sys.exit("fingerprints.py: the fingerprint block must start with %r" % NAME.strip())
    fingerprints = {key: set(values)
                    for key, values in ast.literal_eval(block[len(NAME):]).items()}
    cli = load_cli()
    files = cli.shipped_skills(ROOT / "share" / "bbrelay" / "skills")
    added = []
    for relative in sorted(files):
        value = cli.fingerprint(files[relative])
        if value not in fingerprints.setdefault(relative, set()):
            fingerprints[relative].add(value)
            added.append(relative)
    updated = text[:start] + render(fingerprints) + text[end:]
    if updated == text:
        print("The fingerprint list already holds every bbrelay skill file; %s is unchanged."
              % CLI.relative_to(ROOT))
        return 0
    temporary = CLI.with_name(".bbrelay.fingerprints.tmp")
    temporary.write_text(updated, encoding="utf-8")
    os.chmod(str(temporary), CLI.stat().st_mode & 0o7777)
    os.replace(str(temporary), str(CLI))
    for relative in added:
        print("Added the fingerprint of %s" % relative)
    print("Updated %s." % CLI.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
