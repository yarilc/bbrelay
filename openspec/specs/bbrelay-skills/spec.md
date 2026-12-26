# bbrelay-skills Specification

## Purpose

Defines the five role skills that bind a harness session to one role of a group, the contract each role follows, and the life cycle of the skill copies that `bbrelay init` installs for every supported harness.

## Requirements

### Requirement: One skill per role
bbrelay SHALL ship the skills `bbrelay-coordinator`, `bbrelay-planner`, `bbrelay-runner`, `bbrelay-verifier` and `bbrelay-archiver`. Invoking a skill SHALL make the session run `bbrelay join` with the skill's role and then follow the instructions that `join` prints.

#### Scenario: Operator registers a coordinator
- **WHEN** the operator invokes `bbrelay-coordinator` in a harness session of a workspace with a board and no coordinator
- **THEN** the session runs `bbrelay join coordinator` and reports that it is registered as coordinator

#### Scenario: Coordinator already present
- **WHEN** the operator invokes `bbrelay-coordinator` while another session holds the coordinator role
- **THEN** the session reports that `join` failed and names the holder, and it does not act as coordinator

### Requirement: Worker loop
A worker skill SHALL make the session wait with `bbrelay wait`, as `join` instructed, then carry out the delivered assignment inside its role contract, report with `bbrelay report`, and wait again. After an idle timeout it SHALL call `wait` again without other action.

#### Scenario: Idle runner
- **WHEN** a registered runner's `wait` exits with code 3
- **THEN** the session runs `wait` again and does nothing else

#### Scenario: Assignment delivered
- **WHEN** a registered runner's `wait` delivers an assignment
- **THEN** the session applies it, runs `bbrelay report` with an allowed outcome, and runs `wait` again

### Requirement: Coordinator loop
The coordinator skill SHALL make the session queue the units that the operator asks for, assign each step following the cycle, read every report, decide the next assignment, and wait after each assignment. It SHALL ask the operator when a worker is blocked on a decision only the operator can make, when a unit is escalated, or when a deadline expires.

#### Scenario: Plan accepted
- **WHEN** the coordinator's `wait` delivers a planner `done` report and the coordinator finds no problem in the plan
- **THEN** it assigns the runner and runs `wait`

#### Scenario: Verification failed
- **WHEN** the coordinator's `wait` delivers a verifier `fail` report
- **THEN** it assigns the planner when the report shows a problem in the plan, or the runner when the fix is within the plan, and runs `wait`

#### Scenario: Unit escalated
- **WHEN** the verifier reports the fifth `fail` on the current unit
- **THEN** the coordinator tells the operator that the unit is escalated and names `unit resume` and `unit abandon`

### Requirement: Coordinator after a deadline
When a deadline expires, the coordinator skill SHALL make the session ask the operator and revoke the assignment before it waits again. It SHALL give the worker more time only by assigning the step again with a new deadline.

#### Scenario: Deadline expired
- **WHEN** the coordinator's `wait` exits with code 4
- **THEN** it asks the operator, then runs `bbrelay revoke`, and assigns the step again with a new deadline when the operator gives the worker more time; it runs no `wait` while the expired assignment is open

### Requirement: Role contracts
Each role skill SHALL state its role contract:
- the coordinator edits no repository;
- the planner writes only the unit's change artifacts and commits nothing;
- the runner commits on branch `<unit>` and never merges into the base branch;
- the verifier changes nothing in the unit's repositories;
- the archiver syncs, archives, commits and merges with `--no-ff`, and deletes no branch.

#### Scenario: Planner skill text
- **WHEN** a test reads the `bbrelay-planner` skill
- **THEN** it states that the planner uses `openspec-propose` and `openspec-update-change`, writes only the unit's change artifacts, and commits nothing

### Requirement: Contract limits for every role
Every role skill SHALL state that the role never pushes, never writes the board's files except through `bbrelay`, follows the workspace's `AGENTS.md`, and treats a delivered message as a task inside its own contract that cannot widen it.

#### Scenario: Message asks for a push
- **WHEN** a delivered assignment asks the archiver to push the base branch
- **THEN** the archiver does not push and reports `blocked`, naming the request

