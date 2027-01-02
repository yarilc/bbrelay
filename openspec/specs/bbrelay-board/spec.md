# bbrelay-board Specification

## Purpose

Defines the workspace board through which one coordinator session and four worker sessions take turns without a daemon or a database: its location and format, role registration, the single turn token, the immutable message log and the blocking wait.

## Requirements

### Requirement: Board creation
`bbrelay init` SHALL create the board directory `.bbrelay/` in the current directory with a `board.json` that records the board format and the CLI version. When a board already exists there, `init` SHALL keep its registrations, units and log unchanged.

#### Scenario: First init in a workspace
- **WHEN** the operator runs `bbrelay init` in a workspace root without `.bbrelay/`
- **THEN** `.bbrelay/board.json` exists with the board format and the CLI version, and the board has no registration, unit or message

#### Scenario: Init on an existing board
- **WHEN** the operator runs `bbrelay init` where a board with registrations and messages exists
- **THEN** every registration, unit and message is unchanged

### Requirement: Board discovery
Every command other than `init`, `skills status` and `skills remove` SHALL use the board named by `BBRELAY_ROOT`, or else the nearest `.bbrelay/board.json` found from the current directory upwards. Without a board it SHALL refuse with exit code 2 and name `bbrelay init`.

#### Scenario: Command from a repository below the workspace root
- **WHEN** a session runs `bbrelay status` from a repository directory below a workspace root that holds a board
- **THEN** the command uses the workspace root's board

#### Scenario: No board
- **WHEN** a command other than `init`, `skills status` and `skills remove` runs where no board is found and `BBRELAY_ROOT` is unset
- **THEN** it exits with code 2 and its message names `bbrelay init`

### Requirement: Board version compatibility
Board data SHALL be transient, and the CLI SHALL NOT upgrade a board. Every command except `skills status` and `skills remove`, `init` included, SHALL refuse with exit code 2 a board whose `board.json` records a board format or a CLI version other than its own. The refusal SHALL name the board's values and the CLI's own, state that bbrelay does not upgrade boards, and name the steps to start a new board: remove `.bbrelay/` and run `bbrelay init`. The CLI SHALL NOT change such a board.

#### Scenario: Board from another release
- **WHEN** a command meets a board whose `board.json` records a CLI version other than its own
- **THEN** it exits with code 2, names both versions, names the removal of `.bbrelay/` and `bbrelay init`, and leaves the board unchanged

#### Scenario: Board in another format
- **WHEN** a command meets a board whose `board.json` records a format the CLI does not support
- **THEN** it exits with code 2, names both formats, and leaves the board unchanged

#### Scenario: Init on a board from another release
- **WHEN** the operator runs `bbrelay init` where a board from another CLI version exists
- **THEN** `init` exits with code 2 and every registration, unit and message is unchanged

### Requirement: One session per role
`bbrelay join <role>` SHALL register the session in one of the roles `coordinator`, `planner`, `runner`, `verifier` and `archiver`. When the role is already registered, `join` SHALL fail with exit code 2 and name the holder's harness, the start of its session token and its heartbeat age. The CLI SHALL NOT take a role over by itself.

#### Scenario: Second coordinator
- **WHEN** a session runs `bbrelay join coordinator` while another session holds the coordinator role
- **THEN** the command exits with code 2, names the holder's harness and heartbeat age, and the registration is unchanged

#### Scenario: Concurrent joins
- **WHEN** two sessions run `bbrelay join runner` at the same instant on a board with no runner
- **THEN** exactly one succeeds and the other exits with code 2

#### Scenario: Unknown role
- **WHEN** a session runs `bbrelay join reviewer`
- **THEN** the command exits with code 2 and lists the five roles

### Requirement: Session token
A successful `join` SHALL print a session token. Every session command SHALL take `--as <role>:<token>` and SHALL refuse, with exit code 2, a role that is not registered or a token that does not match the registration.

#### Scenario: Wrong token
- **WHEN** a command runs with `--as runner:<token>` and the token differs from the runner's registration
- **THEN** it exits with code 2 and writes nothing to the board

