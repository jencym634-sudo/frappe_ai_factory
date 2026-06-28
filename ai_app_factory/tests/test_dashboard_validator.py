# -*- coding: utf-8 -*-
"""
Unit tests for DashboardValidator.
"""

import unittest
from typing import Any

from ai_app_factory.generators.dashboard_generator_models import GeneratedDashboard
from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError
from ai_app_factory.validators.dashboard_validator import DashboardValidator
from ai_app_factory.validators.dashboard_validator_exceptions import (
    DashboardValidationError,
    DashboardValidatorError,
)


class TestDashboardValidator(unittest.TestCase):
    """Verifies DashboardValidator features, support, and exceptions."""

    def test_exception_hierarchy(self) -> None:
        """Verify DashboardValidator exceptions inherit correctly."""
        self.assertTrue(issubclass(DashboardValidationError, DashboardValidatorError))
        self.assertTrue(issubclass(DashboardValidatorError, BaseValidatorError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedDashboard instances."""
        validator = DashboardValidator()
        self.assertTrue(validator.supports(GeneratedDashboard(
            name="Test", title="test", json_definition={}
        )))
        self.assertFalse(validator.supports(None))

    def test_unsupported_target_returns_error(self) -> None:
        """Verify validating unsupported target returns error list."""
        validator = DashboardValidator()
        errors = validator.validate("unsupported")
        self.assertEqual(len(errors), 1)
        self.assertIn("Target is not supported", errors[0])

    def test_successful_validation(self) -> None:
        """Verify structurally correct GeneratedDashboard passes validation."""
        validator = DashboardValidator()
        target = GeneratedDashboard(
            name="AcademicDashboard",
            title="Academic Dashboard",
            json_definition={"name": "AcademicDashboard"},
            charts=[{"chart_name": "Students Chart"}],
            cards=[{"card_name": "Active Students"}],
            number_cards=[{"card": "Total Registrations"}]
        )
        errors = validator.validate(target)
        self.assertEqual(errors, [])

    def test_missing_and_invalid_fields(self) -> None:
        """Verify validation errors are captured correctly."""
        validator = DashboardValidator()
        target = GeneratedDashboard(
            name="",
            title="  ",
            json_definition="not_a_dict",  # type: ignore
            charts="not_a_list",  # type: ignore
            cards=[123],  # type: ignore
            number_cards="not_a_list"  # type: ignore
        )

        errors = validator.validate(target)
        self.assertTrue(len(errors) >= 5, f"Expected multiple errors, got: {errors}")
        
        errs_str = " ".join(errors)
        self.assertIn("Field 'name' must be a non-empty string", errs_str)
        self.assertIn("Field 'title' must be a non-empty string", errs_str)
        self.assertIn("Field 'json_definition' must be a dictionary", errs_str)
        self.assertIn("Field 'charts' must be a list", errs_str)
        self.assertIn("Item at index 0 in field 'cards' must be a dictionary", errs_str)


if __name__ == "__main__":
    unittest.main()
