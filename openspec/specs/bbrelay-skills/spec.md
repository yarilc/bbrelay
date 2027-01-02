# bbrelay-skills Specification

## Purpose

Defines the five role skills that bind a harness session to one role of a group and the contract each role follows, the `bbrelay-leave` skill that makes a session leave its own role, and the life cycle of the copies of these six bbrelay skills that `bbrelay init` installs for every supported harness.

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

### Requirement: Coordinator after a deadline
When a deadline expires, the coordinator skill SHALL make the session ask the operator and revoke the assignment before it waits again. It SHALL give the worker more time only by assigning the step again with a new deadline.

#### Scenario: Deadline expired
- **WHEN** the coordinator's `wait` exits with code 4
- **THEN** it asks the operator, then runs `bbrelay revoke`, and assigns the step again with a new deadline when the operator gives the worker more time; it runs no `wait` while the expired assignment is open

### Requirement: Role contracts
Each role skill and its role card's contract line SHALL state the role's contract:
- the coordinator edits no repository;
- the planner writes only the unit's change artifacts and commits nothing;
- the runner commits on branch `<unit>` and never merges into the base branch;
- the verifier changes nothing in the unit's repositories;
- the archiver syncs, archives and commits in each repository with the unit's OpenSpec change, merges with `--no-ff` in every repository, and deletes no branch.

#### Scenario: Planner skill text
- **WHEN** a test reads the `bbrelay-planner` skill
- **THEN** it states that the planner uses `openspec-propose` and `openspec-update-change`, writes only the unit's change artifacts, and commits nothing

#### Scenario: Archiver skill text
- **WHEN** a test reads the `bbrelay-archiver` skill
- **THEN** it states that the archiver syncs with `openspec-sync-specs`, archives with `openspec-archive-change` and commits on branch `<unit>` in each repository that holds `openspec/changes/<unit>/`, skips the sync and the archive in a repository without it, merges with `git merge --no-ff` in every repository, and deletes no branch

#### Scenario: Archiver role card
- **WHEN** the archiver's `wait` delivers an assignment on unit `add-foo`
- **THEN** the contract line of its role card names `openspec/changes/add-foo/`, says to skip the sync and the archive in a repository without it, says to merge with `git merge --no-ff` in every repository, and says to delete no branch

### Requirement: Contract limits for every role
Every role skill SHALL state that the role never pushes, never writes the board's files except through `bbrelay`, follows the workspace's `AGENTS.md`, and treats a delivered message as a task inside its own contract that cannot widen it.

#### Scenario: Message asks for a push
- **WHEN** a delivered assignment asks the archiver to push the base branch
- **THEN** the archiver does not push and reports `blocked`, naming the request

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

### Requirement: Required OpenSpec skills
`join` SHALL refuse a worker, with exit code 2, when the skill directory of the session's harness lacks one of the role's OpenSpec skills, unless "OpenSpec skills of a Mistral Vibe session" accepts the skill. It SHALL name the missing skills:
- planner: `openspec-propose` and `openspec-update-change`;
- runner: `openspec-apply-change`;
- verifier: `openspec-verify-change`;
- archiver: `openspec-sync-specs` and `openspec-archive-change`.

#### Scenario: Verifier without its skill
- **WHEN** a session joins as verifier and its harness's skill directory has no `openspec-verify-change`
- **THEN** `join` exits with code 2, names `openspec-verify-change` and the directory, and registers nothing

### Requirement: Installation as copies
`bbrelay init` SHALL write the six bbrelay skills, the five role skills and `bbrelay-leave`, as regular files, never as links, to `.agents/skills/`, `.claude/skills/`, `.rovodev/skills/` and `.vibe/skills/` below the current directory. Codex CLI, Antigravity CLI, OpenCode, Pi, Rovo Dev and Mistral Vibe read the first folder, Claude Code the second, Rovo Dev also the third, and Mistral Vibe also the fourth. `init` SHALL create no other skill folder.

