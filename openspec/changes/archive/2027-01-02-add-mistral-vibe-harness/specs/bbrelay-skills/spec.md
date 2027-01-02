## MODIFIED Requirements

### Requirement: Required OpenSpec skills
`join` SHALL refuse a worker, with exit code 2, when the skill directory of the session's harness lacks one of the role's OpenSpec skills, unless "OpenSpec skills of a Mistral Vibe session" accepts the skill. It SHALL name the missing skills:
- planner: `openspec-propose` and `openspec-update-change`;
- runner: `openspec-apply-change`;
- verifier: `openspec-verify-change`;
- archiver: `openspec-sync-specs` and `openspec-archive-change`.

#### Scenario: Verifier without its skill
- **WHEN** a session joins as verifier and its harness's skill directory has no `openspec-verify-change`
- **THEN** `join` exits with code 2, names `openspec-verify-change` and the directory, and registers nothing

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

### Requirement: Invocation instructions per harness
`bbrelay init` SHALL print, for each supported harness, how the operator invokes each role skill there, in the order in which a group starts. After that list, and apart from it, it SHALL print how the operator invokes `bbrelay-leave` in each supported harness to make a session leave its role.

#### Scenario: Invocation hints after init
- **WHEN** `bbrelay init` completes
- **THEN** the output shows `/bbrelay-coordinator` for Claude Code, Antigravity CLI and Mistral Vibe, `$bbrelay-coordinator` for Codex, `@bbrelay-coordinator` for OpenCode and `/skill:bbrelay-coordinator` for Pi, and tells Rovo Dev operators to ask for the skill by name

#### Scenario: Leave hints after init
- **WHEN** `bbrelay init` completes
- **THEN** after the role skill list, a separate block shows `/bbrelay-leave` for Claude Code, Antigravity CLI and Mistral Vibe, `$bbrelay-leave` for Codex, `@bbrelay-leave` for OpenCode and `/skill:bbrelay-leave` for Pi, and tells Rovo Dev operators to ask for `bbrelay-leave` by name; the role skill list names no `bbrelay-leave`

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

## ADDED Requirements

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
