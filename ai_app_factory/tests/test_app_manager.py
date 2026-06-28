# -*- coding: utf-8 -*-
"""
Unit tests for AppManager.
BenchService is fully mocked — no real Bench installation or filesystem required.
"""

import unittest
from unittest.mock import MagicMock
from typing import List

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.managers.app_manager import (
    AppManager,
    AppManagerError,
    AppValidationError,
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


class TestAppManager(unittest.TestCase):
    """Validates AppManager orchestration, delegation, and validation logic."""

    def setUp(self) -> None:
        self.mock_bench = MagicMock(spec=BenchService)
        self.manager = AppManager(bench_service=self.mock_bench)

    # -------------------------------------------------------------------------
    # create_app
    # -------------------------------------------------------------------------

    def test_create_app_delegates_to_bench(self) -> None:
        """Verify create_app normalizes the name and calls bench.create_app."""
        self.mock_bench.create_app.return_value = _ok()
        result = self.manager.create_app("Hospital_Mgmt")
        self.mock_bench.create_app.assert_called_once_with("hospital_mgmt", None)
        self.assertTrue(result.success)

    def test_create_app_invalid_name_raises(self) -> None:
        """Verify create_app raises AppValidationError on malformed names."""
        invalid_names = [
            "",            # empty
            "   ",         # whitespace only
            "1app",        # starts with number
            "_myapp",      # starts with underscore
            "my-app",      # hyphen not allowed
            "My App",      # space not allowed
            "MY_APP",      # uppercase not allowed after normalization? No — "my_app" is valid
        ]
        # Only check truly invalid after normalization
        truly_invalid = ["", "   ", "1app", "_myapp", "my-app", "My App"]
        for name in truly_invalid:
            with self.assertRaises(AppValidationError, msg=f"Expected failure for: {name!r}"):
                self.manager.create_app(name)
        self.mock_bench.create_app.assert_not_called()

    def test_create_app_propagates_config(self) -> None:
        """Verify create_app passes config through to BenchService."""
        cfg = CommandConfig(timeout=120.0)
        self.mock_bench.create_app.return_value = _ok()
        self.manager.create_app("hospital_mgmt", config=cfg)
        self.mock_bench.create_app.assert_called_once_with("hospital_mgmt", cfg)

    def test_create_app_uses_run_checked_via_bench(self) -> None:
        """Verify create_app delegates to bench (which uses run_checked internally)."""
        self.mock_bench.create_app.return_value = _ok()
        self.manager.create_app("my_app")
        self.mock_bench.create_app.assert_called_once()

    # -------------------------------------------------------------------------
    # install_app
    # -------------------------------------------------------------------------

    def test_install_app_delegates(self) -> None:
        """Verify install_app validates app name and delegates to BenchService."""
        self.mock_bench.install_app.return_value = _ok()
        self.manager.install_app("mysite.local", "hospital_mgmt")
        self.mock_bench.install_app.assert_called_once_with("mysite.local", "hospital_mgmt", None)

    def test_install_app_normalizes_app_name(self) -> None:
        """Verify install_app normalizes app name before delegation."""
        self.mock_bench.install_app.return_value = _ok()
        self.manager.install_app("mysite.local", "  Hospital_Mgmt  ")
        self.mock_bench.install_app.assert_called_once_with("mysite.local", "hospital_mgmt", None)

    def test_install_app_invalid_name_raises(self) -> None:
        """Verify install_app raises AppValidationError on invalid app names."""
        with self.assertRaises(AppValidationError):
            self.manager.install_app("mysite.local", "2bad_start")
        self.mock_bench.install_app.assert_not_called()

    # -------------------------------------------------------------------------
    # uninstall_app
    # -------------------------------------------------------------------------

    def test_uninstall_app_delegates(self) -> None:
        """Verify uninstall_app validates and delegates to BenchService."""
        self.mock_bench.uninstall_app.return_value = _ok()
        self.manager.uninstall_app("mysite.local", "hospital_mgmt")
        self.mock_bench.uninstall_app.assert_called_once_with("mysite.local", "hospital_mgmt", None)

    def test_uninstall_app_invalid_name_raises(self) -> None:
        """Verify uninstall_app raises AppValidationError on invalid app names."""
        with self.assertRaises(AppValidationError):
            self.manager.uninstall_app("mysite.local", "-bad-name")
        self.mock_bench.uninstall_app.assert_not_called()

    # -------------------------------------------------------------------------
    # list_apps
    # -------------------------------------------------------------------------

    def test_list_apps_parses_indented_entries(self) -> None:
        """Verify list_apps extracts dash-prefixed indented app name lines."""
        stdout = "site1.local\n  - frappe\n  - erpnext\nsite2.local\n  - frappe"
        self.mock_bench.list_apps.return_value = _ok(stdout=stdout)
        apps = self.manager.list_apps()
        self.assertEqual(apps, ["frappe", "erpnext"])

    def test_list_apps_deduplicates(self) -> None:
        """Verify list_apps deduplicated across multiple sites."""
        stdout = "site1.local\n  - frappe\nsite2.local\n  - frappe\n  - custom_app"
        self.mock_bench.list_apps.return_value = _ok(stdout=stdout)
        apps = self.manager.list_apps()
        self.assertEqual(apps, ["frappe", "custom_app"])

    def test_list_apps_empty_stdout(self) -> None:
        """Verify list_apps returns empty list on empty bench output."""
        self.mock_bench.list_apps.return_value = _ok(stdout="")
        self.assertEqual(self.manager.list_apps(), [])

    def test_list_apps_scoped_to_site(self) -> None:
        """Verify list_apps passes site_name through to BenchService."""
        self.mock_bench.list_apps.return_value = _ok(stdout="site.local\n  - frappe")
        self.manager.list_apps(site_name="site.local")
        self.mock_bench.list_apps.assert_called_once_with(site_name="site.local", config=None)

    # -------------------------------------------------------------------------
    # app_exists
    # -------------------------------------------------------------------------

    def test_app_exists_returns_true_when_present(self) -> None:
        """Verify app_exists returns True when the app appears in the list."""
        stdout = "site.local\n  - frappe\n  - erpnext"
        self.mock_bench.list_apps.return_value = _ok(stdout=stdout)
        self.assertTrue(self.manager.app_exists("frappe"))

    def test_app_exists_returns_false_when_absent(self) -> None:
        """Verify app_exists returns False when the app is not in the list."""
        stdout = "site.local\n  - frappe"
        self.mock_bench.list_apps.return_value = _ok(stdout=stdout)
        self.assertFalse(self.manager.app_exists("custom_app"))

    def test_app_exists_normalizes_name(self) -> None:
        """Verify app_exists lowercases and strips the query before comparison."""
        stdout = "site.local\n  - frappe"
        self.mock_bench.list_apps.return_value = _ok(stdout=stdout)
        self.assertTrue(self.manager.app_exists("  FRAPPE  "))

    def test_app_exists_empty_output(self) -> None:
        """Verify app_exists returns False on empty bench output."""
        self.mock_bench.list_apps.return_value = _ok(stdout="")
        self.assertFalse(self.manager.app_exists("frappe"))

    # -------------------------------------------------------------------------
    # build_assets
    # -------------------------------------------------------------------------

    def test_build_assets_delegates(self) -> None:
        """Verify build_assets delegates directly to BenchService."""
        self.mock_bench.build_assets.return_value = _ok()
        result = self.manager.build_assets()
        self.mock_bench.build_assets.assert_called_once_with(None)
        self.assertTrue(result.success)

    def test_build_assets_propagates_config(self) -> None:
        """Verify build_assets passes config through to BenchService."""
        cfg = CommandConfig(timeout=300.0)
        self.mock_bench.build_assets.return_value = _ok()
        self.manager.build_assets(config=cfg)
        self.mock_bench.build_assets.assert_called_once_with(cfg)

    # -------------------------------------------------------------------------
    # migrate
    # -------------------------------------------------------------------------

    def test_migrate_all_sites(self) -> None:
        """Verify migrate with no site_name passes None to BenchService."""
        self.mock_bench.migrate.return_value = _ok()
        self.manager.migrate()
        self.mock_bench.migrate.assert_called_once_with(None, None)

    def test_migrate_specific_site(self) -> None:
        """Verify migrate with a site_name delegates correctly."""
        self.mock_bench.migrate.return_value = _ok()
        self.manager.migrate(site_name="mysite.local")
        self.mock_bench.migrate.assert_called_once_with("mysite.local", None)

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
        """Verify restart passes config through to BenchService."""
        cfg = CommandConfig(timeout=30.0)
        self.mock_bench.restart.return_value = _ok()
        self.manager.restart(config=cfg)
        self.mock_bench.restart.assert_called_once_with(cfg)

    # -------------------------------------------------------------------------
    # Minimum length validation
    # -------------------------------------------------------------------------

    def test_single_char_name_raises(self) -> None:
        """Verify a single-character app name raises AppValidationError."""
        with self.assertRaises(AppValidationError):
            self.manager.create_app("a")
        self.mock_bench.create_app.assert_not_called()

    def test_two_char_name_is_accepted(self) -> None:
        """Verify a two-character app name passes validation."""
        self.mock_bench.create_app.return_value = _ok()
        self.manager.create_app("ab")
        self.mock_bench.create_app.assert_called_once_with("ab", None)

    # -------------------------------------------------------------------------
    # Exception hierarchy
    # -------------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify AppValidationError is a subclass of AppManagerError."""
        self.assertTrue(issubclass(AppValidationError, AppManagerError))


if __name__ == "__main__":
    unittest.main()
