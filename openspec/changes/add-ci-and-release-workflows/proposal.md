# Proposal

## Why

bbrelay has no continuous integration: the suite, the Python 3.9 floor, the reproducible archive and the privacy of what is published are checked only by hand. Releases are packed, tagged and uploaded by hand too, with no build provenance. The privacy hooks come from `hull-core`, which couples an independent project to a sibling checkout.

## What Changes

- New `.github/workflows/ci.yml`, for pushes to `main`, pull requests and `workflow_call`, read-only, with these checks:
  - the publication privacy check;
  - static checks (whitespace errors, CRLF, release metadata);
  - the suite on Python 3.9 and 3.12;
  - a double packaging dry run (checksums, byte-identical archives, archive privacy).

  One job named `verify` reports the overall result for the required status check.
- New `.github/workflows/release.yml`, for tags `v*.*.*`:
  - it calls the CI workflow first;
  - it checks the tag against `VERSION` and `CHANGELOG.md`, builds the archive with `tools/pack.py`, and checks the archive and release notes for privacy;
  - it attests build provenance and publishes the GitHub release with `gh release create --verify-tag`.
- `tools/pack.py` gains `--check-tag TAG` and `--extract-notes VERSION`. Without them it builds exactly as today.
- New standalone `.github/scripts/privacy.py`, owned by bbrelay: standard library only, public baseline `daa8aa4badc7e2c3b81d318cbe818fb7dffa4bc8`, no Hull names or paths. It covers Git objects, documents, release files and local hooks.
- `.gitattributes` keeps `*.yml` at LF.
- Documentation:
  - `README.md` explains how to verify a release with `gh attestation verify` or with the checksum alone, and the tag-driven release;
  - `AGENTS.md` switches to the repository's own privacy hooks;
  - `CHANGELOG.md` gets an `[Unreleased]` entry.

  `VERSION` stays `0.1.0`, and the role skills do not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-release`: adds the CI workflow, pinned actions, the release metadata checks, the release workflow, the publication privacy check and the release verification documentation.

## Impact

- New files: `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `.github/scripts/privacy.py`, `tests/test_workflows.py`, `tests/test_privacy.py`.
- Changed: `tools/pack.py`, `tests/test_pack.py`, `tests/support.py` (if the tool copy needs `CHANGELOG.md`), `tests/test_readme.py`, `README.md`, `CHANGELOG.md`, `AGENTS.md`, `.gitattributes`, `docs/validation.md`.
- GitHub settings outside the repository: the maintainer makes `verify` the required check of `main`.
- No change to `bin/bbrelay`, the board format or the release archive layout.
