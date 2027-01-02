# Design

## Context

See proposal.md for the motivation. bbrelay describes each harness with one profile in `HARNESSES` (design D7 of `add-bbrelay`): its `AI_AGENT` value, its own variables, its project skill folder, its skill invocation, its wait strategy, `--timeout` and wait instruction, and its extra setup. `identify_harness()` reads `--harness`, then `AI_AGENT`, then each profile's own variables in `OWN_VARIABLE_ORDER`, where harnesses that set no `AI_AGENT` come first. `init`, `skills status` and `skills remove` cover every folder in `SKILL_FOLDERS`, and the README, the specs and the tests count 3 folders and 36 files. `skill_problems()` refuses a `join` when the harness's declared folder holds no current copy of a bbrelay skill, or lacks one of the role's OpenSpec skills. It checks only that one folder for every harness, Rovo Dev included, even though Rovo Dev also reads `.agents/skills/`.

## Goals / Non-Goals

**Goals:**

- Support Mistral Vibe sessions with the values measured in the spike (D1) and no guessed ones.
- Keep the six existing harness profiles, their identification, their `join` checks and the exact texts of their refusals unchanged.
- Keep the profile schema as it is: a Mistral Vibe profile with the same fields as the other six.

**Non-Goals:**

- No change to any bbrelay skill file, to `RELEASED_FINGERPRINTS`, to role cards, to `ROLE_CONTRACTS` or to `OPENSPEC_SKILLS`.
- No two-folder OpenSpec lookup for Rovo Dev or any other harness, although Rovo Dev also reads `.agents/skills/`: it would change behavior that the specs and tests pin today.
- No check that two copies of a bbrelay skill in different folders agree, beyond what `skills status` already lists.
- No release, no `VERSION` change, no `BOARD_FORMAT` change, and no live Mistral Vibe group run in this change.

## Decisions

### D1. Spike record

Collected in a real `hull-jasper` session with `mistral-vibe` 3.2.10 on 2027-01-02. This change takes these values as given:

| Question | Measurement |
| --- | --- |
| Identifying variable | Vibe's bash tool injects `VIBE_SESSION=1` into the commands it runs. `AI_AGENT` is not set. `VIBE_HOME` is also set in `hull-jasper` containers outside interactive sessions, so it does not identify a session. |
| Project skill folders | Vibe reads both `.vibe/skills/` and `.agents/skills/` when the directory, or an ancestor, is trusted. It deduplicates skills with the same name in both folders without a warning, and `/skills` and the `/<name>` completion list each one once. `openspec init` for `vibe` installs the OpenSpec skills into `.vibe/skills/`. |
| Skill invocation | `/<skill>`, such as `/bbrelay-runner` or `/bbrelay-leave`. |
| Trust | Vibe requires the workspace to be trusted. Subfolders inherit the trust. |
| Foreground `bash` tool | Default timeout 120 s, hard maximum 300 s (`timeout_seconds: 300`). A command that times out is killed with `SIGKILL` (`returncode: -9, timed_out: true`). |
| Background execution | `tools.process.start` runs a process in the background, but Vibe does not wake or notify the agent when the process finishes. |

The spike did not measure which copy Vibe loads when two copies of a skill with the same name differ between `.vibe/skills/` and `.agents/skills/` (see Open Questions).

### D2. The `mistral-vibe` profile

