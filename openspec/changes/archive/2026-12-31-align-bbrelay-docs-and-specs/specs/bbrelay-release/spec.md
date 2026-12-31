## MODIFIED Requirements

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

### Requirement: Release verification documentation
`README.md` SHALL show how to check a release with `gh attestation verify` for the archive, and with `SHA256SUMS` alone when `gh` is not available, which proves integrity but not provenance. Its "Releasing" section SHALL describe the tag-driven release workflow. Its first step SHALL name every version reference to update: `VERSION`, the `VERSION` constant in `bin/bbrelay`, `CHANGELOG.md`, and the version, tag, archive and folder names in `README.md`.

#### Scenario: Documented verification
- **WHEN** a test reads the README's "Installation" and "Releasing" sections
- **THEN** they hold `gh attestation verify bbrelay-<version>.tar --repo yarilc/bbrelay`, the checksum-only note and the release workflow

#### Scenario: Version references in the release steps
- **WHEN** a test reads the README's "Releasing" section
- **THEN** its steps name `README.md` beside `VERSION`, `bin/bbrelay` and `CHANGELOG.md`, and every release name in `README.md` equals `VERSION`
