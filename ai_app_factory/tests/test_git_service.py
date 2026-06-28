# -*- coding: utf-8 -*-
"""
Unit tests for GitService.
CommandRunner is fully mocked — no real Git commands, filesystem writes, or network access.
"""

import unittest
from unittest.mock import MagicMock
from typing import List

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.core.command_runner import CommandRunner
from ai_app_factory.services.git_service import GitService


REPO = "/home/user/my_project"


def _ok(stdout: str = "") -> CommandResult:
    """Helper: successful CommandResult with optional stdout."""
    return CommandResult(
        command=["git"],
        exit_code=0,
        stdout=stdout,
        stderr="",
        success=True,
        duration_seconds=0.01,
        attempt_number=1,
    )


def _fail(stdout: str = "") -> CommandResult:
    """Helper: failed CommandResult."""
    return CommandResult(
        command=["git"],
        exit_code=1,
        stdout=stdout,
        stderr="error",
        success=False,
        duration_seconds=0.01,
        attempt_number=1,
    )


class TestGitService(unittest.TestCase):
    """Validates GitService command construction and delegation to CommandRunner."""

    def setUp(self) -> None:
        self.mock_runner = MagicMock(spec=CommandRunner)
        self.service = GitService(runner=self.mock_runner)

    def _cmd(self) -> List[str]:
        """Returns the command passed to run or run_checked."""
        if self.mock_runner.run_checked.called:
            return self.mock_runner.run_checked.call_args[0][0]
        return self.mock_runner.run.call_args[0][0]

    def _passed_cfg(self) -> CommandConfig:
        """Returns the CommandConfig passed to run or run_checked."""
        if self.mock_runner.run_checked.called:
            return self.mock_runner.run_checked.call_args[0][1]
        return self.mock_runner.run.call_args[0][1]

    # -------------------------------------------------------------------------
    # init
    # -------------------------------------------------------------------------

    def test_init_command(self) -> None:
        """Verify init sends `git init` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.init(REPO)
        self.assertEqual(self._cmd(), ["git", "init"])
        self.mock_runner.run_checked.assert_called_once()
        self.mock_runner.run.assert_not_called()

    def test_init_config_has_cwd_and_source(self) -> None:
        """Verify auto-generated config has correct cwd and GitService source."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.init(REPO)
        cfg = self._passed_cfg()
        self.assertEqual(cfg.cwd, REPO)
        self.assertEqual(cfg.source, "GitService")

    # -------------------------------------------------------------------------
    # clone
    # -------------------------------------------------------------------------

    def test_clone_command(self) -> None:
        """Verify clone sends `git clone <url> <dest>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.clone("https://github.com/user/repo.git", REPO)
        self.assertEqual(self._cmd(), ["git", "clone", "https://github.com/user/repo.git", REPO])

    # -------------------------------------------------------------------------
    # is_repo
    # -------------------------------------------------------------------------

    def test_is_repo_returns_true_on_success(self) -> None:
        """Verify is_repo returns True when git confirms inside a work tree."""
        self.mock_runner.run.return_value = _ok(stdout="true")
        self.assertTrue(self.service.is_repo(REPO))

    def test_is_repo_returns_false_on_failure(self) -> None:
        """Verify is_repo returns False when command fails."""
        self.mock_runner.run.return_value = _fail()
        self.assertFalse(self.service.is_repo(REPO))

    def test_is_repo_uses_run_not_run_checked(self) -> None:
        """Verify is_repo uses run (read-only — must not raise on non-repo paths)."""
        self.mock_runner.run.return_value = _fail()
        self.service.is_repo(REPO)
        self.mock_runner.run.assert_called_once()
        self.mock_runner.run_checked.assert_not_called()

    # -------------------------------------------------------------------------
    # status
    # -------------------------------------------------------------------------

    def test_status_command(self) -> None:
        """Verify status sends `git status --short` via run."""
        self.mock_runner.run.return_value = _ok(stdout="M file.py")
        self.service.status(REPO)
        self.assertEqual(self._cmd(), ["git", "status", "--short"])
        self.mock_runner.run_checked.assert_not_called()

    # -------------------------------------------------------------------------
    # current_branch
    # -------------------------------------------------------------------------

    def test_current_branch_command(self) -> None:
        """Verify current_branch sends the abbrev-ref HEAD command via run."""
        self.mock_runner.run.return_value = _ok(stdout="main")
        self.service.current_branch(REPO)
        self.assertEqual(self._cmd(), ["git", "rev-parse", "--abbrev-ref", "HEAD"])

    # -------------------------------------------------------------------------
    # list_branches
    # -------------------------------------------------------------------------

    def test_list_branches_command(self) -> None:
        """Verify list_branches sends `git branch` via run."""
        self.mock_runner.run.return_value = _ok(stdout="* main\n  develop")
        self.service.list_branches(REPO)
        self.assertEqual(self._cmd(), ["git", "branch"])

    # -------------------------------------------------------------------------
    # create_branch
    # -------------------------------------------------------------------------

    def test_create_branch_command(self) -> None:
        """Verify create_branch sends `git branch <name>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.create_branch(REPO, "feature/new-ui")
        self.assertEqual(self._cmd(), ["git", "branch", "feature/new-ui"])
        self.mock_runner.run.assert_not_called()

    # -------------------------------------------------------------------------
    # checkout
    # -------------------------------------------------------------------------

    def test_checkout_command(self) -> None:
        """Verify checkout sends `git checkout <branch>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.checkout(REPO, "develop")
        self.assertEqual(self._cmd(), ["git", "checkout", "develop"])

    # -------------------------------------------------------------------------
    # add
    # -------------------------------------------------------------------------

    def test_add_all_files(self) -> None:
        """Verify add with no paths stages everything with `git add .`"""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.add(REPO)
        self.assertEqual(self._cmd(), ["git", "add", "."])

    def test_add_specific_paths(self) -> None:
        """Verify add with specific paths stages only those files."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.add(REPO, paths=["file1.py", "file2.py"])
        self.assertEqual(self._cmd(), ["git", "add", "file1.py", "file2.py"])

    # -------------------------------------------------------------------------
    # commit
    # -------------------------------------------------------------------------

    def test_commit_command(self) -> None:
        """Verify commit sends `git commit -m <message>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.commit(REPO, "Initial commit")
        self.assertEqual(self._cmd(), ["git", "commit", "-m", "Initial commit"])

    # -------------------------------------------------------------------------
    # log
    # -------------------------------------------------------------------------

    def test_log_command(self) -> None:
        """Verify log sends `git log --max-count=N --oneline` via run."""
        self.mock_runner.run.return_value = _ok(stdout="abc123 feat: added module")
        self.service.log(REPO, max_count=5)
        self.assertEqual(self._cmd(), ["git", "log", "--max-count=5", "--oneline"])
        self.mock_runner.run_checked.assert_not_called()

    # -------------------------------------------------------------------------
    # create_tag / list_tags
    # -------------------------------------------------------------------------

    def test_create_lightweight_tag(self) -> None:
        """Verify create_tag with no message creates a lightweight tag."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.create_tag(REPO, "v1.0.0")
        self.assertEqual(self._cmd(), ["git", "tag", "v1.0.0"])

    def test_create_annotated_tag(self) -> None:
        """Verify create_tag with a message creates an annotated tag."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.create_tag(REPO, "v1.0.0", message="Release 1.0.0")
        self.assertEqual(self._cmd(), ["git", "tag", "-a", "v1.0.0", "-m", "Release 1.0.0"])

    def test_list_tags_command(self) -> None:
        """Verify list_tags sends `git tag --list` via run."""
        self.mock_runner.run.return_value = _ok(stdout="v1.0.0\nv1.1.0")
        self.service.list_tags(REPO)
        self.assertEqual(self._cmd(), ["git", "tag", "--list"])
        self.mock_runner.run_checked.assert_not_called()

    # -------------------------------------------------------------------------
    # Remotes
    # -------------------------------------------------------------------------

    def test_add_remote_command(self) -> None:
        """Verify add_remote sends `git remote add <name> <url>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.add_remote(REPO, "origin", "https://github.com/user/repo.git")
        self.assertEqual(
            self._cmd(),
            ["git", "remote", "add", "origin", "https://github.com/user/repo.git"]
        )

    def test_update_remote_command(self) -> None:
        """Verify update_remote sends `git remote set-url <name> <url>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.update_remote(REPO, "origin", "https://github.com/user/new-repo.git")
        self.assertEqual(
            self._cmd(),
            ["git", "remote", "set-url", "origin", "https://github.com/user/new-repo.git"]
        )

    def test_remove_remote_command(self) -> None:
        """Verify remove_remote sends `git remote remove <name>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.remove_remote(REPO, "origin")
        self.assertEqual(self._cmd(), ["git", "remote", "remove", "origin"])

    # -------------------------------------------------------------------------
    # push / pull / fetch
    # -------------------------------------------------------------------------

    def test_push_command(self) -> None:
        """Verify push sends `git push <remote> <branch>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.push(REPO, remote="origin", branch="main")
        self.assertEqual(self._cmd(), ["git", "push", "origin", "main"])

    def test_pull_command(self) -> None:
        """Verify pull sends `git pull <remote> <branch>` via run_checked."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.pull(REPO, remote="origin", branch="main")
        self.assertEqual(self._cmd(), ["git", "pull", "origin", "main"])

    def test_fetch_command(self) -> None:
        """Verify fetch sends `git fetch <remote>` via run (read-only)."""
        self.mock_runner.run.return_value = _ok()
        self.service.fetch(REPO, remote="origin")
        self.assertEqual(self._cmd(), ["git", "fetch", "origin"])
        self.mock_runner.run_checked.assert_not_called()

    # -------------------------------------------------------------------------
    # Config propagation
    # -------------------------------------------------------------------------

    def test_custom_config_is_propagated(self) -> None:
        """Verify caller-provided CommandConfig is passed through to CommandRunner."""
        cfg = CommandConfig(timeout=120.0, source="Tests", cwd=REPO)
        self.mock_runner.run_checked.return_value = _ok()
        self.service.init(REPO, config=cfg)
        _, passed_cfg = self.mock_runner.run_checked.call_args[0]
        self.assertIs(passed_cfg, cfg)

    def test_config_with_no_cwd_gets_repo_path(self) -> None:
        """Verify a config with no cwd gets the repo path injected."""
        cfg = CommandConfig(timeout=30.0)
        self.mock_runner.run_checked.return_value = _ok()
        self.service.init(REPO, config=cfg)
        _, passed_cfg = self.mock_runner.run_checked.call_args[0]
        self.assertEqual(passed_cfg.cwd, REPO)

    def test_source_tagged_as_git_service(self) -> None:
        """Verify auto-generated CommandConfig has source = 'GitService'."""
        self.mock_runner.run_checked.return_value = _ok()
        self.service.commit(REPO, "test commit")
        cfg = self._passed_cfg()
        self.assertEqual(cfg.source, "GitService")


if __name__ == "__main__":
    unittest.main()