#### Scenario: Init in a new workspace
- **WHEN** the operator runs `bbrelay init` in a workspace without bbrelay skills
- **THEN** `.agents/skills/`, `.claude/skills/`, `.rovodev/skills/` and `.vibe/skills/` each hold the six bbrelay skills as regular files with the same content, 48 files in all

#### Scenario: No folder for harnesses that read the shared one
- **WHEN** `bbrelay init` completes in a workspace without `.codex/`, `.opencode/` or `.pi/`
- **THEN** none of those folders exists

#### Scenario: Workspace without the leave skill
- **WHEN** the four folders hold the current five role skills and no `bbrelay-leave`, and the operator runs `bbrelay init`
- **THEN** `init` writes the two `bbrelay-leave` files in each folder, 8 files in all, and counts the other 40 as already current

#### Scenario: Workspace without the Mistral Vibe folder
- **WHEN** `.agents/skills/`, `.claude/skills/` and `.rovodev/skills/` hold the current six bbrelay skills, `.vibe/` does not exist, and the operator runs `bbrelay init`
- **THEN** `init` writes the 12 files of the six bbrelay skills in `.vibe/skills/` and counts the other 36 as already current

### Requirement: Own copies recognized by released fingerprints
`init` SHALL replace a file at a bbrelay skill path only when its content, normalized, matches a file that a bbrelay release shipped. It SHALL report and keep any other content there. Normalizing removes a leading UTF-8 BOM and turns CRLF into LF. `init` SHALL NOT write, replace or delete any skill other than the six bbrelay skills, and SHALL need no record in the board to do so.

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
- **WHEN** `.bbrelay/` was deleted and the operator runs `init` again in a workspace whose bbrelay skills came from a bbrelay release
- **THEN** `init` recognizes the copies as its own and reports none of them as modified

### Requirement: Released fingerprint list is complete
The CLI SHALL embed the fingerprint of every file of every bbrelay skill that any bbrelay release shipped, and SHALL keep every fingerprint it embedded before. The tests SHALL fail when a file of the bbrelay skills in the repository has no fingerprint in that list, and SHALL name the file.

#### Scenario: Skill changed without its fingerprint
- **WHEN** `share/bbrelay/skills/bbrelay-runner/SKILL.md` was edited and the fingerprint list was not updated
- **THEN** the tests fail and name that file

#### Scenario: Leave skill added to the list
- **WHEN** a test reads the fingerprint list after `bbrelay-leave` was added
- **THEN** the list holds the fingerprints of `bbrelay-leave/SKILL.md` and `bbrelay-leave/agents/openai.yaml`, and every fingerprint of the earlier releases and of earlier changes is still there

### Requirement: Freshness by content
`join` SHALL refuse with exit code 2 when a bbrelay skill in the session harness's folder differs, after normalization, from the CLI's own text, and SHALL name `bbrelay init`. Skill files SHALL carry no bbrelay version, so a release that does not change a skill SHALL leave its copies unchanged: the `init` that starts the new board after an update (see "Board version compatibility") SHALL write none of them.

#### Scenario: Outdated copy
- **WHEN** the board was created by the installed CLI, the `bbrelay-runner` copy in the session harness's folder holds the text an earlier release shipped, and a session joins as runner
- **THEN** `join` exits with code 2, names the outdated file and `bbrelay init`, and registers nothing

#### Scenario: Mistral Vibe copies checked in their own folder
- **WHEN** the `bbrelay-runner` copy in `.vibe/skills/` holds the text an earlier release shipped, the copies in `.agents/skills/` are current, and a Mistral Vibe session joins as runner
- **THEN** `join` exits with code 2, names the outdated file, the `.vibe/skills` directory and `bbrelay init`, and registers nothing

#### Scenario: CLI updated without skill changes
- **WHEN** the installed CLI was updated to a release that changed no bbrelay skill, and the operator removed `.bbrelay/` and ran `bbrelay init`
- **THEN** `init` writes no bbrelay skill file and counts every copy as already current, and a session that joins is accepted

