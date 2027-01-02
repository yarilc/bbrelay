# bbrelay

bbrelay coordinates several agent harness sessions that work on one
workspace. It is a single Python file with no dependencies. It keeps a
turn-based blackboard in `.bbrelay/` at the workspace root, so the sessions
need no daemon, no socket and no database: only the shared files.

A group is one coordinator and four workers: planner, runner, verifier and
archiver. Exactly one session holds each role. The coordinator assigns work,
each worker reports back, and every report returns the turn to the
coordinator. A worker that waits for its turn blocks inside `bbrelay wait`
and costs no model tokens until there is work for it.

bbrelay is at version 0.4.0 and still in development: the commands below
are the ones available so far.

## Requirements

- Python 3.9 or later. bbrelay uses the standard library only.
- A workspace file system with hard links, such as a local disk or a
  container bind mount.
- On Linux, `wait` uses inotify. Elsewhere it scans the board.

## Installation

### From a release

Each release is a tag `v<version>` with one archive, `bbrelay-<version>.tar`,
and its `SHA256SUMS`. The archive holds only `LICENSE`, `bin/bbrelay` and the
bbrelay skills, the five role skills and `bbrelay-leave`, below
`bbrelay-<version>/`. Download both files, check the
archive, extract it, and put its `bin/` on `PATH`:

```bash
base=https://github.com/yarilc/bbrelay/releases/download/v0.4.0
curl -fLO "$base/bbrelay-0.4.0.tar"
curl -fLO "$base/SHA256SUMS"
sha256sum -c SHA256SUMS
mkdir -p ~/.local/opt ~/.local/bin
tar -xf bbrelay-0.4.0.tar -C ~/.local/opt
ln -s ~/.local/opt/bbrelay-0.4.0/bin/bbrelay ~/.local/bin/bbrelay
bbrelay --version
```

On macOS, check the archive with `shasum -a 256 -c SHA256SUMS`. Keep the
extracted folder whole: the CLI finds its skills in `share/bbrelay/skills/`
next to the folder of the resolved `bin/bbrelay`, so a link to it works and
a lone copy of the file does not. The archive is reproducible, so anyone can
check a release by packing its tag (see "Releasing").

When `gh` is available, verify the archive's build provenance:

```bash
gh attestation verify bbrelay-<version>.tar --repo yarilc/bbrelay
```

Without `gh`, `sha256sum -c SHA256SUMS` (or `shasum -a 256 -c SHA256SUMS` on
macOS) proves the archive's integrity only, not its provenance.

In the Hull sandboxes, the `bbrelay-toolchain` kit installs a pinned release
in the same way.

### From a checkout

Clone the repository and put its `bin/` on `PATH`, or link `bin/bbrelay`
from a folder on `PATH`. A checkout behaves like an extracted release.

### Removal

In each workspace, between units:

1. Run `bbrelay skills remove` at the workspace root. It deletes the bbrelay
   skill copies that bbrelay wrote, and reports any modified copy, which
   it keeps.
2. Remove `.bbrelay/`.

Then remove the link or the `PATH` entry, and the extracted folder.

## Quick start

Create the board and install the bbrelay skills at the workspace root:

```bash
cd <workspace>
bbrelay init
```

Then start one harness session per role and invoke its role skill, such as
`/bbrelay-runner` in Claude Code: see "Setting up a group" below. The skill
makes the session register in its role and wait for its turn:

```bash
bbrelay join runner
bbrelay wait --as runner:<token>
```

`bbrelay status` shows the registrations, the turn, the units and any file
in the log that bbrelay did not write.

## Setting up a group

A group is one coordinator session and one session for each worker role, in
any of the supported harnesses, on one workspace. To set one up:

1. Install the OpenSpec skills for each harness that runs a worker. `join`
   refuses a worker whose harness folder lacks them: `openspec-propose` and
   `openspec-update-change` for the planner, `openspec-apply-change` for the
   runner, `openspec-verify-change` for the verifier, and
   `openspec-sync-specs` and `openspec-archive-change` for the archiver.
   For Mistral Vibe, each required OpenSpec skill counts in `.vibe/skills/`
   or `.agents/skills/`. `join` checks them for every worker, whether or
   not the units have an OpenSpec change.
