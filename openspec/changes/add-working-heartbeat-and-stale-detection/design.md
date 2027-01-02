# Design

## Context

See `proposal.md`, "Why". Current state in `bin/bbrelay`, `share/bbrelay/skills/`, and `tests/`:

- `Board` stores per-role state under `.bbrelay/roles/`: `<role>.json` (registration) and `<role>.alive` (heartbeat mtime touched by `touch_heartbeat()`).
- `heartbeat_age(board, role)` returns `max(0.0, now() - mtime)` or `None` when `.alive` is missing. `touch_heartbeat()` runs only on `join`, inside `session()`, and every `HEARTBEAT_INTERVAL` (30 s) inside `command_wait()`.
- `command_status()` prints each registered role as `  %-12s %-16s token %s...  heartbeat %s ago`. Existing tests (`tests/test_status.py`, `tests/test_roles.py`) match `r"<role>\s+<harness>\s+token \w+\.\.\.\s+heartbeat \d+ s ago"`.
- `Watcher` watches `board.log` in `command_wait()` with mask `IN_CLOSE_WRITE | IN_MOVED_TO | IN_CREATE` (missing `IN_DELETE`), and does not watch `board.roles`.
- `turn_for(state, role, moment)` returns `("turn", ...)` or `("deadline", ...)` (exit `4`) or `None`. `EXIT_CODES_HELP` lists codes `0`, `1`, `2`, `3`, `4`, `130`. `tests/test_readme.py` checks that `README.md` documents every command in `bbrelay --help`, every `--option` in each command's help, and the exact sorted list of exit codes.
- `parse_duration(value)` parses `<N>d<N>h<N>m<N>s` durations, currently hard-coding `"--deadline"` in its error messages.
- Current skill line counts (`tests/test_skills.py` enforces `< 60` via `test_skills_stay_short`, and forbids `bbrelay.VERSION` and `version|generated` case-insensitively): `bbrelay-planner` 52, `bbrelay-runner` 55, `bbrelay-verifier` 56, `bbrelay-archiver` 56, `bbrelay-coordinator` 59, `bbrelay-leave` 46.

## Goals / Non-Goals

**Goals:**

- Let an actively working session refresh its heartbeat and publish an optional short single-line status note via `bbrelay heartbeat --as <role>:<token> [--note <text>]`, without any background daemon.
- Keep `.note` lifecycle strict and atomic: validated before mutating state, preserved when `heartbeat` is called without `--note`, and cleaned up whenever a turn closes or registration ends.
- Surface active notes cleanly in `bbrelay status` and in coordinator stale alerts.
- Wake the coordinator's `bbrelay wait` with `EXIT_STALE = 5` (never auto-revoking, always stateless, ending with the coordinator role card) whenever the assigned worker's registration disappears or (with `--stale <duration>`) its heartbeat is missing or reaches `<duration>`.
- Update all five role skills and `role_card()` while keeping every skill strictly under 60 lines and preserving every earlier fingerprint in `RELEASED_FINGERPRINTS`.

**Non-Goals:**

- Introducing a background heartbeat process, daemon, or lock file.
- Changing `VERSION` (`0.3.0`), `BOARD_FORMAT` (`1`), message header/log formats, cycle transitions, Git handover checks, `bbrelay-leave/SKILL.md`, or any `agents/openai.yaml`.
- Auto-revoking open assignments on exit code `5`.
- Cutting a release, tagging, pushing, or touching the workspace's own `.bbrelay/` or installed skill copies.

## Decisions

### D1. `bbrelay heartbeat` and `.bbrelay/roles/<role>.note`

Add `NOTE_MAX_LENGTH = 200` and `Board.note_path(role) -> self.roles / (role + ".note")`.

