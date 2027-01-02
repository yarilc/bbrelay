# Design

## Context

See `proposal.md`, "Why". The current state in `bin/bbrelay` and `share/bbrelay/skills/`:

- `wait_instruction(identifier, role, token)` in `bin/bbrelay` indexes `HARNESSES[identifier]["wait"]` directly and raises `KeyError` for an unknown harness id, so `role_card()` currently duplicates an `if harness in HARNESSES:` fallback to `"Run `%s`." % wait_command(harness, role, token)`.
- `command_join()` prints `Wait for your turn. <wait_instruction>` followed by `WAIT_RESULTS`.
- `command_assign()` prints only `Wait for the report: `<wait_command>`.` and `command_report()` prints only `Wait for your next assignment: `<wait_command>`.` — neither includes the harness's `wait_instruction()` nor `WAIT_RESULTS`.
- `HARNESSES["codex"]["wait"]` describes the code-cell and direct `exec_command` / `write_stdin` mechanics, but does not explicitly warn that Codex never notifies when a background terminal exits, nor forbid ending the turn while `bbrelay wait` is still running.
- `tests/group_session.py` extracts the wait command from `join` output with `re.search(r"`(bbrelay wait [^`]*)`", result.stdout)`. A backtick span `` `bbrelay wait` `` (without a trailing space) does not match that regex, whereas `` `bbrelay wait --timeout ...` `` does.
- `tests/test_skills.py` requires every skill file to have fewer than 60 lines (`test_skills_stay_short`), contain neither `bbrelay.VERSION` nor `version|generated` case-insensitively (`test_no_bbrelay_version`), and keep exact phrases in `CONTRACTS`, `test_worker_loop`, and `test_coordinator_loop`. Current line counts: `bbrelay-planner` 49, `bbrelay-runner` 52, `bbrelay-verifier` 53, `bbrelay-archiver` 53, `bbrelay-coordinator` 59.
- `tests/test_readme.py` checks that `README.md` contains `**<Harness Name>:** <wait_instruction(id, "<role>", "<token>")>` verbatim (whitespace-normalized) under `## Harnesses`, and checks every single-line backticked `bbrelay ...` command span against `bbrelay --help`.
- `tests/test_fingerprints.py` requires every shipped skill file to have its SHA-256 in `RELEASED_FINGERPRINTS` and verifies that all earlier fingerprints remain present.

## Goals / Non-Goals

**Goals:**

- Ensure every handoff point (`join`, `assign`, `report`, and `role_card`) delivers the complete harness wait instruction and `WAIT_RESULTS`, even after long turns or context compaction.
- Make the Codex wait instruction unmistakable so Codex never abandons a background `bbrelay wait` session by ending its turn.
- Explicitly instruct workers in both their skills and their role cards never to end a turn to announce starting work, and instruct all five roles to start `bbrelay wait` immediately in the same turn after `report` or `assign`.
- Keep all five role skills under 60 lines, keep `README.md` and `tests/test_readme.py` synchronized, and preserve every earlier fingerprint in `RELEASED_FINGERPRINTS`.

**Non-Goals:**

- Changing `VERSION` (`0.3.0`), `BOARD_FORMAT` (`1`), board layout, message format, cycle transitions, Git handover checks, `OPENSPEC_SKILLS`, or `WAIT_RESULTS`.
- Changing `bbrelay-leave/SKILL.md` or any `agents/openai.yaml`.
- Changing the wait strategy or `--timeout` of any harness.
- Cutting a release, tagging, or pushing, or modifying the workspace's own `.bbrelay/` or installed skill copies.

## Decisions

### D1. Unified `wait_instruction()` with graceful fallback

Update `wait_instruction(identifier, role, token)` in `bin/bbrelay` to look up `HARNESSES.get(identifier or "")` (matching `harness_timeout(identifier)` directly above it) and fall back to `"Run `%s`." % command` when `identifier` is unknown or `None`:

```python
def wait_instruction(identifier, role, token):
    """The wait instruction for a harness, falling back when unknown (design D7)."""
    command = wait_command(identifier, role, token)
    profile = HARNESSES.get(identifier or "")
    if profile is None:
        return "Run `%s`." % command
    return profile["wait"].format(command=command)
```

`role_card()`, `command_join()`, `command_assign()`, and `command_report()` all call `wait_instruction()` directly with no duplicated `if harness in HARNESSES:` branch. When a registration file stores an unknown or missing harness id, `harness_timeout()` already returns `DEFAULT_TIMEOUT` (3600), so the fallback prints `Run \`bbrelay wait --timeout 3600 --as <role>:<token>\`.`.

Alternative considered: keep `wait_instruction()` raising `KeyError` and duplicate the fallback in `command_assign()` and `command_report()`. Rejected: duplicating the check across three call sites invites drift.

### D2. `command_assign()` and `command_report()` output

Match `command_join()`'s two-line tail (instruction line, then `WAIT_RESULTS`):

- `command_assign()` prints:
  ```python
  print("Wait for the report. %s" % wait_instruction(registration.get("harness"), role, token))
  print(WAIT_RESULTS)
  ```
- `command_report()` prints:
  ```python
  print("Wait for your next assignment. %s"
        % wait_instruction(registration.get("harness"), role, token))
  print(WAIT_RESULTS)
  ```

`WAIT_RESULTS` itself stays unchanged: `"Exit code 3 means no turn yet: run the same command again, the same way. Exit code 0 means it is your turn: act on the message it prints."`.

Alternative considered: print only the wait instruction without `WAIT_RESULTS`. Rejected: after context compaction, a worker that finishes `bbrelay report` also needs the exit-code `3` / `0` reminder right in the tool output, matching `join` and `role_card`.

### D3. Strengthened `HARNESSES["codex"]["wait"]`

Replace `HARNESSES["codex"]["wait"]` in `bin/bbrelay` with:

```python
        "wait": "Codex never notifies when a background terminal exits: start `bbrelay wait` "
                "immediately in the same turn and NEVER end your turn while `bbrelay wait` is "
                "still running. If your shell tools run from code cells, do it all in one cell "
                "that starts with `// @exec: {{\"yield_time_ms\": 3660000}}`: start `{command}` "
                "with `exec_command`, then call `write_stdin` on that session with empty "
                "`chars` and `yield_time_ms: 300000`, staying in the `write_stdin` loop in that "
                "cell until `bbrelay wait` exits, and only then end the cell. Otherwise make "
                "the same calls directly, with `yield_time_ms: 3660000` on `write_stdin`, and "
                "stay in the `write_stdin` loop until `bbrelay wait` exits.",
```

Why this wording:
- Leads with the failure cause ("Codex never notifies when a background terminal exits") and the hard rule ("start `bbrelay wait` immediately in the same turn and NEVER end your turn while `bbrelay wait` is still running") before the mechanics, so a model skimming after a long turn sees the invariant first.
- Preserves both branches (code cells with `// @exec: {"yield_time_ms": 3660000}` and `yield_time_ms: 300000` per `write_stdin`, and direct calls with `yield_time_ms: 3660000` on `write_stdin`), explicitly stating "staying in the `write_stdin` loop" until `bbrelay wait` exits in both.
- Uses `` `bbrelay wait` `` (no space after `wait` inside backticks) before `{command}`, so `tests/group_session.py`'s regex `` r"`(bbrelay wait [^`]*)`" `` still captures `{command}`, and `tests/test_readme.py`'s command checker accepts `` `bbrelay wait` `` as a valid `bbrelay` subcommand.

Alternative considered: put `{command}` at the beginning of the warning sentence too. Rejected: repeating the long `--timeout 3600 --as <role>:<token>` command twice adds noise without clarity.

### D4. Updated `role_card()`

In `bin/bbrelay`, `role_card()` uses `waiting = wait_instruction(harness, role, token)` and updates the tail lines:

- Coordinator:
  ```python
        lines.append("- Assign: `bbrelay assign <role> --file <brief> --as %s`, adding "
                     "`--deadline <duration>` when the report is due by a time. Revoke: "
                     "`bbrelay revoke --as %s`." % (session_value, session_value))
        lines.append("- After `bbrelay assign`, start `bbrelay wait` immediately in the same "
                     "turn to wait for the report. %s" % waiting)
  ```
- Workers (`planner`, `runner`, `verifier`, `archiver`):
  ```python
        lines.append("- Turn: act on the delivered assignment immediately; do not end your "
                     "turn to announce that you are starting work.")
        lines.append("- Report: `bbrelay report <outcome> --file <report> --as %s "
                     "--assignment %s`, with the report outside the unit's repositories, or "
                     "`--file -` and the text on standard input."
                     % (session_value, assignment or "<number>"))
        lines.append("- After `bbrelay report`, start `bbrelay wait` immediately in the same "
                     "turn for your next turn. %s" % waiting)
  ```

The `- Assign:` and `- Report:` bullets stay untouched so `tests/group_session.py` (`card_command`) and existing tests keep matching them. The coordinator card intentionally omits the `- Turn:` bullet because the coordinator legitimately ends its turn to ask the operator when there is no report yet, on escalation, on deadline expiry, or when a worker is blocked on an operator decision.

### D5. Updated skill texts

Only the `## Loop` section of the four worker skills (`bbrelay-{planner,runner,verifier,archiver}/SKILL.md`), and `## Loop` + `## Contract` of `bbrelay-coordinator/SKILL.md`, change. Front matter, `## Start`, `## Limits for every role`, `bbrelay-leave/SKILL.md`, and all `agents/openai.yaml` files remain byte for byte unchanged.

For each of the four worker skills (`<role>` in `planner`, `runner`, `verifier`, `archiver`), `## Loop` becomes, byte for byte (producing 52, 55, 56, and 56 total lines respectively — all `< 60`):

```markdown
## Loop

- Exit code 3 from `bbrelay wait` means no turn yet: run the same command
  again, the same way, and do nothing else.
- Exit code 0 delivers an assignment, with its number. Act immediately: do
  not end your turn to announce that you are starting work. Carry out the
  assignment inside the contract below, then report on it with
  `bbrelay report <outcome> --file <report> --as <role>:<token> --assignment <number>`.
  Every delivery ends with your role card, which gives both commands in
  full.
- After `bbrelay report`, start `bbrelay wait` immediately in the same
  turn, following your harness's wait instruction.
- Write the report outside the unit's repositories, or pass `--file -`
  with the text on standard input.
- When bbrelay refuses a report, fix what it names and report again.
```

For `bbrelay-coordinator/SKILL.md` (currently 59 lines, right below the 60-line limit in `test_skills_stay_short`), replace the wait bullet in `## Loop` (2 lines -> 3 lines) and tighten `## Contract` (3 lines -> 2 lines, keeping `"Edit no repository."` verbatim) so the file stays at 59 lines (`< 60`):

In `## Loop`:
```markdown
- After `bbrelay assign`, start `bbrelay wait` immediately in the same turn,
  following your harness's wait instruction. Exit code 3 means no report
  yet: run the same command again, the same way, and do nothing else.
```

In `## Contract`:
```markdown
## Contract

- Edit no repository. Give each worker one step of the current unit, inside
  its own role; write briefs outside its repositories, or pass `--file -`.
```

Every prose line is at most 76 columns wide, contains neither `version` nor `generated` (case-insensitive), and preserves every existing assertion in `tests/test_skills.py`.

Alternative considered: raise the 60-line ceiling in `test_skills_stay_short` to accommodate `bbrelay-coordinator/SKILL.md`. Rejected: keeping all skills strictly under 60 lines preserves the brevity guardrail without losing any information from `bbrelay-coordinator/SKILL.md`.

### D6. Fingerprints

After editing the five role skills, run `python3 -I -B tools/fingerprints.py`. This adds one new SHA-256 entry to each of the five edited `SKILL.md` paths in `RELEASED_FINGERPRINTS` (`bbrelay-{coordinator,planner,runner,verifier,archiver}/SKILL.md`), preserves every earlier fingerprint (v0.1.0, v0.2.0, v0.3.0), leaves `bbrelay-leave/*` and every `agents/openai.yaml` untouched, and is idempotent on a second run.

### D7. Unit tests

Red-first against the unchanged code and skills:

- `tests/test_harness.py`:
  - Update `WaitInstructionTest.test_codex_session_joins` to assert the strengthened Codex wait instruction: `"Codex never notifies when a background terminal exits"`, `"start `bbrelay wait` immediately in the same turn"`, `"NEVER end your turn while `bbrelay wait` is still running"`, `"staying in the `write_stdin` loop in that cell until `bbrelay wait` exits"` in the code-cell branch, and `"stay in the `write_stdin` loop until `bbrelay wait` exits"` in the direct branch.
  - Add `WaitInstructionTest.test_wait_instruction_unknown_harness_fallback` verifying `bbrelay.wait_instruction("unknown", "runner", "tok")` and `bbrelay.wait_instruction(None, "runner", "tok")` both return `` "Run `bbrelay wait --timeout 3600 --as runner:tok`." ``.
- `tests/test_cycle.py`:
  - Update `AssignmentTest.test_assignment_with_a_deadline` to assert `"Wait for the report. "` + `bbrelay.wait_instruction("claude-code", "coordinator", self.tokens["coordinator"])` + `bbrelay.WAIT_RESULTS`.
  - Add `AssignmentTest.test_assign_prints_harness_wait_instruction_and_fallback` verifying `assign` prints the full harness wait instruction and `WAIT_RESULTS` for a known harness (e.g., `codex`, `rovodev`) and falls back gracefully to `Run \`bbrelay wait --timeout 3600 --as coordinator:<token>\`.` + `WAIT_RESULTS` when the stored registration's `harness` is an unknown id or missing.
  - Update `ReportOutcomesTest.test_runner_reports_blocked` to assert `"Wait for your next assignment. "` + `bbrelay.wait_instruction("claude-code", "runner", self.tokens["runner"])` + `bbrelay.WAIT_RESULTS`.
  - Add `ReportOutcomesTest.test_report_prints_harness_wait_instruction_and_fallback` verifying `report` prints the full `codex` (and `rovodev`) wait instruction and `WAIT_RESULTS`, and falls back gracefully when the stored registration's `harness` is an unknown id or missing.
- `tests/test_roles.py`:
  - Add a focused test in `OneSessionPerRoleTest` (or a small test method) verifying that `join` prints the full wait instruction and `WAIT_RESULTS` consistent with the recorded `harness` field in the registration JSON (and that `leave` / `release` remain unaffected).
- `tests/test_skills.py`:
  - Update `test_worker_loop` to assert across all four workers (`planner`, `runner`, `verifier`, `archiver`): `"Act immediately: do not end your turn to announce that you are starting work."` and `"After `bbrelay report`, start `bbrelay wait` immediately in the same turn, following your harness's wait instruction."`.
  - Update `test_coordinator_loop` to assert `"After `bbrelay assign`, start `bbrelay wait` immediately in the same turn, following your harness's wait instruction."`.
  - Extend `RoleCardMatchesTheSkillsTest` with tests verifying:
    - worker cards include `- Turn: act on the delivered assignment immediately; do not end your turn to announce that you are starting work.`, `- After \`bbrelay report\`, start \`bbrelay wait\` immediately in the same turn for your next turn.`, the harness's `wait_instruction` (including `codex`), and `- ` + `WAIT_RESULTS`;
    - coordinator card includes `- After \`bbrelay assign\`, start \`bbrelay wait\` immediately in the same turn to wait for the report.`, the harness's `wait_instruction`, and `- ` + `WAIT_RESULTS`, and does not emit the worker `- Turn:` bullet;
    - unknown harness fallback in `role_card(role, "unknown", ...)` prints `` Run `bbrelay wait --timeout 3600 --as ...`. `` and `WAIT_RESULTS`.
- `tests/test_wait.py`:
  - Extend `RoleCardTest.assertCard` to check the worker `- Turn:` and `- After \`bbrelay report\`` bullets, the coordinator `- After \`bbrelay assign\`` bullet, and `bbrelay.WAIT_RESULTS`.
  - Add `RoleCardTest.test_codex_worker_delivery_includes_codex_wait_warning` verifying an end-to-end `wait` delivery for a `codex` worker carries the strengthened Codex wait instruction and `WAIT_RESULTS`.
- `tests/test_readme.py`:
  - Extend `test_wait_instructions_and_setup_match_the_profiles` to verify the `### Wait instructions` intro mentions `` `join`, `assign` and `report` `` (the existing assertion already verifies the verbatim Codex wait instruction matches `bbrelay.wait_instruction("codex", "<role>", "<token>")`).
- `tests/test_fingerprints.py`:
  - Existing `test_every_skill_file_has_its_fingerprint`, `test_earlier_fingerprints_are_kept`, `test_leave_skill_files_have_fingerprints`, and `test_list_keys_are_bbrelay_skill_files` verify the updated fingerprint block automatically.

### D8. Documentation

- `README.md`:
  - In `### Wait instructions` (under `## Harnesses`): change `` `join` prints the instruction ... `` to `` `join`, `assign` and `report` print the instruction for the session's harness, with the role and the token in place of `<role>` and `<token>`: ``, and update the `- **Codex CLI:**` bullet to match D3 verbatim (keeping every Markdown code span on a single line so `tests/test_readme.py` parses it cleanly).
  - In `### \`bbrelay assign ...\``: add a sentence stating that after assigning, it prints the session harness's wait instruction (falling back to the bare `wait` command if the stored harness id is unknown) and the exit-code summary.
  - In `### \`bbrelay report ...\``: add a sentence stating that after reporting, it prints the session harness's wait instruction (with the same unknown-harness fallback) and the exit-code summary.
  - In `### \`bbrelay wait ...\`` (role card paragraph): mention that a worker's card also instructs acting immediately without ending its turn to announce work and starting `bbrelay wait` immediately in the same turn after `bbrelay report`, and the coordinator's card instructs starting `bbrelay wait` immediately in the same turn after `bbrelay assign`.
- `CHANGELOG.md`:
  - Under `## [Unreleased]` -> `### Changed`: add bullets describing the `assign`/`report` wait instruction + `WAIT_RESULTS` output (with unknown-harness fallback), the strengthened Codex wait instruction, and the updated five role skills and role cards (noting that operators run `bbrelay init` after updating to replace the earlier copies of the five role skills).
- `docs/validation.md`:
  - Add a `## harden-worker-wait-loop` section above `## align-bbrelay-docs-and-specs`, with an `### Integration (<date>)` table recording every check and its result (or unavailability reason).

### D9. Test environment and static checks

- Every host test run uses a fresh private `0700` `TMPDIR` under `/tmp` (`T=$(mktemp -d /tmp/bbrelay-tests.XXXXXX)`), never below the workspace's `.scratch/`, because `test_no_board` walks upwards from `TMPDIR` and would otherwise discover the workspace's active `.bbrelay/` board. Remove `"$T"` afterwards.
- Run Python with `-B` (`python3 -B`) and verify no `__pycache__` remains in the repository (`find . -name __pycache__`).
- Run Python 3.9 compatibility checks in the cached Rocky Linux 9 image `459155a169a0` with `podman run --rm --network=none --pull=never --read-only`, the checkout bind-mounted read-only at its own path, and a private `/work` tmpfs: compile all touched Python files with `compile()`, run the focused test modules, and run the full `unittest` suite (noting expected skips for missing `git` and root unreadable-file test).
- Run `openspec validate harden-worker-wait-loop --strict` and `openspec validate --all --strict`.
- Run `python3 -I -B .github/scripts/privacy.py staged` before each commit and `python3 -I -B .github/scripts/privacy.py check --ref HEAD` after commits.
- Run static and packaging checks: `git diff --check main`, CRLF scan of `git ls-files -z`, `git diff --exit-code main -- VERSION share/bbrelay/skills/bbrelay-leave`, `grep -n '^BOARD_FORMAT = 1$' bin/bbrelay`, double deterministic packaging dry run with `tools/pack.py --output` + `sha256sum -c` + `cmp` + `privacy.py files`, and Markdown link/anchor/table checks.

## Risks / Trade-offs

- [R1] Longer `assign` and `report` output for Codex sessions. → Intentional: the few extra lines carry the exact recovery instruction needed after long turns or context compaction, and `join` and `role_card` already print the same text.
- [R2] `bbrelay-coordinator/SKILL.md` is at 59 lines, leaving zero spare lines below `test_skills_stay_short`'s `< 60` bound. → D5 keeps it at 59 lines by tightening `## Contract` without dropping any requirement; `test_skills_stay_short` guards against accidental growth.
- [R3] Skill copies installed in active workspaces differ from the updated five role skills. → Because `RELEASED_FINGERPRINTS` keeps every earlier fingerprint, `bbrelay init` after updating replaces the outdated copies automatically, and `join` enforces freshness; the `CHANGELOG.md` entry notes this.
- [R4] `tests/group_session.py` parses `join` output with `re.search(r"`(bbrelay wait [^`]*)`", result.stdout)`. → D3 uses `` `bbrelay wait` `` (no space inside backticks) before `{command}`, so the regex still matches `{command}`; `tests/test_group.py` verifies the end-to-end simulation.
- [R5] Real Codex / multi-harness model compliance cannot be proven deterministically by unit tests alone. → Unit tests pin every CLI output, role card, skill text, README match, and fingerprint invariant; live multi-harness verification happens in subsequent group runs after release/adoption.

## Migration Plan

No board migration: `VERSION` remains `0.3.0` and `BOARD_FORMAT` remains `1`. When a future release ships this change, operators follow "Upgrades" in `README.md` (remove `.bbrelay/` between units and run `bbrelay init`), which automatically replaces the earlier copies of the five role skills because their fingerprints remain in `RELEASED_FINGERPRINTS`. To roll back, run `bbrelay skills remove` with the newer CLI before installing the earlier release.
