# -*- coding: utf-8 -*-
"""
Unit tests for ReportValidator.
"""

import unittest
from typing import Any

from ai_app_factory.generators.report_generator_models import GeneratedReport
from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError
from ai_app_factory.validators.report_validator import ReportValidator
from ai_app_factory.validators.report_validator_exceptions import (
    ReportValidationError,
    ReportValidatorError,
)


class TestReportValidator(unittest.TestCase):
    """Verifies ReportValidator features, support, and exceptions."""

    def test_exception_hierarchy(self) -> None:
        """Verify ReportValidator exceptions inherit correctly."""
        self.assertTrue(issubclass(ReportValidationError, ReportValidatorError))
        self.assertTrue(issubclass(ReportValidatorError, BaseValidatorError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedReport instances."""
        validator = ReportValidator()
        self.assertTrue(validator.supports(GeneratedReport(
            name="Test", report_type="test", json_definition={}
        )))
        self.assertFalse(validator.supports(None))

    def test_unsupported_target_returns_error(self) -> None:
        """Verify validating unsupported target returns error list."""
        validator = ReportValidator()
        errors = validator.validate("unsupported")
        self.assertEqual(len(errors), 1)
        self.assertIn("Target is not supported", errors[0])

    def test_successful_validation(self) -> None:
        """Verify structurally correct GeneratedReport passes validation."""
        validator = ReportValidator()
        target = GeneratedReport(
            name="AdmissionReport",
            report_type="Script Report",
            json_definition={"name": "AdmissionReport"},
            columns=[{"label": "Student Name"}],
            filters=[{"fieldname": "academic_year"}],
            query="SELECT * FROM tabStudent"
        )
        errors = validator.validate(target)
        self.assertEqual(errors, [])

    def test_missing_and_invalid_fields(self) -> None:
        """Verify validation errors are captured correctly."""
        validator = ReportValidator()
        target = GeneratedReport(
            name="",
            report_type="  ",
            json_definition="not_a_dict",  # type: ignore
            columns="not_a_list",  # type: ignore
            filters=[123],  # type: ignore
            query=None  # type: ignore
        )

        errors = validator.validate(target)
        self.assertTrue(len(errors) >= 5, f"Expected multiple errors, got: {errors}")
        
        errs_str = " ".join(errors)
        self.assertIn("Field 'name' must be a non-empty string", errs_str)
        self.assertIn("Field 'report_type' must be a non-empty string", errs_str)
        self.assertIn("Field 'json_definition' must be a dictionary", errs_str)
        self.assertIn("Field 'columns' must be a list", errs_str)
        self.assertIn("Item at index 0 in field 'filters' must be a dictionary", errs_str)
        self.assertIn("Field 'query' must be a string", errs_str)


if __name__ == "__main__":
    unittest.main()
