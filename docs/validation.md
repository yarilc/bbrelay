# Validation record

Each check that a change ran, with its result, or as unavailable with the
reason. Newer entries come first within each change.

## Release v0.4.0

### Publication (2027-01-02)

| Check | Result |
| --- | --- |
| Hosted CI run `53299314621` on `10c423e` (`main`) | `completed` / `success`: `checks`, `tests (Python 3.9)`, `tests (Python 3.12)` and `verify` all `success`. |
| Annotated tag `v0.4.0` (`429a01ba` -> `10c423e`) and hosted `Release` workflow run `53299983114` | `completed` / `success` across all 5 jobs: `verify / checks`, `verify / tests (Python 3.9)`, `verify / tests (Python 3.12)`, `verify / verify` and `release`. |
| Published GitHub Release `bbrelay v0.4.0` (`2027-01-02T12:55:46Z`) | Non-draft, non-prerelease. |
| Asset `bbrelay-0.4.0.tar` (143360 bytes) | SHA-256 `8be736e5bc43d6c5cdcccc28473b2c3c689bbb3cb058bced993c28f9fa6ee8d0`; byte-identical to the local deterministic packaging rebuild from tag `v0.4.0`. |
| Asset `SHA256SUMS` (84 bytes) | SHA-256 `a8b16cf9361aa5b4f76ba91c18bce2c62a5064bd04c62b83b308762fcb4c2384`; exact match for `8be736e5bc43d6c5cdcccc28473b2c3c689bbb3cb058bced993c28f9fa6ee8d0  bbrelay-0.4.0.tar`. |
| Build provenance attestation (`https://slsa.dev/provenance/v1`) | Present and verified via the GitHub attestations API for both subjects (`bbrelay-0.4.0.tar` and `SHA256SUMS`) with matching SHA-256 digests. |
| Release notes body | Exact byte-for-byte match with `tools/pack.py --extract-notes 0.4.0` (4038 bytes). |

### Preparation (2027-01-02)

Environment: Linux `aarch64`, host Python 3.11.2; Python 3.9.25 in the cached
Rocky Linux 9 image `459155a169a0` with `--network=none --pull=never
--read-only`, the checkout bind-mounted read-only at its own path and a
private `/work` tmpfs. Host test temporary directories and packaging
directories were private 0700 directories under `/tmp` (outside the workspace
board ancestry).

| Check | Result |
| --- | --- |
| `python3 -I -B tools/fingerprints.py` | Pass: `The fingerprint list already holds every bbrelay skill file; bin/bbrelay is unchanged.` (exit 0). |
| `python3 -I -B tools/pack.py --check-tag v0.4.0` | Pass (exit 0). |
| `python3 -I -B tools/pack.py --extract-notes 0.4.0` | Pass: printed the `0.4.0` body starting `### Added`, no `## ` heading, 4038 bytes, exit 0. |
| Double packaging dry run into two private `/tmp` directories with `sha256sum -c SHA256SUMS`, `cmp` and `privacy.py files` | Pass: both wrote `bbrelay-0.4.0.tar` (143360 bytes) with SHA-256 `8be736e5bc43d6c5cdcccc28473b2c3c689bbb3cb058bced993c28f9fa6ee8d0`; both `SHA256SUMS` files (84 bytes) had SHA-256 `a8b16cf9361aa5b4f76ba91c18bce2c62a5064bd04c62b83b308762fcb4c2384`; `sha256sum -c` reported `OK` on both; `cmp` of both archives and both `SHA256SUMS` exited 0; `tar -tvf` confirmed the `bbrelay-0.4.0/` layout with `LICENSE`, `bin/bbrelay` (`0755`) and all 12 skill files (`0644`); `python3 -I -B .github/scripts/privacy.py files <tar> <SHA256SUMS> <extracted-notes>` exited 0; both temporary directories removed. |
| Host `TMPDIR="$(mktemp -d /tmp/bbrelay-tests.XXXXXX)" PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v` | Pass: `Ran 336 tests in 134.439s`, `OK`, exit 0, 0 skipped; temporary `TMPDIR` removed and `find . -name __pycache__` printed nothing after removing `bin/__pycache__`. |
| Python 3.9.25 compile of `bin/bbrelay`, `tools/pack.py`, `tests/test_pack.py`, `tests/test_readme.py` and `tests/test_workflows.py` in image `459155a169a0` | Pass: `COMPILE_OK 5` (exit 0). |
| Python 3.9.25 `python3 -B -m unittest tests.test_pack tests.test_readme tests.test_workflows -v` in image `459155a169a0` | Pass: `Ran 39 tests in 2.244s`, `OK`, exit 0. |
| Python 3.9.25 `python3 -B -m unittest` in image `459155a169a0` | Pass: `Ran 336 tests in 110.063s`, `OK (skipped=31)`, exit 0 (30 skips because the image has no `git`, 1 root unreadable-file skip). |
| `git diff --check main` | Pass (exit 0). |
| CRLF scan of `git ls-files -z` | Pass: 118 tracked files scanned, 0 with CR or CRLF. |
| `git diff --exit-code main -- share/` | Pass (exit 0); `share/` unchanged. |
| `grep -n '^BOARD_FORMAT = 1$' bin/bbrelay` | Pass: matched at line 28. |
| `openspec validate --all --strict` | Pass: `4 passed, 0 failed (4 items)`, exit 0 (this unit has no OpenSpec change). |
| Markdown link, anchor and table check of `README.md`, `CHANGELOG.md` and `docs/validation.md` | Pass: `checked 3 files; problems 0`, exit 0. |
| `python3 -I -B .github/scripts/privacy.py staged` | Pass before each commit (exit 0). |
| `python3 -I -B .github/scripts/privacy.py check --ref HEAD` | Pass after the preparation commit (`112f675`) and before the record commit (exit 0); the post-record-commit result is in the runner's report. |

Release metadata changes: `VERSION`, `bin/bbrelay` (`VERSION = "0.4.0"`,
`BOARD_FORMAT = 1` unchanged), `CHANGELOG.md` (`## [0.4.0] - 2027-01-02`
above `0.3.0`, empty `## [Unreleased]` kept), and `README.md` release
references moved to `0.4.0`; `share/` bbrelay skills untouched.

Post-push follow-ups (not done in this unit): push `main`, verify the hosted
CI run, create and push annotated tag `v0.4.0` to trigger `release.yml`, and
verify the published release assets and their provenance attestations. The
tag is not created here; it goes on `main` after merge.

## add-mistral-vibe-harness

### Spike source (2027-01-02)

Profile values were measured in a real `hull-jasper` session running
`mistral-vibe` 3.2.10 on 2027-01-02 (design D1 of `add-mistral-vibe-harness`):
`VIBE_SESSION=1` injected by Vibe's bash tool (`AI_AGENT` unset; `VIBE_HOME`
also set outside interactive sessions so not an identifier), project skills
read from `.vibe/skills/` and `.agents/skills/` in a trusted workspace (with
`openspec init` for `vibe` writing to `.vibe/skills/`), `/<skill>` invocation,
foreground bash tool default timeout 120 s and hard maximum 300 s
(`timeout_seconds: 300`, `SIGKILL` on timeout), and no wake/notification on
`tools.process.start` background exit.

### Integration (2027-01-02)

Environment: Linux `aarch64`, host Python 3.11.2; Python 3.9.25 in the cached
Rocky Linux 9 image `459155a169a0` with `--network=none --pull=never
--read-only`, the checkout bind-mounted read-only at its own path and a
private `/work` tmpfs. Host test temporary directories were private 0700
directories under `/tmp`, outside the workspace tree (design D8), and were
removed afterwards; no `__pycache__` was left.

| Check | Result |
| --- | --- |
| 1.1 Red: `tests.test_skill_install`, `tests.test_skill_paths` against unchanged `bin/bbrelay` | Failed as expected: `Ran 35 tests`, `FAILED (failures=16, errors=3)` (only the updated and new 4-folder / 48-file / `.vibe/skills` tests failed); unrelated tests passed. |
| 1.2 Green: `tests.test_skill_install`, `tests.test_skill_paths`, `tests.test_fingerprints`, `tools/fingerprints.py`, `git diff main -- share/` after D3 (`SKILL_FOLDERS`) | Pass: `Ran 45 tests`, `OK`, 0 failures, 0 errors; `tools/fingerprints.py` reported `bin/bbrelay` unchanged; `share/` diff empty. |
| 1.3 `tests.test_readme` and `tools/pack.py --check-tag "v$(cat VERSION)"` after fourth-folder README and `CHANGELOG.md` updates | Pass: `Ran 10 tests`, `OK`; `pack.py --check-tag v0.3.0` exit 0. |
| 2.1 Red: `tests.test_harness`, `tests.test_roles`, `tests.test_cycle`, `tests.test_skills`, `tests.test_skill_install`, `tests.test_readme` against group 1 code | Failed as expected: `Ran 126 tests`, `FAILED (failures=13, errors=7)` (only the new and updated Mistral Vibe assertions failed); unrelated tests passed. |
| 2.2 Green: `tests.test_harness`, `tests.test_roles`, `tests.test_cycle`, `tests.test_skills`, `tests.test_skill_install`, `bin/bbrelay join --help` after D2 (`HARNESSES["mistral-vibe"]`, `OWN_VARIABLE_ORDER`) | Pass: `Ran 115 tests`, `OK`, 0 failures, 0 errors; `join --help` lists `mistral-vibe`. |
| 2.3 `tests.test_readme`, `tools/pack.py --check-tag "v$(cat VERSION)"`, `git diff main -- CHANGELOG.md` after harness README and `CHANGELOG.md` updates | Pass: `Ran 11 tests`, `OK`; `pack.py --check-tag v0.3.0` exit 0; `CHANGELOG.md` diff touches only `## [Unreleased]`. |
| 3.1 Red: `tests.test_skill_install` against group 2 code | Failed as expected: `Ran 38 tests`, `FAILED (failures=3)` (only the shared-folder, split-folder, and neither-folder Mistral Vibe OpenSpec tests failed); the other 4 new tests passed. |
| 3.2 Green: `tests.test_skill_install`, `tests.test_harness`, `tests.test_roles` after D4 (`OPENSPEC_EXTRA_FOLDERS`, `skill_problems()`) | Pass: `Ran 79 tests`, `OK`, 0 failures, 0 errors. |
| 3.3 `tests.test_readme` and `tools/pack.py --check-tag "v$(cat VERSION)"` after OpenSpec-folder README and `CHANGELOG.md` updates | Pass: `Ran 11 tests`, `OK`; `pack.py --check-tag v0.3.0` exit 0. |
| 4.1 Host `TMPDIR="$(mktemp -d /tmp/bbrelay-tests.XXXXXX)" PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v` | Pass: `Ran 336 tests in 139.392s`, `OK`, 0 failures, 0 errors, 0 skipped; temporary `TMPDIR` removed; `find . -name __pycache__` empty. |
| 4.2 Python 3.9.25 `compile()` of `bin/bbrelay`, `tools/fingerprints.py`, and all 7 edited test files in image `459155a169a0` | Pass: `COMPILE OK 9` (exit 0). |
| 4.2 Python 3.9.25 focused test modules and full `python3 -B -m unittest` in image `459155a169a0` with `TMPDIR=/work` | Pass: focused `Ran 133 tests in 29.797s`, `OK (skipped=2)`; full `Ran 336 tests in 111.591s`, `OK (skipped=31)` (30 `git` absent, 1 root unreadable-file test). |
| 4.3 `tools/pack.py --check-tag "v$(cat VERSION)"` and double deterministic `tools/pack.py --output` dry run, `sha256sum -c`, `cmp`, `privacy.py files` | Pass (exit 0): both archives and `SHA256SUMS` identical; `bbrelay-0.3.0.tar` SHA-256 `a63f64470aa49d09a80a7acb54074f5321c4015d436e38befbe155360fe9a4ea`; `privacy.py files` exit 0; both temporary directories removed. |
| 4.4 Static checks (`git diff --check main`, CI CRLF scan, `VERSION` and `share/` unchanged, `BOARD_FORMAT = 1`, `RELEASED_FINGERPRINTS` identical to `main`, Markdown link/anchor/table-width check) | Pass (exit 0): 0 diff whitespace errors, 0 CRLF files, `VERSION` (`0.3.0`) and `share/` unchanged, `BOARD_FORMAT = 1` at line 28, `RELEASED_FINGERPRINTS` identical (12 entries), Markdown check passed on `README.md`, `CHANGELOG.md`, and `docs/validation.md`. |
| 4.5 `openspec validate add-mistral-vibe-harness --strict` and `openspec validate --all --strict` | Pass (exit 0): `Change 'add-mistral-vibe-harness' is valid`; `Totals: 5 passed, 0 failed (5 items)`, 0 errors, 0 warnings. |
| 4.7 `python3 -I -B .github/scripts/privacy.py staged` and `python3 -I -B .github/scripts/privacy.py check --ref HEAD` | Pass (exit 0): `privacy.py staged` passed before each commit; `privacy.py check --ref HEAD` passed on the implementation commit (`d5ee38a`). The final `privacy.py check --ref HEAD` result after this record commit is included in the runner's report. |

