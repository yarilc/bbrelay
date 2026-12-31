# Proposal

## Why

Release 0.3.0 added `bbrelay-leave`. Since then the CLI installs six bbrelay skills, the five role skills and `bbrelay-leave`. Yet `README.md`, the CLI's `--help`, `tools/fingerprints.py`, `AGENTS.md` and some test docstrings still describe all of them as "the role skills", and one step even says "the five role skills". The documents and specs also disagree with the code in several places:

- `AGENTS.md` points at the retired `../hull-core` checkout.
- No document says that the skill commands honor `BBRELAY_ROOT`.
- The `No board` scenario contradicts its own requirement.
- The exit code lists leave out `130`.
- The release steps leave out the `README.md` version references that `tests/test_readme.py` enforces.

## What Changes

- **`README.md`:**
  - "Quick start", "Setting up a group" step 2 and the paragraph on invocation say "bbrelay skills" where the text covers all six, and "role skill" where it covers only the five.
  - The introduction of "Commands" and the `bbrelay skills status` section state that the skill commands use `BBRELAY_ROOT`, then a `.bbrelay/` found from the current directory upwards, then the current directory.
  - "Exit codes" lists `130`.
  - "Releasing" step 1 names the version references of `README.md`, and step 2 says "bbrelay skills".
- **`bin/bbrelay`:**
  - The `--help` summaries of `init`, `skills`, `skills status` and `skills remove` say "bbrelay skills".
  - `EXIT_CODES_HELP` lists `130`.
  - The refusal of an invalid unit name says the name is the unit's OpenSpec change "when it has one".
  - No behavior, board format or fingerprint changes.
- **`tools/fingerprints.py`:** the docstring and the "already holds" line say "bbrelay skill".
- **`AGENTS.md`:**
  - The layout and fingerprint bullets say "bbrelay skills".
  - The hook removal command names `../hull/.github/scripts/privacy.py`.
  - Release step 1 names the `README.md` version references.
- **Tests:**
  - `tests/test_readme.py` reads multi-digit exit codes and expects `130`.
  - New tests cover `BBRELAY_ROOT` for `skills status` and `skills remove`.
  - Docstrings, messages and one test name in `tests/test_skills.py`, `tests/test_skill_install.py`, `tests/test_skill_paths.py` and `tests/test_fingerprints.py` say "bbrelay skills" where they cover all six.
- **Release files:** `CHANGELOG.md` gets `### Changed` and `### Fixed` bullets under `## [Unreleased]`, and `docs/validation.md` gets this change's record.
- **Unchanged:** `VERSION` stays `0.3.0`. `share/bbrelay/skills/`, `RELEASED_FINGERPRINTS`, `BOARD_FORMAT` and the workspace's `.bbrelay/` board are not touched.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-board`: the `No board` scenario of "Board discovery" excludes `skills status` and `skills remove`, as the requirement does.
- `bbrelay-skills`: "Skill status and removal" states that the skill commands use `BBRELAY_ROOT` first, then the upward search for `.bbrelay/`, then the current directory. New scenarios cover `BBRELAY_ROOT`.
- `bbrelay-release`:
  - "User documentation" requires the exit code lists of `README.md` and `bbrelay --help` to include `130`.
  - "Release verification documentation" requires the release steps to name the `README.md` version references.

## Impact

- Code: help strings, `EXIT_CODES_HELP` and one refusal message in `bin/bbrelay`; the docstring and one output line of `tools/fingerprints.py`. Commands behave and exit as before, and the skill files and their fingerprints stay as they are.
- Tests: `tests/test_readme.py`, `tests/test_skill_install.py`, `tests/test_skills.py`, `tests/test_skill_paths.py`, `tests/test_fingerprints.py`.
- Docs: `README.md`, `AGENTS.md`, `CHANGELOG.md`, `docs/validation.md`.
- No new dependency (Python 3.9 or later, standard library only), no board or message format change, no release. A live board created by `bbrelay 0.3.0` keeps working, because no skill file changes and `join` compares skill files only.
