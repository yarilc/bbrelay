# Design

## Context

See proposal.md for why. These facts shape the design:

- **Sessions.** Each harness session may run in its own sandboxed container,
  with restricted networking and a home that does not persist. The workspace
  is then the only medium that every session shares.
- **First deployment.** The Hull wrappers run one harness each in a rootless
  container: Claude Code (`hull-amber`), Antigravity CLI (`hull-cobalt`),
  Codex CLI (`hull-jade`), Rovo Dev CLI (`hull-opal`), Pi (`hull-quartz`) and
  OpenCode (`hull-slate`). On macOS the workspace bind mount is `virtiofs`
  through the Podman Machine. Their images ship `python3` (Python 3.11) and
  `git`. The separate kit `bbrelay-toolchain` pins each bbrelay release and
  brings it into their read-only toolchain library as a default toolchain
  (D17). bbrelay itself knows nothing of Hull.
- **Harness waits.** A model call costs tokens; a process that blocks inside
  a tool call does not. So the cost of listening is the number of times the
  model wakes with nothing to do, not how often the CLI looks at the disk.
  How long a harness lets a tool call block, and whether it reports a
  background command's exit, differs per harness (see Q1).
- **OpenSpec as the reference.** The workspace already installs OpenSpec
  2.4.1 skills for all six harnesses, and OpenSpec maintains the most
  complete map of where each harness reads skills and how it invokes them.
  bbrelay follows OpenSpec's strategy for skills: where they go, how a
  release recognizes its own copies, and how freshness is decided (D12,
  D13). OpenSpec gets its directory map from the `skills` package
  (`vercel-labs/skills`), which it bundles at `1.9.1`.

### Spikes run before this change

All spikes ran on 2026-12-25 in a hull-core session on Linux `aarch64` with
Python 3.11.2, on the macOS Podman Machine. The workspace was mounted on
`virtiofs`. Each spike used a throwaway directory under `.scratch/` in the
workspace root, which was removed afterwards. The second container came from
the same rootless engine: the Rocky Linux 9 image, with `--network=none` and
the same host path bind-mounted.

1. **Does inotify see writes made by another container?**
   - Command: a Python watcher, using `inotify_init1` and `inotify_add_watch`
     through `ctypes`, watched a directory for `IN_MOVED_TO`, `IN_CREATE` and
     `IN_CLOSE_WRITE`. A thread in the same process ran `os.scandir` every
     100 ms. Writers wrote each file into a sibling `tmp/` and then moved it
     into the watched directory, once a second, recording the time just
     before the move. Three files came from the same container and four from
     the second container.
   - Result:
     - every move produced `IN_MOVED_TO` in 4-7 ms from the same container
       and in 2-10 ms from the second container;
     - the 100 ms scan saw each file in 35-85 ms;
     - the two containers share one kernel clock, so the latencies are
       comparable.
2. **Do `rename()` and `O_EXCL` have exactly one winner?**
   - Command: two processes started at the same instant and raced 300 times.
     Each time both renamed the same source file to two different names, then
     both created the same file with `O_CREAT|O_EXCL`.
   - Result: every iteration had exactly one winner for each operation.
     `rename` split 149/151 and `O_EXCL` 150/150, so the two processes really
     raced. No source file remained.
3. **Does `link()` publish a complete file exclusively?**
   - Command: two processes raced 300 times. Each wrote a full message to its
     own temporary file, called `fsync`, and called `os.link()` to the same
     final name.
   - Result:
     - every final name had exactly one winner (131/169), and its content was
       that writer's full message;
     - the loser got `FileExistsError`;
     - after the temporary files were removed, each published file had one
       link.

Not covered: writers outside the session kernel, such as a process on the
macOS host itself or a Windows process writing through WSL `/mnt/c`, and races
between the host and a container. D6 does not rely on inotify for them.

### Harness matrix from the pinned sources (Q1, phase A)

On 2026-12-25 the tagged sources were cloned under `.scratch/` and read
without being run:
- OpenSpec `v2.4.1`, with the `skills` package `1.9.1` that it bundles;
- Codex `rust-v0.179.0`;
- OpenCode `v2.6.5`;
- Pi `v1.10.0`, the version `hull-quartz` pins.

The same day this session's own environment was read for Claude Code
2.1.352. Antigravity CLI 1.6.1 and Rovo Dev (ACLI 1.3.43-stable) are closed
source, so their rows come from their official documentation and OpenSpec's
`docs/supported-tools.md`. Phases B and B2, in the next section, checked
every row in a session of each wrapper. Where the two differ, phase B holds.

| Harness | Project skill folder | Invocation | Identifying variables | Waiting without polling |
| --- | --- | --- | --- | --- |
| Claude Code | `.claude/skills/` | `/bbrelay-<role>` | `CLAUDECODE=1`, `AI_AGENT=claude-code_<version>_agent` | `run_in_background`; the session is re-invoked when the command exits |
| Codex CLI | `.agents/skills/` | `$bbrelay-<role>`; `/` is not recognized | `CODEX_THREAD_ID`, `CODEX_SESSION_ID`, `CODEX_VERSION`, `CODEX_CI=1` | `exec_command` yields after 10 s (at most 30 s) and leaves the process running. An empty `write_stdin` then waits 5-300 s; the cap is `background_terminal_max_timeout`, default 300 000 ms |
| OpenCode | `.agents/skills/`, and also `.claude/skills/` and `.opencode/skills/` | `/bbrelay-<role>` | `OPENCODE=1`, `AI_AGENT=opencode`, `OPENCODE_SESSION_ID` | `background: true`: notified on exit and resumed automatically. Without an explicit timeout there is no limit. A foreground call is capped at 10 minutes and then moves to the background |
| Pi | `.agents/skills/` in the current directory or an ancestor, once the project is trusted | `/skill:bbrelay-<role>` | `PI_CODING_AGENT=true`, `AI_AGENT=pi` | foreground; `timeout` is optional, in seconds, with no default |
| Antigravity CLI | `.agents/skills/` | phase B | phase B | `run_command` moves a command to the background after at most 10 s and notifies on exit (reported, not measured) |
| Rovo Dev CLI | `.agents/skills/` and `.rovodev/skills/` | by name in the prompt ("use the bbrelay-runner skill"); there are no slash commands | phase B | phase B (a 60 s tool limit was reported in 2025) |