No check was unavailable. The hosted CI, which runs the suite on Python 3.9 and
3.12 after a push, is not run here; nothing is pushed until the maintainer asks.

Not changed: `VERSION` stays `0.3.0`, `BOARD_FORMAT` stays `1`, every file in
`share/bbrelay/skills/`, `RELEASED_FINGERPRINTS`, `OPENSPEC_SKILLS`,
`WAIT_RESULTS`, and the six existing harness profiles stay unchanged, and the
workspace's own `.bbrelay/` and installed skill copies were not touched. No
release follows: the `## [Unreleased]` notes ship with the next release.

## add-working-heartbeat-and-stale-detection

### Integration (2027-01-02)

Environment: Linux `aarch64`, host Python 3.11.2; Python 3.9.25 in the cached
Rocky Linux 9 image `459155a169a0` with `--network=none --pull=never
--read-only`, the checkout bind-mounted read-only at its own path and a
private `/work` tmpfs. Host test temporary directories were private 0700
directories under `/tmp`, outside the workspace tree (design D9), and were
removed afterwards; no `__pycache__` was left.

| Check | Result |
| --- | --- |
| 1.1 Red: `tests.test_roles`, `tests.test_status` against unchanged `bin/bbrelay` | Failed as expected: `Ran 30 tests`, `FAILED (failures=6)` (only the 6 new heartbeat/status-note tests failed); unrelated tests passed. |
| 1.2 Green: `tests.test_roles`, `tests.test_status` after D1 and D2 in `bin/bbrelay` | Pass: `Ran 30 tests`, `OK`, 0 failures, 0 errors. |
| 1.3 `tests.test_readme` after `README.md` (`roles/<role>.note`, `bbrelay heartbeat`, `bbrelay status`) and `tests/test_readme.py` updates | Pass: `Ran 9 tests`, `OK`. |
| 2.1 Red: `tests.test_cli`, `tests.test_wait`, `tests.test_readme` against group 1 code | Failed as expected: `Ran 45 tests`, `FAILED (failures=9, errors=2)` (only the new exit-code-5 / `--stale` / liveness tests failed); unrelated tests passed. |
| 2.2 Green: `tests.test_cli`, `tests.test_wait` after D3 (`EXIT_STALE = 5`, `--stale`, `Watcher.IN_DELETE`, `turn_for`, `print_turn`, `command_wait`) | Pass: `Ran 36 tests`, `OK`, 0 failures, 0 errors. |
| 2.3 `tests.test_readme` after `README.md` (`bbrelay wait --stale`, exit code `5`) | Pass: `Ran 9 tests`, `OK`. |
| 3.1 Red: `tests.test_skills`, `tests.test_wait` against group 2 code | Failed as expected: `Ran 52 tests`, `FAILED (failures=27)` (only new/updated heartbeat and code-5 skill/card assertions failed); unrelated tests passed. |
| 3.2 Green: `tests.test_skills`, `tests.test_wait`, `wc -l`, `git diff --name-only main -- share/` after D4 (`role_card()`) and D5 (five role skills) | Pass: `wc -l` 54 (planner), 57 (runner), 58 (verifier), 58 (archiver), 59 (coordinator), all `< 60`; `git diff main -- share/` touched only those five `SKILL.md` files; `tests.test_skills` + `tests.test_wait` + `tests.test_fingerprints` + `tests.test_skill_install` + `tests.test_readme` `Ran 100 tests`, `OK`. |
| 3.3 `python3 -I -B tools/fingerprints.py` (twice), `ast.literal_eval` comparison against `main:bin/bbrelay`, `tests.test_fingerprints`, `tests.test_skill_install` | Pass: first run added 1 fingerprint each for the five edited `SKILL.md` paths and preserved every earlier pair; second run reported `bin/bbrelay is unchanged`; `tests.test_fingerprints` and `tests.test_skill_install` passed. |
| 3.4 `README.md` (`bbrelay wait` role-card paragraph), `CHANGELOG.md` (`## [Unreleased]` `### Added` and `### Changed`), `tests.test_readme`, `tools/pack.py --check-tag "v$(cat VERSION)"`, `git diff main -- CHANGELOG.md` | Pass: `tests.test_readme` `Ran 9 tests`, `OK`; `pack.py --check-tag v0.3.0` exit 0; `CHANGELOG.md` diff touches only `## [Unreleased]`. |
| 4.1 Host `TMPDIR="$(mktemp -d /tmp/bbrelay-tests.XXXXXX)" PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v` | Pass: `Ran 320 tests in 135.438s`, `OK`, 0 failures, 0 errors, 0 skipped; temporary `TMPDIR` removed; `find . -name __pycache__` empty. |
| 4.2 Python 3.9.25 `compile()` of `bin/bbrelay`, `tools/fingerprints.py`, and all 7 edited test files in image `459155a169a0` | Pass: `COMPILE_OK` (exit 0). |
| 4.2 Python 3.9.25 focused test modules and full `python3 -B -m unittest` in image `459155a169a0` with `TMPDIR=/work` | Pass: focused `Ran 108 tests in 42.211s`, `OK`; full `Ran 320 tests in 110.118s`, `OK (skipped=31)` (30 `git` absent, 1 root unreadable-file test). |
| 4.3 `tools/pack.py --check-tag "v$(cat VERSION)"` and double deterministic `tools/pack.py --output` dry run, `sha256sum -c`, `cmp`, `privacy.py files` | Pass (exit 0): both archives and `SHA256SUMS` identical; `bbrelay-0.3.0.tar` SHA-256 `8671f47bcc02d06a2ef7e3a6b829e0f609ad34d9a066eee858c9e17a88dd96af`; `privacy.py files` exit 0; both temporary directories removed. |
| 4.4 Static checks (`git diff --check main`, CI CRLF scan, `VERSION` / `bbrelay-leave` / `agents/openai.yaml` unchanged, `BOARD_FORMAT = 1`, Markdown link/anchor/table check) | Pass (exit 0): 0 diff whitespace errors, 0 CRLF files, `VERSION` (`0.3.0`), `bbrelay-leave`, and all `agents/openai.yaml` unchanged, `BOARD_FORMAT = 1` at line 28, Markdown check `MARKDOWN_OK` before and after this record was written. |
| 4.5 `openspec validate add-working-heartbeat-and-stale-detection --strict` and `openspec validate --all --strict` | Pass (exit 0): `Change 'add-working-heartbeat-and-stale-detection' is valid`; `Totals: 5 passed, 0 failed (5 items)`, 0 errors, 0 warnings. |
| 4.7 `python3 -I -B .github/scripts/privacy.py staged` and `python3 -I -B .github/scripts/privacy.py check --ref HEAD` | Pass (exit 0): `privacy.py staged` passed before each commit; `privacy.py check --ref HEAD` passed on the implementation commit (`11108e2`). The final `privacy.py check --ref HEAD` result after this record commit is included in the runner's report. |

No check was unavailable. The hosted CI, which runs the suite on Python 3.9 and
3.12 after a push, is not run here; nothing is pushed until the maintainer asks.

Not changed: `VERSION` stays `0.3.0`, `BOARD_FORMAT` stays `1`, no background
heartbeat daemon was added, `bbrelay-leave/SKILL.md` and every
`agents/openai.yaml` stay unchanged, and the workspace's own `.bbrelay/` and
installed skill copies were not touched. No release follows: the
`## [Unreleased]` notes ship with the next release.

## harden-worker-wait-loop

### Integration (2027-01-02)

Environment: Linux `aarch64`, host Python 3.11.2; Python 3.9.25 in the cached
Rocky Linux 9 image `459155a169a0` with `--network=none --pull=never
--read-only`, the checkout bind-mounted read-only at its own path and a
private `/work` tmpfs. Host test temporary directories were private 0700
directories under `/tmp`, outside the workspace tree (design D9), and were
removed afterwards; no `__pycache__` was left.

