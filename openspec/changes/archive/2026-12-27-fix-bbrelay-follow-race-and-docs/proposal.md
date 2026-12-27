# Proposal

## Why

`bbrelay log --follow` looks up `board.json` with `stat()` and then reads it again by path. When `.bbrelay/` is removed between the two lookups, the follow ends with `cannot read .../board.json: [Errno 2] ...` instead of the removal refusal, and `FollowEndTest.test_removed_board_exits_2_with_one_bbrelay_line` fails at random. A unit follow whose scan lands after the removal emptied `units/` reports the unit as unknown. `README.md` and `AGENTS.md` also contradict the specs and the release history.

## What Changes

- Each follow scan reads `board.json` through one open file: the device and inode it compares and the bytes that the version check reads come from the same descriptor. A scan that finds `board.json` or `.bbrelay/` gone ends the follow with "the board at <dir> was removed while following". Replaced, unreadable, corrupt, other-version and other-format boards keep their current refusals.
- A unit follow that misses its unit refuses it as unknown only when the next scan of the same board misses it too, so a removal in progress ends with the removal refusal.
- Deterministic regression tests in `tests/test_log.py` cover both races and pin the refusals that must not change. A subprocess test covers a unit follow whose board is removed.
- `README.md`: the introduction to "Commands" and the "Upgrades" section stop saying that every command refuses a board from another version, since `skills status` and `skills remove` neither read nor change the board. The end of a follow says which refusal it prints.
- `AGENTS.md`: the pre-v0.1.0 exception to "never remove a fingerprint" goes, since v0.1.0 and v0.2.0 are published.
- `CHANGELOG.md` gets a `### Fixed` section under `## [Unreleased]`, and `docs/validation.md` gets a record. `VERSION`, `BOARD_FORMAT`, `RELEASED_FINGERPRINTS` and the role skills in `share/bbrelay/skills/` do not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-board`: "End of a follow" states that the refusal says whether the board was removed or replaced, or gives the board version refusal, also when the change overlaps a scan.
- `bbrelay-cycle`: "Following a unit's history" states that a board removed during a unit follow ends it with the removal refusal, never with the unknown-unit refusal.

## Impact

- Code: `bin/bbrelay`. A new `parse_board_description` is shared by `read_board_description`, `check_board`, `board_identity` and `check_follow_board`. `follow_unit_log` changes too. Every other command keeps its board checks and messages.
- Tests: `tests/test_log.py`.
- Docs: `README.md`, `AGENTS.md`, `CHANGELOG.md`, `docs/validation.md`.
- No new dependency (Python 3.9 or later, standard library only), no board or message format change, no release.
