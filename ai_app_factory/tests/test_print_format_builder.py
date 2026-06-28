# -*- coding: utf-8 -*-
"""
Unit tests for PrintFormatBuilder.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.print_format_builder import PrintFormatBuilder
from ai_app_factory.builders.print_format_builder_exceptions import (
    PrintFormatBuildError,
    PrintFormatBuilderError,
    PrintFormatBuildValidationError,
)
from ai_app_factory.generators.print_format_generator_models import GeneratedPrintFormat


class TestPrintFormatBuilder(unittest.TestCase):
    """Verifies PrintFormatBuilder execution, directory structures, overwrite options, and validation."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_root = self.temp_dir.name
        self.builder = PrintFormatBuilder(self.output_root)

        # A standard mock GeneratedPrintFormat
        self.valid_target = GeneratedPrintFormat(
            name="Student Card",
            doctype="Student",
            json_definition={
                "name": "Student Card",
                "doc_type": "Student",
                "module": "School Management",
                "format": "HTML",
            },
            html="<div class='student-card'>Student Name: {{ doc.name }}</div>"
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Exception Hierarchy & supports() checks
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify PrintFormatBuilder exceptions inherit correctly."""
        self.assertTrue(issubclass(PrintFormatBuildError, PrintFormatBuilderError))
        self.assertTrue(issubclass(PrintFormatBuildValidationError, PrintFormatBuilderError))
        self.assertTrue(issubclass(PrintFormatBuilderError, BaseBuilderError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedPrintFormat targets."""
        self.assertTrue(self.builder.supports(self.valid_target))
        self.assertFalse(self.builder.supports("not_a_print_format"))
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
        self.assertEqual(result.metadata["artifact_name"], "Student Card")
        self.assertEqual(result.metadata["artifact_type"], "print_format")
        self.assertEqual(result.metadata["module"], "School Management")

        # Verify folder path
        expected_dir = os.path.join(
            self.output_root, "school_management", "print_format", "student_card"
        )
        self.assertEqual(result.metadata["output_directory"], expected_dir)
        self.assertTrue(os.path.isdir(expected_dir))

        # Check JSON definition contents and encoding
        json_path = os.path.join(expected_dir, "student_card.json")
        self.assertTrue(os.path.exists(json_path))
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["name"], "Student Card")

        # Check HTML file contents
        html_path = os.path.join(expected_dir, "student_card.html")
        self.assertTrue(os.path.exists(html_path))
        with open(html_path, "r", encoding="utf-8") as f:
            loaded_html = f.read()
        self.assertEqual(loaded_html, self.valid_target.html)

        # Check __init__.py exists
        init_path = os.path.join(expected_dir, "__init__.py")
        self.assertTrue(os.path.exists(init_path))

        # Verify metadata files_written and relative_paths
        self.assertIn(os.path.abspath(json_path), result.metadata["files_written"])
        self.assertIn(os.path.abspath(html_path), result.metadata["files_written"])
        self.assertIn(os.path.abspath(init_path), result.metadata["files_written"])

        self.assertIn("school_management/print_format/student_card/student_card.json", result.metadata["relative_paths"])
        self.assertIn("school_management/print_format/student_card/student_card.html", result.metadata["relative_paths"])
        self.assertIn("school_management/print_format/student_card/__init__.py", result.metadata["relative_paths"])

    # ------------------------------------------------------------------
    # Overwrite Behavior checks
    # ------------------------------------------------------------------

    def test_overwrite_enabled_vs_disabled(self) -> None:
        """Verify overwriting works when enabled, and skips writing when disabled."""
        self.builder.build(self.valid_target)
        expected_dir = os.path.join(
            self.output_root, "school_management", "print_format", "student_card"
        )
        html_path = os.path.join(expected_dir, "student_card.html")

        modified_target = GeneratedPrintFormat(
            name="Student Card",
            doctype="Student",
            json_definition={
                "name": "Student Card",
                "doc_type": "Student",
                "module": "School Management",
                "format": "HTML",
            },
            html="<div class='student-card'>Modified Title</div>"
        )

        # 1. Build with overwrite=False
        self.builder.build(modified_target, overwrite=False)
        with open(html_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertEqual(content, self.valid_target.html)  # unchanged

        # 2. Build with overwrite=True
        self.builder.build(modified_target, overwrite=True)
        with open(html_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertEqual(content, modified_target.html)  # updated!

    # ------------------------------------------------------------------
    # Validation failures
    # ------------------------------------------------------------------

    def test_invalid_targets_raise_validation_error(self) -> None:
        """Verify validation errors are raised on missing properties/fields."""
        with self.assertRaises(PrintFormatBuildValidationError):
            self.builder.build("not_a_print_format")  # type: ignore

        bad_target_name = GeneratedPrintFormat(
            name="",
            doctype="Student",
            json_definition={"module": "School"}
        )
        with self.assertRaises(PrintFormatBuildValidationError):
            self.builder.build(bad_target_name)

        bad_target_module = GeneratedPrintFormat(
            name="Student Card",
            doctype="Student",
            json_definition={"name": "Student Card"}  # module missing
        )
        with self.assertRaises(PrintFormatBuildValidationError):
            self.builder.build(bad_target_module)

    # ------------------------------------------------------------------
    # Path & File System Error Wrapping Checks
    # ------------------------------------------------------------------

    def test_invalid_output_root_wrapping(self) -> None:
        """Verify that filesystem write failures are wrapped in PrintFormatBuildError."""
        file_path = os.path.join(self.output_root, "blocked_dir")
        with open(file_path, "w") as f:
            f.write("I am blocking the directory path")

        bad_builder = PrintFormatBuilder(file_path)
        with self.assertRaises(PrintFormatBuildError):
            bad_builder.build(self.valid_target)


if __name__ == "__main__":
    unittest.main()
