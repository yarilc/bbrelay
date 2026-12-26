# Proposal

## Why

An operator who runs several agent harnesses on one workspace, often each in
its own sandboxed container, has no shared channel to coordinate them except
the workspace files. Those sessions may run with restricted networking, so a
daemon, a socket or a database is not an option. Hand-written coordination
files work for a test, but they lose history, cannot enforce turns or the
order of the work, and make every agent invent how to wait, which wastes model
tokens.

bbrelay is a dependency-free CLI that implements a turn-based blackboard on
the workspace file system, and the skills that bind each harness session to
one role of a fixed group. A group is one coordinator and four workers
(planner, runner, verifier, archiver). They take one unit of work at a time
through an ordered cycle that the CLI enforces.

bbrelay is an independent project: it needs only Python and Git, and it does
not depend on any sandbox. Its first deployment is the Hull wrappers, through
the separate kit `bbrelay-toolchain`, which pins each release.

## What Changes

- A single-file Python CLI, `bbrelay`, standard library only:
  - `init` creates the board `.bbrelay/` at the workspace root and installs the
    role skills;
  - `join`, `leave` and `release` register sessions in roles: exactly one
    coordinator and one worker per role;
  - `unit`, `assign`, `report`, `revoke` and `wait` move one unit of work at a
    time through the cycle;
  - `status` and `log` show the queue, the current turn and the history.
- A board with a single turn token and a linear log of immutable messages. Each
  message is published atomically, so the order is total and the history is
  complete. Correctness relies only on `link()`, `rename()` and `O_EXCL`, which
  the spikes confirmed on a macOS `virtiofs` workspace shared by containers.
- A blocking `wait` that watches the board with inotify through `ctypes`, with a
  polling fallback. It wakes the model only when there is work, a report or an
  expired deadline. Each delivery carries the role contract again, so the
  contract survives context compaction.
- An enforced cycle for each unit of work: planner, runner, verifier, archiver.
  Every report returns the turn to the coordinator, which decides the next
  step. It may always go back, but the CLI refuses a step whose predecessor
  has not passed its check. After a verifier `fail` the coordinator sends the
  unit to the planner or straight to the runner. After five failed
  verifications the unit stops for the operator. Assignments can carry a
  deadline.
- Git checks at each handover: the planner commits nothing, and the runner
  leaves its branch committed and clean. The verifier's `pass` holds only for
  the commits it verified, and the archiver merges with `--no-ff` without
  pushing.
- Five role skills (`bbrelay-coordinator`, `bbrelay-planner`,
  `bbrelay-verifier`, `bbrelay-runner`, `bbrelay-archiver`), following
  OpenSpec's strategy for skills:
  - `init` installs them as copies into `.agents/skills/`, which five of the
    six supported harnesses read, and into `.claude/skills/` and
    `.rovodev/skills/`;
  - `join` refuses copies whose content differs from the CLI's own;
  - `init` recognizes its own copies by the fingerprints of every released
    skill, with no manifest in the workspace;
  - the skills pre-approve the `bbrelay` command and load only when the
    operator invokes them, through `disable-model-invocation` and, for
    Codex, its own `agents/openai.yaml`.
- Releases as one deterministic archive, `bbrelay-<version>.tar`, published
  with `SHA256SUMS` on a `v<version>` tag. Anyone can rebuild it from the tag
  with `tools/pack.py` and get the same SHA-256, so a packager such as
  `bbrelay-toolchain` can pin it.

## Capabilities

### New Capabilities

- `bbrelay-board`: the workspace board, which is transient and never
  upgraded, role registration and release, session tokens and heartbeats, the
  single turn token, the immutable message log, the blocking wait and its
  per-harness instructions.
- `bbrelay-cycle`: units of work and their queue, the enforced transitions
  between roles, report outcomes, the round limit, deadlines, revocation and
  the Git state checked at each handover.
- `bbrelay-skills`: the five role skills, the role contracts they carry,
  their front matter, their installation as copies, the released fingerprints
  that identify them, freshness by content, and the invocation hints per
  harness.
- `bbrelay-release`: the release archive, its layout and determinism, the
  version checks before packing, the release assets, how the CLI finds its
  skills, and the user documentation.

### Modified Capabilities

None. The repository has no specs yet.

## Impact

- New repository content: `bin/bbrelay`, the role skills under
  `share/bbrelay/skills/`, `tools/pack.py`, `tools/fingerprints.py`, `tests/`,
  `docs/validation.md`, `README.md`, `VERSION`, `CHANGELOG.md`, `AGENTS.md`
  and `CLAUDE.md`.
- Runtime requirements: Python 3.9 or later, and `git` for the handover
  checks. On Linux `wait` uses inotify; elsewhere it scans the board.
- Workspace: `bbrelay init` writes `.bbrelay/` at the workspace root, and
  copies the role skills into `.agents/skills/`, `.claude/skills/` and
  `.rovodev/skills/` there, next to the OpenSpec skills. Both are operator
  data that is not versioned.
- Out of scope:
  - more than one worker per role, or more than one unit of work in progress
    per group (more parallelism means another group on another workspace);
  - harnesses other than the six supported ones (Claude Code, Codex CLI,
    OpenCode, Pi, Antigravity CLI and Rovo Dev);
  - starting harness sessions: the operator starts every session;
  - a driver mode that runs a harness headless for each turn;
  - packaging for a particular sandbox: `bbrelay-toolchain` packages each
    release for the Hull wrappers in its own change;
  - continuous integration: the maintainer runs the suite and records it in
    `docs/validation.md`.
