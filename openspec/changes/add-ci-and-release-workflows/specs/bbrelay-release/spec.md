# Spec Delta

## ADDED Requirements

### Requirement: Continuous integration
`.github/workflows/ci.yml` SHALL run on pushes to `main`, on pull requests and through `workflow_call`, with read-only contents permission. It SHALL run the publication privacy check, the static and release metadata checks, the test suite on Python 3.9 and 3.12, and the packaging dry run. One job named `verify` SHALL succeed only when every one of them succeeded.

#### Scenario: Test failure on the oldest Python
- **WHEN** a pull request makes a test fail on Python 3.9 only
- **THEN** the `verify` job fails

#### Scenario: Every check passes
- **WHEN** a push to `main` passes the privacy, static, metadata, test and packaging checks
- **THEN** the `verify` job succeeds

#### Scenario: Skipped check
- **WHEN** a check job of `ci.yml` is skipped or cancelled
- **THEN** the `verify` job fails instead of being skipped

### Requirement: Static checks
The CI SHALL fail when a tracked file has a whitespace error that `git diff --check` reports against the empty tree, when a tracked text file holds a carriage return, or when `tools/pack.py --check-tag "v$(cat VERSION)"` refuses.

#### Scenario: CRLF in a tracked file
- **WHEN** a commit adds a tracked Markdown file with CRLF line endings
- **THEN** the static checks fail and name the file

### Requirement: Packaging dry run
The CI SHALL build the release archive twice with `tools/pack.py` into separate folders, check each with `sha256sum -c SHA256SUMS`, require the two archives and the two `SHA256SUMS` files to be byte-identical, and run the publication privacy check on the archive.

#### Scenario: Non-reproducible archive
- **WHEN** a change makes two builds of the same commit differ
- **THEN** the packaging dry run fails

### Requirement: Pinned actions
Every action that a workflow uses SHALL be a workflow of this repository or a third-party action pinned by its full 40-character commit SHA, followed by a comment naming its release tag. No workflow SHALL use `pull_request_target`.

#### Scenario: Action pinned by tag
- **WHEN** a workflow uses `actions/checkout@v7`
- **THEN** the workflow tests fail and name the line

### Requirement: Release metadata checks
`tools/pack.py --check-tag <tag>` SHALL succeed only when the tag is `v` and three numeric parts equal to `VERSION`, the pack checks pass, and `CHANGELOG.md` has `## [Unreleased]` and one dated, non-empty `## [<VERSION>] - <YYYY-MM-DD>` section. `--extract-notes <version>` SHALL print that section's body. Neither SHALL write a file.

#### Scenario: Tag that does not match VERSION
- **WHEN** `VERSION` holds `0.1.0` and the maintainer runs `tools/pack.py --check-tag v0.2.0`
- **THEN** the command names both versions and exits nonzero

#### Scenario: Version without a changelog section
- **WHEN** `VERSION` holds `0.2.0`, the CLI agrees, and `CHANGELOG.md` has no `## [0.2.0]` section
- **THEN** `tools/pack.py --check-tag v0.2.0` exits nonzero and names `CHANGELOG.md`

#### Scenario: Release notes
- **WHEN** the maintainer runs `tools/pack.py --extract-notes 0.1.0`
- **THEN** standard output holds the body of the `## [0.1.0]` section, without its heading and without the next section

### Requirement: Release workflow
A pushed tag matching `v*.*.*` SHALL run `ci.yml`, and then a job that checks the tag with `tools/pack.py --check-tag`, builds and checks the archive and `SHA256SUMS`, and checks the archive and release notes for privacy. The job SHALL then attest the build provenance of each asset and create the release `bbrelay <tag>` with those notes. A failed step SHALL publish nothing.

#### Scenario: Tag that does not match VERSION
- **WHEN** the maintainer pushes `v0.2.0` while `VERSION` holds `0.1.0`
- **THEN** the release job fails before packaging and no release is created

#### Scenario: Release from a valid tag
- **WHEN** the maintainer pushes `v0.2.0` on a commit whose `VERSION`, CLI and changelog name `0.2.0`
- **THEN** the release `bbrelay v0.2.0` holds `bbrelay-0.2.0.tar` and `SHA256SUMS`, each with a provenance attestation, and its notes are the changelog section

### Requirement: Publication privacy check
`.github/scripts/privacy.py` SHALL be bbrelay's own standard-library check for personal data and workstation paths. It SHALL check the commits after the public baseline `daa8aa4badc7e2c3b81d318cbe818fb7dffa4bc8`, documents and release files, and install local Git hooks. It SHALL name no other project and need no other repository.

#### Scenario: Personal address in a document
- **WHEN** a commit adds a personal e-mail address to `README.md` and the privacy check runs on it
- **THEN** it exits nonzero and names the file

#### Scenario: Workstation path in an archive
- **WHEN** the privacy check runs on a tar whose file holds a path below a personal home folder
- **THEN** it exits nonzero and names the member

#### Scenario: Clean history
- **WHEN** the privacy check runs on the repository's history from the baseline
- **THEN** it exits with code 0

### Requirement: Release verification documentation
`README.md` SHALL show how to check a release with `gh attestation verify` for the archive, and with `SHA256SUMS` alone when `gh` is not available, which proves integrity but not provenance. Its "Releasing" section SHALL describe the tag-driven release workflow.

#### Scenario: Documented verification
- **WHEN** a test reads the README's "Installation" and "Releasing" sections
- **THEN** they hold `gh attestation verify bbrelay-<version>.tar --repo yarilc/bbrelay`, the checksum-only note and the release workflow
