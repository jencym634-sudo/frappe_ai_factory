# -*- coding: utf-8 -*-
"""
Unit tests for PrintFormatValidator.
"""

import unittest
from typing import Any

from ai_app_factory.generators.print_format_generator_models import GeneratedPrintFormat
from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError
from ai_app_factory.validators.print_format_validator import PrintFormatValidator
from ai_app_factory.validators.print_format_validator_exceptions import (
    PrintFormatValidationError,
    PrintFormatValidatorError,
)


class TestPrintFormatValidator(unittest.TestCase):
    """Verifies PrintFormatValidator features, support, and exceptions."""

    def test_exception_hierarchy(self) -> None:
        """Verify PrintFormatValidator exceptions inherit correctly."""
        self.assertTrue(issubclass(PrintFormatValidationError, PrintFormatValidatorError))
        self.assertTrue(issubclass(PrintFormatValidatorError, BaseValidatorError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedPrintFormat instances."""
        validator = PrintFormatValidator()
        self.assertTrue(validator.supports(GeneratedPrintFormat(
            name="Test", doctype="test", json_definition={}
        )))
        self.assertFalse(validator.supports(None))

    def test_unsupported_target_returns_error(self) -> None:
        """Verify validating unsupported target returns error list."""
        validator = PrintFormatValidator()
        errors = validator.validate("unsupported")
        self.assertEqual(len(errors), 1)
        self.assertIn("Target is not supported", errors[0])

    def test_successful_validation(self) -> None:
        """Verify structurally correct GeneratedPrintFormat passes validation."""
        validator = PrintFormatValidator()
        target = GeneratedPrintFormat(
            name="AdmissionReceipt",
            doctype="StudentAdmission",
            json_definition={"name": "AdmissionReceipt"},
            html="<h1>Receipt</h1>"
        )
        errors = validator.validate(target)
        self.assertEqual(errors, [])

    def test_missing_and_invalid_fields(self) -> None:
        """Verify validation errors are captured correctly."""
        validator = PrintFormatValidator()
        target = GeneratedPrintFormat(
            name="",
            doctype="  ",
            json_definition="not_a_dict",  # type: ignore
            html=123  # type: ignore
        )

        errors = validator.validate(target)
        self.assertTrue(len(errors) >= 4, f"Expected multiple errors, got: {errors}")
        
        errs_str = " ".join(errors)
        self.assertIn("Field 'name' must be a non-empty string", errs_str)
        self.assertIn("Field 'doctype' must be a non-empty string", errs_str)
        self.assertIn("Field 'json_definition' must be a dictionary", errs_str)
        self.assertIn("Field 'html' must be a string", errs_str)


if __name__ == "__main__":
    unittest.main()