Note helpers in `bin/bbrelay`:
- `validate_note(value)`:
  1. Require `HEADER_VALUE.match(value)` (`[^\x00-\x1f\x7f]*\Z`, rejecting `\n`, `\r`, `\t`, NUL, ESC, and all ASCII control characters); otherwise raise `Refusal("--note must be a single line without control characters")`.
  2. `cleaned = value.strip()`; if `not cleaned`, raise `Refusal("--note must not be empty")`.
  3. If `len(cleaned) > NOTE_MAX_LENGTH`, raise `Refusal("--note must be at most %d characters (got %d)" % (NOTE_MAX_LENGTH, len(cleaned)))`.
  4. Return `cleaned`.
- `write_note(board, role, text)`: stage `(text + "\n").encode("utf-8")` via `write_temporary(board, ...)`, atomically `os.replace()` onto `board.note_path(role)`, call `fsync_directory(board.roles)`, and unlink the temporary file on any exception.
- `read_note(board, role)`: read UTF-8 text from `board.note_path(role)`; return `None` on `FileNotFoundError`, `OSError`, `UnicodeDecodeError`, empty content, or control characters in the first line; otherwise return `lines[0].strip()`.
- `clear_note(board, role)`: unlink `board.note_path(role)`, ignoring `FileNotFoundError`.

`command_heartbeat(arguments)`:
1. `board = find_board()`.
2. Validate `note = validate_note(arguments.note) if arguments.note is not None else None` **before** `session()`, so an invalid `--note` exits with code 2 without modifying `.alive` or `.note`.
3. `role, _ = session(board, arguments.session)` (validates role/token and touches `.alive`).
4. If `note is not None`: `write_note(board, role, note)` and print `"Heartbeat recorded for %s: %s." % (role, note)`.
5. Else: leave any existing `.note` untouched and print `"Heartbeat recorded for %s." % role`.

Lifecycle cleanup of `.note`:
- `remove_registration(board, role)` unlinks `(registration_path, heartbeat_path, note_path)` (covers `leave` and `release`).
- `command_join`: calls `clear_note(board, role)` alongside `touch_heartbeat(board, role)` so a new session never inherits a leftover file.
- `command_report`: calls `clear_note(board, role)` **after** `publish(...)` succeeds (a refused report leaves the turn and the note intact).
- `command_revoke`: calls `clear_note(board, opened.get("to"))` **after** `publish(...)` succeeds.
- `operator_unit_event` (`abandon`): when `kind == "abandon"`, capture the open assignment's worker (if `state.open` targets `name` at publish time) and call `clear_note(board, worker)` after `publish(...)` succeeds.

Board format stays `BOARD_FORMAT = 1`: `.note` is an optional sibling file next to `.json` and `.alive`, ignored if absent.

Alternative considered: store the note inside `roles/<role>.json`. Rejected: `<role>.json` is published once with `link_new()` at `join` and holds the token digest; rewriting it on every heartbeat risks racing `release` or corrupting registration identity.

### D2. `bbrelay status` display

In `command_status()`:
```python
        note = read_note(board, role)
        suffix = "  note: %s" % note if note else ""
        print("  %-12s %-16s token %s...  heartbeat %s ago%s" % (
            role, registration.get("harness", "?"), registration.get("token_prefix", "?"),
            describe_age(heartbeat_age(board, role)), suffix))
```

When no note exists, the output is byte-for-byte identical to today. When a note exists, appending `  note: <text>` preserves existing regexes (`r"<role>\s+<harness>\s+token \w+\.\.\.\s+heartbeat \d+ s ago"`) and stays unambiguous even when `<text>` contains parentheses.

### D3. Coordinator liveness detection, `--stale <duration>`, and `EXIT_STALE = 5`

Add `EXIT_STALE = 5` and update `EXIT_CODES_HELP` to include:
```
  5    wait: the assigned worker is unregistered or stale (coordinator only)
```

Generalize `parse_duration(value, option="--deadline")` so both `--deadline` and `--stale` share the exact parser and format messages with `option`.

Add `--stale DURATION` to the `wait` subparser in `build_parser()`. In `command_wait()`:
- After `session()`, if `arguments.stale is not None`:
  - If `role != "coordinator"`, raise `Refusal("--stale is only for the coordinator; this session is the %s" % role)`.
  - `stale = parse_duration(arguments.stale, "--stale")`.
- Else `stale = None`.