2. Run `bbrelay init` at the workspace root. It creates the board and
   installs the six bbrelay skills, the five role skills and `bbrelay-leave`
   (see `bbrelay init` below).
3. Start one harness session for each role, in the workspace. Trust the
   workspace in each Pi session first: Pi reads the project's
   `.agents/skills/` only in a trusted project. Trust the workspace in each
   Mistral Vibe session first too: Mistral Vibe reads project skills only
   in a trusted workspace (or a subfolder of one).
4. Invoke the role skills in this order, one per session: the coordinator
   first, then the planner, the runner, the verifier and the archiver.
   `init` prints the same list.

   | Harness | Coordinator | Planner | Runner | Verifier | Archiver |
   | --- | --- | --- | --- | --- | --- |
   | Claude Code | `/bbrelay-coordinator` | `/bbrelay-planner` | `/bbrelay-runner` | `/bbrelay-verifier` | `/bbrelay-archiver` |
   | Codex CLI | `$bbrelay-coordinator` | `$bbrelay-planner` | `$bbrelay-runner` | `$bbrelay-verifier` | `$bbrelay-archiver` |
   | OpenCode | `@bbrelay-coordinator` | `@bbrelay-planner` | `@bbrelay-runner` | `@bbrelay-verifier` | `@bbrelay-archiver` |
   | Pi | `/skill:bbrelay-coordinator` | `/skill:bbrelay-planner` | `/skill:bbrelay-runner` | `/skill:bbrelay-verifier` | `/skill:bbrelay-archiver` |
   | Antigravity CLI | `/bbrelay-coordinator` | `/bbrelay-planner` | `/bbrelay-runner` | `/bbrelay-verifier` | `/bbrelay-archiver` |
   | Rovo Dev CLI | `use the bbrelay-coordinator skill` | `use the bbrelay-planner skill` | `use the bbrelay-runner skill` | `use the bbrelay-verifier skill` | `use the bbrelay-archiver skill` |
   | Mistral Vibe | `/bbrelay-coordinator` | `/bbrelay-planner` | `/bbrelay-runner` | `/bbrelay-verifier` | `/bbrelay-archiver` |

   Rovo Dev has no skill commands: ask for the skill by name in the prompt.
5. Each session runs `bbrelay join <role>` and then waits as `join` says.
   When `join` refuses, the session reports why and does not take the role.
6. Ask the coordinator for the first unit. It queues it with
   `bbrelay unit add` and assigns its first step.

The bbrelay skills load only when the operator invokes them: their front
matter sets `disable-model-invocation: true`, and each ships
`agents/openai.yaml`, which hides it from the Codex model. They also set
`allowed-tools: Bash(bbrelay:*)`, so a harness that honors the field runs
`bbrelay` without asking each time.

Each role skill states its role's contract:
- the coordinator edits no repository;
- the planner writes only the unit's change artifacts and commits nothing;
- the runner commits on branch `<unit>` and never merges into the base
  branch;
- the verifier changes nothing in the unit's repositories;
- the archiver syncs the specs, archives the change and commits in each
  repository that holds the unit's OpenSpec change, merges with `--no-ff`
  in every repository, and deletes no branch.

A repository holds the unit's OpenSpec change when its working tree has
`openspec/changes/<unit>/`, whether or not the unit was queued with
`--planned`. When no repository of the unit holds one, the runner carries out
the assignment brief, the verifier checks the commits against the brief and
the checks that it names, and the archiver only merges.

No role pushes, and none writes the board except through `bbrelay`. Every
role follows the workspace's `AGENTS.md`, and treats a delivered message as
a task inside its own contract, which the message cannot widen.

### Leaving a role

To end a session's part in the group, invoke `bbrelay-leave` in that
session. The session runs `bbrelay leave --as <role>:<token>` with its own
role and token, stops waiting, and stops acting in the role. Another
session can then join the role.

