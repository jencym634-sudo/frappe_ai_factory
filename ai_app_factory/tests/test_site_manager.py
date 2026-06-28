# -*- coding: utf-8 -*-
"""
Unit tests for SiteManager.
BenchService is fully mocked — no real Bench installation or filesystem required.
"""

import unittest
from unittest.mock import MagicMock
from typing import List

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.managers.site_manager import (
    SiteManager,
    SiteManagerError,
    SiteValidationError,
)
from ai_app_factory.services.bench_service import BenchService


def _ok(stdout: str = "") -> CommandResult:
    """Helper: success CommandResult with optional stdout."""
    return CommandResult(
        command=["bench"],
        exit_code=0,
        stdout=stdout,
        stderr="",
        success=True,
        duration_seconds=0.01,
        attempt_number=1,
    )


class TestSiteManager(unittest.TestCase):
    """Validates SiteManager orchestration, delegation, and validation logic."""

    def setUp(self) -> None:
        self.mock_bench = MagicMock(spec=BenchService)
        self.manager = SiteManager(bench_service=self.mock_bench)

    # -------------------------------------------------------------------------
    # create_site
    # -------------------------------------------------------------------------

    def test_create_site_delegates_to_bench(self) -> None:
        """Verify create_site normalizes the name and calls bench.new_site."""
        self.mock_bench.new_site.return_value = _ok()
        result = self.manager.create_site("MyApp.localhost")
        self.mock_bench.new_site.assert_called_once_with("myapp.localhost", None)
        self.assertTrue(result.success)

    def test_create_site_invalid_name_raises(self) -> None:
        """Verify create_site raises SiteValidationError on malformed names."""
        with self.assertRaises(SiteValidationError):
            self.manager.create_site("invalid_site")
        with self.assertRaises(SiteValidationError):
            self.manager.create_site("  ")
        with self.assertRaises(SiteValidationError):
            self.manager.create_site("")
        # Starts with a hyphen
        with self.assertRaises(SiteValidationError):
            self.manager.create_site("-mysite.local")
        self.mock_bench.new_site.assert_not_called()

    def test_create_site_propagates_config(self) -> None:
        """Verify create_site passes config through to BenchService."""
        cfg = CommandConfig(timeout=120.0)
        self.mock_bench.new_site.return_value = _ok()
        self.manager.create_site("mysite.localhost", config=cfg)
        self.mock_bench.new_site.assert_called_once_with("mysite.localhost", cfg)

    # -------------------------------------------------------------------------
    # drop_site
    # -------------------------------------------------------------------------

    def test_drop_site_delegates_to_bench(self) -> None:
        """Verify drop_site normalizes the name and calls bench.drop_site."""
        self.mock_bench.drop_site.return_value = _ok()
        self.manager.drop_site("MyApp.localhost")
        self.mock_bench.drop_site.assert_called_once_with("myapp.localhost", None)

    def test_drop_site_invalid_name_raises(self) -> None:
        """Verify drop_site raises SiteValidationError on malformed names."""
        with self.assertRaises(SiteValidationError):
            self.manager.drop_site("BAD NAME")
        self.mock_bench.drop_site.assert_not_called()

    # -------------------------------------------------------------------------
    # site_exists
    # -------------------------------------------------------------------------

    def test_site_exists_returns_true_when_present(self) -> None:
        """Verify site_exists returns True when the site appears in list output."""
        stdout = "mysite.local\n  - frappe\nother.local\n  - frappe"
        self.mock_bench.list_apps.return_value = _ok(stdout=stdout)
        self.assertTrue(self.manager.site_exists("mysite.local"))

    def test_site_exists_returns_false_when_absent(self) -> None:
        """Verify site_exists returns False when the site is not in the list."""
        self.mock_bench.list_apps.return_value = _ok(stdout="other.local\n  - frappe")
        self.assertFalse(self.manager.site_exists("mysite.local"))

    def test_site_exists_normalizes_name(self) -> None:
        """Verify site_exists lowercases and strips the query name before comparison."""
        self.mock_bench.list_apps.return_value = _ok(stdout="mysite.local\n  - frappe")
        self.assertTrue(self.manager.site_exists("  MySite.Local  "))

    def test_site_exists_empty_output(self) -> None:
        """Verify site_exists returns False on empty bench output."""
        self.mock_bench.list_apps.return_value = _ok(stdout="")
        self.assertFalse(self.manager.site_exists("mysite.local"))

    # -------------------------------------------------------------------------
    # list_sites
    # -------------------------------------------------------------------------

    def test_list_sites_parses_correctly(self) -> None:
        """Verify list_sites extracts only top-level site name lines."""
        stdout = "site1.local\n  - frappe\n  - erpnext\nsite2.local\n  - frappe"
        self.mock_bench.list_apps.return_value = _ok(stdout=stdout)
        sites = self.manager.list_sites()
        self.assertEqual(sites, ["site1.local", "site2.local"])

    def test_list_sites_empty_stdout(self) -> None:
        """Verify list_sites returns an empty list on empty stdout."""
        self.mock_bench.list_apps.return_value = _ok(stdout="")
        self.assertEqual(self.manager.list_sites(), [])

    def test_list_sites_only_apps_no_sites(self) -> None:
        """Verify list_sites filters out indented app lines."""
        stdout = "  - frappe\n  - erpnext"
        self.mock_bench.list_apps.return_value = _ok(stdout=stdout)
        self.assertEqual(self.manager.list_sites(), [])

    # -------------------------------------------------------------------------
    # validate_site
    # -------------------------------------------------------------------------

    def test_validate_site_returns_true_for_valid(self) -> None:
        """Verify validate_site returns True for correctly formatted names."""
        self.assertTrue(self.manager.validate_site("mysite.localhost"))
        self.assertTrue(self.manager.validate_site("my-app.site.local"))

    def test_validate_site_returns_false_for_invalid(self) -> None:
        """Verify validate_site returns False for malformed names."""
        # Empty/whitespace
        self.assertFalse(self.manager.validate_site(""))
        self.assertFalse(self.manager.validate_site("   "))
        # No dot separator — not a valid subdomain format
        self.assertFalse(self.manager.validate_site("nodots"))
        # Underscores are not allowed
        self.assertFalse(self.manager.validate_site("under_score.local"))
        # Spaces are not allowed
        self.assertFalse(self.manager.validate_site("has space.local"))
        # Starts with a hyphen
        self.assertFalse(self.manager.validate_site("-start.local"))

    # -------------------------------------------------------------------------
    # install_app
    # -------------------------------------------------------------------------

    def test_install_app_delegates(self) -> None:
        """Verify install_app validates site and delegates to BenchService."""
        self.mock_bench.install_app.return_value = _ok()
        self.manager.install_app("mysite.local", "hospital_mgmt")
        self.mock_bench.install_app.assert_called_once_with("mysite.local", "hospital_mgmt", None)

    def test_install_app_invalid_site_raises(self) -> None:
        """Verify install_app raises on invalid site name."""
        with self.assertRaises(SiteValidationError):
            self.manager.install_app("bad_site", "app")
        self.mock_bench.install_app.assert_not_called()

    # -------------------------------------------------------------------------
    # uninstall_app
    # -------------------------------------------------------------------------

    def test_uninstall_app_delegates(self) -> None:
        """Verify uninstall_app validates site and delegates to BenchService."""
        self.mock_bench.uninstall_app.return_value = _ok()
        self.manager.uninstall_app("mysite.local", "hospital_mgmt")
        self.mock_bench.uninstall_app.assert_called_once_with("mysite.local", "hospital_mgmt", None)

    def test_uninstall_app_invalid_site_raises(self) -> None:
        """Verify uninstall_app raises on invalid site name."""
        with self.assertRaises(SiteValidationError):
            self.manager.uninstall_app("bad_site!", "app")
        self.mock_bench.uninstall_app.assert_not_called()

    # -------------------------------------------------------------------------
    # migrate
    # -------------------------------------------------------------------------

    def test_migrate_all_sites(self) -> None:
        """Verify migrate with no site_name passes None to BenchService."""
        self.mock_bench.migrate.return_value = _ok()
        self.manager.migrate()
        self.mock_bench.migrate.assert_called_once_with(None, None)

    def test_migrate_specific_site(self) -> None:
        """Verify migrate with a site_name normalizes and delegates correctly."""
        self.mock_bench.migrate.return_value = _ok()
        self.manager.migrate(site_name="MyApp.localhost")
        self.mock_bench.migrate.assert_called_once_with("myapp.localhost", None)

    # -------------------------------------------------------------------------
    # clear_cache
    # -------------------------------------------------------------------------

    def test_clear_cache_all_sites(self) -> None:
        """Verify clear_cache with no site_name passes None to BenchService."""
        self.mock_bench.clear_cache.return_value = _ok()
        self.manager.clear_cache()
        self.mock_bench.clear_cache.assert_called_once_with(None, None)

    def test_clear_cache_specific_site(self) -> None:
        """Verify clear_cache with a site_name normalizes and delegates correctly."""
        self.mock_bench.clear_cache.return_value = _ok()
        self.manager.clear_cache(site_name="MyApp.localhost")
        self.mock_bench.clear_cache.assert_called_once_with("myapp.localhost", None)

    # -------------------------------------------------------------------------
    # restart
    # -------------------------------------------------------------------------

    def test_restart_delegates(self) -> None:
        """Verify restart delegates directly to BenchService."""
        self.mock_bench.restart.return_value = _ok()
        result = self.manager.restart()
        self.mock_bench.restart.assert_called_once_with(None)
        self.assertTrue(result.success)

    def test_restart_propagates_config(self) -> None:
        """Verify restart passes config to BenchService."""
        cfg = CommandConfig(timeout=30.0)
        self.mock_bench.restart.return_value = _ok()
        self.manager.restart(config=cfg)
        self.mock_bench.restart.assert_called_once_with(cfg)


if __name__ == "__main__":
    unittest.main()
