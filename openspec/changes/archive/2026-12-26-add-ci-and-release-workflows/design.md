# Design

## Context

See proposal.md for the motivation. `tools/pack.py` builds the deterministic `bbrelay-<version>.tar` and `SHA256SUMS` and refuses with exit 2 on a version mismatch, a skill without a fingerprint, or CRLF in a shipped file. `tests/support.py` runs it from a temporary copy (`cli_copy`) that holds no `CHANGELOG.md`. `.gitattributes` forces LF for `*.yaml` but not `*.yml`. `AGENTS.md` installs privacy hooks from `../hull-core/.github/scripts/privacy.py`. The tag `v0.1.0` already exists and was published by hand. `bbrelay-toolchain` workflows and `hull-core`'s `privacy.py` are read-only references for the shape of the checks; bbrelay stays independent of both (design D17 of `add-bbrelay`).

## Goals / Non-Goals

**Goals:**
- One required status check, `verify`, that cannot pass while any check failed or was skipped, both on its own and when `release.yml` calls `ci.yml`.
- Everything a workflow runs is a script or test in this repository that a maintainer can run locally with Python 3.9 and the standard library.

**Non-Goals:**
- Re-releasing or re-tagging `v0.1.0`; the workflow serves the next tag.
- Changing `bin/bbrelay`, the archive layout, `VERSION` or the role skills.
- Configuring branch protection, which is a GitHub setting the maintainer applies.
- ShellCheck or PowerShell analysis: the repository has no shell or PowerShell scripts.

## Decisions

### CI structure and the `verify` check

`ci.yml` has top-level `permissions: contents: read` and these jobs, all on `ubuntu-24.04`:
- `checks`, on Python 3.12: privacy, static and metadata checks, then the packaging dry run.
- `tests`, a matrix over `python: ['3.9', '3.12']` with `fail-fast: false` and the name `tests (Python ${{ matrix.python }})`. It runs `python3 -B -m unittest -v` from the repository root.
- `verify`: `needs: [checks, tests]`, `if: always()`, one step that fails unless `needs.checks.result` and `needs.tests.result` are both `success`.

Why: a matrix job named `verify` would report `verify (3.9)` and `verify (3.12)`, so no check named `verify` would exist. An aggregate job without `if: always()` is *skipped* when a need fails, and GitHub counts a skipped required check as passing. With `if: always()` and the explicit result test, a failure, skip or cancellation fails `verify`. When `release.yml` calls `ci.yml` from its own job `verify`, the checks appear as `verify / <job>`, and `release` needs the whole call. Alternative: one job that loops over two interpreters, rejected because `actions/setup-python` selects one Python per job and the logs would mix.

### Checkout and pins

- Every job checks out with `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1` and `fetch-depth: 0`: the privacy check walks the history from the baseline.
- Python comes from `actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0`.
- The release job attests with `actions/attest-build-provenance@4d101475d8b20a2381f78447822ac1eab6504dd8 # v4.2.2`.

These are the commits the family's kit workflows already pin, so no new upstream release is admitted here. A later move follows the update admission policy. `tests/test_workflows.py` keeps the list of allowed `owner/repo@sha # tag` pins, so a pin moves only together with the test.

### Static and metadata checks

These run in the `checks` job:
- `git diff --check "$(git hash-object -t tree /dev/null)" HEAD`;
- a scan of `git ls-files -z` with `grep -lI $'\r'`, which names the files and fails;
- `python3 -I -B tools/pack.py --check-tag "v$(cat VERSION)"`, which also runs the existing version and fingerprint checks.

`.gitattributes` adds `*.yml text eol=lf`.

### `tools/pack.py` flags

`--check-tag TAG` and `--extract-notes VERSION` form a mutually exclusive group, and with neither flag `pack.py` builds exactly as today. Both read `CHANGELOG.md` and write nothing; both exit 2 with the existing `pack.py: ... Nothing was written.` message on a refusal.

`--check-tag`:
- requires `TAG` to match `v[0-9]+\.[0-9]+\.[0-9]+` and to equal `v` + `VERSION`;
- runs the existing `check()`;
- requires `## [Unreleased]` before the first release section;
- requires exactly one `## [<VERSION>] - <YYYY-MM-DD>` heading, with a valid date and a non-blank body.

`--extract-notes` prints that body, without the heading and the next section, with one trailing newline.

Why in `pack.py`: it already owns the release checks, and one tool keeps the workflow short. Alternative: a new `tools/release.py`, rejected as a second entry point for the same metadata. The build path does not read `CHANGELOG.md`, so `cli_copy` and every existing `tests/test_pack.py` test keep working. The new tests write a `CHANGELOG.md` into their copy.

### Release workflow

`release.yml` runs on `push: tags: ['v[0-9]*.[0-9]*.[0-9]*']` with top-level `permissions: contents: read`. It has two jobs:
- `verify`, with `uses: ./.github/workflows/ci.yml` and `permissions: contents: read`;
- `release`, with `needs: verify` and `permissions: contents: write, id-token: write, attestations: write`.

