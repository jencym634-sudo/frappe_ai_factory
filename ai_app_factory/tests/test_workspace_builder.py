# -*- coding: utf-8 -*-
"""
Unit tests for WorkspaceBuilder.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.workspace_builder import WorkspaceBuilder
from ai_app_factory.builders.workspace_builder_exceptions import (
    WorkspaceBuildError,
    WorkspaceBuilderError,
    WorkspaceBuildValidationError,
)
from ai_app_factory.generators.workspace_generator_models import GeneratedWorkspace


class TestWorkspaceBuilder(unittest.TestCase):
    """Verifies WorkspaceBuilder execution, directory structures, overwrite options, and validation."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_root = self.temp_dir.name
        self.builder = WorkspaceBuilder(self.output_root)

        # A standard mock GeneratedWorkspace
        self.valid_target = GeneratedWorkspace(
            name="School Workspace",
            label="School Management Workspace",
            json_definition={
                "name": "School Workspace",
                "label": "School Management Workspace",
                "module": "School Management",
                "charts": [],
                "shortcuts": [],
                "links": []
            },
            charts=[],
            shortcuts=[],
            links=[]
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Exception Hierarchy & supports() checks
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify WorkspaceBuilder exceptions inherit correctly."""
        self.assertTrue(issubclass(WorkspaceBuildError, WorkspaceBuilderError))
        self.assertTrue(issubclass(WorkspaceBuildValidationError, WorkspaceBuilderError))
        self.assertTrue(issubclass(WorkspaceBuilderError, BaseBuilderError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedWorkspace targets."""
        self.assertTrue(self.builder.supports(self.valid_target))
        self.assertFalse(self.builder.supports("not_a_workspace"))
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
        self.assertEqual(result.metadata["artifact_name"], "School Workspace")
        self.assertEqual(result.metadata["artifact_type"], "workspace")
        self.assertEqual(result.metadata["module"], "School Management")

        # Verify folder path
        expected_dir = os.path.join(
            self.output_root, "school_management", "workspace", "school_workspace"
        )
        self.assertEqual(result.metadata["output_directory"], expected_dir)
        self.assertTrue(os.path.isdir(expected_dir))

        # Check JSON definition contents and encoding
        json_path = os.path.join(expected_dir, "school_workspace.json")
        self.assertTrue(os.path.exists(json_path))
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["name"], "School Workspace")

        # Check __init__.py exists
        init_path = os.path.join(expected_dir, "__init__.py")
        self.assertTrue(os.path.exists(init_path))

        # Verify metadata files_written and relative_paths
        self.assertIn(os.path.abspath(json_path), result.metadata["files_written"])
        self.assertIn(os.path.abspath(init_path), result.metadata["files_written"])

        self.assertIn("school_management/workspace/school_workspace/school_workspace.json", result.metadata["relative_paths"])
        self.assertIn("school_management/workspace/school_workspace/__init__.py", result.metadata["relative_paths"])

    # ------------------------------------------------------------------
    # Overwrite Behavior checks
    # ------------------------------------------------------------------

    def test_overwrite_enabled_vs_disabled(self) -> None:
        """Verify overwriting works when enabled, and skips writing when disabled."""
        # Initial build
        self.builder.build(self.valid_target)
        expected_dir = os.path.join(
            self.output_root, "school_management", "workspace", "school_workspace"
        )
        json_path = os.path.join(expected_dir, "school_workspace.json")

        # Modify target json_definition
        modified_target = GeneratedWorkspace(
            name="School Workspace",
            label="School Management Workspace",
            json_definition={
                "name": "School Workspace",
                "label": "Modified Workspace",
                "module": "School Management",
                "charts": [],
                "shortcuts": [],
                "links": []
            },
            charts=[],
            shortcuts=[],
            links=[]
        )

        # 1. Build with overwrite=False
        self.builder.build(modified_target, overwrite=False)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["label"], "School Management Workspace")  # unchanged

        # 2. Build with overwrite=True
        self.builder.build(modified_target, overwrite=True)
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["label"], "Modified Workspace")  # updated!

    # ------------------------------------------------------------------
    # Validation failures
    # ------------------------------------------------------------------

    def test_invalid_targets_raise_validation_error(self) -> None:
        """Verify validation errors are raised on missing properties/fields."""
        # 1. Non-GeneratedWorkspace target
        with self.assertRaises(WorkspaceBuildValidationError):
            self.builder.build("not_a_workspace")  # type: ignore

        # 2. Target with empty name
        bad_target_name = GeneratedWorkspace(
            name="",
            label="School",
            json_definition={"module": "School"},
            charts=[],
            shortcuts=[],
            links=[]
        )
        with self.assertRaises(WorkspaceBuildValidationError):
            self.builder.build(bad_target_name)

        # 3. Target with missing JSON definition (not a dict)
        bad_target_json = GeneratedWorkspace(
            name="School Workspace",
            label="School",
            json_definition=None,  # type: ignore
            charts=[],
            shortcuts=[],
            links=[]
        )
        with self.assertRaises(WorkspaceBuildValidationError):
            self.builder.build(bad_target_json)

        # 4. Target with missing module
        bad_target_module = GeneratedWorkspace(
            name="School Workspace",
            label="School",
            json_definition={"name": "School Workspace"},  # module missing
            charts=[],
            shortcuts=[],
            links=[]
        )
        with self.assertRaises(WorkspaceBuildValidationError):
            self.builder.build(bad_target_module)

    # ------------------------------------------------------------------
    # Path & File System Error Wrapping Checks
    # ------------------------------------------------------------------

    def test_invalid_output_root_wrapping(self) -> None:
        """Verify that filesystem write failures are wrapped in WorkspaceBuildError."""
        # Set output root to a file path, so directory creation fails
        file_path = os.path.join(self.output_root, "blocked_dir")
        with open(file_path, "w") as f:
            f.write("I am blocking the directory path")

        bad_builder = WorkspaceBuilder(file_path)
        with self.assertRaises(WorkspaceBuildError) as ctx:
            bad_builder.build(self.valid_target)

        self.assertIn("Failed to build Workspace files", str(ctx.exception))
        # Original OS/system exception chain should be preserved
        self.assertIsNotNone(ctx.exception.__cause__)


if __name__ == "__main__":
    unittest.main()
