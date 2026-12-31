# Contributor guidelines

bbrelay is a dependency-free CLI that coordinates several agent harness
sessions on one workspace through a turn-based blackboard on the file system.
These guidelines apply to every contributor, human or agent.

## Runtime

- `bin/bbrelay` is one Python file. It needs Python 3.9 or later and the
  standard library only. Do not add third-party packages, and do not use
  language features newer than Python 3.9.
- The shebang is `#!/usr/bin/env -S python3 -I`. Keep isolated mode: agents
  run the CLI from the workspace, where a planted module must not be
  imported.
- `git` is the only external program the CLI runs, for the handover checks.

## Layout

- `bin/bbrelay`: the CLI.
- `share/bbrelay/skills/<name>/`: the bbrelay skills, the five role skills and
  `bbrelay-leave`, found from the CLI's own resolved path.
- `tests/`: the unit tests, standard library `unittest` only.
- `tools/`: maintainer scripts, such as the release packer.
- `docs/validation.md`: the record of every check that a change ran.
- `openspec/`: the specs and the changes that plan this repository.

## Working on a change

- Plan every change with OpenSpec under `openspec/changes/`, and keep the
  specs, the design and the tasks in step with the code.
- Write documentation, comments and commit messages in English.
- Boards are transient and are not upgraded (design D15 of `add-bbrelay`):
  a CLI refuses a board that another version created. Do not add board
  migrations. Increase `BOARD_FORMAT` in `bin/bbrelay` when the board layout
  or the message format changes.
- After editing a bbrelay skill in `share/bbrelay/skills/`, run
  `python3 -I tools/fingerprints.py`: the tests fail while a skill file has
  no fingerprint in the CLI's list. Never remove a fingerprint, since
  `init` and `skills remove` recognize the copies of earlier releases by it
  (design D12).
- Record each check that a change runs in `docs/validation.md`, with its
  result, or as unavailable with the reason.

## Tests

Run the suite from the repository root:

```bash
python3 -m unittest
```

Tests use temporary boards and temporary Git repositories, never the
workspace's own board. Tests that need Linux inotify skip elsewhere, with
the reason.

## Commits and pushes

- Commit and merge locally. Push only when the maintainer asks.
- Enable the privacy hooks on a pushing clone: run `python3 -I
  .github/scripts/privacy.py hooks install` from here, and run `python3 -I
  .github/scripts/privacy.py check --ref <ref>` for every branch and tag
  before pushing it. A clone that still has hooks from the `hull` monorepo,
  formerly `hull-core`, installed runs
  `python3 -I ../hull/.github/scripts/privacy.py hooks remove` first, because
  the installer refuses hook files it does not own.
- Never commit workstation paths, personal data or credentials.

## Releases

1. Update `VERSION`, `CHANGELOG.md`, the version in `bin/bbrelay`, and in
   `README.md` the version in its introduction and the tag, archive and
   folder names in "Installation".
2. Run `python3 -I tools/fingerprints.py` to add the shipped skills'
   fingerprints to the CLI.
3. Run the suite.
4. Commit on `main`, tag `v<version>` on `main`, and push the tag.
5. The tag runs `.github/workflows/release.yml`: it calls the CI workflow,
   checks the tag with `python3 -I tools/pack.py --check-tag`, packs the
   archive and `SHA256SUMS`, extracts the release notes with
   `python3 -I tools/pack.py --extract-notes`, checks the release files for
   privacy, attests their build provenance, and publishes the GitHub release
   with `gh release create --verify-tag`. A published asset is never
   replaced: a fix is a new version.
