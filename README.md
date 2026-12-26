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

bbrelay is at version 0.1.0 and still in development: the commands below
are the ones available so far.

## Requirements

- Python 3.9 or later. bbrelay uses the standard library only.
- A workspace file system with hard links, such as a local disk or a
  container bind mount.
- On Linux, `wait` uses inotify. Elsewhere it scans the board.

## Quick start

Create the board at the workspace root:

```bash
cd <workspace>
bbrelay init
```

Each harness session then registers in its role and keeps the token that
`join` prints:

```bash
bbrelay join runner
bbrelay wait --as runner:<token>
```

`bbrelay status` shows the registrations, the turn, the units and any file
in the log that bbrelay did not write.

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
  units/<NNNN>.json    unit definitions, in queue order
  log/<NNNNNN>.md      immutable messages; the number is the only key
  tmp/                 staging for link()
```

A message is a header of `key: value` lines, a blank line and a Markdown
body. Its first line is `bbrelay: 1`.

## Commands

Commands other than `init` find the board through the `BBRELAY_ROOT`
environment variable, which names the workspace root, or else by walking up
from the current directory. Every command, `init` included, refuses a board
that another bbrelay version created, and leaves it unchanged: see
"Upgrades" below.

### `bbrelay init`

Creates `.bbrelay/` in the current directory. Run it from the workspace
root. On an existing board of the same bbrelay version it changes nothing.

### `bbrelay join <role> [--harness <id>]`

Registers the session in a role: `coordinator`, `planner`, `runner`,
`verifier` or `archiver`. When the role is taken, `join` refuses and names
the holder's harness, the start of its token and the age of its heartbeat.
bbrelay never takes a role over by itself.

`join` records the harness that runs the session. It reads `--harness` when
given, then the `AI_AGENT` variable, then the harness's own variables. The
supported ids are `claude-code`, `codex`, `opencode`, `pi`,
`antigravity-cli` and `rovodev`.

`join` prints a session token once. Every session command takes
`--as <role>:<token>`, so that one session cannot write as another by
mistake. The board stores only a digest of the token.

### `bbrelay leave --as <role>:<token>`

Removes the session's own registration and records the event in the log.

### `bbrelay release <role>`

For the operator: frees a role whose session is gone. It needs an
interactive terminal and the role name typed back, so an agent's tool call
cannot run it by mistake. It records the event in the log.

### `bbrelay status`

Shows each registration with its harness and heartbeat age, the turn holder,
the current unit with its stage and the rounds it used, any open deadline,
the queued units, and every log entry that bbrelay did not write or that
was written out of turn.

### `bbrelay wait --as <role>:<token> [--timeout <seconds>]`

Blocks until the session has the turn. A worker gets its open assignment,
at once if one is already open. The coordinator returns as soon as it holds
the turn, with the report or revocation that gave it back, or when an open
assignment's deadline expires.

What `wait` returns depends only on the board, so running it again is
always safe. It wakes the model only when there is something to do:

- On Linux it watches `.bbrelay/log/` with inotify, so a message from
  another process or container on the same kernel wakes it within a
  second.
- It also scans the log every 2 seconds, for writers that inotify does not
  see, such as a process on another host of a shared folder. Without
  inotify it only scans.
- While it blocks, it refreshes the session's heartbeat every 30 seconds.
- `--timeout` defaults to the value for the session's harness: 3600 seconds,
  or 260 for Rovo Dev. When it elapses, `wait` prints one line and exits
  with code 3: run the same command again.
- When the session's registration is released while it waits, `wait`
  refuses with exit code 2.

## Upgrades

Board data is transient, and bbrelay does not upgrade boards. `board.json`
records the bbrelay version that created the board, and every other version
refuses it with exit code 2. The work itself lives in the Git repositories,
so a new board loses none of it.

To update or roll back bbrelay:

1. Wait until no assignment is open: `bbrelay status` shows the turn as the
   coordinator's.
2. Install the other release.
3. Remove `.bbrelay/` at the workspace root and run `bbrelay init` there.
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

## Development

Run the tests from the repository root with `python3 -m unittest`. See
`AGENTS.md` for the contributor guidelines.

## License

MIT. See `LICENSE`.
