# -*- coding: utf-8 -*-
"""
Unit tests for FixtureBuilder.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.fixture_builder import FixtureBuilder
from ai_app_factory.builders.fixture_builder_exceptions import (
    FixtureBuildError,
    FixtureBuilderError,
    FixtureBuildValidationError,
)
from ai_app_factory.generators.fixture_generator_models import GeneratedFixture


class TestFixtureBuilder(unittest.TestCase):
    """Verifies FixtureBuilder execution, directory structures, overwrite options, and validation."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_root = self.temp_dir.name
        self.builder = FixtureBuilder(self.output_root)

        # A standard mock GeneratedFixture
        self.valid_target = GeneratedFixture(
            fixture_type="Custom Field",
            name="student_custom_fields",
            json_definition={
                "dt": "Student",
                "fieldname": "custom_parent_name",
                "fieldtype": "Data",
                "label": "Parent Name"
            },
            records=[]
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Exception Hierarchy & supports() checks
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify FixtureBuilder exceptions inherit correctly."""
        self.assertTrue(issubclass(FixtureBuildError, FixtureBuilderError))
        self.assertTrue(issubclass(FixtureBuildValidationError, FixtureBuilderError))
        self.assertTrue(issubclass(FixtureBuilderError, BaseBuilderError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedFixture targets."""
        self.assertTrue(self.builder.supports(self.valid_target))
        self.assertFalse(self.builder.supports("not_a_fixture"))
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
        self.assertEqual(result.metadata["artifact_name"], "student_custom_fields")
        self.assertEqual(result.metadata["artifact_type"], "fixture")
        self.assertEqual(result.metadata["module"], "fixtures")

        # Verify folder path
        expected_dir = os.path.join(self.output_root, "fixtures")
        self.assertEqual(result.metadata["output_directory"], expected_dir)
        self.assertTrue(os.path.isdir(expected_dir))

        # Check JSON definition contents and encoding
        json_path = os.path.join(expected_dir, "student_custom_fields.json")
        self.assertTrue(os.path.exists(json_path))
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["dt"], "Student")

        # Verify metadata files_written and relative_paths
        self.assertIn(os.path.abspath(json_path), result.metadata["files_written"])
        self.assertIn("fixtures/student_custom_fields.json", result.metadata["relative_paths"])

    # ------------------------------------------------------------------
    # Overwrite Behavior checks
    # ------------------------------------------------------------------

    def test_overwrite_enabled_vs_disabled(self) -> None:
        """Verify overwriting works when enabled, and skips writing when disabled."""
        self.builder.build(self.valid_target)
        expected_dir = os.path.join(self.output_root, "fixtures")
        json_path = os.path.join(expected_dir, "student_custom_fields.json")

        modified_target = GeneratedFixture(
            fixture_type="Custom Field",
            name="student_custom_fields",
            json_definition={
                "dt": "Student",
                "fieldname": "custom_parent_name",
                "fieldtype": "Data",
                "label": "Modified Label"
            },
            records=[]
        )

        # 1. Build with overwrite=False
        self.builder.build(modified_target, overwrite=False)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["label"], "Parent Name")  # unchanged

        # 2. Build with overwrite=True
        self.builder.build(modified_target, overwrite=True)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["label"], "Modified Label")  # updated!

    # ------------------------------------------------------------------
    # Validation failures
    # ------------------------------------------------------------------

    def test_invalid_targets_raise_validation_error(self) -> None:
        """Verify validation errors are raised on missing properties/fields."""
        with self.assertRaises(FixtureBuildValidationError):
            self.builder.build("not_a_fixture")  # type: ignore

        bad_target_name = GeneratedFixture(
            fixture_type="Custom Field",
            name="",
            json_definition={"dt": "Student"}
        )
        with self.assertRaises(FixtureBuildValidationError):
            self.builder.build(bad_target_name)

        bad_target_type = GeneratedFixture(
            fixture_type="",
            name="student_custom_fields",
            json_definition={"dt": "Student"}
        )
        with self.assertRaises(FixtureBuildValidationError):
            self.builder.build(bad_target_type)

    # ------------------------------------------------------------------
    # Path & File System Error Wrapping Checks
    # ------------------------------------------------------------------

    def test_invalid_output_root_wrapping(self) -> None:
        """Verify that filesystem write failures are wrapped in FixtureBuildError."""
        file_path = os.path.join(self.output_root, "blocked_dir")
        with open(file_path, "w") as f:
            f.write("I am blocking the directory path")

        bad_builder = FixtureBuilder(file_path)
        with self.assertRaises(FixtureBuildError):
            bad_builder.build(self.valid_target)


if __name__ == "__main__":
    unittest.main()
