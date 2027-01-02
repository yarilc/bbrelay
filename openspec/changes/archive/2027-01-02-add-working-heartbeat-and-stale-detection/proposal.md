# Proposal

## Why

Today `bbrelay` refreshes a session's heartbeat only on `join`, session commands (`--as`), and every 30 seconds while blocked in `bbrelay wait`. During a long task (15 to 160 minutes), a worker's heartbeat ages indefinitely so an actively working session looks identical to a stalled or dead one, while the coordinator blocked in `bbrelay wait` is never woken if the assigned worker leaves, is released, or goes silent before a global `--deadline`.

## What Changes

- Add `bbrelay heartbeat --as <role>:<token> [--note <text>]` to refresh `.bbrelay/roles/<role>.alive` during active work without introducing any background daemon. An optional single-line status note (non-empty after trimming, no control characters, at most 200 characters) is stored atomically in `.bbrelay/roles/<role>.note`; omitting `--note` refreshes `.alive` while preserving any existing note. Notes are cleared on `join`, accepted `report`, `revoke`, `leave`, `release`, and `unit abandon` (when closing an open assignment).
- Update `bbrelay status` to display each registration's active status note alongside its heartbeat age when present, keeping output clean when no note exists.
- Add coordinator liveness detection to `bbrelay wait` with `EXIT_STALE = 5` and optional coordinator-only `--stale <duration>` (reusing `parse_duration`; refused with exit code 2 if passed by a worker or with an invalid duration):
  - While an assignment is open, if the assigned worker's registration is absent (for example after `leave` or `release`), coordinator `wait` exits immediately with code `5`, naming the worker, assignment, unit, `bbrelay status`, and `bbrelay revoke`, followed by the coordinator role card.
  - When `--stale <duration>` is given and the assigned worker's heartbeat is missing or at least `<duration>` old, coordinator `wait` exits with code `5`, naming the worker, assignment, unit, heartbeat age, last note (if any), `bbrelay status`, and `bbrelay revoke`, followed by the coordinator role card.
  - `wait` stays stateless (never revoking automatically) and watches `.bbrelay/roles/` as well as `.bbrelay/log/` so registration removals wake the coordinator promptly.
- Update the four worker skills (`bbrelay-{planner,runner,verifier,archiver}/SKILL.md`) and worker `role_card()` to include `bbrelay heartbeat --as <role>:<token> [--note <text>]` and instruct periodic use during long tasks; update `bbrelay-coordinator/SKILL.md` and coordinator `role_card()` for exit code `5` and `--stale <duration>`, keeping every skill strictly under 60 lines.
- Update `EXIT_CODES_HELP`, `RELEASED_FINGERPRINTS` via `python3 -I -B tools/fingerprints.py` (preserving every earlier fingerprint), `README.md`, `CHANGELOG.md` (`## [Unreleased]`), unit tests, and `docs/validation.md`.
- Unchanged: `VERSION` stays `0.3.0`, `BOARD_FORMAT` stays `1`, Python 3.9+ standard-library-only compatibility holds, `bbrelay-leave` and all `agents/openai.yaml` files stay unchanged, and no release is performed in this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-board`: "Heartbeat", "Blocking wait", "Wait exit codes", and "Board status" cover `bbrelay heartbeat [--note <text>]`, active notes in `status`, and coordinator exit code `5`; new requirements "Heartbeat status note lifecycle" and "Coordinator liveness detection" define `.note` validation/cleanup and unregistered/stale detection with `--stale <duration>`.
- `bbrelay-skills`: "Worker loop", "Coordinator loop", and "Role card with every delivery" cover periodic worker `bbrelay heartbeat` usage and coordinator handling of `--stale <duration>` and exit code `5`.

## Impact

- Code: `bin/bbrelay` (`EXIT_STALE`, `EXIT_CODES_HELP`, `NOTE_MAX_LENGTH`, `Board.note_path`, note/heartbeat helpers, `command_heartbeat`, `command_status`, `command_report`, `command_revoke`, `command_join`, `remove_registration`, `operator_unit_event`, `Watcher`, `turn_for`, `print_turn`, `command_wait`, `parse_duration`, `role_card`, `build_parser`, and generated `RELEASED_FINGERPRINTS`).
- Skills: `share/bbrelay/skills/bbrelay-{coordinator,planner,runner,verifier,archiver}/SKILL.md` (`bbrelay-leave/SKILL.md` and all `agents/openai.yaml` files unchanged).
- Tests: `tests/test_cli.py`, `tests/test_roles.py`, `tests/test_status.py`, `tests/test_wait.py`, `tests/test_skills.py`, `tests/test_readme.py`, `tests/test_fingerprints.py`.
- Docs: `README.md`, `CHANGELOG.md`, `docs/validation.md`.
- Compatibility: `VERSION` (`0.3.0`) and `BOARD_FORMAT` (`1`) stay unchanged; `.bbrelay/roles/<role>.note` is an optional sibling file next to `<role>.json` and `<role>.alive`. After updating to a release that ships this change, operators run `bbrelay init` to refresh the five updated role skills.
- No new dependency, no background daemon, and no release in this change.
