# Tasks

## 1. Repository scaffolding

- [x] 1.1 Add `.gitattributes` with `eol=lf` for `*.sh`, `*.py`, `*.json`, `*.md` and `bin/bbrelay`. Add `.gitignore` for `__pycache__/`, `*.pyc`, `.agents` and `.claude`. Verify that `git check-attr eol -- bin/bbrelay` reports `lf`, and that `git status` no longer lists `.agents/` or `.claude/`.
- [x] 1.2 Add `AGENTS.md` with the contributor guidelines of this repository and no Hull family block (design D17), and `CLAUDE.md` holding only `@AGENTS.md`. Add `VERSION` (`0.1.0`, design D14) and a Keep-a-Changelog `CHANGELOG.md` with an `[Unreleased]` section. Verify that `AGENTS.md` names Python 3.9 and the standard library as the only runtime, `python3 -m unittest` as the test command, and the release steps of group 7.
- [x] 1.3 Install the workspace privacy hooks from hull-core's script, without copying it: run `python3 -I ../hull-core/.github/scripts/privacy.py hooks install` from this checkout (design D17). Commit the scaffolding. Verify that `python3 -I ../hull-core/.github/scripts/privacy.py hooks status` reports the hooks as installed, and that the commit passed them.

## 2. Board core (`bbrelay-board`)

- [x] 2.1 Create `bin/bbrelay` (design D1): one Python 3.9+ file, standard library only, with the shebang `#!/usr/bin/env -S python3 -I`. It has subcommands, `--version`, and the exit codes `0`, `1`, `2`, `3` and `4`. Verify with `tests/test_cli.py`:
  - `--version` prints `VERSION`;
  - an unknown command exits `2`;
  - a planted `json.py` in the current directory is not imported (requirement "Isolated execution").
- [x] 2.2 Implement `init`, board discovery through `BBRELAY_ROOT` or the upward search, and the check of the board's format and CLI version (design D2, D15). Document the check and the steps to start a new board in `README.md`. Verify with `tests/test_board.py` that the requirements "Board creation", "Board discovery" and "Board version compatibility" behave as their scenarios state, including a second `init` that leaves an existing board unchanged, and a board from another CLI version refused by `init` and by the other commands.
- [x] 2.3 Implement message publication with `link()` and the header format (design D3). Verify with `tests/test_log.py`:
  - a race test with two processes and 200 iterations gives exactly one complete message per number;
  - a reader never sees a partial message;
  - a malformed header is reported, never parsed as a message.
- [x] 2.4 Implement `join`, the session tokens, the heartbeat, `leave`, and `release` with its terminal confirmation (design D5). Verify with `tests/test_roles.py` against the scenarios of "One session per role", "Session token", "Heartbeat" and "Leaving and releasing a role". Use a pseudo-terminal for the confirmation, and include a concurrent `join` race between two processes.
- [x] 2.5 Implement the single turn token and `status` (design D4). Verify with `tests/test_status.py` against the scenarios of "Single turn token" and "Board status", including a foreign file in `log/`.
- [x] 2.6 Start `README.md` with an overview, the board layout, and the commands and exit codes added in this group. Verify with `tests/test_readme.py`: every documented command, option and exit code exists in `bbrelay --help` and its subcommand help.

## 3. Blocking wait (`bbrelay-board`)

- [x] 3.1 Implement `wait` (design D6):
  - inotify on `log/` through `ctypes`, with a 2 s directory scan;
  - scan only when inotify is unavailable;
  - the result computed from the board state;
  - heartbeat updates every 30 s;
  - `--timeout`;
  - exit codes `0`, `3` and `4`.

  Verify with `tests/test_wait.py`:
  - an open assignment returns at once;
  - a report from another process returns within one second;
  - with inotify disabled through a test hook, a report returns within five seconds;
  - an idle timeout exits `3` with one line;
  - an expired deadline exits `4` for the coordinator.

  Skip the inotify cases on non-Linux hosts, with the reason.
- [x] 3.2 Verify the scenario "Report from another container": run the waiter in this session and the writer in a second container of the session engine (`--network=none`, the same workspace path bind-mounted). Record the latency in `docs/validation.md`. When the session has no usable engine, record the check as unavailable, with the reason.
- [x] 3.3 Document `wait`, its exit codes and the polling fallback in `README.md`. Verify with `tests/test_readme.py`.

## 4. Harness profiles (`bbrelay-board`)

Q1 phases A, B and B2 are recorded in design.md ("Harness matrix from the pinned sources" and "Harness sessions").

