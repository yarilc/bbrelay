# Changelog

All notable changes to this project are documented in this file. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the
project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.0] - 2027-01-02

### Added

- Mistral Vibe harness support (`mistral-vibe`), identified by
  `VIBE_SESSION`, reading bbrelay skills from `.vibe/skills/`, invoked as
  `/<skill>`, waiting in the foreground with `--timeout 290` under the bash
  tool's `timeout_seconds` set to 300 (never in a background process),
  requiring the workspace to be trusted, and accepting its required
  OpenSpec skills from `.vibe/skills/` or `.agents/skills/`.
- `bbrelay heartbeat --as <role>:<token> [--note <text>]` refreshes
  `.bbrelay/roles/<role>.alive` during long tasks without a background
  daemon, and optionally writes a validated single-line status note (at
  most 200 characters, no control characters) atomically to
  `.bbrelay/roles/<role>.note`. Omitting `--note` keeps any existing note;
  notes are cleared on `join`, accepted `report`, `revoke`, `leave`,
  `release`, and `unit abandon` closing an open assignment.
- Coordinator liveness detection in `bbrelay wait`: exit code `5` when the
  assigned worker's registration disappears (with `inotify` watching
  `.bbrelay/roles/` as well as `.bbrelay/log/`) or when `--stale <duration>`
  is given and the worker's heartbeat is missing or reaches `<duration>`.
  `wait` stays stateless, prints the worker's last note when stale and the
  coordinator role card, and never revokes automatically.

### Changed

- `bbrelay init`, `bbrelay skills status` and `bbrelay skills remove` cover
  `.vibe/skills/` as a fourth skill folder (48 files in all). After
  updating, run `bbrelay init` to add `.vibe/skills/`.
- `bbrelay status` shows each registration's active status note alongside
  its heartbeat age when present; `EXIT_CODES_HELP` and `README.md` list
  exit code `5` and `bbrelay heartbeat`.
- The four worker skills (`bbrelay-planner`, `bbrelay-runner`,
  `bbrelay-verifier`, `bbrelay-archiver`) and their role cards include
  periodic `bbrelay heartbeat` usage during long tasks; `bbrelay-coordinator`
  and the coordinator role card cover `--stale <duration>` and exit code `5`
  (never revoking automatically). After updating, run `bbrelay init` to
  replace the earlier copies of the five role skills.
- `bbrelay assign` and `bbrelay report` print the session harness's full
  wait instruction (falling back to the bare `wait` command when the stored
  harness id is unknown) followed by the wait exit-code summary, matching
  `join` and the role card.
- The `codex` wait instruction warns that Codex never notifies when a
  background terminal exits, requires starting `bbrelay wait` immediately
  in the same turn and never ending the turn while `bbrelay wait` is still
  running, and requires staying in the code cell or `write_stdin` loop
  until `bbrelay wait` exits.
- The four worker skills (`bbrelay-planner`, `bbrelay-runner`,
  `bbrelay-verifier`, `bbrelay-archiver`) and their role cards instruct
  acting immediately when `wait` delivers an assignment without ending the
  turn to announce work, and starting `bbrelay wait` immediately in the
  same turn after `bbrelay report`. `bbrelay-coordinator` and the
  coordinator role card instruct starting `bbrelay wait` immediately in the
  same turn after `bbrelay assign`. After updating, run `bbrelay init` to
  replace the earlier copies of the five role skills.
- The `--help` summaries of `bbrelay init` and the `bbrelay skills` commands
  say "bbrelay skills" for the six shipped skills. The exit code list of
  `bbrelay --help` and of every command's help names `130`, the code of an
  interrupt with Ctrl-C. The refusal of an invalid unit name says that the
  name is also the name of the unit's OpenSpec change when it has one.

### Fixed

- `README.md` says that `bbrelay skills status` and `bbrelay skills remove`
  work on the directory that `BBRELAY_ROOT` names, or else on the nearest
  `.bbrelay/` found from the current directory upwards, or else on the
  current directory. It lists exit code `130`, says "bbrelay skills" where it
  covers all six skills, and its release steps name the `README.md` version
  references.

## [0.3.0] - 2026-12-28

### Added

- `bbrelay-leave`, a skill that the operator invokes in any registered
  session to make it leave its own role with
  `bbrelay leave --as <role>:<token>`. A session with an open assignment
  leaves anyway and says that the assignment stays open, for the next
  session of the role or for `bbrelay revoke`. A session without its
  registration or token names `bbrelay release <role>` for the operator
  instead. It is not a role. `bbrelay init` installs it with the five role
  skills, 36 files in the three skill folders, and prints how to invoke it
  in each harness. `join` requires it to be current, `bbrelay skills status`
  and `bbrelay skills remove` cover it, and the release archive holds it.
  After updating, run `bbrelay init`.

