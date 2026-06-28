# -*- coding: utf-8 -*-
"""
Unit tests for FrappeAdapter.
"""

import sys
import unittest
from unittest.mock import MagicMock, patch

# Isolated mocking of frappe module before importing the adapter
mock_frappe = MagicMock()
sys.modules["frappe"] = mock_frappe

import tempfile
import os

from ai_app_factory.api.frappe_adapter import FrappeAdapter
from ai_app_factory.api.frappe_integration_exceptions import (
    FrappeConfigurationError,
    FrappeExecutionError,
)
from ai_app_factory.api.integration_models import GenerationResponse
from ai_app_factory.pipelines.pipeline_models import PipelineResult


class TestFrappeAdapter(unittest.TestCase):
    """
    Verifies FrappeAdapter correctly delegating commands, converting responses,
    wrapping exceptions, and forwarding progress events.
    """

    def setUp(self) -> None:
        self.adapter = FrappeAdapter()
        self.mock_factory = MagicMock()
        
        self.success_result = PipelineResult(
            analysis=None,
            generation_result=None,
            validation_result=None,
            build_result=None,
            success=True,
            execution_time_seconds=2.45,
            errors={},
            warnings=["Some validation warning"],
            metadata={
                "artifact_counts": {"generated": 4},
                "stage_execution_times": {"analysis": 1.0, "generation": 1.0},
                "validation_passed": True,
                "build_executed": True,
            }
        )
        self.mock_factory.generate_application.return_value = self.success_result

    @patch("ai_app_factory.api.frappe_adapter.Bootstrap")
    def test_generate_from_prompt_success(self, mock_bootstrap: MagicMock) -> None:
        """Verify successful generate_from_prompt maps return object and forwards params."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        cb = lambda x: None
        res = self.adapter.generate_from_prompt(
            prompt="Build school app",
            output_path="/tmp/apps",
            overwrite=True,
            dry_run=True,
            on_progress=cb,
        )

        self.assertIsInstance(res, GenerationResponse)
        self.assertTrue(res.success)
        self.assertEqual(res.execution_time_seconds, 2.45)
        self.assertEqual(res.output_directory, "/tmp/apps")
        self.assertEqual(res.artifacts_count, 4)
        self.assertTrue(res.validation_passed)
        self.assertTrue(res.build_executed)
        self.assertEqual(res.warnings, ["Some validation warning"])

        # Check parameter forwarding
        called_args = self.mock_factory.generate_application.call_args
        self.assertEqual(called_args[1].get("overwrite"), True)
        self.assertEqual(called_args[1].get("dry_run"), True)
        self.assertEqual(called_args[1].get("on_progress"), cb)

    @patch("ai_app_factory.api.frappe_adapter.Bootstrap")
    def test_generate_from_file_success(self, mock_bootstrap: MagicMock) -> None:
        """Verify generate_from_file reads content and runs successfully."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("Build hospital app")
            tmp_name = f.name

        try:
            res = self.adapter.generate_from_file(
                requirements_file=tmp_name,
                output_path="/tmp/apps",
                overwrite=False,
            )
            self.assertTrue(res.success)
            # Verify factory called with prompt from file
            req_arg = self.mock_factory.generate_application.call_args[1].get("request")
            self.assertEqual(req_arg.prompt, "Build hospital app")
        finally:
            os.remove(tmp_name)

    @patch("ai_app_factory.api.frappe_adapter.Bootstrap")
    def test_exception_wrapping_configuration(self, mock_bootstrap: MagicMock) -> None:
        """Verify bootstrap configuration failure is wrapped in FrappeConfigurationError."""
        from ai_app_factory.bootstrap.bootstrap_exceptions import BootstrapConfigurationError
        mock_bootstrap.side_effect = BootstrapConfigurationError("Invalid output path format")

        with self.assertRaises(FrappeConfigurationError) as ctx:
            self.adapter.generate_from_prompt(
                prompt="App Prompt",
                output_path="invalid_path",
            )
        self.assertIn("Invalid output path format", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, BootstrapConfigurationError)

    @patch("ai_app_factory.api.frappe_adapter.Bootstrap")
    def test_exception_wrapping_execution(self, mock_bootstrap: MagicMock) -> None:
        """Verify general failures are wrapped in FrappeExecutionError."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance
        self.mock_factory.generate_application.side_effect = RuntimeError("OpenAI Key missing")

        with self.assertRaises(FrappeExecutionError) as ctx:
            self.adapter.generate_from_prompt(
                prompt="App Prompt",
                output_path="/tmp/app",
            )
        self.assertIn("Application generation failed: OpenAI Key missing", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, RuntimeError)

    @patch("ai_app_factory.api.frappe_adapter.Bootstrap")
    def test_health_check_delegation(self, mock_bootstrap: MagicMock) -> None:
        """Verify health check delegation calls version and health_check."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        self.mock_factory.health_check.return_value = True
        self.assertTrue(self.adapter.health_check())

        self.mock_factory.health_check.return_value = False
        self.assertFalse(self.adapter.health_check())

    @patch("ai_app_factory.api.frappe_adapter.Bootstrap")
    def test_info_queries_delegation(self, mock_bootstrap: MagicMock) -> None:
        """Verify version, supported_artifacts, and supported_pipeline delegate properly."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        self.mock_factory.version.return_value = {"version": "2.0.0"}
        self.mock_factory.supported_artifacts.return_value = ["doctypes"]
        self.mock_factory.supported_pipeline.return_value = ["build"]

        self.assertEqual(self.adapter.version(), {"version": "2.0.0"})
        self.assertEqual(self.adapter.supported_artifacts(), ["doctypes"])
        self.assertEqual(self.adapter.supported_pipeline(), ["build"])


if __name__ == "__main__":
    unittest.main()