| Check | Result |
| --- | --- |
| 1.1 Red: `tests.test_harness`, `tests.test_cycle`, `tests.test_roles` against unchanged `bin/bbrelay` | Failed as expected: `Ran 51 tests`, `FAILED (failures=11, errors=1)` (`KeyError` on unknown harness in `wait_instruction`, missing Codex warning phrases, missing full wait instruction and `WAIT_RESULTS` on `assign` and `report`); unrelated tests passed. |
| 1.2 Green: `tests.test_harness`, `tests.test_cycle`, `tests.test_roles` after D1, D2, D3 in `bin/bbrelay` | Pass: `Ran 51 tests`, `OK`, 0 failures, 0 errors. |
| 1.3 `tests.test_readme` after `README.md` (`### Wait instructions`, `bbrelay assign`, `bbrelay report`) and `tests/test_readme.py` updates | Pass: `Ran 9 tests`, `OK`. |
| 2.1 Red: `tests.test_skills`, `tests.test_wait` against unchanged skills and `role_card()` | Failed as expected: `Ran 43 tests`, `FAILED (failures=21)` (only new/updated loop and role-card assertions failed); unrelated tests passed. |
| 2.2 Green: `tests.test_skills`, `tests.test_wait`, `wc -l`, `git diff --name-only main -- share/` after D4 (`role_card()`) and D5 (five role skills) | Pass: `Ran 43 tests`, `OK` (`test_skills_stay_short` and `test_no_bbrelay_version` included); `wc -l` 52 (planner), 55 (runner), 56 (verifier), 56 (archiver), 59 (coordinator), all `< 60`; `git diff main -- share/` touched only those five `SKILL.md` files. |
| 2.3 `python3 -I -B tools/fingerprints.py` (twice), `ast.literal_eval` comparison against `main:bin/bbrelay`, `tests.test_fingerprints`, `tests.test_skill_install` | Pass: first run added 1 fingerprint each for the five edited `SKILL.md` paths and preserved every earlier pair; second run reported `bin/bbrelay is unchanged`; `tests.test_fingerprints` + `tests.test_skill_install` + `tests.test_readme` `Ran 48 tests`, `OK`. |
| 2.4 `README.md` (`bbrelay wait` role-card paragraph), `CHANGELOG.md` (`## [Unreleased]` -> `### Changed`), `tests.test_readme`, `tools/pack.py --check-tag "v$(cat VERSION)"`, `git diff main -- CHANGELOG.md` | Pass: `tests.test_readme` `Ran 9 tests`, `OK`; `pack.py --check-tag v0.3.0` exit 0; `CHANGELOG.md` diff touches only `## [Unreleased]`. |
| 3.1 Host `TMPDIR="$(mktemp -d /tmp/bbrelay-tests.XXXXXX)" PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v` | Pass: `Ran 305 tests in 125.206s`, `OK`, 0 failures, 0 errors, 0 skipped; temporary `TMPDIR` removed; `find . -name __pycache__` empty. |
| 3.2 Python 3.9.25 `compile()` of `bin/bbrelay`, `tools/fingerprints.py`, and all 7 edited test files in image `459155a169a0` | Pass: `COMPILE_OK` (exit 0). |
| 3.2 Python 3.9.25 focused test modules and full `python3 -B -m unittest` in image `459155a169a0` with `TMPDIR=/work` | Pass: focused `Ran 113 tests in 40.664s`, `OK (skipped=2)` (`git` absent); full `Ran 305 tests in 99.397s`, `OK (skipped=31)` (30 `git` absent, 1 root unreadable-file test). |
| 3.3 `tools/pack.py --check-tag "v$(cat VERSION)"` and double deterministic `tools/pack.py --output` dry run, `sha256sum -c`, `cmp`, `privacy.py files` | Pass (exit 0): both archives and `SHA256SUMS` identical; `bbrelay-0.3.0.tar` SHA-256 `aa81445aee61bcc918547310637f49beb3b0f236fcab7f3a3c4d250f53b4a1ff`; `privacy.py files` exit 0; both temporary directories removed. |
| 3.4 Static checks (`git diff --check main`, CI CRLF scan, `VERSION` / `bbrelay-leave` / `agents/openai.yaml` unchanged, `BOARD_FORMAT = 1`, Markdown link/anchor/table check) | Pass (exit 0): 0 diff whitespace errors, 0 CRLF files, `VERSION` (`0.3.0`), `bbrelay-leave`, and all `agents/openai.yaml` unchanged, `BOARD_FORMAT = 1` at line 28, Markdown check `MARKDOWN_OK` before and after this record was written. |
| 3.5 `openspec validate harden-worker-wait-loop --strict` and `openspec validate --all --strict` | Pass (exit 0): `Change 'harden-worker-wait-loop' is valid`; `Totals: 5 passed, 0 failed (5 items)`, 0 errors, 0 warnings. |
| 3.7 `python3 -I -B .github/scripts/privacy.py staged` and `python3 -I -B .github/scripts/privacy.py check --ref HEAD` | Pass (exit 0): `privacy.py staged` passed before each commit; `privacy.py check --ref HEAD` passed on the implementation commit (`3805d7c`). The final `privacy.py check --ref HEAD` result after this record commit is included in the runner's report. |

No check was unavailable. The hosted CI, which runs the suite on Python 3.9 and
3.12 after a push, is not run here; nothing is pushed until the maintainer asks.

Not changed: `VERSION` stays `0.3.0`, `BOARD_FORMAT` stays `1`, `WAIT_RESULTS`
stays unchanged, `bbrelay-leave/SKILL.md` and every `agents/openai.yaml` stay
unchanged, and the workspace's own `.bbrelay/` and installed skill copies were
not touched. No release follows: the `## [Unreleased]` notes ship with the next
release.

## align-bbrelay-docs-and-specs

### Integration (2026-12-31)

Environment: Linux `aarch64`, host Python 3.11.2; Python 3.9.25 in the cached
Rocky Linux 9 image `459155a169a0` with `--network=none --pull=never
--read-only`, the checkout bind-mounted read-only at its own path and a
private `/work` tmpfs. Host test temporary directories were private 0700
directories under `/tmp`, outside the workspace tree (design D8), and were
removed afterwards; no `bin/__pycache__/` was left. The two full-suite runs
were started by subagents from prepared scripts, each with its own scratch
directory and log, and each report was checked against its log.

| Check | Result |
| --- | --- |
| 1.1 `python3 -B -m unittest tests.test_readme -v`; `grep -n "install the role skills" README.md` and `grep -n "role skills load" README.md`; `grep -n "five role skills" README.md` | Pass: `Ran 9 tests`, `OK`. Both greps print nothing. The three lines of the last grep (30, 113 and 232) each name the five role skills as part of the six bbrelay skills, with `bbrelay-leave`. |
| 1.2 `bin/bbrelay init --help`, `skills --help`, `skills status --help` and `skills remove --help`; `grep -n "role skill" bin/bbrelay` | Pass: each help prints its new "bbrelay skills" summary, and the grep prints nothing (the invocation hint of `command_init` splits the words over two lines). |
| 1.3 `python3 -I -B tools/fingerprints.py` | Pass: `The fingerprint list already holds every bbrelay skill file; bin/bbrelay is unchanged.` (exit 0). `git diff main -- bin/bbrelay` holds only the edits of this change: the four help summaries, `EXIT_CODES_HELP` and the unit-name refusal. |
| 1.4 `grep -n "role skill" AGENTS.md` | Pass: prints only the layout bullet (line 20), which names the five role skills as part of the bbrelay skills. |
| 1.5 `python3 -B -m unittest tests.test_skills tests.test_skill_install tests.test_skill_paths tests.test_fingerprints -v` | Pass: `Ran 60 tests`, `OK`; the list holds `test_list_keys_are_bbrelay_skill_files`. |
| 1.6 `git diff --exit-code main -- openspec/specs/` | Pass (exit 0): `openspec/specs/bbrelay-skills/spec.md` is unchanged before archive (design D2). |
| 2.1 `python3 -B -m unittest tests.test_skill_install -v` with `test_status_uses_bbrelay_root_before_the_upward_search`, `test_status_with_bbrelay_root_without_a_board` and `test_removal_uses_bbrelay_root` | Pass: `Ran 29 tests`, `OK`. The three tests pin behavior that already existed: they also pass on the unchanged `bin/bbrelay` of `main` (a `git archive main` copy with the new test file, `Ran 3 tests`, `OK`), so they have no red phase. |
| 2.2 `python3 -B -m unittest tests.test_readme -v` after the two root passages | Pass: `Ran 9 tests`, `OK`. The text names `BBRELAY_ROOT` first, then the nearest `.bbrelay/` from the current directory upwards, then the current directory, as `find_root()` and the requirement "Root of the skill commands" say. |
| 3.1 red: `tests.test_readme` with `EXIT_ROW`, the help pattern and the list of codes changed | Failed as expected: one failure, `test_exit_codes_match_the_cli`, with `[0, 1, 2, 3, 4] != [0, 1, 2, 3, 4, 130]`; no other test failed. |
| 3.2 green: `130` added to `EXIT_CODES_HELP` and to `## Exit codes` | Pass: `tests.test_readme` `Ran 9 tests`, `OK`; `bin/bbrelay --help` and `bin/bbrelay wait --help` end with the six codes `0`, `1`, `2`, `3`, `4` and `130`. |
| 3.3 red: "`README.md`" added to the steps that `test_release_names_match_version` expects | Failed as expected: `FAILED (failures=1)`, only `test_release_names_match_version`, because "`README.md`" was not in the "Releasing" section. |
| 3.3 green: step 1 of "Releasing" in `README.md` and of "Releases" in `AGENTS.md` | Pass: `tests.test_readme` `Ran 9 tests`, `OK`. |
| 3.4 red: `test_invalid_or_duplicate_name` asserts the new wording of the refusal of `Add_Foo` | Failed as expected: `FAILED (failures=1)`, only `test_invalid_or_duplicate_name`; the refusal still said "the OpenSpec change". |
| 3.4 green: the unit-name refusal and the hook removal sentence | Pass: `tests.test_units` `Ran 10 tests`, `OK`, and the board is unchanged after each refusal. `grep -n "hull-core" AGENTS.md` prints only the "formerly `hull-core`" mention; `test -f ../hull/.github/scripts/privacy.py` succeeds; `python3 -I ../hull/.github/scripts/privacy.py hooks --help` lists `remove`. |
| 4.1 `python3 -I -B tools/pack.py --check-tag "v$(cat VERSION)"`; `git diff main -- CHANGELOG.md` | Pass (exit 0). The diff has one hunk, under `## [Unreleased]`, and removes no line. |
| 4.2 Host `TMPDIR="$(mktemp -d /tmp/bbrelay-tests.XXXXXX)" PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v` | Pass: `Ran 297 tests in 122.409s`, `OK`, exit 0, 0 skipped (294 tests before this change plus the 3 new ones); the temporary `TMPDIR` was removed. |
| 4.3 Python 3.9.25 compile of `bin/bbrelay`, `tools/fingerprints.py`, `tests/test_readme.py`, `tests/test_skill_install.py`, `tests/test_units.py`, `tests/test_skills.py`, `tests/test_skill_paths.py` and `tests/test_fingerprints.py` in image `459155a169a0` | Pass: `COMPILE_OK 8` (exit 0). |
| 4.3 Python 3.9.25 `python3 -B -m unittest -v` in image `459155a169a0` | Pass: `Ran 297 tests in 98.326s`, `OK (skipped=31)`, exit 0 (30 skips because the image has no `git`, 1 root unreadable-file skip). |
| 4.4 `git diff --check main` | Pass (exit 0). |
| 4.4 CRLF scan of `git ls-files -z` | Pass: 93 tracked files scanned, 0 with CR or CRLF. |
| 4.4 `git diff --exit-code main -- VERSION share/` | Pass (exit 0): `VERSION` (`0.3.0`) and `share/` unchanged; `BOARD_FORMAT = 1` unchanged (`grep -n '^BOARD_FORMAT = 1$' bin/bbrelay`, line 28). |
| 4.4 Markdown link, anchor and table check of `README.md`, `AGENTS.md`, `CHANGELOG.md` and `docs/validation.md` | Pass: `checked 4 files; problems 0`, exit 0, before and after this record was written. |
| 4.5 `openspec validate align-bbrelay-docs-and-specs --strict` | Pass: `Change 'align-bbrelay-docs-and-specs' is valid`, exit 0. |
| 4.5 `openspec validate --all --strict` | Pass: `Totals: 5 passed, 0 failed (5 items)`, exit 0, with 0 errors and 0 warnings. |
| 4.7 `python3 -I -B .github/scripts/privacy.py staged` | Pass before each commit (exit 0). |
| 4.7 `python3 -I -B .github/scripts/privacy.py check --ref HEAD` | Pass after the implementation commit (exit 0). The results after the record commit, for `HEAD` and for `align-bbrelay-docs-and-specs`, are in the runner's report, because a record cannot hold the result of the commit that contains it. |

No check was unavailable. The hosted CI, which runs the suite on Python 3.9 and
3.12 after a push, is not run here; nothing is pushed until the maintainer asks.

