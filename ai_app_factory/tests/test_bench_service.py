# -*- coding: utf-8 -*-
"""
Unit tests for BenchService.
All CommandRunner calls are mocked — no real Bench installation is required.
"""

import unittest
from unittest.mock import MagicMock, patch, call
from typing import List

from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.core.command_runner import CommandRunner
from ai_app_factory.services.bench_service import BenchService


def _ok_result(command: List[str]) -> CommandResult:
    """Helper: returns a successful CommandResult for the given command."""
    return CommandResult(
        command=command,
        exit_code=0,
        stdout="ok",
        stderr="",
        success=True,
        duration_seconds=0.01,
        attempt_number=1,
    )


class TestBenchService(unittest.TestCase):
    """Validates BenchService command construction and delegation to CommandRunner."""

    def setUp(self) -> None:
        self.mock_runner = MagicMock(spec=CommandRunner)
        self.bench_path = "/home/user/frappe-bench"
        self.service = BenchService(runner=self.mock_runner, bench_path=self.bench_path)

    # -------------------------------------------------------------------------
    # create_app
    # -------------------------------------------------------------------------

    def test_create_app_command(self) -> None:
        """Verify create_app constructs the correct bench new-app command."""
        expected_cmd = ["bench", "new-app", "hospital_mgmt"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        result = self.service.create_app("hospital_mgmt")

        self.mock_runner.run_checked.assert_called_once()
        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)
        self.assertTrue(result.success)

    def test_create_app_uses_run_checked(self) -> None:
        """Verify create_app delegates to run_checked and not run."""
        self.mock_runner.run_checked.return_value = _ok_result(["bench", "new-app", "app"])
        self.service.create_app("app")
        self.mock_runner.run_checked.assert_called_once()
        self.mock_runner.run.assert_not_called()

    # -------------------------------------------------------------------------
    # install_app
    # -------------------------------------------------------------------------

    def test_install_app_command(self) -> None:
        """Verify install_app constructs the correct bench --site install-app command."""
        expected_cmd = ["bench", "--site", "mysite.local", "install-app", "hospital_mgmt"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        result = self.service.install_app("mysite.local", "hospital_mgmt")

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)
        self.assertTrue(result.success)

    # -------------------------------------------------------------------------
    # uninstall_app
    # -------------------------------------------------------------------------

    def test_uninstall_app_command(self) -> None:
        """Verify uninstall_app constructs the correct bench --site uninstall-app command."""
        expected_cmd = ["bench", "--site", "mysite.local", "uninstall-app", "hospital_mgmt"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        self.service.uninstall_app("mysite.local", "hospital_mgmt")

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    # -------------------------------------------------------------------------
    # new_site
    # -------------------------------------------------------------------------

    def test_new_site_command(self) -> None:
        """Verify new_site constructs the correct bench new-site command."""
        expected_cmd = ["bench", "new-site", "mysite.local"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        self.service.new_site("mysite.local")

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    # -------------------------------------------------------------------------
    # drop_site
    # -------------------------------------------------------------------------

    def test_drop_site_command(self) -> None:
        """Verify drop_site constructs the correct bench drop-site command with --force."""
        expected_cmd = ["bench", "drop-site", "mysite.local", "--force"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        self.service.drop_site("mysite.local")

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    # -------------------------------------------------------------------------
    # migrate
    # -------------------------------------------------------------------------

    def test_migrate_all_sites(self) -> None:
        """Verify migrate with no site_name returns the bench migrate command."""
        expected_cmd = ["bench", "migrate"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        self.service.migrate()

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    def test_migrate_specific_site(self) -> None:
        """Verify migrate with a site_name scopes to bench --site migrate."""
        expected_cmd = ["bench", "--site", "mysite.local", "migrate"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        self.service.migrate(site_name="mysite.local")

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    # -------------------------------------------------------------------------
    # build_assets
    # -------------------------------------------------------------------------

    def test_build_assets_command(self) -> None:
        """Verify build_assets constructs the correct bench build command."""
        expected_cmd = ["bench", "build"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        self.service.build_assets()

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    # -------------------------------------------------------------------------
    # clear_cache
    # -------------------------------------------------------------------------

    def test_clear_cache_all_sites(self) -> None:
        """Verify clear_cache with no site_name returns bench clear-cache."""
        expected_cmd = ["bench", "clear-cache"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        self.service.clear_cache()

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    def test_clear_cache_specific_site(self) -> None:
        """Verify clear_cache with a site_name scopes to bench --site clear-cache."""
        expected_cmd = ["bench", "--site", "mysite.local", "clear-cache"]
        self.mock_runner.run_checked.return_value = _ok_result(expected_cmd)

        self.service.clear_cache(site_name="mysite.local")

        actual_cmd = self.mock_runner.run_checked.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    # -------------------------------------------------------------------------
    # restart
    # -------------------------------------------------------------------------

    def test_restart_command(self) -> None:
        """Verify restart constructs the correct bench restart command."""
        expected_cmd = ["bench", "restart"]
        self.mock_runner.run.return_value = _ok_result(expected_cmd)

        self.service.restart()

        actual_cmd = self.mock_runner.run.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    def test_restart_uses_run_not_run_checked(self) -> None:
        """Verify restart uses run (not run_checked) as service restart may fail gracefully."""
        self.mock_runner.run.return_value = _ok_result(["bench", "restart"])
        self.service.restart()
        self.mock_runner.run.assert_called_once()
        self.mock_runner.run_checked.assert_not_called()

    # -------------------------------------------------------------------------
    # list_apps
    # -------------------------------------------------------------------------

    def test_list_apps_all(self) -> None:
        """Verify list_apps with no site_name returns bench list-apps."""
        expected_cmd = ["bench", "list-apps"]
        self.mock_runner.run.return_value = _ok_result(expected_cmd)

        self.service.list_apps()

        actual_cmd = self.mock_runner.run.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    def test_list_apps_specific_site(self) -> None:
        """Verify list_apps with a site_name scopes to bench --site list-apps."""
        expected_cmd = ["bench", "--site", "mysite.local", "list-apps"]
        self.mock_runner.run.return_value = _ok_result(expected_cmd)

        self.service.list_apps(site_name="mysite.local")

        actual_cmd = self.mock_runner.run.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    def test_list_apps_uses_run_not_run_checked(self) -> None:
        """Verify list_apps uses run as it is a read operation."""
        self.mock_runner.run.return_value = _ok_result(["bench", "list-apps"])
        self.service.list_apps()
        self.mock_runner.run.assert_called_once()
        self.mock_runner.run_checked.assert_not_called()

    # -------------------------------------------------------------------------
    # version
    # -------------------------------------------------------------------------

    def test_version_command(self) -> None:
        """Verify version constructs the correct bench version command."""
        expected_cmd = ["bench", "version"]
        self.mock_runner.run.return_value = _ok_result(expected_cmd)

        self.service.version()

        actual_cmd = self.mock_runner.run.call_args[0][0]
        self.assertEqual(actual_cmd, expected_cmd)

    # -------------------------------------------------------------------------
    # CommandConfig propagation
    # -------------------------------------------------------------------------

    def test_custom_config_is_propagated(self) -> None:
        """Verify caller-provided CommandConfig is passed through to CommandRunner."""
        custom_cfg = CommandConfig(timeout=120.0, source="Tests", cwd=self.bench_path)
        self.mock_runner.run_checked.return_value = _ok_result(["bench", "migrate"])

        self.service.migrate(config=custom_cfg)

        _, passed_cfg = self.mock_runner.run_checked.call_args[0]
        self.assertIs(passed_cfg, custom_cfg)

    def test_default_config_sets_cwd_and_source(self) -> None:
        """Verify auto-generated CommandConfig has cwd and source set to BenchService."""
        self.mock_runner.run_checked.return_value = _ok_result(["bench", "build"])

        self.service.build_assets()

        _, passed_cfg = self.mock_runner.run_checked.call_args[0]
        self.assertEqual(passed_cfg.cwd, self.bench_path)
        self.assertEqual(passed_cfg.source, "BenchService")

    def test_config_with_no_cwd_gets_bench_path(self) -> None:
        """Verify a config with no cwd gets the bench path injected."""
        cfg = CommandConfig(timeout=30.0)
        self.mock_runner.run_checked.return_value = _ok_result(["bench", "build"])

        self.service.build_assets(config=cfg)

        _, passed_cfg = self.mock_runner.run_checked.call_args[0]
        self.assertEqual(passed_cfg.cwd, self.bench_path)


if __name__ == "__main__":
    unittest.main()
