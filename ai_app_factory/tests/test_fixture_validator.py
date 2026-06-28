# -*- coding: utf-8 -*-
"""
Unit tests for FixtureValidator.
"""

import unittest
from typing import Any

from ai_app_factory.generators.fixture_generator_models import GeneratedFixture
from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError
from ai_app_factory.validators.fixture_validator import FixtureValidator
from ai_app_factory.validators.fixture_validator_exceptions import (
    FixtureValidationError,
    FixtureValidatorError,
)


class TestFixtureValidator(unittest.TestCase):
    """Verifies FixtureValidator features, support, and exceptions."""

    def test_exception_hierarchy(self) -> None:
        """Verify FixtureValidator exceptions inherit correctly."""
        self.assertTrue(issubclass(FixtureValidationError, FixtureValidatorError))
        self.assertTrue(issubclass(FixtureValidatorError, BaseValidatorError))

    def test_supports(self) -> None:
        """Verify supports returns True only for GeneratedFixture instances."""
        validator = FixtureValidator()
        self.assertTrue(validator.supports(GeneratedFixture(
            fixture_type="test", name="Test", json_definition={}
        )))
        self.assertFalse(validator.supports(None))

    def test_unsupported_target_returns_error(self) -> None:
        """Verify validating unsupported target returns error list."""
        validator = FixtureValidator()
        errors = validator.validate("unsupported")
        self.assertEqual(len(errors), 1)
        self.assertIn("Target is not supported", errors[0])

    def test_successful_validation(self) -> None:
        """Verify structurally correct GeneratedFixture passes validation."""
        validator = FixtureValidator()
        target = GeneratedFixture(
            fixture_type="Custom Field",
            name="CustomFieldFixture",
            json_definition={"name": "CustomFieldFixture"},
            records=[{"fieldname": "custom_field"}]
        )
        errors = validator.validate(target)
        self.assertEqual(errors, [])

    def test_missing_and_invalid_fields(self) -> None:
        """Verify validation errors are captured correctly."""
        validator = FixtureValidator()
        target = GeneratedFixture(
            fixture_type="",
            name="  ",
            json_definition="not_a_dict",  # type: ignore
            records="not_a_list"  # type: ignore
        )

        errors = validator.validate(target)
        self.assertTrue(len(errors) >= 4, f"Expected multiple errors, got: {errors}")
        
        errs_str = " ".join(errors)
        self.assertIn("Field 'fixture_type' must be a non-empty string", errs_str)
        self.assertIn("Field 'name' must be a non-empty string", errs_str)
        self.assertIn("Field 'json_definition' must be a dictionary", errs_str)
        self.assertIn("Field 'records' must be a list", errs_str)


if __name__ == "__main__":
    unittest.main()
