## MODIFIED Requirements

### Requirement: Role contracts
Each role skill and its role card's contract line SHALL state the role's contract:
- the coordinator edits no repository;
- the planner writes only the unit's change artifacts and commits nothing;
- the runner commits on branch `<unit>` and never merges into the base branch;
- the verifier changes nothing in the unit's repositories;
- the archiver syncs, archives and commits in each repository with the unit's OpenSpec change, merges with `--no-ff` in every repository, and deletes no branch.

#### Scenario: Planner skill text
- **WHEN** a test reads the `bbrelay-planner` skill
- **THEN** it states that the planner uses `openspec-propose` and `openspec-update-change`, writes only the unit's change artifacts, and commits nothing

#### Scenario: Archiver skill text
- **WHEN** a test reads the `bbrelay-archiver` skill
- **THEN** it states that the archiver syncs with `openspec-sync-specs`, archives with `openspec-archive-change` and commits on branch `<unit>` in each repository that holds `openspec/changes/<unit>/`, skips the sync and the archive in a repository without it, merges with `git merge --no-ff` in every repository, and deletes no branch

#### Scenario: Archiver role card
- **WHEN** the archiver's `wait` delivers an assignment on unit `add-foo`
- **THEN** the contract line of its role card names `openspec/changes/add-foo/`, says to skip the sync and the archive in a repository without it, says to merge with `git merge --no-ff` in every repository, and says to delete no branch

## ADDED Requirements

### Requirement: OpenSpec change of a unit
The runner, verifier and archiver skills SHALL treat a repository of the unit as holding the unit's OpenSpec change when its working tree has the directory `openspec/changes/<unit>/`, and the unit as having an OpenSpec change when at least one of its repositories holds it. They SHALL NOT decide it from `--planned`.

#### Scenario: Planned unit with a prepared change
- **WHEN** unit `add-foo` was queued with `--planned`, and `repo-a`, one of its repositories, already holds `openspec/changes/add-foo/`
- **THEN** the runner, the verifier and the archiver treat `add-foo` as a unit with an OpenSpec change

#### Scenario: Change in one repository of two
- **WHEN** unit `add-foo` has the repositories `repo-a` and `repo-b`, and only `repo-a` holds `openspec/changes/add-foo/`
- **THEN** `add-foo` has an OpenSpec change, and the archiver treats `repo-b` as a repository without it

#### Scenario: Unit without a change
- **WHEN** unit `fix-bar` was queued with `--planned`, and none of its repositories holds `openspec/changes/fix-bar/`
- **THEN** the runner, the verifier and the archiver treat `fix-bar` as a unit without an OpenSpec change

### Requirement: Runner work with or without an OpenSpec change
When the unit has an OpenSpec change, the runner skill SHALL make the session implement it with `openspec-apply-change`. Otherwise it SHALL make the session carry out the assignment brief. In both cases the session SHALL commit on branch `<unit>`, created from the base branch when it is missing, commit the planner's change artifacts, leave every working tree clean, and never merge into the base branch.

#### Scenario: Runner on a unit with a change
- **WHEN** the runner's `wait` delivers an assignment on a unit with an OpenSpec change
- **THEN** the session implements the change with `openspec-apply-change`, commits the work and the planner's change artifacts on branch `<unit>`, and reports `done` with every working tree clean

#### Scenario: Runner on a unit without a change
- **WHEN** the runner's `wait` delivers an assignment on a unit without an OpenSpec change
- **THEN** the session carries out the brief without `openspec-apply-change`, commits its work on branch `<unit>` with every repository of the unit on that branch, and reports `done` with every working tree clean

### Requirement: Verifier check with or without an OpenSpec change
When the unit has an OpenSpec change, the verifier skill SHALL make the session verify the runner's commits with `openspec-verify-change` and run the checks that the change names. Otherwise it SHALL make the session verify the runner's commits against the assignment brief and run the checks that the brief names. In both cases the session SHALL change nothing in the unit's repositories.

#### Scenario: Verifier on a unit with a change
- **WHEN** the verifier's `wait` delivers an assignment on a unit with an OpenSpec change
- **THEN** the session verifies the runner's commits with `openspec-verify-change`, runs the checks that the change names, and leaves every working tree as it found it

#### Scenario: Verifier on a unit without a change
- **WHEN** the verifier's `wait` delivers an assignment on a unit without an OpenSpec change
- **THEN** the session verifies the runner's commits against the brief without `openspec-verify-change`, runs the checks that the brief names, reports `pass` or `fail`, and leaves every working tree as it found it

### Requirement: Archiver close in each repository
In each repository of the unit that holds the unit's OpenSpec change, the archiver skill SHALL make the session sync the specs with `openspec-sync-specs`, archive the change with `openspec-archive-change` and commit the result on branch `<unit>`. In a repository without it, the session SHALL skip the sync and the archive. In every repository it SHALL then merge branch `<unit>` into the base branch with `git merge --no-ff`, and delete no branch.

#### Scenario: Merge-only close
- **WHEN** the archiver's `wait` delivers an assignment on a unit without an OpenSpec change
- **THEN** the session runs neither `openspec-sync-specs` nor `openspec-archive-change`, merges branch `<unit>` into the base branch with `git merge --no-ff` in every repository, keeps branch `<unit>`, and bbrelay accepts its `done` report under "Archiver handover state"

#### Scenario: Archive in one repository of two
- **WHEN** unit `add-foo` has the repositories `repo-a` and `repo-b`, and only `repo-a` holds `openspec/changes/add-foo/`
- **THEN** the session syncs, archives and commits on branch `add-foo` in `repo-a` only, merges `add-foo` with `git merge --no-ff` in both repositories, and bbrelay accepts its `done` report
