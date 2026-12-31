## MODIFIED Requirements

### Requirement: Skill status and removal
`bbrelay skills status` SHALL list each bbrelay skill file in the three folders as current, outdated (it matches an earlier release), modified (it matches no release) or missing. `bbrelay skills remove` SHALL delete the bbrelay skill files that match a released fingerprint, and the bbrelay skill folders that are then empty, and report the others by path. Both SHALL work on the root that "Root of the skill commands" selects, and SHALL neither read nor change the board.

#### Scenario: Status after an edit
- **WHEN** the operator edited `.claude/skills/bbrelay-planner/SKILL.md` and runs `bbrelay skills status`
- **THEN** that file is listed as modified and the unedited copies as current

#### Scenario: Removal with one modified copy
- **WHEN** the operator runs `bbrelay skills remove` while one copy was edited
- **THEN** every unmodified copy is deleted, and the edited copy remains and is reported

#### Scenario: Status on a board from another release
- **WHEN** `.bbrelay/board.json` records another CLI version and the operator runs `bbrelay skills status` in a subdirectory of the workspace root
- **THEN** it exits with code 0, lists the copies of the workspace root, and leaves the board unchanged

#### Scenario: Removal of the leave skill
- **WHEN** the operator runs `bbrelay skills remove` in a workspace where `init` ran and no copy was edited
- **THEN** no `bbrelay-leave` folder, and no `bbrelay-leave/agents` folder, remains in any of the three folders

## ADDED Requirements

### Requirement: Root of the skill commands
`bbrelay skills status` and `bbrelay skills remove` SHALL work on the directory that `BBRELAY_ROOT` names, whether or not it holds a board. Without `BBRELAY_ROOT` they SHALL work on the nearest directory, from the current directory upwards, that holds `.bbrelay/`, whatever the board's version, or else on the current directory.

#### Scenario: Status of the root that BBRELAY_ROOT names
- **WHEN** `BBRELAY_ROOT` names a workspace root where `init` ran, and the operator runs `bbrelay skills status` in a directory below another workspace root that holds a board
- **THEN** it exits with code 0 and lists the copies of the root that `BBRELAY_ROOT` names, all current

#### Scenario: Removal in the root that BBRELAY_ROOT names
- **WHEN** `BBRELAY_ROOT` names a workspace root where `init` ran and no copy was edited, and the operator runs `bbrelay skills remove` in a directory outside it
- **THEN** it deletes the 36 copies of that root, leaves the board of that root and the directory it ran in unchanged, and exits with code 0

#### Scenario: BBRELAY_ROOT without a board
- **WHEN** `BBRELAY_ROOT` names a directory that holds no `.bbrelay/` and no bbrelay skill copy, and the operator runs `bbrelay skills status`
- **THEN** it exits with code 0, lists every bbrelay skill file of that directory as missing, and creates nothing