- [x] 4.1 Implement the harness profiles (design D7) for `claude-code`, `codex`, `opencode`, `pi`, `antigravity-cli` and `rovodev`, with the values of Q1: identifying variables, project skill folder, invocation form, wait strategy and `--timeout`. Make `join` identify the harness from `--harness`, then `AI_AGENT`, then the harness's own variables; refuse when none applies; and print the wait instruction. Verify with `tests/test_harness.py` against the scenarios of "Harness identification" and "Wait instruction per harness":
  - `AI_AGENT` values `claude-code_2-1-352_agent`, `opencode` and `pi`;
  - Codex detected from `CODEX_THREAD_ID`, Antigravity CLI from `ANTIGRAVITY_AGENT` and Rovo Dev from `ROVODEV_CLI`, each without `AI_AGENT`;
  - `--harness` overrides `AI_AGENT`;
  - an unidentified harness exits `2` and lists the ids;
  - the instruction and `--timeout` of each harness: 3600 for all but Rovo Dev, and 260 for Rovo Dev with the shell tool's `timeout` at 270; for Codex, both the code cell form and the direct form.
- [x] 4.2 Add a README section with each harness's skill folder, how to invoke a skill, its wait instruction, and the extra setup it needs (trusting the project in Pi, and `background_terminal_max_timeout` for Codex when its shell tools do not run from code cells), taken from the profiles. Verify with `tests/test_readme.py`: the README table matches the profiles.

## 5. Units and enforced cycle (`bbrelay-cycle`)

- [x] 5.1 Implement `unit add`, the queue and the current unit (design D9). Verify with `tests/test_units.py` against the scenarios of "Unit queue" and "One unit in progress", including names that are invalid, duplicate or not a Git checkout.
- [x] 5.2 Implement `assign`, with `--deadline`, `report`, with the outcomes for each role, and `revoke` (design D10). Verify with `tests/test_cycle.py` against the scenarios of "Assignment", "Report outcomes" and "Revocation".
- [x] 5.3 Implement the frontier of the current unit, derived from the log, the round count, the escalation at the fifth `fail`, and the interactive `unit resume` and `unit abandon` (design D10). Verify with `tests/test_transitions.py`:
  - every row of the D10 table, with an assignment at the frontier accepted, one back accepted and one past it refused, the refusal naming the allowed roles;
  - the scenarios of "Enforced transitions" and "Frontier of the current unit", including a `fail` followed by a direct runner assignment, a `blocked` archiver followed by the runner, and a return to the runner after a `pass`;
  - the scenarios of "Round limit" and "Operator resume and abandon", with a pseudo-terminal for the confirmations.
- [x] 5.4 Implement the Git handover checks (design D11) with `git -C <repo>`, recording HEAD at the assignment and in runner reports. Verify with `tests/test_git_checks.py` on temporary repositories against the scenarios of:
  - "Planner handover state", "Runner handover state", "Verifier handover state";
  - "Archiver assignment state", "Archiver handover state";
  - "Units without repositories".

  The cases include a fast-forward merge and a deleted branch.
- [x] 5.5 Implement `log --unit` (requirement "Unit history"). Verify with `tests/test_cycle.py`: a unit with one failed round lists its steps in order with the recorded commits.
- [x] 5.6 Document units, the transition table, the round limit, deadlines, revocation, the Git checks and the operator commands in `README.md`. Verify with `tests/test_readme.py`.

## 6. Role skills (`bbrelay-skills`)

- [x] 6.1 Write the five skills under `share/bbrelay/skills/<name>/SKILL.md` (design D13). Their front matter has `name`, `description`, `license`, `compatibility`, `allowed-tools: Bash(bbrelay:*)` and `disable-model-invocation: true`, and no bbrelay version. Each body bootstraps the session through `join` and states the role contract and the limits shared by every role. Next to each `SKILL.md`, add `agents/openai.yaml` setting `policy.allow_implicit_invocation` to `false`. Verify with `tests/test_skills.py` that each skill:
  - has the front matter of the "Skill front matter" requirement, and the `agents/openai.yaml` of "Codex implicit invocation policy";
  - names its role, its OpenSpec skills and its forbidden actions, as the requirements "Role contracts" and "Contract limits for every role" state;
  - stays under 60 lines.