Append this entry to `HARNESSES`, after `rovodev`, so that every listing that follows the dict order (`--harness` help, the unidentified-harness refusal, `init`'s invocation hints) shows Mistral Vibe last:

```python
    "mistral-vibe": {
        "name": "Mistral Vibe",
        "ai_agent": None,
        "variables": ("VIBE_SESSION",),
        "skills": ".vibe/skills/",
        "invoke": "/{skill}",
        "by_name": False,
        "strategy": "Foreground within a tool limit",
        "timeout": 290,
        "wait": "Run `{command}` in the foreground, with the bash tool's `timeout_seconds` set "
                "to 300. It returns before that limit. Do not use `tools.process.start` or "
                "background processes for `bbrelay wait`: Mistral Vibe does not notify you "
                "when a background process exits.",
        "setup": "Trust the workspace in each Mistral Vibe session: Mistral Vibe reads project "
                 "skills only in a trusted workspace (or a subfolder of one).",
    },
```

and set:

```python
OWN_VARIABLE_ORDER = ("codex", "antigravity-cli", "rovodev", "mistral-vibe", "claude-code",
                      "opencode", "pi")
```

Rationale:

- `VIBE_SESSION` is the only variable that the spike found set by the session and only by it. `VIBE_HOME` is rejected as an identifier because it would label any session in a `hull-jasper` container as Mistral Vibe.
- `mistral-vibe` sets no `AI_AGENT`, so it joins the first group of `OWN_VARIABLE_ORDER`, after the three harnesses already there, whose order does not change. A harness that sets `AI_AGENT` still wins when it runs from a Vibe shell and inherits `VIBE_SESSION` (step 2 comes before step 3).
- Wait strategy: a background process would never wake the session (D1), so the session waits in the foreground inside one tool call. `--timeout 290` under `timeout_seconds` 300 keeps the same 10-second margin as Rovo Dev (260 under 270). `wait` sleeps at most until its end time and scans every 2 seconds, so it exits with code 3 well before the `SIGKILL` at 300 s, and the session sees the exit code and the one line it prints. The instruction names 300 explicitly because the tool's default of 120 s would kill `wait` after 120 s.
- The wait text says `` `bbrelay wait` `` with no space before the closing backtick, so `tests/group_session.py`'s `` `(bbrelay wait [^`]*)` `` pattern still matches only `{command}` (the same reasoning as R4 of `harden-worker-wait-loop`). D6 adds a test that checks this for every harness.
- The profile holds no text with braces other than `{command}`, so `str.format()` needs no escaping.

### D3. The fourth skill folder

```python
SKILL_FOLDERS = (".agents/skills", ".claude/skills", ".rovodev/skills", ".vibe/skills")
```

`init`, `skills status` and `skills remove` loop over `SKILL_FOLDERS`, so they cover `.vibe/skills/` with no other code change: `init` writes 48 files in a new workspace, and 12 in a workspace where an earlier release wrote the other 36 (the 12 copies are "missing", which `init` writes). `init`'s summary line names the four folders in this order. The order stays alphabetical, and `skills status` lists `.vibe/skills/` last.

Alternative considered: install into `.vibe/skills/` only when the workspace has a `.vibe/` folder. Rejected: the copies would depend on the order in which the operator runs `openspec init` and `bbrelay init`, and `join` would refuse a Vibe session in a workspace where `.vibe/` appeared later. Writing the fourth folder always follows the `.rovodev/skills/` precedent.

No skill file changes, so `tools/fingerprints.py` adds nothing and `RELEASED_FINGERPRINTS` stays as it is.

### D4. OpenSpec skills of a Mistral Vibe session

Add a mapping next to `OPENSPEC_SKILLS`:

```python
# Other project skill folders where `join` also accepts a harness's OpenSpec
# skills, because the harness reads them (design D4 of add-mistral-vibe-harness).
OPENSPEC_EXTRA_FOLDERS = {"mistral-vibe": (".agents/skills",)}
```

and change the OpenSpec part of `skill_problems()` to check, for each required skill, the declared folder and then the extra folders, in that order:

```python
    folders = (folder,) + OPENSPEC_EXTRA_FOLDERS.get(harness, ())
    missing = [name for name in OPENSPEC_SKILLS.get(role, ())
               if not any((root / place / name / "SKILL.md").is_file() for place in folders)]
    if missing:
        raise Refusal("the %s needs the OpenSpec skill%s %s in %s, which %s missing. Install "
                      "the OpenSpec skills for this harness, for example with `openspec init`. "
                      "Nothing was registered."
                      % (role, "s" if len(missing) > 1 else "", " and ".join(missing),
                         " or ".join(str(root / place) for place in folders),
                         "are" if len(missing) > 1 else "is"))
```

With one folder, `" or ".join()` gives the same text as today, so the other six harnesses keep their exact refusal. A Mistral Vibe archiver with neither skill gets, for example: `the archiver needs the OpenSpec skills openspec-sync-specs and openspec-archive-change in <root>/.vibe/skills or <root>/.agents/skills, which are missing. Install the OpenSpec skills for this harness, for example with `openspec init`. Nothing was registered.`

- Each skill is accepted on its own, so a skill in `.vibe/skills/` and another in `.agents/skills/` together satisfy the planner or the archiver. That matches what Vibe loads, since it reads both folders and deduplicates names.
- `is_file()` follows links, so a linked OpenSpec skill keeps counting, as `test_linked_openspec_skills` expects today.
- The bbrelay freshness check above it stays on the declared folder only (`.vibe/skills/` for Vibe). `init` writes the same text to all four folders, and the check matches how Rovo Dev is handled, where `.agents/skills/` is not checked either.

Alternatives considered:

- A new profile field, such as a tuple of folders in `skills`. Rejected: `skills` is the folder that the README's `## Harnesses` table and the freshness check use, and a new field for every profile would raise the same question for Rovo Dev, which this change leaves alone. The profile keeps the confirmed fields.
- Accepting `.agents/skills/` for every harness. Rejected: Claude Code does not read that folder, and the change would alter the pinned behavior of the other harnesses (`test_skills_in_another_folder_do_not_count`).

### D5. Unchanged paths

`harness_timeout()`, `wait_command()`, `wait_instruction()`, `skill_invocation()`, `invocation_lines()`, `role_card()`, `command_join()` and `command_wait()` read the profile and need no change: a Mistral Vibe `wait` without `--timeout` defaults to 290, and `init` prints `  Mistral Vibe: /bbrelay-coordinator, /bbrelay-planner, /bbrelay-runner, /bbrelay-verifier, /bbrelay-archiver` and `  Mistral Vibe: /bbrelay-leave`. The `--harness` help and the unidentified-harness refusal list `mistral-vibe` through `HARNESSES`.

### D6. Unit tests

- `tests/support.py`: add `"VIBE_SESSION"` to `HARNESS_VARIABLES`, so that `clean_environment()` drops it and a suite run from inside a Vibe session still sees no harness. `VIBE_HOME` is not an identifier and stays.
- `tests/test_harness.py`: add `"mistral-vibe"` to `IDS` and rename `test_profiles_cover_the_six_harnesses` to `test_profiles_cover_the_seven_harnesses`; assert identification by `VIBE_SESSION=1`, `claude-code` with both `AI_AGENT=claude-code_2-1-352_agent` and `VIBE_SESSION=1`, a refusal with only `VIBE_HOME` set, and the value of `OWN_VARIABLE_ORDER`; add `test_mistral_vibe_session_joins` (the command with `--timeout 290`, "in the foreground", "`timeout_seconds` set to 300", "It returns before that limit.", `tools.process.start` and "does not notify you when a background process exits"); extend `test_wait_default_timeout_follows_the_profile` (260 for `rovodev`, 290 for `mistral-vibe`, else 3600) and `test_profiles_hold_the_q1_values` (`.vibe/skills/`, `/bbrelay-runner`); add a test that the `mistral-vibe` profile equals D2 field by field; add a test that, for every harness, `re.search(r"`(bbrelay wait [^`]*)`", <join output>).group(1)` equals `wait_command(<harness>, <role>, <token>)`.
- `tests/test_skill_install.py`: 36 becomes 48, the leave skill counts become 8 written and 40 current, the earlier-release upgrade becomes 4 written and 44 current, and one modified copy becomes 47 removed and 1 kept; the root listing becomes `.agents`, `.bbrelay`, `.claude`, `.rovodev`, `.vibe`; the folder loops and the invocation and leave hints include Mistral Vibe; add tests for a workspace without `.vibe/` (12 written, 36 current), a deleted `.vibe/skills/` copy in `skills status`, the `init` summary line naming `.vibe/skills/`, every scenario of "OpenSpec skills of a Mistral Vibe session", and the two freshness cases (an outdated `.vibe/skills/` copy refuses and names `.vibe/skills`; a modified `.agents/skills/` copy does not block a Vibe `join`).
- `tests/test_readme.py`: check that each harness name starts a row in the group setup table and in the leave table, that the `bbrelay init` section names every folder of `SKILL_FOLDERS`, that the `bbrelay join` section names every id, that the `bbrelay wait` section names 290 for Mistral Vibe, and that `### Extra setup` holds "Trust the workspace in each Mistral Vibe session".
- `tests/test_roles.py`, `tests/test_cycle.py` and `tests/test_skills.py`: add `"mistral-vibe"` to the harness loops of the `join` wait instruction, the `assign` and `report` wait instructions, and the worker and coordinator role cards.
- `tests/test_skill_paths.py` and `tests/test_group.py` need no edit: the first follows `SKILL_FOLDERS`, and the group simulation keeps its five harnesses, since D6's regex test covers the seventh.

### D7. Documentation

- `README.md`:
  - `## Setting up a group`: step 3 also says to trust the workspace in each Mistral Vibe session first, because Vibe reads project skills only in a trusted workspace; the role skill table gains `| Mistral Vibe | `/bbrelay-coordinator` | `/bbrelay-planner` | `/bbrelay-runner` | `/bbrelay-verifier` | `/bbrelay-archiver` |` after Rovo Dev; step 1 adds that a Mistral Vibe worker's OpenSpec skills count in `.vibe/skills/` or `.agents/skills/`.
  - `### Leaving a role`: the table gains `| Mistral Vibe | `/bbrelay-leave` |`.
  - `### bbrelay init`: "written to four folders", with `.agents/skills/` read by Codex CLI, OpenCode, Pi, Antigravity CLI, Rovo Dev and Mistral Vibe, and a fourth item "`.vibe/skills/` for Mistral Vibe".
  - `### bbrelay join`: the supported ids end with `rovodev` and `mistral-vibe`; the OpenSpec sentence notes the two folders of a Mistral Vibe worker.
  - `### bbrelay wait`: `--timeout` defaults to 3600 seconds, 260 for Rovo Dev, or 290 for Mistral Vibe.
  - `### bbrelay skills status`: "in the four skill folders".
  - `## Harnesses`: "seven agent harnesses"; the row `| Mistral Vibe | `mistral-vibe` | `VIBE_SESSION` | `.vibe/skills/` | `/bbrelay-<role>` | Foreground within a tool limit | 290 |`; a sentence that Mistral Vibe also reads `.agents/skills/`, where `join` also accepts its OpenSpec skills.
  - `### Wait instructions`: `- **Mistral Vibe:** ` followed by D2's text with `<role>` and `<token>`, each code span on one line.
  - `### Extra setup`: `- **Mistral Vibe:** ` followed by D2's setup text.
- `CHANGELOG.md`, under `## [Unreleased]`: in `### Added`, Mistral Vibe support (the id, `VIBE_SESSION`, `.vibe/skills/`, `/<skill>`, the foreground wait with `--timeout 290` under `timeout_seconds` 300, trusting the workspace, and the OpenSpec skills accepted from `.vibe/skills/` or `.agents/skills/`); in `### Changed`, that `init`, `skills status` and `skills remove` cover `.vibe/skills/` as a fourth folder, and that after updating, `bbrelay init` adds it. No other section changes.
- `docs/validation.md`: a `## add-mistral-vibe-harness` section above `## add-working-heartbeat-and-stale-detection`, with the D1 spike as the source of the profile values and an `### Integration (<date>)` table of every check.

### D8. Test environment and checks

- Every host test run uses a fresh private `TMPDIR` under `/tmp` (`T=$(mktemp -d /tmp/bbrelay-tests.XXXXXX)`), never below the workspace's `.scratch/`, because `test_no_board` walks upwards from `TMPDIR` and would find the workspace's own `.bbrelay/`. Remove `"$T"` afterwards. Run Python with `-B` and check that no `__pycache__` remains.
- Never run `bbrelay init` at the workspace root, and never touch the workspace's `.bbrelay/` or its skill copies: `init` there would create `.vibe/skills/` in the workspace.
- Python 3.9: the cached Rocky Linux 9 image `459155a169a0` with `podman run --rm --network=none --pull=never --read-only`, the checkout bind-mounted read-only at its own path and a private `/work` tmpfs: `compile()` every touched Python file, the focused test modules, and the full suite with `TMPDIR=/work`. Run at most two containers at once.
- Packaging: `python3 -I -B tools/pack.py --check-tag "v$(cat VERSION)"`, and a double deterministic `tools/pack.py --output` dry run into two fresh private directories with `sha256sum -c SHA256SUMS`, `cmp` of both archives and both `SHA256SUMS`, and `python3 -I -B .github/scripts/privacy.py files` on the archive and `SHA256SUMS`.
- Static checks: `git diff --check main`, the CI CRLF scan, `git diff --exit-code main -- VERSION share/`, `grep -n '^BOARD_FORMAT = 1$' bin/bbrelay`, an `ast.literal_eval` comparison showing `RELEASED_FINGERPRINTS` unchanged against `main`, and a Markdown link, anchor and table-width check on `README.md`, `CHANGELOG.md` and `docs/validation.md`.
- `openspec validate add-mistral-vibe-harness --strict` and `openspec validate --all --strict`.
- `python3 -I -B .github/scripts/privacy.py staged` before each commit, and `python3 -I -B .github/scripts/privacy.py check --ref HEAD` after the commits.

## Risks / Trade-offs

- [R1] Which copy Vibe loads when `.vibe/skills/` and `.agents/skills/` hold different texts of the same bbrelay skill is unmeasured, and `join` checks only `.vibe/skills/`. → `init` writes the same text to both folders, `skills status` lists both, and Rovo Dev has the same shape today. A stale `.agents/skills/` copy only arises from a manual edit, and `skills status` reports it.
- [R2] A model that keeps the bash tool's default `timeout_seconds` of 120 has `wait` killed with `SIGKILL` before it returns. → The instruction names 300 in every `join`, `assign`, `report` and role card. `wait` keeps no state besides the heartbeat, so a killed `wait` leaves the board as it was, and running the same command again is safe.
- [R3] `VIBE_SESSION` is inherited by every process a Vibe shell starts, so another harness launched from it could be taken for Vibe. → Harnesses that set `AI_AGENT` are identified first, Codex CLI, Antigravity CLI and Rovo Dev come before Vibe in `OWN_VARIABLE_ORDER`, and `--harness` overrides the detection.
- [R4] An untrusted Vibe workspace does not show `/bbrelay-<role>`. → The profile's setup text, `init`'s setup steps in the README and `### Extra setup` say to trust the workspace first.
- [R5] Every workspace gets a `.vibe/skills/` folder at the next `init`, whether or not it runs Vibe. → The same trade-off as `.rovodev/skills/`: a predictable set of copies that `skills remove` removes with the rest.
- [R6] Real Vibe compliance with a foreground `wait` is not provable by unit tests. → The tests pin every text, the spike measured the tool limits, and a later live group run with a Vibe worker confirms it.

## Migration Plan

No board migration: `VERSION` stays `0.3.0` and `BOARD_FORMAT` stays `1`. When a release ships this change, operators follow "Upgrades" in `README.md`: removing `.bbrelay/` and running `bbrelay init` writes the 12 files of `.vibe/skills/` and leaves the 36 existing copies unchanged. To roll back, run `bbrelay skills remove` with the newer CLI before installing an earlier release, whose `skills remove` does not know `.vibe/skills/`, or delete `.vibe/skills/bbrelay-*` by hand.

## Open Questions

- Which copy does Vibe load when the same skill differs between `.vibe/skills/` and `.agents/skills/`? The answer changes neither the specs nor the tasks (R1); a later session can record it in `docs/validation.md`.
