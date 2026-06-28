# -*- coding: utf-8 -*-
"""
Unit tests for DocTypeValidator.
"""

import unittest
from typing import Any

from ai_app_factory.generators.doctype_generator_models import GeneratedDocType
from ai_app_factory.validators.base_validator_exceptions import (
    BaseValidatorError,
    ValidationExecutionError,
)
from ai_app_factory.validators.doctype_validator import DocTypeValidator
from ai_app_factory.validators.doctype_validator_exceptions import (
    DocTypeValidationError,
    DocTypeValidatorError,
)


class TestDocTypeValidator(unittest.TestCase):
    """Verifies DocTypeValidator features, support, and exception wrapping."""

    def test_exception_hierarchy(self) -> None:
        """Verify DocTypeValidator custom exceptions inherit correctly."""
        self.assertTrue(issubclass(DocTypeValidationError, DocTypeValidatorError))
        self.assertTrue(issubclass(DocTypeValidatorError, BaseValidatorError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedDocType instances."""
        validator = DocTypeValidator()
        self.assertTrue(validator.supports(GeneratedDocType(
            name="Test", module="test", json_definition={"fields": []}, controller_code=""
        )))
        self.assertFalse(validator.supports(None))
        self.assertFalse(validator.supports("not_a_doctype"))

    def test_unsupported_target_returns_error(self) -> None:
        """Verify validating unsupported target returns error list."""
        validator = DocTypeValidator()
        errors = validator.validate("unsupported")
        self.assertEqual(len(errors), 1)
        self.assertIn("Target is not supported", errors[0])

    def test_successful_validation(self) -> None:
        """Verify a structurally correct GeneratedDocType passes validation."""
        validator = DocTypeValidator()
        target = GeneratedDocType(
            name="StudentAdmission",
            module="school_management",
            json_definition={
                "name": "StudentAdmission",
                "module": "School Management",
                "fields": [
                    {"fieldname": "first_name", "fieldtype": "Data", "label": "First Name"}
                ]
            },
            controller_code="class StudentAdmission: pass",
            permissions=[{"role": "System Manager", "read": 1}],
            indexes=[{"fields": ["first_name"]}]
        )
        errors = validator.validate(target)
        self.assertEqual(errors, [])

    def test_missing_and_invalid_fields(self) -> None:
        """Verify validation fails with appropriate messages on missing or bad type fields."""
        validator = DocTypeValidator()
        
        # Missing name, module
        # json_definition is missing fields key
        # permissions is not List[Dict]
        target = GeneratedDocType(
            name="",
            module="  ",
            json_definition={},
            controller_code="",
            permissions="not_a_list",  # type: ignore
            indexes="not_a_list"  # type: ignore
        )

        errors = validator.validate(target)
        self.assertTrue(len(errors) >= 5, f"Expected multiple errors, got: {errors}")
        
        errs_str = " ".join(errors)
        self.assertIn("Field 'name' must be a non-empty string", errs_str)
        self.assertIn("Field 'module' must be a non-empty string", errs_str)
        self.assertIn("Missing required fields: ['fields']", errs_str)
        self.assertIn("Field 'permissions' must be a list", errs_str)
        self.assertIn("Field 'indexes' must be a list", errs_str)


if __name__ == "__main__":
    unittest.main()
