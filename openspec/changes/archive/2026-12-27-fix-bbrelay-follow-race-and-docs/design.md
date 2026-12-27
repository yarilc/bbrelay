# Design

## Context

See proposal.md, "Why". The follow code in `bin/bbrelay` today:

- At the start, `log_command` runs `find_board()`, which calls `check_board()`, then `board_identity()`, which `stat()`s `board.json`. The follow keeps that device and inode.
- Before each scan, `check_follow_board()` runs `stat()` on `board.json` (an `OSError` becomes "the board at <dir> was removed while following"). It then calls `check_board()`, which reads `board.json` again by path in `read_board_description()`; an `OSError` or `ValueError` there becomes "cannot read <board.json>: <error>". Last, it compares the device and inode ("replaced while following").
- `derive_follow()` turns an `OSError` of a scan, such as `os.listdir` of a vanished `log/` or `units/`, into the removal refusal. Inside `derive()`, a log file that vanishes between `listdir` and its read is skipped or listed as foreign, and a unit file that vanishes is dropped from `read_units()`.
- `shutil.rmtree(".bbrelay")` removes entries in the order of the file system's directory listing. Removing the watched `log/` or `units/` makes inotify report the end of that watch, which wakes the follow while `board.json` may still be there. A scan can also start at the end of `SCAN_INTERVAL` (2 s) while the removal runs.
- `FollowEndTest` rewrites `board.json` with `os.replace` (a new inode) for its other-version and other-format tests and expects the version refusal. So the version check must keep running before the identity comparison.
- The skill commands use `find_root()`, which takes `BBRELAY_ROOT`, or else the nearest directory that holds a `.bbrelay/` of any version, or else the current directory, and never read the board. Every other command uses `find_board()`.

## Goals / Non-Goals

**Goals:**

- A follow check looks `board.json` up once: identity and content come from the same open file.
- Every refusal keeps its text, except the two race outcomes that become the removal refusal and the unsearchable-directory case of D2.
- The races are tested deterministically, in the test process, without timing.

**Non-Goals:**

- Making a scan atomic against a removal. Boards have no lock, and a scan that overlaps a removal is resolved by the next scan (D5, D6).
- Changing `find_board()`, `check_board()` for other commands, `Watcher`, `SCAN_INTERVAL`, `wait`, the first "no unit named" refusal of `log --unit`, or any message format.
- A release: `VERSION`, `BOARD_FORMAT`, `RELEASED_FINGERPRINTS` and `share/bbrelay/skills/` stay as they are.

## Decisions

### D1. One descriptor per board check

`board_identity(board)` opens `board.json` once with `open(str(board.board_json), "rb")`, takes `os.fstat(handle.fileno())`, reads the bytes from the same handle, validates them (D3) and returns `(st_dev, st_ino)`. `check_follow_board(board, identity)` calls it and refuses with "replaced while following" when the result differs. After a successful `open`, a removal can no longer fail the check: the descriptor keeps the file readable. The removal then shows up as an `OSError` in the scan (`derive_follow`) or in the next check, both of which give the removal refusal.

Alternatives considered:
- Map `FileNotFoundError` from `read_board_description()` to the removal refusal and keep the `stat()`. Rejected: it keeps two lookups, so a replacement between them validates the new file but compares the old inode.
- Retry the check once after a read error. Rejected: it narrows the window but does not close it.
- `os.open` with `O_NOFOLLOW`. Rejected: it would change the behavior for a `board.json` that is a link, which nothing asks for.

### D2. Error mapping of the open and the read

`FileNotFoundError` and `NotADirectoryError` (`.bbrelay/` or the root replaced by a file) give "the board at <dir> was removed while following". Any other `OSError` of the open or the read gives the existing "cannot read <board.json>: <error>". An unreadable `board.json` and a directory named `board.json` keep the refusal they get today. One case changes: a `.bbrelay/` that cannot be searched made `stat()` fail and read as "removed"; it now reads as "cannot read ...: Permission denied". The board is still there, so the read refusal is the accurate one. Alternative: map every `OSError` to "removed", as `stat()` did. Rejected because it hides a permission problem behind a wrong message.

### D3. Parse once, validate in the same order

