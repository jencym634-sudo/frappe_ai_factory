# -*- coding: utf-8 -*-
"""
Unit tests for WebFormValidator.
"""

import unittest
from typing import Any

from ai_app_factory.generators.webform_generator_models import GeneratedWebForm
from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError
from ai_app_factory.validators.webform_validator import WebFormValidator
from ai_app_factory.validators.webform_validator_exceptions import (
    WebFormValidationError,
    WebFormValidatorError,
)


class TestWebFormValidator(unittest.TestCase):
    """Verifies WebFormValidator features, support, and exceptions."""

    def test_exception_hierarchy(self) -> None:
        """Verify WebFormValidator exceptions inherit correctly."""
        self.assertTrue(issubclass(WebFormValidationError, WebFormValidatorError))
        self.assertTrue(issubclass(WebFormValidatorError, BaseValidatorError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedWebForm instances."""
        validator = WebFormValidator()
        self.assertTrue(validator.supports(GeneratedWebForm(
            name="Test", doctype="test", json_definition={}
        )))
        self.assertFalse(validator.supports(None))

    def test_unsupported_target_returns_error(self) -> None:
        """Verify validating unsupported target returns error list."""
        validator = WebFormValidator()
        errors = validator.validate("unsupported")
        self.assertEqual(len(errors), 1)
        self.assertIn("Target is not supported", errors[0])

    def test_successful_validation(self) -> None:
        """Verify structurally correct GeneratedWebForm passes validation."""
        validator = WebFormValidator()
        target = GeneratedWebForm(
            name="AdmissionForm",
            doctype="StudentAdmission",
            json_definition={"name": "AdmissionForm"},
            title="Admission Form",
            fields=[{"fieldname": "first_name", "label": "First Name"}],
            success_message="Admission submitted successfully!"
        )
        errors = validator.validate(target)
        self.assertEqual(errors, [])

    def test_missing_and_invalid_fields(self) -> None:
        """Verify validation errors are captured correctly."""
        validator = WebFormValidator()
        target = GeneratedWebForm(
            name="",
            doctype="  ",
            json_definition="not_a_dict",  # type: ignore
            title="",
            fields="not_a_list",  # type: ignore
            success_message=123  # type: ignore
        )

        errors = validator.validate(target)
        self.assertTrue(len(errors) >= 5, f"Expected multiple errors, got: {errors}")
        
        errs_str = " ".join(errors)
        self.assertIn("Field 'name' must be a non-empty string", errs_str)
        self.assertIn("Field 'doctype' must be a non-empty string", errs_str)
        self.assertIn("Field 'title' must be a non-empty string", errs_str)
        self.assertIn("Field 'json_definition' must be a dictionary", errs_str)
        self.assertIn("Field 'fields' must be a list", errs_str)
        self.assertIn("Field 'success_message' must be a string", errs_str)


if __name__ == "__main__":
    unittest.main()