Not changed: `VERSION` stays `0.3.0`; `share/bbrelay/skills/`,
`RELEASED_FINGERPRINTS` and `BOARD_FORMAT` are untouched, so a live board
created by `bbrelay 0.3.0` keeps working; the workspace's `.bbrelay/` board was
not read or written. No release follows: the `## [Unreleased]` notes ship with
the next release.

## Release v0.3.0

### Publication (2026-12-28)

| Check | Result |
| --- | --- |
| Hosted CI run `52279973519` on `c44d50e` (`main`) | `completed` / `success`: `checks`, `tests (Python 3.9)`, `tests (Python 3.12)` and `verify` all `success`. |
| Annotated tag `v0.3.0` (`345250ef` -> `c44d50e`) and hosted `Release` workflow run `52279989204` | `completed` / `success` across all 5 jobs: `verify / checks`, `verify / tests (Python 3.9)`, `verify / tests (Python 3.12)`, `verify / verify` and `release`. |
| Published GitHub Release `bbrelay v0.3.0` (`2026-12-28T10:57:20Z`) | Non-draft, non-prerelease. |
| Asset `bbrelay-0.3.0.tar` (133120 bytes) | SHA-256 `4559ff07e5073ee6a893a3d2736d50eccb12c695e1646b85aede8e892d353584`; byte-identical to the local deterministic packaging dry run. |
| Asset `SHA256SUMS` (84 bytes) | SHA-256 `36feaf5d40ec3b9b152a637a87dbdc12f9de184a803f1be977e4876c0e08f124`; exact match for `4559ff07e5073ee6a893a3d2736d50eccb12c695e1646b85aede8e892d353584  bbrelay-0.3.0.tar`. |
| Build provenance attestation (`https://slsa.dev/provenance/v1`) | Present and verified via the GitHub attestations API for both subjects (`bbrelay-0.3.0.tar` and `SHA256SUMS`) with matching SHA-256 digests. |
| Release notes body | Exact byte-for-byte match with `tools/pack.py --extract-notes 0.3.0`. |

### Preparation (2026-12-28)

Environment: Linux `aarch64`, host Python 3.11.2; Python 3.9.25 in the cached
Rocky Linux 9 image `459155a169a0` with `--network=none --read-only`, the
checkout bind-mounted read-only at its own path and a private `/work` tmpfs.
Host test temporary directories and packaging directories were private 0700
directories under `/tmp` (outside the workspace board ancestry).

| Check | Result |
| --- | --- |
| `python3 -I -B tools/fingerprints.py` | Pass: `The fingerprint list already holds every role skill file; bin/bbrelay is unchanged.` (exit 0). |
| `python3 -I -B tools/pack.py --check-tag v0.3.0` | Pass (exit 0). |
| `python3 -I -B tools/pack.py --extract-notes 0.3.0` | Pass: printed the `0.3.0` body starting `### Added`, no `## ` heading, 2115 bytes, exit 0. |
| Double packaging dry run into two private `/tmp` directories with `sha256sum -c SHA256SUMS`, `cmp` and `privacy.py files` | Pass: both wrote `bbrelay-0.3.0.tar` (133120 bytes) with SHA-256 `4559ff07e5073ee6a893a3d2736d50eccb12c695e1646b85aede8e892d353584`; both `SHA256SUMS` files (84 bytes) had SHA-256 `36feaf5d40ec3b9b152a637a87dbdc12f9de184a803f1be977e4876c0e08f124`; `sha256sum -c` reported `OK` on both; `cmp` of both archives and both `SHA256SUMS` exited 0; `tar -tvf` confirmed the `bbrelay-0.3.0/` layout with `LICENSE`, `bin/bbrelay` (`0755`) and all 12 skill files (`0644`), including `bbrelay-leave/{SKILL.md,agents/openai.yaml}`; `python3 -I -B .github/scripts/privacy.py files <tar> <SHA256SUMS> <extracted-notes>` exited 0; both temporary directories removed. |
| Host `TMPDIR="$(mktemp -d /tmp/bbrelay-tests.XXXXXX)" PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v` | Pass: `Ran 294 tests in 121.978s`, `OK`, exit 0, 0 skipped; temporary `TMPDIR` removed and `find . -name __pycache__` printed nothing after removing the `bin/__pycache__` written by the test helper's `-I` subprocess. |
| Python 3.9.25 compile of `bin/bbrelay`, `tools/pack.py`, `tests/test_pack.py`, `tests/test_readme.py` and `tests/test_workflows.py` in image `459155a169a0` | Pass: `COMPILE_OK 5` (exit 0). |
| Python 3.9.25 `python3 -B -m unittest tests.test_pack tests.test_readme tests.test_workflows -v` in image `459155a169a0` | Pass: `Ran 37 tests in 1.918s`, `OK`, exit 0. |
| Python 3.9.25 `python3 -B -m unittest` in image `459155a169a0` | Pass: `Ran 294 tests in 97.137s`, `OK (skipped=31)`, exit 0 (30 skips because the image has no `git`, 1 root unreadable-file skip). |
| `git diff --check main` | Pass (exit 0). |
| CRLF scan of `git ls-files -z` | Pass: 93 tracked files scanned, 0 with CR or CRLF. |
| `git diff --exit-code main -- share/` | Pass (exit 0); `share/` unchanged. |
| `grep -n '^BOARD_FORMAT = 1$' bin/bbrelay` | Pass: matched at line 28. |
| `openspec validate --all --strict` | Pass: `4 passed, 0 failed`, exit 0 (this unit has no OpenSpec change). |
| Markdown link, anchor and table check of `README.md`, `CHANGELOG.md` and `docs/validation.md` | Pass: `checked 3 files; problems 0`, exit 0. |
| `python3 -I -B .github/scripts/privacy.py staged` | Pass before each commit (exit 0). |
| `python3 -I -B .github/scripts/privacy.py check --ref HEAD` | Pass after the preparation commit and before the record commit (exit 0); the post-record-commit result is in the runner's report. |

Release metadata changes: `VERSION`, `bin/bbrelay` (`VERSION = "0.3.0"`,
`BOARD_FORMAT = 1` unchanged), `CHANGELOG.md` (`## [0.3.0] - 2026-12-28`
above `0.2.0`, empty `## [Unreleased]` kept), and `README.md` release
references moved to `0.3.0`; `share/` role skills untouched.

Post-push follow-ups (not done in this unit): push `main`, verify the hosted
CI run, create and push annotated tag `v0.3.0` to trigger `release.yml`, and
verify the published release assets and their provenance attestations. The
tag is not created here; it goes on `main` after merge.

## add-leave-skill

### Integration (2026-12-28)

Environment: Linux `aarch64`, host Python 3.11.2; host tests used fresh
private `0700` directories under `/tmp`, outside the workspace tree; Python
3.9.25 ran in the cached Rocky Linux 9 image `459155a169a0` with
`--network=none --read-only`, the checkout bind-mounted read-only at its own
path and a private `/work` tmpfs.

| Check | Result |
| --- | --- |
| Task 1.1 red: `python3 -B -m unittest tests.test_skills -v` on the unchanged CLI | Failed as expected: `Ran 20 tests in 0.058s`, failures=1 and errors=6; only the missing `SKILL_NAMES`, `LEAVE_SKILL` and `ROLE_SKILLS` attributes and the file count `10 != 12` failed; the role skill tests not depending on them passed. |
| Task 1.2 green: `python3 -B -m unittest tests.test_skills -v`; `sha256sum`; `wc -l` | Passed: `Ran 20 tests in 0.070s`, `OK`, exit 0; `SKILL.md` SHA-256 `17ef105d0ccfc32d445db886df3e87bdc3e1e3039ece179190269518a541a4aa`, `agents/openai.yaml` SHA-256 `a1499d95abd8447558c535fe5554adcc3c9b988a0a39264a6283d430effe1e94`, 46 lines. |
| Task 1.3 red: the two new `tests.test_fingerprints.ReleasedListTest` tests on the code of task 1.2 | `test_earlier_fingerprints_are_kept` passed; only `test_leave_skill_files_have_fingerprints` failed, on both missing `bbrelay-leave` keys. |
| Task 1.3 green: `python3 -I -B tools/fingerprints.py`, `RELEASED_FINGERPRINTS` comparison with `git show main:bin/bbrelay`, second run, `python3 -B -m unittest tests.test_fingerprints tests.test_skills -v` | Passed: exactly `bbrelay-leave/SKILL.md` and `bbrelay-leave/agents/openai.yaml` were added with the expected fingerprints, every earlier pair stayed and no other key changed; second run reported `bin/bbrelay is unchanged`; `Ran 30 tests in 0.271s`, `OK`, exit 0. |
| Task 2.1 red: `python3 -B -m unittest tests.test_skill_install -v` on the code of group 1 | Failed as expected: `Ran 26 tests in 2.242s`, failures=5; `test_invocation_hints_after_init` and `test_leave_hints_after_init` missed the leave block, and `test_removal_of_the_leave_skill`, `test_removal_with_one_modified_copy` and `test_status_on_a_board_from_another_release` expected the old "Role skills"/"role skill" wording; the counts of 36 already held. |
| Task 2.2 green: `python3 -B -m unittest tests.test_skill_install tests.test_skills tests.test_harness -v`; change-constraint checks | Passed: `Ran 61 tests in 3.442s`, `OK`, exit 0; `VERSION = "0.2.0"` and `BOARD_FORMAT = 1` unchanged; AST comparison with `main` showed `ROLES`, `WORKERS`, `OUTCOMES`, `OPENSPEC_SKILLS`, `ROLE_CONTRACTS`, `role_card()`, `command_leave`, `command_release` and `command_wait` unchanged. |
| Task 2.3: `python3 -B -m unittest tests.test_roles tests.test_wait -v` | Passed: `Ran 33 tests in 31.175s`, `OK`, exit 0; `test_leave_is_not_a_role`, the two leave-and-wait tests (exit code 2 within five seconds, with and without inotify) and `test_open_assignment_survives_a_leave` passed. |
| Task 3.1: `python3 -B -m unittest tests.test_pack tests.test_skill_paths -v` | Passed: `Ran 27 tests in 1.743s`, `OK`, exit 0. |
| Task 4.1 red: `python3 -B -m unittest tests.test_readme.ReadmeTest.test_leaving_a_role_is_documented -v` | Failed as expected on missing `/bbrelay-leave` in the "Setting up a group" section. |
| Task 4.1 green: `python3 -B -m unittest tests.test_readme -v` | Passed: `Ran 9 tests in 0.370s`, `OK`, exit 0; the README matches the D4 init output and the D5 messages. |
| Task 4.2: `python3 -I -B tools/pack.py --check-tag "v$(cat VERSION)"` and `git diff main -- CHANGELOG.md` | Passed: exit 0; the diff touched only `## [Unreleased]`. |
| Task 4.3: `git diff main -- openspec/specs/` and `openspec validate --all --strict` | Passed: the diff showed only the `## Purpose` paragraph; `5 passed, 0 failed`, exit 0. |
| Task 5.1: host `python3 -B -m unittest -v` | Passed: `Ran 294 tests in 121.356s`, `OK`, exit 0, 0 skipped; `find . -name __pycache__` printed nothing after removing the `bin/__pycache__` written by the test helper's `-I` subprocess. |
| Task 5.2: Rocky Linux 9 (`459155a169a0`, Python 3.9.25) compile, focused modules and full suite | Passed: Python `3.9.25`; `compile()` of `bin/bbrelay`, `tools/pack.py` and the 8 changed test files printed `COMPILE_OK 10`, exit 0; focused modules: `Ran 125 tests in 35.532s`, `OK`, exit 0, 0 skipped; full suite: `Ran 294 tests in 96.530s`, `OK (skipped=31)`, exit 0 (30 skips because the image has no `git`, 1 root unreadable-file skip). |
| Task 5.3: `python3 -I -B tools/pack.py --check-tag ...`, double packaging dry run, `sha256sum -c`, `cmp`, `privacy.py files`, `tar -tvf` | Passed: every command exited 0; both runs wrote `bbrelay-0.2.0.tar` with SHA-256 `32498f13f254161ac1812670a5435c837bba871b56993b820d6b27a943cc7be7`, `sha256sum -c` reported `OK` on both, both `cmp` calls exited 0, `privacy.py files` exited 0; `tar -tvf` listed 12 skill files, including `share/bbrelay/skills/bbrelay-leave/SKILL.md` and `share/bbrelay/skills/bbrelay-leave/agents/openai.yaml` (both `0644`, directories `0755`); both temporary directories removed. |
| Task 5.4: `git diff --check main`, CRLF scan of `git ls-files -z`, unchanged-check diff, `grep -n '^BOARD_FORMAT = 1$' bin/bbrelay`, Markdown check | Passed: `git diff --check main` exit 0; 93 tracked files scanned, 0 with CR or CRLF; the `VERSION`, five role skills and `tools/fingerprints.py` diff exited 0; `BOARD_FORMAT = 1` matched at line 28; Markdown check `checked 3 files; problems 0`, exit 0. |
| Task 5.5: `openspec validate add-leave-skill --strict` and `openspec validate --all --strict` | Passed: change valid, exit 0; all run reported `5 passed, 0 failed` with no issues, exit 0, 0 errors and 0 warnings. |
| Task 5.6: Markdown check after adding this record | Passed: `checked 3 files; problems 0`, exit 0. |
| Task 5.7: `python3 -I -B .github/scripts/privacy.py staged` before each commit and `python3 -I -B .github/scripts/privacy.py check --ref HEAD` before this record commit | Passed: each exited 0; the post-commit `check --ref HEAD` result is in the runner's report. |
| Python 3.12 local run | Unavailable locally: host Python is 3.11.2; hosted CI covers Python 3.12. |

