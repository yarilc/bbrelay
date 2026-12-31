# Design

## Context

See `proposal.md` for the motivation. Every finding was checked against `main` at `b3bc7c6`. The line numbers below are those of that commit. The implementer finds each passage by its text, because earlier edits move the lines.

| Finding | Evidence on `main` |
| --- | --- |
| Six bbrelay skills | `bin/bbrelay:888`: `SKILL_NAMES = ROLE_SKILLS + (LEAVE_SKILL,)`. The runtime output says "bbrelay skills" (`bin/bbrelay:1093`, `1396`, `2157`, `2193`), as `CHANGELOG.md:38-39` records for 0.3.0 |
| Stale "role skills" covering all six | `README.md:81`, `112-113` ("the five role skills"), `136-137`; `README.md:600-602`; `bin/bbrelay:2215-2216`, `2303`, `2308`, `2310`; `tools/fingerprints.py:2`, `4`, `66`; `AGENTS.md:20`, `36`; the docstrings of `tests/test_skills.py`, `tests/test_skill_install.py`, `tests/test_skill_paths.py`; `tests/test_fingerprints.py:55` and the test name at line 73 |
| Correct "role skill" uses, kept | `README.md:30`, `88`, `117`, `183`, `229-231`, `249`, the harness table column at `494`; `bin/bbrelay:1401`; the role contract list after `README.md:140`, whose lead-in becomes "Each role skill" |
| Skill command root | `find_root()`, `bin/bbrelay:2141-2150`. A non-empty `BBRELAY_ROOT` is returned as given, with no board check. Otherwise the nearest directory, from the current one upwards, that holds a `.bbrelay/` directory is used, without reading `board.json`; failing that, the current directory. `find_board()` (`bin/bbrelay:273-295`) instead refuses a `BBRELAY_ROOT` without `board.json` |
| Root undocumented | `README.md:215-221` and `414-415`, and the "Skill status and removal" requirement, name only the board's root and the current directory. No test sets `BBRELAY_ROOT` for a skill command: `tests/test_board.py:50-63` covers `status` only |
| `No board` scenario | `openspec/specs/bbrelay-board/spec.md:21` excludes `init`, `skills status` and `skills remove`; the scenario at line 28 excludes only `init` |
| Exit code `130` | `main()`, `bin/bbrelay:2326-2327`, returns 130 on `KeyboardInterrupt` for every command; `README.md:386` already gives it for `log --follow`. `EXIT_CODES_HELP` (`bin/bbrelay:41-47`) and `## Exit codes` (`README.md:572-580`) stop at 4. `tests/test_readme.py:16` and `138-142` match only one digit and expect `0` to `4` |
| Release steps | `README.md:598-599` and `AGENTS.md:69` name `VERSION`, `bin/bbrelay` and `CHANGELOG.md`. `test_release_names_match_version` (`tests/test_readme.py:105-122`) fails unless every tag, archive and folder name in `README.md` equals `VERSION`. `README.md:14` also states the version |
| Unit name refusal | `bin/bbrelay:1634-1636`: "the name is also the runner's branch and the OpenSpec change". `README.md:336-338`: "and the name of the unit's OpenSpec change when it has one". No test asserts the refusal's wording |
| Hook removal path | `AGENTS.md:62-64` runs `../hull-core/.github/scripts/privacy.py`. That checkout no longer exists; `../hull/.github/scripts/privacy.py` does. Since the hooks were introduced (hull commit `a3797731`), its `hooks remove` reads the manifest `hull-privacy.json` and removes the hook files that the manifest records and that still match. So it also removes hooks that a `hull-core` checkout installed. The bbrelay script writes `bbrelay-privacy.json` |

The workspace's live board runs on the installed `bbrelay 0.3.0`. `join` compares each installed skill copy with the `share/bbrelay/skills/` of the CLI that runs it. A board refuses a CLI of another version. So the live board stays undisturbed as long as `VERSION` and every file under `share/bbrelay/skills/` stay unchanged.

## Goals / Non-Goals

**Goals:**