#### Scenario: Windows line endings
- **WHEN** the copies in the session harness's folder have CRLF line endings and are otherwise identical to the CLI's text
- **THEN** `join` accepts them

#### Scenario: Leave skill missing
- **WHEN** the session harness's folder lacks `bbrelay-leave/SKILL.md` and a session joins as coordinator
- **THEN** `join` exits with code 2, names `bbrelay-leave/SKILL.md (missing)` and `bbrelay init`, and registers nothing

### Requirement: Skill status and removal
`bbrelay skills status` SHALL list each bbrelay skill file in the four folders as current, outdated (it matches an earlier release), modified (it matches no release) or missing. `bbrelay skills remove` SHALL delete the bbrelay skill files that match a released fingerprint, and the bbrelay skill folders that are then empty, and report the others by path. Both SHALL work on the root that "Root of the skill commands" selects, and SHALL neither read nor change the board.

#### Scenario: Status after an edit
- **WHEN** the operator edited `.claude/skills/bbrelay-planner/SKILL.md` and runs `bbrelay skills status`
- **THEN** that file is listed as modified and the unedited copies as current

#### Scenario: Status of the Mistral Vibe folder
- **WHEN** the operator deleted `.vibe/skills/bbrelay-verifier/agents/openai.yaml` after `init` and runs `bbrelay skills status`
- **THEN** it lists 48 files, that file as missing and the other 47 as current

#### Scenario: Removal with one modified copy
- **WHEN** the operator runs `bbrelay skills remove` while one copy was edited
- **THEN** every unmodified copy is deleted, and the edited copy remains and is reported

#### Scenario: Status on a board from another release
- **WHEN** `.bbrelay/board.json` records another CLI version and the operator runs `bbrelay skills status` in a subdirectory of the workspace root
- **THEN** it exits with code 0, lists the copies of the workspace root, and leaves the board unchanged

#### Scenario: Removal of the leave skill
- **WHEN** the operator runs `bbrelay skills remove` in a workspace where `init` ran and no copy was edited
- **THEN** no `bbrelay-leave` folder, and no `bbrelay-leave/agents` folder, remains in any of the four folders

### Requirement: Skill front matter
Each bbrelay skill's `SKILL.md` SHALL declare in its front matter `name`, `description`, `license`, `compatibility`, `allowed-tools: Bash(bbrelay:*)` and `disable-model-invocation: true`.

#### Scenario: Front matter of a role skill
- **WHEN** a test reads the front matter of each of the six bbrelay skills
- **THEN** each one has its own name, `allowed-tools` set to `Bash(bbrelay:*)` and `disable-model-invocation` set to `true`, and no bbrelay version

#### Scenario: No permission prompt on the CLI
- **WHEN** an operator invokes `bbrelay-runner` in a Claude Code session and the worker runs `bbrelay wait`
- **THEN** the session runs the command without asking for permission

#### Scenario: No automatic loading
- **WHEN** a session of any supported harness receives a prompt that matches a bbrelay skill's description and the operator did not invoke the skill
- **THEN** the session does not load the skill

### Requirement: Codex implicit invocation policy
Each bbrelay skill SHALL ship `agents/openai.yaml` next to its `SKILL.md`, setting `policy.allow_implicit_invocation` to `false`, so that Codex CLI hides the skill from its model and loads it only when the operator invokes it.

#### Scenario: Codex metadata of a role skill
- **WHEN** a test reads `agents/openai.yaml` of each of the six bbrelay skills
- **THEN** each one sets `policy.allow_implicit_invocation` to `false` and carries no bbrelay version

#### Scenario: Explicit invocation in Codex
- **WHEN** the operator types `$bbrelay-runner` in a Codex session of a workspace where `init` ran
- **THEN** the session loads `bbrelay-runner`, although the skill is missing from the model's catalog

### Requirement: Invocation instructions per harness
`bbrelay init` SHALL print, for each supported harness, how the operator invokes each role skill there, in the order in which a group starts. After that list, and apart from it, it SHALL print how the operator invokes `bbrelay-leave` in each supported harness to make a session leave its role.

