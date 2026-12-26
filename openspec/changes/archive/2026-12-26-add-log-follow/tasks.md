# Tasks

## 1. Watcher on several directories

- [x] 1.1 Change `Watcher` in `bin/bbrelay` to take several directories on one inotify descriptor, falling back to sleep when any watch fails, with `command_wait` still calling `Watcher(board.log)`; verify with new tests in `tests/test_log.py` that a watcher on `log/` and `units/` is active on Linux (skipped elsewhere, with the reason) and wakes for a file created in either, and that `python3 -m unittest tests.test_wait` passes

## 2. Board log

- [x] 2.1 Make `--unit` optional on `bbrelay log` and print the board log without it (board line, unit lines in queue order or `Units: none`, then every message with its unit or `-`), sharing one line helper with the per-unit history; verify with new tests in `tests/test_log.py` for two units, a report without a `unit` header, `leave` and `release`, and that `python3 -m unittest tests.test_cycle` passes unchanged
- [x] 2.2 Document the board log in the `bbrelay log` section of `README.md` and add it under `## [Unreleased]` in `CHANGELOG.md`, without touching `VERSION`; verify that `python3 -m unittest tests.test_readme` passes

## 3. Following a unit

- [x] 3.1 Add `-f` / `--follow`: with `--unit`, print the history, then each new line of the unit flushed as printed, and return 0 once the unit is archived or abandoned, at once when it already is; verify with new tests in `tests/test_log.py` for an archive, an abandon during the follow, an already archived and an already abandoned unit, messages of other units and `leave` being skipped, and an unknown unit exiting 2
- [x] 3.2 Add latency tests for the unit follow, reading its piped output before it exits: within one second with inotify (skipped off Linux, with the reason) and within five seconds with `BBRELAY_NO_INOTIFY=1`; verify that they pass with `python3 -m unittest tests.test_log`
- [x] 3.3 Document the unit follow and its exit in `README.md` and `CHANGELOG.md`; verify that `python3 -m unittest tests.test_readme` passes

## 4. Following the board

- [x] 4.1 Without `--unit`, make `--follow` watch `log/` and `units/` and print each new message and each newly queued unit in the board log format, flushed, until interrupted; verify with a new test in `tests/test_log.py` that streams a `unit add`, assignments and reports on two units, a `leave` and a `release`, with inotify and with `BBRELAY_NO_INOTIFY=1`
- [x] 4.2 Document the board follow in `README.md` and `CHANGELOG.md`; verify that `python3 -m unittest tests.test_readme` passes

## 5. Ending a follow

- [x] 5.1 Make the follow refuse with exit 2 and one `bbrelay:` line when `.bbrelay/` is removed, when `board.json` is replaced, or when it names another version or format; verify with new tests in `tests/test_log.py` that each case exits 2 within five seconds with no `Traceback` on standard error
- [x] 5.2 Handle `BrokenPipeError` in `command_log` by pointing `sys.stdout` at `os.devnull` and returning 0, and keep `Ctrl-C` exiting 130; verify with new tests that closing the reader's pipe exits 0 with empty standard error, and that `SIGINT` exits 130 with no `Traceback`
- [x] 5.3 Document how a follow ends (exit codes 0, 2 and 130) in `README.md` and `CHANGELOG.md`; verify that `python3 -m unittest tests.test_readme` passes

## 6. Integration

- [x] 6.1 Run `python3 -m unittest` from the repository root, `openspec validate add-log-follow --strict` and a manual `bbrelay log --follow` on a temporary board, and record each check with its result under a new `## add-log-follow` section of `docs/validation.md`; verify that the suite passes and validation reports 0 errors and 0 warnings
