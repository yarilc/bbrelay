# bbrelay-cycle Specification

## Purpose

Defines how a group takes one unit of work at a time through the ordered cycle of planner, runner, verifier and archiver, which transitions the CLI enforces, and which Git state it requires at each handover.

## Requirements

### Requirement: Unit queue
The coordinator SHALL queue a unit with `bbrelay unit add <name> --file <brief>`, with optional `--repos` (paths relative to the workspace root), `--base` (default `main`) and `--planned`. Names SHALL be kebab-case and unique on the board. Only the first open unit SHALL be current.

#### Scenario: Two units queued
- **WHEN** the coordinator adds `add-foo` and then `fix-bar`
- **THEN** `status` shows `add-foo` as current and `fix-bar` queued after it

#### Scenario: Invalid or duplicate name
- **WHEN** the coordinator adds a unit named `Add_Foo`, or a second unit named `add-foo`
- **THEN** the command exits with code 2 and the queue is unchanged

#### Scenario: Repository that is not a Git checkout
- **WHEN** the coordinator adds a unit whose `--repos` names a path that is not a Git working tree
- **THEN** the command exits with code 2 and names the path

### Requirement: One unit in progress
Assignments SHALL apply only to the current unit. The next queued unit SHALL become current only when the current unit is archived or abandoned.

#### Scenario: Unit archived
- **WHEN** the archiver reports `done` on the current unit `add-foo` and `fix-bar` is queued
- **THEN** `add-foo` is archived and `fix-bar` becomes the current unit with no assignment yet

### Requirement: Assignment
`bbrelay assign <role> --file <brief>` SHALL be accepted only from the coordinator, only while it holds the turn, and only for a worker role. It SHALL give the turn to that worker. With `--deadline <duration>` the assignment SHALL record its deadline.

#### Scenario: Assignment from a worker
- **WHEN** the planner runs `bbrelay assign runner`
- **THEN** the command exits with code 2 and writes nothing

#### Scenario: Assignment with a deadline
- **WHEN** the coordinator runs `bbrelay assign runner --file brief.md --deadline 90m`
- **THEN** the runner holds the turn and `status` shows the deadline 90 minutes after the assignment

### Requirement: Report outcomes
A worker SHALL close its turn with `bbrelay report <outcome> --file <report> --assignment <number>`, naming the assignment it answers. `report` SHALL refuse with exit code 2 when that assignment is not the open one. The planner, runner and archiver SHALL report `done` or `blocked`. The verifier SHALL report `pass`, `fail` or `blocked`. Any other outcome SHALL be refused with exit code 2. A report SHALL give the turn back to the coordinator.

#### Scenario: Verifier reports done
- **WHEN** the verifier runs `bbrelay report done`
- **THEN** the command exits with code 2, lists `pass`, `fail` and `blocked`, and the verifier keeps the turn

#### Scenario: Runner reports blocked
- **WHEN** the runner reports `blocked` with a question in its report file
- **THEN** the coordinator holds the turn and its `wait` prints the report with the question

### Requirement: Enforced transitions
While the current unit is open and not escalated, the CLI SHALL accept an assignment to any role from the planner up to the unit's frontier, so the coordinator can always go back. It SHALL refuse an assignment past the frontier with exit code 2, naming the allowed roles. An archiver assignment SHALL also need the state of "Archiver assignment state".

#### Scenario: Skipping the verification
- **WHEN** the last closing event is runner `done` and the coordinator assigns the archiver
- **THEN** the command exits with code 2, names `verifier`, `runner` and `planner` as allowed, and writes nothing

#### Scenario: Going back after a pass
- **WHEN** the last closing event is verifier `pass` and the coordinator assigns the runner
- **THEN** the assignment is accepted, and the archiver can be assigned only after a new runner `done` and a new verifier `pass`

#### Scenario: Blocked archiver
- **WHEN** the archiver reports `blocked` and the coordinator assigns the runner
- **THEN** the assignment is accepted, and after the runner's `done` an assignment to the archiver exits with code 2 until the verifier reports `pass` again

