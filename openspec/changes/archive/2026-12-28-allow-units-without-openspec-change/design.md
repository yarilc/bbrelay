# Design

## Context

See proposal.md, "Why". The current state:

- `share/bbrelay/skills/bbrelay-runner/SKILL.md`, `bbrelay-verifier/SKILL.md` and `bbrelay-archiver/SKILL.md` name `openspec-apply-change`, `openspec-verify-change`, and `openspec-sync-specs` with `openspec-archive-change` as the work of every unit. Each file has 50 lines; `tests/test_skills.py` requires fewer than 60 (`test_skills_stay_short`), and no shipped skill file may contain `bbrelay.VERSION` or match `version|generated`, case ignored (`test_no_bbrelay_version`).
- `role_card()` in `bin/bbrelay` ends every delivery of `wait` with a `- Skills:` line from `OPENSPEC_SKILLS` and a `- Contract:` line from `ROLE_CONTRACTS[role].format(unit=...)`. The runner's entry starts "commit on branch `{unit}`", which `tests/test_wait.py` (`test_card_names_the_unit`) checks for unit `add-foo`.
- `join` refuses a worker whose harness folder lacks the role's `OPENSPEC_SKILLS` entries (requirement "Required OpenSpec skills").
- `archiver_violations()` checks, in every repository of the unit: the base branch exists, its HEAD has at least two parents, the verified commit is an ancestor of it, the working tree is clean, and branch `<unit>` exists. It never looks at `openspec/`. `runner_violations()` and `verifier_violations()` do not look at `openspec/` either.
- Coverage of merge-only closes today: `ArchiverHandoverTest.test_accepted_archive` in `tests/test_git_checks.py` merges with `--no-ff` without an archive commit. `tests/test_group.py` drives `tune-gamma`, a `--planned` unit without a change, and `add-alpha` and `fix-beta`, whose change is in `repo-a` only, through `tests/group_session.py`; its `archive()` already archives only where `openspec/changes/<unit>/` is a directory and merges everywhere. No test names the case.
- `RELEASED_FINGERPRINTS` holds one fingerprint for each skill file, the text that v0.1.0 and v0.2.0 shipped. `tools/fingerprints.py` adds the current ones and never removes any.
- `git merge --no-ff <unit>` makes no merge commit when branch `<unit>` has no commit beyond the base branch: it prints "Already up to date." (checked with Git on this host). See R1.

## Goals / Non-Goals

**Goals:**

- One observable criterion that the runner, the verifier and the archiver apply the same way, in the skills and in the role cards.
- Skill texts that a strict harness follows on a unit without an OpenSpec change, without reporting `blocked`.
- Tests that pin the new texts and name the merge-only close.

**Non-Goals:**

- Any change to the board, the message format, the cycle, the Git checks or `join`. `BOARD_FORMAT`, `VERSION`, `OPENSPEC_SKILLS`, `role_card()` and the `*_violations()` functions keep their code.
- Changes to the planner and coordinator skills, the `agents/openai.yaml` files, or the specs `bbrelay-board`, `bbrelay-cycle` and `bbrelay-release`.
- A CLI flag or board field that marks a unit as having no OpenSpec change (D1).
- Closing a repository whose branch `<unit>` has no commit beyond the base branch (R1).
- A release, and any change to the workspace's own board or installed skill copies.

## Decisions

### D1. The criterion is the directory `openspec/changes/<unit>/`

A repository of the unit holds the unit's OpenSpec change when its working tree has the directory `openspec/changes/<unit>/`; the unit has one when at least one of its repositories holds it (spec "OpenSpec change of a unit"). The working tree is the right place for every role: the planner commits nothing, so the runner finds the change uncommitted on the base branch, while the verifier and the archiver find it committed on branch `<unit>`. A copy below `openspec/changes/archive/` is not the directory itself, so it does not count.

Alternatives considered:
- `--planned`. Rejected by the operator: a `--planned` unit may come with a change prepared beforehand, and a unit with several repositories has the change in one of them only.
- A new `unit add` flag or board field. Rejected: it changes the board format, needs a `BOARD_FORMAT` increase, and asks the coordinator to predict what every role can see for itself.
- A line in each delivery that says whether the change exists. Rejected for now: it changes the delivery format and makes `wait` read the repositories, while each session can check one directory.

### D2. Skill texts

Only the `## Contract` section of each of the three skills changes; the front matter, "Start", "Loop" and "Limits for every role" stay byte for byte. The sections become, exactly:

`bbrelay-runner/SKILL.md` (52 lines):

