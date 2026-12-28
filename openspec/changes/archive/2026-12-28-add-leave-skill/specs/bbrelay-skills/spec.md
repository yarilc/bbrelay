## MODIFIED Requirements

### Requirement: Installation as copies
`bbrelay init` SHALL write the six bbrelay skills, the five role skills and `bbrelay-leave`, as regular files, never as links, to `.agents/skills/`, `.claude/skills/` and `.rovodev/skills/` below the current directory. Codex CLI, Antigravity CLI, OpenCode, Pi and Rovo Dev read the first folder, Claude Code the second, and Rovo Dev also the third. `init` SHALL create no other skill folder.

#### Scenario: Init in a new workspace
- **WHEN** the operator runs `bbrelay init` in a workspace without bbrelay skills
- **THEN** `.agents/skills/`, `.claude/skills/` and `.rovodev/skills/` each hold the six bbrelay skills as regular files with the same content, 36 files in all

#### Scenario: No folder for harnesses that read the shared one
- **WHEN** `bbrelay init` completes in a workspace without `.codex/`, `.opencode/` or `.pi/`
- **THEN** none of those folders exists

#### Scenario: Workspace without the leave skill
- **WHEN** the three folders hold the current five role skills and no `bbrelay-leave`, and the operator runs `bbrelay init`
- **THEN** `init` writes the two `bbrelay-leave` files in each folder, 6 files in all, and counts the other 30 as already current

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
`bbrelay skills status` SHALL list each bbrelay skill file in the three folders as current, outdated (it matches an earlier release), modified (it matches no release) or missing. `bbrelay skills remove` SHALL delete the bbrelay skill files that match a released fingerprint, and the bbrelay skill folders that are then empty, and report the others by path. Both SHALL work on the workspace root of a board of any version, or else on the current directory, and SHALL neither read nor change the board.

#### Scenario: Status after an edit
- **WHEN** the operator edited `.claude/skills/bbrelay-planner/SKILL.md` and runs `bbrelay skills status`
- **THEN** that file is listed as modified and the unedited copies as current

#### Scenario: Removal with one modified copy
- **WHEN** the operator runs `bbrelay skills remove` while one copy was edited
- **THEN** every unmodified copy is deleted, and the edited copy remains and is reported

#### Scenario: Status on a board from another release
- **WHEN** `.bbrelay/board.json` records another CLI version and the operator runs `bbrelay skills status` in a subdirectory of the workspace root
- **THEN** it exits with code 0, lists the copies of the workspace root, and leaves the board unchanged

#### Scenario: Removal of the leave skill
- **WHEN** the operator runs `bbrelay skills remove` in a workspace where `init` ran and no copy was edited
- **THEN** no `bbrelay-leave` folder, and no `bbrelay-leave/agents` folder, remains in any of the three folders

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
- **THEN** the output shows `/bbrelay-coordinator` for Claude Code and Antigravity CLI, `$bbrelay-coordinator` for Codex, `@bbrelay-coordinator` for OpenCode and `/skill:bbrelay-coordinator` for Pi, and tells Rovo Dev operators to ask for the skill by name

#### Scenario: Leave hints after init
- **WHEN** `bbrelay init` completes
- **THEN** after the role skill list, a separate block shows `/bbrelay-leave` for Claude Code and Antigravity CLI, `$bbrelay-leave` for Codex, `@bbrelay-leave` for OpenCode and `/skill:bbrelay-leave` for Pi, and tells Rovo Dev operators to ask for `bbrelay-leave` by name; the role skill list names no `bbrelay-leave`

## ADDED Requirements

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
