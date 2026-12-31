# bbrelay-release Specification

## Purpose

Defines what a bbrelay release is: the deterministic archive that `tools/pack.py` builds, its layout and assets, the version checks before a tag, how the CLI finds its skills wherever it is installed, and the user documentation.

## Requirements

### Requirement: Release archive layout
`tools/pack.py` SHALL build one uncompressed tar named `bbrelay-<version>.tar`. Every entry SHALL be below the top directory `bbrelay-<version>/`, which SHALL hold only:
- `LICENSE`;
- `bin/bbrelay`, mode `0755`;
- the six bbrelay skills below `share/bbrelay/skills/`, the five role skills and `bbrelay-leave`, each with its `SKILL.md` and `agents/openai.yaml`, mode `0644`.

Directories SHALL have mode `0755`. The archive SHALL hold no links, no tests, no planning files and no tools.

#### Scenario: Entries of a release archive
- **WHEN** a test lists the archive that `tools/pack.py` builds for version `0.1.0`
- **THEN** every entry is below `bbrelay-0.1.0/`, and the regular files are exactly `LICENSE`, `bin/bbrelay`, and the `SKILL.md` and `agents/openai.yaml` of each of the six bbrelay skills, with the modes above

### Requirement: Deterministic release archive
The archive SHALL be byte-identical on every host for the same commit. Entries SHALL be sorted by name, with `mtime` 0, uid and gid 0, empty owner and group names and the modes of "Release archive layout", whatever the checkout's modes, timestamps and file order.

#### Scenario: Two hosts, one archive
- **WHEN** the archive is built from the same commit on Linux and on Windows
- **THEN** both archives have the same SHA-256

#### Scenario: Checkout without executable bits
- **WHEN** `bin/bbrelay` has mode `0644` in the checkout and its timestamps differ from another checkout of the same commit
- **THEN** the archive is identical to the other checkout's, with `bin/bbrelay` at mode `0755`

### Requirement: Version checks before packing
`VERSION`, the version that `bbrelay --version` prints and the archive name SHALL agree. `tools/pack.py` SHALL refuse, exit nonzero and write nothing when the CLI's version differs from `VERSION`, or when a file of the bbrelay skills has no fingerprint in the CLI's released fingerprint list.

#### Scenario: Version mismatch
- **WHEN** `VERSION` holds `0.2.0` and the CLI still reports `0.1.0`
- **THEN** `tools/pack.py` names both versions, exits nonzero and writes no archive

#### Scenario: Skill without fingerprint
- **WHEN** `share/bbrelay/skills/bbrelay-runner/SKILL.md` was edited and `tools/fingerprints.py` did not run
- **THEN** `tools/pack.py` names the file and `tools/fingerprints.py`, exits nonzero and writes no archive

#### Scenario: Leave skill without fingerprint
- **WHEN** `share/bbrelay/skills/bbrelay-leave/SKILL.md` was edited and `tools/fingerprints.py` did not run
- **THEN** `tools/pack.py` names that file and `tools/fingerprints.py`, exits nonzero and writes no archive

### Requirement: Release assets
Each release SHALL be a tag `v<version>` on `main` with a GitHub release that holds `bbrelay-<version>.tar` and a `SHA256SUMS` file listing it. A published asset SHALL NOT be replaced: a fix ships as a new version. Rebuilding the archive from the tag SHALL reproduce the published SHA-256.

#### Scenario: Rebuild from the tag
- **WHEN** anyone checks out the tag `v0.1.0` and runs `tools/pack.py`
- **THEN** the archive's SHA-256 equals the one in the release's `SHA256SUMS`

### Requirement: Skills found relative to the CLI
The CLI SHALL find its bbrelay skills at `share/bbrelay/skills/` next to the parent directory of the resolved path of `bin/bbrelay`. It SHALL work the same from a checkout, from an extracted release archive and through a link to `bin/bbrelay`.

#### Scenario: Extracted release
- **WHEN** an operator extracts the release archive, puts its `bin/` on `PATH` and runs `bbrelay init` in a workspace
- **THEN** the bbrelay skills installed in the workspace, `bbrelay-leave` included, equal those in the archive

#### Scenario: Link to the CLI
- **WHEN** `~/.local/bin/bbrelay` is a symbolic link to `bin/bbrelay` of a checkout and the operator runs `bbrelay init`
- **THEN** `init` installs the checkout's bbrelay skills

### Requirement: User documentation
`README.md` SHALL describe:
- installation from a release, with the `SHA256SUMS` check, and use from a checkout;
- how to set up a group, from `bbrelay init` and the five role skills to the first unit, and how a session leaves its role with `bbrelay-leave`;
- the waiting behavior and the extra setup of each supported harness;
- the commands and exit codes of `bbrelay`;
- the operator commands, removal, and the upgrade, which starts from a new board because boards are not upgraded.

#### Scenario: Documented commands match the CLI
- **WHEN** a test compares the commands, options and exit codes in `README.md` with the CLI's help
- **THEN** every documented command and option exists, and every exit code matches

#### Scenario: Leaving a role documented
- **WHEN** a test reads the "Setting up a group" section of `README.md`
- **THEN** it shows how to invoke `bbrelay-leave` in each supported harness, and names `bbrelay leave` and `bbrelay release <role>`

#### Scenario: Interrupt exit code documented
- **WHEN** a test reads the exit code table of `README.md` and the exit code list of `bbrelay --help`
- **THEN** both list exactly the codes `0`, `1`, `2`, `3`, `4` and `130`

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
`README.md` SHALL show how to check a release with `gh attestation verify` for the archive, and with `SHA256SUMS` alone when `gh` is not available, which proves integrity but not provenance. Its "Releasing" section SHALL describe the tag-driven release workflow. Its first step SHALL name every version reference to update: `VERSION`, the `VERSION` constant in `bin/bbrelay`, `CHANGELOG.md`, and the version, tag, archive and folder names in `README.md`.

#### Scenario: Documented verification
- **WHEN** a test reads the README's "Installation" and "Releasing" sections
- **THEN** they hold `gh attestation verify bbrelay-<version>.tar --repo yarilc/bbrelay`, the checksum-only note and the release workflow

#### Scenario: Version references in the release steps
- **WHEN** a test reads the README's "Releasing" section
- **THEN** its steps name `README.md` beside `VERSION`, `bin/bbrelay` and `CHANGELOG.md`, and every release name in `README.md` equals `VERSION`