### Requirement: Heartbeat
While `wait` blocks, and on every session command including `bbrelay heartbeat --as <role>:<token> [--note <text>]`, the CLI SHALL record a heartbeat for the caller's role. `status` SHALL show each registration with its harness, heartbeat age, and active status note when present.

#### Scenario: Worker blocked in wait
- **WHEN** a worker has been blocked in `bbrelay wait` for five minutes
- **THEN** `status` shows a heartbeat age for that worker below one minute

#### Scenario: Working heartbeat refreshes heartbeat age
- **WHEN** a working runner whose heartbeat is five minutes old runs `bbrelay heartbeat --as runner:<token>`
- **THEN** the command exits with code 0 and `status` shows a heartbeat age below one minute

#### Scenario: Working heartbeat with status note
- **WHEN** a runner runs `bbrelay heartbeat --as runner:<token> --note "running test suite"`
- **THEN** the command exits with code 0, refreshes the runner's heartbeat, and stores the note for `status` and stale alerts

#### Scenario: Heartbeat without note preserves existing note
- **WHEN** a runner has an active status note `"running test suite"` and runs `bbrelay heartbeat --as runner:<token>` without `--note`
- **THEN** the runner's heartbeat is refreshed and `"running test suite"` remains active

#### Scenario: Invalid heartbeat note refused
- **WHEN** a runner runs `bbrelay heartbeat --as runner:<token> --note ""` or passes a note with a newline, control character, or more than 200 characters
- **THEN** the command exits with code 2 and leaves `.alive` and `.note` unchanged

### Requirement: Heartbeat status note lifecycle
`bbrelay heartbeat --note <text>` SHALL accept a non-empty single-line note of at most 200 characters without control characters, write it atomically to `.bbrelay/roles/<role>.note`, and refuse invalid notes with exit code 2 without modifying the board. Calling `bbrelay heartbeat` without `--note` SHALL keep any existing note. The CLI SHALL clear a role's note on `join`, accepted `report`, `revoke`, `leave`, `release`, and `unit abandon` closing an open assignment.

#### Scenario: Note cleared when turn closes
- **WHEN** a runner records a status note with `bbrelay heartbeat --note "running tests"` and later closes its turn with an accepted `bbrelay report`, or the coordinator closes it with `bbrelay revoke`
- **THEN** `.bbrelay/roles/runner.note` is removed and `status` no longer shows the note

#### Scenario: Note cleared when registration ends
- **WHEN** a session records a status note with `bbrelay heartbeat --note "building"` and later leaves with `bbrelay leave` or is freed with `bbrelay release`
- **THEN** `.bbrelay/roles/<role>.note` is removed

#### Scenario: Refused report keeps active note
- **WHEN** a runner records a status note and its `bbrelay report` is refused with exit code 2
- **THEN** `.bbrelay/roles/runner.note` remains in place while the runner keeps the turn

### Requirement: Leaving and releasing a role
`bbrelay leave --as <role>:<token>` SHALL remove the caller's own registration. `bbrelay release <role>` SHALL remove any registration only after the operator types the role name at an interactive terminal. Without a terminal it SHALL refuse with exit code 2. Both SHALL record the event in the log.

#### Scenario: Operator frees a stale coordinator
- **WHEN** the operator runs `bbrelay release coordinator` at a terminal and types `coordinator`
- **THEN** the registration is removed, the log records the release, and a new session can join as coordinator

#### Scenario: Release from a harness tool call
- **WHEN** an agent runs `bbrelay release runner` from a tool call without a terminal
- **THEN** the command exits with code 2 and the registration is unchanged

### Requirement: Immutable message log
Every assignment, report, revocation and operator event SHALL be one message in `.bbrelay/log/`, numbered in one total order and published complete. A published message SHALL NOT change. When two writers race for one number, exactly one SHALL win, and the other SHALL re-check its right to write before it retries or refuses.

#### Scenario: Two writers race
- **WHEN** two processes publish a message at the same instant for the same next number
- **THEN** exactly one message holds that number, its content is complete, and the other writer either publishes under the next number or refuses

#### Scenario: Reader during a write
- **WHEN** a reader lists the log while a message is being written
- **THEN** it sees either no message under that number or the complete message

