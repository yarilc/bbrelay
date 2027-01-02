"""Task 4.1: harness identification and the wait instruction of each harness."""

import re
import unittest

from .support import BoardTestCase, bbrelay, clean_environment

IDS = ("claude-code", "codex", "opencode", "pi", "antigravity-cli", "rovodev", "mistral-vibe")


class HarnessIdentificationTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def join_with(self, role, *arguments, **environment):
        return self.run_cli("join", role, *arguments, environment=clean_environment(**environment))

    def assertJoinedAs(self, role, harness, *arguments, **environment):
        result = self.join_with(role, *arguments, **environment)
        self.assertExit(result, 0)
        self.assertIn("Registered as %s (harness %s)." % (role, harness), result.stdout)
        self.assertEqual(bbrelay.read_registration(self.board, role)["harness"], harness)
        bbrelay.remove_registration(self.board, role)
        return result

    def test_profiles_cover_the_seven_harnesses(self):
        self.assertEqual(tuple(bbrelay.HARNESSES), IDS)
        self.assertEqual(
            bbrelay.OWN_VARIABLE_ORDER,
            ("codex", "antigravity-cli", "rovodev", "mistral-vibe",
             "claude-code", "opencode", "pi"),
        )

    def test_identified_by_ai_agent(self):
        self.assertJoinedAs("runner", "claude-code", AI_AGENT="claude-code_2-1-352_agent")
        self.assertJoinedAs("runner", "opencode", AI_AGENT="opencode")
        self.assertJoinedAs("runner", "pi", AI_AGENT="pi")

    def test_identified_by_the_harness_own_variables(self):
        self.assertJoinedAs("verifier", "codex", CODEX_THREAD_ID="0199-thread", CODEX_CI="1")
        self.assertJoinedAs("verifier", "antigravity-cli", ANTIGRAVITY_AGENT="1")
        self.assertJoinedAs("verifier", "rovodev", ROVODEV_CLI="1")
        self.assertJoinedAs("planner", "mistral-vibe", VIBE_SESSION="1")

    def test_ai_agent_before_mistral_vibe_session_variable(self):
        self.assertJoinedAs("runner", "claude-code",
                            AI_AGENT="claude-code_2-1-352_agent", VIBE_SESSION="1")

    def test_mistral_vibe_home_variable_alone_is_refused(self):
        result = self.join_with("runner", VIBE_HOME="/tmp/vibe-home")
        self.assertExit(result, 2)
        for identifier in IDS:
            self.assertIn(identifier, result.stderr)
        self.assertEqual(list(self.board.roles.iterdir()), [])

    def test_own_variables_of_harnesses_that_also_set_ai_agent(self):
        self.assertJoinedAs("planner", "claude-code", CLAUDECODE="1")
        self.assertJoinedAs("planner", "opencode", OPENCODE="1")
        self.assertJoinedAs("planner", "pi", PI_CODING_AGENT="true")

    def test_unknown_ai_agent_falls_back_to_own_variables(self):
        self.assertJoinedAs("archiver", "codex", AI_AGENT="another-agent", CODEX_THREAD_ID="x")

    def test_explicit_harness(self):
        self.assertJoinedAs("planner", "pi", "--harness", "pi", AI_AGENT="opencode")

    def test_unidentified_harness(self):
        result = self.join_with("runner")
        self.assertExit(result, 2)
        for identifier in IDS:
            self.assertIn(identifier, result.stderr)
        self.assertEqual(list(self.board.roles.iterdir()), [])

    def test_unknown_explicit_harness(self):
        result = self.join_with("runner", "--harness", "cursor", AI_AGENT="opencode")
        self.assertExit(result, 2)
        self.assertIn("rovodev", result.stderr)
        self.assertEqual(list(self.board.roles.iterdir()), [])