Evidence, by harness:
- **Codex:**
  - `codex-rs/core/src/unified_exec/mod.rs`: `MIN_YIELD_TIME_MS` 250,
    `MAX_YIELD_TIME_MS` 30 000, `DEFAULT_MAX_BACKGROUND_TERMINAL_TIMEOUT_MS`
    300 000;
  - `core/src/tools/handlers/unified_exec.rs`: a default `yield_time_ms` of
    10 000;
  - `core/src/unified_exec/process_manager.rs`: the clamp of an empty
    `write_stdin` and `CODEX_CI=1` for unified exec children;
  - `core/src/exec_env.rs` and `protocol/src/shell_environment.rs`: the
    session, thread and version variables.
- **OpenCode:**
  - `packages/core/src/tool/plugin/shell.ts`: `DEFAULT_TIMEOUT_MS` of 2
    minutes and `MAX_TIMEOUT_MS` of 10 minutes, the background notification,
    `OPENCODE=1` and `AI_AGENT`;
  - `packages/core/src/config/plugin/skill.ts`: it reads `.claude` and
    `.agents` skills and keys them by skill id, so identical copies collapse
    into one skill.
- **Pi:**
  - `packages/coding-agent/src/core/tools/bash.ts`: the optional timeout;
  - `packages/coding-agent/src/cli/setup.ts`: the two variables;
  - `packages/coding-agent/src/core/trust-manager.ts`: project trust for
    `.agents/skills`;
  - `packages/coding-agent/docs/skills.md`: `/skill:name` and
    `disable-model-invocation`.
- **Folders:** the `skills` 1.9.1 registry gives `.claude/skills` for Claude
  Code, `.rovodev/skills` for Rovo Dev, and `.agents/skills` for the other
  four. This workspace's OpenSpec setup matches: `.agents/skills/.openspec-target`
  marks `claude` and `rovodev` as `own-files`.
- **Invocation:** OpenSpec's `docs/supported-tools.md` gives `$name` for
  Codex (openai/codex issue 11817) and states that Rovo Dev has no
  slash-command surface.

Idle cost that follows from the table: about zero wake-ups for Claude Code,
OpenCode and Pi, and about twelve an hour for Codex with its default
configuration. Antigravity CLI and Rovo Dev are measured in phase B.

### Harness sessions (Q1, phases B and B2)

On 2026-12-26 the operator ran one session in each wrapper, at most two at a
time, on a throwaway Git workspace under `.scratch/`. Each session got the
same prompt and a probe script, which recorded with timestamps:
- the names of the environment variables, with values only for identifying
  ones and never for tokens, keys or session identifiers;
- which of eleven test skills ran, each with its own random token. The skills
  sat in eight candidate folders (`.agents`, `.agent`, `.claude`, `.codex`,
  `.gemini`, `.opencode`, `.pi` and `.rovodev`). Three of them set
  `disable-model-invocation: true`, and the operator invoked those;
- a 660 s command, in the foreground and, where the harness allows it, in
  the background, with a record every 15 s and on any signal;
- a mark when the agent was woken after the command exited.

Phase B2, the same day, repeated Codex and Rovo Dev with the waiting
parameters that their tool definitions describe. Every 660 s command ran to
the end: no harness killed one. The versions were those of Q1. Rovo Dev
reported `ROVO_DEV_CLI_VERSION=202612.18.1`, and every session ran Python
3.11.2. The latencies below run from the command's exit to the agent's next
mark, so they include one model turn.

| Harness | Skill folders read | Explicit invocation | Identifying variables | Waiting, as measured |
| --- | --- | --- | --- | --- |
| Claude Code | `.claude/skills/` only | `/name` | `CLAUDECODE=1`, `AI_AGENT=claude-code_2-1-352_agent` | A foreground call stops waiting at 600 s; the command moves to the background, keeps running, and the session is notified when it exits. `run_in_background` ran 660 s with no limit; latency 2-3 s |
| Codex CLI | `.agents/skills/`, `.codex/skills/` | `$name`; `/name` is not recognized | `CODEX_CI=1`, `CODEX_THREAD_ID`, `CODEX_SESSION_ID`, `CODEX_VERSION`; no `AI_AGENT` | `exec_command` returned after 10 s and an empty `write_stdin` after 300 s; `background_terminal_max_timeout` is not set in `hull-jade`. Shell tools run from code cells, and one cell that looped on `write_stdin` waited 660 s and woke the model once; latency 2.3 s (B2) |
| OpenCode | `.agents/skills/`, `.claude/skills/`, `.opencode/skills/` | `@name` | `OPENCODE=1`, `AI_AGENT=opencode`, `OPENCODE_SESSION_ID` | A foreground call without a timeout stops waiting at 120 s, then the command moves to the background and the session is notified on exit. `background: true` ran 660 s; latency 2-3 s |
| Pi | `.agents/skills/`, `.pi/skills/` | `/skill:name` | `PI_CODING_AGENT=true`, `AI_AGENT=pi`, `PI_SESSION_ID` | A foreground call without a timeout ran 660 s. There is no background mode with an exit notification |
| Antigravity CLI | `.agents/skills/`, `.agent/skills/`; not `.gemini/skills/` | `/name` | `ANTIGRAVITY_AGENT=1`, `ANTIGRAVITY_CONVERSATION_ID`; no `AI_AGENT` | `run_command` waits `WaitMsBeforeAsync` (500-10 000 ms), then moves the command to the background and notifies on exit. It ran 660 s; latency 5-6 s |
| Rovo Dev CLI | `.agents/skills/`, `.rovodev/skills/` | by name in the prompt | `ROVODEV_CLI=1`, `ROVO_DEV_CLI_VERSION`; no `AI_AGENT` | `bash` stops waiting at 60 s, or at its `timeout`, which is capped at 270 s (B2). The command keeps running, but the session is never told that it exited: only a later `bash` call with its PID shows it |