Add `heartbeat_mtime(board, role)` returning `.alive`'s `st_mtime` or `None`, and update `heartbeat_age(board, role, moment=None)` to accept an optional `moment` (defaulting to `now()`).

Update `Watcher`:
- Add `IN_DELETE = 0x00000200` to `mask` (`IN_CLOSE_WRITE | IN_MOVED_TO | IN_CREATE | IN_DELETE`).
- In `command_wait()`, create `Watcher(board.log, board.roles)`. Deleting `roles/<worker>.json` on `leave`/`release` triggers `IN_DELETE` immediately on Linux (waking coordinator `wait` within 1 second; without inotify, `SCAN_INTERVAL` = 2 s wakes it within 5 seconds). `IN_ATTRIB` is intentionally omitted so periodic 30-second heartbeats do not cause unnecessary wakeups; when `--stale` is set, the wake calculation schedules a wakeup at `worker_mtime + stale`, re-reads mtime if the worker heartbeated in the meantime, and reschedules cleanly.

Update `turn_for(state, role, moment, board=None, stale=None)` returning a 3-tuple `(kind, message, detail)` (with `board=None, stale=None` optional for backwards compatibility):
- Coordinator precedence when `state.open is not None`:
  1. **Deadline expired** (`deadline is not None and moment >= deadline`) -> `("deadline", state.open, None)` (exit `4`; preserves existing deadline precedence).
  2. **Assigned worker unregistered** (`board is not None` and `read_registration(board, worker) is None`) -> `("unregistered", state.open, None)` (exit `5`; fires with or without `--stale`).
  3. **Assigned worker stale** (`board is not None` and `stale is not None`; `age = heartbeat_age(board, worker, moment=moment)`; `age is None or age >= stale`) -> `("stale", state.open, (age, stale, read_note(board, worker)))` (exit `5`).
- Coordinator when `state.open is None` -> `("turn", state.turn_message, None)` (exit `0`).
- Worker when `state.open is not None and state.open.get("to") == role` -> `("turn", state.open, None)` (exit `0`).
- Otherwise -> `None`.

In `command_wait()`'s wake-time computation (when `role == "coordinator"`):
```python
            if role == "coordinator":
                deadline = state.deadline()
                if deadline is not None:
                    wake = min(wake, deadline)
                if stale is not None and state.open is not None:
                    worker_mtime = heartbeat_mtime(board, state.open.get("to"))
                    if worker_mtime is not None:
                        wake = min(wake, worker_mtime + stale)
```

In `print_turn(result, card)` (`kind, message, detail = result`):
- `"unregistered"`:
  ```python
  print("Worker unregistered: the %s's assignment on %s (message %s) is still open, "
        "but the %s role is no longer registered. Check `bbrelay status`, ask the "
        "operator, or close the assignment with `bbrelay revoke`."
        % (message.get("to"), message.get("unit", "no unit"), message.label,
           message.get("to")))
  code = EXIT_STALE
  ```
- `"stale"`:
  ```python
  age, threshold, note = detail
  age_text = ("no heartbeat recorded" if age is None
              else "last heartbeat %s ago" % describe_age(age))
  note_text = " Last note: %s." % note if note else ""
  print("Worker stale: the %s's assignment on %s (message %s) has %s "
        "(threshold %s).%s Check `bbrelay status`, ask the operator, or close the "
        "assignment with `bbrelay revoke`."
        % (message.get("to"), message.get("unit", "no unit"), message.label,
           age_text, describe_age(threshold), note_text))
  code = EXIT_STALE
  ```
Both append `sys.stdout.write(card)` (the coordinator role card) and return `EXIT_STALE` (`5`). `wait` never writes to the board or revokes automatically, and remains completely stateless: calling `wait` again while the worker is still unregistered or stale exits `5` immediately; if the worker rejoins or calls `bbrelay heartbeat` (or `report`), `wait` resumes blocking or returns `0`.

Alternative considered: let `--stale` wake on `bbrelay assign` deadline only or auto-revoke on exit 5. Rejected: auto-revoking can destroy valid slow work; waking the coordinator with exit 5 and the worker's last note lets the coordinator/operator decide.