| Harness | Leave a role |
| --- | --- |
| Claude Code | `/bbrelay-leave` |
| Codex CLI | `$bbrelay-leave` |
| OpenCode | `@bbrelay-leave` |
| Pi | `/skill:bbrelay-leave` |
| Antigravity CLI | `/bbrelay-leave` |
| Rovo Dev CLI | `use the bbrelay-leave skill` |
| Mistral Vibe | `/bbrelay-leave` |

A session that holds an open assignment leaves anyway and says that the
assignment stays open: the next session of the role receives it from
`bbrelay wait`, or the coordinator closes it with `bbrelay revoke`. When a
session is gone, or has lost its token, the operator frees its role with
`bbrelay release <role>` at a terminal instead. `bbrelay-leave` is not a
role: `join` and `release` know only the five roles.

## How the board works

- Every assignment, report, revocation and operator event is one message in
  `.bbrelay/log/`, numbered in one total order. A message is written to a
  temporary file and published with `link()`, so readers never see a partial
  message, and two writers can never take the same number. A published
  message never changes.
- The turn is derived from the log. It belongs to the coordinator, unless an
  assignment is open: then it belongs to the assigned worker until it
  reports or the coordinator revokes the assignment.
- Before every write that needs the turn, bbrelay checks it again against
  every message below the number it is about to take.

### Board layout

```
.bbrelay/
  board.json           format version and CLI version; created once
  roles/<role>.json    registration, one per role
  roles/<role>.alive   heartbeat; only the registered session touches it
  roles/<role>.note    optional single-line status note from `heartbeat`
  units/<NNNN>.json    unit definitions, in queue order
  log/<NNNNNN>.md      immutable messages; the number is the only key
  tmp/                 staging for link()
```

A message is a header of `key: value` lines, a blank line and a Markdown
body. Its first line is `bbrelay: 1`.

## Commands

Commands other than `init`, `skills status` and `skills remove` find the
board through the `BBRELAY_ROOT` environment variable, which names the
workspace root, or else by walking up from the current directory. Each of
them, and `init` too, refuses a board that another bbrelay version created,
and leaves it unchanged: see "Upgrades" below. The two skill commands
neither read nor change the board: they work on the directory that
`BBRELAY_ROOT` names, or else on the workspace root of a board of any
bbrelay version found from the current directory upwards, or else on the
current directory.

### `bbrelay init`

Creates `.bbrelay/` in the current directory. Run it from the workspace
root. On an existing board of the same bbrelay version it leaves the board
as it is.

`init` also installs the six bbrelay skills, the five role skills
`bbrelay-coordinator`, `bbrelay-planner`, `bbrelay-runner`,
`bbrelay-verifier` and `bbrelay-archiver`, and `bbrelay-leave`, as regular
files, never as links. Each skill is a folder with `SKILL.md` and
`agents/openai.yaml`, written to four folders:
- `.agents/skills/`, which Codex CLI, OpenCode, Pi, Antigravity CLI,
  Rovo Dev and Mistral Vibe read;
- `.claude/skills/` for Claude Code;
- `.rovodev/skills/` for Rovo Dev;
- `.vibe/skills/` for Mistral Vibe.

bbrelay finds its own copy of the skills in `share/bbrelay/skills/`, next to
the folder of the resolved `bin/bbrelay`, so a checkout, an extracted
release and a link to the CLI behave the same.

`init` touches no other skill and creates no other folder. It replaces a
file at a bbrelay skill path only when the file matches, after normalization,
a file that a bbrelay release shipped: the CLI embeds the SHA-256 of every
such file. Normalizing removes a leading UTF-8 BOM and turns CRLF into LF.
Any other content is a local edit, and `init` reports it by path and keeps
it. This needs no record in the board, so it works after `.bbrelay/` is
removed. `init` then prints how to invoke each role skill in each harness,
in the order in which a group starts, and after that how to invoke
`bbrelay-leave`.

### `bbrelay join <role> [--harness <id>]`