## allow-units-without-openspec-change

### Integration (2026-12-28)

Environment: Linux `aarch64`, host Python 3.11.2; host tests used fresh
private `0700` directories under `/tmp`, outside the workspace tree; Python
3.9.25 ran in the cached Rocky Linux 9 image `459155a169a0` with
`--network=none --read-only`, the checkout bind-mounted read-only at its own
path and a private `/work` tmpfs.

| Check | Result |
| --- | --- |
| Task 1.1 red: `python3 -B -m unittest tests.test_skills -v` on the unchanged skills | Failed as expected: `Ran 16 tests`, only the runner, verifier and archiver subtests of `test_role_contracts` and `test_runner_skill_text`, `test_verifier_skill_text` and `test_archiver_skill_text` failed (6 failures), each on a missing sentence; every other test passed. |
| Task 1.2 green: `python3 -B -m unittest tests.test_skills -v` and `wc -l` | Passed: `Ran 16 tests`, `OK`, exit 0; line counts 52, 53 and 53; `git diff main -- share/` changed only the three `## Contract` sections. |
| Task 1.3: `python3 -I -B tools/fingerprints.py`, comparison of `RELEASED_FINGERPRINTS` with `git show main:bin/bbrelay`, second run, `python3 -B -m unittest tests.test_fingerprints tests.test_skill_install -v` | Passed: every earlier path/fingerprint pair kept, exactly the three changed `SKILL.md` paths gained one each and no other entry changed; second run reported `bin/bbrelay is unchanged`; `Ran 30 tests in 2.048s`, `OK`, exit 0. |
| Task 1.4: `python3 -B -m unittest tests.test_readme -v`; README wording review | Passed: `Ran 8 tests`, `OK`; README wording matches the D2 skill texts and the `Role contracts` and `OpenSpec change of a unit` requirements. |
| Task 2.1 red: `python3 -B -m unittest tests.test_skills tests.test_wait -v` on the unchanged `ROLE_CONTRACTS` | Failed as expected: `Ran 33 tests`, only `test_card_contract_follows_the_openspec_change` (3 subtests) and `test_card_names_the_unit_change` (3 subtests) failed (6 failures), all on missing `openspec/changes/add-foo/`; `test_card_names_the_unit` passed. |
| Task 2.2 green: `python3 -B -m unittest tests.test_skills tests.test_wait -v` | Passed: `Ran 33 tests in 13.078s`, `OK`, exit 0; `git diff main -- bin/bbrelay` changed only the three `ROLE_CONTRACTS` entries and the task 1.3 fingerprint block; `VERSION = "0.2.0"` and `BOARD_FORMAT = 1` unchanged. |
| Task 2.3: `python3 -I -B tools/pack.py --check-tag "v$(cat VERSION)"` and `git diff main -- CHANGELOG.md` | Passed: exit 0; the diff touched only `## [Unreleased]`. |
| Task 3.1: `python3 -B -m unittest tests.test_git_checks -v` | Passed: `Ran 19 tests in 6.989s`, `OK`, exit 0, including the two new characterization tests; `archiver_violations` unchanged. |
| Task 3.2: `python3 -B -m unittest tests.test_readme -v`; comparison with `bbrelay-cycle` | Passed: `Ran 8 tests`, `OK`; the new Git-checks sentence agrees with the `Archiver handover state` requirement. |
| Task 4.1: host `python3 -B -m unittest -v` | Passed: `Ran 278 tests in 114.928s`, `OK`, exit 0, 0 skipped; `find . -name __pycache__` printed nothing after removing the `bin/__pycache__` written by the test helper's `-I` subprocess. |
| Task 4.2: Rocky Linux 9 (`459155a169a0`, Python 3.9.25) compile and tests | Passed: Python `3.9.25`; `compile()` of `bin/bbrelay`, `tests/test_skills.py`, `tests/test_wait.py` and `tests/test_git_checks.py` printed `COMPILE_OK 4`, exit 0; `tests.test_skills tests.test_wait tests.test_git_checks`: `Ran 52 tests in 13.632s`, `OK (skipped=18)`, exit 0 (18 skips because the image has no `git`); full suite: `Ran 278 tests in 91.473s`, `OK (skipped=31)`, exit 0 (30 skips because the image has no `git`, 1 root unreadable-file skip). |
| Task 4.3: `python3 -I -B tools/pack.py --check-tag ...`, double packaging dry run, `sha256sum -c`, `cmp`, `privacy.py files` | Passed: every command exited 0; both runs wrote `bbrelay-0.2.0.tar` with SHA-256 `0ac880dd502beeec45821ebd9c488b8c90ba1fdd1aca42c1831621b0d0ab3993`, `sha256sum -c` reported `OK` on both, both `cmp` calls exited 0, `privacy.py files` exited 0; both temporary directories removed. |
| Task 4.4: `git diff --check main`, CRLF scan of `git ls-files -z`, `git diff --exit-code main -- VERSION share/bbrelay/skills/bbrelay-planner share/bbrelay/skills/bbrelay-coordinator`, `agents/openai.yaml` diff, `grep -n '^BOARD_FORMAT = 1$' bin/bbrelay`, Markdown check | Passed: `git diff --check main` exit 0; 85 tracked files scanned, 0 with CR or CRLF; the `VERSION` and planner/coordinator diff exited 0; no `agents/openai.yaml` changed; `BOARD_FORMAT = 1` matched at line 28; Markdown check `checked 3 files; problems 0`, exit 0. |
| Task 4.5: `openspec validate allow-units-without-openspec-change --strict` and `openspec validate --all --strict` | Passed: change valid, exit 0; all run reported `5 passed, 0 failed` with no issues, exit 0, 0 errors and 0 warnings. |
| Task 4.6: Markdown check after adding this record | Passed: `checked 3 files; problems 0`, exit 0. |
| Task 4.7: `python3 -I -B .github/scripts/privacy.py staged` before each commit and `python3 -I -B .github/scripts/privacy.py check --ref HEAD` before this record commit | Passed: each exited 0; the post-commit `check --ref HEAD` result is in the runner's report. |
| Python 3.12 local run | Unavailable locally: host Python is 3.11.2; hosted CI covers Python 3.12. |

## fix-bbrelay-follow-race-and-docs

### Integration (2026-12-27)

Environment: Linux `aarch64`, host Python 3.11.2; host tests used fresh
private `0700` directories outside the workspace tree; Python 3.9.25 ran in
the cached Rocky Linux 9 image `459155a169a0` with `--network=none --read-only`,
the checkout bind-mounted read-only at its own path and a private `/work`
tmpfs.

| Check | Result |
| --- | --- |
| Task 1.1 red: `python3 -B -m unittest tests.test_log.FollowCheckTest -v` on the unchanged CLI | Failed as expected: 10 tests, only `test_removal_after_the_identity_lookup_reads_as_removed` failed with `cannot read .../board.json: [Errno 2] ...` instead of the removal refusal; the 9 guard tests passed. |
| Task 1.2 green: `python3 -B -m unittest tests.test_log tests.test_board -v` | Passed: `Ran 48 tests in 41.198s`, `OK`, exit 0; `bin/bbrelay` imports only standard-library modules. |
| Task 1.3: `python3 -B -m unittest tests.test_readme -v` | Passed: `Ran 8 tests in 0.363s`, `OK`, exit 0. |
| Task 2.1 red: `python3 -B -m unittest tests.test_log.FollowCheckTest -v` and the new subprocess test on the task-1 code | `FollowCheckTest`: 12 tests, only `test_unit_follow_scan_during_a_removal_reads_as_removed` failed with `no unit named 'add-foo' is on the board`; `test_unit_missing_from_two_scans_of_the_same_board_is_refused` passed. The subprocess test passed (`Ran 1 test in 0.076s`, `OK`). |
| Task 2.2 green: `python3 -B -m unittest tests.test_log -v` | Passed: `Ran 40 tests in 39.820s`, `OK`, exit 0, including `test_unknown_unit_with_follow_is_refused_without_output`. |
| Task 2.3: `python3 -B -m unittest tests.test_readme -v` | Passed: `Ran 8 tests in 0.371s`, `OK`, exit 0. |
| Task 3.1: README Commands introduction and Upgrades paragraph; `tests.test_readme`, spec and code comparison | Passed: `Ran 8 tests in 0.357s`, `OK`; wording matches `bbrelay-board` ("Board discovery", "Board version compatibility"), `bbrelay-skills` ("Skill status and removal"), `find_board` and `find_root`; the `bbrelay skills status` sentence is unchanged. |
| Task 3.2: `AGENTS.md` fingerprint bullet; `grep -n v0.1.0 AGENTS.md`; `python3 -I -B tools/fingerprints.py` | Passed: no `v0.1.0` match; fingerprints reported `The fingerprint list already holds every role skill file; bin/bbrelay is unchanged.` (exit 0). |
| Task 3.3: `CHANGELOG.md` README bullet; `python3 -I -B tools/pack.py --check-tag "v$(cat VERSION)"` | Passed: pack check exit 0; `git diff main -- CHANGELOG.md` touches only `## [Unreleased]`. |
| Task 4.1: host `python3 -B -m unittest -v` | Passed: `Ran 271 tests in 113.284s`, `OK`, exit 0, 0 skipped. |
| Task 4.2: 30 plain + 30 under four busy loops for each subprocess removal test | Passed: plain 30/30 and loaded 30/30 for `test_removed_board_exits_2_with_one_bbrelay_line` and for `test_removed_board_ends_a_unit_follow_with_the_removal_refusal`; all 120 runs passed. |
| Task 4.3: Rocky Linux 9 (`459155a169a0`, Python 3.9.25) compile, `tests.test_log -v` and full suite | Passed: Python `3.9.25`; `COMPILE_OK 2` (exit 0); `tests.test_log`: `Ran 40 tests in 38.990s`, `OK (skipped=1)`, skip `root reads a file without read permission`; full suite: `Ran 271 tests in 91.966s`, `OK (skipped=29)`: 1 root skip and 28 git-dependent skips because the image has no `git`. |
| Task 4.4: `git diff --check main`, CRLF scan of `git ls-files -z`, Markdown check, `git diff --exit-code main -- VERSION share/` | Passed: exit 0; 80 tracked files scanned, 0 with CR or CRLF; 4 Markdown files (README, AGENTS, CHANGELOG, validation) 0 problems; VERSION and share unchanged. |
| Task 4.5: `openspec validate fix-bbrelay-follow-race-and-docs --strict` and `openspec validate --all --strict` | Passed: change valid; 5 passed, 0 failed, 0 errors, 0 warnings. |
| Task 4.6: Markdown check after adding this record | Passed: `checked 4 files; problems 0`, exit 0. |
| Task 4.7: `python3 -I -B .github/scripts/privacy.py staged` before each commit and `python3 -I .github/scripts/privacy.py check --ref fix-bbrelay-follow-race-and-docs` | Passed: exit 0 each; the stale managed pre-commit hook was refreshed with `hooks install`. |
| Python 3.12 local run | Unavailable locally: the host Python is 3.11.2; hosted CI covers Python 3.12. |
| Linux `x86_64` stress repeat | Pending workflow follow-up after push: this host is `aarch64`. |