Notes:
- **`disable-model-invocation`.** Claude Code, OpenCode, Pi, Antigravity CLI
  and Rovo Dev did not show the manual skills to the model, and each loaded
  them when the operator invoked them. Codex listed one, and its model ran it
  unasked. In B2 a skill that also had `agents/openai.yaml` with
  `policy: allow_implicit_invocation: false` was missing from Codex's
  catalog, and `$name` still ran it.
- **Extra folders.** The sessions also read `.codex/skills`, `.pi/skills`,
  `.agent/skills` and `.opencode/skills`. D12 needs none of them: each
  harness reads at least one of `.agents/skills`, `.claude/skills` and
  `.rovodev/skills`.
- **Pi trust.** No trust prompt appeared in `hull-quartz`, and
  `.agents/skills` was read anyway. The cause was not determined, so the
  README keeps the trust step.
- **Codex code cells.** In `hull-jade`, Codex runs its shell tools from code
  cells. In phase B the agent waited on the cell in 60 s steps, so the model
  woke about once a minute. In B2 one cell, with the pragma
  `// @exec: {"yield_time_ms": 900000}`, started the command with
  `exec_command`, looped on an empty `write_stdin` with
  `yield_time_ms: 300000` until the exit, and only then returned.
- **Rovo Dev's limit.** Its tool description says of `timeout`: "Optional
  timeout in seconds. [...] This option is capped at 270 seconds." With 900
  the call returned after 270 s with "Command timed out after 270 seconds and
  is continuing to run in background." A value of 3600 is accepted without an
  error, but the cap still applies. Without a `timeout`, phase B got the same
  message after 60 s.

Evidence from the Codex `rust-v0.179.0` source, read under `.scratch/`
without running it:
- `codex-rs/skills/src/metadata.rs` and `model.rs`: `agents/openai.yaml`
  with `policy.allow_implicit_invocation`, `true` when absent;
- `ext/skills/src/provider/host.rs`: a skill set to `false` is hidden from
  the prompt;
- `ext/skills/src/selection.rs`: an explicit mention selects any enabled
  skill by name, hidden or not;
- `code-mode-protocol/src/runtime.rs`: a default cell wait of 10 000 ms;
  `core/src/config/mod.rs`: a default cell yield of 30 000 ms;
  `code-mode-runtime/src/service.rs` and `core/src/code_mode_host.rs`: a cell
  yield is capped only by an optional `max_yield_time_ms`, which sessions do
  not set;
- `config/src/config_toml.rs` and `core/src/unified_exec/process_manager.rs`:
  `background_terminal_max_timeout` is a top-level `config.toml` key, in
  milliseconds, default 300 000, and an empty `write_stdin` waits its
  `yield_time_ms` clamped between 5 000 ms and that key. Read on 2026-12-26
  for group 4.

Idle cost with the D7 timeouts: about one wake-up an hour for Claude Code,
OpenCode, Antigravity CLI, Pi and Codex in code cells, about twelve for Codex
without code cells, and about fourteen for Rovo Dev. Waits longer than 660 s
were not measured (see Risks).

## Goals / Non-Goals

**Goals:**
- The CLI, not the agents' discipline, enforces turns, the cycle order and
  the Git state at each handover.
- An idle worker costs close to zero model tokens on every harness that allows
  a long blocking call or an exit notification.
- Every rule lives in the CLI, installed outside the workspace. The board
  holds only data.
- The same files run on every architecture, and a release is built offline
  with Python alone.
- bbrelay depends on no sandbox, so any packager can pin a release.

**Non-Goals:**
- Security against a hostile agent. Any session can write the board's files
  directly; the board is a cooperative channel (see Risks).
- Locking that works across hosts or network file systems other than the
  ones the sessions use.
- A history format meant for other tools. `bbrelay log` is the interface.

## Decisions

The operator confirmed every decision below on 2026-12-25. D1-D13, D15 and
D16 were confirmed during exploration or in the review of the first draft,
when the tool and the kit were still one repository. D14 and D17 came with the
split into this repository and `bbrelay-toolchain`, and were confirmed in the
review of the split. The operator revised D10 on 2026-12-26, and the same day
approved the Q1 results: the D7 profile values and timeouts, and the Codex
metadata file of D13. Also on 2026-12-26, the operator replaced D15: board
data is transient, and boards are not upgraded. Each decision is marked
**Confirmed**.

### D1. One Python file, standard library only (Confirmed)