### D4. Updated `role_card()`

In `role_card()` in `bin/bbrelay`:
- For workers (`planner`, `runner`, `verifier`, `archiver`), add one `- Heartbeat:` bullet right after `- Turn:`:
  ```python
        lines.append("- Heartbeat: during long tasks, run `bbrelay heartbeat --as %s "
                     "[--note <text>]` periodically (for example between major phases or "
                     "before long builds or tests)." % session_value)
  ```
- For the coordinator, add one `- Stale:` bullet right after `- Assign:` (keeping `- Assign:` and `- After \`bbrelay assign\`, start \`bbrelay wait\` immediately in the same turn to wait for the report. %s` intact):
  ```python
        lines.append("- Stale: pass `--stale <duration>` to `bbrelay wait` to wake with exit "
                     "code 5 if the assigned worker goes silent; exit code 5 also fires if "
                     "the assigned worker's registration disappears. Check `bbrelay status`, "
                     "ask the operator, or revoke with `bbrelay revoke` (never auto-revoke).")
  ```

### D5. Updated role skill texts (all strictly `< 60` lines)

Only `share/bbrelay/skills/bbrelay-{planner,runner,verifier,archiver,coordinator}/SKILL.md` change. `bbrelay-leave/SKILL.md` and every `agents/openai.yaml` remain byte-for-byte unchanged. Every prose line stays at most 76 columns wide and contains neither `version` nor `generated` (case-insensitive).

1. Four worker skills (`bbrelay-{planner,runner,verifier,archiver}/SKILL.md`): add one 2-line bullet inside `## Loop` right after the `Exit code 0` bullet (bringing line counts from 52/55/56/56 to **54/57/58/58**, all `< 60`):
   ```markdown
   - During long tasks (between major phases or before long builds/tests), run
     `bbrelay heartbeat --as <role>:<token> [--note <text>]` periodically.
   ```
   (replacing `<role>` with `planner`, `runner`, `verifier`, or `archiver`).

2. `bbrelay-coordinator/SKILL.md` (currently 59 lines -> stays **59 lines**, `< 60`):
   - Step 3 in `## Start` (2 lines -> 1 line):
     ```markdown
     3. Keep the session token and say that you are registered as coordinator.
     ```
   - Forward report sub-bullets in `## Loop` (3 lines -> 2 lines):
     ```markdown
       - planner `done`: check the plan, then assign the runner;
       - runner `done`: assign verifier; verifier `pass`: assign archiver;
     ```
   - Escalated bullet in `## Loop` (3 lines -> 2 lines):
     ```markdown
     - After five failed verifications, the unit is escalated: tell the operator,
       naming `bbrelay unit resume <name>` and `bbrelay unit abandon <name>`.
     ```
   - New exit-code-5 bullet in `## Loop` right after the code-4 bullet (+3 lines):
     ```markdown
     - When `wait` exits with code 5 (worker unregistered or stale with
       `--stale <duration>`), check `bbrelay status`, ask the operator, and
       revoke with `bbrelay revoke` only when needed; never revoke automatically.
     ```
   Net delta: `-1 - 1 - 1 + 3 = 0` -> **59 lines** (`< 60`), preserving every existing assertion in `tests/test_skills.py` (`test_bootstrap_through_join`, `test_role_contracts`, `test_contract_limits_for_every_role`, `test_coordinator_loop`, `test_coordinator_after_a_deadline`).

### D6. Fingerprints

After editing the five role skills, run `python3 -I -B tools/fingerprints.py`. Compare `RELEASED_FINGERPRINTS` against `git show main:bin/bbrelay` via `ast.literal_eval` to verify that every earlier `(path, fingerprint)` pair (including v0.1.0, v0.2.0, v0.3.0, and `harden-worker-wait-loop`) is preserved, exactly the five edited role `SKILL.md` paths gained one fingerprint each, no other entry changed, and a second run leaves `bin/bbrelay` unchanged.

### D7. Unit tests

