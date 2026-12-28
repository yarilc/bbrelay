"""Task 5.4: the Git state checked at each handover (design D11)."""

import unittest

from .support import NEEDS_GIT, GroupTestCase, clean_environment, git, make_repository


@NEEDS_GIT
class HandoverTestCase(GroupTestCase):
    planned = ()

    def setUp(self):
        super().setUp()
        self.repo = make_repository(self.root / "repo-a")
        self.other = make_repository(self.root / "repo-b")
        self.unit_add("add-foo", "--repos", "repo-a,repo-b", *self.planned)
        self.change = self.repo / "openspec" / "changes" / "add-foo"

    def plan(self):
        self.cli_assign("planner")
        self.change.mkdir(parents=True)
        (self.change / "proposal.md").write_text("Plan.\n", encoding="utf-8")
        self.cli_report("planner", "done")

    def run_unit(self, text="foo\n"):
        self.cli_assign("runner")
        for repository in (self.repo, self.other):
            if git(repository, "branch", "--show-current") != "add-foo":
                git(repository, "switch", "-q", "-c", "add-foo")
            (repository / "foo.txt").write_text(text, encoding="utf-8")
            git(repository, "add", "-A")
            git(repository, "commit", "-q", "-m", "Add foo")
        self.cli_report("runner", "done")

    def verified(self):
        self.plan()
        self.run_unit()
        self.step("verifier", "pass")

    def merge(self, *options):
        for repository in (self.repo, self.other):
            git(repository, "switch", "-q", "main")
            git(repository, "merge", "-q", *options, "add-foo")

    def assertRefused(self, result, *expected):
        self.assertExit(result, 2)
        for text in expected:
            self.assertIn(text, result.stderr)
        self.assertIn("nothing was written", result.stderr)


class PlannerHandoverTest(HandoverTestCase):
    def test_planner_edits_a_source_file(self):
        self.cli_assign("planner")
        (self.repo / "README.md").write_text("Changed.\n", encoding="utf-8")
        before = self.tree()
        result = self.cli_report("planner", "done", code=2)
        self.assertRefused(result, "repo-a: changes outside openspec/changes/add-foo/: README.md")
        self.assertNotIn("repo-b", result.stderr)
        self.assertEqual(self.state().holder, "planner")
        self.assertEqual(before, self.tree())

    def test_planner_commits(self):
        self.cli_assign("planner")
        self.change.mkdir(parents=True)
        (self.change / "proposal.md").write_text("Plan.\n", encoding="utf-8")
        git(self.other, "commit", "-q", "--allow-empty", "-m", "Planner commit")
        result = self.cli_report("planner", "done", code=2)
        self.assertRefused(result, "repo-b: HEAD moved since the assignment")
        self.assertNotIn("repo-a:", result.stderr)

    def test_planner_changes_only_its_change(self):
        self.plan()
        self.assertEqual(self.state().current.allowed[-1], "runner")

    def test_planner_blocked_is_not_checked(self):
        self.cli_assign("planner")
        (self.repo / "README.md").write_text("Changed.\n", encoding="utf-8")
        self.cli_report("planner", "blocked")


class RunnerHandoverTest(HandoverTestCase):
    def test_uncommitted_work(self):
        self.plan()
        self.cli_assign("runner")
        for repository in (self.repo, self.other):
            git(repository, "switch", "-q", "-c", "add-foo")
            git(repository, "add", "-A")
            git(repository, "commit", "-q", "--allow-empty", "-m", "Work")
        (self.other / "README.md").write_text("Uncommitted.\n", encoding="utf-8")
        result = self.cli_report("runner", "done", code=2)
        self.assertRefused(result, "repo-b: the working tree is not clean: README.md")
        self.assertEqual(self.state().holder, "runner")

    def test_untracked_file_and_wrong_branch(self):
        self.plan()
        self.cli_assign("runner")
        git(self.repo, "switch", "-q", "-c", "add-foo")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "Plan")
        (self.repo / "notes" / "deep").mkdir(parents=True)
        (self.repo / "notes" / "deep" / "todo.txt").write_text("x\n", encoding="utf-8")
        result = self.cli_report("runner", "done", code=2)
        self.assertRefused(result, "repo-a: the working tree is not clean: notes/deep/todo.txt",
                           "repo-b: on branch main, not add-foo")

    def test_detached_head(self):
        self.plan()
        self.cli_assign("runner")
        git(self.repo, "switch", "-q", "--detach")
        result = self.cli_report("runner", "done", code=2)
        self.assertRefused(result, "repo-a: HEAD is detached, not on branch add-foo")

    def test_accepted_runner_report(self):
        self.plan()
        self.run_unit()
        heads = {name: git(self.root / name, "rev-parse", "HEAD") for name in ("repo-a", "repo-b")}
        report = self.state().messages[-1]
        self.assertEqual(report.get("outcome"), "done")
        self.assertIn(heads["repo-a"], report.get("commits"))
        self.assertIn(heads["repo-b"], report.get("commits"))
        output = self.run_cli("status").stdout
        self.assertIn("Runner commits: repo-a %s, repo-b %s"
                      % (heads["repo-a"][:12], heads["repo-b"][:12]), output)


