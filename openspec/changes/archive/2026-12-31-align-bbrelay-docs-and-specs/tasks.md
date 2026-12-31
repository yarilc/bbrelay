# Tasks

Work on the branch `align-bbrelay-docs-and-specs`. Leave `VERSION` (`0.3.0`), `share/bbrelay/skills/`, `RELEASED_FINGERPRINTS`, `BOARD_FORMAT` and the workspace's own `.bbrelay/` board alone. Run every test with `TMPDIR` set to a new private `0700` directory under `/tmp`, made with `mktemp -d /tmp/bbrelay-tests.XXXXXX`, outside the workspace tree (design D8). Remove that directory and any `bin/__pycache__/` afterwards. Line numbers name passages on `main` at `b3bc7c6`; find each passage by its text.

## 1. Skill names

- [x] 1.1 Apply the `README.md` edits of design D1:
  - "Quick start";
  - "Setting up a group" step 2;
  - the invocation paragraph, and the "Each role skill" lead-in after it;
  - "Releasing" step 2.

  Keep the correct "role skill" uses that design D1 lists. Verify that `TMPDIR=… python3 -B -m unittest tests.test_readme -v` passes. Verify that `grep -n "install the role skills\|role skills load" README.md` prints nothing, and that each line `grep -n "five role skills" README.md` prints names them as part of the six bbrelay skills, with `bbrelay-leave`.
- [x] 1.2 In `bin/bbrelay`, change the `--help` summaries of `init`, `skills`, `skills status` and `skills remove` to the wording of design D1. Verify that `bin/bbrelay init --help`, `bin/bbrelay skills --help`, `bin/bbrelay skills status --help` and `bin/bbrelay skills remove --help` each print the new summary, and that `grep -n "role skill" bin/bbrelay` prints nothing. The invocation hint of `command_init`, which splits "role skill" over two lines, stays as it is.
- [x] 1.3 In `tools/fingerprints.py`, change the docstring and the "already holds" line to the wording of design D1. Verify that `python3 -I -B tools/fingerprints.py` prints `The fingerprint list already holds every bbrelay skill file; bin/bbrelay is unchanged.`, exits 0, and leaves `git diff --exit-code main -- bin/bbrelay` limited to the edits of this change.
- [x] 1.4 In `AGENTS.md`, change the layout bullet and the fingerprint bullet to the wording of design D1. Verify that `grep -n "role skill" AGENTS.md` prints only the layout bullet, which names the five role skills as part of the bbrelay skills.
- [x] 1.5 In the tests, update to the wording of design D1:
  - the docstrings of `tests/test_skills.py`, `tests/test_skill_install.py` and `tests/test_skill_paths.py`;
  - the failure message in `tests/test_fingerprints.py`;
  - the name of `test_list_keys_are_role_skill_files`, which becomes `test_list_keys_are_bbrelay_skill_files`.

  Verify that `TMPDIR=… python3 -B -m unittest tests.test_skills tests.test_skill_install tests.test_skill_paths tests.test_fingerprints -v` passes and lists `test_list_keys_are_bbrelay_skill_files`.
- [x] 1.6 Leave `openspec/specs/bbrelay-skills/spec.md` lines 184 and 199 unchanged (design D2). Verify that `git diff --exit-code main -- openspec/specs/` exits 0 before archive.

## 2. Skill command root

- [x] 2.1 Add the three tests of design D3 to the status and removal tests in `tests/test_skill_install.py`. Set `BBRELAY_ROOT` through `clean_environment(BBRELAY_ROOT=...)`. Verify that `TMPDIR=… python3 -B -m unittest tests.test_skill_install -v` passes on the unchanged `bin/bbrelay`, and record that they pin existing behavior.
- [x] 2.2 In `README.md`, rewrite the introduction of `## Commands` (lines 215-221) and the closing sentence of the `bbrelay skills status` section (lines 414-415) as design D3 words them. Keep each code span on one line. Verify that `TMPDIR=… python3 -B -m unittest tests.test_readme -v` passes, and that the text matches `find_root()` and the requirement "Root of the skill commands" in this change's `bbrelay-skills` delta.

## 3. Exit codes, release steps and small fixes