```markdown
## Contract

- When a repository of the unit holds its OpenSpec change
  `openspec/changes/<unit>/`, implement the change with the
  `openspec-apply-change` skill. Otherwise carry out the assignment brief.
- Commit on branch `<unit>`, created from the base branch when it is
  missing, and leave every working tree clean. Commit the planner's change
  artifacts too.
- Never merge into the base branch.
- Outcomes: `done` when the work is committed, `blocked` with a question.
```

`bbrelay-verifier/SKILL.md` (53 lines):

```markdown
## Contract

- When a repository of the unit holds its OpenSpec change
  `openspec/changes/<unit>/`, verify the runner's commits with the
  `openspec-verify-change` skill, and run the checks that the change names.
  Otherwise verify them against the assignment brief, and run the checks
  that the brief names.
- Change nothing in the unit's repositories: keep scratch files outside
  them, and leave every working tree as you found it.
- Outcomes: `pass`, `fail` with each problem and whether it lies in the
  plan or in the implementation, or `blocked` with a question.
```

`bbrelay-archiver/SKILL.md` (53 lines):

```markdown
## Contract

- In each repository of the unit that holds its OpenSpec change
  `openspec/changes/<unit>/`, sync the change's specs with the
  `openspec-sync-specs` skill, archive the change with the
  `openspec-archive-change` skill, and commit the result on branch `<unit>`.
- In a repository without that change, skip the sync and the archive.
- Then, in every repository of the unit, merge the branch into the base
  branch with `git merge --no-ff`.
- Delete no branch.
- Outcomes: `done` when every merge is committed, `blocked` with a question.
```

Every new line is at most 76 columns wide, like the prose of the current files (only the front matter and the long command lines are wider). The texts contain neither `version` nor `generated`. For a unit without a change, "the plan" in the verifier's `fail` outcome is the brief; the coordinator's existing choice between planner and runner still applies.

Alternatives considered:
- A separate `## Units without an OpenSpec change` section in each skill. Rejected: the contract is where a strict harness looks for what it may do, and the extra heading costs lines toward the limit of 60.
- Naming `--planned` in the skills. Rejected by D1.

### D3. Role card contracts

`ROLE_CONTRACTS` in `bin/bbrelay` gets these three entries; the coordinator and planner entries do not change:

- runner: "commit on branch `{unit}` and leave every working tree clean. Never merge into the base branch. When a repository of the unit holds its OpenSpec change `openspec/changes/{unit}/`, implement it with `openspec-apply-change`; otherwise carry out the assignment brief."
- verifier: "change nothing in the unit's repositories, and leave every working tree as you found it. When a repository of the unit holds its OpenSpec change `openspec/changes/{unit}/`, verify the runner's commits with `openspec-verify-change` and run the checks that the change names; otherwise verify them against the assignment brief and run the checks that the brief names."
- archiver: "in each repository of the unit that holds its OpenSpec change `openspec/changes/{unit}/`, sync the specs, archive the change and commit on branch `{unit}`; in a repository without it, skip the sync and the archive. Then merge `{unit}` into the base branch with `git merge --no-ff` in every repository. Delete no branch."

The runner and verifier entries keep their current text as a prefix, so "commit on branch `add-foo`" stays in the runner's card. `{unit}` is the only placeholder, and the texts hold no other brace, since `role_card()` calls `str.format`. The `- Skills:` line keeps listing `OPENSPEC_SKILLS`: the role still uses those skills whenever the unit has a change.

Alternative: derive the card's contract from the skill file. Rejected: the card must stay one line per field, and the cards' wording is tested on its own.

### D4. `join` keeps requiring each worker's OpenSpec skills

`OPENSPEC_SKILLS` and the refusal of "Required OpenSpec skills" stay. One session takes every unit, with or without a change, and `join` runs before the coordinator queues units, so it cannot know whether a session will need the skills. A refusal later would strand an open assignment. Alternative: drop the check or make it optional per board. Rejected by the operator.

### D5. `archiver_violations` needs no change

On a merge-only close, `git merge --no-ff <unit>` on the base branch makes a merge commit whose second parent is the tip of branch `<unit>`, which the archiver assignment check pinned to the verified commit. So HEAD of the base branch has two parents, the verified commit is its ancestor, the merge leaves the working tree clean, and branch `<unit>` stays. In a repository with an archive commit, that commit's parent is the verified commit, so the same holds. No gap was found for closes where branch `<unit>` has commits beyond the base branch; R1 covers the case where it has none.

The change adds two focused tests in `tests/test_git_checks.py` (D6) that name the case, so a regression in `archiver_violations` fails a fast test with a precise name, not only `test_group`. They pass on the unchanged CLI: they pin existing behavior and have no red phase. A throwaway prototype of both, in a disposable clone of `main` at `8f49066`, passed during planning.

Alternative: make `archiver_violations` require that `openspec/changes/<unit>/` is gone from the base branch wherever it existed. Rejected: it adds a Git check and a `bbrelay-cycle` requirement, which the operator kept out of this change.