### Requirement: Frontier of the current unit
The frontier of the current unit SHALL be:
- the planner when the unit is added without `--planned`, and the runner when it is added with `--planned`;
- the assigned role, after each assignment;
- the runner after planner `done`, the verifier after runner `done`, and the archiver after verifier `pass`;
- the runner after verifier `fail`;
- unchanged after a `blocked` report or a revocation.

#### Scenario: Start of an unplanned unit
- **WHEN** the current unit was added without `--planned` and has no assignment yet
- **THEN** only an assignment to the planner is accepted

#### Scenario: Start of a planned unit
- **WHEN** the current unit was added with `--planned` and has no assignment yet
- **THEN** an assignment to the runner or to the planner is accepted

#### Scenario: Forward steps
- **WHEN** the last closing event is planner `done`, runner `done`, or verifier `pass`
- **THEN** the coordinator may assign the runner, the verifier, or the archiver respectively

#### Scenario: Verification failed
- **WHEN** the last closing event is verifier `fail`
- **THEN** an assignment to the planner or to the runner is accepted, and an assignment to the verifier exits with code 2

#### Scenario: Blocked worker
- **WHEN** the last closing event is a `blocked` report from the runner
- **THEN** an assignment to the runner or to the planner is accepted, and an assignment to the verifier exits with code 2

### Requirement: Revocation
The coordinator SHALL be able to close an open assignment with `bbrelay revoke`. The turn SHALL return to the coordinator, and the frontier SHALL stay unchanged, as after a `blocked` report. A later report from the revoked worker for the revoked assignment SHALL be refused with exit code 2, also when the coordinator has assigned the same role again.

#### Scenario: Deadline expired, turn revoked
- **WHEN** the runner's deadline expired and the coordinator runs `bbrelay revoke`
- **THEN** the coordinator holds the turn, an assignment to the runner or the planner is accepted, and a report from the runner for the revoked assignment exits with code 2

#### Scenario: Revoked worker assigned again
- **WHEN** the coordinator revokes the runner's assignment, assigns the runner again, and the runner then reports with `--assignment` naming the revoked assignment
- **THEN** `report` exits with code 2, names the open assignment and `bbrelay wait`, and the runner keeps the turn on the new assignment

### Requirement: Round limit
Each verifier `fail` on a unit SHALL count as one round. After the fifth round the unit SHALL be escalated, and `assign` SHALL refuse with exit code 2 until the operator resumes or abandons it.

#### Scenario: Fifth failure
- **WHEN** the verifier reports `fail` for the fifth time on the current unit
- **THEN** `status` shows the unit as escalated, and `bbrelay assign planner` exits with code 2 and names `unit resume` and `unit abandon`

### Requirement: Operator resume and abandon
`bbrelay unit resume <name>` SHALL grant an escalated unit five more rounds. `bbrelay unit abandon <name>` SHALL close an open unit, current or queued, without archiving it and leave its branches unchanged. Both SHALL require the operator to type the unit name at an interactive terminal, SHALL refuse with exit code 2 without one, and SHALL record the event in the log.

#### Scenario: Resume after escalation
- **WHEN** the operator runs `bbrelay unit resume add-foo` at a terminal and types `add-foo`
- **THEN** an assignment to the planner is accepted again, and a further five verifier failures escalate the unit again

#### Scenario: Abandon
- **WHEN** the operator abandons the current unit `add-foo` while `fix-bar` is queued
- **THEN** `add-foo` is closed as abandoned, its branch `add-foo` is unchanged, and `fix-bar` becomes current

#### Scenario: Abandon a queued unit
- **WHEN** the operator abandons the queued unit `fix-bar` while the runner holds the turn on the current unit `add-foo`
- **THEN** `fix-bar` is closed as abandoned and leaves the queue, and `add-foo` stays current with its open assignment and its frontier unchanged

### Requirement: Planner handover state
A planner `done` report on a unit with repositories SHALL be accepted only when, in every repository of the unit, HEAD is the commit recorded at the assignment and every change lies below `openspec/changes/<unit>/`. Otherwise the report SHALL be refused with exit code 2, naming each violation.

#### Scenario: Planner edits a source file
- **WHEN** the planner reports `done` while `README.md` of a unit repository is modified
- **THEN** the report exits with code 2, names `README.md` and the repository, and the planner keeps the turn