### Requirement: Single turn token
At any time the turn SHALL belong to the coordinator, or to the one worker named by an open assignment. The CLI SHALL refuse, with exit code 2, an assignment while a worker holds the turn, and a report from a worker that does not hold it.

#### Scenario: Assignment while a worker works
- **WHEN** the coordinator runs `bbrelay assign verifier` while the runner holds the turn
- **THEN** the command exits with code 2, names the runner as the holder, and writes nothing

#### Scenario: Report out of turn
- **WHEN** the planner runs `bbrelay report done` while the runner holds the turn
- **THEN** the command exits with code 2 and writes nothing

### Requirement: Blocking wait
`bbrelay wait --as <role>:<token>` SHALL block until the caller holds the turn, until an open assignment's deadline expires or its assigned worker becomes unregistered or stale with `--stale <duration>` (coordinator only), or until `--timeout` elapses. It SHALL NOT need the model to poll. Its result SHALL depend only on the board state, so calling it again is always safe.

#### Scenario: Assignment already open
- **WHEN** the runner runs `wait` while an open assignment names the runner
- **THEN** `wait` returns at once with exit code 0 and prints that assignment

#### Scenario: Report from another container
- **WHEN** the coordinator is blocked in `wait` and a worker in another container on the same engine publishes its report
- **THEN** `wait` returns within one second with exit code 0 and prints the report

#### Scenario: Writer outside the session kernel
- **WHEN** a message is published by a process whose writes the session's file system does not notify
- **THEN** `wait` returns within five seconds of the message becoming visible

#### Scenario: Worker passes --stale
- **WHEN** a worker runs `bbrelay wait --as runner:<token> --stale 15m`
- **THEN** the command exits with code 2 stating that `--stale` is only for the coordinator

### Requirement: Wait exit codes
`wait` SHALL exit with `0` for a turn, `3` on `--timeout` (one line), `4` when an open assignment's deadline expired (coordinator only), `5` when the assigned worker is unregistered or stale (coordinator only), `2` on refusal, and `1` on internal error. While a deadline has expired, every coordinator `wait` SHALL exit with `4` at once, naming `bbrelay revoke`, until a report or `bbrelay revoke` closes the assignment.

#### Scenario: Idle timeout
- **WHEN** a worker runs `wait --timeout 60` and nothing is assigned to it within 60 seconds
- **THEN** `wait` exits with code 3 and prints one line telling it to call `wait` again

#### Scenario: Deadline expired
- **WHEN** the coordinator is blocked in `wait` and the open assignment's deadline passes without a report
- **THEN** `wait` exits with code 4 and names the worker, the deadline and `bbrelay revoke`

#### Scenario: Wait again after a deadline
- **WHEN** the open assignment's deadline has expired and the coordinator runs `wait --timeout 60` again
- **THEN** `wait` exits with code 4 at once, without waiting for the timeout

#### Scenario: Wait again while stale or unregistered
- **WHEN** the assigned worker is unregistered, or is stale under `--stale 5m`, and the coordinator runs `wait` again before the condition changes
- **THEN** `wait` exits with code 5 at once without waiting for `--timeout`

### Requirement: Coordinator liveness detection
While an assignment is open, a coordinator `wait` SHALL exit with code `5` and print the coordinator role card if the assigned worker's registration is absent, or if `--stale <duration>` is given and the worker's heartbeat is missing or at least `<duration>` old. The output SHALL name the worker, assignment, unit, heartbeat age and active note when stale, and `bbrelay status` and `bbrelay revoke`. `wait` SHALL NOT revoke automatically.

#### Scenario: Assigned worker leaves while coordinator waits
- **WHEN** the coordinator is blocked in `bbrelay wait` while an assignment to the runner is open, and the runner runs `bbrelay leave`
- **THEN** the coordinator's `wait` exits with code 5 within one second with inotify (or within five seconds without it), names the runner, assignment, unit, `bbrelay status` and `bbrelay revoke`, prints the coordinator role card, and leaves the assignment open