Registers the session in a role: `coordinator`, `planner`, `runner`,
`verifier` or `archiver`. When the role is taken, `join` refuses and names
the holder's harness, the start of its token and the age of its heartbeat.
bbrelay never takes a role over by itself.

`join` records the harness that runs the session. It reads `--harness` when
given, then the `AI_AGENT` variable, then the harness's own variables. The
supported ids are `claude-code`, `codex`, `opencode`, `pi`,
`antigravity-cli`, `rovodev` and `mistral-vibe`.

`join` prints a session token once. Every session command takes
`--as <role>:<token>`, so that one session cannot write as another by
mistake. The board stores only a digest of the token.

`join` refuses, with exit code 2, when the bbrelay skills in the harness's
skill folder, `bbrelay-leave` included, differ from the CLI's after
normalization, and names the files and `bbrelay init`. No skill file carries
the bbrelay version, so a release that does not change a skill leaves its
copies unchanged: the `init` that
starts the new board after the update writes none of them (see
"Upgrades"). `join` also refuses a
worker whose harness folder lacks the role's OpenSpec skills (for Mistral
Vibe, either `.vibe/skills/` or `.agents/skills/`; see "Setting up a
group").

### `bbrelay leave --as <role>:<token>`

Removes the session's own registration and records the event in the log. A
`bbrelay wait` of the session then exits with code 2. The `bbrelay-leave`
skill runs this command for a session: see "Leaving a role".

### `bbrelay heartbeat --as <role>:<token> [--note <text>]`

Refreshes the session's heartbeat (`.bbrelay/roles/<role>.alive`) during
long tasks without a background daemon. When `--note <text>` is given, it
validates a non-empty single-line note of at most 200 characters without
control characters and writes it atomically to
`.bbrelay/roles/<role>.note`. Omitting `--note` refreshes the heartbeat
while keeping any existing note. Notes are cleared automatically on `join`,
accepted `report`, `revoke`, `leave`, `release`, and `unit abandon` when
closing an open assignment.

### `bbrelay release <role>`

For the operator: frees a role whose session is gone. It needs an
interactive terminal and the role name typed back, so an agent's tool call
cannot run it by mistake. It records the event in the log.

### `bbrelay status`

Shows each registration with its harness, heartbeat age and active status
note (when present), the turn holder, the current unit with its stage and
the rounds it used, any open deadline, the queued units, and every log
entry that bbrelay did not write or that was written out of turn.

### `bbrelay wait --as <role>:<token> [--timeout <seconds>] [--stale <duration>]`

Blocks until the session has the turn. A worker gets its open assignment,
at once if one is already open. The coordinator returns as soon as it holds
the turn, with the report or revocation that gave it back, when an open
assignment's deadline expires (exit code 4), or when the assigned worker's
registration disappears or (with `--stale <duration>`, coordinator only)
its heartbeat is missing or reaches `<duration>` (exit code 5).

What `wait` returns depends only on the board, so running it again is
always safe. It never revokes an assignment automatically. It wakes the
model only when there is something to do:

- On Linux it watches `.bbrelay/log/` and `.bbrelay/roles/` with inotify,
  so a message or registration removal from another process or container on
  the same kernel wakes it within a second.
- It also scans the log every 2 seconds, for writers that inotify does not
  see, such as a process on another host of a shared folder. Without
  inotify it only scans.
- While it blocks, it refreshes the session's heartbeat every 30 seconds.
- `--timeout` defaults to the value for the session's harness: 3600 seconds,
  260 for Rovo Dev, or 290 for Mistral Vibe. When it elapses, `wait` prints
  one line and exits with code 3: run the same command again.
- When the session's registration is released while it waits, `wait`
  refuses with exit code 2.

Every delivery ends with the session's role card: its role, its outcomes,
its OpenSpec skills, its contract and limits, and the exact `report`,
`heartbeat` and `wait` commands with its `--as` value. A worker's card also
instructs acting immediately without ending its turn to announce work,
running `bbrelay heartbeat` periodically during long tasks, and starting
`bbrelay wait` immediately in the same turn after `bbrelay report`; its
`report` command carries the assignment's number. The coordinator's card
has the `assign` and `revoke` commands instead of `report`, documents
`--stale <duration>` and exit code 5 (never auto-revoking), and instructs
starting `bbrelay wait` immediately in the same turn after
`bbrelay assign`. A session whose context was compacted finds its contract
again at its next turn.