## Release v0.2.0

### Publication (2026-12-26)

| Check | Result |
| --- | --- |
| Hosted CI run `52027123750` on `31f6a4f` (`main`) | `completed` / `success`: `checks`, `tests (Python 3.9)`, `tests (Python 3.12)` and `verify` all `success`. |
| Annotated tag `v0.2.0` (`d198af88` -> `31f6a4f`) and hosted `Release` workflow run `52027542695` | `completed` / `success` across all 5 jobs: `verify / checks`, `verify / tests (Python 3.9)`, `verify / tests (Python 3.12)`, `verify / verify` and `release`. |
| Published GitHub Release `bbrelay v0.2.0` (`2026-12-26T23:54:52Z`) | Non-draft, non-prerelease. |
| Asset `bbrelay-0.2.0.tar` (133120 bytes) | SHA-256 `e170831e661fe20a7693348f937d79177986030e17174522103a10bede2722f3`; byte-identical to the local deterministic packaging dry run. |
| Asset `SHA256SUMS` (84 bytes) | SHA-256 `179a520632f7ea77d8a557cb913246890c65a44ae3006a4d70d3167a1d80a226`; exact match for `e170831e661fe20a7693348f937d79177986030e17174522103a10bede2722f3  bbrelay-0.2.0.tar`. |
| Build provenance attestation (`https://slsa.dev/provenance/v1`) | Present and verified via the GitHub attestations API for both subjects (`bbrelay-0.2.0.tar` and `SHA256SUMS`) with matching SHA-256 digests. |
| Release notes body | Exact byte-for-byte match with `tools/pack.py --extract-notes 0.2.0`. |

### Preparation (2026-12-26)

Environment: Linux `aarch64`, host Python 3.11.2; Python 3.9.25 in the cached
Rocky Linux 9 image `459155a169a0` with `--network=none --read-only`, the
checkout bind-mounted read-only and writable `/tmp` and `/work` tmpfs. Host
test temporary directories were private 0700 directories under `/tmp`
(outside the workspace board ancestry).

| Check | Result |
| --- | --- |
| `python3 -I tools/fingerprints.py` | Pass: `The fingerprint list already holds every role skill file; bin/bbrelay is unchanged.` (exit 0). |
| `python3 -I tools/pack.py --check-tag v0.2.0` | Pass (exit 0). |
| `python3 -I tools/pack.py --extract-notes 0.2.0` | Pass: printed the `0.2.0` body starting `### Added`, no `## ` heading, exit 0. |
| Double packaging dry run into two private `/tmp` directories with `sha256sum -c SHA256SUMS`, `cmp` and `privacy.py files` | Pass: both wrote `bbrelay-0.2.0.tar` with SHA-256 `e170831e661fe20a7693348f937d79177986030e17174522103a10bede2722f3`; `sha256sum -c` reported `OK` on both; `cmp` of both archives and both `SHA256SUMS` exited 0; `python3 -I -B .github/scripts/privacy.py files <tar> <SHA256SUMS> <extracted-notes>` exited 0. |
| Host `python3 -B -m unittest -v` | Pass: `Ran 258 tests in 113.119s`, `OK`, exit 0, 0 skipped; no `__pycache__` left. |
| Python 3.9.25 `python3 -X pycache_prefix=/work -m py_compile bin/bbrelay tools/pack.py tests/test_pack.py` in image `459155a169a0` | Pass (exit 0). |
| Python 3.9.25 `python3 -B -m unittest tests.test_pack tests.test_readme tests.test_workflows -v` in image `459155a169a0` | Pass: `Ran 34 tests in 1.859s`, `OK`, exit 0. |
| `git diff --check main` | Pass (exit 0). |
| `python3 -I -B .github/scripts/privacy.py staged` | Pass (exit 0). |
| `python3 -I -B .github/scripts/privacy.py check --ref refs/heads/prepare-release-v0-2-0` | Pass (exit 0). |

Release metadata changes: `VERSION`, `bin/bbrelay` (`VERSION = "0.2.0"`,
`BOARD_FORMAT = 1` unchanged), `CHANGELOG.md` (`## [0.2.0] - 2026-12-26`
above `0.1.0`, empty `## [Unreleased]` kept), and `README.md` release
references moved to `0.2.0`; `share/` role skills untouched.
Version-sensitive test fixtures in `tests/test_pack.py` and
`tests/test_board.py` now use the current `VERSION` / `9.9.9`.

Post-push follow-ups (not done in this unit): push `main`, verify the hosted
CI run, create and push annotated tag `v0.2.0` to trigger `release.yml`, and
verify the published release assets and their provenance attestations. The
tag is not created here; it goes on `main` after merge.

## add-ci-and-release-workflows

### Hosted CI and required check (2026-12-26)

Hosted CI run `52023746482` on `1d804e3` (`main`) completed with conclusion
`success`: `checks`, `tests (Python 3.9)`, `tests (Python 3.12)` and `verify`
all `success`. `verify` is configured as the required check on `main`.

### Integration (2026-12-26)

Environment: Linux `aarch64`, host Python 3.11.2. Host tests used a private
0700 directory under `/tmp` (`/tmp/bbrelay-ci-unit`) because a TMPDIR below
the workspace root lets `test_no_board` discover the active group board.
Python 3.9.25 ran in the cached Rocky Linux 9 image `459155a169a0` with
`--network=none --read-only`, the checkout bind-mounted read-only at the same
path and a writable `/tmp` tmpfs.

| Check | Result |
| --- | --- |
| Host `python3 -B -m unittest -v` | Pass: `Ran 258 tests in 112.684s`, `OK`, exit 0, 0 skipped. |
| Python 3.9.25 `python3 -B -m unittest -v` in image `459155a169a0` | Pass: `Ran 258 tests in 92.302s`, `OK (skipped=28)`, exit 0. All 28 skips are `git is not installed on this host` (the existing git-dependent tests and `tests/test_privacy.py`); hosted CI covers them on Python 3.9. |
| Python 3.12 suite and workflow matrix | **Unavailable locally:** Python 3.12 is not installed in this session (host is 3.11.2). Covered by hosted CI on `ubuntu-24.04`. |
| `openspec validate add-ci-and-release-workflows --strict` | Pass: `Change 'add-ci-and-release-workflows' is valid` (exit 0, 0 errors, 0 warnings). |
| `python3 -I -B .github/scripts/privacy.py ci` | Pass (exit 0). |
| Static checks: `git diff --check "$(git hash-object -t tree /dev/null)" HEAD`, CRLF scan of `git ls-files -z`, `tools/pack.py --check-tag "v$(cat VERSION)"` | Pass: each exited 0, no CRLF files. |
| `git check-attr eol -- .github/workflows/ci.yml .github/workflows/release.yml` | Pass: both `eol: lf`. |
| Double packaging dry run into two folders with `sha256sum -c`, `cmp` and `privacy.py files` | Pass: both runs wrote `bbrelay-0.1.0.tar` with SHA-256 `63c2ca1f478e3b1f4047a0e36fc09c1fbacdcae7ddde590cebe171d46b2f7d87`, `sha256sum -c` reported `OK`, both `cmp` commands exited 0, `privacy.py files` on the archive and `SHA256SUMS` exited 0. |
| Release steps with `GITHUB_REF_NAME=v0.1.0`: `pack.py --check-tag "$tag"`, `pack.py --output dist`, `sha256sum -c SHA256SUMS`, `pack.py --extract-notes "$version"`, `privacy.py files "dist/bbrelay-$version.tar" dist/SHA256SUMS "$RUNNER_TEMP/RELEASE_NOTES.md"` | Pass: each exited 0; local `dist/` was removed afterwards. |
| `python3 -I -B .github/scripts/privacy.py hooks install` and `hooks status` in a disposable clone under `.scratch/add-ci-and-release-workflows/clone/hooks` | Pass: `Managed Git hooks are installed.` and `Managed Git hooks are current.`, exit 0; hook files `bbrelay-privacy.py` and `bbrelay-privacy.json` installed. The live checkout's hooks were not changed. |
| `python3 -I -B .github/scripts/privacy.py check --ref refs/heads/add-ci-and-release-workflows` | Pass (exit 0). |
| `git diff --check main` | Pass (exit 0). |
| `actionlint` | **Unavailable locally:** `actionlint` is not installed in this session. |
| GitHub-only steps: provenance attestation, `gh release create --verify-tag`, the required `verify` status check and hosted CI on Python 3.12 | **Unavailable locally:** they run on GitHub; the first tag push exercises the release workflow and the maintainer makes `verify` the required check of `main`. |

`tests/test_workflows.py` passed its CI and release invariant checks and its
negative temporary-copy checks (a tag-pinned `actions/checkout@v7`, a dropped
`if: always()`, and a `${{ github.event }}` interpolation all failed the
checker). `tests/test_privacy.py` covered over the privacy script and
`tests/test_pack.py` the `--check-tag` / `--extract-notes` flags; all passed.

## add-log-follow

### Integration (2026-12-26)

Environment: Linux `aarch64`, Python 3.11.2; test temporary directories on
the workspace scratch mount for the change tests, and a private 0700
directory under `/tmp` for the repository-root suite (a TMPDIR below the
workspace root lets `test_no_board` discover the active group board at the
workspace root). Python 3.9 check in the cached Rocky Linux 9 image
`459155a169a0` with `--network=none --read-only`.