#### Scenario: Assigned worker is released while coordinator waits
- **WHEN** the coordinator runs `bbrelay wait` while an assignment to the runner is open and the runner's registration is absent
- **THEN** `wait` exits with code 5 at once, names the runner, assignment, unit, `bbrelay status` and `bbrelay revoke`, prints the coordinator role card, and leaves the assignment open

#### Scenario: Assigned worker becomes stale with --stale
- **WHEN** the coordinator runs `bbrelay wait --stale 2s` while the runner holds an assignment with a status note and does not refresh its heartbeat
- **THEN** once the runner's heartbeat age reaches 2 seconds, `wait` exits with code 5, names the runner, assignment, unit, heartbeat age, last note, `bbrelay status` and `bbrelay revoke`, prints the coordinator role card, and leaves the assignment open

#### Scenario: Assigned worker refreshes heartbeat before stale threshold
- **WHEN** the coordinator is blocked in `bbrelay wait --stale 3s` and the runner calls `bbrelay heartbeat` before 3 seconds elapse and later reports `done`
- **THEN** the coordinator's `wait` does not exit with code 5 and instead returns exit code 0 with the report

#### Scenario: Stale worker with missing heartbeat file
- **WHEN** the runner is registered without a `.alive` file and the coordinator runs `bbrelay wait --stale 5m` while the runner holds an assignment
- **THEN** `wait` exits with code 5 at once, reports that no heartbeat is recorded, and prints the coordinator role card

#### Scenario: Invalid --stale duration refused
- **WHEN** the coordinator runs `bbrelay wait --stale 0m` or `bbrelay wait --stale soon`
- **THEN** the command exits with code 2 and names `--stale`

### Requirement: Harness identification
`join` SHALL identify the session's harness among the supported harnesses. It SHALL use `--harness <id>` when given, else the `AI_AGENT` variable, else the harness's own environment variables. When none applies it SHALL refuse with exit code 2 and list the supported ids: `claude-code`, `codex`, `opencode`, `pi`, `antigravity-cli`, `rovodev` and `mistral-vibe`.

#### Scenario: Identified by AI_AGENT
- **WHEN** a session with `AI_AGENT=claude-code_2-1-352_agent` runs `bbrelay join runner`
- **THEN** the registration records the harness `claude-code`

#### Scenario: Identified by the harness's own variables
- **WHEN** a session without `AI_AGENT` and with `CODEX_THREAD_ID` set runs `bbrelay join verifier`
- **THEN** the registration records the harness `codex`

#### Scenario: Identified by the Mistral Vibe session variable
- **WHEN** a session without `AI_AGENT` and with `VIBE_SESSION=1` runs `bbrelay join planner`
- **THEN** the registration records the harness `mistral-vibe`

#### Scenario: AI_AGENT before the Mistral Vibe session variable
- **WHEN** a session with `AI_AGENT=claude-code_2-1-352_agent` and `VIBE_SESSION=1`, such as a Claude Code session started from a Mistral Vibe shell, runs `bbrelay join runner`
- **THEN** the registration records the harness `claude-code`

#### Scenario: Mistral Vibe home variable alone
- **WHEN** `join` runs with `VIBE_HOME` set and without `--harness`, `AI_AGENT`, `VIBE_SESSION` or any other harness's own variables
- **THEN** it exits with code 2, lists the supported harness ids, and registers nothing

#### Scenario: Explicit harness
- **WHEN** a session with `AI_AGENT=opencode` runs `bbrelay join planner --harness pi`
- **THEN** the registration records the harness `pi`

#### Scenario: Unidentified harness
- **WHEN** `join` runs without `--harness`, without `AI_AGENT` and without any harness's own variables
- **THEN** it exits with code 2, lists the supported harness ids, and registers nothing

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

#### Scenario: Mistral Vibe session joins
- **WHEN** a Mistral Vibe session joins as planner
- **THEN** the output tells it to run `bbrelay wait --timeout 290` in the foreground with the bash tool's `timeout_seconds` set to 300, states that the command returns before that limit, and tells it not to run `bbrelay wait` with `tools.process.start` or any background process because Mistral Vibe does not notify it when a background process exits, followed by the exit-code summary

#### Scenario: Codex worker reports
- **WHEN** a runner registered with harness `codex` runs `bbrelay report done`
- **THEN** the output prints the full `codex` wait instruction with `--timeout 3600` and the runner's `--as` value, followed by the exit-code summary