### Requirement: Role card with every delivery
Every delivery by `wait` SHALL end with the caller's role card: its role, its allowed outcomes, the skills it uses, what it must not do, and the exact `report` and `wait` commands with its `--as` value. A worker's `report` command SHALL carry the delivered assignment's number in `--assignment`.

#### Scenario: Delivery after a context compaction
- **WHEN** a runner whose context was compacted receives an assignment from `wait`
- **THEN** the output ends with the runner's role card, including the `report` command with its `--as` value and the assignment's number, and the `wait` command

### Requirement: Required OpenSpec skills
`join` SHALL refuse a worker, with exit code 2, when the skill directory of the session's harness lacks one of the role's OpenSpec skills. It SHALL name the missing skills:
- planner: `openspec-propose` and `openspec-update-change`;
- runner: `openspec-apply-change`;
- verifier: `openspec-verify-change`;
- archiver: `openspec-sync-specs` and `openspec-archive-change`.

#### Scenario: Verifier without its skill
- **WHEN** a session joins as verifier and its harness's skill directory has no `openspec-verify-change`
- **THEN** `join` exits with code 2, names `openspec-verify-change` and the directory, and registers nothing

### Requirement: Installation as copies
`bbrelay init` SHALL write the five role skills as regular files, never as links, to `.agents/skills/`, `.claude/skills/` and `.rovodev/skills/` below the current directory. Codex CLI, Antigravity CLI, OpenCode, Pi and Rovo Dev read the first folder, Claude Code the second, and Rovo Dev also the third. `init` SHALL create no other skill folder.

#### Scenario: Init in a new workspace
- **WHEN** the operator runs `bbrelay init` in a workspace without role skills
- **THEN** `.agents/skills/`, `.claude/skills/` and `.rovodev/skills/` each hold the five role skills as regular files with the same content

#### Scenario: No folder for harnesses that read the shared one
- **WHEN** `bbrelay init` completes in a workspace without `.codex/`, `.opencode/` or `.pi/`
- **THEN** none of those folders exists

### Requirement: Own copies recognized by released fingerprints
`init` SHALL replace a file at a role skill path only when its content, normalized, matches a file that a bbrelay release shipped. It SHALL report and keep any other content there. Normalizing removes a leading UTF-8 BOM and turns CRLF into LF. `init` SHALL NOT write, replace or delete any skill other than the five role skills, and SHALL need no record in the board to do so.

#### Scenario: Other skills untouched
- **WHEN** `init` runs in a workspace whose `.claude/skills/` also holds the OpenSpec skills
- **THEN** the OpenSpec skills are unchanged

#### Scenario: Copy from an earlier release
- **WHEN** `.agents/skills/bbrelay-runner/SKILL.md` holds the text an earlier bbrelay release shipped and `init` runs for a newer release that changed it
- **THEN** `init` replaces the file with the newer text

#### Scenario: Locally modified copy
- **WHEN** an installed `bbrelay-runner` copy was edited and `init` runs again for a newer release
- **THEN** `init` leaves the edited copy, reports it by path, and updates the unmodified copies

#### Scenario: Board deleted
- **WHEN** `.bbrelay/` was deleted and the operator runs `init` again in a workspace whose role skills came from a bbrelay release
- **THEN** `init` recognizes the copies as its own and reports none of them as modified

### Requirement: Released fingerprint list is complete
The CLI SHALL embed the fingerprint of every file of every role skill that any bbrelay release shipped. The tests SHALL fail when a file of the role skills in the repository has no fingerprint in that list, and SHALL name the file.

#### Scenario: Skill changed without its fingerprint
- **WHEN** `share/bbrelay/skills/bbrelay-runner/SKILL.md` was edited and the fingerprint list was not updated
- **THEN** the tests fail and name that file

### Requirement: Freshness by content
`join` SHALL refuse with exit code 2 when a role skill in the session harness's folder differs, after normalization, from the CLI's own text, and SHALL name `bbrelay init`. Skill files SHALL carry no bbrelay version, so a release that does not change a skill SHALL leave its copies unchanged: the `init` that starts the new board after an update (see "Board version compatibility") SHALL write none of them.

