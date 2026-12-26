"""The CI and release workflows: triggers, pins, permissions and the verify gate."""

import re
import shutil
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WORKFLOWS = REPO / ".github" / "workflows"
PINS = {
    "actions/checkout": ("3d3c42e5aac5ba805825da76410c181273ba90b1", "v7.0.1"),
    "actions/setup-python": ("6d4fd22b20465ccc0f7354476588e8df7c9ca0e0", "v7.1.0"),
    "actions/attest-build-provenance": (
        "4d101475d8b20a2381f78447822ac1eab6504dd8", "v4.2.2"),
}
EVENT_EXPRESSION = re.compile(r"\$\{\{[^}]*github\.event")


def run_blocks(text):
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if stripped.startswith("run:"):
            rest = stripped[4:].strip()
            indent = len(line) - len(line.lstrip(" "))
            if rest in ("|", ">", "|-", ">-"):
                block = []
                index += 1
                while index < len(lines):
                    current = lines[index]
                    if current.strip() and len(current) - len(current.lstrip(" ")) <= indent:
                        break
                    block.append(current)
                    index += 1
                yield "\n".join(block)
                continue
            yield rest
        index += 1


def action_errors(text):
    errors = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped.startswith("uses:"):
            continue
        value = stripped[len("uses:"):].strip()
        if value.startswith("./"):
            if value != "./.github/workflows/ci.yml":
                errors.append("line %d: local workflow %s is not ci.yml" % (number, value))
            continue
        match = re.fullmatch(r"([^@\s]+)@([0-9a-f]{40})\s+#\s+(\S+)", value)
        if not match:
            errors.append("line %d: action is not pinned by a full SHA and a tag comment: %s"
                          % (number, value))
        elif PINS.get(match.group(1)) != (match.group(2), match.group(3)):
            errors.append("line %d: action %s is not an allowed pin" % (number, match.group(1)))
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("uses: actions/checkout@"):
            following = text.splitlines()[number:number + 4]
            if not any(part.strip() == "fetch-depth: 0" for part in following):
                errors.append("line %d: checkout does not use fetch-depth: 0" % number)
    return errors


def ci_errors(text):
    errors = action_errors(text)
    if "pull_request_target" in text:
        errors.append("ci.yml uses pull_request_target")
    for block in run_blocks(text):
        if EVENT_EXPRESSION.search(block):
            errors.append("ci.yml interpolates github.event inside a run block")
    if not re.search(r"(?m)^permissions:\n  contents: read\n", text):
        errors.append("ci.yml needs top-level permissions: contents: read")
    for needle in (
        "on:\n  push:\n    branches:\n      - main\n  pull_request:\n  workflow_call:\n",
        "  checks:\n    runs-on: ubuntu-24.04\n",
        "  verify:\n    name: verify\n    needs: [checks, tests]\n    if: always()\n"
        "    runs-on: ubuntu-24.04\n",
        "name: tests (Python ${{ matrix.python }})",
        "fail-fast: false",
        "python: ['3.9', '3.12']",
        "runs-on: ubuntu-24.04",
        "git diff --check \"$(git hash-object -t tree /dev/null)\" HEAD",
        "grep -lI $'\\r'",
        "tools/pack.py --check-tag \"v$(cat VERSION)\"",
        "sha256sum -c SHA256SUMS",
        "cmp \"$RUNNER_TEMP/dist-one/SHA256SUMS\" \"$RUNNER_TEMP/dist-two/SHA256SUMS\"",
        "privacy.py files",
    ):
        if needle not in text:
            errors.append("ci.yml lacks %r" % needle)
    if "needs.checks.result" not in text or "needs.tests.result" not in text:
        errors.append("ci.yml verify does not test both job results")
    if not re.search(r"needs\.checks\.result[^\n]*success", text) or \
            not re.search(r"needs\.tests\.result[^\n]*success", text):
        errors.append("ci.yml verify does not require both results to be success")
    if "python3 -B -m unittest -v" not in text:
        errors.append("ci.yml tests do not run the full suite")
    if "BBRELAY_PRIVACY_PR_HEAD: ${{ github.event.pull_request.head.sha }}" not in text:
        errors.append("ci.yml does not pass the pull request head through env")
    for line in text.splitlines():
        if line.strip().startswith("runs-on:") and line.strip() != "runs-on: ubuntu-24.04":
            errors.append("ci.yml has another runner: %s" % line.strip())
    return errors


