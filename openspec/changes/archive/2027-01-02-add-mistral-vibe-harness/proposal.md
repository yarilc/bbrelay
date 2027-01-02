# Proposal

## Why

The `hull-jasper` sandbox ships Mistral Vibe (`mistral-vibe` 3.2.10), but bbrelay knows only six harnesses: a Vibe session cannot be identified by `join`, gets no wait instruction that fits Vibe's 300-second foreground tool limit, and finds no bbrelay skills in `.vibe/skills/`. A spike in a real `hull-jasper` session on 2027-01-02 measured what bbrelay needs to support it.

## What Changes

- `bin/bbrelay` gains a seventh harness profile, `mistral-vibe` ("Mistral Vibe"), identified by its own variable `VIBE_SESSION` (it sets no `AI_AGENT`, and `VIBE_HOME` is not an identifier), reading bbrelay skills from `.vibe/skills/`, invoked as `/<skill>`, and waiting in the foreground within a tool limit: `bbrelay wait --timeout 290` with the bash tool's `timeout_seconds` set to 300, never in a background process, since Vibe does not notify the agent when one exits. Its extra setup is to trust the workspace. `mistral-vibe` joins `OWN_VARIABLE_ORDER` after `rovodev`, among the harnesses that set no `AI_AGENT`.
- `SKILL_FOLDERS` gains `.vibe/skills`: `bbrelay init` writes the six bbrelay skills to four folders (48 files), still as regular files and without creating `.codex/`, `.opencode/` or `.pi/`; `bbrelay skills status` and `bbrelay skills remove` cover the four folders.
- `join` keeps checking bbrelay skill freshness only in the harness's declared folder (`.vibe/skills/` for `mistral-vibe`). For `mistral-vibe` only, it accepts each required OpenSpec skill from `.vibe/skills/` or `.agents/skills/`, since Vibe reads both folders; when a skill is in neither, it refuses with exit code 2 and names the missing skills and both folders. The other six harnesses keep their single-folder check and their exact messages.
- `README.md` (seven harnesses, the group setup and leave tables, `init`'s four folders, `## Harnesses`, `### Wait instructions`, `### Extra setup`), `CHANGELOG.md` (`## [Unreleased]`), `docs/validation.md`, and the unit tests follow. `tests/support.py` strips `VIBE_SESSION` from the test environment.
- Unchanged: `VERSION` stays `0.3.0`, `BOARD_FORMAT` stays `1`, Python 3.9+ with the standard library only, every file in `share/bbrelay/skills/` and `RELEASED_FINGERPRINTS`, the six existing harness profiles, `OPENSPEC_SKILLS`, the board layout and message format. No release in this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-board`: "Harness identification" lists `mistral-vibe` among the supported ids and covers `VIBE_SESSION`; "Wait instruction per harness" adds the Mistral Vibe instruction.
- `bbrelay-skills`: "Installation as copies" and "Skill status and removal" cover four folders and 48 files; "Required OpenSpec skills" accepts a `mistral-vibe` worker's OpenSpec skills from `.vibe/skills/` or `.agents/skills/`; "Invocation instructions per harness" shows Mistral Vibe's `/<skill>` invocations; "Root of the skill commands" counts 48 copies.

## Impact

- Code: `bin/bbrelay` (`HARNESSES`, `OWN_VARIABLE_ORDER`, `SKILL_FOLDERS`, a new mapping of extra OpenSpec skill folders, and `skill_problems()`). No change to `VERSION`, `BOARD_FORMAT`, the board, messages, the cycle, the Git checks, role cards, `ROLE_CONTRACTS` or `OPENSPEC_SKILLS`.
- Skills: none change, so `tools/fingerprints.py` adds nothing. Workspaces get a new `.vibe/skills/` folder at the next `bbrelay init`.
- Tests: `tests/support.py`, `tests/test_harness.py`, `tests/test_skill_install.py`, `tests/test_readme.py`, `tests/test_roles.py`, `tests/test_skill_paths.py` (through `SKILL_FOLDERS`), and possibly `tests/test_skills.py` where it counts folders or harnesses.
- Docs: `README.md`, `CHANGELOG.md`, `docs/validation.md`.
- Operators: after updating to a release that ships this change and running `bbrelay init`, the workspace has `.vibe/skills/`; `bbrelay skills remove` with an earlier release does not know that folder, so removing the skills before a downgrade takes the newer CLI.
- No new dependency, and no release in this change.