class VerifierHandoverTest(HandoverTestCase):
    def test_verifier_changes_a_file(self):
        self.plan()
        self.run_unit()
        self.cli_assign("verifier")
        (self.repo / "foo.txt").write_text("changed by the verifier\n", encoding="utf-8")
        for outcome in ("pass", "fail"):
            result = self.cli_report("verifier", outcome, code=2)
            self.assertRefused(result, "repo-a: the working tree is not clean: foo.txt")
            self.assertEqual(self.state().holder, "verifier")

    def test_verifier_blocked(self):
        # Task 10.1: a blocked report gets no Git check (design D11).
        self.plan()
        self.run_unit()
        self.cli_assign("verifier")
        (self.repo / "foo.txt").write_text("changed by the verifier\n", encoding="utf-8")
        self.cli_report("verifier", "blocked")
        state = self.state()
        self.assertEqual(state.holder, "coordinator")
        self.assertEqual(state.messages[-1].get("outcome"), "blocked")
        self.assertEqual(state.current.allowed[-1], "verifier")

    def test_verifier_after_a_new_commit(self):
        self.plan()
        self.run_unit()
        self.cli_assign("verifier")
        git(self.other, "commit", "-q", "--allow-empty", "-m", "Extra")
        result = self.cli_report("verifier", "fail", code=2)
        self.assertRefused(result, "repo-b: HEAD is", "not the runner's commit")


class ArchiverHandoverTest(HandoverTestCase):
    def test_branch_moved_after_the_verification(self):
        self.verified()
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "After the pass")
        before = self.tree()
        result = self.cli_assign("archiver", code=2)
        self.assertRefused(result, "repo-a: branch add-foo is at",
                           "Allowed: planner, runner, verifier")
        self.assertNotIn("repo-b:", result.stderr)
        self.assertEqual(before, self.tree())

    def test_fast_forward_merge(self):
        self.verified()
        self.cli_assign("archiver")
        self.merge("--ff-only")
        result = self.cli_report("archiver", "done", code=2)
        self.assertRefused(result, "repo-a: HEAD of main", "is not a merge commit",
                           "repo-b: HEAD of main")

    def test_branch_deleted(self):
        self.verified()
        self.cli_assign("archiver")
        self.merge("--no-ff", "-m", "Merge add-foo")
        git(self.other, "branch", "-q", "-d", "add-foo")
        result = self.cli_report("archiver", "done", code=2)
        self.assertRefused(result, "repo-b: branch add-foo no longer exists")
        self.assertNotIn("repo-a:", result.stderr)

    def test_merge_without_the_verified_commit(self):
        self.verified()
        self.cli_assign("archiver")
        for repository in (self.repo, self.other):
            git(repository, "switch", "-q", "-c", "other", "main")
            git(repository, "commit", "-q", "--allow-empty", "-m", "Other work")
            git(repository, "switch", "-q", "main")
            git(repository, "merge", "-q", "--no-ff", "-m", "Merge other", "other")
        result = self.cli_report("archiver", "done", code=2)
        self.assertRefused(result, "is not an ancestor of main")

    def test_accepted_archive(self):
        self.verified()
        self.cli_assign("archiver")
        self.merge("--no-ff", "-m", "Merge add-foo")
        self.cli_report("archiver", "done")
        self.assertEqual(self.state().unit_by_name["add-foo"].status, "archived")

    def test_archive_in_one_repository_and_merge_only_in_its_sibling(self):
        self.verified()
        self.cli_assign("archiver")
        archive = self.repo / "openspec" / "changes" / "archive"
        archive.mkdir(parents=True)
        git(self.repo, "mv", "openspec/changes/add-foo", "openspec/changes/archive/add-foo")
        git(self.repo, "commit", "-q", "-m", "Archive add-foo")
        self.merge("--no-ff", "-m", "Merge add-foo")
        self.cli_report("archiver", "done")
        self.assertEqual(self.state().unit_by_name["add-foo"].status, "archived")
        self.assertFalse((self.other / "openspec").exists())
        proposal = (self.repo / "openspec" / "changes" / "archive" / "add-foo" /
                    "proposal.md")
        self.assertTrue(proposal.is_file())


class MergeOnlyCloseTest(HandoverTestCase):
    planned = ("--planned",)

    def test_merge_only_close_of_a_unit_without_a_change(self):
        self.run_unit()
        self.step("verifier", "pass")
        self.cli_assign("archiver")
        self.merge("--no-ff", "-m", "Merge add-foo")
        self.cli_report("archiver", "done")
        self.assertEqual(self.state().unit_by_name["add-foo"].status, "archived")
        self.assertFalse((self.repo / "openspec").exists())
        self.assertFalse((self.other / "openspec").exists())
        for repository in (self.repo, self.other):
            self.assertTrue(git(repository, "branch", "--list", "add-foo").strip())


class UnitsWithoutRepositoriesTest(GroupTestCase):
    def test_unit_without_repositories(self):
        self.unit_add("add-foo", "--planned")
        self.cli_assign("runner")
        empty = self.temporary / "no-programs"
        empty.mkdir()
        environment = clean_environment(PATH=str(empty))
        result = self.run_cli("report", "done", "--file", self.text_file(), "--as",
                              "runner:" + self.tokens["runner"], "--assignment",
                              self.open_label(), environment=environment)
        self.assertExit(result, 0)
        self.assertNotIn("commits", self.state().messages[-1].fields)


if __name__ == "__main__":
    unittest.main()
