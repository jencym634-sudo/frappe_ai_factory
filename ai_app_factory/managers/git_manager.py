# -*- coding: utf-8 -*-
"""
GitManager module.
Business-level abstraction for Git repository lifecycle management and workflows.
Delegates all Git CLI operations to GitService.
Contains no command construction, subprocess calls, or filesystem manipulation.
"""

import re
from typing import List, Optional

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.services.git_service import GitService


class GitManagerError(Exception):
    """Base exception for GitManager business-level failures."""
    pass


class GitValidationError(GitManagerError):
    """Raised when a Git input fails business validation rules."""
    pass


class GitManager:
    """
    Orchestrates Git repository lifecycle and workflows.

    Responsibilities:
        - Initialize, clone, and detect repositories.
        - Manage branches, commits, tags, and remotes.
        - Push, pull, and fetch from remotes.

    All Git CLI interactions are delegated exclusively to GitService.

    Args:
        git_service (GitService): The injected Git CLI service.
    """

    def __init__(self, git_service: GitService) -> None:
        self._git = git_service

    # -------------------------------------------------------------------------
    # Repository Lifecycle
    # -------------------------------------------------------------------------

    def init_repository(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Initializes a new Git repository at the given path.

        Args:
            repo_path (str): Target directory path.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If repo_path fails validation.
        """
        self._validate_repo_path(repo_path)
        return self._git.init(repo_path, config)

    def clone_repository(
        self, url: str, dest_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Clones a remote repository into the destination path.

        Args:
            url (str): Remote repository URL.
            dest_path (str): Local destination directory path.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If dest_path fails validation.
        """
        self._validate_repo_path(dest_path)
        return self._git.clone(url, dest_path, config)

    def is_repository(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> bool:
        """
        Returns True if the given path contains an initialized Git repository.

        Args:
            repo_path (str): Path to check.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            bool: True if a valid Git repository, False otherwise.
        """
        self._validate_repo_path(repo_path)
        return self._git.is_repo(repo_path, config)

    def status(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Retrieves the working tree status of the repository.

        Args:
            repo_path (str): Path to the repository.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result containing status output.
        """
        self._validate_repo_path(repo_path)
        return self._git.status(repo_path, config)

    def current_branch(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Returns the name of the currently checked-out branch.

        Args:
            repo_path (str): Path to the repository.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result with branch name in stdout.
        """
        self._validate_repo_path(repo_path)
        return self._git.current_branch(repo_path, config)

    def list_branches(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Lists all local branches in the repository.

        Args:
            repo_path (str): Path to the repository.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result with branch list in stdout.
        """
        self._validate_repo_path(repo_path)
        return self._git.list_branches(repo_path, config)

    # -------------------------------------------------------------------------
    # Branch Workflows
    # -------------------------------------------------------------------------

    def create_branch(
        self, repo_path: str, branch_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Creates a new branch in the repository.

        Args:
            repo_path (str): Path to the repository.
            branch_name (str): Name of the new branch.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If branch_name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_branch_name(branch_name)
        return self._git.create_branch(repo_path, branch_name, config)

    def checkout(
        self, repo_path: str, branch_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Checks out the specified branch.

        Args:
            repo_path (str): Path to the repository.
            branch_name (str): Branch name to switch to.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If branch_name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_branch_name(branch_name)
        return self._git.checkout(repo_path, branch_name, config)

    # -------------------------------------------------------------------------
    # Commit Workflows
    # -------------------------------------------------------------------------

    def stage_changes(
        self, repo_path: str, paths: Optional[List[str]] = None,
        config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Stages files for commit. Stages all changes if no paths are provided.

        Args:
            repo_path (str): Path to the repository.
            paths (List[str], optional): Specific paths to stage.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.
        """
        self._validate_repo_path(repo_path)
        return self._git.add(repo_path, paths, config)

    def commit_changes(
        self, repo_path: str, message: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Commits staged changes with the given message.

        Args:
            repo_path (str): Path to the repository.
            message (str): Commit message.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If message fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_commit_message(message)
        return self._git.commit(repo_path, message, config)

    # -------------------------------------------------------------------------
    # Tag Workflows
    # -------------------------------------------------------------------------

    def create_tag(
        self, repo_path: str, tag_name: str, message: Optional[str] = None,
        config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Creates an annotated or lightweight tag.

        Args:
            repo_path (str): Path to the repository.
            tag_name (str): Name of the tag.
            message (str, optional): If provided, creates an annotated tag.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If tag_name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_tag_name(tag_name)
        return self._git.create_tag(repo_path, tag_name, message, config)

    def list_tags(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Lists all tags in the repository.

        Args:
            repo_path (str): Path to the repository.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.
        """
        self._validate_repo_path(repo_path)
        return self._git.list_tags(repo_path, config)

    # -------------------------------------------------------------------------
    # Remote Workflows
    # -------------------------------------------------------------------------

    def add_remote(
        self, repo_path: str, name: str, url: str,
        config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Adds a named remote to the repository.

        Args:
            repo_path (str): Path to the repository.
            name (str): Remote alias (e.g. "origin").
            url (str): Remote repository URL.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_remote_name(name)
        return self._git.add_remote(repo_path, name, url, config)

    def update_remote(
        self, repo_path: str, name: str, url: str,
        config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Updates the URL of an existing remote.

        Args:
            repo_path (str): Path to the repository.
            name (str): Remote alias to update.
            url (str): New remote URL.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_remote_name(name)
        return self._git.update_remote(repo_path, name, url, config)

    def remove_remote(
        self, repo_path: str, name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Removes a named remote from the repository.

        Args:
            repo_path (str): Path to the repository.
            name (str): Remote alias to remove.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_remote_name(name)
        return self._git.remove_remote(repo_path, name, config)

    def push(
        self, repo_path: str, remote: str = "origin", branch: str = "main",
        config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Pushes the local branch to a remote repository.

        Args:
            repo_path (str): Path to the repository.
            remote (str): Remote alias.
            branch (str): Branch to push.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If remote or branch name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_remote_name(remote)
        self._validate_branch_name(branch)
        return self._git.push(repo_path, remote, branch, config)

    def pull(
        self, repo_path: str, remote: str = "origin", branch: str = "main",
        config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Pulls changes from a remote branch.

        Args:
            repo_path (str): Path to the repository.
            remote (str): Remote alias.
            branch (str): Branch to pull.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If remote or branch name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_remote_name(remote)
        self._validate_branch_name(branch)
        return self._git.pull(repo_path, remote, branch, config)

    def fetch(
        self, repo_path: str, remote: str = "origin",
        config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Fetches updates from a remote repository without merging.

        Args:
            repo_path (str): Path to the repository.
            remote (str): Remote alias.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from GitService.

        Raises:
            GitValidationError: If remote name fails validation.
        """
        self._validate_repo_path(repo_path)
        self._validate_remote_name(remote)
        return self._git.fetch(repo_path, remote, config)

    # -------------------------------------------------------------------------
    # Private Validation Helpers
    # -------------------------------------------------------------------------

    def _validate_repo_path(self, repo_path: str) -> None:
        """
        Validates that the repository path is a non-empty, non-whitespace string.

        Raises:
            GitValidationError: If repo_path is empty or whitespace.
        """
        if not repo_path or not repo_path.strip():
            raise GitValidationError("Repository path cannot be empty or whitespace.")

    def _validate_branch_name(self, branch_name: str) -> None:
        """
        Validates a Git branch name.

        Rules:
            - Non-empty and non-whitespace.
            - Cannot start with '-'.
            - Cannot contain spaces.

        Raises:
            GitValidationError: If branch_name fails any rule.
        """
        if not branch_name or not branch_name.strip():
            raise GitValidationError("Branch name cannot be empty or whitespace.")
        if branch_name.startswith("-"):
            raise GitValidationError(
                f"Invalid branch name '{branch_name}': cannot start with '-'."
            )
        if " " in branch_name:
            raise GitValidationError(
                f"Invalid branch name '{branch_name}': cannot contain spaces."
            )

    def _validate_remote_name(self, remote_name: str) -> None:
        """
        Validates a Git remote alias.

        Rules:
            - Non-empty and non-whitespace.

        Raises:
            GitValidationError: If remote_name is empty or contains whitespace.
        """
        if not remote_name or not remote_name.strip():
            raise GitValidationError("Remote name cannot be empty or whitespace.")
        if " " in remote_name:
            raise GitValidationError(
                f"Invalid remote name '{remote_name}': cannot contain spaces."
            )

    def _validate_tag_name(self, tag_name: str) -> None:
        """
        Validates a Git tag name.

        Rules:
            - Non-empty and non-whitespace.

        Raises:
            GitValidationError: If tag_name is empty or contains whitespace.
        """
        if not tag_name or not tag_name.strip():
            raise GitValidationError("Tag name cannot be empty or whitespace.")
        if " " in tag_name:
            raise GitValidationError(
                f"Invalid tag name '{tag_name}': cannot contain spaces."
            )

    def _validate_commit_message(self, message: str) -> None:
        """
        Validates a Git commit message.

        Rules:
            - Non-empty.
            - Trimmed length must be greater than zero.

        Raises:
            GitValidationError: If message is empty or whitespace-only.
        """
        if not message or not message.strip():
            raise GitValidationError("Commit message cannot be empty or whitespace.")
