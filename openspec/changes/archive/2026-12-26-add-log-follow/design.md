# Design

## Context

See proposal.md for the motivation. Today `command_log` requires `--unit`, derives the board state once with `derive()`, prints a `Unit <name>: ...` header line and one line per message of `unit.history`, and returns. `Watcher` watches one directory through inotify on one file descriptor, and `command_wait` combines it with a scan every `SCAN_INTERVAL` (2 s) for writers inotify does not see. `derive()` already attributes a report to the unit of the assignment it answers, even when the report has no `unit` header. `main()` turns `Refusal` into exit 2 and `KeyboardInterrupt` into 130, and maps `BrokenPipeError` to 1.

## Goals / Non-Goals

**Goals:**
- One loop serves both follow modes, reusing `derive()`, `Watcher` and the scan fallback of `wait`.
- `bbrelay log --unit NAME` without `--follow` prints exactly what it prints today, so `tests/test_cycle.py` passes unchanged.

**Non-Goals:**
- Printing message bodies (`--body`, `--full`) or any other output format.
- Listing foreign log entries or out-of-turn reasons beyond today's `(ignored: ...)` note; `bbrelay status` keeps listing foreign files.
- Changing `wait`, the message format, `BOARD_FORMAT`, `VERSION` or the role skills.

## Decisions

### Line format

- The per-unit line stays `NNNNNN  <time>  <sender>  <kind>  <detail>`, built by one helper that the board log shares.
- A board log line inserts the unit after the kind: `NNNNNN  <time>  <sender>  <kind>  <unit>  <detail>`, with `-` when the message has no unit (`leave`, `release`). The unit comes from `derive()`: a message belongs to the unit whose `history` holds it, so a report without a `unit` header still names the unit of its assignment. Alternative: the `unit` header alone, rejected because reports may lack it.
- Details: `assign`, `report` and `revoke` keep today's text; `release` gives `the <role> role`; `leave`, `resume` and `abandon` give none. The `(ignored: ...)` note stays.
- The board log opens with `Board: <path> (format N)`, as `status` does, then one `Unit <name>: ...` line per unit in queue order, the same line `log --unit` prints, or `Units: none`. A unit queued during a follow prints that line too.

### Follow loop

- After the first print, the loop remembers the highest message number it printed and, for the board log, the highest unit number. On each wake it calls `derive()` again and prints, in number order, the messages above that number that belong to its view (the unit's `history`, or every message), then the new units. `derive()` replays the whole log as `wait` does; `read_log_entry` caches parsed messages, so a replay stays cheap. Alternative: tail only new files, rejected because unit attribution needs the replay.
- A per-unit follow checks the unit's status after each print and returns 0 when it is `archived` or `abandoned`; when it already is at the start, it returns after the first print.
- Every line in follow mode is printed with `flush=True`.

### Watching several directories

- `Watcher(*directories)` adds one inotify watch per directory on the same descriptor; when any watch fails, it closes the descriptor and falls back to sleeping, as today. `Watcher(board.log)` keeps working, so `command_wait` does not change.
- The per-unit follow watches `log/`, the only place a unit's status changes. The board follow watches `log/` and `units/`. Both wait at most `SCAN_INTERVAL` between scans, for writers inotify does not see and for `BBRELAY_NO_INOTIFY=1`.
- Removing `.bbrelay/` deletes the watched directories, and inotify then reports the removal of each watch, which wakes the loop at once.

### Ending a follow

- At the start the loop records the device and inode of `board.json`. Before each scan it re-reads it: a missing file or directory raises `Refusal` naming the board as removed; another device or inode raises `Refusal` naming it as replaced; `check_board()` raises its own version refusal. An `OSError` from a scan of a vanished directory is turned into the same removal refusal. `main()` already prints a `Refusal` as one line and exits 2.
- `Ctrl-C` reaches `main()` as `KeyboardInterrupt`, which already exits 130 without a traceback; the loop closes the watcher in a `finally`.
- `BrokenPipeError` is handled inside `command_log`: it points `sys.stdout` at `os.devnull`, so the interpreter's final flush cannot print `Exception ignored ... BrokenPipeError`, and returns 0. A reader that closed the pipe has what it wanted, as with `bbrelay log --follow | head -n 5`. Alternative: exit 1 through `main()`, rejected because 1 means an internal error. Other commands keep today's `BrokenPipeError` handling.

### Command line

- `--unit` becomes optional; `-f` / `--follow` is a `store_true` flag. The help of `log` says it prints a unit's history or the whole board's, and that `--follow` ends with the unit's archive or abandon, or with `Ctrl-C`.

### Tests

- `tests/test_log.py` gains the tests of this change next to its publication tests. Follow tests run `bin/bbrelay log --follow` as a subprocess with a temporary board, read its standard output line by line with a time limit, and publish messages from the test process or another process. Each latency test runs with inotify (skipped off Linux, with the reason) and with `BBRELAY_NO_INOTIFY=1`.
- Operator events that need a terminal (`release`, `unit abandon`) are published directly with `publish()` and `message_fields()`, as the existing tests do.
- `Ctrl-C` is simulated by sending `SIGINT` to the subprocess.

## Risks / Trade-offs

- [A replay on every wake costs O(log length)] → The same cost `wait` pays today, with parsed messages cached; boards are transient and short.
- [Writers inotify does not see delay a line by up to `SCAN_INTERVAL`] → Covered by the five-second bound in the spec and its `BBRELAY_NO_INOTIFY=1` test.
- [A board removed and recreated by the same version between two scans] → The `board.json` inode check reports it as replaced instead of printing the new board's messages as if they continued the old log.
- [Timing-based follow tests can be flaky on a loaded machine] → Assert upper bounds generous enough for CI (one second with inotify, five without), as `tests/test_wait.py` does.
