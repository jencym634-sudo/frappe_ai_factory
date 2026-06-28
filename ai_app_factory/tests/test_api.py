# -*- coding: utf-8 -*-
"""
Unit tests for Frappe V1 API.
"""

import sys
import unittest
from unittest.mock import MagicMock, patch

# Isolated mocking of frappe module before importing the api layer
class ValidationError(Exception):
    pass

def mock_throw(msg, exc=None):
    if exc:
        raise exc(msg)
    raise Exception(msg)

mock_frappe = MagicMock()
mock_frappe.ValidationError = ValidationError
mock_frappe.throw = mock_throw
mock_frappe.form_dict = {}

def whitelist(*args, **kwargs):
    def decorator(f):
        f.frappe_whitelisted = True
        return f
    return decorator
mock_frappe.whitelist = whitelist

sys.modules["frappe"] = mock_frappe

import tempfile
import os

from ai_app_factory.api.v1.api import (
    generate_application,
    health,
    version,
    supported_artifacts,
    supported_pipeline,
)
from ai_app_factory.api.integration_models import GenerationResponse


class TestFrappeAPI(unittest.TestCase):
    """
    Verifies input validations, boolean parsing, exception translations,
    and output formats on whitelisted API v1 methods.
    """

    def setUp(self) -> None:
        mock_frappe.form_dict = {}
        self.mock_adapter_instance = MagicMock()
        
        self.success_response = GenerationResponse(
            success=True,
            execution_time_seconds=0.55,
            output_directory="/tmp/apps",
            artifacts_count=2,
            validation_passed=True,
            build_executed=True,
            errors={},
            warnings=[],
            metadata={"counts": 2}
        )
        self.mock_adapter_instance.generate_from_prompt.return_value = self.success_response
        self.mock_adapter_instance.generate_from_file.return_value = self.success_response

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_missing_inputs(self, mock_adapter: MagicMock) -> None:
        """Verify ValidationError when prompt/file requirements are missing."""
        mock_adapter.return_value = self.mock_adapter_instance

        # 1. Missing both requirements sources
        with self.assertRaises(ValidationError) as ctx:
            generate_application(output_path="/tmp/apps")
        self.assertIn("Exactly one of 'prompt' or 'requirements_file' must be supplied", str(ctx.exception))

        # 2. Missing output_path when dry_run=False
        with self.assertRaises(ValidationError) as ctx2:
            generate_application(prompt="Build school app", output_path=None)
        self.assertIn("Output path is mandatory unless dry_run is enabled", str(ctx2.exception))

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_prompt_and_file_mutually_exclusive(self, mock_adapter: MagicMock) -> None:
        """Verify ValidationError when both prompt and file are specified."""
        mock_adapter.return_value = self.mock_adapter_instance
        with self.assertRaises(ValidationError) as ctx:
            generate_application(prompt="school", requirements_file="file.txt", output_path="/tmp")
        self.assertIn("Exactly one of 'prompt' or 'requirements_file'", str(ctx.exception))

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_empty_prompt(self, mock_adapter: MagicMock) -> None:
        """Verify ValidationError when prompt contains only whitespace."""
        mock_adapter.return_value = self.mock_adapter_instance
        with self.assertRaises(ValidationError) as ctx:
            generate_application(prompt="   \n  ", output_path="/tmp")
        self.assertIn("Prompt cannot be empty", str(ctx.exception))

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_missing_file(self, mock_adapter: MagicMock) -> None:
        """Verify ValidationError when requirements file doesn't exist."""
        mock_adapter.return_value = self.mock_adapter_instance
        with self.assertRaises(ValidationError) as ctx:
            generate_application(requirements_file="nonexistent_req.txt", output_path="/tmp")
        self.assertIn("Requirements file not found", str(ctx.exception))

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_empty_file(self, mock_adapter: MagicMock) -> None:
        """Verify ValidationError when requirements file is empty."""
        mock_adapter.return_value = self.mock_adapter_instance
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("   \n ")
            tmp_name = f.name
        try:
            with self.assertRaises(ValidationError) as ctx:
                generate_application(requirements_file=tmp_name, output_path="/tmp")
            self.assertIn("Requirements file is empty", str(ctx.exception))
        finally:
            os.remove(tmp_name)

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_boolean_parsing(self, mock_adapter: MagicMock) -> None:
        """Verify string booleans ('true', '1') are parsed into standard booleans."""
        mock_adapter.return_value = self.mock_adapter_instance

        # String overwrite="true", dry_run="1"
        res = generate_application(
            prompt="hospital app",
            output_path="/tmp/out",
            overwrite="true",
            dry_run="1"
        )
        self.assertTrue(res["success"])
        self.mock_adapter_instance.generate_from_prompt.assert_called_with(
            prompt="hospital app",
            output_path="/tmp/out",
            overwrite=True,
            dry_run=True,
            on_progress=None
        )

        # String overwrite="false", dry_run="0"
        generate_application(
            prompt="hospital app",
            output_path="/tmp/out",
            overwrite="false",
            dry_run="0"
        )
        self.mock_adapter_instance.generate_from_prompt.assert_called_with(
            prompt="hospital app",
            output_path="/tmp/out",
            overwrite=False,
            dry_run=False,
            on_progress=None
        )

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_dry_run_success_no_output_path(self, mock_adapter: MagicMock) -> None:
        """Verify generate_application allows missing output_path when dry_run=True."""
        mock_adapter.return_value = self.mock_adapter_instance
        
        res = generate_application(
            prompt="school app",
            output_path=None,
            dry_run=True
        )
        self.assertTrue(res["success"])
        self.mock_adapter_instance.generate_from_prompt.assert_called_with(
            prompt="school app",
            output_path=None,
            overwrite=False,
            dry_run=True,
            on_progress=None
        )

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_from_file_success(self, mock_adapter: MagicMock) -> None:
        """Verify successful generate_application from file requirements."""
        mock_adapter.return_value = self.mock_adapter_instance
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("school details")
            tmp_name = f.name
        try:
            res = generate_application(
                requirements_file=tmp_name,
                output_path="/tmp",
                overwrite=True
            )
            self.assertTrue(res["success"])
            self.mock_adapter_instance.generate_from_file.assert_called_with(
                requirements_file=tmp_name,
                output_path="/tmp",
                overwrite=True,
                dry_run=False,
                on_progress=None
            )
        finally:
            os.remove(tmp_name)

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_generate_application_fallback_to_form_dict(self, mock_adapter: MagicMock) -> None:
        """Verify API falls back to frappe.form_dict values when direct arguments are missing."""
        mock_adapter.return_value = self.mock_adapter_instance
        mock_frappe.form_dict = {
            "prompt": "school app from form dict",
            "output_path": "/tmp/out2",
            "overwrite": "true",
            "dry_run": "true"
        }
        res = generate_application()
        self.assertTrue(res["success"])
        self.mock_adapter_instance.generate_from_prompt.assert_called_with(
            prompt="school app from form dict",
            output_path="/tmp/out2",
            overwrite=True,
            dry_run=True,
            on_progress=None
        )

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_exception_translations(self, mock_adapter: MagicMock) -> None:
        """Verify execution exceptions are wrapped in ValidationError."""
        mock_adapter.return_value = self.mock_adapter_instance
        
        # Test standard adapter error
        from ai_app_factory.api.frappe_integration_exceptions import FrappeExecutionError
        self.mock_adapter_instance.generate_from_prompt.side_effect = FrappeExecutionError("Network Timeout")
        with self.assertRaises(ValidationError) as ctx:
            generate_application(prompt="app", output_path="/tmp")
        self.assertIn("Network Timeout", str(ctx.exception))

        # Test unexpected generic exception
        self.mock_adapter_instance.generate_from_prompt.side_effect = ValueError("Value bad")
        with self.assertRaises(ValidationError) as ctx2:
            generate_application(prompt="app", output_path="/tmp")
        self.assertIn("Unexpected generation failure: Value bad", str(ctx2.exception))

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_health_version_info_endpoints(self, mock_adapter: MagicMock) -> None:
        """Verify health, version, artifacts, and pipeline endpoints return correct payloads."""
        mock_adapter.return_value = self.mock_adapter_instance

        self.mock_adapter_instance.health_check.return_value = True
        self.mock_adapter_instance.version.return_value = {"version": "1.0.0"}
        self.mock_adapter_instance.supported_artifacts.return_value = ["doctypes"]
        self.mock_adapter_instance.supported_pipeline.return_value = ["analysis"]

        self.assertEqual(health(), {"healthy": True})
        self.assertEqual(version(), {"version": "1.0.0"})
        self.assertEqual(supported_artifacts(), {"artifacts": ["doctypes"]})
        self.assertEqual(supported_pipeline(), {"pipeline": ["analysis"]})

    @patch("ai_app_factory.api.v1.api.FrappeAdapter")
    def test_health_version_exceptions(self, mock_adapter: MagicMock) -> None:
        """Verify API throws ValidationError on endpoint failures."""
        mock_adapter.return_value = self.mock_adapter_instance
        self.mock_adapter_instance.health_check.side_effect = RuntimeError("health crash")
        self.mock_adapter_instance.version.side_effect = RuntimeError("version crash")
        self.mock_adapter_instance.supported_artifacts.side_effect = RuntimeError("artifacts crash")
        self.mock_adapter_instance.supported_pipeline.side_effect = RuntimeError("pipeline crash")

        with self.assertRaises(ValidationError) as ctx_h:
            health()
        self.assertIn("Health check failed", str(ctx_h.exception))

        with self.assertRaises(ValidationError) as ctx_v:
            version()
        self.assertIn("Version query failed", str(ctx_v.exception))

        with self.assertRaises(ValidationError) as ctx_a:
            supported_artifacts()
        self.assertIn("Supported artifacts query failed", str(ctx_a.exception))

        with self.assertRaises(ValidationError) as ctx_p:
            supported_pipeline()
        self.assertIn("Supported pipeline query failed", str(ctx_p.exception))


if __name__ == "__main__":
    unittest.main()