- `parse_board_description(board, data)` holds the JSON and object checks of today's `read_board_description()`, on bytes decoded as UTF-8. `UnicodeDecodeError` and `json.JSONDecodeError` are both `ValueError`, so the messages stay "cannot read <board.json>: <error>" and "<board.json> is not a board description".
- `read_board_description()` reads bytes and calls it.
- `check_board(board, data=None)` validates a description it is given, or reads one when it gets none. Its version refusal text does not change, and every other caller keeps calling `check_board(board)`.
- The order stays parse, then format and version, then identity. That keeps the version refusal for a board rewritten by `os.replace`, which the two `FollowEndTest` version tests and the scenario "Board from another version" expect.

Alternative: compare the identity first. Rejected: a rewrite with another version would then read as "replaced", which loses the steps that the version refusal gives the operator.

### D4. The start of a follow uses the same reader

`log_command` keeps calling `board_identity(board)` after `find_board()`. Since D1 makes it validate the file whose identity it returns, a board replaced between `find_board()` and the identity lookup is no longer followed as if it were the first one. The extra read happens once per follow.

### D5. A unit follow misses its unit twice before calling it unknown

bbrelay never deletes a unit file. During a removal, `rmtree` can empty `units/` while `board.json` is still there, and no check of `board.json` can tell a removal in progress from an intact board. So `follow_unit_log` keeps a `missing` flag:
- The first scan that misses the unit sets it and goes on to the next wait.
- A scan that finds the unit clears it.
- A second scan in a row that misses the unit, after its own board check has passed, refuses with the existing "no unit named %r is on the board".

The next scan follows the next wake: inotify reports the end of the `log/` watch, or `SCAN_INTERVAL` passes. By then the removal has finished, and the board check gives the removal refusal. A removal therefore ends the follow within two scans, inside the five-second bound of "End of a follow". A unit file deleted by hand on an intact board still gets the unknown-unit refusal, one scan later. The first refusal for a unit that is not on the board when the follow starts does not change (scenario "Unknown unit").

Alternatives considered:
- Run the board check again before refusing. Rejected: `board.json` may be the last entry that `rmtree` removes, so the race stays.
- Call a missing unit removed. Rejected: wrong for an intact board.
- Keep following silently. Rejected: it hides a broken board forever.

### D6. Other scan races reviewed, no change

- `derive_follow()` already turns a vanished `log/` or `units/` into the removal refusal.
- `read_log_entry()` returns nothing for a message file that vanishes before its `stat()`, and lists one that vanishes before its read as foreign. Neither prints a line, and the next scan ends the follow.
- A board follow scan that overlaps a removal derives a partial state. It prints only messages and units it read, above the last numbers it printed, so it never prints a line that was not on the board. The next scan ends the follow.
- In theory, a partial replay could accept a message that the full replay ignores. That needs out-of-turn messages, which the CLI refuses to publish, on a board that is being removed anyway. Accepted.
- `Watcher`: a watch on a removed directory ends, and `wait()` then sleeps up to `SCAN_INTERVAL`, the existing fallback.

### D7. Deterministic tests

`tests/test_log.py` gains a `FollowCheckTest(BoardTestCase)` class, which builds a board with `init_board()` and `add_unit("add-foo", 1)` and takes `bbrelay.board_identity()`. Its scan is `check_follow_board()` then `derive_follow()`.

- Removal hook: patch `pathlib.Path.stat` and `os.fstat` with wrappers. The first lookup that returns `board.json`'s device and inode removes `.bbrelay/` before it returns. This models `rmtree` landing right after the scan found `board.json`, whichever lookup the code uses: today's `stat()` (red: "cannot read ... [Errno 2]") or D1's `fstat()` (green: the scan's `listdir` gives the removal refusal). Patching the class attribute works on Python 3.9 and 3.10, whose `Path.stat` goes through an accessor that captured `os.stat`. Spike S3 confirms this on Python 3.9.
- `FakeWatcher(*actions)`: each `wait()` runs the next action, so `follow_unit_log()` runs scan by scan.
  - Emptying `units/` and then removing `.bbrelay/` is red today, with "no unit named 'add-foo' is on the board", and green with D5.
  - Emptying `units/` alone, on an intact board, still gives the unknown-unit refusal.