The `release` job runs these steps:
1. Checkout with `fetch-depth: 0`, then Python 3.12.
2. `tools/pack.py --check-tag "$GITHUB_REF_NAME"`. A clean `dist/`, then `tools/pack.py --output dist` and `sha256sum -c SHA256SUMS` in `dist/`.
3. `tools/pack.py --extract-notes "$version"` into `$RUNNER_TEMP/RELEASE_NOTES.md`.
4. `privacy.py files dist/bbrelay-$version.tar dist/SHA256SUMS "$RUNNER_TEMP/RELEASE_NOTES.md"`.
5. Attestation over `dist/*`.
6. `gh release create "$tag" dist/bbrelay-*.tar dist/SHA256SUMS --title "bbrelay $tag" --notes-file "$RUNNER_TEMP/RELEASE_NOTES.md" --verify-tag`, with `GH_TOKEN: ${{ github.token }}`.

Event values reach `run:` only through `env:`, never by `${{ }}` interpolation inside a script. `gh release create` fails when the release exists, so a published asset is never replaced.

### Standalone privacy script

`.github/scripts/privacy.py` is a bbrelay file, written for this repository with the same check interface as the family's script.

It keeps:
- the subcommands `identity`, `staged`, `ci`, `check --ref <ref>`, `hooks install|status|remove` and `hook <event>`;
- the rules for author identities, e-mail addresses, home and volume paths, and the `BOUNDARIES` set holding only `daa8aa4badc7e2c3b81d318cbe818fb7dffa4bc8`, bbrelay's initial commit.

It differs in these ways:
- it adds a `files PATH...` subcommand that checks text files and the members of tar archives with the document rules;
- the hook files are `bbrelay-privacy.py` and `bbrelay-privacy.json`, and the lock is `.bbrelay-privacy.lock`;
- the pull request head comes from `BBRELAY_PRIVACY_PR_HEAD`;
- the repository records are `docs/validation.md`, `AGENTS.md` and `CLAUDE.md`;
- the shebang is `#!/usr/bin/env -S python3 -I`, it runs on Python 3.9, and it contains no `hull`, Hull path or kit-specific record.

`tests/test_privacy.py` enforces the absence of those names.

Alternative: run `hull-core`'s script in CI, rejected because it needs a second checkout and couples the projects.

`AGENTS.md` changes to `python3 -I .github/scripts/privacy.py hooks install` and `check --ref <ref>`. A clone that has the `hull-core` hooks installed runs `python3 -I ../hull-core/.github/scripts/privacy.py hooks remove` first, because the hook installer refuses files it does not own.

### Tests

The tests use the standard library only, with no YAML parser.

`tests/test_workflows.py` reads the workflows as text and checks:
- the triggers and the top-level `permissions`;
- that every `uses:` is local or in the allowed pin list, with its tag comment;
- that there is no `pull_request_target` and no `${{ github.event` inside a `run:` block;
- the `verify` job's `needs`, `if: always()` and result test;
- the matrix versions `3.9` and `3.12`, and `runs-on: ubuntu-24.04`;
- the release job's permissions, its `needs: verify`, the ordered presence of the check, pack, notes, privacy, attest and `gh release create ... --verify-tag` steps, and the tag pattern.

`tests/test_pack.py` adds:
- the `--check-tag` refusals: wrong version, malformed tags such as `v0.1`, `0.1.0` and `v0.1.0-rc.1`, a missing `[Unreleased]`, and a missing, undated or empty section;
- the `--extract-notes` output;
- the flags being mutually exclusive;
- a double pack of the repository into two folders, compared byte for byte, with each `SHA256SUMS` checked through `hashlib`.

`tests/test_privacy.py` builds temporary Git repositories and checks:
- that a clean commit passes and a personal address or home path in a document fails;
- that `files` flags a tar member with a workstation path and passes a clean archive;
- the baseline constant;
- that the hook files are named `bbrelay-privacy.*`;
- that the script names no other project.

A check of the real repository from the baseline skips, with the reason, when the clone lacks the baseline commit.

`tests/test_readme.py` checks the new installation and release guidance.

## Risks / Trade-offs

- [Python 3.9 is past its upstream end of life and may leave the `setup-python` manifest for `ubuntu-24.04`] → The job fails loudly; it never falls back silently. The maintainer then raises the floor in a separate change, with the `AGENTS.md` runtime rule.
- [Text-based workflow tests can miss YAML semantics] → They check the specific invariants the spec names, and GitHub rejects an invalid workflow at the first push. The validation record notes whether `actionlint` was available.
- [The standalone privacy script drifts from the family's rules] → It is owned and tested here; aligning with new family rules is a bbrelay change like any other.
- [The CI pins are not in `hull-core`'s update inventory, which covers the family's 18 repositories] → They equal pins the family already admits. Adding bbrelay to that inventory is a `hull-core` change outside this unit.
- [GitHub-only steps (attestation, release creation, the required check) cannot run locally] → The validation record runs every other step locally and marks these as unavailable with the reason; the first tagged release exercises them.
