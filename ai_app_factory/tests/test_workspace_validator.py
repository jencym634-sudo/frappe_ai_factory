# -*- coding: utf-8 -*-
"""
Unit tests for WorkspaceValidator.
"""

import unittest
from typing import Any

from ai_app_factory.generators.workspace_generator_models import GeneratedWorkspace
from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError
from ai_app_factory.validators.workspace_validator import WorkspaceValidator
from ai_app_factory.validators.workspace_validator_exceptions import (
    WorkspaceValidationError,
    WorkspaceValidatorError,
)


class TestWorkspaceValidator(unittest.TestCase):
    """Verifies WorkspaceValidator features, support, and exception wrapping."""

    def test_exception_hierarchy(self) -> None:
        """Verify WorkspaceValidator exceptions inherit correctly."""
        self.assertTrue(issubclass(WorkspaceValidationError, WorkspaceValidatorError))
        self.assertTrue(issubclass(WorkspaceValidatorError, BaseValidatorError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedWorkspace instances."""
        validator = WorkspaceValidator()
        self.assertTrue(validator.supports(GeneratedWorkspace(
            name="Test", label="test", json_definition={}
        )))
        self.assertFalse(validator.supports(None))

    def test_unsupported_target_returns_error(self) -> None:
        """Verify validating unsupported target returns error list."""
        validator = WorkspaceValidator()
        errors = validator.validate("unsupported")
        self.assertEqual(len(errors), 1)
        self.assertIn("Target is not supported", errors[0])

    def test_successful_validation(self) -> None:
        """Verify structurally correct GeneratedWorkspace passes validation."""
        validator = WorkspaceValidator()
        target = GeneratedWorkspace(
            name="AcademicPortal",
            label="Academic Portal",
            json_definition={"name": "AcademicPortal"},
            charts=[{"chart_name": "Student Count"}],
            shortcuts=[{"label": "Admission List"}],
            links=[{"label": "Settings"}]
        )
        errors = validator.validate(target)
        self.assertEqual(errors, [])

    def test_missing_and_invalid_fields(self) -> None:
        """Verify validation errors are captured correctly."""
        validator = WorkspaceValidator()
        target = GeneratedWorkspace(
            name="",
            label="  ",
            json_definition="not_a_dict",  # type: ignore
            charts="not_a_list",  # type: ignore
            shortcuts=[123],  # type: ignore
            links="not_a_list"  # type: ignore
        )

        errors = validator.validate(target)
        self.assertTrue(len(errors) >= 5, f"Expected multiple errors, got: {errors}")
        
        errs_str = " ".join(errors)
        self.assertIn("Field 'name' must be a non-empty string", errs_str)
        self.assertIn("Field 'label' must be a non-empty string", errs_str)
        self.assertIn("Field 'json_definition' must be a dictionary", errs_str)
        self.assertIn("Field 'charts' must be a list", errs_str)
        self.assertIn("Item at index 0 in field 'shortcuts' must be a dictionary", errs_str)


if __name__ == "__main__":
    unittest.main()
