## MODIFIED Requirements

### Requirement: Board discovery
Every command other than `init`, `skills status` and `skills remove` SHALL use the board named by `BBRELAY_ROOT`, or else the nearest `.bbrelay/board.json` found from the current directory upwards. Without a board it SHALL refuse with exit code 2 and name `bbrelay init`.

#### Scenario: Command from a repository below the workspace root
- **WHEN** a session runs `bbrelay status` from a repository directory below a workspace root that holds a board
- **THEN** the command uses the workspace root's board

#### Scenario: No board
- **WHEN** a command other than `init`, `skills status` and `skills remove` runs where no board is found and `BBRELAY_ROOT` is unset
- **THEN** it exits with code 2 and its message names `bbrelay init`