#### Scenario: Planner commits
- **WHEN** the planner reports `done` after HEAD of a unit repository moved since the assignment
- **THEN** the report exits with code 2 and names the repository

### Requirement: Runner handover state
A runner `done` report on a unit with repositories SHALL be accepted only when every repository of the unit is on branch `<unit>` with a clean working tree, untracked files included. The report SHALL record each repository's HEAD commit.

#### Scenario: Uncommitted work
- **WHEN** the runner reports `done` while a unit repository has an uncommitted change
- **THEN** the report exits with code 2, names the repository, and the runner keeps the turn

#### Scenario: Accepted runner report
- **WHEN** the runner reports `done` with every unit repository clean on branch `<unit>`
- **THEN** the report is published with each repository's HEAD commit, and `status` shows them

### Requirement: Verifier handover state
A verifier `pass` or `fail` report SHALL be accepted only when every repository of the unit still has the HEAD commit recorded by the last runner `done` report and a clean working tree. A `pass` SHALL hold only for those commits. A verifier `blocked` report SHALL get no Git check.

#### Scenario: Verifier changes a file
- **WHEN** the verifier reports `pass` while a unit repository has a modified file
- **THEN** the report exits with code 2 and names the repository

#### Scenario: Verifier blocked
- **WHEN** the verifier reports `blocked` while a unit repository has a modified file
- **THEN** the report is accepted and the coordinator holds the turn

### Requirement: Archiver assignment state
An assignment to the archiver SHALL be accepted only when the last verifier report is `pass` and every repository of the unit still has the HEAD commit on branch `<unit>` that the verifier verified. Otherwise it SHALL be refused with exit code 2, naming the repositories whose HEAD moved.

#### Scenario: Branch moved after the verification
- **WHEN** a commit was added to branch `add-foo` after the verifier's `pass` and the coordinator assigns the archiver
- **THEN** the command exits with code 2, names the repository, and names `verifier` as allowed

### Requirement: Archiver handover state
An archiver `done` report SHALL be accepted only when, in every repository of the unit, HEAD of the unit's base branch is a merge commit with the verified commit as an ancestor, the working tree is clean, and branch `<unit>` still exists.

#### Scenario: Fast-forward merge
- **WHEN** the archiver reports `done` after merging `add-foo` into `main` as a fast-forward
- **THEN** the report exits with code 2 and names the repository

#### Scenario: Branch deleted
- **WHEN** the archiver reports `done` after deleting branch `add-foo`
- **THEN** the report exits with code 2 and names the missing branch

### Requirement: Units without repositories
For a unit queued without `--repos`, the CLI SHALL skip every Git check and enforce only the transitions.

#### Scenario: Unit without repositories
- **WHEN** the runner reports `done` on a unit queued without `--repos`
- **THEN** the report is accepted without any Git check

### Requirement: Unit history
`bbrelay log --unit <name>` SHALL print every message of the unit in order, with its number, time, role, kind, outcome and recorded commits.

#### Scenario: History of a unit with one failed round
- **WHEN** the operator runs `bbrelay log --unit add-foo` after a plan, a run, a failed verification, a plan update, a second run, a pass and an archive
- **THEN** the output lists these steps with their assignments in order, with the failed and the passed verification and the commits recorded by each runner report

### Requirement: Following a unit's history
`bbrelay log --unit <name> --follow` SHALL print the unit's history as `bbrelay log --unit <name>` does, then print each new message of the unit as one line in the same format. It SHALL exit with code 0 once the unit is archived or abandoned, and at once when it already is. It SHALL refuse with code 2 a unit that is not on the board. When the board is removed during the follow, it SHALL end with the removal refusal of a follow, never with the refusal of an unknown unit.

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

#### Scenario: Board removed while a unit is followed
- **WHEN** `.bbrelay/` is removed while `bbrelay log --unit add-foo --follow` runs, also when a scan still finds `board.json` after the removal has taken the unit's file
- **THEN** the command exits with code 2 within five seconds and its one `bbrelay:` line says that the board was removed, not that `add-foo` is unknown