Red-first across the affected modules:
- `tests/test_cli.py`: assert exit codes `"0"`, `"1"`, `"2"`, `"3"`, `"4"`, `"5"`, `"130"` in `bbrelay --help`.
- `tests/test_roles.py`: add `WorkingHeartbeatTest` covering:
  - `bbrelay heartbeat --as <role>:<token>` refreshes `.alive` without creating `.note`;
  - `bbrelay heartbeat --as <role>:<token> --note "..."` trims outer spaces, writes `.note` atomically, and refreshes `.alive`;
  - subsequent `bbrelay heartbeat` without `--note` refreshes `.alive` and preserves existing `.note`;
  - invalid notes (empty `""`, whitespace `"   "`, newline `"a\nb"`, `\r`, `\t`, control char `\x07`, 201 chars) exit `2` and leave `.alive` mtime and `.note` unchanged;
  - wrong token / unregistered role exit `2` and write nothing;
  - `.note` cleanup on accepted `report`, `revoke`, `leave`, `release`, `join` (leftover `.note`), and `unit abandon` (open assignment on abandoned unit), and persistence on a refused `report`.
- `tests/test_status.py`: add tests verifying `bbrelay status` prints `note: <text>` alongside the registration's heartbeat age when active, omits it when cleared or absent, and safely ignores malformed/empty `.note` files.
- `tests/test_wait.py`:
  - Update `RoleCardTest.assertCard` for worker `- Heartbeat:` and coordinator `- Stale:` bullets, and add `test_unregistered_and_stale_deliveries_end_with_the_card`.
  - Add `LivenessWaitTest` covering:
    - assigned worker runs `leave` while coordinator blocks in `wait` -> exits `5` within 1 s with inotify (Linux) and within 5 s with `BBRELAY_NO_INOTIFY=1`, names worker/assignment/unit/`bbrelay status`/`bbrelay revoke`, includes role card, leaves assignment open;
    - assigned worker already unregistered (e.g. after `release`/removed registration) -> exits `5` at once (also stateless on repeat call);
    - `--stale <duration>` fires with exit `5` once worker heartbeat reaches `<duration>`, printing heartbeat age and `Last note: <note>.` when a note exists (and omitting `Last note:` when none exists), naming `bbrelay status`/`bbrelay revoke`, ending with coordinator role card, and leaving the assignment open;
    - missing `.alive` file with `--stale` -> exits `5` at once with `"no heartbeat recorded"`;
    - worker calls `bbrelay heartbeat` before `--stale` expires -> resets stale timer, prevents exit `5`, coordinator later gets exit `0` on `report`;
    - stateless re-call while still stale -> exits `5` at once;
    - expired `--deadline` takes precedence (exit `4`) over stale/unregistered;
    - worker passing `--stale` exits `2` naming `--stale` and coordinator-only;
    - invalid `--stale` values (`"soon"`, `"0m"`, `"-5m"`, `""`) exit `2` naming `--stale`.
- `tests/test_skills.py`:
  - Update `test_worker_loop` to assert the `bbrelay heartbeat --as <role>:<token> [--note <text>]` instruction across all four workers.
  - Update `test_coordinator_loop` to assert exit code `5`, `--stale <duration>`, `bbrelay status`, and `never revoke automatically`.
  - Update `RoleCardMatchesTheSkillsTest` to verify worker `- Heartbeat:` and coordinator `- Stale:` bullets (including unknown-harness fallback).
- `tests/test_readme.py`:
  - Add `"heartbeat"` to the required documented commands set and update expected exit codes to `[0, 1, 2, 3, 4, 5, 130]`.
- `tests/test_fingerprints.py`:
  - Existing tests automatically enforce completeness and preservation of earlier fingerprints.

### D8. Documentation