#### Scenario: Coordinator assigns
- **WHEN** a coordinator registered with a known harness runs `bbrelay assign runner`
- **THEN** the output prints the full wait instruction of the coordinator's harness with its `--timeout` and `--as` value, followed by the exit-code summary

#### Scenario: Unknown stored harness on assign or report
- **WHEN** a session whose registration stores an unknown or missing harness id runs `bbrelay assign` or `bbrelay report`
- **THEN** the command succeeds and falls back to `Run \`bbrelay wait --timeout 3600 --as <role>:<token>\`.` followed by the exit-code summary

### Requirement: Codex wait loop warning
The `codex` wait instruction SHALL state that Codex never notifies when a background terminal exits, that the session must start `bbrelay wait` immediately in the same turn and NEVER end its turn while `bbrelay wait` is still running, and that it must stay in the code cell or `write_stdin` loop until `bbrelay wait` exits.

#### Scenario: Codex session waits after join, assign or report
- **WHEN** a Codex session runs `bbrelay join`, `bbrelay assign` or `bbrelay report`, or receives a delivery from `bbrelay wait`
- **THEN** the output states that Codex never notifies when a background terminal exits, tells the session to start `bbrelay wait` immediately in the same turn and NEVER end its turn while `bbrelay wait` is still running, and tells it to stay in the code cell or `write_stdin` loop until `bbrelay wait` exits

### Requirement: Board status
`bbrelay status` SHALL show:
- the registrations, with their harness, heartbeat age and active status note when present;
- the turn holder;
- the current unit, its stage and the rounds it used;
- any open deadline;
- the queued units in order;
- every log entry that the CLI did not write, such as a missing or malformed header.

#### Scenario: Status during a runner turn
- **WHEN** the operator runs `bbrelay status` while the runner holds the turn on unit `add-foo` with a deadline
- **THEN** the output names the runner as turn holder, `add-foo` as current unit with its stage, rounds and deadline, and the five registrations with their heartbeat ages

#### Scenario: Status shows active heartbeat note
- **WHEN** the runner has an active note `"building Rocky Linux 9 check"` and the operator runs `bbrelay status`
- **THEN** the runner's registration line shows its harness, token prefix, heartbeat age, and `note: building Rocky Linux 9 check`

#### Scenario: Foreign file in the log
- **WHEN** a file without a valid message header appears in `.bbrelay/log/`
- **THEN** `status` reports it by name as not written by the CLI

### Requirement: Isolated execution
The CLI SHALL run Python in isolated mode, so that modules and environment variables in the current directory or the environment cannot change its code.

#### Scenario: Planted module in the workspace
- **WHEN** the current directory holds a file `json.py` and a session runs `bbrelay status`
- **THEN** the command runs normally and does not import that file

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
While following, `bbrelay log` SHALL refuse with exit code 2 and one message on standard error, without a traceback, when the board is removed or replaced, or when its board description names another version or format. The message SHALL say that the board was removed or replaced, or give the board version refusal, also when the removal or replacement overlaps a scan of the board. When the reader closes its standard output, it SHALL exit with code 0 and write nothing on standard error.

#### Scenario: Board removed
- **WHEN** `.bbrelay/` is removed while `bbrelay log --follow` runs
- **THEN** the command exits with code 2 within five seconds and its standard error holds one `bbrelay:` line naming the board and saying that it was removed

#### Scenario: Board removed during a scan
- **WHEN** `.bbrelay/` is removed right after a scan of `bbrelay log --follow` has found `board.json`, before the scan has read the board
- **THEN** the command exits with code 2 and its one `bbrelay:` line says that the board was removed, not that `board.json` cannot be read

#### Scenario: Board from another version
- **WHEN** the board description is rewritten with another `cli_version` while `bbrelay log --follow` runs
- **THEN** the command exits with code 2 within five seconds with the board version refusal

#### Scenario: Reader closes the pipe
- **WHEN** the reader of `bbrelay log --follow` closes its end of the pipe and a new message is published
- **THEN** the command exits with code 0 and writes nothing on standard error
