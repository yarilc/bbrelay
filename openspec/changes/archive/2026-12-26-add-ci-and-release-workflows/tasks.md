# Tasks

## 1. Publication privacy script

- [x] 1.1 Add `*.yml text eol=lf` to `.gitattributes`; verify with `git check-attr eol -- .github/workflows/ci.yml` reporting `lf`
- [x] 1.2 Write the standalone `.github/scripts/privacy.py` (design "Standalone privacy script": baseline `daa8aa4badc7e2c3b81d318cbe818fb7dffa4bc8` only, `bbrelay-privacy.*` hook files, `BBRELAY_PRIVACY_PR_HEAD`, the `files` subcommand, Python 3.9, no Hull names); verify with new `tests/test_privacy.py` cases for a clean commit, a personal address and a home path in a document, a tar member with a workstation path, a clean archive, the baseline constant, the hook file names and the absence of other project names, passing with `python3 -B -m unittest -v tests.test_privacy`
- [x] 1.3 Switch `AGENTS.md` to `python3 -I .github/scripts/privacy.py hooks install` and `check --ref <ref>`, with the `hull-core` hook removal step for clones that have it, and add the privacy script to `## [Unreleased]` in `CHANGELOG.md`; verify that `python3 -I .github/scripts/privacy.py hooks install` and then `hooks status` succeed in a disposable clone under `.scratch/`

## 2. Release metadata flags in `tools/pack.py`

- [x] 2.1 Add the mutually exclusive `--check-tag TAG` and `--extract-notes VERSION` to `tools/pack.py` (design "`tools/pack.py` flags"), leaving the default build unchanged; verify with new `tests/test_pack.py` cases for a valid tag, a wrong version, `v0.1`, `0.1.0`, `v0.1.0-rc.1`, a missing `[Unreleased]`, a missing, undated or empty section, the extracted notes of `0.1.0`, the flags together, and a double pack compared byte for byte with each `SHA256SUMS` checked, while every existing `tests/test_pack.py` test still passes
- [x] 2.2 Document the two flags in the "Releasing" section of `README.md` and in `CHANGELOG.md`; verify that `python3 -I tools/pack.py --check-tag v0.1.0` exits 0 and `python3 -I tools/pack.py --extract-notes 0.1.0` prints the `0.1.0` section on this repository

## 3. CI workflow

- [x] 3.1 Write `.github/workflows/ci.yml` with the triggers, read-only permissions, pinned actions, `checks`, the `tests` matrix on Python 3.9 and 3.12 and the aggregate `verify` job (design "CI structure and the `verify` check", "Static and metadata checks"), and the double packaging dry run with `sha256sum -c`, `cmp` and `privacy.py files`; verify by running the `checks` job's commands locally from the repository root, each exiting 0
- [x] 3.2 Add `tests/test_workflows.py` for the CI invariants: triggers, top-level permissions, allowed pins with tag comments, no `pull_request_target`, no `${{ github.event` inside `run:`, `runs-on: ubuntu-24.04`, the matrix versions, and `verify` with `needs: [checks, tests]`, `if: always()` and its result test; verify that it passes, and that it fails on a temporary copy that pins `actions/checkout@v7` or drops `if: always()`
- [x] 3.3 Describe the CI and the `verify` required check in the "Development" section of `README.md` and in `CHANGELOG.md`; verify that `python3 -B -m unittest -v tests.test_readme` passes

## 4. Release workflow

- [x] 4.1 Write `.github/workflows/release.yml` (design "Release workflow"): the tag trigger, `verify` calling `./.github/workflows/ci.yml`, and the `release` job with its permissions, tag check, pack, `sha256sum -c`, notes, privacy, attestation and `gh release create ... --verify-tag` steps; verify by running its check, pack, notes and privacy commands locally with `GITHUB_REF_NAME=v0.1.0`, each exiting 0
- [x] 4.2 Extend `tests/test_workflows.py` with the release invariants: tag pattern, `needs: verify`, the job permissions, the attest pin, the order of the steps, `--verify-tag` and the `bbrelay $tag` title; verify that `python3 -B -m unittest -v tests.test_workflows` passes
- [x] 4.3 Update "Installation" in `README.md` with `gh attestation verify bbrelay-<version>.tar --repo yarilc/bbrelay` and the checksum-only note, rewrite "Releasing" and the "Releases" steps of `AGENTS.md` around pushing the tag, and add the release workflow to `CHANGELOG.md` without changing `VERSION`; verify with new `tests/test_readme.py` assertions for that guidance, passing with `python3 -B -m unittest -v tests.test_readme`

## 5. Integration

- [x] 5.1 Run `python3 -B -m unittest -v` on Python 3.12 and on Python 3.9 (in a Podman container when the host has no 3.9). Run the workflows' local steps, `privacy.py check --ref HEAD` from the baseline, `actionlint` when available, and `openspec validate add-ci-and-release-workflows --strict`. Record each check in a new `## add-ci-and-release-workflows` section of `docs/validation.md`, with the GitHub-only steps (attestation, release creation, required check) as unavailable with the reason; verify that the suites pass and validation reports 0 errors and 0 warnings

## Workflow follow-up

- The maintainer makes `verify` the required status check of `main` after the workflows are pushed.
- The next version tag exercises `release.yml`; `v0.1.0` is not re-released.