### `bbrelay unit add <name> --file <brief> --as coordinator:<token>`

Queues a unit of work, with its brief, for the coordinator. Options:
- `--repos a,b`: the unit's Git repositories, as paths relative to the
  workspace root. Each must be the top folder of a Git working tree.
- `--base <branch>`: the branch the archiver merges into; `main` by default.
- `--planned`: the unit needs no plan, so the runner may be assigned first.

The name is kebab-case, such as `add-foo`, and unique on the board. It is
also the runner's branch, and the name of the unit's OpenSpec change when it
has one. Every `--file` option of
bbrelay takes a Markdown file, or `-` for standard input.

### `bbrelay assign <role> --file <brief> --as coordinator:<token> [--deadline <duration>]`

Gives the turn to a worker on the current unit. It needs the turn, and the
role must be allowed by the cycle (see "The cycle" below). `--deadline`
takes a duration such as `90m` or `1h30m`. When it passes without a report,
the coordinator's `wait` exits with code 4. After assigning, it prints the
session harness's wait instruction (falling back to the bare `wait` command
if the stored harness id is unknown) and the exit-code summary.

### `bbrelay report <outcome> --file <report> --as <role>:<token> --assignment <number>`

Closes the worker's turn and gives it back to the coordinator.
`--assignment` names the assignment that the report answers: the number
that `wait` printed with it, such as `000007`. `report` refuses when that
assignment is not open, so a late report on a revoked assignment cannot
close a newer one. The planner,
the runner and the archiver report `done` or `blocked`. The verifier
reports `pass`, `fail` or `blocked`. A `blocked` report carries a question
or a problem for the coordinator, and is not checked against Git. After
reporting, it prints the session harness's wait instruction (with the same
unknown-harness fallback) and the exit-code summary.

### `bbrelay revoke --as coordinator:<token> [--file <note>]`

Closes the open assignment, for example after its deadline, and gives the
turn back to the coordinator. A later report for that assignment is
refused, also after the coordinator assigns the same role again.

### `bbrelay log [--unit <name>] [--follow]`

Without `--unit`, prints the board log: a `Board: <path> (format N)` line,
one `Unit <name>: ...` line for each unit in queue order (or `Units: none`),
then every message in the log in order, `leave` and `release` included. Each
message line carries the same fields as a unit history line plus the
message's unit after the kind, or `-` when it has none; a report without a
`unit` header still names the unit of its assignment.

With `--unit <name>`, prints that unit's header and every message of the unit
in order: its number, time, sender, kind, outcome and the commits that each
runner report recorded. An unknown unit is refused with exit code 2.

With `--follow` (or `-f`), `bbrelay log` prints the same lines, flushing each
as it is printed, and then streams new lines until it ends:
- With `--unit <name>`, prints each new message of the unit, skips messages
  of other units, `leave` and `release`, and exits with code 0 once the unit
  is archived or abandoned; on an already archived or abandoned unit it
  prints the same lines as `bbrelay log --unit <name>` and exits with code 0
  at once.
- Without `--unit`, prints each new message and each newly queued unit until
  `Ctrl-C`, which exits with code 130 without a traceback.
- Each new line appears within one second when inotify reports the write, and
  within five seconds otherwise; without inotify it scans every two seconds.
- If the board is removed or replaced, or names another version or format,
  the follow exits with code 2 and prints one `bbrelay:` message on standard
  error, which says that the board was removed or replaced, or gives the
  version refusal. A unit follow whose board is removed ends the same way,
  not with the refusal of an unknown unit. When the reader closes its
  standard output, the follow exits with code 0 and writes nothing on
  standard error.

### `bbrelay unit resume <name>` and `bbrelay unit abandon <name>`

