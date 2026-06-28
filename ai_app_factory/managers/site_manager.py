# -*- coding: utf-8 -*-
"""
SiteManager module.
Business-level abstraction for Frappe site lifecycle management.
Delegates all Bench CLI operations to BenchService.
Contains no subprocess logic, command construction, or CLI knowledge.
"""

import re
from typing import List, Optional

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.services.bench_service import BenchService


class SiteManagerError(Exception):
    """Base exception for SiteManager business-level failures."""
    pass


class SiteValidationError(SiteManagerError):
    """Raised when a site name fails format or convention validation."""
    pass


# Frappe site names follow subdomain conventions: lowercase alphanumeric and hyphens, with a dot separator.
_SITE_NAME_PATTERN = re.compile(r"^[a-z0-9]([a-z0-9\-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9\-]*[a-z0-9])?)+$")


class SiteManager:
    """
    Orchestrates the full lifecycle of Frappe sites.

    Responsibilities:
        - Create, drop, and validate sites.
        - List and detect existing sites.
        - Install, uninstall, and migrate apps on sites.
        - Clear cache and restart services.

    All Bench CLI interactions are delegated exclusively to BenchService.

    Args:
        bench_service (BenchService): The injected Bench CLI service.
    """

    def __init__(self, bench_service: BenchService) -> None:
        self._bench = bench_service

    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------

    def create_site(
        self, site_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Creates a new Frappe site after validating its name.

        Args:
            site_name (str): Name of the site to create.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.

        Raises:
            SiteValidationError: If site_name fails validation.
        """
        self._validate_site_name(site_name)
        name = self._normalize_site_name(site_name)
        return self._bench.new_site(name, config)

    def drop_site(
        self, site_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Drops a Frappe site after validating its name.

        Args:
            site_name (str): Name of the site to drop.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.

        Raises:
            SiteValidationError: If site_name fails validation.
        """
        self._validate_site_name(site_name)
        name = self._normalize_site_name(site_name)
        return self._bench.drop_site(name, config)

    def site_exists(
        self, site_name: str, config: Optional[CommandConfig] = None
    ) -> bool:
        """
        Checks whether a site exists by comparing against the list of known sites.

        Args:
            site_name (str): Name of the site to look for.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            bool: True if the site is found in the list, False otherwise.
        """
        name = self._normalize_site_name(site_name)
        sites = self.list_sites(config)
        return name in sites

    def list_sites(self, config: Optional[CommandConfig] = None) -> List[str]:
        """
        Returns a list of known sites parsed from `bench list-apps` output.

        Args:
            config (CommandConfig, optional): Execution configuration.

        Returns:
            List[str]: Site names discovered in the bench environment.
        """
        result = self._bench.list_apps(config=config)
        return self._parse_site_list(result.stdout)

    def validate_site(self, site_name: str) -> bool:
        """
        Returns True if the site name satisfies all format conventions.

        Args:
            site_name (str): Site name to validate.

        Returns:
            bool: True if valid, False otherwise.
        """
        try:
            self._validate_site_name(site_name)
            return True
        except SiteValidationError:
            return False

    def install_app(
        self, site_name: str, app_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Installs a Frappe app on the target site.

        Args:
            site_name (str): Target site name.
            app_name (str): Application to install.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.

        Raises:
            SiteValidationError: If site_name fails validation.
        """
        self._validate_site_name(site_name)
        name = self._normalize_site_name(site_name)
        return self._bench.install_app(name, app_name, config)

    def uninstall_app(
        self, site_name: str, app_name: str, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Uninstalls a Frappe app from the target site.

        Args:
            site_name (str): Target site name.
            app_name (str): Application to uninstall.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.

        Raises:
            SiteValidationError: If site_name fails validation.
        """
        self._validate_site_name(site_name)
        name = self._normalize_site_name(site_name)
        return self._bench.uninstall_app(name, app_name, config)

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
        name = self._normalize_site_name(site_name) if site_name else None
        return self._bench.migrate(name, config)

    def clear_cache(
        self, site_name: Optional[str] = None, config: Optional[CommandConfig] = None
    ) -> CommandResult:
        """
        Clears Frappe cache, optionally scoped to a specific site.

        Args:
            site_name (str, optional): Target site. If None, clears all caches.
            config (CommandConfig, optional): Execution configuration.

        Returns:
            CommandResult: Result from BenchService.
        """
        name = self._normalize_site_name(site_name) if site_name else None
        return self._bench.clear_cache(name, config)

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

    def _normalize_site_name(self, site_name: str) -> str:
        """
        Returns the site name in lowercase stripped form.

        Args:
            site_name (str): Raw site name input.

        Returns:
            str: Normalized site name.
        """
        return site_name.strip().lower()

    def _validate_site_name(self, site_name: str) -> None:
        """
        Validates the format of a Frappe site name.

        Frappe site names must follow subdomain conventions:
        - Lowercase alphanumeric characters and hyphens only.
        - Must contain at least one dot separator.
        - Cannot start or end with a hyphen.

        Args:
            site_name (str): Site name to validate.

        Raises:
            SiteValidationError: If the name fails any validation rule.
        """
        if not site_name or not site_name.strip():
            raise SiteValidationError("Site name cannot be empty or whitespace.")

        normalized = self._normalize_site_name(site_name)

        if not _SITE_NAME_PATTERN.match(normalized):
            raise SiteValidationError(
                f"Invalid site name '{site_name}'. "
                "Site names must be lowercase subdomain-style (e.g. mysite.localhost)."
            )

    def _parse_site_list(self, stdout: str) -> List[str]:
        """
        Parses site names from bench list-apps stdout output.

        Bench outputs site names as section headers in the format:
            mysite.local
              - frappe
              - erpnext

        This method extracts only the site name lines (non-indented, non-empty).

        Args:
            stdout (str): Raw stdout from bench list-apps.

        Returns:
            List[str]: Extracted site names.
        """
        sites = []
        for line in stdout.splitlines():
            stripped = line.strip()
            # Site name lines are not indented and do not start with a dash
            if stripped and not line.startswith(" ") and not line.startswith("\t") and not stripped.startswith("-"):
                sites.append(stripped)
        return sites