#### Scenario: Invocation hints after init
- **WHEN** `bbrelay init` completes
- **THEN** the output shows `/bbrelay-coordinator` for Claude Code, Antigravity CLI and Mistral Vibe, `$bbrelay-coordinator` for Codex, `@bbrelay-coordinator` for OpenCode and `/skill:bbrelay-coordinator` for Pi, and tells Rovo Dev operators to ask for the skill by name

#### Scenario: Leave hints after init
- **WHEN** `bbrelay init` completes
- **THEN** after the role skill list, a separate block shows `/bbrelay-leave` for Claude Code, Antigravity CLI and Mistral Vibe, `$bbrelay-leave` for Codex, `@bbrelay-leave` for OpenCode and `/skill:bbrelay-leave` for Pi, and tells Rovo Dev operators to ask for `bbrelay-leave` by name; the role skill list names no `bbrelay-leave`

### Requirement: OpenSpec change of a unit
The runner, verifier and archiver skills SHALL treat a repository of the unit as holding the unit's OpenSpec change when its working tree has the directory `openspec/changes/<unit>/`, and the unit as having an OpenSpec change when at least one of its repositories holds it. They SHALL NOT decide it from `--planned`.

#### Scenario: Planned unit with a prepared change
- **WHEN** unit `add-foo` was queued with `--planned`, and `repo-a`, one of its repositories, already holds `openspec/changes/add-foo/`
- **THEN** the runner, the verifier and the archiver treat `add-foo` as a unit with an OpenSpec change

#### Scenario: Change in one repository of two
- **WHEN** unit `add-foo` has the repositories `repo-a` and `repo-b`, and only `repo-a` holds `openspec/changes/add-foo/`
- **THEN** `add-foo` has an OpenSpec change, and the archiver treats `repo-b` as a repository without it

#### Scenario: Unit without a change
- **WHEN** unit `fix-bar` was queued with `--planned`, and none of its repositories holds `openspec/changes/fix-bar/`
- **THEN** the runner, the verifier and the archiver treat `fix-bar` as a unit without an OpenSpec change

### Requirement: Runner work with or without an OpenSpec change
When the unit has an OpenSpec change, the runner skill SHALL make the session implement it with `openspec-apply-change`. Otherwise it SHALL make the session carry out the assignment brief. In both cases the session SHALL commit on branch `<unit>`, created from the base branch when it is missing, commit the planner's change artifacts, leave every working tree clean, and never merge into the base branch.

#### Scenario: Runner on a unit with a change
- **WHEN** the runner's `wait` delivers an assignment on a unit with an OpenSpec change
- **THEN** the session implements the change with `openspec-apply-change`, commits the work and the planner's change artifacts on branch `<unit>`, and reports `done` with every working tree clean

#### Scenario: Runner on a unit without a change
- **WHEN** the runner's `wait` delivers an assignment on a unit without an OpenSpec change
- **THEN** the session carries out the brief without `openspec-apply-change`, commits its work on branch `<unit>` with every repository of the unit on that branch, and reports `done` with every working tree clean

### Requirement: Verifier check with or without an OpenSpec change
When the unit has an OpenSpec change, the verifier skill SHALL make the session verify the runner's commits with `openspec-verify-change` and run the checks that the change names. Otherwise it SHALL make the session verify the runner's commits against the assignment brief and run the checks that the brief names. In both cases the session SHALL change nothing in the unit's repositories.

#### Scenario: Verifier on a unit with a change
- **WHEN** the verifier's `wait` delivers an assignment on a unit with an OpenSpec change
- **THEN** the session verifies the runner's commits with `openspec-verify-change`, runs the checks that the change names, and leaves every working tree as it found it

#### Scenario: Verifier on a unit without a change
- **WHEN** the verifier's `wait` delivers an assignment on a unit without an OpenSpec change
- **THEN** the session verifies the runner's commits against the brief without `openspec-verify-change`, runs the checks that the brief names, reports `pass` or `fail`, and leaves every working tree as it found it

