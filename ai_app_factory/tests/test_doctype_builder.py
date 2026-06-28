# -*- coding: utf-8 -*-
"""
Unit tests for DocTypeBuilder.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.doctype_builder import DocTypeBuilder
from ai_app_factory.builders.doctype_builder_exceptions import (
    DocTypeBuildError,
    DocTypeBuilderError,
    DocTypeBuildValidationError,
)
from ai_app_factory.generators.doctype_generator_models import GeneratedDocType


class TestDocTypeBuilder(unittest.TestCase):
    """Verifies DocTypeBuilder execution, directory structures, overwrite options, and validation."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_root = self.temp_dir.name
        self.builder = DocTypeBuilder(self.output_root)

        # A standard mock GeneratedDocType
        self.valid_target = GeneratedDocType(
            name="Student",
            module="School Management",
            json_definition={
                "doctype": "DocType",
                "name": "Student",
                "fields": [{"fieldname": "first_name", "fieldtype": "Data"}]
            },
            controller_code="class Student:\n    pass\n",
            permissions=[],
            indexes=[]
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Exception Hierarchy & supports() checks
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify DocTypeBuilder exceptions inherit correctly."""
        self.assertTrue(issubclass(DocTypeBuildError, DocTypeBuilderError))
        self.assertTrue(issubclass(DocTypeBuildValidationError, DocTypeBuilderError))
        self.assertTrue(issubclass(DocTypeBuilderError, BaseBuilderError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedDocType targets."""
        self.assertTrue(self.builder.supports(self.valid_target))
        self.assertFalse(self.builder.supports("not_a_doctype"))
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
        self.assertEqual(result.metadata["artifact_name"], "Student")
        self.assertEqual(result.metadata["artifact_type"], "doctype")
        self.assertEqual(result.metadata["module"], "School Management")

        # Verify folder path
        expected_dir = os.path.join(
            self.output_root, "school_management", "doctype", "student"
        )
        self.assertEqual(result.metadata["output_directory"], expected_dir)
        self.assertTrue(os.path.isdir(expected_dir))

        # Check JSON definition contents and encoding
        json_path = os.path.join(expected_dir, "student.json")
        self.assertTrue(os.path.exists(json_path))
        with open(json_path, "r", encoding="utf-8") as f:
            loaded_json = json.load(f)
        self.assertEqual(loaded_json["name"], "Student")
        self.assertEqual(loaded_json["doctype"], "DocType")

        # Check Controller python script
        py_path = os.path.join(expected_dir, "student.py")
        self.assertTrue(os.path.exists(py_path))
        with open(py_path, "r", encoding="utf-8") as f:
            loaded_py = f.read()
        self.assertEqual(loaded_py, self.valid_target.controller_code)

        # Check __init__.py exists
        init_path = os.path.join(expected_dir, "__init__.py")
        self.assertTrue(os.path.exists(init_path))
        with open(init_path, "r", encoding="utf-8") as f:
            loaded_init = f.read()
        self.assertEqual(loaded_init, "")

        # Verify metadata files_written and relative_paths
        self.assertIn(os.path.abspath(json_path), result.metadata["files_written"])
        self.assertIn(os.path.abspath(py_path), result.metadata["files_written"])
        self.assertIn(os.path.abspath(init_path), result.metadata["files_written"])

        self.assertIn("school_management/doctype/student/student.json", result.metadata["relative_paths"])
        self.assertIn("school_management/doctype/student/student.py", result.metadata["relative_paths"])
        self.assertIn("school_management/doctype/student/__init__.py", result.metadata["relative_paths"])

    # ------------------------------------------------------------------
    # Overwrite Behavior checks
    # ------------------------------------------------------------------

    def test_overwrite_enabled_vs_disabled(self) -> None:
        """Verify overwriting works when enabled, and skips writing when disabled."""
        # Initial build
        self.builder.build(self.valid_target)
        expected_dir = os.path.join(
            self.output_root, "school_management", "doctype", "student"
        )
        py_path = os.path.join(expected_dir, "student.py")

        # Modify target controller code
        modified_target = GeneratedDocType(
            name="Student",
            module="School Management",
            json_definition=self.valid_target.json_definition,
            controller_code="# Modified Controller\n",
            permissions=[],
            indexes=[]
        )

        # 1. Build with overwrite=False
        self.builder.build(modified_target, overwrite=False)
        with open(py_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertEqual(content, self.valid_target.controller_code)  # unchanged

        # 2. Build with overwrite=True
        self.builder.build(modified_target, overwrite=True)
        with open(py_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertEqual(content, modified_target.controller_code)  # updated!

    # ------------------------------------------------------------------
    # Validation failures
    # ------------------------------------------------------------------

    def test_invalid_targets_raise_validation_error(self) -> None:
        """Verify validation errors are raised on missing properties/fields."""
        # 1. Non-GeneratedDocType target
        with self.assertRaises(DocTypeBuildValidationError):
            self.builder.build("not_a_doctype")  # type: ignore

        # 2. Target with empty name
        bad_target_name = GeneratedDocType(
            name="",
            module="School",
            json_definition={},
            controller_code="",
            permissions=[],
            indexes=[]
        )
        with self.assertRaises(DocTypeBuildValidationError):
            self.builder.build(bad_target_name)

        # 3. Target with empty module
        bad_target_module = GeneratedDocType(
            name="Student",
            module=" ",
            json_definition={},
            controller_code="",
            permissions=[],
            indexes=[]
        )
        with self.assertRaises(DocTypeBuildValidationError):
            self.builder.build(bad_target_module)

        # 4. Target with missing JSON definition (not a dict)
        bad_target_json = GeneratedDocType(
            name="Student",
            module="School",
            json_definition=None,  # type: ignore
            controller_code="",
            permissions=[],
            indexes=[]
        )
        with self.assertRaises(DocTypeBuildValidationError):
            self.builder.build(bad_target_json)

    # ------------------------------------------------------------------
    # Path & File System Error Wrapping Checks
    # ------------------------------------------------------------------

    def test_invalid_output_root_wrapping(self) -> None:
        """Verify that filesystem write failures are wrapped in DocTypeBuildError."""
        # Set output root to a file path, so directory creation fails
        file_path = os.path.join(self.output_root, "blocked_dir")
        with open(file_path, "w") as f:
            f.write("I am blocking the directory path")

        bad_builder = DocTypeBuilder(file_path)
        with self.assertRaises(DocTypeBuildError) as ctx:
            bad_builder.build(self.valid_target)

        self.assertIn("Failed to build DocType files", str(ctx.exception))
        # Original OS/system exception chain should be preserved
        self.assertIsNotNone(ctx.exception.__cause__)


if __name__ == "__main__":
    unittest.main()
