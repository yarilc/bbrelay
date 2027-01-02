# bbrelay-skills Delta Specification

## MODIFIED Requirements

### Requirement: Worker loop
A worker skill SHALL instruct the session to act immediately when `bbrelay wait` delivers an assignment without ending its turn to announce starting work, run `bbrelay heartbeat` periodically during long tasks, carry out the assignment inside its role contract, report with `bbrelay report`, and start `bbrelay wait` immediately in the same turn following its harness's wait instruction. After an idle timeout it SHALL call `wait` again without other action.

#### Scenario: Idle runner
- **WHEN** a registered runner's `wait` exits with code 3
- **THEN** the session runs `wait` again and does nothing else

#### Scenario: Assignment delivered
- **WHEN** a registered runner's `wait` delivers an assignment
- **THEN** the session acts immediately without ending its turn to announce starting work, runs `bbrelay heartbeat` periodically during long tasks, applies the assignment, runs `bbrelay report` with an allowed outcome, and starts `bbrelay wait` immediately in the same turn following its harness's wait instruction

#### Scenario: Worker skill loop text
- **WHEN** a test reads `bbrelay-planner`, `bbrelay-runner`, `bbrelay-verifier` and `bbrelay-archiver`
- **THEN** each skill instructs acting immediately without ending the turn to announce starting work, running `bbrelay heartbeat --as <role>:<token> [--note <text>]` periodically during long tasks, and starting `bbrelay wait` immediately in the same turn after `bbrelay report`, following the harness's wait instruction

### Requirement: Coordinator loop
The coordinator skill SHALL make the session queue units, assign each step in the cycle, read every report, decide the next assignment, and after `bbrelay assign` start `bbrelay wait` immediately in the same turn following its harness's wait instruction. It SHALL ask the operator when a worker is blocked on an operator decision, on escalation, on a deadline (code 4), or on an unregistered or stale worker (code 5), never revoking automatically.

#### Scenario: Plan accepted
- **WHEN** the coordinator's `wait` delivers a planner `done` report and the coordinator finds no problem in the plan
- **THEN** it assigns the runner and starts `bbrelay wait` immediately in the same turn following its harness's wait instruction

#### Scenario: Verification failed
- **WHEN** the coordinator's `wait` delivers a verifier `fail` report
- **THEN** it assigns the planner when the report shows a problem in the plan, or the runner when the fix fits the plan, and starts `bbrelay wait` immediately in the same turn following its harness's wait instruction

#### Scenario: Unit escalated
- **WHEN** the verifier reports the fifth `fail` on the current unit
- **THEN** the coordinator tells the operator that the unit is escalated and names `bbrelay unit resume` and `bbrelay unit abandon`

#### Scenario: Coordinator skill wait text
- **WHEN** a test reads `bbrelay-coordinator`
- **THEN** it instructs starting `bbrelay wait` immediately in the same turn after `bbrelay assign`, following the harness's wait instruction

#### Scenario: Coordinator skill exit code 5 text
- **WHEN** a test reads `bbrelay-coordinator`
- **THEN** it documents exit code 5 with `--stale <duration>`, checking `bbrelay status`, asking the operator, revoking with `bbrelay revoke` only when needed, and never revoking automatically

### Requirement: Role card with every delivery
Every delivery by `wait` SHALL end with the caller's role card: its role, outcomes, skills, limits, `--as` commands (`report` with `--assignment` and `heartbeat` for workers; `assign` and `revoke` for coordinator), and harness wait instruction. Worker cards SHALL instruct acting immediately, heartbeating during long tasks, and waiting after `report`; coordinator cards SHALL note `--stale` (code 5) and waiting after `assign`.

#### Scenario: Delivery after a context compaction
- **WHEN** a runner whose context was compacted receives an assignment from `wait`
- **THEN** the output ends with the runner's role card, including the immediate-action instruction, the `bbrelay heartbeat` command with its `--as` value, the `report` command with its `--as` value and the assignment's number, the immediate-wait instruction after `bbrelay report`, the harness's wait instruction, and the exit-code summary

#### Scenario: Worker role card turn and wait instructions
- **WHEN** any worker's `wait` delivers an assignment
- **THEN** its role card instructs acting on the delivered assignment immediately without ending its turn to announce starting work, running `bbrelay heartbeat --as <role>:<token> [--note <text>]` periodically during long tasks, and starting `bbrelay wait` immediately in the same turn after `bbrelay report`

#### Scenario: Coordinator role card wait instruction
- **WHEN** the coordinator's `wait` delivers a report, initial turn, expired deadline, or unregistered/stale alert
- **THEN** its role card documents `--stale <duration>` and exit code 5 (never auto-revoking) and instructs starting `bbrelay wait` immediately in the same turn after `bbrelay assign`, followed by the coordinator harness's wait instruction and the exit-code summary

#### Scenario: Role card with unknown stored harness
- **WHEN** `role_card` renders a card for a registration whose stored harness id is unknown
- **THEN** it falls back to `Run \`bbrelay wait --timeout 3600 --as <role>:<token>\`.` and still prints the turn/heartbeat/stale/wait instructions and the exit-code summary
