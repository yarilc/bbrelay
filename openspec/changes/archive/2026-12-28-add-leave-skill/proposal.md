# Proposal

## Why

`bbrelay leave --as <role>:<token>` frees a session's own role, but no skill tells a session when and how to run it. To end a session's role today the operator has to explain the command in each harness, and an agent left to itself may try `bbrelay release <role>`, which only the operator can run at a terminal, or edit `.bbrelay/`. One shipped skill that the operator invokes in any registered session gives every harness the same clean way out.

## What Changes

- New skill `bbrelay-leave`, at `share/bbrelay/skills/bbrelay-leave/SKILL.md` with `agents/openai.yaml`, with the same front matter rules and Codex policy as the role skills. Invoked in a session, it makes the session:
  - run `bbrelay leave --as <role>:<token>` with its own role and token;
  - leave anyway when it holds an open assignment, and tell the operator that the assignment stays open, for a new session of the role (`bbrelay wait`) or for the coordinator (`bbrelay revoke`);
  - stop or ignore its `bbrelay wait`, which exits with code 2 once the registration is gone, never run `bbrelay wait` again, and stop acting in the role;
  - run neither `bbrelay leave` nor `bbrelay release` and edit nothing in `.bbrelay/` when it holds no role or lost its token, and name `bbrelay release <role>` for the operator instead;
  - tell the operator what `bbrelay leave` printed when it fails;
  - keep the shared limits, and never leave or release another role.
- `bbrelay-leave` binds no role. `ROLES` stays the five roles, and so do `join`, `release`, `status`, `OUTCOMES`, `OPENSPEC_SKILLS`, `ROLE_CONTRACTS` and `role_card()`.
- The CLI ships six skills, 12 files. `skill_paths()` and `shipped_skills()` cover them, so `bbrelay init` installs 36 copies in the three folders, the `join` freshness check covers `bbrelay-leave` too, and `bbrelay skills status` and `bbrelay skills remove` list and remove it, along with its empty `agents/` and skill folders.
- `bbrelay init` keeps printing the five role skills in order for starting a group. After them, it prints in a separate block how to invoke `bbrelay-leave` in each harness.
- Messages that count or list all six skills say "bbrelay skills" instead of "role skills": in `init`, `skills status`, `skills remove`, the `join` freshness refusal, the missing skill file refusal and the `tools/pack.py` fingerprint refusal.
- `RELEASED_FINGERPRINTS` gains the two `bbrelay-leave` files through `tools/fingerprints.py`. Every earlier fingerprint stays: those of v0.1.0 and v0.2.0 and those that `allow-units-without-openspec-change` added. `tools/pack.py` packs and checks all six skills.
- Tests, `README.md`, `CHANGELOG.md` (`### Added` under `## [Unreleased]`) and `docs/validation.md` follow. `VERSION` stays `0.2.0` and `BOARD_FORMAT` stays `1`. The five role skills do not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `bbrelay-skills`: installation, fingerprints, freshness, status and removal, front matter, Codex policy and init hints cover the six bbrelay skills. New requirements define the leave skill: its behavior, an open assignment, a session without a registration or token, and its limits.
- `bbrelay-release`: the release archive holds the six skills, the pre-pack fingerprint check covers them, the CLI finds all of them next to itself, and `README.md` documents leaving a role.

## Impact

- Skills: new `share/bbrelay/skills/bbrelay-leave/SKILL.md` and `agents/openai.yaml`. The five role skills are unchanged.
- Code: `bin/bbrelay` gets `ROLE_SKILLS`, `LEAVE_SKILL` and `SKILL_NAMES`, and changes `skill_paths()`, `invocation_lines()`, `command_init`, `command_skills_remove`, a few messages and the fingerprint block. `tools/pack.py` gets a docstring and one message. `ROLES`, the board, the message format and the cycle do not change.
- Tests: `tests/test_skills.py`, `tests/test_skill_install.py`, `tests/test_skill_paths.py`, `tests/test_fingerprints.py`, `tests/test_pack.py`, `tests/test_readme.py`, `tests/test_wait.py`, `tests/test_roles.py`.
- Docs: `README.md`, `CHANGELOG.md`, `docs/validation.md`, and the `## Purpose` of `openspec/specs/bbrelay-skills/spec.md`, which a delta cannot change.
- Operators: after updating to the release that ships this change, `join` refuses a session until `bbrelay init` has installed `bbrelay-leave` ("Freshness by content").
- No new dependency (Python 3.9 or later, standard library only), and no release in this change.
