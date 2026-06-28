# -*- coding: utf-8 -*-
"""
Unit tests for BaseValidator.
"""

import unittest
from typing import Any, List

from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import (
    BaseValidatorError,
    ValidationConfigurationError,
    ValidationExecutionError,
)


class ConcreteMockValidator(BaseValidator):
    """A concrete implementation of BaseValidator for testing."""

    def __init__(self, errors: List[str] = None) -> None:
        self.errors = errors or []

    def supports(self, target: Any) -> bool:
        return isinstance(target, dict)

    def validate(self, target: Any) -> List[str]:
        return self.errors


class TestBaseValidator(unittest.TestCase):
    """Validates BaseValidator abstract properties, public methods, and protected helpers."""

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify custom exceptions inherit from BaseValidatorError."""
        self.assertTrue(issubclass(ValidationExecutionError, BaseValidatorError))
        self.assertTrue(issubclass(ValidationConfigurationError, BaseValidatorError))
        self.assertTrue(issubclass(BaseValidatorError, Exception))

    # ------------------------------------------------------------------
    # Abstract Behavior
    # ------------------------------------------------------------------

    def test_cannot_instantiate_abstract_class(self) -> None:
        """Verify that abstract class BaseValidator cannot be directly instantiated."""
        with self.assertRaises(TypeError):
            BaseValidator()  # type: ignore

    def test_instantiate_concrete_subclass(self) -> None:
        """Verify that a concrete subclass can be successfully instantiated."""
        validator = ConcreteMockValidator()
        self.assertIsInstance(validator, BaseValidator)
        self.assertEqual(validator.name(), "ConcreteMockValidator")

    # ------------------------------------------------------------------
    # validate_or_raise()
    # ------------------------------------------------------------------

    def test_validate_or_raise_success(self) -> None:
        """Verify validate_or_raise() returns normally when there are no errors."""
        validator = ConcreteMockValidator(errors=[])
        # Should not raise any error
        validator.validate_or_raise({"key": "val"})

    def test_validate_or_raise_failure(self) -> None:
        """Verify validate_or_raise() raises ValidationExecutionError with combined messages."""
        validator = ConcreteMockValidator(errors=["Error 1", "Error 2"])
        with self.assertRaises(ValidationExecutionError) as ctx:
            validator.validate_or_raise({"key": "val"})
        
        message = str(ctx.exception)
        self.assertIn("Validation failed for 'ConcreteMockValidator'", message)
        self.assertIn("- Error 1", message)
        self.assertIn("- Error 2", message)

    # ------------------------------------------------------------------
    # name()
    # ------------------------------------------------------------------

    def test_name_defaults_to_class_name(self) -> None:
        """Verify name() returns class name by default."""
        validator = ConcreteMockValidator()
        self.assertEqual(validator.name(), "ConcreteMockValidator")

    # ------------------------------------------------------------------
    # Helper Methods
    # ------------------------------------------------------------------

    def test_ensure_not_none(self) -> None:
        """Verify _ensure_not_none helper behaviour."""
        validator = ConcreteMockValidator()
        validator._ensure_not_none("not_none")
        validator._ensure_not_none(123)
        validator._ensure_not_none({})

        with self.assertRaises(ValidationExecutionError) as ctx:
            validator._ensure_not_none(None)
        self.assertIn("must not be None", str(ctx.exception))

    def test_ensure_dict(self) -> None:
        """Verify _ensure_dict helper behaviour."""
        validator = ConcreteMockValidator()
        validator._ensure_dict({}, "test_dict")
        validator._ensure_dict({"key": "value"}, "test_dict")

        with self.assertRaises(ValidationExecutionError) as ctx:
            validator._ensure_dict("not_a_dict", "test_dict")
        self.assertIn("must be a dictionary", str(ctx.exception))

    def test_ensure_list(self) -> None:
        """Verify _ensure_list helper behaviour."""
        validator = ConcreteMockValidator()
        validator._ensure_list([], "test_list")
        validator._ensure_list([1, 2, 3], "test_list")

        with self.assertRaises(ValidationExecutionError) as ctx:
            validator._ensure_list("not_a_list", "test_list")
        self.assertIn("must be a list", str(ctx.exception))

    def test_ensure_string(self) -> None:
        """Verify _ensure_string helper behaviour."""
        validator = ConcreteMockValidator()
        validator._ensure_string("a string", "test_string")
        validator._ensure_string("", "test_string")

        with self.assertRaises(ValidationExecutionError) as ctx:
            validator._ensure_string(123, "test_string")
        self.assertIn("must be a string", str(ctx.exception))

    def test_ensure_non_empty_string(self) -> None:
        """Verify _ensure_non_empty_string helper behaviour."""
        validator = ConcreteMockValidator()
        validator._ensure_non_empty_string("hello", "test_field")

        # Empty string
        with self.assertRaises(ValidationExecutionError) as ctx:
            validator._ensure_non_empty_string("", "test_field")
        self.assertIn("must be a non-empty string", str(ctx.exception))

        # Whitespace only
        with self.assertRaises(ValidationExecutionError) as ctx:
            validator._ensure_non_empty_string("   ", "test_field")
        self.assertIn("must be a non-empty string", str(ctx.exception))

        # Non-string type
        with self.assertRaises(ValidationExecutionError):
            validator._ensure_non_empty_string(None, "test_field")

    def test_ensure_list_of_dicts(self) -> None:
        """Verify _ensure_list_of_dicts helper behaviour."""
        validator = ConcreteMockValidator()
        validator._ensure_list_of_dicts([], "test_field")
        validator._ensure_list_of_dicts([{}, {"key": "val"}], "test_field")

        # Non-list input
        with self.assertRaises(ValidationExecutionError):
            validator._ensure_list_of_dicts("not_a_list", "test_field")

        # List containing non-dict
        with self.assertRaises(ValidationExecutionError) as ctx:
            validator._ensure_list_of_dicts([{"key": "val"}, "not_a_dict"], "test_field")
        self.assertIn("Item at index 1 in field 'test_field' must be a dictionary", str(ctx.exception))

    def test_ensure_required_fields(self) -> None:
        """Verify _ensure_required_fields helper behaviour."""
        validator = ConcreteMockValidator()
        data = {"field_a": 1, "field_b": "hello"}
        
        # All present
        validator._ensure_required_fields(data, {"field_a", "field_b"})
        
        # Subset present
        validator._ensure_required_fields(data, {"field_a"})

        # Missing fields
        with self.assertRaises(ValidationExecutionError) as ctx:
            validator._ensure_required_fields(data, {"field_a", "field_c", "field_d"})
        self.assertIn("Missing required fields: ['field_c', 'field_d']", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