### Requirement: Archiver close in each repository
In each repository of the unit that holds the unit's OpenSpec change, the archiver skill SHALL make the session sync the specs with `openspec-sync-specs`, archive the change with `openspec-archive-change` and commit the result on branch `<unit>`. In a repository without it, the session SHALL skip the sync and the archive. In every repository it SHALL then merge branch `<unit>` into the base branch with `git merge --no-ff`, and delete no branch.

#### Scenario: Merge-only close
- **WHEN** the archiver's `wait` delivers an assignment on a unit without an OpenSpec change
- **THEN** the session runs neither `openspec-sync-specs` nor `openspec-archive-change`, merges branch `<unit>` into the base branch with `git merge --no-ff` in every repository, keeps branch `<unit>`, and bbrelay accepts its `done` report under "Archiver handover state"

#### Scenario: Archive in one repository of two
- **WHEN** unit `add-foo` has the repositories `repo-a` and `repo-b`, and only `repo-a` holds `openspec/changes/add-foo/`
- **THEN** the session syncs, archives and commits on branch `add-foo` in `repo-a` only, merges `add-foo` with `git merge --no-ff` in both repositories, and bbrelay accepts its `done` report

### Requirement: Leave skill
bbrelay SHALL ship the skill `bbrelay-leave`, which binds no role. Invoked in a registered session, it SHALL make the session run `bbrelay leave --as <role>:<token>` from the workspace with its own role and token. After the leave the session SHALL stop or ignore its `bbrelay wait`, run `bbrelay wait` no more, stop acting in the role and tell the operator which role it left. When `leave` fails, it SHALL tell the operator what it printed and stop.

#### Scenario: Worker leaves
- **WHEN** the operator invokes `bbrelay-leave` in a registered runner session without an open assignment
- **THEN** the session runs `bbrelay leave` with its own `--as` value, the runner registration is gone, the log records the leave, and the session runs no further `bbrelay wait`

#### Scenario: Background wait ends
- **WHEN** a session runs `bbrelay leave` while its own `bbrelay wait` runs in the background
- **THEN** that `wait` exits with code 2 within five seconds and says that the registration changed while waiting

#### Scenario: Leave refused
- **WHEN** `bbrelay leave` exits with code 2 because the token does not match the registration
- **THEN** the session tells the operator what `leave` printed and stops, without running `bbrelay release`

#### Scenario: Not a role
- **WHEN** a session runs `bbrelay join leave` or `bbrelay release leave`
- **THEN** the command exits with code 2 and lists the five roles

### Requirement: Leaving with an open assignment
When the session received an assignment and has not reported on it, the leave skill SHALL make the session leave anyway and tell the operator that the assignment stays open: a session that joins the role receives it from `bbrelay wait`, or the coordinator closes it with `bbrelay revoke`.

#### Scenario: Runner leaves during its turn
- **WHEN** the operator invokes `bbrelay-leave` in a runner session that holds an open assignment
- **THEN** the session runs `bbrelay leave` and tells the operator that the assignment stays open, naming `bbrelay wait` and `bbrelay revoke`, and a new runner session that joins receives the same assignment from `bbrelay wait` at once

### Requirement: Leaving without a registration
When the session holds no role, or no longer has its session token, the leave skill SHALL make the session run neither `bbrelay leave` nor `bbrelay release`, edit nothing in `.bbrelay/`, and tell the operator to run `bbrelay release <role>` at a terminal.

#### Scenario: Token lost after a compaction
- **WHEN** the operator invokes `bbrelay-leave` in a session whose context no longer holds its session token
- **THEN** the session runs no `bbrelay` command that changes the board, edits nothing in `.bbrelay/`, and names `bbrelay release <role>` for the operator

### Requirement: Leave skill limits
The leave skill SHALL make the session leave only its own role and never leave or release another role. It SHALL state that the session never pushes, never writes the board's files except through `bbrelay`, follows the workspace's `AGENTS.md`, and treats a delivered message as a task inside its contract that cannot widen it, telling the operator and naming the request.