- [x] 6.2 Make the CLI find the skills at `share/bbrelay/skills/` from its own resolved path (design D14). Verify with `tests/test_skill_paths.py` against the scenarios of "Skills found relative to the CLI": from the checkout, from an extracted archive, and through a symbolic link to `bin/bbrelay`.
- [x] 6.3 Append the role card to every `wait` delivery (design D8). Verify with `tests/test_wait.py`: each role's delivery ends with its card, including the `report` and `wait` commands with its `--as` value.
- [x] 6.4 Add the released fingerprint list to the CLI: the SHA-256 of the normalized text of every role skill file that a release shipped (design D12). Add `tools/fingerprints.py`, which adds the fingerprints of the current skills to the list. Verify with `tests/test_fingerprints.py`:
  - normalization removes a UTF-8 BOM and turns CRLF into LF, and changes nothing else;
  - every skill file in the repository has its fingerprint in the list, as the requirement "Released fingerprint list is complete" states;
  - an edited skill without an updated list fails the test, naming the file;
  - running `tools/fingerprints.py` twice changes nothing.
- [x] 6.5 Make `init` write the skills as regular files to `.agents/skills/`, `.claude/skills/` and `.rovodev/skills/`. A file at a role skill path is replaced only when it matches a released fingerprint, and any other content is reported and kept. Make `init` print the invocation of each role skill for each harness. Implement `skills status` and `skills remove`. Verify with `tests/test_skill_install.py` against the scenarios of:
  - "Installation as copies" and "Own copies recognized by released fingerprints", including OpenSpec skills left untouched, a copy from an earlier release replaced, a modified copy kept, and a deleted `.bbrelay/`;
  - "Skill status and removal" and "Invocation instructions per harness".
- [x] 6.6 Make `join` refuse when a role skill in the session harness's folder differs from the CLI's text after normalization, and when a worker's folder lacks the role's OpenSpec skills. Verify with `tests/test_skill_install.py` against the scenarios of "Freshness by content", including CRLF copies and an update without skill changes, and of "Required OpenSpec skills".
- [x] 6.7 Document setting up a group in `README.md`: `init`, starting each session, trusting the workspace in Pi, and invoking the five skills in order with each harness's form. Verify with `tests/test_readme.py`.

## 7. Release archive (`bbrelay-release`)

- [x] 7.1 Write `tools/pack.py` (design D14): it builds `bbrelay-<version>.tar` with the layout of "Release archive layout", deterministically, and refuses as "Version checks before packing" states. Verify with `tests/test_pack.py`:
  - the entries, modes and owners of the archive;
  - two copies of the repository with different modes, timestamps and file order give the same bytes;
  - `tarfile` and GNU `tar -tvf` list the expected entries;
  - a version mismatch and a skill without fingerprint exit nonzero and write no archive.
- [x] 7.2 Verify the scenario "Two hosts, one archive": pack the same commit in this session and in a second container image with another Python (the Python 3.9 image of 8.2), and compare the SHA-256. Record both in `docs/validation.md`.
- [x] 7.3 Document in `README.md` the installation from a release (download, `SHA256SUMS` check, extraction, `PATH`), use from a checkout, the upgrade, which starts from a new board (design D15), and removal. Add a maintainer section on releasing: update `VERSION`, `CHANGELOG.md` and the CLI version, run `tools/fingerprints.py`, run the suite, pack, tag `v<version>`, and publish the archive with `SHA256SUMS`; a published asset is never replaced. Verify with `tests/test_readme.py`, including the archive name that matches `VERSION`.

## 8. Integration

- [x] 8.1 Write `tests/test_group.py`, a simulation of a full group: five sessions as separate processes, each looping on `wait`, `report` and `assign` as its role card states, on a temporary workspace with two Git repositories. Cover:
  - a unit with a failed round, a plan update, a pass and an archive;
  - a failed round fixed by the runner without a plan update;
  - a `blocked` answer;
  - a revocation after a deadline;
  - the escalation at the fifth `fail`;
  - a planned unit without a planner.

  Verify that the simulation passes and that `log --unit` matches the expected sequence.
- [x] 8.2 Run the unit suite under Python 3.9 in the Rocky Linux 9 image with `--interactive --network=none --read-only`, and under this session's Python. Verify that both pass, and record them in `docs/validation.md`.
- [x] 8.3 Create `docs/validation.md`, listing every check of this change with its result, or as unavailable in the session with the reason. Then run `openspec validate --all --strict`, `git diff --check`, and `python3 -I ../hull-core/.github/scripts/privacy.py check --ref refs/heads/<branch>` from this checkout. The privacy check needs this repository's public baseline in hull-core (design D17); until the hull-core family change adds it, record the check as unavailable, with the reason, and run it before the first push. Verify that everything else passes, that every check of groups 2 to 8 appears in `docs/validation.md`, and record the final run there.