- Guard tests, green before and after the fix:
  - removed `board.json`, removed `.bbrelay/`, and `.bbrelay/` turned into a file all read as removed;
  - a `board.json` replaced by an identical copy reads as replaced;
  - a replacement from another version, and one in another format, give the version refusal;
  - corrupt JSON gives "cannot read", and JSON that is not an object gives "not a board description";
  - an unreadable `board.json` gives "cannot read ... Permission denied", skipped as root.
- `FollowEndTest` gains `test_removed_board_ends_a_unit_follow_with_the_removal_refusal`, the end-to-end check of the new `bbrelay-cycle` scenario.

### D8. Documentation wording

`tests/test_readme.py` checks no exact text in `## Commands`, in the `bbrelay log` section or in the first paragraph of `## Upgrades`. In `## Upgrades` it checks only "Remove `.bbrelay/` at the workspace root and run `bbrelay init` there", which stays. It also checks that every `bbrelay ...` code span names a command in the help, so each such span stays on one line.

`README.md`, the introduction of `## Commands`:

```markdown
Commands other than `init`, `skills status` and `skills remove` find the
board through the `BBRELAY_ROOT` environment variable, which names the
workspace root, or else by walking up from the current directory. Each of
them, and `init` too, refuses a board that another bbrelay version created,
and leaves it unchanged: see "Upgrades" below. The two skill commands
neither read nor change the board: they work on the workspace root of a
board of any bbrelay version, or else on the current directory.
```

`README.md`, the last bullet of the `--follow` list. Task 1.3 writes it without the sentence on unit follows, and task 2.3 adds that sentence:

```markdown
- If the board is removed or replaced, or names another version or format,
  the follow exits with code 2 and prints one `bbrelay:` message on standard
  error, which says that the board was removed or replaced, or gives the
  version refusal. A unit follow whose board is removed ends the same way,
  not with the refusal of an unknown unit. When the reader closes its
  standard output, the follow exits with code 0 and writes nothing on
  standard error.
```

`README.md`, the first paragraph of `## Upgrades`:

```markdown
Board data is transient, and bbrelay does not upgrade boards. `board.json`
records the bbrelay version that created the board, and the commands of
every other version refuse it with exit code 2, except
`bbrelay skills status` and `bbrelay skills remove`, which never read the
board. The work itself lives in the Git repositories, so a new board loses
none of it.
```

`AGENTS.md`, the fingerprint bullet ends after "(design D12).":

```markdown
- After editing a role skill in `share/bbrelay/skills/`, run
  `python3 -I tools/fingerprints.py`: the tests fail while a skill file has
  no fingerprint in the CLI's list. Never remove a fingerprint, since
  `init` and `skills remove` recognize the copies of earlier releases by it
  (design D12).
```

`tools/fingerprints.py` already never removes an entry, so no code depends on the exception. Its mentions in `docs/validation.md` and in archived changes are history and stay.

`CHANGELOG.md`, under `## [Unreleased]`. Task 1.3 writes the first bullet without the clause on unit follows, task 2.3 adds that clause, and task 3.3 adds the second bullet. `AGENTS.md` is contributor guidance and gets no entry.

```markdown
### Fixed

- `bbrelay log --follow` reads `board.json` through one open file on each
  scan, so a board removed during a scan ends the follow with the removal
  refusal instead of `cannot read .../board.json`, and a unit follow whose
  board is being removed no longer refuses the unit as unknown.
- `README.md` no longer says that every command refuses a board from
  another version: `bbrelay skills status` and `bbrelay skills remove`
  never read the board.
```

`docs/validation.md` gets a new `## fix-bbrelay-follow-race-and-docs` section above `## Release v0.2.0`, since newer entries come first.

### D9. Check environment

`TMPDIR` must be a private `0700` directory outside the workspace tree: below the workspace root, `test_no_board` finds the group's own board, as the `add-log-follow` record notes. The tests run the CLI through `sys.executable`, so a `noexec` `/tmp` works. Logs and disposable clones go under the workspace's `.scratch/<topic>/`. The subprocesses run with `-I`, so they write `bin/__pycache__/` (ignored by Git), and the runner removes it after each run.

## Spikes