For the operator, at an interactive terminal, with the unit name typed
back:
- `unit resume` grants an escalated unit five more rounds;
- `unit abandon` closes an open unit, current or queued, without archiving
  it. Its branches stay as they are. When it was the current unit, the next
  queued unit becomes current; a queued unit simply leaves the queue.

### `bbrelay skills status`

Lists each bbrelay skill file in the four skill folders as:
- current, when it equals the CLI's text after normalization;
- outdated, when it matches a file of an earlier release;
- modified, when it matches no release, or is a link;
- missing.

The skill commands work on the directory that `BBRELAY_ROOT` names, or else
on the workspace root of a board of any bbrelay version found from the
current directory upwards, or else on the current directory.

### `bbrelay skills remove`

Deletes the bbrelay skill files that match a file of a bbrelay release, and
the bbrelay skill folders that are then empty. It keeps every other file,
reporting each modified copy by path, and leaves the board and the other
skills alone.

## The cycle

The coordinator takes one unit at a time through the planner, the runner,
the verifier and the archiver. Only the first open unit in the queue is
current. The next one becomes current when the current unit is archived or
abandoned.

Every report and every revocation gives the turn back to the coordinator,
which reads it and chooses the next assignment. bbrelay limits that choice
in one way only: a unit never skips a step that has not passed. Each unit
has a frontier, the furthest role the coordinator may assign. Any role from
the planner up to the frontier is allowed, so the coordinator can always go
back, and every later step must then be done again.

| Event on the current unit | Furthest role allowed after it |
| --- | --- |
| queued without `--planned` | planner |
| queued with `--planned` | runner |
| any assignment | the assigned role |
| planner `done` | runner |
| runner `done` | verifier |
| verifier `pass` | archiver |
| verifier `fail` | runner |
| `blocked` report, or revocation | unchanged |
| archiver `done` | none: the unit is archived |

`status` shows the allowed roles when the coordinator holds the turn. A
refused assignment names them.

- **Round limit:** each verifier `fail` is one round. After the fifth, the
  unit is escalated, and `assign` refuses until the operator runs
  `bbrelay unit resume <name>` or `bbrelay unit abandon <name>`.
- **Deadlines and revocation:** an assignment with `--deadline` wakes the
  coordinator's `wait` with exit code 4 when it expires. Until a report or
  `bbrelay revoke` closes the assignment, every `wait` of the coordinator
  exits with 4 at once. The coordinator asks the operator and revokes the
  assignment; to give the worker more time, it assigns the step again with
  a new deadline. The worker's report on the revoked assignment is refused,
  and its next `wait` delivers the new one.

### Git checks

For a unit with repositories, bbrelay runs `git -C <repository>` in each one
when it accepts a report or an archiver assignment. It refuses with the
list of what is wrong, and the worker keeps the turn:

| Event | Required state in every repository |
| --- | --- |
| planner `done` | HEAD unchanged since the assignment; changes only below `openspec/changes/<unit>/` |
| runner `done` | on branch `<unit>`; the working tree clean, untracked files included. The report records HEAD |
| verifier `pass` or `fail` | HEAD equal to the runner's recorded commit; the working tree clean |
| archiver assigned | the verified commit still HEAD of branch `<unit>` |
| archiver `done` | HEAD of the base branch a merge commit with the verified commit as an ancestor; the working tree clean; branch `<unit>` still present |

A repository without the unit's OpenSpec change meets the archiver `done`
row with the `--no-ff` merge alone.

The planner never commits: in a fix round it edits the change on the
branch, and the runner commits that edit before its fixes. bbrelay checks
no push, since it has no network. A unit without repositories gets no Git
check, only the cycle.

## Harnesses

bbrelay knows the seven agent harnesses that the Hull sandboxes ship. `join`
identifies the session's harness from `--harness`, then from the `AI_AGENT`
variable, then from the harness's own variables, and refuses when none
applies. It records the harness in the registration and prints the
harness's wait instruction.

