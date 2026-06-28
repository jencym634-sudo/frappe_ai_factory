# -*- coding: utf-8 -*-
"""
Unit tests for ReportBuilder.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.report_builder import ReportBuilder
from ai_app_factory.builders.report_builder_exceptions import (
    ReportBuildError,
    ReportBuilderError,
    ReportBuildValidationError,
)
from ai_app_factory.generators.report_generator_models import GeneratedReport


class TestReportBuilder(unittest.TestCase):
    """Verifies ReportBuilder execution, directory structures, overwrite options, and validation."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_root = self.temp_dir.name
        self.builder = ReportBuilder(self.output_root)

        # A standard mock GeneratedReport
        self.valid_target = GeneratedReport(
            name="Student List",
            report_type="Query Report",
            json_definition={
                "name": "Student List",
                "report_type": "Query Report",
                "module": "School Management",
                "columns": [],
                "filters": []
            },
            columns=[],
            filters=[],
            query="SELECT * FROM tabStudent"
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Exception Hierarchy & supports() checks
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify ReportBuilder exceptions inherit correctly."""
        self.assertTrue(issubclass(ReportBuildError, ReportBuilderError))
        self.assertTrue(issubclass(ReportBuildValidationError, ReportBuilderError))
        self.assertTrue(issubclass(ReportBuilderError, BaseBuilderError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedReport targets."""
        self.assertTrue(self.builder.supports(self.valid_target))
        self.assertFalse(self.builder.supports("not_a_report"))
        self.assertFalse(self.builder.supports(None))

    # ------------------------------------------------------------------
    # Successful Build & Output Directory Layout Checks
    # ------------------------------------------------------------------

    def test_successful_build(self) -> None:
        """Verify standard successful build, checking folder nesting and UTF-8 files."""
        result = self.builder.build(self.valid_target)

        # Verify BuildResult structure
        self.assertTrue(result.success)
        self.assertEqual(result.successful_builds, [self.valid_target])
        self.assertEqual(result.failed_builds, [])
        self.assertEqual(result.errors, {})
        self.assertGreaterEqual(result.execution_time_seconds, 0)
        self.assertEqual(result.metadata["artifact_name"], "Student List")
        self.assertEqual(result.metadata["artifact_type"], "report")
        self.assertEqual(result.metadata["module"], "School Management")

        # Verify folder path
        expected_dir = os.path.join(
            self.output_root, "school_management", "report", "student_list"
        )
        self.assertEqual(result.metadata["output_directory"], expected_dir)
        self.assertTrue(os.path.isdir(expected_dir))

        # Check JSON definition contents and encoding
        json_path = os.path.join(expected_dir, "student_list.json")
        self.assertTrue(os.path.exists(json_path))
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["name"], "Student List")

        # Check controller file does not exist (Query Report has no controller unless explicitly forced)
        py_path = os.path.join(expected_dir, "student_list.py")
        self.assertFalse(os.path.exists(py_path))

        # Check __init__.py exists
        init_path = os.path.join(expected_dir, "__init__.py")
        self.assertTrue(os.path.exists(init_path))

    def test_script_report_controller_generation(self) -> None:
        """Verify that Script Report type writes a python controller."""
        script_target = GeneratedReport(
            name="Student Script Report",
            report_type="Script Report",
            json_definition={
                "name": "Student Script Report",
                "report_type": "Script Report",
                "module": "School Management",
            },
            query="def execute(filters=None):\n    return [], []"
        )
        result = self.builder.build(script_target)
        self.assertTrue(result.success)

        expected_dir = os.path.join(
            self.output_root, "school_management", "report", "student_script_report"
        )
        py_path = os.path.join(expected_dir, "student_script_report.py")
        self.assertTrue(os.path.exists(py_path))
        with open(py_path, "r", encoding="utf-8") as f:
            loaded_py = f.read()
        self.assertEqual(loaded_py, "def execute(filters=None):\n    return [], []")

    # ------------------------------------------------------------------
    # Overwrite Behavior checks
    # ------------------------------------------------------------------

    def test_overwrite_enabled_vs_disabled(self) -> None:
        """Verify overwriting works when enabled, and skips writing when disabled."""
        self.builder.build(self.valid_target)
        expected_dir = os.path.join(
            self.output_root, "school_management", "report", "student_list"
        )
        json_path = os.path.join(expected_dir, "student_list.json")

        modified_target = GeneratedReport(
            name="Student List",
            report_type="Query Report",
            json_definition={
                "name": "Student List",
                "report_type": "Query Report",
                "module": "School Management",
                "columns": [{"label": "Name"}],
                "filters": []
            },
            columns=[],
            filters=[],
            query="SELECT * FROM tabStudent"
        )

        # 1. Build with overwrite=False
        self.builder.build(modified_target, overwrite=False)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["columns"], [])  # unchanged

        # 2. Build with overwrite=True
        self.builder.build(modified_target, overwrite=True)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["columns"], [{"label": "Name"}])  # updated!

    # ------------------------------------------------------------------
    # Validation failures
    # ------------------------------------------------------------------

    def test_invalid_targets_raise_validation_error(self) -> None:
        """Verify validation errors are raised on missing properties/fields."""
        with self.assertRaises(ReportBuildValidationError):
            self.builder.build("not_a_report")  # type: ignore

        bad_target_name = GeneratedReport(
            name="",
            report_type="Query Report",
            json_definition={"module": "School"},
            query=""
        )
        with self.assertRaises(ReportBuildValidationError):
            self.builder.build(bad_target_name)

        bad_target_module = GeneratedReport(
            name="Report",
            report_type="Query Report",
            json_definition={"name": "Report"},  # module missing
            query=""
        )
        with self.assertRaises(ReportBuildValidationError):
            self.builder.build(bad_target_module)

    # ------------------------------------------------------------------
    # Path & File System Error Wrapping Checks
    # ------------------------------------------------------------------

    def test_invalid_output_root_wrapping(self) -> None:
        """Verify that filesystem write failures are wrapped in ReportBuildError."""
        file_path = os.path.join(self.output_root, "blocked_dir")
        with open(file_path, "w") as f:
            f.write("I am blocking the directory path")

        bad_builder = ReportBuilder(file_path)
        with self.assertRaises(ReportBuildError):
            bad_builder.build(self.valid_target)


if __name__ == "__main__":
    unittest.main()
