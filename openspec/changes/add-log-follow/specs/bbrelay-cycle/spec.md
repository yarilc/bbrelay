# Spec Delta

## ADDED Requirements

### Requirement: Following a unit's history
`bbrelay log --unit <name> --follow` SHALL print the unit's history as `bbrelay log --unit <name>` does, then print each new message of the unit as one line in the same format. It SHALL exit with code 0 once the unit is archived or abandoned, and at once when it already is. It SHALL refuse with code 2 a unit that is not on the board.

#### Scenario: Follow a unit until its archive
- **WHEN** the operator runs `bbrelay log --unit add-foo --follow` while the runner works on `add-foo`, and the cycle then goes on to the archiver's `done` report
- **THEN** the output adds one line for each new message of `add-foo`, in order, and the command exits with code 0 after the archiver's report line

#### Scenario: Unit abandoned while followed
- **WHEN** the operator runs `bbrelay unit abandon add-foo` while `bbrelay log --unit add-foo --follow` runs
- **THEN** the follow prints the abandon line and exits with code 0

#### Scenario: Unit already closed
- **WHEN** the operator runs `bbrelay log --unit add-foo --follow` on an archived or abandoned unit
- **THEN** the command prints the same lines as `bbrelay log --unit add-foo` and exits with code 0 at once

#### Scenario: Messages of other units
- **WHEN** a message about another unit, a `leave` or a `release` is published while `bbrelay log --unit add-foo --follow` runs
- **THEN** the follow prints no line for it

#### Scenario: Unknown unit
- **WHEN** the operator runs `bbrelay log --unit missing --follow`
- **THEN** the command exits with code 2 and prints no history
