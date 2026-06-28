# -*- coding: utf-8 -*-
"""
Unit tests for GitManager.
GitService is fully mocked — no real Git commands, filesystem access, or network required.
"""

import unittest
from unittest.mock import MagicMock
from typing import List

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.managers.git_manager import (
    GitManager,
    GitManagerError,
    GitValidationError,
)
from ai_app_factory.services.git_service import GitService


REPO = "/home/user/my_project"


def _ok(stdout: str = "") -> CommandResult:
    """Helper: successful CommandResult."""
    return CommandResult(
        command=["git"], exit_code=0, stdout=stdout, stderr="",
        success=True, duration_seconds=0.01, attempt_number=1,
    )


class TestGitManager(unittest.TestCase):
    """Validates GitManager orchestration, delegation, and validation logic."""

    def setUp(self) -> None:
        self.mock_git = MagicMock(spec=GitService)
        self.manager = GitManager(git_service=self.mock_git)

    # -------------------------------------------------------------------------
    # Exception hierarchy
    # -------------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify GitValidationError is a subclass of GitManagerError."""
        self.assertTrue(issubclass(GitValidationError, GitManagerError))

    # -------------------------------------------------------------------------
    # _validate_repo_path
    # -------------------------------------------------------------------------

    def test_empty_repo_path_raises(self) -> None:
        """Verify empty repo path raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.init_repository("")
        with self.assertRaises(GitValidationError):
            self.manager.init_repository("   ")

    # -------------------------------------------------------------------------
    # _validate_branch_name
    # -------------------------------------------------------------------------

    def test_empty_branch_raises(self) -> None:
        """Verify empty branch name raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.create_branch(REPO, "")

    def test_branch_starting_with_dash_raises(self) -> None:
        """Verify branch name starting with '-' raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.create_branch(REPO, "-bad-branch")

    def test_branch_with_spaces_raises(self) -> None:
        """Verify branch name containing spaces raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.create_branch(REPO, "feature branch")

    # -------------------------------------------------------------------------
    # _validate_remote_name
    # -------------------------------------------------------------------------

    def test_empty_remote_raises(self) -> None:
        """Verify empty remote name raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.add_remote(REPO, "", "https://github.com/u/r.git")

    def test_remote_with_spaces_raises(self) -> None:
        """Verify remote name containing spaces raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.add_remote(REPO, "my remote", "https://github.com/u/r.git")

    # -------------------------------------------------------------------------
    # _validate_tag_name
    # -------------------------------------------------------------------------

    def test_empty_tag_raises(self) -> None:
        """Verify empty tag name raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.create_tag(REPO, "")

    def test_tag_with_spaces_raises(self) -> None:
        """Verify tag name containing spaces raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.create_tag(REPO, "v1 0 0")

    # -------------------------------------------------------------------------
    # _validate_commit_message
    # -------------------------------------------------------------------------

    def test_empty_commit_message_raises(self) -> None:
        """Verify empty commit message raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.commit_changes(REPO, "")

    def test_whitespace_only_commit_message_raises(self) -> None:
        """Verify whitespace-only commit message raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.commit_changes(REPO, "   ")

    # -------------------------------------------------------------------------
    # init_repository
    # -------------------------------------------------------------------------

    def test_init_repository_delegates(self) -> None:
        """Verify init_repository delegates to GitService.init."""
        self.mock_git.init.return_value = _ok()
        self.manager.init_repository(REPO)
        self.mock_git.init.assert_called_once_with(REPO, None)

    def test_init_repository_propagates_config(self) -> None:
        """Verify init_repository passes config to GitService."""
        cfg = CommandConfig(timeout=30.0)
        self.mock_git.init.return_value = _ok()
        self.manager.init_repository(REPO, config=cfg)
        self.mock_git.init.assert_called_once_with(REPO, cfg)

    # -------------------------------------------------------------------------
    # clone_repository
    # -------------------------------------------------------------------------

    def test_clone_repository_delegates(self) -> None:
        """Verify clone_repository delegates to GitService.clone."""
        self.mock_git.clone.return_value = _ok()
        self.manager.clone_repository("https://github.com/u/r.git", REPO)
        self.mock_git.clone.assert_called_once_with("https://github.com/u/r.git", REPO, None)

    def test_clone_empty_dest_raises(self) -> None:
        """Verify empty dest_path raises GitValidationError."""
        with self.assertRaises(GitValidationError):
            self.manager.clone_repository("https://github.com/u/r.git", "")
        self.mock_git.clone.assert_not_called()

    # -------------------------------------------------------------------------
    # is_repository
    # -------------------------------------------------------------------------

    def test_is_repository_returns_true(self) -> None:
        """Verify is_repository returns True when GitService confirms a repo."""
        self.mock_git.is_repo.return_value = True
        self.assertTrue(self.manager.is_repository(REPO))

    def test_is_repository_returns_false(self) -> None:
        """Verify is_repository returns False when GitService denies a repo."""
        self.mock_git.is_repo.return_value = False
        self.assertFalse(self.manager.is_repository(REPO))

    def test_is_repository_delegates(self) -> None:
        """Verify is_repository passes repo_path and config to GitService."""
        cfg = CommandConfig()
        self.mock_git.is_repo.return_value = True
        self.manager.is_repository(REPO, config=cfg)
        self.mock_git.is_repo.assert_called_once_with(REPO, cfg)

    # -------------------------------------------------------------------------
    # status
    # -------------------------------------------------------------------------

    def test_status_delegates(self) -> None:
        """Verify status delegates to GitService.status."""
        self.mock_git.status.return_value = _ok(stdout="M file.py")
        result = self.manager.status(REPO)
        self.mock_git.status.assert_called_once_with(REPO, None)
        self.assertEqual(result.stdout, "M file.py")

    # -------------------------------------------------------------------------
    # current_branch
    # -------------------------------------------------------------------------

    def test_current_branch_delegates(self) -> None:
        """Verify current_branch delegates to GitService."""
        self.mock_git.current_branch.return_value = _ok(stdout="main")
        self.manager.current_branch(REPO)
        self.mock_git.current_branch.assert_called_once_with(REPO, None)

    # -------------------------------------------------------------------------
    # list_branches
    # -------------------------------------------------------------------------

    def test_list_branches_delegates(self) -> None:
        """Verify list_branches delegates to GitService."""
        self.mock_git.list_branches.return_value = _ok(stdout="* main\n  develop")
        self.manager.list_branches(REPO)
        self.mock_git.list_branches.assert_called_once_with(REPO, None)

    # -------------------------------------------------------------------------
    # create_branch / checkout
    # -------------------------------------------------------------------------

    def test_create_branch_delegates(self) -> None:
        """Verify create_branch validates and delegates to GitService."""
        self.mock_git.create_branch.return_value = _ok()
        self.manager.create_branch(REPO, "feature/new-ui")
        self.mock_git.create_branch.assert_called_once_with(REPO, "feature/new-ui", None)

    def test_checkout_delegates(self) -> None:
        """Verify checkout validates and delegates to GitService."""
        self.mock_git.checkout.return_value = _ok()
        self.manager.checkout(REPO, "develop")
        self.mock_git.checkout.assert_called_once_with(REPO, "develop", None)

    def test_checkout_invalid_branch_raises(self) -> None:
        """Verify checkout raises on invalid branch name."""
        with self.assertRaises(GitValidationError):
            self.manager.checkout(REPO, "-invalid")
        self.mock_git.checkout.assert_not_called()

    # -------------------------------------------------------------------------
    # stage_changes / commit_changes
    # -------------------------------------------------------------------------

    def test_stage_all_delegates(self) -> None:
        """Verify stage_changes with no paths delegates to GitService.add."""
        self.mock_git.add.return_value = _ok()
        self.manager.stage_changes(REPO)
        self.mock_git.add.assert_called_once_with(REPO, None, None)

    def test_stage_specific_paths_delegates(self) -> None:
        """Verify stage_changes with specific paths passes them to GitService."""
        self.mock_git.add.return_value = _ok()
        self.manager.stage_changes(REPO, paths=["models/context.py"])
        self.mock_git.add.assert_called_once_with(REPO, ["models/context.py"], None)

    def test_commit_changes_delegates(self) -> None:
        """Verify commit_changes validates and delegates to GitService."""
        self.mock_git.commit.return_value = _ok()
        self.manager.commit_changes(REPO, "feat: initial commit")
        self.mock_git.commit.assert_called_once_with(REPO, "feat: initial commit", None)

    # -------------------------------------------------------------------------
    # create_tag / list_tags
    # -------------------------------------------------------------------------

    def test_create_lightweight_tag_delegates(self) -> None:
        """Verify create_tag without message delegates correctly."""
        self.mock_git.create_tag.return_value = _ok()
        self.manager.create_tag(REPO, "v1.0.0")
        self.mock_git.create_tag.assert_called_once_with(REPO, "v1.0.0", None, None)

    def test_create_annotated_tag_delegates(self) -> None:
        """Verify create_tag with message delegates annotated tag correctly."""
        self.mock_git.create_tag.return_value = _ok()
        self.manager.create_tag(REPO, "v1.0.0", message="Release 1.0.0")
        self.mock_git.create_tag.assert_called_once_with(REPO, "v1.0.0", "Release 1.0.0", None)

    def test_list_tags_delegates(self) -> None:
        """Verify list_tags delegates to GitService."""
        self.mock_git.list_tags.return_value = _ok(stdout="v1.0.0")
        self.manager.list_tags(REPO)
        self.mock_git.list_tags.assert_called_once_with(REPO, None)

    # -------------------------------------------------------------------------
    # Remote workflows
    # -------------------------------------------------------------------------

    def test_add_remote_delegates(self) -> None:
        """Verify add_remote validates and delegates to GitService."""
        self.mock_git.add_remote.return_value = _ok()
        self.manager.add_remote(REPO, "origin", "https://github.com/u/r.git")
        self.mock_git.add_remote.assert_called_once_with(
            REPO, "origin", "https://github.com/u/r.git", None
        )

    def test_update_remote_delegates(self) -> None:
        """Verify update_remote validates and delegates to GitService."""
        self.mock_git.update_remote.return_value = _ok()
        self.manager.update_remote(REPO, "origin", "https://github.com/u/new.git")
        self.mock_git.update_remote.assert_called_once_with(
            REPO, "origin", "https://github.com/u/new.git", None
        )

    def test_remove_remote_delegates(self) -> None:
        """Verify remove_remote validates and delegates to GitService."""
        self.mock_git.remove_remote.return_value = _ok()
        self.manager.remove_remote(REPO, "origin")
        self.mock_git.remove_remote.assert_called_once_with(REPO, "origin", None)

    def test_remove_remote_invalid_name_raises(self) -> None:
        """Verify remove_remote raises on invalid remote name."""
        with self.assertRaises(GitValidationError):
            self.manager.remove_remote(REPO, "")
        self.mock_git.remove_remote.assert_not_called()

    # -------------------------------------------------------------------------
    # push / pull / fetch
    # -------------------------------------------------------------------------

    def test_push_delegates(self) -> None:
        """Verify push validates and delegates to GitService."""
        self.mock_git.push.return_value = _ok()
        self.manager.push(REPO, remote="origin", branch="main")
        self.mock_git.push.assert_called_once_with(REPO, "origin", "main", None)

    def test_pull_delegates(self) -> None:
        """Verify pull validates and delegates to GitService."""
        self.mock_git.pull.return_value = _ok()
        self.manager.pull(REPO, remote="origin", branch="main")
        self.mock_git.pull.assert_called_once_with(REPO, "origin", "main", None)

    def test_fetch_delegates(self) -> None:
        """Verify fetch validates and delegates to GitService."""
        self.mock_git.fetch.return_value = _ok()
        self.manager.fetch(REPO, remote="origin")
        self.mock_git.fetch.assert_called_once_with(REPO, "origin", None)

    def test_push_invalid_branch_raises(self) -> None:
        """Verify push raises on invalid branch name."""
        with self.assertRaises(GitValidationError):
            self.manager.push(REPO, remote="origin", branch="-bad")
        self.mock_git.push.assert_not_called()

    def test_fetch_invalid_remote_raises(self) -> None:
        """Verify fetch raises on invalid remote name."""
        with self.assertRaises(GitValidationError):
            self.manager.fetch(REPO, remote="bad remote")
        self.mock_git.fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