| Check | Result |
| --- | --- |
| `python3 -B -m unittest -v` (repository root) | Pass: `Ran 233 tests in 110.214s`, `OK`, exit 0, 0 skipped. |
| `openspec validate add-log-follow --strict` | Pass: `Change 'add-log-follow' is valid` (exit 0, 0 errors, 0 warnings). |
| `python3 -X pycache_prefix=/work -m py_compile bin/bbrelay` (Python 3.9.25, image `459155a169a0`, read-only checkout) | Pass: exit 0. |
| `git diff --check main` | Pass (exit 0). |
| Manual `bbrelay log --unit add-foo --follow` on a temporary board under `.scratch/add-log-follow/manual/` | Pass: printed the open unit header and the assignment/report lines as published, then exited 0 after the archiver's `done` report archived the unit. |
| Manual `bbrelay log --follow` on the same board, stopped with `SIGINT` | Pass: printed the board header, unit lines and message lines with unit column (`-` for `leave`), exited 130, stderr empty. |
| `python3 -I -B ../hull-core/.github/scripts/privacy.py staged` | Pass (exit 0). |
| `python3 -I -B ../hull-core/.github/scripts/privacy.py check --ref refs/heads/add-log-follow` | Pass (exit 0). |

Task checks in `tests/test_log.py`: watcher on `log/` and `units/` active and
waking for either (inotify test skipped off Linux), fallback sleep when a
watch fails; board log with two units, a report without a `unit` header,
`leave`, `release` and an ignored note; unit follow until archive and
abandon, already archived and already abandoned units, skipped other
units/`leave`/`release`, unknown unit exit 2, latency within one second with
inotify and five seconds with `BBRELAY_NO_INOTIFY=1`; board follow of a
`unit add`, assignments and reports on two units, a `leave` and a `release`
with inotify and without; ending with exit 2 and one `bbrelay:` line within
five seconds for a removed board, replaced `board.json`, another version and
another format; reader-closed pipe exit 0 with empty stderr; `SIGINT` exit
130 without a traceback. `tests/test_wait.py`, `tests/test_cycle.py`,
`tests/test_readme.py` and `tests/test_fingerprints.py` pass; `VERSION` stays
`0.1.0`, `BOARD_FORMAT` stays `1`, and the role skills are unchanged.

## add-bbrelay

### Archive (2026-12-26)

The second verification with `openspec-verify-change` found no critical
issue, three warnings and three suggestions, with 41/41 tasks complete
after group 10. Group 10 corrected the texts of the verifier warning and of
the three suggestions, and made the Windows half of "Two hosts, one
archive" a follow-up after closure. The third warning, the harness and
real-host scenarios, stays with the follow-ups after closure in `tasks.md`.

The last full suite ran on `feb7de0`, as recorded for task 10.5. The archive
changes no file that the CLI, `tools/pack.py` or the tests read, so the
suite was not run again.

The four delta specs add new capabilities with ADDED requirements only. The
sync created one main spec for each, with the delta's Purpose and
requirements unchanged; a diff of each main spec against its delta, below
the title, showed no difference:

| Main spec | Requirements | Scenarios |
| --- | --- | --- |
| `openspec/specs/bbrelay-board/spec.md` | 15 | 35 |
| `openspec/specs/bbrelay-cycle/spec.md` | 16 | 33 |
| `openspec/specs/bbrelay-release/spec.md` | 6 | 9 |
| `openspec/specs/bbrelay-skills/spec.md` | 16 | 31 |

| Check | Result |
| --- | --- |
| `openspec validate --specs` | 4 items, passed |
| `openspec validate --all --strict`, before the move | 5 items, passed |
| `openspec validate --all --strict`, after the move | 4 items, passed |
| `openspec list --json`, after the move | no active change |

The change moved to `openspec/changes/archive/2026-12-26-add-bbrelay/`.

### Group 10: text corrections from the second verification (2026-12-26)

The second verification found texts narrower than the CLI, and probes on a
temporary workspace confirmed each one. The operator chose, on 2026-12-26,
to correct the texts and keep the behavior. `bin/bbrelay` is unchanged, and
no role skill changed, so the fingerprint list is unchanged.

- **Task 10.1.** "Verifier handover state" now checks only `pass` and
  `fail`, as design D11 and the README's Git table already said; design D11
  now states that a `blocked` report of any role gets no check. A probe:
  with a modified tree, `pass` exited `2` and `blocked` exited `0`.
  `tests/test_git_checks.py` refuses `pass` and `fail` on a modified tree,
  and adds "Verifier blocked": the report is accepted, the coordinator
  holds the turn, and the frontier stays at the verifier.
- **Task 10.2.** "Board discovery" and "Board version compatibility" now
  except `skills status` and `skills remove`, which "Skill status and
  removal" lets work on the workspace root of a board of any version, as
  design D12 and the README said. A probe: on a board recorded as 0.0.9,
  `status` exited `2` and `skills status` exited `0`.
  `tests/test_skill_install.py` adds "Status on a board from another
  release", run from a subdirectory of the workspace root: the board is
  unchanged.
- **Task 10.3.** "Operator resume and abandon" and design D9 now let
  `unit abandon` close a queued unit, which is how the operator drops it
  from the queue; the README's `unit abandon` paragraph says when the next
  unit becomes current. A probe: abandoning a queued unit exited `0`.
  `tests/test_transitions.py` adds "Abandon a queued unit": the current
  unit keeps its open assignment and its frontier, and the queue is empty.
- **Task 10.4.** Design D16 now says that the group simulation covers the
  cases of task 8.1, and that the unit tests cover every refusal of D10 and
  D11. The Windows half of "Two hosts, one archive" (task 7.2) is now a
  follow-up after closure.

**Task 10.5.** Suite results, with `TMPDIR` on the workspace scratch mount:

| Part | Modules | Result |
| --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme`, `test_harness`, `test_units`, `test_skills`, `test_fingerprints`, `test_skill_paths`, `test_pack` | 84 tests, OK, none skipped |
| B | `test_log`, `test_roles` | 20 tests, OK, none skipped |
| C | `test_status`, `test_wait`, `test_cycle`, `test_group` | 43 tests, OK, none skipped |
| D | `test_transitions`, `test_git_checks`, `test_skill_install` | 66 tests, OK, none skipped |
| Python 3.9.25 | the whole suite, in the Rocky Linux 9 image as for task 8.2 | 213 tests, OK, 21 skipped |

The host had Python 3.11.2 and git 2.39.5. The image has no git: its 21
skipped tests are the 20 of group 9 and `test_verifier_blocked`, which need
git. A write to `/` there failed with "Read-only file system".

| Check | Result |
| --- | --- |
| `openspec validate --all --strict` | 1 item, passed |
| `git diff --check` over the working tree | no output, exit 0 |

### Group 9: fixes from the verification (2026-12-26)

The verification of the change found two texts that contradicted the
implementation. The operator chose, on 2026-12-26, to correct the texts and
keep the behavior.

**Task 9.1.** After a deadline, `wait` returns `4` at once to the
coordinator on every call, so the code-4 message, the README and the
coordinator skill could not offer to wait again for the report. A probe
before the fix: with a 1-second deadline expired, each `wait --timeout 30`
of the coordinator exited `4` in about 0.05 s. The message now names
`bbrelay revoke` and says that more time means assigning the step again
with a new deadline. The README and the coordinator skill say the same
(design D6, D10). The coordinator skill has 59 lines. Its fingerprint was
rebuilt, since no release has shipped it yet.

- `tests/test_wait.py` adds "Wait again after a deadline": two more `wait`
  calls with `--timeout 60` each exit `4` at once. It also checks that a
  late report closes the expired assignment, and that the message names
  `bbrelay revoke`.
- `tests/test_skills.py` checks the coordinator's deadline step and that
  no text offers to keep waiting.

**Task 9.2.** The scenario "CLI updated without skill changes" said that
`join` succeeds without `init`, which "Board version compatibility" rules
out. It now says that the `init` of the new board writes no role skill
file (design D12, D15). The scenario "CLI updated with changed skills" is
now "Outdated copy", since an update's board refusal comes before the skill
check.

- `tests/test_skill_install.py`: the earlier board is refused by the newer
  CLI and removed. The newer `init` prints "0 files written, 30 already
  current", and the 30 copies keep their inode, modification time and
  bytes before `join` succeeds. The outdated copy is the text of an
  earlier release, written after that board's `init`.

**Task 9.3.** Suite results, with `TMPDIR` on the workspace scratch mount:

| Part | Modules | Result |
| --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme`, `test_harness`, `test_units`, `test_skills`, `test_fingerprints`, `test_skill_paths`, `test_pack` | 84 tests, OK, none skipped |
| B | `test_log`, `test_roles` | 20 tests, OK, none skipped |
| C | `test_status`, `test_wait`, `test_cycle`, `test_group` | 43 tests, OK, none skipped |
| D | `test_transitions`, `test_git_checks`, `test_skill_install` | 63 tests, OK, none skipped |
| Python 3.9.25 | the whole suite, in the Rocky Linux 9 image as for task 8.2 | 210 tests, OK, 20 skipped |

The host had Python 3.11.2 and git 2.39.5. The image has no git, so its 20
skipped tests are the ones that need git; a write to `/` there failed with
"Read-only file system".

| Check | Result |
| --- | --- |
| `openspec validate --all --strict` | 1 item, passed |
| `git diff --check` over the working tree | no output, exit 0 |

### Group 8: integration and final run (2026-12-26)

**Reports name their assignment.** Writing the simulation showed that a
late report on a revoked assignment would close a later assignment to the
same role. The operator chose, on 2026-12-26, that `report` requires
`--assignment <number>` and refuses a number that is not the open
assignment (design D10, "Report outcomes" and "Revocation"). The role card
and the worker skills give the command with the number, and the role skill
fingerprints were rebuilt, since no release has shipped them yet.

- `tests/test_cycle.py` adds "Revoked worker assigned again": the stale
  report exits with `2`, names both assignments and `bbrelay wait`, and the
  runner keeps the turn. It also checks the accepted and refused forms of
  the number.
- `tests/test_wait.py` checks that the role card gives `--assignment` with
  the delivered number, and `tests/test_skills.py` checks the worker skills'
  report text.

**Task 8.1.** `tests/test_group.py` starts five processes of
`tests/group_session.py`, one per role, on a temporary workspace with two
Git repositories, each as a different harness. A session uses the CLI's
commands only: it runs the wait command that `join` printed, and reports
with the command of its role card. The coordinator queues four units and
takes each next step from the delivered report:

| Unit | What it covers |
| --- | --- |
| `add-alpha` | a failed round with `problem: plan`, a plan update, a pass and an archive |
| `fix-beta` | a `blocked` runner answered in the next assignment, then a failed round fixed by the runner without a plan update |
| `tune-gamma` | a planned unit without a planner; the runner's first assignment passes its 1-second deadline, the coordinator revokes it, and the runner's late report is refused |
| `drop-delta` | five failed rounds; the next assignment is refused, and the coordinator stops to tell the operator |

The test checks every unit's `log --unit` sequence against the expected
one, the `status` of the escalated unit, that every session left the
board, the merge commits on each `main`, the archived plans and the merged
code. It passed three times in a row on the host, in about 11 s each.