- Make every user-facing text say "bbrelay skills" when it covers all six, and "role skills" when it covers only the five.
- State the skill commands' root rule, with tests for `BBRELAY_ROOT`.
- List exit code `130` wherever the exit codes are listed, and have the README test check it.
- Make the release steps name every version reference that the tests enforce.
- Keep `openspec validate --all --strict` passing.

**Non-Goals:**

- Changing behavior: no exit code, refusal condition, root rule or board format changes.
- Changing `VERSION`, any file under `share/bbrelay/skills/`, `RELEASED_FINGERPRINTS` or `BOARD_FORMAT`.
- Rewriting history: released `CHANGELOG.md` sections, earlier entries of `docs/validation.md` and archived changes keep their wording.
- Making `find_root()` check that `BBRELAY_ROOT` holds a board.
- Touching the workspace's `.bbrelay/`.

## Decisions

### D1. Two names, each for its own set

"bbrelay skills" names the six skills that `init` installs; "role skills" names the five that bind a session to a role. Each stale passage gets the name of the set it actually describes:

- **`README.md`:**
  - "Quick start": "install the bbrelay skills".
  - Step 2: "installs the six bbrelay skills, the five role skills and `bbrelay-leave`".
  - The invocation paragraph: "The bbrelay skills load only when the operator invokes them".
  - The next lead-in: "Each role skill states its role's contract".
  - Releasing step 2: "of the current bbrelay skills".
- **`bin/bbrelay` help:**
  - `init`: "create the board .bbrelay/ and install the bbrelay skills in the current directory".
  - `skills`: "show or remove the bbrelay skill copies in the workspace".
  - `skills status`: "list each bbrelay skill file as current, outdated, modified or missing".
  - `skills remove`: "delete the bbrelay skill files that match a bbrelay release, and keep the others", the README's wording.
- **`tools/fingerprints.py`:** "Add the fingerprints of the current bbrelay skills…", "every bbrelay skill file that bbrelay has shipped" and "The fingerprint list already holds every bbrelay skill file; … is unchanged."
- **`AGENTS.md`:**
  - Layout: "the bbrelay skills, the five role skills and `bbrelay-leave`, found from the CLI's own resolved path".
  - Fingerprint bullet: "After editing a bbrelay skill in `share/bbrelay/skills/`".
- **Tests:**
  - Docstrings: "the six bbrelay skills" in `tests/test_skills.py`, and "the bbrelay skills" in `tests/test_skill_install.py` and `tests/test_skill_paths.py`.
  - The failure message in `tests/test_fingerprints.py`: "bbrelay skill files without a released fingerprint".
  - Rename `test_list_keys_are_role_skill_files` to `test_list_keys_are_bbrelay_skill_files`, since its keys cover `bbrelay-leave` too. `test_removal_keeps_unrelated_files_in_a_role_skill` keeps its name: it tests the role skill `bbrelay-planner`.

No specification, document or record outside the archive cites the renamed test.

### D2. The two "of a role skill" scenario headers stay

Two scenario headers in `bbrelay-skills` say "of a role skill": "Front matter of a role skill" and "Codex metadata of a role skill". Their WHEN lines already say "each of the six bbrelay skills", so only the header is imprecise.

A probe on a scratch copy of the specs, with `openspec` 2.4.1, renamed one header in a MODIFIED block. `openspec validate --strict` reported an error: the block "omits scenario(s) the current spec still has", and archive refuses to drop them. The coordinator also asked for every existing header to stay. So the change keeps both headers and has no delta for "Skill front matter" or "Codex implicit invocation policy".

Alternatives, both rejected:

- REMOVED and ADDED under new names: this changes two requirements' identity for a word.
- A direct edit of the main spec: this bypasses the delta and the archive.

### D3. The root rule is its own requirement

The root rule, appended to "Skill status and removal", would take that description past 500 characters. It becomes the ADDED requirement "Root of the skill commands", which the MODIFIED requirement refers to by name. The rule states what `find_root()` does today:

1. a non-empty `BBRELAY_ROOT`, used as given, with or without a board;
2. else the nearest `.bbrelay/` from the current directory upwards, of any version;
3. else the current directory.

`README.md` states the same in two places:

