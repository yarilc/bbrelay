# Spec Delta

## ADDED Requirements

### Requirement: Board log
`bbrelay log` without `--unit` SHALL print a line naming the board, one line for each unit on the board in queue order with its status, then one line for each message of the log in order, `leave` and `release` included. Each message line SHALL carry the fields of a unit history line and SHALL name the message's unit when it has one.

#### Scenario: Board with two units
- **WHEN** the operator runs `bbrelay log` after `add-foo` was archived, `add-bar` was assigned to the planner, and the runner left the board
- **THEN** the output names the board, lists `add-foo` as archived and `add-bar` as open, then lists every message in order, each of `add-foo` and `add-bar` naming its unit and the runner's `leave` naming none

#### Scenario: Report without a unit header
- **WHEN** the board log lists a worker's report that answers an assignment on `add-bar`
- **THEN** the report's line names `add-bar`

### Requirement: Following the board log
`bbrelay log --follow` without `--unit` SHALL print the board log, then print one line for each new message and each newly queued unit, in the format of the board log, until it is interrupted. On `Ctrl-C` it SHALL exit with code 130 without a traceback.

#### Scenario: Activity across units
- **WHEN** `bbrelay log --follow` runs while the coordinator queues `add-baz`, assignments and reports are published on two units, a worker leaves and the operator releases a role
- **THEN** the follow prints a line for the new unit and one line for each of these messages, each message line naming its unit when it has one

#### Scenario: Interrupted follow
- **WHEN** the operator presses `Ctrl-C` while `bbrelay log --follow` waits
- **THEN** the command exits with code 130 and writes no traceback

### Requirement: Follow latency and output
While following, `bbrelay log` SHALL print each new line within one second of its file being written when inotify reports the write, and within five seconds otherwise. It SHALL flush its standard output after every line, so a reader of a pipe sees each line as it is printed.

#### Scenario: Reader of a pipe
- **WHEN** another process publishes a message while `bbrelay log --follow` writes into a pipe
- **THEN** the reader of the pipe receives the message's line within one second, before the follow ends

#### Scenario: Without inotify
- **WHEN** a message is published while `bbrelay log --follow` runs with `BBRELAY_NO_INOTIFY=1`
- **THEN** its line is printed within five seconds

### Requirement: End of a follow
While following, `bbrelay log` SHALL refuse with exit code 2 and one message on standard error, without a traceback, when the board is removed or replaced, or when its board description names another version or format. When the reader closes its standard output, it SHALL exit with code 0 and write nothing on standard error.

#### Scenario: Board removed
- **WHEN** `.bbrelay/` is removed while `bbrelay log --follow` runs
- **THEN** the command exits with code 2 within five seconds and its standard error holds one `bbrelay:` line naming the board

#### Scenario: Board from another version
- **WHEN** the board description is rewritten with another `cli_version` while `bbrelay log --follow` runs
- **THEN** the command exits with code 2 within five seconds with the board version refusal

#### Scenario: Reader closes the pipe
- **WHEN** the reader of `bbrelay log --follow` closes its end of the pipe and a new message is published
- **THEN** the command exits with code 0 and writes nothing on standard error