### D6. Tests

Red first, against the unchanged skills and `bin/bbrelay`:

- `tests/test_skills.py`:
  - `CONTRACTS` gains, for the runner, "When a repository of the unit holds its OpenSpec change `openspec/changes/<unit>/`, implement the change with the `openspec-apply-change` skill." and "Otherwise carry out the assignment brief."; for the verifier, "When a repository of the unit holds its OpenSpec change `openspec/changes/<unit>/`, verify the runner's commits with the `openspec-verify-change` skill, and run the checks that the change names." and "Otherwise verify them against the assignment brief, and run the checks that the brief names."; for the archiver, "In a repository without that change, skip the sync and the archive." and "Then, in every repository of the unit, merge the branch into the base branch with `git merge --no-ff`.". The existing entries stay. `test_role_contracts` compares them with `flat()` text, so line breaks do not matter.
  - `test_archiver_skill_text` (scenario "Archiver skill text"): the archiver body holds the first bullet of D2 as one flat sentence, the skip sentence, the merge sentence and "Delete no branch.".
  - `test_runner_skill_text` and `test_verifier_skill_text` (scenarios "Runner on a unit without a change" and "Verifier on a unit without a change"): the body holds the "When a repository ..." sentence and the "Otherwise ..." sentence of D2.
  - In `RoleCardMatchesTheSkillsTest`, `test_card_contract_follows_the_openspec_change`: for the runner, the verifier and the archiver, `role_card(role, "claude-code", "f" * 32, "add-foo")` holds "`openspec/changes/add-foo/`" and the role's "otherwise" clause of D3; the archiver's card also holds "in a repository without it, skip the sync and the archive", "with `git merge --no-ff` in every repository" and "Delete no branch.".
- `tests/test_wait.py`, next to `test_card_names_the_unit`: `test_card_names_the_unit_change` (scenario "Archiver role card"). For the runner, the verifier and the archiver in turn, it assigns the role on `add-foo`, waits, checks that the delivery holds "`openspec/changes/add-foo/`", checks for the archiver that it holds "merge `add-foo` into the base branch with `git merge --no-ff` in every repository", and reports `blocked` to close the assignment, as `test_each_worker_delivery_ends_with_its_card` does.

Characterization, green on the unchanged CLI (D5), in `tests/test_git_checks.py`:

- `HandoverTestCase` gets a class attribute `planned = ()`, and its `setUp` passes `*self.planned` to `unit_add`.
- `ArchiverHandoverTest.test_archive_in_one_repository_and_merge_only_in_its_sibling` (scenario "Archive in one repository of two"): after `verified()` and the archiver assignment, `repo-a` gets `openspec/changes/archive/`, `git mv openspec/changes/add-foo openspec/changes/archive/add-foo` and a commit on `add-foo`; then `merge("--no-ff", "-m", "Merge add-foo")`. The `done` report is accepted, the unit is archived, `repo-b` has no `openspec/` directory, and `main` of `repo-a` holds `openspec/changes/archive/add-foo/proposal.md`.
- `MergeOnlyCloseTest(HandoverTestCase)` with `planned = ("--planned",)`, test `test_merge_only_close_of_a_unit_without_a_change` (scenario "Merge-only close"): `run_unit()`, verifier `pass`, archiver assignment, `merge("--no-ff", "-m", "Merge add-foo")`. The `done` report is accepted, the unit is archived, neither repository has an `openspec/` directory, and branch `add-foo` still exists in both.

Both classes keep `@NEEDS_GIT` through `HandoverTestCase`, so they skip with the reason where Git is missing, as the other handover tests do.

### D7. Fingerprints

After the three skill edits, `python3 -I -B tools/fingerprints.py` adds one fingerprint to each of `bbrelay-runner/SKILL.md`, `bbrelay-verifier/SKILL.md` and `bbrelay-archiver/SKILL.md`. The fingerprints of the released texts stay: `init` and `skills remove` must recognize copies of v0.1.0 and v0.2.0 as outdated, not modified (requirement "Own copies recognized by released fingerprints"). A check compares the list with the one in `git show main:bin/bbrelay`: every earlier pair of path and fingerprint is still there, exactly those three paths gained one value each, and nothing else changed. A second run of the tool reports that `bin/bbrelay` is unchanged.

### D8. Documentation