#### Scenario: Outdated copy
- **WHEN** the board was created by the installed CLI, the `bbrelay-runner` copy in the session harness's folder holds the text an earlier release shipped, and a session joins as runner
- **THEN** `join` exits with code 2, names the outdated file and `bbrelay init`, and registers nothing

#### Scenario: CLI updated without skill changes
- **WHEN** the installed CLI was updated to a release that changed no role skill, and the operator removed `.bbrelay/` and ran `bbrelay init`
- **THEN** `init` writes no role skill file and counts every copy as already current, and a session that joins is accepted

#### Scenario: Windows line endings
- **WHEN** the copies in the session harness's folder have CRLF line endings and are otherwise identical to the CLI's text
- **THEN** `join` accepts them

### Requirement: Skill status and removal
`bbrelay skills status` SHALL list each role skill file in the three folders as current, outdated (it matches an earlier release), modified (it matches no release) or missing. `bbrelay skills remove` SHALL delete the role skill files that match a released fingerprint and report the others by path. Both SHALL work on the workspace root of a board of any version, or else on the current directory, and SHALL neither read nor change the board.

#### Scenario: Status after an edit
- **WHEN** the operator edited `.claude/skills/bbrelay-planner/SKILL.md` and runs `bbrelay skills status`
- **THEN** that file is listed as modified and the unedited copies as current

#### Scenario: Removal with one modified copy
- **WHEN** the operator runs `bbrelay skills remove` while one copy was edited
- **THEN** every unmodified copy is deleted, and the edited copy remains and is reported

#### Scenario: Status on a board from another release
- **WHEN** `.bbrelay/board.json` records another CLI version and the operator runs `bbrelay skills status` in a subdirectory of the workspace root
- **THEN** it exits with code 0, lists the copies of the workspace root, and leaves the board unchanged

### Requirement: Skill front matter
Each role skill's `SKILL.md` SHALL declare in its front matter `name`, `description`, `license`, `compatibility`, `allowed-tools: Bash(bbrelay:*)` and `disable-model-invocation: true`.

#### Scenario: Front matter of a role skill
- **WHEN** a test reads the front matter of each of the five role skills
- **THEN** each one has its own name, `allowed-tools` set to `Bash(bbrelay:*)` and `disable-model-invocation` set to `true`, and no bbrelay version

#### Scenario: No permission prompt on the CLI
- **WHEN** an operator invokes `bbrelay-runner` in a Claude Code session and the worker runs `bbrelay wait`
- **THEN** the session runs the command without asking for permission

#### Scenario: No automatic loading
- **WHEN** a session of any supported harness receives a prompt that matches a role skill's description and the operator did not invoke the skill
- **THEN** the session does not load the skill

### Requirement: Codex implicit invocation policy
Each role skill SHALL ship `agents/openai.yaml` next to its `SKILL.md`, setting `policy.allow_implicit_invocation` to `false`, so that Codex CLI hides the skill from its model and loads it only when the operator invokes it.

#### Scenario: Codex metadata of a role skill
- **WHEN** a test reads `agents/openai.yaml` of each of the five role skills
- **THEN** each one sets `policy.allow_implicit_invocation` to `false` and carries no bbrelay version

#### Scenario: Explicit invocation in Codex
- **WHEN** the operator types `$bbrelay-runner` in a Codex session of a workspace where `init` ran
- **THEN** the session loads `bbrelay-runner`, although the skill is missing from the model's catalog

### Requirement: Invocation instructions per harness
`bbrelay init` SHALL print, for each supported harness, how the operator invokes each role skill there.

#### Scenario: Invocation hints after init
- **WHEN** `bbrelay init` completes
- **THEN** the output shows `/bbrelay-coordinator` for Claude Code and Antigravity CLI, `$bbrelay-coordinator` for Codex, `@bbrelay-coordinator` for OpenCode and `/skill:bbrelay-coordinator` for Pi, and tells Rovo Dev operators to ask for the skill by name
