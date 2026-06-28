# -*- coding: utf-8 -*-
"""
BenchService module.
Encapsulates all Bench CLI operations as the first consumer of CommandRunner.
Responsible only for command construction and delegation.
Contains no subprocess logic, retry logic, logging, or business validation.
"""

from typing import List, Optional

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.core.command_runner import CommandRunner


class BenchService:
    """
    Service layer abstraction over the Frappe Bench CLI.

    Constructs Bench CLI commands and delegates all execution to CommandRunner.
    Every public method returns a CommandResult and never invokes subprocess directly.

    Args:
        runner (CommandRunner): The shared execution engine instance.
        bench_path (str): Absolute path to the bench directory.
    """

    def __init__(self, runner: CommandRunner, bench_path: str = ".") -> None:
        self._runner = runner
        self._bench_path = bench_path

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def create_app(self, app_name: str, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Creates a new Frappe application skeleton using `bench new-app`.

        Args:
            app_name (str): Name of the application to create.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_new_app_command(app_name)
        return self._runner.run_checked(command, self._with_cwd(config))

    def install_app(
        self, site_name: str, app_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Installs a Frappe app into the target site using `bench --site install-app`.

        Args:
            site_name (str): Target site name.
            app_name (str): Application to install.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_install_app_command(site_name, app_name)
        return self._runner.run_checked(command, self._with_cwd(config))

    def uninstall_app(
        self, site_name: str, app_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Uninstalls a Frappe app from the target site using `bench --site uninstall-app`.

        Args:
            site_name (str): Target site name.
            app_name (str): Application to uninstall.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_uninstall_app_command(site_name, app_name)
        return self._runner.run_checked(command, self._with_cwd(config))

    def new_site(self, site_name: str, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Creates a new Frappe site using `bench new-site`.

        Args:
            site_name (str): Name of the site to create.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_new_site_command(site_name)
        return self._runner.run_checked(command, self._with_cwd(config))

    def drop_site(self, site_name: str, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Drops a Frappe site using `bench drop-site`.

        Args:
            site_name (str): Name of the site to drop.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_drop_site_command(site_name)
        return self._runner.run_checked(command, self._with_cwd(config))

    def migrate(
        self, site_name: Optional[str] = None, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Runs database migrations using `bench migrate` or `bench --site migrate`.

        Args:
            site_name (str, optional): Target site for migration. If None, migrates all sites.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_migrate_command(site_name)
        return self._runner.run_checked(command, self._with_cwd(config))

    def build_assets(self, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Rebuilds frontend JS/CSS assets using `bench build`.

        Args:
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_build_assets_command()
        return self._runner.run_checked(command, self._with_cwd(config))

    def clear_cache(
        self, site_name: Optional[str] = None, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Clears Frappe cache using `bench clear-cache` or `bench --site clear-cache`.

        Args:
            site_name (str, optional): Target site. If None, clears cache for all sites.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_clear_cache_command(site_name)
        return self._runner.run_checked(command, self._with_cwd(config))

    def restart(self, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Restarts bench services using `bench restart`.

        Args:
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_restart_command()
        return self._runner.run(command, self._with_cwd(config))

    def list_apps(
        self, site_name: Optional[str] = None, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Lists installed applications using `bench list-apps` or `bench --site list-apps`.

        Args:
            site_name (str, optional): Target site. If None, lists all bench apps.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_list_apps_command(site_name)
        return self._runner.run(command, self._with_cwd(config))

    def version(self, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Returns the current Bench version using `bench version`.

        Args:
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Structured result of the Bench command.
        """
        command = self._build_version_command()
        return self._runner.run(command, self._with_cwd(config))

    # -------------------------------------------------------------------------
    # Private Command Builders
    # -------------------------------------------------------------------------

    def _build_new_app_command(self, app_name: str) -> List[str]:
        """Constructs the `bench new-app` command."""
        return ["bench", "new-app", app_name]

    def _build_install_app_command(self, site_name: str, app_name: str) -> List[str]:
        """Constructs the `bench --site install-app` command."""
        return ["bench", "--site", site_name, "install-app", app_name]

    def _build_uninstall_app_command(self, site_name: str, app_name: str) -> List[str]:
        """Constructs the `bench --site uninstall-app` command."""
        return ["bench", "--site", site_name, "uninstall-app", app_name]

    def _build_new_site_command(self, site_name: str) -> List[str]:
        """Constructs the `bench new-site` command."""
        return ["bench", "new-site", site_name]

    def _build_drop_site_command(self, site_name: str) -> List[str]:
        """Constructs the `bench drop-site` command."""
        return ["bench", "drop-site", site_name, "--force"]

    def _build_migrate_command(self, site_name: Optional[str]) -> List[str]:
        """Constructs the migrate command, optionally scoped to a specific site."""
        if site_name:
            return ["bench", "--site", site_name, "migrate"]
        return ["bench", "migrate"]

    def _build_build_assets_command(self) -> List[str]:
        """Constructs the `bench build` command."""
        return ["bench", "build"]

    def _build_clear_cache_command(self, site_name: Optional[str]) -> List[str]:
        """Constructs the clear-cache command, optionally scoped to a specific site."""
        if site_name:
            return ["bench", "--site", site_name, "clear-cache"]
        return ["bench", "clear-cache"]

    def _build_restart_command(self) -> List[str]:
        """Constructs the `bench restart` command."""
        return ["bench", "restart"]

    def _build_list_apps_command(self, site_name: Optional[str]) -> List[str]:
        """Constructs the list-apps command, optionally scoped to a specific site."""
        if site_name:
            return ["bench", "--site", site_name, "list-apps"]
        return ["bench", "list-apps"]

    def _build_version_command(self) -> List[str]:
        """Constructs the `bench version` command."""
        return ["bench", "version"]

    # -------------------------------------------------------------------------
    # Internal Helpers
    # -------------------------------------------------------------------------

    def _with_cwd(self, config: Optional[CommandConfig]) -> CommandConfig:
        """
        Returns a CommandConfig with `cwd` set to the bench path if not already configured.

        Args:
            config (CommandConfig, optional): Caller-provided configuration.

        Returns:
            CommandConfig: Configuration guaranteed to have a working directory.
        """
        if config is not None:
            if config.cwd is None:
                config.cwd = self._bench_path
            return config
        return CommandConfig(cwd=self._bench_path, source="BenchService")
