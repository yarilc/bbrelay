# Proposal

## Why

Real multi-harness group runs (especially Codex CLI as runner) surfaced two failure modes in the wait loop. First, after a long worker turn or context compaction, `bbrelay report` and `bbrelay assign` print only the bare `bbrelay wait` command without the harness's wait instruction or exit-code summary, so Codex launches `exec_command`, sees a background session ID, and ends its turn — stopping monitoring permanently because Codex never notifies when a background terminal exits. Second, a worker occasionally receives an assignment from `bbrelay wait`, announces that it will start working, and ends its turn without doing anything.

## What Changes

- `command_report` and `command_assign` in `bin/bbrelay` print the session harness's full `wait_instruction(harness, role, token)` (falling back to `Run \`bbrelay wait ...\`.` when the stored harness id is unknown) followed by `WAIT_RESULTS`, matching `join` and `role_card`.
- `HARNESSES["codex"]["wait"]` explicitly states that Codex never notifies when a background terminal exits, that the session must start `bbrelay wait` immediately in the same turn and NEVER end its turn while `bbrelay wait` is still running, and that it must stay in the code cell or `write_stdin` loop until `bbrelay wait` exits.
- The four worker skills (`bbrelay-planner`, `bbrelay-runner`, `bbrelay-verifier`, `bbrelay-archiver`) and worker role cards explicitly instruct workers:
  - act immediately when `wait` delivers an assignment, without ending the turn to announce that they are starting work;
  - after `bbrelay report`, start `bbrelay wait` immediately in the same turn, following their harness's wait instruction.
- `bbrelay-coordinator` and the coordinator role card are aligned for consistency: after `bbrelay assign`, start `bbrelay wait` immediately in the same turn, following the harness's wait instruction.
- `RELEASED_FINGERPRINTS` in `bin/bbrelay` gains the fingerprints of the five updated role skill files via `python3 -I tools/fingerprints.py`, preserving every earlier fingerprint.
- Unchanged: `VERSION` stays `0.3.0`, `BOARD_FORMAT` stays `1`, `bbrelay` stays compatible with Python 3.9+ using the standard library only, `bbrelay-leave` and all `agents/openai.yaml` files do not change, and no release is performed in this change.
- Unit tests (`tests/test_harness.py`, `tests/test_cycle.py`, `tests/test_roles.py`, `tests/test_skills.py`, `tests/test_wait.py`, `tests/test_readme.py`, `tests/test_fingerprints.py`), `README.md`, `CHANGELOG.md` (`## [Unreleased]`), and `docs/validation.md` follow.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-board`: "Wait instruction per harness" covers `join`, `assign` and `report` with unknown-harness fallback and the wait exit-code summary; a new requirement "Codex wait loop warning" defines the strengthened Codex wait instruction.
- `bbrelay-skills`: "Worker loop", "Coordinator loop" and "Role card with every delivery" require acting immediately on a delivered assignment without ending the turn to announce work, and starting `bbrelay wait` immediately in the same turn after `bbrelay report` or `bbrelay assign` following the harness's wait instruction.

## Impact

- Code: `bin/bbrelay` (`HARNESSES["codex"]["wait"]`, `wait_instruction()`, `role_card()`, `command_assign()`, `command_report()`, and the generated `RELEASED_FINGERPRINTS` block). No change to `VERSION`, `BOARD_FORMAT`, board layout, message format, cycle transitions, Git handover checks, or `OPENSPEC_SKILLS`.
- Skills: `share/bbrelay/skills/bbrelay-{coordinator,planner,runner,verifier,archiver}/SKILL.md`. `bbrelay-leave/SKILL.md` and every `agents/openai.yaml` stay unchanged.
- Tests: `tests/test_harness.py`, `tests/test_cycle.py`, `tests/test_roles.py`, `tests/test_skills.py`, `tests/test_wait.py`, `tests/test_readme.py`, `tests/test_fingerprints.py`.
- Docs: `README.md`, `CHANGELOG.md`, `docs/validation.md`.
- Operators: after updating to a release that ships this change, `bbrelay init` replaces the earlier copies of the five role skills because their earlier fingerprints stay in `RELEASED_FINGERPRINTS`, and `join` refuses a session until `init` has run.
- No new dependency (Python 3.9+, standard library only), and no release in this change.