- `README.md`:
  - `### Board layout`: add `roles/<role>.note` entry.
  - `### \`bbrelay heartbeat --as <role>:<token> [--note <text>]\``: document refreshing `.alive` during long tasks, note validation rules (non-empty single line, no control chars, max 200 chars), preserving existing note when `--note` is omitted, and note cleanup on `join`, `report`, `revoke`, `leave`, `release`, and `unit abandon`.
  - `### \`bbrelay status\``: note that each registration also shows its active status note when present.
  - `### \`bbrelay wait --as <role>:<token> [--timeout <seconds>] [--stale <duration>]\``: document coordinator liveness detection (exit code `5` on absent assigned worker registration or stale heartbeat with `--stale <duration>`), stateless behavior (never auto-revoking), and the updated worker/coordinator role cards.
  - `## Exit codes`: add row `| 5 | ... |` matching `EXIT_CODES_HELP`.
  - Keep every Markdown code span on one line so `tests/test_readme.py` parses every command/option cleanly.
- `CHANGELOG.md`:
  - Under `## [Unreleased]`: add `### Added` (for `bbrelay heartbeat --as <role>:<token> [--note <text>]`, `.note` lifecycle, `bbrelay wait --stale <duration>`, and coordinator exit code `5` on unregistered/stale workers) and append to `### Changed` (for `bbrelay status` note display, `EXIT_CODES_HELP`, `README.md`, and the five updated role skills and role cards, noting operators run `bbrelay init` after updating).
- `docs/validation.md`:
  - Add `## add-working-heartbeat-and-stale-detection` above `## harden-worker-wait-loop` with an `### Integration (<date>)` table recording every check and its result.

### D9. Test environment and static checks

- Run host tests with a fresh private `0700` `TMPDIR` under `/tmp` (`T=$(mktemp -d /tmp/bbrelay-tests.XXXXXX)`), never under `.scratch/` (so `test_no_board` does not discover the workspace's active `.bbrelay/`), using `python3 -B`, and remove `"$T"` and any `__pycache__` afterwards.
- Run Python 3.9 checks in the cached Rocky Linux 9 image `459155a169a0` with `podman run --rm --network=none --pull=never --read-only`, read-only checkout bind mount, and `/work` tmpfs: compile all touched Python files with `compile()`, run focused test modules, and run the full `unittest` suite.
- Run double deterministic packaging dry run (`tools/pack.py --output` + `sha256sum -c` + `cmp` + `privacy.py files`), `git diff --check main`, CRLF scan, unchanged-file assertions (`VERSION`, `BOARD_FORMAT = 1`, `bbrelay-leave/`, `agents/openai.yaml`), Markdown link/anchor/table checks, `openspec validate --strict`, and `privacy.py staged` / `privacy.py check --ref HEAD`.

## Risks / Trade-offs

- [R1] `bbrelay-coordinator/SKILL.md` sits at 59 lines, right at the `< 60` ceiling of `test_skills_stay_short`. → D5 balances the 3-line exit-code-5 bullet by trimming 3 lines of prose without losing any contract requirement or breaking any test.
- [R2] A worker that forgets to call `bbrelay heartbeat` during a legitimate long step can trigger exit code `5` when the coordinator uses `--stale`. → Intentional: `wait` never auto-revokes; exit `5` tells the coordinator to inspect `bbrelay status` and ask the operator before deciding whether to revoke.
- [R3] Clock skew between containers/hosts could make a fresh `.alive` mtime look slightly in the future or past. → `heartbeat_age()` already clamps negative deltas with `max(0.0, ...)` and uses the board filesystem's mtime consistently; `Watcher` still wakes at `SCAN_INTERVAL` (2 s).
- [R4] Existing workspaces hold earlier copies of the five role skills. → Preserving every earlier fingerprint in `RELEASED_FINGERPRINTS` ensures `bbrelay init` replaces them cleanly upon upgrade; `CHANGELOG.md` calls this out.

## Migration Plan

No board migration: `VERSION` remains `0.3.0` and `BOARD_FORMAT` remains `1`. `.bbrelay/roles/<role>.note` is optional and absent until a session calls `bbrelay heartbeat --note`. When a future release ships this change, operators follow "Upgrades" in `README.md` (remove `.bbrelay/` between units and run `bbrelay init`) to refresh the five role skills. To roll back, run `bbrelay skills remove` before installing the earlier release.