### Changed

- The runner, verifier and archiver skills, and their role cards, handle
  units without an OpenSpec change. A repository holds the unit's change
  when its working tree has `openspec/changes/<unit>/`, whether or not the
  unit was queued with `--planned`. Without one, the runner carries out the
  assignment brief, the verifier checks the commits against the brief and
  its checks, and the archiver skips `openspec-sync-specs` and
  `openspec-archive-change` and only merges with `git merge --no-ff`. In a
  unit with several repositories, the archiver archives only where the
  change is. `join` still requires every worker's OpenSpec skills. After
  updating, run `bbrelay init` to replace the earlier copies of the three
  skills.
- `bbrelay init`, `bbrelay skills status`, `bbrelay skills remove` and the
  `join` freshness refusal say "bbrelay skills" for the six shipped skills.

### Fixed

- `bbrelay log --follow` reads `board.json` through one open file on each
  scan, so a board removed during a scan ends the follow with the removal
  refusal instead of `cannot read .../board.json`, and a unit follow whose
  board is being removed no longer refuses the unit as unknown.
- `README.md` no longer says that every command refuses a board from
  another version: `bbrelay skills status` and `bbrelay skills remove`
  never read the board.

## [0.2.0] - 2026-12-26

### Added

- `bbrelay log` without `--unit` prints the board log: the board header, a
  line for each unit in queue order and every message in order with its unit
  or `-`, including `leave` and `release`.
- `bbrelay log --follow` (`-f`) follows a unit's history until the unit is
  archived or abandoned, or at once when it already is, and follows the
  board's new messages and newly queued units until `Ctrl-C`. Lines are
  flushed as printed, within one second with inotify and five seconds
  otherwise; a removed or replaced board or another version or format is
  refused with exit code 2, a closed output ends with code 0, and `Ctrl-C`
  exits with code 130.
- `.github/scripts/privacy.py`, bbrelay's own offline publication privacy
  check and local Git hook installer (`hooks install`, `status`, `remove`),
  with a `files` subcommand for text files and tar archive members.
- `tools/pack.py --check-tag TAG` and `--extract-notes VERSION`, which check
  release metadata and print release notes without building or writing.
- `.github/workflows/ci.yml` with `checks`, the Python 3.9 and 3.12 test
  matrix and the aggregate `verify` job, and `.github/workflows/release.yml`
  for pushed tags, with a double packaging dry run, provenance attestation
  and `gh release create --verify-tag`.
- The release verification guidance in `README.md`, using
  `gh attestation verify` or the checksum alone.

## [0.1.0] - 2026-12-26

### Added

- Repository scaffolding: contributor guidelines, line ending rules and the
  version file.
- `bin/bbrelay`, a single-file CLI with the board core: `init`, board
  discovery through `BBRELAY_ROOT` or the upward search, the board version
  check (boards are transient and are never upgraded), message publication
  with `link()`, `join` with session tokens and heartbeats, `leave`, the
  operator's `release`, the single turn token and `status`.
- `bbrelay wait`, which blocks on inotify with a 2-second scan fallback and
  exits with `0` for a turn, `3` on an idle timeout and `4` on an expired
  deadline.
- The README with the overview, the board layout, the commands and the exit
  codes.
- Harness profiles for Claude Code, Codex CLI, OpenCode, Pi, Antigravity CLI
  and Rovo Dev CLI. `join` identifies the session's harness and prints its
  wait instruction, and the README lists each harness's skill folder, skill
  invocation, wait strategy, `--timeout` and extra setup.
- Units and the enforced cycle: `unit add`, `assign` with `--deadline`,
  `report`, which names its assignment with `--assignment`, `revoke`,
  `log --unit`, and the operator's `unit resume` and `unit abandon`. The
  CLI derives each unit's frontier from the log,
  escalates a unit at its fifth failed verification, and checks the Git
  state of the unit's repositories at each handover.
- The five role skills, with `agents/openai.yaml` for Codex. `init`
  installs them as copies in `.agents/skills/`, `.claude/skills/` and
  `.rovodev/skills/`, recognizing its own copies by released fingerprints.
  `join` refuses outdated skills and missing OpenSpec skills, every `wait`
  delivery ends with the role card, and `skills status` and `skills remove`
  manage the copies.
- `tools/pack.py`, which builds the reproducible release archive
  `bbrelay-<version>.tar` and its `SHA256SUMS`, and the README sections on
  installation, removal and releasing.
- A simulation of a full group of five sessions as separate processes.
