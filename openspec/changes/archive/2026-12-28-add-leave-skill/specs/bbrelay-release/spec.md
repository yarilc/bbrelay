## MODIFIED Requirements

### Requirement: Release archive layout
`tools/pack.py` SHALL build one uncompressed tar named `bbrelay-<version>.tar`. Every entry SHALL be below the top directory `bbrelay-<version>/`, which SHALL hold only:
- `LICENSE`;
- `bin/bbrelay`, mode `0755`;
- the six bbrelay skills below `share/bbrelay/skills/`, the five role skills and `bbrelay-leave`, each with its `SKILL.md` and `agents/openai.yaml`, mode `0644`.

Directories SHALL have mode `0755`. The archive SHALL hold no links, no tests, no planning files and no tools.

#### Scenario: Entries of a release archive
- **WHEN** a test lists the archive that `tools/pack.py` builds for version `0.1.0`
- **THEN** every entry is below `bbrelay-0.1.0/`, and the regular files are exactly `LICENSE`, `bin/bbrelay`, and the `SKILL.md` and `agents/openai.yaml` of each of the six bbrelay skills, with the modes above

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
