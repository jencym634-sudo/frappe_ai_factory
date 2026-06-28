# -*- coding: utf-8 -*-
"""
Unit tests for WebFormBuilder.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.web_form_builder import WebFormBuilder
from ai_app_factory.builders.web_form_builder_exceptions import (
    WebFormBuildError,
    WebFormBuilderError,
    WebFormBuildValidationError,
)
from ai_app_factory.generators.webform_generator_models import GeneratedWebForm


class TestWebFormBuilder(unittest.TestCase):
    """Verifies WebFormBuilder execution, directory structures, overwrite options, and validation."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_root = self.temp_dir.name
        self.builder = WebFormBuilder(self.output_root)

        # A standard mock GeneratedWebForm
        self.valid_target = GeneratedWebForm(
            name="Student Admission Form",
            doctype="Student",
            json_definition={
                "name": "Student Admission Form",
                "doc_type": "Student",
                "module": "School Management",
                "fields": []
            },
            title="Student Admission",
            fields=[],
            success_message="Admission application submitted successfully!"
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Exception Hierarchy & supports() checks
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify WebFormBuilder exceptions inherit correctly."""
        self.assertTrue(issubclass(WebFormBuildError, WebFormBuilderError))
        self.assertTrue(issubclass(WebFormBuildValidationError, WebFormBuilderError))
        self.assertTrue(issubclass(WebFormBuilderError, BaseBuilderError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedWebForm targets."""
        self.assertTrue(self.builder.supports(self.valid_target))
        self.assertFalse(self.builder.supports("not_a_webform"))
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
        self.assertEqual(result.metadata["artifact_name"], "Student Admission Form")
        self.assertEqual(result.metadata["artifact_type"], "web_form")
        self.assertEqual(result.metadata["module"], "School Management")

        # Verify folder path
        expected_dir = os.path.join(
            self.output_root, "school_management", "web_form", "student_admission_form"
        )
        self.assertEqual(result.metadata["output_directory"], expected_dir)
        self.assertTrue(os.path.isdir(expected_dir))

        # Check JSON definition contents and encoding
        json_path = os.path.join(expected_dir, "student_admission_form.json")
        self.assertTrue(os.path.exists(json_path))
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["name"], "Student Admission Form")
        self.assertEqual(loaded_json["success_message"], "Admission application submitted successfully!")

        # Check __init__.py exists
        init_path = os.path.join(expected_dir, "__init__.py")
        self.assertTrue(os.path.exists(init_path))

        # Verify metadata files_written and relative_paths
        self.assertIn(os.path.abspath(json_path), result.metadata["files_written"])
        self.assertIn(os.path.abspath(init_path), result.metadata["files_written"])

        self.assertIn("school_management/web_form/student_admission_form/student_admission_form.json", result.metadata["relative_paths"])
        self.assertIn("school_management/web_form/student_admission_form/__init__.py", result.metadata["relative_paths"])

    # ------------------------------------------------------------------
    # Overwrite Behavior checks
    # ------------------------------------------------------------------

    def test_overwrite_enabled_vs_disabled(self) -> None:
        """Verify overwriting works when enabled, and skips writing when disabled."""
        self.builder.build(self.valid_target)
        expected_dir = os.path.join(
            self.output_root, "school_management", "web_form", "student_admission_form"
        )
        json_path = os.path.join(expected_dir, "student_admission_form.json")

        modified_target = GeneratedWebForm(
            name="Student Admission Form",
            doctype="Student",
            json_definition={
                "name": "Student Admission Form",
                "doc_type": "Student",
                "module": "School Management",
                "fields": []
            },
            title="Student Admission",
            fields=[],
            success_message="Modified Success Message!"
        )

        # 1. Build with overwrite=False
        self.builder.build(modified_target, overwrite=False)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["success_message"], "Admission application submitted successfully!")  # unchanged

        # 2. Build with overwrite=True
        self.builder.build(modified_target, overwrite=True)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["success_message"], "Modified Success Message!")  # updated!

    # ------------------------------------------------------------------
    # Validation failures
    # ------------------------------------------------------------------

    def test_invalid_targets_raise_validation_error(self) -> None:
        """Verify validation errors are raised on missing properties/fields."""
        with self.assertRaises(WebFormBuildValidationError):
            self.builder.build("not_a_webform")  # type: ignore

        bad_target_name = GeneratedWebForm(
            name="",
            doctype="Student",
            json_definition={"module": "School"}
        )
        with self.assertRaises(WebFormBuildValidationError):
            self.builder.build(bad_target_name)

        bad_target_module = GeneratedWebForm(
            name="Student Admission Form",
            doctype="Student",
            json_definition={"name": "Student Admission Form"}  # module missing
        )
        with self.assertRaises(WebFormBuildValidationError):
            self.builder.build(bad_target_module)

    # ------------------------------------------------------------------
    # Path & File System Error Wrapping Checks
    # ------------------------------------------------------------------

    def test_invalid_output_root_wrapping(self) -> None:
        """Verify that filesystem write failures are wrapped in WebFormBuildError."""
        file_path = os.path.join(self.output_root, "blocked_dir")
        with open(file_path, "w") as f:
            f.write("I am blocking the directory path")

        bad_builder = WebFormBuilder(file_path)
        with self.assertRaises(WebFormBuildError):
            bad_builder.build(self.valid_target)


if __name__ == "__main__":
    unittest.main()
