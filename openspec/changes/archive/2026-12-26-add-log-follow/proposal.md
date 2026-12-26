# Proposal

## Why

`bbrelay log` prints one unit's history once, and only when `--unit` names it. The operator watching a group has no way to see the whole board, or to follow a unit or the board live without running `log` or `status` again and again.

## What Changes

- `bbrelay log` without `--unit` prints the board log: a board header, the units on the board, then every message in order, `leave` and `release` included, each line naming the message's unit when it has one.
- New `-f` / `--follow` option on `bbrelay log`, in the same compact one-line format, with no option to print message bodies:
  - with `--unit NAME`, it streams the unit's new messages and exits with `0` once the unit is archived or abandoned, at once when it already is;
  - without `--unit`, it streams new messages and newly queued units until `Ctrl-C`, which exits with `130`.
- While following, every line is flushed as it is printed; a board that is removed, replaced or from another version or format ends the command with a refusal (exit `2`) and no traceback; a closed output and `Ctrl-C` end it quietly.
- `bbrelay log --unit NAME` without `--follow` keeps its current output.
- The README, the changelog's `[Unreleased]` section and `docs/validation.md` describe the change. `VERSION`, `BOARD_FORMAT` and the role skills do not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-cycle`: adds following a unit's history until the unit is closed.
- `bbrelay-board`: adds the board log, following it, and how a follow ends.

## Impact

- Code: `bin/bbrelay` (`command_log`, `Watcher`, `build_parser`); `command_wait` keeps its behavior.
- Tests: `tests/test_log.py`; `tests/test_cycle.py` keeps its `log --unit` checks unchanged.
- Docs: `README.md`, `CHANGELOG.md`, `docs/validation.md`.
- No new dependency, no board format change.
