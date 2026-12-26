# bbrelay-release Specification

## Purpose

Defines what a bbrelay release is: the deterministic archive that `tools/pack.py` builds, its layout and assets, the version checks before a tag, how the CLI finds its skills wherever it is installed, and the user documentation.

## Requirements

### Requirement: Release archive layout
`tools/pack.py` SHALL build one uncompressed tar named `bbrelay-<version>.tar`. Every entry SHALL be below the top directory `bbrelay-<version>/`, which SHALL hold only:
- `LICENSE`;
- `bin/bbrelay`, mode `0755`;
- the five role skills below `share/bbrelay/skills/`, each with its `SKILL.md` and `agents/openai.yaml`, mode `0644`.

Directories SHALL have mode `0755`. The archive SHALL hold no links, no tests, no planning files and no tools.

#### Scenario: Entries of a release archive
- **WHEN** a test lists the archive that `tools/pack.py` builds for version `0.1.0`
- **THEN** every entry is below `bbrelay-0.1.0/`, and the regular files are exactly `LICENSE`, `bin/bbrelay`, and the `SKILL.md` and `agents/openai.yaml` of each of the five role skills, with the modes above

### Requirement: Deterministic release archive
The archive SHALL be byte-identical on every host for the same commit. Entries SHALL be sorted by name, with `mtime` 0, uid and gid 0, empty owner and group names and the modes of "Release archive layout", whatever the checkout's modes, timestamps and file order.

#### Scenario: Two hosts, one archive
- **WHEN** the archive is built from the same commit on Linux and on Windows
- **THEN** both archives have the same SHA-256

#### Scenario: Checkout without executable bits
- **WHEN** `bin/bbrelay` has mode `0644` in the checkout and its timestamps differ from another checkout of the same commit
- **THEN** the archive is identical to the other checkout's, with `bin/bbrelay` at mode `0755`

### Requirement: Version checks before packing
`VERSION`, the version that `bbrelay --version` prints and the archive name SHALL agree. `tools/pack.py` SHALL refuse, exit nonzero and write nothing when the CLI's version differs from `VERSION`, or when a role skill file has no fingerprint in the CLI's released fingerprint list.

#### Scenario: Version mismatch
- **WHEN** `VERSION` holds `0.2.0` and the CLI still reports `0.1.0`
- **THEN** `tools/pack.py` names both versions, exits nonzero and writes no archive

#### Scenario: Skill without fingerprint
- **WHEN** `share/bbrelay/skills/bbrelay-runner/SKILL.md` was edited and `tools/fingerprints.py` did not run
- **THEN** `tools/pack.py` names the file and `tools/fingerprints.py`, exits nonzero and writes no archive

### Requirement: Release assets
Each release SHALL be a tag `v<version>` on `main` with a GitHub release that holds `bbrelay-<version>.tar` and a `SHA256SUMS` file listing it. A published asset SHALL NOT be replaced: a fix ships as a new version. Rebuilding the archive from the tag SHALL reproduce the published SHA-256.

#### Scenario: Rebuild from the tag
- **WHEN** anyone checks out the tag `v0.1.0` and runs `tools/pack.py`
- **THEN** the archive's SHA-256 equals the one in the release's `SHA256SUMS`

### Requirement: Skills found relative to the CLI
The CLI SHALL find its role skills at `share/bbrelay/skills/` next to the parent directory of the resolved path of `bin/bbrelay`. It SHALL work the same from a checkout, from an extracted release archive and through a link to `bin/bbrelay`.

#### Scenario: Extracted release
- **WHEN** an operator extracts the release archive, puts its `bin/` on `PATH` and runs `bbrelay init` in a workspace
- **THEN** the role skills installed in the workspace equal those in the archive

#### Scenario: Link to the CLI
- **WHEN** `~/.local/bin/bbrelay` is a symbolic link to `bin/bbrelay` of a checkout and the operator runs `bbrelay init`
- **THEN** `init` installs the checkout's role skills

### Requirement: User documentation
`README.md` SHALL describe:
- installation from a release, with the `SHA256SUMS` check, and use from a checkout;
- how to set up a group, from `bbrelay init` and the five role skills to the first unit;
- the waiting behavior and the extra setup of each supported harness;
- the commands and exit codes of `bbrelay`;
- the operator commands, removal, and the upgrade, which starts from a new board because boards are not upgraded.

#### Scenario: Documented commands match the CLI
- **WHEN** a test compares the commands, options and exit codes in `README.md` with the CLI's help
- **THEN** every documented command and option exists, and every exit code matches
