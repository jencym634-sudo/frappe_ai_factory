# -*- coding: utf-8 -*-
"""
BaseValidator abstract module.
Defines the validation contract and reusable validation helper methods.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Set

from ai_app_factory.validators.base_validator_exceptions import ValidationExecutionError


class BaseValidator(ABC):
    """
    Abstract base class for all validator components in the AI App Factory.
    Provides shared helper utilities for structural/type verification.
    """

    def name(self) -> str:
        """
        Returns the validator name. By default returns class name.
        """
        return self.__class__.__name__

    @abstractmethod
    def supports(self, target: Any) -> bool:
        """
        Checks if the validator supports validating the given target.

        Args:
            target (Any): The validation target.

        Returns:
            bool: True if supported, False otherwise.
        """
        pass

    @abstractmethod
    def validate(self, target: Any) -> List[str]:
        """
        Validates the target object, returning a list of validation errors.

        Args:
            target (Any): The validation target.

        Returns:
            List[str]: A list of error strings. Empty list indicates success.
        """
        pass

    def validate_or_raise(self, target: Any) -> None:
        """
        Executes validation, raising ValidationExecutionError if any errors exist.

        Args:
            target (Any): The validation target.

        Raises:
            ValidationExecutionError: If validation errors are returned.
        """
        errors = self.validate(target)
        if errors:
            combined_message = "\n".join(f"- {err}" for err in errors)
            raise ValidationExecutionError(
                f"Validation failed for '{self.name()}':\n{combined_message}"
            )

    # ------------------------------------------------------------------
    # Protected structural validation helpers
    # ------------------------------------------------------------------

    def _ensure_not_none(self, target: Any) -> None:
        """Raises ValidationExecutionError if the target is None."""
        if target is None:
            raise ValidationExecutionError("Target must not be None.")

    def _ensure_dict(self, value: Any, field_name: str) -> None:
        """Raises ValidationExecutionError if value is not a dictionary."""
        if not isinstance(value, dict):
            raise ValidationExecutionError(
                f"Field '{field_name}' must be a dictionary, got {type(value).__name__}."
            )

    def _ensure_list(self, value: Any, field_name: str) -> None:
        """Raises ValidationExecutionError if value is not a list."""
        if not isinstance(value, list):
            raise ValidationExecutionError(
                f"Field '{field_name}' must be a list, got {type(value).__name__}."
            )

    def _ensure_string(self, value: Any, field_name: str) -> None:
        """Raises ValidationExecutionError if value is not a string."""
        if not isinstance(value, str):
            raise ValidationExecutionError(
                f"Field '{field_name}' must be a string, got {type(value).__name__}."
            )

    def _ensure_non_empty_string(self, value: Any, field_name: str) -> None:
        """Raises ValidationExecutionError if value is not a non-empty string."""
        self._ensure_string(value, field_name)
        if not value.strip():
            raise ValidationExecutionError(
                f"Field '{field_name}' must be a non-empty string."
            )

    def _ensure_list_of_dicts(self, value: Any, field_name: str) -> None:
        """Raises ValidationExecutionError if value is not a list of dictionaries."""
        self._ensure_list(value, field_name)
        for i, item in enumerate(value):
            if not isinstance(item, dict):
                raise ValidationExecutionError(
                    f"Item at index {i} in field '{field_name}' must be a dictionary, "
                    f"got {type(item).__name__}."
                )

    def _ensure_required_fields(
        self, data: Dict[str, Any], required_fields: Set[str]
    ) -> None:
        """Raises ValidationExecutionError if any required field is missing in data."""
        self._ensure_dict(data, "data")
        missing = required_fields - set(data.keys())
        if missing:
            raise ValidationExecutionError(
                f"Missing required fields: {sorted(list(missing))}."
            )