- [x] 3.1 Red: in `tests/test_readme.py`, change `EXIT_ROW`, the help pattern and the expected list as design D4 says. Verify that `TMPDIR=… python3 -B -m unittest tests.test_readme -v` fails only in `test_exit_codes_match_the_cli`, because `130` is missing.
- [x] 3.2 Green: add `130` to `EXIT_CODES_HELP` in `bin/bbrelay` and to `## Exit codes` in `README.md`, as design D4 says. Verify that `tests.test_readme` passes, and that `bin/bbrelay --help` and `bin/bbrelay wait --help` end with the six codes.
- [x] 3.3 Red: add "`README.md`" to the steps that `test_release_names_match_version` expects in "Releasing" (design D5). Verify that it fails. Green: change step 1 of "Releasing" in `README.md` and step 1 of "Releases" in `AGENTS.md` as design D5 says. Verify that `tests.test_readme` passes.
- [x] 3.4 Red: in `test_invalid_or_duplicate_name` of `tests/test_units.py`, assert that the refusal of `Add_Foo` says "the name of the unit's OpenSpec change when it has one". Verify that `TMPDIR=… python3 -B -m unittest tests.test_units -v` fails there. Green: change the unit-name refusal in `command_unit_add` and the hook removal sentence in `AGENTS.md` as design D6 says. Verify these four things:
  - `tests.test_units` passes, and the test still finds the board unchanged;
  - `grep -n "hull-core" AGENTS.md` prints only the "formerly `hull-core`" mention;
  - `test -f ../hull/.github/scripts/privacy.py` succeeds;
  - `python3 -I ../hull/.github/scripts/privacy.py hooks --help` lists `remove`.

## 4. Changelog and integration

- [x] 4.1 Add the `### Changed` and `### Fixed` bullets of design D7 under `## [Unreleased]` in `CHANGELOG.md`. Verify that `python3 -I -B tools/pack.py --check-tag "v$(cat VERSION)"` exits 0, and that `git diff main -- CHANGELOG.md` touches only `## [Unreleased]`.
- [x] 4.2 Run the full suite on the host with `TMPDIR="$(mktemp -d /tmp/bbrelay-tests.XXXXXX)" python3 -B -m unittest -v` from the repository root. Verify `OK` with 0 failures and 0 errors, and record the test and skip counts.
- [x] 4.3 Where a Python 3.9 image is available, run the compile of `bin/bbrelay`, `tools/fingerprints.py` and the changed tests and the full suite in it, as the v0.3.0 record did. Use `podman run --rm --network=none --read-only` with the checkout bind-mounted read-only at its own path. Verify that both end `OK`, and record the skips with their reasons. Without such an image, record the check as unavailable; CI runs Python 3.9 after a push.
- [x] 4.4 Run these checks, and verify that each exits 0 or reports nothing:
  - `git diff --check main`;
  - the CRLF scan of `git ls-files -z`;
  - `git diff --exit-code main -- VERSION share/`;
  - a Markdown check of `README.md`, `AGENTS.md`, `CHANGELOG.md` and `docs/validation.md`, for relative links and anchors and for GFM table rows whose cell count differs from the header.
- [x] 4.5 Run `openspec validate align-bbrelay-docs-and-specs --strict` and `openspec validate --all --strict`. Verify that both exit 0 with 0 errors and 0 warnings.
- [x] 4.6 Add a `## align-bbrelay-docs-and-specs` section above `## Release v0.3.0` in `docs/validation.md`. It holds an `### Integration (<date>)` table: every check of groups 1 to 4 with its result, the red and green runs of tasks 3.1 to 3.4, the pass-before-and-after note of task 2.1, and each unavailable check with its reason. Name the environment, and write no workstation path. Verify that the Markdown check of task 4.4 still passes.
- [x] 4.7 Before each commit, run `python3 -I -B .github/scripts/privacy.py staged`. After the last commit, run `python3 -I -B .github/scripts/privacy.py check --ref HEAD` and `python3 -I .github/scripts/privacy.py check --ref align-bbrelay-docs-and-specs`. Verify that each exits 0, and record the results.

## Workflow follow-up

- The verifier checks the branch. The archiver syncs the deltas into `openspec/specs/`, archives the change and merges with `--no-ff` locally. Nothing is pushed until the maintainer asks.
- After a push, the hosted CI runs the suite on Python 3.9 and 3.12.
- No release follows: `VERSION` stays `0.3.0`, and the `## [Unreleased]` notes ship with the next release when the maintainer asks.
