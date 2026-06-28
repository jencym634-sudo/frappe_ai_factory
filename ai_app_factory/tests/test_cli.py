# -*- coding: utf-8 -*-
"""
Unit tests for AIAppFactory CLI.
"""

import argparse
import json
import logging
import os
import sys
import tempfile
import unittest
from io import StringIO
from unittest.mock import MagicMock, patch

from ai_app_factory.cli.cli import AIAppFactoryCLI
from ai_app_factory.cli.cli_exceptions import (
    CLIConfigurationError,
    CLIExecutionError,
)
from ai_app_factory.pipelines.pipeline_models import PipelineResult


class TestCLI(unittest.TestCase):
    """
    Verifies command parsing, precedence rules, exit code mappings,
    output formatting, keyboard interrupt handling, and log writing.
    """

    def setUp(self) -> None:
        self.cli = AIAppFactoryCLI()
        self.mock_factory = MagicMock()
        self.mock_factory.version.return_value = {
            "framework": "AI App Factory",
            "version": "1.0.0",
            "pipeline_version": "1.0.0",
            "supported_generators": 7,
            "supported_validators": 7,
            "supported_builders": 7,
        }
        self.mock_factory.health_check.return_value = True
        self.mock_factory.supported_artifacts.return_value = ["doctypes", "workspaces"]
        self.mock_factory.supported_pipeline.return_value = ["requirement_analysis", "generation"]

        # Real dataclass for PipelineResult to support ModelSerializer serialization
        self.success_result = PipelineResult(
            analysis=None,
            generation_result=None,
            validation_result=None,
            build_result=None,
            success=True,
            execution_time_seconds=1.23,
            errors={},
            warnings=["Disk space warning"],
            metadata={
                "artifact_counts": {"generated": 7},
                "stage_execution_times": {"analysis": 0.5, "generation": 0.5, "validation": 0.2},
                "validation_passed": True,
                "build_executed": True,
            }
        )
        self.mock_factory.generate_application.return_value = self.success_result

    # -------------------------------------------------------------------------
    # Global Info Option Tests
    # -------------------------------------------------------------------------

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_global_version_option(self, mock_bootstrap: MagicMock) -> None:
        """Verify --version returns version details and exit code 0."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run(["--version"])

        self.assertEqual(code, 0)
        self.assertIn("AI App Factory v1.0.0", stdout.getvalue())

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_global_health_healthy(self, mock_bootstrap: MagicMock) -> None:
        """Verify --health prints healthy and returns exit code 0 when facade is healthy."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run(["--health"])

        self.assertEqual(code, 0)
        self.assertIn("System is healthy", stdout.getvalue())

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_global_health_unhealthy(self, mock_bootstrap: MagicMock) -> None:
        """Verify --health returns exit code 3 when facade is unhealthy."""
        self.mock_factory.health_check.return_value = False
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["--health"])

        self.assertEqual(code, 3)
        self.assertIn("System is unhealthy", stderr.getvalue())

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_global_health_bootstrap_fails(self, mock_bootstrap: MagicMock) -> None:
        """Verify --health returns exit code 2 when Bootstrap raises exception."""
        mock_bootstrap.side_effect = RuntimeError("Could not construct defaults")

        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["--health"])

        self.assertEqual(code, 2)
        self.assertIn("Health check failed", stderr.getvalue())

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_global_artifacts_option(self, mock_bootstrap: MagicMock) -> None:
        """Verify --artifacts list is printed with exit code 0."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run(["--artifacts"])

        self.assertEqual(code, 0)
        self.assertIn("- doctypes", stdout.getvalue())
        self.assertIn("- workspaces", stdout.getvalue())

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_global_pipeline_option(self, mock_bootstrap: MagicMock) -> None:
        """Verify --pipeline prints sequencing and returns exit code 0."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run(["--pipeline"])

        self.assertEqual(code, 0)
        self.assertIn("- requirement_analysis", stdout.getvalue())
        self.assertIn("- generation", stdout.getvalue())

    def test_invalid_subcommand_or_empty(self) -> None:
        """Verify calling CLI with no commands or invalid commands prints help and returns exit code 2."""
        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run([])
        self.assertEqual(code, 2)
        self.assertIn("Available subcommands", stdout.getvalue())

        stdout2 = StringIO()
        with patch("sys.stdout", stdout2):
            code2 = self.cli.run(["invalid_cmd"])
        self.assertEqual(code2, 2)

    # -------------------------------------------------------------------------
    # Command Arguments Validation
    # -------------------------------------------------------------------------

    def test_generate_missing_requirements_source(self) -> None:
        """Verify error is raised if neither file nor prompt is specified."""
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["generate"])
        self.assertEqual(code, 2)
        self.assertIn("Must specify either a requirements file or --prompt", stderr.getvalue())

    def test_generate_multiple_requirements_sources(self) -> None:
        """Verify error is raised if both requirements file and --prompt are specified."""
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["generate", "reqs.txt", "--prompt", "Prompt content"])
        self.assertEqual(code, 2)
        self.assertIn("Cannot specify both requirements file and --prompt", stderr.getvalue())

    def test_generate_missing_requirements_file(self) -> None:
        """Verify error is raised if requirements file path does not exist."""
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["generate", "nonexistent_requirements.txt"])
        self.assertEqual(code, 2)
        self.assertIn("Requirements file not found", stderr.getvalue())

    def test_generate_empty_requirements_file(self) -> None:
        """Verify error is raised if requirements file is empty."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("   \n ")
            tmp_name = f.name
        try:
            stderr = StringIO()
            with patch("sys.stderr", stderr):
                code = self.cli.run(["generate", tmp_name])
            self.assertEqual(code, 2)
            self.assertIn("Requirements file is empty", stderr.getvalue())
        finally:
            os.remove(tmp_name)

    # -------------------------------------------------------------------------
    # Configuration Precedence and Overriding
    # -------------------------------------------------------------------------

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_configuration_file_not_found(self, mock_bootstrap: MagicMock) -> None:
        """Verify error when JSON config file is missing."""
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["generate", "--prompt", "school app", "--config", "missing_config.json"])
        self.assertEqual(code, 2)
        self.assertIn("Configuration file not found: missing_config.json", stderr.getvalue())

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_configuration_invalid_json(self, mock_bootstrap: MagicMock) -> None:
        """Verify error when JSON config file contains invalid syntax."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{invalid_json:")
            tmp_name = f.name
        try:
            stderr = StringIO()
            with patch("sys.stderr", stderr):
                code = self.cli.run(["generate", "--prompt", "school app", "--config", tmp_name])
            self.assertEqual(code, 2)
            self.assertIn("Invalid JSON in config file", stderr.getvalue())
        finally:
            os.remove(tmp_name)

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_configuration_not_dict(self, mock_bootstrap: MagicMock) -> None:
        """Verify error when config file does not contain a JSON object."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("[1, 2, 3]")
            tmp_name = f.name
        try:
            stderr = StringIO()
            with patch("sys.stderr", stderr):
                code = self.cli.run(["generate", "--prompt", "school app", "--config", tmp_name])
            self.assertEqual(code, 2)
            self.assertIn("Configuration file must contain a JSON object", stderr.getvalue())
        finally:
            os.remove(tmp_name)

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_configuration_precedence_rules(self, mock_bootstrap: MagicMock) -> None:
        """Verify CLI Arguments > Configuration File > Defaults precedence order."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        # Config file specifies output_directory="file_out" and overwrite=False
        config_data = {
            "output_directory": "file_out",
            "overwrite": False,
            "provider": "openrouter",
            "model": "gpt-4"
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(config_data, f)
            tmp_name = f.name

        try:
            # Command line overrides output_directory to "cli_out" and overwrite to True
            code = self.cli.run([
                "generate",
                "--prompt",
                "App Req",
                "--config",
                tmp_name,
                "--output",
                "cli_out",
                "--overwrite"
            ])

            self.assertEqual(code, 0)

            # Check configuration dict passed to Bootstrap constructor
            mock_bootstrap.assert_called_once()
            called_config = mock_bootstrap.call_args[1].get("configuration")
            self.assertIsNotNone(called_config)
            self.assertEqual(called_config["output_directory"], "cli_out")
            self.assertEqual(called_config["overwrite"], True)
            self.assertEqual(called_config["provider"], "openrouter")
            self.assertEqual(called_config["model"], "gpt-4")
        finally:
            os.remove(tmp_name)

    # -------------------------------------------------------------------------
    # Execution and Mode Combinations
    # -------------------------------------------------------------------------

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_generate_success_text_mode(self, mock_bootstrap: MagicMock) -> None:
        """Verify successful generation in text format prints success message and summary."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run(["generate", "--prompt", "Design a test app"])

        self.assertEqual(code, 0)
        self.assertIn("Application generated successfully", stdout.getvalue())
        self.assertIn("Output directory:", stdout.getvalue())
        self.assertIn("Total execution time:", stdout.getvalue())
        self.assertIn("Generated artifacts: 7", stdout.getvalue())
        self.assertIn("Validation status: Passed", stdout.getvalue())
        self.assertIn("Disk space warning", stdout.getvalue())

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_generate_success_json_mode(self, mock_bootstrap: MagicMock) -> None:
        """Verify successful generation in JSON mode outputs clean JSON to stdout."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run(["generate", "--prompt", "Design a test app", "--format", "json"])

        self.assertEqual(code, 0)
        output_content = stdout.getvalue().strip()
        parsed = json.loads(output_content)
        self.assertTrue(parsed["success"])
        self.assertEqual(parsed["execution_time_seconds"], 1.23)
        self.assertIn("Disk space warning", parsed["warnings"])

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_generate_quiet_mode(self, mock_bootstrap: MagicMock) -> None:
        """Verify quiet mode suppresses stage progress and prints only final success status."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run(["generate", "--prompt", "app", "--quiet"])

        self.assertEqual(code, 0)
        output = stdout.getvalue()
        # Should not contain progress lines starting with '*'
        self.assertNotIn("*", output)
        self.assertIn("Application generated successfully", output)

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_generate_verbose_mode(self, mock_bootstrap: MagicMock) -> None:
        """Verify verbose mode outputs extra metadata execution details."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stdout = StringIO()
        with patch("sys.stdout", stdout):
            code = self.cli.run(["generate", "--prompt", "app", "--verbose"])

        self.assertEqual(code, 0)
        output = stdout.getvalue()
        self.assertIn("Execution Metadata:", output)
        self.assertIn("Stage Timings:", output)
        self.assertIn("Build Executed:", output)

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_generate_dry_run(self, mock_bootstrap: MagicMock) -> None:
        """Verify dry run forwards the parameter and stops before build."""
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        self.cli.run(["generate", "--prompt", "app", "--dry-run"])

        self.mock_factory.generate_application.assert_called_once()
        called_args = self.mock_factory.generate_application.call_args
        self.assertTrue(called_args[1].get("dry_run"))

    # -------------------------------------------------------------------------
    # Failure Modes and Exit Codes
    # -------------------------------------------------------------------------

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_generate_validation_failure_exit_code_1(self, mock_bootstrap: MagicMock) -> None:
        """Verify validation failures print grouped errors and return exit code 1."""
        validation_fail_result = PipelineResult(
            analysis=None,
            generation_result=None,
            validation_result=None,
            build_result=None,
            success=False,
            execution_time_seconds=0.85,
            errors={
                "validation.student_id": ["ID must be numeric"],
                "validation.email": ["Missing school domain"],
                "build.file": ["Write permission denied"]  # included to check grouping
            },
            warnings=[],
            metadata={"validation_passed": False, "build_executed": False}
        )
        self.mock_factory.generate_application.return_value = validation_fail_result

        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["generate", "--prompt", "Design HR app"])

        self.assertEqual(code, 1)
        output = stderr.getvalue()
        self.assertIn("Generation failed", output)
        self.assertIn("Validation Errors:", output)
        self.assertIn("- [student_id] ID must be numeric", output)
        self.assertIn("Build Errors:", output)

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_generate_unexpected_execution_failure_exit_code_3(self, mock_bootstrap: MagicMock) -> None:
        """Verify execution crashes yield exit code 3."""
        self.mock_factory.generate_application.side_effect = RuntimeError("Server database disconnected")
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["generate", "--prompt", "Design HR app"])

        self.assertEqual(code, 3)
        self.assertIn("Unexpected execution error", stderr.getvalue())

    # -------------------------------------------------------------------------
    # Keyboard Interrupt and Logging
    # -------------------------------------------------------------------------

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_keyboard_interrupt_exit_code_130(self, mock_bootstrap: MagicMock) -> None:
        """Verify KeyboardInterrupt is intercepted gracefully and returns 130."""
        self.mock_factory.generate_application.side_effect = KeyboardInterrupt()
        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        stderr = StringIO()
        with patch("sys.stderr", stderr):
            code = self.cli.run(["generate", "--prompt", "Design HR app"])

        self.assertEqual(code, 130)
        self.assertIn("Generation interrupted by user", stderr.getvalue())

    @patch("ai_app_factory.cli.cli.Bootstrap")
    def test_log_file_generation_and_cleanup(self, mock_bootstrap: MagicMock) -> None:
        """Verify logging writes events to custom log file and cleans up handlers."""
        def side_effect(request, overwrite, dry_run, on_progress):
            if on_progress:
                on_progress({"stage": "analysis", "message": "Analyzing Requirements...", "percentage": 20})
                on_progress({"stage": "complete", "message": "Completed.", "percentage": 100})
            return self.success_result
        self.mock_factory.generate_application.side_effect = side_effect

        mock_boot_instance = MagicMock()
        mock_boot_instance.build.return_value = self.mock_factory
        mock_bootstrap.return_value = mock_boot_instance

        with tempfile.NamedTemporaryFile(suffix=".log", delete=False) as f:
            log_name = f.name

        try:
            code = self.cli.run(["generate", "--prompt", "hr app", "--log-file", log_name])
            self.assertEqual(code, 0)

            # Read log file and assert logs exist
            with open(log_name, "r", encoding="utf-8") as f:
                logs = f.read()

            self.assertIn("Progress [analysis]", logs)
            self.assertIn("Progress [complete]", logs)
            self.assertIn("Application generated successfully", logs)

            # Ensure log file handler is cleaned up
            self.assertIsNone(self.cli._log_handler)
        finally:
            if os.path.exists(log_name):
                os.remove(log_name)


if __name__ == "__main__":
    unittest.main()