The spikes ran on scratch clones of `main` at `da0150f`. `base` was the unchanged `bin/bbrelay` with the new tests, and `spike` was D1 to D5 with the same tests.

- **S1. Do the new tests fail today for the reported reasons?** Host Linux `aarch64`, Python 3.11.2, `python3 -B -m unittest tests.test_log.FollowCheckTest -v` on `base`: `Ran 12 tests`, `FAILED (failures=2)`.
  - The removal hook test got `cannot read <board>/board.json: [Errno 2] No such file or directory: ...`, which is the message of the observed flake.
  - The unit follow test got `no unit named 'add-foo' is on the board`.
  - The other 10 tests passed.
- **S2. Does the fix pass on the host?** Same host, on `spike`:
  - `python3 -B -m unittest tests.test_log tests.test_board -v`: `Ran 50 tests`, `OK`.
  - The full `python3 -B -m unittest -v`: `Ran 270 tests in 116.178s`, `OK`, 0 skipped. That is the 258 tests of the v0.2.0 record plus the 12 new in-process tests.
  - With the subprocess test of D7 added, `tests.test_log.FollowEndTest`: `Ran 7 tests`, `OK`.
- **S3. Does Python 3.9 compile the fix, fail on `base` and pass on `spike`?** Rocky Linux 9 image `459155a169a0`, Python 3.9.25, `podman run --rm --network=none --read-only` with the clone bind-mounted read-only:
  - `compile()` of `bin/bbrelay` and `tests/test_log.py`: exit 0.
  - `tests.test_log.FollowCheckTest` on `base`: `Ran 12 tests`, `FAILED (failures=2, skipped=1)`, with the same two failures as S1.
  - `tests.test_log` on `spike`: `Ran 39 tests`, `OK (skipped=1)`.
  - The full suite on `spike`: `Ran 270 tests in 91.918s`, `OK (skipped=29)`. The one skip that the log names is `root reads a file without read permission`, since the image runs as root. The log printed no reasons for the others; their count matches the 28 git-dependent skips of the `add-ci-and-release-workflows` record, since the image has no `git`.
- **S4. Do the subprocess removal tests hold under repetition?** Host Linux `aarch64`, Python 3.11.2. Each run was a single `python3 -B -m unittest tests.test_log.FollowEndTest.<test>` with its own private `TMPDIR`. Each series had 30 plain runs and 30 runs while four busy loops loaded the four CPUs.
  - `test_removed_board_exits_2_with_one_bbrelay_line`: 30/30 and 30/30 on `spike`.
  - `test_removed_board_ends_a_unit_follow_with_the_removal_refusal`: 30/30 and 30/30 on `spike`.
  - `base` also passed all 120 of its runs, so the flake does not reproduce on this host. The subprocess series guard against regressions, and S1 and S3 are the evidence for the races.
- **S5. Do the documentation texts of D8 pass the README tests and the release metadata check?** A third clone with only the edits of D8:
  - `python3 -B -m unittest tests.test_readme`: `Ran 8 tests`, `OK`.
  - `python3 -I -B tools/pack.py --check-tag v0.2.0`: exit 0.
  - `git diff --check`: exit 0.
  - The Markdown link, anchor and table check of `README.md`, `AGENTS.md`, `CHANGELOG.md` and `docs/validation.md`: 0 errors.
  - `grep -n v0.1.0 AGENTS.md`: no match.
  - `tools/fingerprints.py`: "The fingerprint list already holds every role skill file; bin/bbrelay is unchanged."

## Risks / Trade-offs

- [The removal hook patches `Path.stat` and `os.fstat` for the whole test process] → The patch lasts only for one `with` block in one test, fires once, and passes every other call through unchanged.
- [A hand-deleted unit file is refused one scan later than today] → At most `SCAN_INTERVAL` later, on a board that bbrelay never produces.
- [The subprocess removal tests still depend on timing] → They assert only the existing five-second bound. The race itself is covered by the in-process tests, which have no timing.
- [The stress series ran on `aarch64`, and the flake was seen on `x86_64`; `base` passed it here too (S4)] → The in-process tests prove the race and its fix without timing, on any architecture. A repeat on `x86_64` is listed in the workflow follow-up of tasks.md.