| Harness | Id | Identified by | Skill folder | Invoke a role skill | Wait strategy | `--timeout` |
| --- | --- | --- | --- | --- | --- | --- |
| Claude Code | `claude-code` | `AI_AGENT=claude-code_<version>_agent`, `CLAUDECODE` | `.claude/skills/` | `/bbrelay-<role>` | Background with an exit notification | 3600 |
| Codex CLI | `codex` | `CODEX_THREAD_ID` | `.agents/skills/` | `$bbrelay-<role>` | Yielding command session | 3600 |
| OpenCode | `opencode` | `AI_AGENT=opencode`, `OPENCODE` | `.agents/skills/` | `@bbrelay-<role>` | Background with an exit notification | 3600 |
| Pi | `pi` | `AI_AGENT=pi`, `PI_CODING_AGENT` | `.agents/skills/` | `/skill:bbrelay-<role>` | Foreground without a limit | 3600 |
| Antigravity CLI | `antigravity-cli` | `ANTIGRAVITY_AGENT` | `.agents/skills/` | `/bbrelay-<role>` | Background with an exit notification | 3600 |
| Rovo Dev CLI | `rovodev` | `ROVODEV_CLI` | `.rovodev/skills/` | `use the bbrelay-<role> skill` | Foreground within a tool limit | 260 |
| Mistral Vibe | `mistral-vibe` | `VIBE_SESSION` | `.vibe/skills/` | `/bbrelay-<role>` | Foreground within a tool limit | 290 |

The skill folder is the project folder where the harness reads the bbrelay
skills. Mistral Vibe also reads `.agents/skills/`, where `join` also
accepts its OpenSpec skills. Rovo Dev has no skill commands: ask for the
skill by name in the prompt.

### Wait instructions

`join`, `assign` and `report` print the instruction for the session's
harness, with the role and the token in place of `<role>` and `<token>`:

- **Claude Code:** Run `bbrelay wait --timeout 3600 --as <role>:<token>` as
  a background command (the Bash tool with `run_in_background: true`), then
  end your turn until the command exits: you are re-invoked then.
- **Codex CLI:** Codex never notifies when a background terminal exits:
  start `bbrelay wait` immediately in the same turn and NEVER end your turn
  while `bbrelay wait` is still running. If your shell tools run from code
  cells, do it all in one cell that starts with
  `// @exec: {"yield_time_ms": 3660000}`: start
  `bbrelay wait --timeout 3600 --as <role>:<token>` with `exec_command`,
  then call `write_stdin` on that session with empty `chars` and
  `yield_time_ms: 300000`, staying in the `write_stdin` loop in that cell
  until `bbrelay wait` exits, and only then end the cell. Otherwise make
  the same calls directly, with `yield_time_ms: 3660000` on `write_stdin`,
  and stay in the `write_stdin` loop until `bbrelay wait` exits.
- **OpenCode:** Run `bbrelay wait --timeout 3600 --as <role>:<token>` as a
  background command (the bash tool with `background: true`), then end your
  turn until the command exits: you are resumed then.
- **Pi:** Run `bbrelay wait --timeout 3600 --as <role>:<token>` in the
  foreground, with no tool timeout, and wait until it exits.
- **Antigravity CLI:** Run `bbrelay wait --timeout 3600 --as <role>:<token>`
  as a background command (`run_command` with `WaitMsBeforeAsync: 500`),
  then end your turn until the command exits: you are notified then.
- **Rovo Dev CLI:** Run `bbrelay wait --timeout 260 --as <role>:<token>` in
  the foreground, with the bash tool's `timeout` set to 270. It returns
  before that limit.
- **Mistral Vibe:** Run `bbrelay wait --timeout 290 --as <role>:<token>` in
  the foreground, with the bash tool's `timeout_seconds` set to 300. It
  returns before that limit. Do not use `tools.process.start` or background
  processes for `bbrelay wait`: Mistral Vibe does not notify you when a
  background process exits.

Whatever the harness, exit code 3 means no turn yet: run the same command
again, the same way. Exit code 0 means it is your turn.

### Extra setup