- **Introduction of "Commands":** "The two skill commands neither read nor change the board: they work on the directory that `BBRELAY_ROOT` names, or else on the workspace root of a board of any bbrelay version found from the current directory upwards, or else on the current directory."
- **`bbrelay skills status` section:** the closing sentence names `BBRELAY_ROOT` first in the same way.

Each code span stays on one line, as `tests/test_readme.py` reads them.

New tests in `tests/test_skill_install.py`:

- `test_status_uses_bbrelay_root_before_the_upward_search` runs `skills status` below a second workspace, which has its own `init`, with `BBRELAY_ROOT` naming the first root. It expects `bbrelay skills in <first root>:` and `36 current.`
- `test_removal_uses_bbrelay_root` runs `skills remove` outside the root. It expects `36 bbrelay skill files removed, 0 kept.`, no `bbrelay-*` folder left in the root, and the root's board and the directory it ran in unchanged.
- `test_status_with_bbrelay_root_without_a_board` expects exit 0, `36 missing.` and no new file.

They pass on `main` as it is, because they pin existing behavior. The record says so.

### D4. Exit code 130 for every command

`main()` maps `KeyboardInterrupt` to 130 for every command. `EXIT_CODES_HELP` adds the line `130  interrupted with Ctrl-C`, and its rows align their text in one column after the code. `README.md` adds the row `| 130 | Interrupted with Ctrl-C, without a traceback. |` after the row for 4. In `tests/test_readme.py`:

- `EXIT_ROW` becomes `(?m)^\| ([0-9]+) \|`;
- the help pattern becomes `(?m)^  ([0-9]+) +\S`;
- the expected list, compared as integers, is `0, 1, 2, 3, 4, 130`.

`BrokenPipeError` keeps exit 1, which the table already calls an internal error. That is a separate question and stays out of scope.

### D5. The release steps name the README

`README.md` "Releasing" step 1 and `AGENTS.md` "Releases" step 1 become: update `VERSION`, the `VERSION` constant in `bin/bbrelay`, `CHANGELOG.md`, and in `README.md` the version in its introduction and the tag, archive and folder names in "Installation". `test_release_names_match_version` adds "`README.md`" to the steps it expects in "Releasing".

### D6. Small wording fixes

- **Unit-name refusal:** it becomes "the name is also the runner's branch, and the name of the unit's OpenSpec change when it has one. Nothing was written." The pattern and the exit code stay.
- **`AGENTS.md` hooks:** "A clone that still has hooks from the `hull` monorepo, formerly `hull-core`, installed runs `python3 -I ../hull/.github/scripts/privacy.py hooks remove` first, because the installer refuses hook files it does not own."

### D7. Changelog and record

`CHANGELOG.md` gets two sections under `## [Unreleased]`:

- `### Changed`: the `--help` summaries of `init` and `skills` say "bbrelay skills", the exit code list names 130, and the unit-name refusal says "when it has one".
- `### Fixed`: `README.md` names `BBRELAY_ROOT` for the skill commands, lists exit code 130 and says "bbrelay skills" for the six, and the release steps name `README.md`.

No version is released. `docs/validation.md` gets a `## align-bbrelay-docs-and-specs` section above `## Release v0.3.0`.

### D8. Test storage

`test_no_board` walks up from the test's temporary directory. Below the workspace it would find the workspace's `.bbrelay/`. The unit brief also reports that `/hull-scratch` fails `shutil.copy2` with `EACCES` on extended attributes. So every run of the suite sets `TMPDIR` to a new private `0700` directory under `/tmp`, removes it afterwards, and removes any `bin/__pycache__/` that the `-I` subprocesses leave.

## Risks / Trade-offs

- [A skill file changes by mistake, so the live board's sessions fail `join`] → `git diff --exit-code main -- VERSION share/` must exit 0, and `python3 -I -B tools/fingerprints.py` must report the list unchanged.
- [A help change breaks a test that reads help text] → `tests/test_readme.py` reads only command and option names and the exit codes, and the full suite runs.
- [New README text splits a code span over two lines and the README test misses a command] → Keep each code span on one line, and run `tests.test_readme`.
- [The root tests pass on `main` too, so they show no red phase] → They pin documented behavior. The record states that they pass before and after.
