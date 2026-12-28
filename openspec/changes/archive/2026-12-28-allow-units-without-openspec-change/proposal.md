# Proposal

## Why

The runner, verifier and archiver skills, and their role cards, assume that every unit has an OpenSpec change. A unit queued with `--planned` may have none, and a unit with several repositories has `openspec/changes/<unit>/` in one repository only. bbrelay itself already accepts a merge-only close (`archiver_violations` checks the merge, not an archive), so a strict archiver reports `blocked` on such a unit, and the operator has to abandon it and merge by hand.

## What Changes

- One rule for the runner, the verifier and the archiver: a repository has the unit's OpenSpec change when its working tree holds `openspec/changes/<unit>/`, and the unit has one when any of its repositories has it. `--planned` does not decide it, since a `--planned` unit may come with a change prepared beforehand.
- `bbrelay-runner`: implement the change with `openspec-apply-change` when the unit has one, or else carry out the assignment brief. It still commits on branch `<unit>` (created from the base branch when missing, with the planner's artifacts), leaves every working tree clean and never merges into the base branch.
- `bbrelay-verifier`: verify the runner's commits with `openspec-verify-change` and run the checks that the change names when the unit has one, or else verify them against the assignment brief and run the checks that it names. It still changes nothing in the unit's repositories.
- `bbrelay-archiver`: in each repository that has the change, sync the specs with `openspec-sync-specs`, archive it with `openspec-archive-change` and commit on branch `<unit>`; in a repository without it, skip both. Then merge branch `<unit>` into the base branch with `git merge --no-ff` in every repository. It still deletes no branch.
- `ROLE_CONTRACTS` in `bin/bbrelay` gets the same rule for the runner, the verifier and the archiver, so the contract line of every role card agrees with the skill. `RELEASED_FINGERPRINTS` gains the fingerprints of the three changed `SKILL.md` files; no earlier fingerprint is removed.
- Unchanged: `join` still requires each worker's OpenSpec skills (`OPENSPEC_SKILLS`), since one session handles units with and without a change; `archiver_violations` and every other Git check; the planner and coordinator skills; `VERSION` and `BOARD_FORMAT`.
- Tests: the skill text and role card tests cover the new rule, and two focused handover tests confirm that a merge-only archiver report is accepted.
- `README.md`, `CHANGELOG.md` (under `## [Unreleased]`) and `docs/validation.md` follow.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-skills`: "Role contracts" states the archiver's per-repository close and requires the role card to repeat each contract. New requirements define when a unit has an OpenSpec change and what the runner, the verifier and the archiver do with and without one.

## Impact

- Skills: `share/bbrelay/skills/bbrelay-runner/SKILL.md`, `bbrelay-verifier/SKILL.md` and `bbrelay-archiver/SKILL.md`. The `agents/openai.yaml` files and the coordinator and planner skills do not change.
- Code: `bin/bbrelay` (`ROLE_CONTRACTS` and the generated `RELEASED_FINGERPRINTS` block). No change to `OPENSPEC_SKILLS`, `role_card()`, the Git checks, the board or the message format.
- Tests: `tests/test_skills.py`, `tests/test_wait.py`, `tests/test_git_checks.py`.
- Docs: `README.md`, `CHANGELOG.md`, `docs/validation.md`.
- Operators: after updating to the release that ships this change, `bbrelay init` replaces the earlier copies of the three skills, and `join` refuses a session until it has run (requirement "Freshness by content").
- No new dependency (Python 3.9 or later, standard library only), and no release in this change.