- `README.md`, "Setting up a group", step 1: after the list of skills, add "`join` checks them for every worker, whether or not the units have an OpenSpec change."
- `README.md`, the contract list after "Each skill states its role's contract:": the archiver bullet becomes "the archiver syncs the specs, archives the change and commits in each repository that holds the unit's OpenSpec change, merges with `--no-ff` in every repository, and deletes no branch." The other bullets stay. A new paragraph follows the list: "A repository holds the unit's OpenSpec change when its working tree has `openspec/changes/<unit>/`, whether or not the unit was queued with `--planned`. When no repository of the unit holds one, the runner carries out the assignment brief, the verifier checks the commits against the brief and the checks that it names, and the archiver only merges."
- `README.md`, `bbrelay unit add`: "It is also the runner's branch and the OpenSpec change." becomes "It is also the runner's branch, and the name of the unit's OpenSpec change when it has one."
- `README.md`, "Git checks": after the table, add "A repository without the unit's OpenSpec change meets the archiver `done` row with the `--no-ff` merge alone."
- `CHANGELOG.md`: under `## [Unreleased]`, a `### Changed` section above `### Fixed` with one bullet: "The runner, verifier and archiver skills, and their role cards, handle units without an OpenSpec change. A repository holds the unit's change when its working tree has `openspec/changes/<unit>/`, whether or not the unit was queued with `--planned`. Without one, the runner carries out the assignment brief, the verifier checks the commits against the brief and its checks, and the archiver skips `openspec-sync-specs` and `openspec-archive-change` and only merges with `git merge --no-ff`. In a unit with several repositories, the archiver archives only where the change is. `join` still requires every worker's OpenSpec skills. After updating, run `bbrelay init` to replace the earlier copies of the three skills."
- `docs/validation.md`: a `## allow-units-without-openspec-change` section above `## fix-bbrelay-follow-race-and-docs`, with an `### Integration (<date>)` table, as earlier changes have.

Each Markdown code span stays on one line, since `tests/test_readme.py` reads code spans line by line.

### D9. Test environment

- Every host test run sets `TMPDIR` to a new private `0700` directory under `/tmp`, made with `mktemp -d /tmp/bbrelay-tests.XXXXXX` and removed afterwards. A directory below the workspace's `.scratch/` is wrong: `test_no_board` walks up from the temporary directory and finds the workspace's own `.bbrelay/`.
- Every run uses `python3 -B`, so no `__pycache__` is left in the checkout; `find . -name __pycache__` prints nothing afterwards.
- Python 3.9 runs in the cached Rocky Linux 9 image `459155a169a0`, with `podman run --rm --network=none --read-only`, the checkout bind-mounted read-only at its own path and a `/work` tmpfs, as recorded for `fix-bbrelay-follow-race-and-docs`. The image has no `git` and runs as root, so the Git-dependent tests and the unreadable-file test skip there. When the image or Podman is unavailable, the record says so with the reason.

## Risks / Trade-offs

- [R1] A repository whose branch `<unit>` has no commit beyond the base branch cannot get a merge commit: `git merge --no-ff` prints "Already up to date." Then `archiver_violations` refuses the `done` report, unless HEAD of the base branch already is a merge commit that contains the verified commit, in which case it accepts with no new merge. This predates the change and does not depend on OpenSpec, but it is more likely for a sibling repository that a unit lists and does not change. → Out of scope (decision 3 of the operator keeps the check). A unit lists the repositories it changes, the runner commits its work there on branch `<unit>`, the archiver reports `blocked` when it cannot merge, and the planner's report names the case as a follow-up.
- [R2] A brief that names no checks gives the verifier of a unit without a change nothing to run. → The verifier still verifies the commits against the brief and can report `fail` with the problem in the plan, or `blocked` with a question. The coordinator writes the brief; its skill does not change.
- [R3] A directory `openspec/changes/<unit>/` left over from another board with the same unit name would count as the unit's change. → Unit names are unique on a board, and the archiver moves each change below `openspec/changes/archive/`, so a leftover means an unfinished archive, which the planner or the runner sees and can report.
- [R4] Skill copies that sessions already use differ from the new texts. → `join` refuses a session until the operator runs `bbrelay init` after updating ("Freshness by content"); running groups keep their release until then. The CHANGELOG bullet says so.
- [R5] The skills grow toward the limit of 60 lines. → D2 brings them to 52 and 53 lines; `test_skills_stay_short` guards the limit.

## Migration Plan

No board migration: `BOARD_FORMAT` and the message format do not change. The change takes effect for a group when the operator installs a release that ships it, removes `.bbrelay/` and runs `bbrelay init`, as "Upgrades" in `README.md` describes; `init` replaces the earlier copies because their fingerprints stay in the list. To roll back, run `bbrelay skills remove` with this release before installing the earlier one, or the earlier `init` keeps the newer copies as modified and `join` refuses until they are removed.

## Open Questions

- Whether a later change should let the archiver close a repository whose branch `<unit>` has no commit beyond the base branch (R1). It does not change this change's specs, decisions or tasks.
