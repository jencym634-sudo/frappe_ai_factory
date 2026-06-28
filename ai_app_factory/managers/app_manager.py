# -*- coding: utf-8 -*-
"""
AppManager module.
Business-level abstraction for Frappe application lifecycle management.
Delegates all Bench CLI operations to BenchService.
Contains no subprocess logic, command construction, or CLI knowledge.
"""

import re
from typing import List, Optional

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.services.bench_service import BenchService


class AppManagerError(Exception):
    """Base exception for AppManager business-level failures."""
    pass


class AppValidationError(AppManagerError):
    """Raised when an application name fails format or convention validation."""
    pass


# Frappe app names follow snake_case: lowercase letters, numbers, underscores.
# Cannot start with a number. Must be at least 2 characters.
_APP_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")


class AppManager:
    """
    Orchestrates the full lifecycle of Frappe applications.

    Responsibilities:
        - Create, install, and uninstall applications.
        - Detect and list existing applications.
        - Build assets and run migrations.
        - Restart services.

    All Bench CLI interactions are delegated exclusively to BenchService.

    Args:
        bench_service (BenchService): The injected Bench CLI service.
    """

    def __init__(self, bench_service: BenchService) -> None:
        self._bench = bench_service

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def create_app(
        self, app_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Creates a new Frappe application skeleton after validating its name.

        Args:
            app_name (str): Name of the application to create.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.

        Raises:
            AppValidationError: If app_name fails validation.
        """
        self._validate_app_name(app_name)
        name = self._normalize_app_name(app_name)
        return self._bench.create_app(name, config)

    def install_app(
        self, site_name: str, app_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Installs a Frappe application on the target site.

        Args:
            site_name (str): Target site name.
            app_name (str): Application to install.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.

        Raises:
            AppValidationError: If app_name fails validation.
        """
        self._validate_app_name(app_name)
        name = self._normalize_app_name(app_name)
        return self._bench.install_app(site_name, name, config)

    def uninstall_app(
        self, site_name: str, app_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Uninstalls a Frappe application from the target site.

        Args:
            site_name (str): Target site name.
            app_name (str): Application to uninstall.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.

        Raises:
            AppValidationError: If app_name fails validation.
        """
        self._validate_app_name(app_name)
        name = self._normalize_app_name(app_name)
        return self._bench.uninstall_app(site_name, name, config)

    def list_apps(
        self, site_name: Optional[str] = None, config: Optional[CommandConfig] = None
    ) -> List[str]:
        """
        Returns a list of installed application names from bench output.

        Args:
            site_name (str, optional): Scopes the listing to a specific site.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            List[str]: Application names extracted from bench output.
        """
        result = self._bench.list_apps(site_name=site_name, config=config)
        return self._parse_app_list(result.stdout)

    def app_exists(
        self, app_name: str, site_name: Optional[str] = None, config: Optional[CommandConfig] = None
    ) -> bool:
        """
        Checks whether an application is installed by comparing against the app list.

        Args:
            app_name (str): Application name to look for.
            site_name (str, optional): Scopes the lookup to a specific site.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            bool: True if the app is found, False otherwise.
        """
        name = self._normalize_app_name(app_name)
        apps = self.list_apps(site_name=site_name, config=config)
        return name in apps

    def build_assets(self, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Rebuilds frontend JS/CSS assets by delegating to BenchService.

        Args:
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.
        """
        return self._bench.build_assets(config)

    def migrate(
        self, site_name: Optional[str] = None, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Runs database migrations, optionally scoped to a specific site.

        Args:
            site_name (str, optional): Target site. If None, migrates all sites.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.
        """
        return self._bench.migrate(site_name, config)

    def restart(self, config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Restarts bench services.

        Args:
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.
        """
        return self._bench.restart(config)

    # -------------------------------------------------------------------------
    # Private Helpers
    # -------------------------------------------------------------------------

    def _normalize_app_name(self, app_name: str) -> str:
        """
        Returns the app name stripped and lowercased.

        Args:
            app_name (str): Raw application name input.

        Returns:
            str: Normalized application name.
        """
        return app_name.strip().lower()

    def _validate_app_name(self, app_name: str) -> None:
        """
        Validates the format of a Frappe application name.

        Frappe app names must follow snake_case conventions:
        - Lowercase letters, numbers, and underscores only.
        - Must begin with a lowercase letter (not a number or underscore).
        - Minimum two characters.

        Args:
            app_name (str): Application name to validate.

        Raises:
            AppValidationError: If the name fails any validation rule.
        """
        if not app_name or not app_name.strip():
            raise AppValidationError("Application name cannot be empty or whitespace.")

        normalized = self._normalize_app_name(app_name)

        if not _APP_NAME_PATTERN.match(normalized):
            raise AppValidationError(
                f"Invalid application name '{app_name}'. "
                "App names must be snake_case: lowercase letters, numbers, and "
                "underscores only, starting with a letter (e.g. hospital_mgmt)."
            )

        if len(normalized) < 2:
            raise AppValidationError(
                f"Application name '{app_name}' is too short. "
                "App names must be at least 2 characters."
            )

    def _parse_app_list(self, stdout: str) -> List[str]:
        """
        Parses installed application names from bench list-apps stdout output.

        Bench outputs app names as indented dash-prefixed lines:
            mysite.local
              - frappe
              - erpnext

        This method extracts only the app name tokens from those lines.

        Args:
            stdout (str): Raw stdout from bench list-apps.

        Returns:
            List[str]: Extracted application names (deduplicated, ordered).
        """
        seen = set()
        apps = []
        for line in stdout.splitlines():
            stripped = line.strip()
            if stripped.startswith("- "):
                name = stripped[2:].strip()
                if name and name not in seen:
                    seen.add(name)
                    apps.append(name)
        return apps
