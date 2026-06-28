# -*- coding: utf-8 -*-
"""
GitService module.
Dedicated Service Layer responsible for all Git CLI interactions.
Constructs Git commands and delegates execution exclusively to CommandRunner.
Contains no business logic, filesystem manipulation, or subprocess calls.
"""

from typing import List, Optional

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.core.command_runner import CommandRunner


class GitService:
    """
    Service layer abstraction over the Git CLI.

    Constructs Git commands and delegates all execution to CommandRunner.
    Every public method accepts a repository path and returns a CommandResult.
    Never invokes subprocess directly.

    Args:
        runner (CommandRunner): The shared execution engine instance.
    """

    def __init__(self, runner: CommandRunner) -> None:
        self._runner = runner

    # -------------------------------------------------------------------------
    # Public API — Repository Lifecycle
    # -------------------------------------------------------------------------

    def init(self, repo_path: str, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Initializes a new Git repository at the given path.

        Args:
            repo_path (str): Absolute path to the target directory.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(self._build_init_command(), self._cfg(repo_path, config))

    def clone(
        self, url: str, dest_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Clones a remote repository into the destination path.

        Args:
            url (str): Remote repository URL.
            dest_path (str): Local destination directory path.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_clone_command(url, dest_path), self._cfg(dest_path, config)
        )

    def is_repo(self, repo_path: str, config: Optional[CommandConfig] = None) -> bool:
        """
        Returns True if the given path contains an initialized Git repository.

        Args:
            repo_path (str): Path to check.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            bool: True if a valid Git repository, False otherwise.
        """
        result = self._runner.run(
            ["git", "rev-parse", "--is-inside-work-tree"], self._cfg(repo_path, config)
        )
        return result.success and result.stdout.strip() == "true"

    # -------------------------------------------------------------------------
    # Public API — Status & Branches
    # -------------------------------------------------------------------------

    def status(self, repo_path: str, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Returns the working tree status of the repository.

        Args:
            repo_path (str): Path to the repository.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result containing status output.
        """
        return self._runner.run(self._build_status_command(), self._cfg(repo_path, config))

    def current_branch(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Returns the currently checked-out branch name.

        Args:
            repo_path (str): Path to the repository.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result with branch name in stdout.
        """
        return self._runner.run(
            self._build_branch_command(current_only=True), self._cfg(repo_path, config)
        )

    def list_branches(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Lists all local branches in the repository.

        Args:
            repo_path (str): Path to the repository.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result with branch list in stdout.
        """
        return self._runner.run(
            self._build_branch_command(current_only=False), self._cfg(repo_path, config)
        )

    def create_branch(
        self, repo_path: str, branch_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Creates a new branch without switching to it.

        Args:
            repo_path (str): Path to the repository.
            branch_name (str): Name of the new branch.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            ["git", "branch", branch_name], self._cfg(repo_path, config)
        )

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
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_checkout_command(branch_name), self._cfg(repo_path, config)
        )

    # -------------------------------------------------------------------------
    # Public API — Staging & Committing
    # -------------------------------------------------------------------------

    def add(
        self, repo_path: str, paths: Optional[List[str]] = None, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Stages files for commit. Stages all changes if no paths are specified.

        Args:
            repo_path (str): Path to the repository.
            paths (List[str], optional): Specific paths to stage. Defaults to all (".").
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_add_command(paths), self._cfg(repo_path, config)
        )

    def commit(
        self, repo_path: str, message: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Commits staged changes with the given message.

        Args:
            repo_path (str): Path to the repository.
            message (str): Commit message.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_commit_command(message), self._cfg(repo_path, config)
        )

    def log(
        self, repo_path: str, max_count: int = 10, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Retrieves commit history from the repository.

        Args:
            repo_path (str): Path to the repository.
            max_count (int): Maximum number of commits to return.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result with log output in stdout.
        """
        return self._runner.run(
            ["git", "log", f"--max-count={max_count}", "--oneline"],
            self._cfg(repo_path, config)
        )

    # -------------------------------------------------------------------------
    # Public API — Tags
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
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_tag_command(tag_name, message), self._cfg(repo_path, config)
        )

    def list_tags(
        self, repo_path: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Lists all tags in the repository.

        Args:
            repo_path (str): Path to the repository.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result with tag list in stdout.
        """
        return self._runner.run(["git", "tag", "--list"], self._cfg(repo_path, config))

    # -------------------------------------------------------------------------
    # Public API — Remotes
    # -------------------------------------------------------------------------

    def add_remote(
        self, repo_path: str, name: str, url: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Adds a named remote to the repository.

        Args:
            repo_path (str): Path to the repository.
            name (str): Remote alias (e.g. "origin").
            url (str): Remote repository URL.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_remote_command("add", name, url), self._cfg(repo_path, config)
        )

    def update_remote(
        self, repo_path: str, name: str, url: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Updates the URL of an existing remote.

        Args:
            repo_path (str): Path to the repository.
            name (str): Remote alias to update.
            url (str): New remote URL.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_remote_command("set-url", name, url), self._cfg(repo_path, config)
        )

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
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            ["git", "remote", "remove", name], self._cfg(repo_path, config)
        )

    # -------------------------------------------------------------------------
    # Public API — Sync
    # -------------------------------------------------------------------------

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
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_push_command(remote, branch), self._cfg(repo_path, config)
        )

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
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run_checked(
            self._build_pull_command(remote, branch), self._cfg(repo_path, config)
        )

    def fetch(
        self, repo_path: str, remote: str = "origin", config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Fetches updates from a remote repository without merging.

        Args:
            repo_path (str): Path to the repository.
            remote (str): Remote alias.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Git command.
        """
        return self._runner.run(
            self._build_fetch_command(remote), self._cfg(repo_path, config)
        )

    # -------------------------------------------------------------------------
    # Private Command Builders
    # -------------------------------------------------------------------------

    def _build_init_command(self) -> List[str]:
        """Constructs the `git init` command."""
        return ["git", "init"]

    def _build_status_command(self) -> List[str]:
        """Constructs the `git status --short` command."""
        return ["git", "status", "--short"]

    def _build_branch_command(self, current_only: bool = False) -> List[str]:
        """Constructs a branch listing or current branch command."""
        if current_only:
            return ["git", "rev-parse", "--abbrev-ref", "HEAD"]
        return ["git", "branch"]

    def _build_checkout_command(self, branch_name: str) -> List[str]:
        """Constructs the `git checkout` command."""
        return ["git", "checkout", branch_name]

    def _build_add_command(self, paths: Optional[List[str]]) -> List[str]:
        """Constructs the `git add` command for specified or all paths."""
        if paths:
            return ["git", "add"] + paths
        return ["git", "add", "."]

    def _build_commit_command(self, message: str) -> List[str]:
        """Constructs the `git commit` command with the given message."""
        return ["git", "commit", "-m", message]

    def _build_push_command(self, remote: str, branch: str) -> List[str]:
        """Constructs the `git push` command."""
        return ["git", "push", remote, branch]

    def _build_pull_command(self, remote: str, branch: str) -> List[str]:
        """Constructs the `git pull` command."""
        return ["git", "pull", remote, branch]

    def _build_fetch_command(self, remote: str) -> List[str]:
        """Constructs the `git fetch` command."""
        return ["git", "fetch", remote]

    def _build_clone_command(self, url: str, dest: str) -> List[str]:
        """Constructs the `git clone` command."""
        return ["git", "clone", url, dest]

    def _build_remote_command(self, action: str, name: str, url: str) -> List[str]:
        """Constructs a `git remote` subcommand."""
        return ["git", "remote", action, name, url]

    def _build_tag_command(self, tag_name: str, message: Optional[str]) -> List[str]:
        """Constructs an annotated or lightweight tag command."""
        if message:
            return ["git", "tag", "-a", tag_name, "-m", message]
        return ["git", "tag", tag_name]

    # -------------------------------------------------------------------------
    # Internal Helper
    # -------------------------------------------------------------------------

    def _cfg(self, repo_path: str, config: Optional[CommandConfig]) -> CommandConfig:
        """
        Returns a CommandConfig with cwd set to repo_path and source tagged as GitService.

        Args:
            repo_path (str): Repository working directory.
            config (CommandConfig, optional): Caller-provided configuration.

        Returns:
            CommandConfig: Configuration guaranteed to have cwd and source set.
        """
        if config is not None:
            if config.cwd is None:
                config.cwd = repo_path
            return config
        return CommandConfig(cwd=repo_path, source="GitService")