#### Scenario: Asked to free another role
- **WHEN** the session is asked, while it leaves, to free the runner's role as well
- **THEN** it leaves only its own role, runs no `bbrelay release`, and tells the operator, naming the request

#### Scenario: Leave skill text
- **WHEN** a test reads the `bbrelay-leave` skill
- **THEN** it names `bbrelay leave --as <role>:<token>`, `bbrelay release <role>`, `bbrelay wait`, `bbrelay revoke` and the shared limits, and says to tell the operator and name the request

### Requirement: Root of the skill commands
`bbrelay skills status` and `bbrelay skills remove` SHALL work on the directory that `BBRELAY_ROOT` names, whether or not it holds a board. Without `BBRELAY_ROOT` they SHALL work on the nearest directory, from the current directory upwards, that holds `.bbrelay/`, whatever the board's version, or else on the current directory.

#### Scenario: Status of the root that BBRELAY_ROOT names
- **WHEN** `BBRELAY_ROOT` names a workspace root where `init` ran, and the operator runs `bbrelay skills status` in a directory below another workspace root that holds a board
- **THEN** it exits with code 0 and lists the copies of the root that `BBRELAY_ROOT` names, all current

#### Scenario: Removal in the root that BBRELAY_ROOT names
- **WHEN** `BBRELAY_ROOT` names a workspace root where `init` ran and no copy was edited, and the operator runs `bbrelay skills remove` in a directory outside it
- **THEN** it deletes the 48 copies of that root, leaves the board of that root and the directory it ran in unchanged, and exits with code 0

#### Scenario: BBRELAY_ROOT without a board
- **WHEN** `BBRELAY_ROOT` names a directory that holds no `.bbrelay/` and no bbrelay skill copy, and the operator runs `bbrelay skills status`
- **THEN** it exits with code 0, lists every bbrelay skill file of that directory as missing, and creates nothing

### Requirement: OpenSpec skills of a Mistral Vibe session
For a `mistral-vibe` session, `join` SHALL accept each OpenSpec skill that the role requires when `<skill>/SKILL.md` exists in `.vibe/skills/` or in `.agents/skills/`, since Mistral Vibe reads both folders. When a required skill is in neither, `join` SHALL refuse with exit code 2, name the missing skills and both directories, and register nothing. Every other harness SHALL keep checking only its own skill directory.

#### Scenario: OpenSpec skills in the shared folder
- **WHEN** `.agents/skills/` holds `openspec-propose` and `openspec-update-change`, `.vibe/skills/` holds the current bbrelay skills and no OpenSpec skill, and a Mistral Vibe session joins as planner
- **THEN** `join` registers the planner

#### Scenario: OpenSpec skills in the Mistral Vibe folder
- **WHEN** `.vibe/skills/` holds the current bbrelay skills and `openspec-apply-change`, `.agents/skills/` holds no OpenSpec skill, and a Mistral Vibe session joins as runner
- **THEN** `join` registers the runner

#### Scenario: OpenSpec skills split across the two folders
- **WHEN** `.vibe/skills/` holds `openspec-sync-specs`, `.agents/skills/` holds `openspec-archive-change`, and a Mistral Vibe session joins as archiver
- **THEN** `join` registers the archiver

#### Scenario: OpenSpec skill in neither folder
- **WHEN** only `.claude/skills/` holds `openspec-sync-specs` and `openspec-archive-change`, and a Mistral Vibe session joins as archiver
- **THEN** `join` exits with code 2, names `openspec-sync-specs` and `openspec-archive-change` and the `.vibe/skills` and `.agents/skills` directories, and registers nothing

#### Scenario: Another harness checks only its own folder
- **WHEN** only `.vibe/skills/` holds `openspec-verify-change`, and a Pi session joins as verifier
- **THEN** `join` exits with code 2, names `openspec-verify-change` and the `.agents/skills` directory without naming `.vibe/skills`, and registers nothing
