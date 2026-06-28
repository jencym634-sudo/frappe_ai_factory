# -*- coding: utf-8 -*-
"""
Unit tests for DashboardBuilder.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.dashboard_builder import DashboardBuilder
from ai_app_factory.builders.dashboard_builder_exceptions import (
    DashboardBuildError,
    DashboardBuilderError,
    DashboardBuildValidationError,
)
from ai_app_factory.generators.dashboard_generator_models import GeneratedDashboard


class TestDashboardBuilder(unittest.TestCase):
    """Verifies DashboardBuilder execution, directory structures, overwrite options, and validation."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_root = self.temp_dir.name
        self.builder = DashboardBuilder(self.output_root)

        # A standard mock GeneratedDashboard
        self.valid_target = GeneratedDashboard(
            name="School Dashboard",
            title="School Management Dashboard",
            json_definition={
                "name": "School Dashboard",
                "title": "School Management Dashboard",
                "module": "School Management",
                "charts": [],
                "cards": [],
                "number_cards": []
            },
            charts=[],
            cards=[],
            number_cards=[]
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Exception Hierarchy & supports() checks
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify DashboardBuilder exceptions inherit correctly."""
        self.assertTrue(issubclass(DashboardBuildError, DashboardBuilderError))
        self.assertTrue(issubclass(DashboardBuildValidationError, DashboardBuilderError))
        self.assertTrue(issubclass(DashboardBuilderError, BaseBuilderError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedDashboard targets."""
        self.assertTrue(self.builder.supports(self.valid_target))
        self.assertFalse(self.builder.supports("not_a_dashboard"))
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
        self.assertEqual(result.metadata["artifact_name"], "School Dashboard")
        self.assertEqual(result.metadata["artifact_type"], "dashboard")
        self.assertEqual(result.metadata["module"], "School Management")

        # Verify folder path
        expected_dir = os.path.join(
            self.output_root, "school_management", "dashboard", "school_dashboard"
        )
        self.assertEqual(result.metadata["output_directory"], expected_dir)
        self.assertTrue(os.path.isdir(expected_dir))

        # Check JSON definition contents and encoding
        json_path = os.path.join(expected_dir, "school_dashboard.json")
        self.assertTrue(os.path.exists(json_path))
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["name"], "School Dashboard")

        # Check __init__.py exists
        init_path = os.path.join(expected_dir, "__init__.py")
        self.assertTrue(os.path.exists(init_path))

        # Verify metadata files_written and relative_paths
        self.assertIn(os.path.abspath(json_path), result.metadata["files_written"])
        self.assertIn(os.path.abspath(init_path), result.metadata["files_written"])

        self.assertIn("school_management/dashboard/school_dashboard/school_dashboard.json", result.metadata["relative_paths"])
        self.assertIn("school_management/dashboard/school_dashboard/__init__.py", result.metadata["relative_paths"])

    # ------------------------------------------------------------------
    # Overwrite Behavior checks
    # ------------------------------------------------------------------

    def test_overwrite_enabled_vs_disabled(self) -> None:
        """Verify overwriting works when enabled, and skips writing when disabled."""
        self.builder.build(self.valid_target)
        expected_dir = os.path.join(
            self.output_root, "school_management", "dashboard", "school_dashboard"
        )
        json_path = os.path.join(expected_dir, "school_dashboard.json")

        modified_target = GeneratedDashboard(
            name="School Dashboard",
            title="School Management Dashboard",
            json_definition={
                "name": "School Dashboard",
                "title": "Modified Title",
                "module": "School Management",
                "charts": [],
                "cards": [],
                "number_cards": []
            },
            charts=[],
            cards=[],
            number_cards=[]
        )

        # 1. Build with overwrite=False
        self.builder.build(modified_target, overwrite=False)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["title"], "School Management Dashboard")  # unchanged

        # 2. Build with overwrite=True
        self.builder.build(modified_target, overwrite=True)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["title"], "Modified Title")  # updated!

    # ------------------------------------------------------------------
    # Validation failures
    # ------------------------------------------------------------------

    def test_invalid_targets_raise_validation_error(self) -> None:
        """Verify validation errors are raised on missing properties/fields."""
        with self.assertRaises(DashboardBuildValidationError):
            self.builder.build("not_a_dashboard")  # type: ignore

        bad_target_name = GeneratedDashboard(
            name="",
            title="School",
            json_definition={"module": "School"},
            charts=[],
            cards=[],
            number_cards=[]
        )
        with self.assertRaises(DashboardBuildValidationError):
            self.builder.build(bad_target_name)

        bad_target_module = GeneratedDashboard(
            name="School Dashboard",
            title="School",
            json_definition={"name": "School Dashboard"},  # module missing
            charts=[],
            cards=[],
            number_cards=[]
        )
        with self.assertRaises(DashboardBuildValidationError):
            self.builder.build(bad_target_module)

    # ------------------------------------------------------------------
    # Path & File System Error Wrapping Checks
    # ------------------------------------------------------------------

    def test_invalid_output_root_wrapping(self) -> None:
        """Verify that filesystem write failures are wrapped in DashboardBuildError."""
        file_path = os.path.join(self.output_root, "blocked_dir")
        with open(file_path, "w") as f:
            f.write("I am blocking the directory path")

        bad_builder = DashboardBuilder(file_path)
        with self.assertRaises(DashboardBuildError):
            bad_builder.build(self.valid_target)


if __name__ == "__main__":
    unittest.main()