`bin/bbrelay` is a single Python 3.9+ script with the shebang
`#!/usr/bin/env -S python3 -I`. Isolated mode matters: agents run the CLI
from the workspace, and without `-I` a planted `json.py` in the current
directory would be imported.

- **Alternative: a static Go binary.** Needs a build for each architecture
  and operating system, and binary releases that users must trust.
- **Alternative: POSIX shell.** Too fragile for atomic publication, parsing
  and Git checks.
- **Alternative: Node.js.** Not every host or image ships it, so a release
  would have to bundle a runtime.

### D2. Board layout at the workspace root (Confirmed)

`bbrelay init` creates `.bbrelay/` in the current directory, which the
operator runs from the workspace root. Commands find the board through
`BBRELAY_ROOT`, or else by walking up from the current directory.

```
.bbrelay/
  board.json           format version and CLI version; created once
  roles/<role>.json    registration, one per role, published with link()
  roles/<role>.alive   heartbeat; only the registered session touches it
  units/<NNNN>.json    unit definitions, in queue order
  log/<NNNNNN>.md      immutable messages; the number is the only key
  tmp/                 staging for link()
```

### D3. Publish with link(), keyed by sequence number (Confirmed)

A writer writes the full message to `tmp/<random>`, calls `fsync` and
`os.link()` to `log/<next>.md`, then removes the temporary file. On
`FileExistsError` it lost the race. It re-reads the log, re-checks its right
to write, and then retries or refuses. Role, kind and unit live in the
message header, not in the file name, so two different messages can never
both take the same number.

- **Alternative: `O_EXCL` create, then write.** Readers can see a partial
  message, and a writer that crashes leaves a truncated file that blocks the
  sequence.
- **Alternative: `rename()`.** It replaces an existing target silently, so it
  gives no exclusivity.

A message is a restricted header of `key: value` lines, a blank line, and a
free Markdown body. No YAML library is needed. `bbrelay: 1` is the first
line of every message.

### D4. One turn token, derived from the log (Confirmed)

The token belongs to the coordinator, unless the last turn message is an
assignment that no report or revocation has closed yet. In that case it
belongs to the assigned worker. The CLI checks the token before every turn
write, and `link()` closes the window between the check and the write.
Operator events (release, resume, abandon) are log messages as well, but they
do not need the token.

### D5. Registration, session tokens and heartbeats (Confirmed)

- `join <role>` publishes `roles/<role>.json` with `link()`. If the file
  exists, the command fails. It names the holder's harness, the first
  characters of its session token and the age of its heartbeat. Uniqueness
  of the coordinator, and of every worker role, follows from that.
- `join` prints a random session token once. Each session command takes
  `--as <role>:<token>`, so a second session cannot write as the first by
  mistake. Each command runs in a new process, and Antigravity does not even
  keep environment variables between calls, so the token is passed
  explicitly.
- `wait` touches `roles/<role>.alive` every 30 s while it blocks, and every
  session command touches it too. The heartbeat is only shown to the
  operator. No command takes a role over by itself.
- `leave` removes the caller's own registration. `release <role>` is for the
  operator: it needs an interactive terminal and the role name typed back.
  Harness tool calls have no terminal, so an agent cannot run it by mistake.

### D6. Waiting without waking the model (Confirmed)

- `wait` blocks inside the process. It watches `log/` with inotify through
  `ctypes`, and scans the directory every 2 s for writers outside the session
  kernel. Without inotify, as on a non-Linux host, it only scans.
- What `wait` returns is computed from the board state, not from a cursor, so
  calling it again is always safe:
  - a worker gets its open assignment, at once if one is already open;
  - the coordinator returns as soon as it holds the token, with the message
    that gave it back, or when an open assignment's deadline expires.
- Exit codes: `0` your turn (the message and the role card are printed), `3`
  idle timeout (call `wait` again), `4` a deadline expired (coordinator only),
  `2` the command was refused, `1` an internal error.
- While an expired assignment stays open, every `wait` of the coordinator
  exits `4` at once, since its result depends only on the board. The
  message names `bbrelay revoke`. A deadline is not extended: the
  coordinator revokes the assignment, and to give the worker more time it
  assigns the step again with a new deadline (D10).
- `--timeout` defaults to the value in the harness profile (D7).

### D7. Harness profiles inside the CLI (Confirmed)

The CLI carries one profile for each supported harness, the six that the Hull
wrappers ship:

- an id: `claude-code`, `codex`, `opencode`, `pi`, `antigravity-cli` or
  `rovodev`, the ids of the `skills` registry;
- the environment variables that identify the harness;
- the project skill folder it reads (D12);
- how the operator invokes a skill;
- its wait instruction: the tool and mode to run `wait` with, and the
  `--timeout`.

`join` identifies the harness in this order, and refuses when none applies:

1. `--harness <id>`;
2. `AI_AGENT`, which Claude Code (`claude-code_<version>_agent`), OpenCode
   (`opencode`) and Pi (`pi`) set;
3. the harness's own variables: `CODEX_THREAD_ID` for Codex,
   `ANTIGRAVITY_AGENT` for Antigravity CLI and `ROVODEV_CLI` for Rovo Dev.

It then prints the wait instruction for that harness. There are four
strategies, measured in Q1 phase B:

| Strategy | Harnesses | Instruction | `--timeout` |
| --- | --- | --- | --- |
| Background with an exit notification | Claude Code, OpenCode, Antigravity CLI | run `wait` as a background command (`run_in_background`; `background: true`; `run_command` with `WaitMsBeforeAsync` 500), then end the turn | 3600 |
| Foreground without a limit | Pi | run `wait` in the foreground, with no tool timeout | 3600 |
| Yielding command session | Codex | when shell tools run from code cells: in one cell, with `// @exec: {"yield_time_ms": 3660000}`, start `wait` with `exec_command` and loop on an empty `write_stdin` with `yield_time_ms: 300000` until it exits. Otherwise make the same calls directly, with `yield_time_ms: 3660000` on `write_stdin`: Codex caps it at `background_terminal_max_timeout`, so it waits 300 s by default and the whole `wait` once the operator raises the setting | 3600 |
| Foreground within a tool limit | Rovo Dev | run `wait` in the foreground with the `bash` tool's `timeout` at 270 | 260 |

A timeout of 3600 s costs about one idle wake-up an hour. Rovo Dev's 260 s
leaves 10 s below its 270 s cap for the CLI to start and print, so `wait`
always returns before the tool gives up on it.

The skills stay the same for every harness, and a change in a harness's
limits or invocation is fixed in one place. OpenSpec learned the same:
hand-maintained invocation lists drifted from the files it generates
(`src/core/command-generation/invocation.ts`).

### D8. The role contract travels with every delivery (Confirmed)

Each delivery from `wait` ends with a short role card:

- the role and its allowed outcomes;
- the skills it uses;
- what it must not do;
- the exact `report` and `wait` commands with its `--as`. A worker's
  `report` command also carries `--assignment <number>`, the number of the
  delivered assignment (D10).

The skill only bootstraps a session. After a context compaction the card is
back at the next turn, so a worker cannot forget to return to `wait`.

### D9. Units of work and the queue (Confirmed)

- `unit add <name> --file <brief>` queues a unit, with optional
  `--repos a,b` (paths relative to the workspace root), `--base` (default
  `main`) and `--planned`, for maintenance work that needs no plan.
- The name is kebab-case, and it is also the runner's branch name and the
  OpenSpec change name.
- Only the first open unit is current. The next one becomes current when the
  current unit is archived or abandoned.
- `unit abandon <name>` also closes a queued unit, which is how the operator
  drops it from the queue. The current unit, its open assignment and its
  frontier stay as they are (found by the verification; operator decision,
  2026-12-26).
- `status` shows the queue, the current unit and its stage, the rounds used,
  the token holder, any deadline, and each registration with its heartbeat
  age.

### D10. Enforced transitions (Confirmed)

Every report and every revocation gives the turn back to the coordinator
(D4). Workers never hand work to each other. The coordinator reads each
report and decides the next assignment, and the CLI limits that decision in
one way only: a unit never skips a step whose check has not passed.

The current unit has a frontier, the furthest role the coordinator may
assign. Any role from the planner up to the frontier is accepted. Going back
is always allowed, because every later step must then be done again. Going
past the frontier is refused, and the refusal names the allowed roles.

| Event on the current unit | Frontier after it |
| --- | --- |
| unit added without `--planned` | planner |
| unit added with `--planned` | runner |
| any assignment | the assigned role: every later step must be passed again |
| planner `done` | runner |
| runner `done` | verifier |
| verifier `pass` | archiver, assigned only if every repo's HEAD equals the verified commit |
| verifier `fail` | runner |
| `blocked` report, or revocation | unchanged: the step did not complete |
| archiver `done` | none: the unit is archived |

For example:
- After a `fail`, the coordinator chooses: the planner when the report shows
  a problem in the plan, or the runner for a fix the plan already covers
  (operator decision, 2026-12-26). The verifier cannot be assigned again
  until a new runner `done`, so a `fail` cannot be retried into a `pass`
  on the same commit.
- After a `blocked` archiver, for example a merge conflict because `<base>`
  moved, the coordinator can assign the runner directly. The verifier and
  the archiver then follow again.
- After a `pass`, the coordinator can send the runner back for a small
  change. The `pass` no longer counts, and the archiver waits for a new one.

- **Alternative: a fixed table, with only the planner after a `fail`.** It
  was the first draft. It forced a planner turn even when the coordinator
  judged a direct fix enough. To reach the runner after a `blocked` verifier
  or archiver it also forced a detour through the planner, which could only
  report `done` without changes.

- `revoke` lets the coordinator close an open assignment, for example after
  its deadline expires. After a deadline, `revoke` comes first in every
  case: to give the worker more time, the coordinator assigns the step again
  with a new deadline. The worker's report on the revoked assignment is
  refused, and its next `wait` delivers the new one (found by the
  verification; operator decision, 2026-12-26).
- **Alternative: a command that extends an open deadline.** Not taken:
  revoking and assigning again give the worker more time with the existing
  commands, and `wait` stays a function of the board alone.
- `report` names the assignment it answers with `--assignment <number>`, and
  refuses when that assignment is not the open one. Without it, a late
  report on a revoked assignment would close a new assignment to the same
  role, which the worker never read (found while writing the group
  simulation; operator decision, 2026-12-26). The role card gives the exact
  command with the number.
- The fifth verifier `fail` of a unit escalates the unit. `assign` refuses
  until the operator runs `unit resume <name>`, which grants five more
  rounds, or `unit abandon <name>`. Both are interactive operator commands,
  like `release`.
- `assign --deadline <duration>` records a deadline in the assignment.

### D11. Git state at each handover (Confirmed)

The runner owns the branch and its commits (Confirmed), and the archiver owns
the merge (Confirmed). The CLI runs `git -C <repo>` for each repo of the unit
when it accepts a report or an archiver assignment, and refuses with the list
of violations:

| Event | Checked state |
| --- | --- |
| planner `done` | HEAD unchanged since the assignment; changes only below `openspec/changes/<unit>/` |
| runner `done` | on branch `<unit>`; working tree clean, including untracked files; HEAD recorded in the report |
| verifier `pass` or `fail` | HEAD equal to the runner's recorded commit; working tree clean |
| archiver assigned | the verified commit is still HEAD of `<unit>` |
| archiver `done` | `<base>` HEAD is a merge commit with the verified commit as an ancestor; working tree clean; branch `<unit>` still exists |

A `blocked` report of any role gets no check: the step did not complete,
and the worker must be able to ask its question whatever the state.

The planner never commits. In a fix round it edits the change artifacts on
the branch, and the runner commits them separately ("Update the `<unit>`
plan") before its fixes. Push is not checked, because the CLI has no network.
The role cards forbid it.

### D12. Skills as copies, following OpenSpec's layout and freshness rules (Confirmed)

**Layout.** `init` writes the five role skills as regular files to:
- `.agents/skills/`, the shared folder that Codex CLI, Antigravity CLI,
  OpenCode, Pi and Rovo Dev read;
- `.claude/skills/` for Claude Code;
- `.rovodev/skills/` for Rovo Dev, as OpenSpec does.

Each role skill is a folder with two files: `SKILL.md` and
`agents/openai.yaml` (D13). Q1 phase B confirmed that each harness reads its
folder above.

These are OpenSpec 2.4.1's folders for the six harnesses
(`src/core/shared/skill-paths.ts`, `shared-skill-install.ts`). OpenSpec links
a harness's own folder to the shared one, except on Windows, where it writes
copies. bbrelay always writes copies, so the result is the same on every
host and in CI. OpenCode reads both `.claude/skills/` and `.agents/skills/`,
and the identical copies collapse into one skill.

**Freshness by content.** `join` compares the role skills in the session
harness's folder with the CLI's own text and refuses when they differ, naming
`bbrelay init`. The comparison ignores a UTF-8 BOM and CRLF line endings,
which a Windows checkout with `core.autocrlf` adds. No skill file carries the
bbrelay version, so a release that does not change a skill leaves its copies
unchanged: the `init` that starts the new board after the update (D15)
writes none of them. OpenSpec 2.x made both choices:
- deciding freshness from a version line missed hand-edited bodies, so it
  compares content (`src/core/update.ts`);
- it dropped the per-release `generatedBy` line, so a release that does not
  change a skill does not rewrite it (`src/core/shared/skill-generation.ts`).

**Own copies recognized by released fingerprints.** The CLI embeds the
SHA-256 of the normalized text of every file of every role skill that a
bbrelay release shipped. `init` replaces a file at a role skill path only
when its fingerprint is in that list, and `skills remove` deletes only such
files.
Any other content there is a local edit: it is reported and kept. Only the
five role skill names are ever touched.

This needs no state in the workspace, so it still works after `.bbrelay/` is
deleted. OpenSpec does the same (`src/core/shared/generated-fingerprint.ts`,
`released-generated-fingerprints.ts`). At each release, `tools/fingerprints.py`
adds the shipped skills' fingerprints to the list. A test fails when a
shipped file's fingerprint is missing from the list.

**Status.** `skills status` reports each copy as:
- current, when it equals the CLI's text;
- outdated, when it matches an earlier release;
- modified, when it matches no release;
- missing.

A link at a role skill path, or in its folder, counts as modified: `init`
writes regular files and never writes through a link, and `skills remove`
never deletes through one. `skills status` and `skills remove` need no
board. They work on the workspace root of a board of any version, or else
on the current directory, so they also work during an upgrade (D15).

**Rejected alternative: a manifest with a version stamp.** An earlier draft
of this design had `.bbrelay/skills.json` with each copy's hash, plus
`metadata.bbrelay-version` in each skill. The manifest is lost with the
board, and the stamp rewrites every copy at every release, even one that
leaves the skills unchanged.

**OpenSpec skills.** `join` also checks that the OpenSpec skills of the role
are present in the session harness's folder:
  - planner: `openspec-propose` and `openspec-update-change`;
  - runner: `openspec-apply-change`;
  - verifier: `openspec-verify-change`;
  - archiver: `openspec-sync-specs` and `openspec-archive-change`.

  When one is missing, `join` refuses and names it.

### D13. One skill per role (Confirmed)

The skills are `bbrelay-coordinator`, `bbrelay-planner`, `bbrelay-verifier`,
`bbrelay-runner` and `bbrelay-archiver`.

- The skill name is the role, so no harness needs to parse an argument.
- Each session loads only its own contract.
- The body is short: run `bbrelay join <role>`, then follow what it prints.

The front matter follows the Agent Skills fields that OpenSpec uses:
- `name`, `description`, `license`, and `compatibility: Requires the bbrelay CLI.`;
- `allowed-tools: Bash(bbrelay:*)`, as OpenSpec sets `Bash(openspec:*)`
  (`src/core/shared/allowed-tools.ts`). A harness that honors the field stops
  asking for permission on each `bbrelay` call, which a worker looping on
  `wait` needs. The field only pre-approves and never restricts, and
  harnesses that do not know it ignore it;
- `disable-model-invocation: true`. In Q1 phase B, Claude Code, OpenCode,
  Pi, Antigravity CLI and Rovo Dev hid such a skill from the model and still
  loaded it when the operator invoked it. A role skill then loads only when
  the operator invokes it, so a model cannot take a role by itself. OpenSpec
  does not set it, because its skills are meant to load automatically.

Codex CLI ignores that field: its model listed and ran such a skill unasked.
Each role skill therefore also ships `agents/openai.yaml`, Codex's own
setting:

```yaml
policy:
  allow_implicit_invocation: false
```

It hides the skill from the model's catalog, and `$bbrelay-<role>` still
loads it (Q1 phase B2). The other harnesses ignore the file. It is a skill
file like `SKILL.md`, so the released fingerprints, freshness, `init`,
`skills status` and `skills remove` cover it (D12).

`init` prints, for each harness, how the operator invokes each role skill,
taken from the harness profiles (D7): `/bbrelay-<role>` in Claude Code and
Antigravity CLI, `$bbrelay-<role>` in Codex, `@bbrelay-<role>` in OpenCode,
`/skill:bbrelay-<role>` in Pi, and a request by name in Rovo Dev ("use the
bbrelay-runner skill").

### D14. Release archive (Confirmed)

The repository uses the installed layout: `bin/bbrelay` and
`share/bbrelay/skills/<name>/`, which holds `SKILL.md` and
`agents/openai.yaml`. The CLI finds the skills from its own
resolved path, so a checkout, an extracted release and a toolchain behave the
same.

- `tools/pack.py` builds `bbrelay-<version>.tar`: uncompressed, every entry
  below `bbrelay-<version>/`, holding only `LICENSE`, `bin/bbrelay` and the
  role skills. Entries are sorted, with `mtime` 0, uid and gid 0, empty owner
  names, and modes `0755` for directories and the CLI and `0644` for the
  rest. The same commit gives the same bytes on every host.
- `tools/pack.py` refuses when `VERSION` and the CLI's version differ, or when
  a role skill file has no released fingerprint (D12), so a release cannot
  ship a skill that a later release would not recognize.
- `tools/pack.py` writes the ustar headers itself instead of through
  `tarfile`, so that the bytes do not depend on the Python version. It
  writes `dist/bbrelay-<version>.tar` and `dist/SHA256SUMS`. `.gitattributes`
  keeps every shipped file LF on every checkout. `tools/pack.py` also
  refuses a shipped file with CRLF line endings or a byte order mark, so a
  checkout that ignored `.gitattributes` cannot pack other bytes.
- A release is a tag `v<version>` on `main` and a GitHub release with
  `bbrelay-<version>.tar` and `SHA256SUMS`. A published asset is never
  replaced: a fix is a new version. Since the archive is reproducible, anyone
  can check an asset by packing the tag.
- A packager pins the asset by URL and SHA-256. `bbrelay-toolchain` does so
  with an HTTPS archive source and `strip_components: 1`.
- `VERSION` starts at `0.1.0` (Confirmed): the board format may still change
  before the first full group run on a real workspace.

- **Alternative: GitHub's generated source archive of the tag.** GitHub does
  not promise stable bytes for it, so a pinned SHA-256 can break, and it
  carries tests and planning files.
- **Alternative: a compressed archive.** The CLI and the skills are small,
  and the output of a compressor may change between library versions, which
  would break reproducibility.
- **Alternative: building the asset in a release workflow.** It would add
  pinned GitHub Actions and provenance to maintain. Reproducibility from the
  tag gives the same check without them, and continuous integration is out of
  scope for now.

### D15. Boards are transient and are not upgraded (Confirmed)

- A board holds only the coordination state of one group: registrations, the
  unit queue and the log. The work itself lives in the Git repositories, so a
  lost board loses no work.
- `board.json` records the board format and the version of the CLI that
  created it. Every command, `init` included, refuses a board from another
  CLI version with exit code 2, names both versions and leaves it unchanged.
- bbrelay does not migrate boards. After any update or rollback, the operator
  removes `.bbrelay/` and runs `bbrelay init`; the sessions join again and the
  coordinator queues the open units again. The refusal names these steps.
- A Hull toolchain update reaches running sessions live, and their next
  command is refused. Update bbrelay between units, with no assignment open.

- **Alternative: migrations in `init` within one major version** (the former
  rule). Rejected: the data is transient, and every format change would need
  a migration and its tests.
- **Alternative: refuse only another board format.** Rejected: the CLI
  derives the turn and the frontier from the log by its own rules (D4, D10),
  so a newer CLI could read an older log of the same format and derive
  another state.

### D16. Tests (Confirmed)

- Unit tests use temporary boards and temporary Git repositories.
- Race tests start several processes, as in the spikes.
- The inotify tests skip on non-Linux hosts.
- A full-cycle simulation runs five sessions as processes. It covers a
  `fail` round through the planner and one fixed by the runner, a `blocked`
  answer, a revocation after a deadline, the escalation at the fifth failure,
  and a planned unit without a planner.
- The unit tests cover every refusal in D10 and D11.
- The packing tests build the archive twice from copies with different modes,
  timestamps and file order, and compare the bytes.
- The suite runs with `python3 -m unittest`, so it needs nothing beyond the
  standard library.

### D17. Independent project, packaged by a separate kit (Confirmed)

The tool lives in this repository, `bbrelay`; the Hull kit lives in
`bbrelay-toolchain` (operator decision, 2026-12-25).

- bbrelay is not a Hull family repository: it carries no family block in
  `AGENTS.md`, no copied `.github/` files, and does not count in the family's
  parity checks.
- Its specs (`bbrelay-board`, `bbrelay-cycle`, `bbrelay-skills`,
  `bbrelay-release`) live here. The kit's change keeps only
  `bbrelay-toolchain`.
- The kit pins each release by version and SHA-256. Until bbrelay `1.0.0`
  the Hull admission policy does not make the kit wait 36 hours after a
  release; from `1.0.0` on it does (operator decision, 2026-12-25). That rule
  belongs to the kit and to hull-core, not to this repository.
- The workspace still asks for the privacy check before every push. This
  repository has no copy of the script, so the maintainer runs hull-core's
  `privacy.py` from this checkout, or installs its hooks here. Its `check`
  and the pre-push hook only examine commits past a fixed public baseline
  that the script lists for each repository. Until hull-core lists this
  repository's initial commit, `daa8aa4badc7e2c3b81d318cbe818fb7dffa4bc8`,
  they refuse every ref, so the hull-core family change of the kit adds it
  before the first push. The pre-commit and pre-merge-commit hooks do not
  need it.

- **Alternative: the CLI inside the kit repository.** Rejected by the
  operator: no other kit holds its own sources, and a separate repository
  keeps bbrelay usable without Hull and versioned on its own.

## Risks / Trade-offs

- [An agent writes the board's files directly and bypasses the rules.]
  Mitigation: the CLI is installed outside the workspace (read-only in the
  Hull toolchain library), the role card forbids direct writes, and `status`
  reports any log entry that the CLI did not write (a missing or malformed
  header).
- [A message from one agent becomes another agent's prompt.] Mitigation: the
  role card states that a delivered message is a task inside the role's
  limits, and that no message can widen them (for example, by asking the
  archiver to push).
- [Rovo Dev stops waiting on a shell call after at most 270 s and never
  reports a background command's exit (Q1 phase B2).] Mitigation:
  `wait --timeout 260` returns before the cap, so an idle Rovo Dev worker
  wakes about fourteen times an hour, at a cost of one short tool result each
  time. A driver mode stays out of scope.
- [An idle Codex worker whose shell tools do not run from code cells wakes
  about twelve times an hour with the default
  `background_terminal_max_timeout`.] Mitigation: each wake-up is one short
  `write_stdin` result, and the README shows how the operator raises the
  setting in the session's Codex configuration. With code cells, as in
  `hull-jade`, one cell waits for the whole `wait` (Q1 phase B2).
- [A model loads a role skill without the operator.] Mitigation:
  `disable-model-invocation` hides the role skills from the model in five
  harnesses, and `agents/openai.yaml` in Codex (Q1 phases B and B2). If a
  harness stopped honoring them, a model could run `bbrelay join`, which
  still grants only a free role.
- [Waits longer than 660 s were not measured.] Mitigation: the first real
  group run, a follow-up in tasks.md, checks the 3600 s timeouts. A profile's
  `--timeout` is one value in the CLI, so changing it takes one release.
- [Rovo Dev is becoming Rovo CLI, which reads user skills from
  `~/.rovo/skills`.] Accepted: a third-party report says it still reads the
  project folder `.rovodev/skills`, and bbrelay writes only project folders.
  The profile changes in the release that supports a renamed folder.
- [A release ships a skill change without its fingerprint.] Mitigation: a
  test fails, and `tools/pack.py` refuses to pack, until
  `tools/fingerprints.py` adds it, so the next release can still recognize
  the copy.
- [A packager pins an asset that no longer matches its tag.] Mitigation:
  assets are never replaced, and the determinism tests keep the archive
  reproducible, so a rebuild from the tag shows any difference.
- [Pi ignores `.agents/skills` until the operator trusts the project.]
  Mitigation: the README's group setup steps say to trust the workspace in
  each Pi session. Q1 phase B saw no trust prompt in `hull-quartz`, and the
  folder was read; the cause was not determined.
- [Writers outside the session kernel are not seen by inotify.] Mitigation:
  the 2 s scan.
- [A worker dies in the middle of a turn.] Mitigation: the deadline wakes the
  coordinator, which revokes the turn and asks the operator.
- [The archiver's archive commit and spec sync come after the verification.]
  Accepted: they are mechanical OpenSpec steps, and the merge check still
  requires the verified commit as an ancestor.
- [Clock skew between the host and the containers affects heartbeat ages.]
  Accepted: ages are only shown to the operator, and deadlines are measured
  by the coordinator's own session clock.
- [An update of bbrelay under a running group refuses its board.] Accepted:
  board data is transient (D15). The refusal names the steps to start a new
  board, and the documentation says to update between units.

## Migration Plan

This is a new tool, so nothing needs migrating.

- **Upgrade:** between units, with no assignment open, install the new
  release, remove `.bbrelay/` and run `bbrelay init`. The sessions join again
  and the coordinator queues the open units again. Boards are not upgraded
  (D15).
- **Roll back:** install the previous release. In the Hull wrappers, register
  the previous `bbrelay-toolchain` recipe again. Then start a new board, as
  for an upgrade.
- **Remove the skills:** run `bbrelay skills remove`.
- **Remove a board:** delete `.bbrelay/` while no session is registered.

## Open Questions

- **Q1. Harness matrix.** Closed on 2026-12-26. The pinned versions are
  Claude Code 2.1.352, Antigravity CLI 1.6.1, Codex CLI 0.179.0, Rovo Dev
  through ACLI 1.3.43-stable, Pi 1.10.0 and OpenCode 2.6.5.
  - Phase A read the sources: see "Harness matrix from the pinned sources".
  - Phases B and B2 ran one session in each wrapper: see "Harness sessions".
  - The results set the profile values and timeouts (D7) and the invocation
    forms. They also added `agents/openai.yaml` to each role skill (D13),
    which changed the specs `bbrelay-skills`, `bbrelay-board` and
    `bbrelay-release` and tasks 4.1, 4.2 and 6.1.
- **Q2. Latency for writers outside the session kernel**, on macOS and on
  WSL. This is measured as follow-up after closure.