## 9. Fixes from the verification

- [x] 9.1 Make the deadline texts match `wait` (design D6, D10): after a deadline, every `wait` of the coordinator exits `4` at once until a report or `revoke` closes the assignment, so no text may offer to wait again. Change the code-4 message of `wait` in `bin/bbrelay` so it names `bbrelay revoke` and says that more time means assigning the step again with a new deadline. Align "Deadlines and revocation" in `README.md` and the deadline step of the coordinator skill, which stays under 60 lines. Rebuild the fingerprint list with `python3 -I tools/fingerprints.py`; until `v0.1.0` is published the list may be rebuilt from the current skills (`AGENTS.md`). Verify with `tests/test_wait.py` against the scenarios "Deadline expired" and "Wait again after a deadline", and with `tests/test_skills.py`, `tests/test_readme.py` and `tests/test_fingerprints.py`.
- [x] 9.2 Make the freshness tests follow D15 (design D12): rewrite `test_cli_updated_without_skill_changes` so the board of the earlier CLI is removed and the newer CLI's `init` writes no role skill file and counts every copy as already current before `join` succeeds, and rename `test_cli_updated_with_changed_skills` after the scenario "Outdated copy". Align the freshness paragraph of `join` in `README.md`. Verify with `tests/test_skill_install.py` against the scenarios of "Freshness by content".
- [x] 9.3 Run the suite, `openspec validate --all --strict` and `git diff --check`, and record the checks of 9.1 and 9.2 in `docs/validation.md`.

## 10. Text corrections from the second verification

The second verification found texts narrower than the CLI. The operator chose, on 2026-12-26, to correct the texts and keep the behavior.

- [x] 10.1 Align "Verifier handover state" with design D11: only `pass` and `fail` get the Git checks, and a `blocked` report gets none. Verify with `tests/test_git_checks.py` against the scenarios "Verifier changes a file" and "Verifier blocked": on a modified tree, `pass` and `fail` are refused and `blocked` is accepted.
- [x] 10.2 Except `skills status` and `skills remove` from "Board discovery" and "Board version compatibility", as design D12 states, and state in "Skill status and removal" that both work on the workspace root of a board of any version, or else on the current directory. Verify with `tests/test_skill_install.py` against the scenario "Status on a board from another release".
- [x] 10.3 Let "Operator resume and abandon" close a queued unit as well as the current one, as the CLI does (design D9), and align the `unit abandon` paragraph of `README.md`. Verify with `tests/test_transitions.py` against the scenario "Abandon a queued unit", and with `tests/test_readme.py`.
- [x] 10.4 Correct design D16: the group simulation covers the cases of task 8.1, and the unit tests cover every refusal of D10 and D11. Add the Windows half of "Two hosts, one archive" to the follow-ups after closure.
- [x] 10.5 Run the suite, `openspec validate --all --strict` and `git diff --check`, and record the checks of group 10 in `docs/validation.md`.

## Follow-up after closure

- First real group run on one workspace: five sessions on at least three different harnesses, with one unit taken through a failed round to archive. The sessions get `bbrelay` from `bbrelay-toolchain`, or from this checkout's `bin/` on `PATH`. Record the idle wake-ups per hour of each harness, and check that the 3600 s and 260 s timeouts hold. Check the scenarios "No permission prompt on the CLI" and "No automatic loading" in a Claude Code, a Pi and a Codex session, and "Explicit invocation in Codex".
- Q2: measure the `wait` latency for writes from a process on the macOS host, and through WSL `/mnt/c`.
- The Windows half of the scenario "Two hosts, one archive": on a Windows host, pack the same commit with `tools/pack.py` under a Windows Python, from a checkout with `core.autocrlf=true`, and compare the SHA-256 with the archive of a Linux host (`docs/validation.md`, task 7.2).

## Workflow follow-up

- Archive the change after review, then sync `bbrelay-board`, `bbrelay-cycle`, `bbrelay-skills` and `bbrelay-release` to the main specs.
- Before the first push, the hull-core family change of `bbrelay-toolchain` adds this repository's initial commit to the public baselines of `.github/scripts/privacy.py` (design D17). Until then the pre-push hook refuses every ref.
- Publish `v0.1.0` as the maintainer section of `README.md` describes, once the operator asks for the push: run `tools/fingerprints.py`, pack, tag, and create the GitHub release with `bbrelay-0.1.0.tar` and `SHA256SUMS`. Run the privacy check on the tag before pushing it.
- `bbrelay-toolchain` then pins `v0.1.0` in its own change `add-bbrelay-toolchain`.
