# bbrelay-board Delta Specification

## ADDED Requirements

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

## MODIFIED Requirements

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
