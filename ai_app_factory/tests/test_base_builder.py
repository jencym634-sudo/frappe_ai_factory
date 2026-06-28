# -*- coding: utf-8 -*-
"""
Unit tests for BaseBuilder.
"""

import json
import os
import tempfile
import unittest
from typing import Any, List

from ai_app_factory.builders.base_builder import BaseBuilder
from ai_app_factory.builders.base_builder_exceptions import (
    BaseBuilderError,
    BuildConfigurationError,
    BuildExecutionError,
)


class MockBaseBuilderImpl(BaseBuilder):
    """A concrete implementation of BaseBuilder for testing abstract behaviors and helpers."""

    def supports(self, target: Any) -> bool:
        # Supports dict targets
        return isinstance(target, dict)

    def build(self, target: Any) -> Any:
        self._ensure_not_none(target)
        self._ensure_dict(target, "target")
        self._ensure_non_empty_string(target.get("name", ""), "name")
        if target.get("fail", False):
            raise BuildExecutionError("Simulated build failure")
        return f"Built: {target['name']}"


class TestBaseBuilder(unittest.TestCase):
    """Verifies BaseBuilder abstract behaviors, build_many, and protected helpers."""

    def setUp(self) -> None:
        self.builder = MockBaseBuilderImpl()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.dir_path = self.temp_dir.name

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Exception Hierarchy & Abstract Checks
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify BaseBuilder exceptions inherit correctly."""
        self.assertTrue(issubclass(BuildExecutionError, BaseBuilderError))
        self.assertTrue(issubclass(BuildConfigurationError, BaseBuilderError))
        self.assertTrue(issubclass(BaseBuilderError, Exception))

    def test_cannot_instantiate_abstract_class(self) -> None:
        """Verify BaseBuilder cannot be instantiated directly."""
        with self.assertRaises(TypeError):
            BaseBuilder()  # type: ignore

    def test_name_returns_classname(self) -> None:
        """Verify name() returns the class name."""
        self.assertEqual(self.builder.name(), "MockBaseBuilderImpl")

    # ------------------------------------------------------------------
    # build_many() tests
    # ------------------------------------------------------------------

    def test_build_many_success(self) -> None:
        """Verify build_many successfully processes all compatible targets."""
        targets = [{"name": "A"}, {"name": "B"}]
        result = self.builder.build_many(targets)

        self.assertTrue(result.success)
        self.assertEqual(len(result.successful_builds), 2)
        self.assertEqual(result.successful_builds[0], "Built: A")
        self.assertEqual(result.successful_builds[1], "Built: B")
        self.assertEqual(result.failed_builds, [])
        self.assertEqual(result.errors, {})
        self.assertGreaterEqual(result.execution_time_seconds, 0)
        self.assertEqual(result.metadata["builder_name"], "MockBaseBuilderImpl")
        self.assertEqual(result.metadata["total_targets"], 2)

    def test_build_many_partial_failures(self) -> None:
        """Verify build_many continues on failure, recording successes and errors."""
        targets = [
            {"name": "SuccessTarget"},
            {"name": "FailureTarget", "fail": True},
            "unsupported_string_target"
        ]
        result = self.builder.build_many(targets)

        self.assertFalse(result.success)
        self.assertEqual(len(result.successful_builds), 1)
        self.assertEqual(result.successful_builds[0], "Built: SuccessTarget")
        self.assertEqual(len(result.failed_builds), 2)
        
        # Check mapping of errors
        self.assertIn("FailureTarget", result.errors)
        self.assertEqual(result.errors["FailureTarget"], "Simulated build failure")
        self.assertIn("str", result.errors)
        self.assertIn("does not support target of type str", result.errors["str"])

    # ------------------------------------------------------------------
    # Protected validation helpers tests
    # ------------------------------------------------------------------

    def test_ensure_not_none(self) -> None:
        """Verify _ensure_not_none assertions."""
        self.builder._ensure_not_none("not none")
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_not_none(None)

    def test_ensure_dict(self) -> None:
        """Verify _ensure_dict assertions."""
        self.builder._ensure_dict({}, "test")
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_dict([], "test")

    def test_ensure_list(self) -> None:
        """Verify _ensure_list assertions."""
        self.builder._ensure_list([], "test")
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_list({}, "test")

    def test_ensure_string(self) -> None:
        """Verify _ensure_string assertions."""
        self.builder._ensure_string("ok", "test")
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_string(123, "test")

    def test_ensure_non_empty_string(self) -> None:
        """Verify _ensure_non_empty_string assertions."""
        self.builder._ensure_non_empty_string("valid", "test")
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_non_empty_string("", "test")
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_non_empty_string("   ", "test")

    # ------------------------------------------------------------------
    # Filesystem Helpers tests
    # ------------------------------------------------------------------

    def test_ensure_directory(self) -> None:
        """Verify directory check passes on valid dir, fails on file/missing."""
        self.builder._ensure_directory(self.dir_path)

        # Missing path
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_directory(os.path.join(self.dir_path, "missing_dir"))

        # Empty path
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_directory("")

        # File path instead of dir
        file_path = os.path.join(self.dir_path, "test_file.txt")
        with open(file_path, "w") as f:
            f.write("test")
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_directory(file_path)

    def test_ensure_file_path(self) -> None:
        """Verify parent directory exists for file path, raising otherwise."""
        file_path = os.path.join(self.dir_path, "new_file.txt")
        self.builder._ensure_file_path(file_path)

        # Empty path
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_file_path("")

        # Missing parent dir
        bad_path = os.path.join(self.dir_path, "missing_parent", "new_file.txt")
        with self.assertRaises(BuildExecutionError):
            self.builder._ensure_file_path(bad_path)

    def test_write_json_contents_encoding_and_overwrite(self) -> None:
        """Verify json writing correctness, utf-8 encoding, and overwrite policies."""
        path = os.path.join(self.dir_path, "test.json")
        data = {"school": "🏫 School", "grade": 10}

        # Write new JSON
        self.builder._write_json(path, data)
        self.assertTrue(os.path.exists(path))

        # Check content and encoding
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        self.assertEqual(loaded, data)

        # Try write with overwrite=False (should not update)
        newdata = {"school": "Different School", "grade": 11}
        self.builder._write_json(path, newdata, overwrite=False)
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        self.assertEqual(loaded, data)  # still has old data

        # Try write with overwrite=True (should update)
        self.builder._write_json(path, newdata, overwrite=True)
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        self.assertEqual(loaded, newdata)  # updated

    def test_write_text_contents_encoding_and_overwrite(self) -> None:
        """Verify text writing correctness, utf-8 encoding, and overwrite policies."""
        path = os.path.join(self.dir_path, "test.txt")
        content = "Hello 🌍 World"

        # Write new Text
        self.builder._write_text(path, content)
        self.assertTrue(os.path.exists(path))

        # Check content and encoding
        with open(path, "r", encoding="utf-8") as f:
            loaded = f.read()
        self.assertEqual(loaded, content)

        # Try write with overwrite=False (should not update)
        newcontent = "Different Text"
        self.builder._write_text(path, newcontent, overwrite=False)
        with open(path, "r", encoding="utf-8") as f:
            loaded = f.read()
        self.assertEqual(loaded, content)  # still has old text

        # Try write with overwrite=True (should update)
        self.builder._write_text(path, newcontent, overwrite=True)
        with open(path, "r", encoding="utf-8") as f:
            loaded = f.read()
        self.assertEqual(loaded, newcontent)  # updated

    def test_create_directory(self) -> None:
        """Verify directory creation creates folders recursively, handling pre-existence."""
        path = os.path.join(self.dir_path, "parent", "child")
        self.builder._create_directory(path)
        self.assertTrue(os.path.isdir(path))

        # Re-creating pre-existing directory should not raise errors
        self.builder._create_directory(path)
        self.assertTrue(os.path.isdir(path))

        # Empty path raises error
        with self.assertRaises(BuildExecutionError):
            self.builder._create_directory("")


if __name__ == "__main__":
    unittest.main()