class WaitInstructionTest(BoardTestCase):
    def setUp(self):
        super().setUp()
        self.init_board()

    def instruction(self, role, harness):
        result = self.run_cli("join", role, "--harness", harness)
        self.assertExit(result, 0)
        token = next(line.split(": ", 1)[1] for line in result.stdout.splitlines()
                     if line.startswith("Session token: "))
        lines = [line for line in result.stdout.splitlines() if line.startswith("Wait for your turn.")]
        self.assertEqual(len(lines), 1, result.stdout)
        self.assertIn("Exit code 3 means no turn yet: run the same command again", result.stdout)
        return lines[0], token

    def test_claude_code_session_joins(self):
        text, token = self.instruction("runner", "claude-code")
        self.assertIn("`bbrelay wait --timeout 3600 --as runner:%s`" % token, text)
        self.assertIn("as a background command", text)
        self.assertIn("`run_in_background: true`", text)
        self.assertIn("end your turn until the command exits", text)

    def test_pi_session_joins(self):
        text, token = self.instruction("archiver", "pi")
        self.assertIn("`bbrelay wait --timeout 3600 --as archiver:%s`" % token, text)
        self.assertIn("in the foreground, with no tool timeout", text)

    def test_codex_session_joins(self):
        text, token = self.instruction("verifier", "codex")
        command = "`bbrelay wait --timeout 3600 --as verifier:%s`" % token
        self.assertIn("Codex never notifies when a background terminal exits", text)
        self.assertIn("start `bbrelay wait` immediately in the same turn", text)
        self.assertIn("NEVER end your turn while `bbrelay wait` is still running", text)
        self.assertIn("start %s with `exec_command`" % command, text)
        self.assertIn("call `write_stdin` on that session with empty `chars`", text)
        cell, direct = text.split("Otherwise", 1)
        self.assertIn("If your shell tools run from code cells, do it all in one cell", cell)
        self.assertIn('`// @exec: {"yield_time_ms": 3660000}`', cell)
        self.assertIn("`yield_time_ms: 300000`, staying in the `write_stdin` loop in that "
                      "cell until `bbrelay wait` exits", cell)
        self.assertIn("make the same calls directly", direct)
        self.assertIn("`yield_time_ms: 3660000` on `write_stdin`", direct)
        self.assertIn("stay in the `write_stdin` loop until `bbrelay wait` exits", direct)

    def test_wait_instruction_unknown_harness_fallback(self):
        expected = "Run `bbrelay wait --timeout 3600 --as runner:tok`."
        self.assertEqual(bbrelay.wait_instruction("unknown", "runner", "tok"), expected)
        self.assertEqual(bbrelay.wait_instruction(None, "runner", "tok"), expected)

    def test_rovo_dev_session_joins(self):
        text, token = self.instruction("planner", "rovodev")
        self.assertIn("`bbrelay wait --timeout 260 --as planner:%s`" % token, text)
        self.assertIn("in the foreground", text)
        self.assertIn("`timeout` set to 270", text)

    def test_mistral_vibe_session_joins(self):
        text, token = self.instruction("planner", "mistral-vibe")
        self.assertIn("`bbrelay wait --timeout 290 --as planner:%s`" % token, text)
        self.assertIn("in the foreground", text)
        self.assertIn("`timeout_seconds` set to 300", text)
        self.assertIn("It returns before that limit.", text)
        self.assertIn("tools.process.start", text)
        self.assertIn("does not notify you when a background process exits", text)

    def test_mistral_vibe_profile_matches_design(self):
        expected = {
            "name": "Mistral Vibe",
            "ai_agent": None,
            "variables": ("VIBE_SESSION",),
            "skills": ".vibe/skills/",
            "invoke": "/{skill}",
            "by_name": False,
            "strategy": "Foreground within a tool limit",
            "timeout": 290,
            "wait": "Run `{command}` in the foreground, with the bash tool's `timeout_seconds` "
                    "set to 300. It returns before that limit. Do not use `tools.process.start` "
                    "or background processes for `bbrelay wait`: Mistral Vibe does not notify "
                    "you when a background process exits.",
            "setup": "Trust the workspace in each Mistral Vibe session: Mistral Vibe reads "
                     "project skills only in a trusted workspace (or a subfolder of one).",
        }
        self.assertEqual(bbrelay.HARNESSES["mistral-vibe"], expected)

    def test_join_wait_command_extracts_for_every_harness(self):
        for identifier in IDS:
            with self.subTest(harness=identifier):
                result = self.run_cli("join", "runner", "--harness", identifier)
                self.assertExit(result, 0)
                token = next(line.split(": ", 1)[1] for line in result.stdout.splitlines()
                             if line.startswith("Session token: "))
                match = re.search(r"`(bbrelay wait [^`]*)`", result.stdout)
                self.assertIsNotNone(match, result.stdout)
                self.assertEqual(match.group(1),
                                 bbrelay.wait_command(identifier, "runner", token))
                bbrelay.remove_registration(self.board, "runner")

    def test_opencode_and_antigravity_sessions_join(self):
        text, token = self.instruction("runner", "opencode")
        self.assertIn("`bbrelay wait --timeout 3600 --as runner:%s`" % token, text)
        self.assertIn("`background: true`", text)
        self.assertIn("end your turn until the command exits", text)
        text, token = self.instruction("verifier", "antigravity-cli")
        self.assertIn("`bbrelay wait --timeout 3600 --as verifier:%s`" % token, text)
        self.assertIn("`run_command` with `WaitMsBeforeAsync: 500`", text)
        self.assertIn("end your turn until the command exits", text)

    def test_wait_default_timeout_follows_the_profile(self):
        for identifier in IDS:
            expected = (260.0 if identifier == "rovodev"
                        else 290.0 if identifier == "mistral-vibe"
                        else 3600.0)
            self.assertEqual(bbrelay.harness_timeout(identifier), expected)
        self.assertEqual(bbrelay.harness_timeout("unknown"), bbrelay.DEFAULT_TIMEOUT)

    def test_profiles_hold_the_q1_values(self):
        expected = {
            "claude-code": (".claude/skills/", "/bbrelay-runner"),
            "codex": (".agents/skills/", "$bbrelay-runner"),
            "opencode": (".agents/skills/", "@bbrelay-runner"),
            "pi": (".agents/skills/", "/skill:bbrelay-runner"),
            "antigravity-cli": (".agents/skills/", "/bbrelay-runner"),
            "rovodev": (".rovodev/skills/", "use the bbrelay-runner skill"),
            "mistral-vibe": (".vibe/skills/", "/bbrelay-runner"),
        }
        for identifier, (folder, invocation) in expected.items():
            self.assertEqual(bbrelay.HARNESSES[identifier]["skills"], folder)
            self.assertEqual(bbrelay.skill_invocation(identifier, "bbrelay-runner"), invocation)


if __name__ == "__main__":
    unittest.main()
