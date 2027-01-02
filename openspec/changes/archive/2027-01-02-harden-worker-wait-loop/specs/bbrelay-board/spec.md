# bbrelay-board Delta Specification

## ADDED Requirements

### Requirement: Codex wait loop warning
The `codex` wait instruction SHALL state that Codex never notifies when a background terminal exits, that the session must start `bbrelay wait` immediately in the same turn and NEVER end its turn while `bbrelay wait` is still running, and that it must stay in the code cell or `write_stdin` loop until `bbrelay wait` exits.

#### Scenario: Codex session waits after join, assign or report
- **WHEN** a Codex session runs `bbrelay join`, `bbrelay assign` or `bbrelay report`, or receives a delivery from `bbrelay wait`
- **THEN** the output states that Codex never notifies when a background terminal exits, tells the session to start `bbrelay wait` immediately in the same turn and NEVER end its turn while `bbrelay wait` is still running, and tells it to stay in the code cell or `write_stdin` loop until `bbrelay wait` exits

## MODIFIED Requirements

### Requirement: Wait instruction per harness
After a successful `join`, `assign` or `report`, the CLI SHALL print the wait instruction of the session's harness (the tool, mode and `--timeout` to run `bbrelay wait` with), falling back to `Run \`bbrelay wait ...\`.` when the stored harness id is unknown, followed by the wait exit-code summary (`3` to wait again, `0` to act).

#### Scenario: Claude Code session joins
- **WHEN** a Claude Code session joins as runner
- **THEN** the output tells it to run `bbrelay wait --timeout 3600` as a background command and to end its turn until the command exits, followed by the exit-code summary

#### Scenario: Pi session joins
- **WHEN** a Pi session joins as archiver
- **THEN** the output tells it to run `bbrelay wait --timeout 3600` in the foreground with no tool timeout, followed by the exit-code summary

#### Scenario: Codex session joins
- **WHEN** a Codex session joins as verifier
- **THEN** the output states that Codex never notifies when a background terminal exits, tells it to start `bbrelay wait --timeout 3600` immediately in the same turn and NEVER end its turn while `bbrelay wait` is still running, and tells it to start the command with `exec_command` and stay in the `write_stdin` loop with empty `chars` until `bbrelay wait` exits, all inside one code cell when its shell tools run from code cells, followed by the exit-code summary

#### Scenario: Rovo Dev session joins
- **WHEN** a Rovo Dev session joins as planner
- **THEN** the output tells it to run `bbrelay wait --timeout 260` in the foreground with the shell tool's `timeout` set to 270, followed by the exit-code summary

#### Scenario: Codex worker reports
- **WHEN** a runner registered with harness `codex` runs `bbrelay report done`
- **THEN** the output prints the full `codex` wait instruction with `--timeout 3600` and the runner's `--as` value, followed by the exit-code summary

#### Scenario: Coordinator assigns
- **WHEN** a coordinator registered with a known harness runs `bbrelay assign runner`
- **THEN** the output prints the full wait instruction of the coordinator's harness with its `--timeout` and `--as` value, followed by the exit-code summary

#### Scenario: Unknown stored harness on assign or report
- **WHEN** a session whose registration stores an unknown or missing harness id runs `bbrelay assign` or `bbrelay report`
- **THEN** the command succeeds and falls back to `Run \`bbrelay wait --timeout 3600 --as <role>:<token>\`.` followed by the exit-code summary