def release_errors(text, ci_text):
    errors = action_errors(text)
    if "pull_request_target" in text:
        errors.append("release.yml uses pull_request_target")
    for block in run_blocks(text):
        if EVENT_EXPRESSION.search(block):
            errors.append("release.yml interpolates github.event inside a run block")
    if not re.search(r"(?m)^permissions:\n  contents: read\n", text):
        errors.append("release.yml needs top-level permissions: contents: read")
    for needle in (
        "on:\n  push:\n    tags:\n      - 'v[0-9]*.[0-9]*.[0-9]*'\n",
        "  verify:\n    permissions:\n      contents: read\n"
        "    uses: ./.github/workflows/ci.yml\n",
        "  release:\n    needs: verify\n    runs-on: ubuntu-24.04\n    permissions:\n"
        "      contents: write\n      id-token: write\n      attestations: write\n",
        "actions/attest-build-provenance@4d101475d8b20a2381f78447822ac1eab6504dd8 # v4.2.2",
        "--verify-tag",
        '--title "bbrelay $tag"',
    ):
        if needle not in text:
            errors.append("release.yml lacks %r" % needle)
    markers = (
        "--check-tag", "--output dist", "sha256sum -c SHA256SUMS", "--extract-notes",
        "privacy.py files", "actions/attest-build-provenance@", "gh release create",
    )
    positions = [text.find(marker) for marker in markers]
    if any(position == -1 for position in positions) or positions != sorted(positions):
        errors.append("release.yml steps are missing or out of order: %s" % (positions,))
    if "dist/bbrelay-*.tar" not in text or "dist/SHA256SUMS" not in text:
        errors.append("release.yml publishes the archive or SHA256SUMS from dist/")
    if re.search(r"(?i)github\.ref_name\s*==|\$\{\{\s*github\.ref", text):
        errors.append("release.yml interpolates the ref instead of reading GITHUB_REF_NAME")
    if "  verify:\n    name: verify\n" not in ci_text:
        errors.append("ci.yml has no verify job")
    return errors


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.ci = (WORKFLOWS / "ci.yml").read_text(encoding="utf-8")
        self.release = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")

    def test_ci_workflow_invariants(self):
        self.assertEqual([], ci_errors(self.ci))

    def test_release_workflow_invariants(self):
        self.assertEqual([], release_errors(self.release, self.ci))

    def copy_with(self, name, text):
        temporary = Path(tempfile.mkdtemp(prefix="bbrelay-workflows-"))
        self.addCleanup(shutil.rmtree, str(temporary), True)
        target = temporary / ".github" / "workflows" / name
        target.parent.mkdir(parents=True)
        target.write_text(text, encoding="utf-8")
        return target

    def test_negative_copy_with_tag_pinned_action_fails(self):
        broken = self.ci.replace(
            "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1",
            "actions/checkout@v7", 1)
        target = self.copy_with("ci.yml", broken)
        errors = ci_errors(target.read_text(encoding="utf-8"))
        self.assertTrue(any("actions/checkout" in error or "pinned" in error for error in errors),
                        errors)

    def test_negative_copy_without_always_fails(self):
        broken = self.ci.replace("    if: always()\n", "", 1)
        target = self.copy_with("ci.yml", broken)
        errors = ci_errors(target.read_text(encoding="utf-8"))
        self.assertTrue(any("if: always()" in error for error in errors), errors)

    def test_negative_copy_with_event_interpolation_fails(self):
        broken = self.release.replace(
            "tag=${GITHUB_REF_NAME}", "tag=${{ github.event.ref }}", 1)
        target = self.copy_with("release.yml", broken)
        errors = release_errors(target.read_text(encoding="utf-8"), self.ci)
        self.assertTrue(any("github.event" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