**Task 8.2.** The Rocky Linux 9 image ran the whole suite with
`podman run --rm --interactive --network=none --read-only --pull=never`,
the repository mounted read-only and `TMPDIR` on a scratch mount; a write
to `/` failed with "Read-only file system". This session's Python ran the
suite in four parts. Results:

| Part | Modules | Result |
| --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme`, `test_harness`, `test_units`, `test_skills`, `test_fingerprints`, `test_skill_paths`, `test_pack` | 83 tests, OK, none skipped |
| B | `test_log`, `test_roles` | 20 tests, OK, none skipped |
| C | `test_status`, `test_wait`, `test_cycle`, `test_group` | 41 tests, OK, none skipped |
| D | `test_transitions`, `test_git_checks`, `test_skill_install` | 63 tests, OK, none skipped |
| Python 3.9.25 | the whole suite | 207 tests, OK, 20 skipped |

The host had Python 3.11.2, git 2.39.5 and GNU tar 1.34. The image has no
git, so its 20 skipped tests are the ones that need git, the group
simulation among them: the simulation ran on the host only.

**Task 8.3.** On the branch `add-bbrelay`, before the commit of this group:

| Check | Result |
| --- | --- |
| `openspec validate --all --strict` | 1 item, passed |
| `git diff --check` over the branch since `main`, and over the working tree | no output, exit 0 |
| `python3 -I ../hull-core/.github/scripts/privacy.py check --ref refs/heads/add-bbrelay` | unavailable: exit 2, "Expected exactly one public baseline" |

The privacy check refuses every ref until the hull-core family change adds
this repository's initial commit to the script's public baselines (design
D17). It runs before the first push.

Every task of groups 2 to 7 is named in an entry below with its checks, and
this entry holds group 8 and the final run.

### Group 7: release archive (2026-12-26)

- `tests/test_pack.py` (task 7.1) covers "Release archive layout",
  "Deterministic release archive" and "Version checks before packing". It
  checks the entries, modes, owners and `mtime` through `tarfile`, the
  `SHA256SUMS` line, and that GNU `tar -tvf` lists and extracts the archive
  without a warning. Two checkouts give the same bytes: the second is
  written in reverse order, with other modes and timestamps, and
  `bin/bbrelay` at `0644`. The refusals of a version mismatch, a skill
  without fingerprint and CRLF line endings write nothing.
- `tests/test_skill_paths.py` now builds its extracted release with
  `tools/pack.py`.
- `tests/test_readme.py` (task 7.3) checks the installation and releasing
  sections, and that every archive name, tag and folder in the README
  matches `VERSION`.

Same environment as the entries below, with GNU tar 1.34 on the host and
in the Rocky Linux 9 image. Results:

| Part | Modules | Result |
| --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme`, `test_harness`, `test_units`, `test_skills`, `test_fingerprints`, `test_skill_paths`, `test_pack` | 83 tests, OK, none skipped |
| B | `test_log`, `test_roles` | 20 tests, OK |
| C | `test_status`, `test_wait`, `test_cycle` | 38 tests, OK, none skipped |
| D | `test_transitions`, `test_git_checks`, `test_skill_install` | 63 tests, OK, none skipped |
| Python 3.9.25 | the whole suite | 204 tests, OK, 19 skipped |

The 19 skipped tests are the ones that need git, as in group 5.

**Task 7.2, "Two hosts, one archive".** A fresh clone of commit `41d9af2`
was packed three times, with the repository's own `tools/pack.py`:

| Where | Python | SHA-256 of `bbrelay-0.1.0.tar` |
| --- | --- | --- |
| this session's container | 3.11.2 | `9a3e978c50c26644df742573d5aa7117d2c02899838288cd66aae57ab6a9497b` |
| Rocky Linux 9 image | 3.9.25 | `9a3e978c50c26644df742573d5aa7117d2c02899838288cd66aae57ab6a9497b` |
| the session's documentation image | 3.12.3 | `9a3e978c50c26644df742573d5aa7117d2c02899838288cd66aae57ab6a9497b` |

The three archives are identical. Each image ran with `--network=none`
and the clone mounted at the same path. Every later commit that changes
`LICENSE`, `bin/bbrelay`, `VERSION` or a role skill changes this digest.

A Windows host was not available, so the Windows half of the scenario was
not run. Two measures cover it: `.gitattributes` keeps every shipped file LF
on every checkout, and `tools/pack.py` refuses CRLF line endings. The bytes
also ignore the checkout's modes and timestamps, as `tests/test_pack.py`
shows.

### Group 6: role skills (2026-12-26)

- `tests/test_skills.py` (task 6.1) reads the five skills. It checks the
  front matter of "Skill front matter", the `agents/openai.yaml` of "Codex
  implicit invocation policy", the bootstrap through `join`, the contracts
  of "Role contracts" and "Contract limits for every role", the worker and
  coordinator loops, the length under 60 lines, and that
  `share/bbrelay/skills/` holds exactly the ten skill files.
- `tests/test_skill_paths.py` (task 6.2) covers "Skills found relative to
  the CLI": from the checkout, from an archive built with `tarfile` and
  extracted (`tools/pack.py` comes in group 7), and through a symbolic link
  to a copy of `bin/bbrelay`. The interpreter gets the link's path, as
  through the shebang: this session's `/tmp` is mounted `noexec`, so the
  test does not execute the link itself. A CLI without `share/` refuses
  `init` and writes nothing.
- `tests/test_wait.py` (task 6.3) checks that each role's delivery ends with
  its card, with the `report` and `wait` commands and its `--as` value, and
  that the coordinator's deadline notice ends with its card too.
- `tests/test_fingerprints.py` (task 6.4) covers the normalization, the
  complete list, an edited skill named by the failing check, and two runs
  of `tools/fingerprints.py` on a copy of the CLI.
- `tests/test_skill_install.py` (tasks 6.5 and 6.6) covers "Installation as
  copies", "Own copies recognized by released fingerprints", "Skill status
  and removal", "Invocation instructions per harness", "Freshness by
  content" and "Required OpenSpec skills". An earlier release is simulated
  by a copy of the CLI whose runner skill had other text when
  `tools/fingerprints.py` ran.
- `tests/test_readme.py` (task 6.7) checks the "Setting up a group" section
  and the `skills` subcommands.

Same environment as the entries below. Results:

| Part | Modules | Result |
| --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme`, `test_harness`, `test_units`, `test_skills`, `test_fingerprints`, `test_skill_paths` | 73 tests, OK, none skipped |
| B | `test_log`, `test_roles` | 20 tests, OK |
| C | `test_status`, `test_wait`, `test_cycle` | 38 tests, OK, none skipped |
| D | `test_transitions`, `test_git_checks`, `test_skill_install` | 63 tests, OK, none skipped |
| Python 3.9.25 | the whole suite | 194 tests, OK, 19 skipped |

- **Python 3.9:** the 19 skipped tests are the ones that need git, as in
  group 5.
- **Not covered by unit tests:** what a harness does with a skill. That
  covers the scenarios "Operator registers a coordinator", "Coordinator
  already present", "Idle runner", "Assignment delivered", the coordinator
  loop scenarios, "Message asks for a push", "No permission prompt on the
  CLI", "No automatic loading" and "Explicit invocation in Codex". The
  loading and invocation rest on the Q1 evidence in design D13. The rest is
  checked in real sessions by the follow-up "First real group run on one
  workspace" of the tasks.
- **Latency:** the role card adds output only, so the cross-container
  latency of task 3.2 was not measured again.

### Group 5: units and the enforced cycle (2026-12-26)

- `tests/test_units.py` (task 5.1) covers "Unit queue" and "One unit in
  progress": two queued units, names that are invalid or duplicate, and
  repository paths that are missing, outside the workspace, repeated, not a
  Git working tree or below the top of one.
- `tests/test_cycle.py` (tasks 5.2 and 5.5) covers "Assignment", "Report
  outcomes", "Revocation" and "Unit history", including a deadline of 90
  minutes, a verifier reporting `done`, a `blocked` runner whose question
  reaches the coordinator's `wait`, a late report after a revocation, and
  the history of a unit with one failed round and its recorded commits.
- `tests/test_transitions.py` (task 5.3) checks every row of the D10 table:
  each role up to the frontier is accepted, and the role past it is refused
  with the allowed roles named. It also covers "Enforced transitions",
  "Frontier of the current unit", "Round limit" and "Operator resume and
  abandon", with a pseudo-terminal for the confirmations.
- `tests/test_git_checks.py` (task 5.4) covers the handover states of the
  planner, the runner, the verifier and the archiver on temporary
  repositories, with a fast-forward merge, a deleted branch, a merge that
  lacks the verified commit, a detached HEAD, and a unit without
  repositories run with no `git` on `PATH`.
- `tests/test_readme.py` (task 5.6) now also checks the `unit` subcommands
  and their options against their help.

Same environment as the entries below, in four parts on the session's
Python 3.11.2 with git 2.39.5. Results:

| Part | Modules | Result |
| --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme`, `test_harness`, `test_units` | 48 tests, OK, none skipped |
| B | `test_log`, `test_roles` | 20 tests, OK |
| C | `test_status`, `test_wait`, `test_cycle` | 33 tests, OK, none skipped |
| D | `test_transitions`, `test_git_checks` | 42 tests, OK, none skipped |
| Python 3.9.25 | the whole suite | 143 tests, OK, 19 skipped |

- **Python 3.9:** no local image has both Python 3.9 and git, so the 19
  tests that need git ran only on Python 3.11.2. They are skipped on Python
  3.9 with the reason "git is not installed on this host".
- **First Python 3.9 run:** it failed one test. Without git, the refusal of
  `unit add --repos notes` did not name the repository. The refusal now
  names it. Part A and the Python 3.9 run were repeated after the fix, with
  the results above; parts B, C and D ran before it.
- **Latency:** the group adds no wake-up path, so the cross-container
  latency of task 3.2 was not measured again.

### Group 4: harness profiles (2026-12-26)

- `tests/test_harness.py` (task 4.1) covers "Harness identification" and
  "Wait instruction per harness": the `AI_AGENT` values, the own variables of
  Codex, Antigravity CLI and Rovo Dev without `AI_AGENT`, `--harness` over
  `AI_AGENT`, an unidentified harness, and each harness's instruction and
  `--timeout`, with both Codex forms.
- `tests/test_readme.py` (task 4.2) checks that the README's harness table,
  wait instructions and extra setup match the profiles.
- The Codex `rust-v0.179.0` source, read under the workspace scratch folder
  without running it, confirmed `background_terminal_max_timeout` for the
  README: a top-level `config.toml` key, in milliseconds, default 300 000,
  that caps an empty `write_stdin`. Design D7 records the evidence.

Same environment as the entries below. Results:

| Part | Modules | Result |
| --- | --- | --- |
| A | `test_cli`, `test_board`, `test_readme`, `test_harness` | 38 tests, OK |
| B | `test_log`, `test_roles` | 20 tests, OK |
| C | `test_status`, `test_wait` | 17 tests, OK, none skipped |
| Python 3.9.25 | the whole suite | 75 tests, OK, none skipped |

The profiles change `join` and the default `--timeout` of `wait`, not the
wake-up path, so the cross-container latency of task 3.2 was not measured
again. The wait instructions themselves are checked in real sessions by the
follow-up "First real group run on one workspace" of the tasks.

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