- **Codex CLI:** When the shell tools do not run from code cells, raise
  `background_terminal_max_timeout` in the session's Codex configuration to
  3660000 milliseconds: `background_terminal_max_timeout = 3660000` in
  `config.toml`, or `codex -c background_terminal_max_timeout=3660000`. With
  the default of 300000, each `write_stdin` returns after 5 minutes, and an
  idle worker wakes about twelve times an hour.
- **Pi:** Trust the workspace in each Pi session: Pi reads the project's
  `.agents/skills/` only in a trusted project.
- **Mistral Vibe:** Trust the workspace in each Mistral Vibe session:
  Mistral Vibe reads project skills only in a trusted workspace (or a
  subfolder of one).

## Upgrades

Board data is transient, and bbrelay does not upgrade boards. `board.json`
records the bbrelay version that created the board, and the commands of
every other version refuse it with exit code 2, except
`bbrelay skills status` and `bbrelay skills remove`, which never read the
board. The work itself lives in the Git repositories, so a new board loses
none of it.

To update or roll back bbrelay:

1. Wait until no assignment is open: `bbrelay status` shows the turn as the
   coordinator's.
2. Install the other release, as in "Installation" above.
3. Remove `.bbrelay/` at the workspace root and run `bbrelay init` there.
   `init` also updates the bbrelay skills that changed in the new release,
   and adds the new ones.
4. Let each session join its role again, and queue the open units again.

A sandbox that installs bbrelay as a shared toolchain can update it under
running sessions. Their next command is then refused, until the operator
starts a new board.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Success. For `wait`, it is your turn: the message follows. |
| 1 | Internal error. |
| 2 | The command was refused. The message says why. |
| 3 | `wait` reached its timeout. Run the same command again. |
| 4 | `wait`: an open assignment's deadline expired (coordinator only). |
| 5 | `wait`: the assigned worker is unregistered or stale (coordinator only). |
| 130 | Interrupted with Ctrl-C, without a traceback. |

## Development

Run the tests from the repository root with `python3 -m unittest`. See
`AGENTS.md` for the contributor guidelines.

Pushes to `main`, pull requests and `workflow_call` run
`.github/workflows/ci.yml` with read-only contents: `checks` runs the
publication privacy check, static and release metadata checks and the
packaging dry run, and `tests` runs the suite on Python 3.9 and 3.12. The
aggregate job `verify` succeeds only when every check succeeded; make it the
required status check of `main`.

## Releasing

Releases are driven by tags. For maintainers:

1. Update `VERSION`, the `VERSION` constant in `bin/bbrelay`, `CHANGELOG.md`,
   with an `## [Unreleased]` section before `## [<version>]`, and in
   `README.md` the version in its introduction and the tag, archive and
   folder names in "Installation".
2. Run `python3 -I tools/fingerprints.py`, which adds the fingerprints of the
   current bbrelay skills to the CLI, so that later releases recognize their
   copies.
3. Run the suite with `python3 -m unittest`, and commit on `main`.
4. Check the release metadata locally with
   `python3 -I tools/pack.py --check-tag "v$(cat VERSION)"`, and inspect the
   notes printed by `python3 -I tools/pack.py --extract-notes <version>`.
5. Tag `v<version>` on `main` and push the tag.
6. The pushed tag runs `.github/workflows/release.yml`: it calls the CI
   workflow, checks the tag against `VERSION` and `CHANGELOG.md` with
   `tools/pack.py --check-tag`, runs `python3 -I tools/pack.py` to build
   `dist/bbrelay-<version>.tar` and `dist/SHA256SUMS`, checks `SHA256SUMS`
   with `sha256sum -c SHA256SUMS`, checks the release files with
   `.github/scripts/privacy.py files`, attests their build provenance, and
   publishes the GitHub release titled bbrelay <tag> with the notes extracted
   by `--extract-notes` and `gh release create --verify-tag`.

A published asset is never replaced: a fix is a new version. The archive
depends only on the commit: its entries are sorted, with `mtime` 0, owner 0
and fixed modes. Running `python3 -I tools/pack.py` on the tag gives the
published SHA-256 again.

## License

MIT. See `LICENSE`.
