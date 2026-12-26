# Validation record

Each check that a change ran, with its result, or as unavailable with the
reason. Newer entries come first within each change.

## add-bbrelay

### Task 2.2 again: board version check (2026-12-26)

The operator replaced design D15 on 2026-12-26: boards are transient and are
not upgraded. Every command, `init` included, now refuses a board that
another CLI version or another board format created, and names the steps to
start a new board. `tests/test_board.py` covers the scenarios of "Board
version compatibility", and a new board after the old one is removed.

Same environment as the entry below. Results:

| Part | Modules | Result |
| --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme` | 21 tests, OK |
| B | `test_log`, `test_roles` | 20 tests, OK |
| C | `test_status`, `test_wait` | 17 tests, OK, none skipped |
| Python 3.9.25 | the whole suite | 58 tests, OK, none skipped |

The check does not touch `wait` or publication, so the cross-container
latency of task 3.2 was not measured again.

### Groups 2 and 3: board core and blocking wait (2026-12-26)

Environment:
- The session ran in a Linux container with Python 3.11.2. The workspace was
  a virtiofs bind mount.
- A second container came from the session's rootless Podman engine: the
  Rocky Linux 9 image with Python 3.9.25, run with `--network=none` and the
  workspace path bind-mounted at the same path.
- Test temporary directories were on the workspace mount (`TMPDIR` under the
  workspace scratch folder), so the tests ran on the file system that a real
  board uses.

Unit suite, `python3 -m unittest`, run in three parallel parts on the
session's Python 3.11.2:

| Part | Modules | Tasks | Result |
| --- | --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme` | 2.1, 2.2, 2.6, 3.3 | 17 tests, OK (second run) |
| B | `test_log`, `test_roles` | 2.3, 2.4 | 20 tests, OK |
| C | `test_status`, `test_wait` | 2.5, 3.1 | 17 tests, OK, none skipped |

The first run of part A had one error, in a test and not in the CLI. It is
described under "virtiofs and rewritten links" below. The test was fixed and
part A ran again.

Python 3.9: the whole suite ran inside the Rocky Linux 9 container, with the
repository mounted read-only. Result: 54 tests, OK, none skipped, including
the inotify, pseudo-terminal and race tests. The first run had the same test
error as part A.

#### Report from another container (task 3.2)

The coordinator's `bbrelay wait` ran in the session. For each trial, a new
Rocky Linux 9 container loaded the same `bin/bbrelay` and published the
runner's report. The writer recorded the time just before `link()`, and the
latency is the time from then to the exit of `wait`. Both containers share
one kernel clock. One container ran at a time.

| Trials | Wake-up | Latency | Exit code | Report printed |
| --- | --- | --- | --- | --- |
| 1-5 | inotify | 0.025-0.053 s | 0 | yes |
| 6-7 | scan only (`BBRELAY_NO_INOTIFY=1`) | 2.033-2.048 s | 0 | yes |

Result: pass. The scenario asks for one second with inotify, and the scan
fallback stays within its five seconds.

#### virtiofs and rewritten links

On the workspace virtiofs mount, a file published with `link()` cannot be
opened for writing once its temporary name is removed: `open()` for writing
fails with `EBADF`. Reading it works, and so do `unlink()` and
`os.replace()` over it, as the tests of `leave`, `release` and the board
format show. A minimal reproduction:
1. Create `t1` with `O_EXCL`, write and `fsync` it.
2. Call `link("t1", "final")`, then `unlink("t1")`.
3. Opening `final` for writing fails with `EBADF`. While `t1` still exists,
   the same write succeeds.

The CLI never rewrites a file that it published: messages, registrations and
`board.json` are written once, and bbrelay does not upgrade boards (design
D15), so no command rewrites `board.json`. The failing test rewrote
`board.json` in place to simulate a newer board format. It now replaces the
file with `os.replace()`.

### Group 1: repository scaffolding (2026-12-26)

- `git check-attr eol -- bin/bbrelay` reported `lf`.
- `git status` no longer listed `.agents/` or `.claude/`.
- `privacy.py hooks status` reported the hooks as current. The scaffolding
  commit ran the pre-commit hook, as the Git trace showed.
- `privacy.py check --ref` is unavailable until hull-core lists this
  repository's public baseline (design D17).
