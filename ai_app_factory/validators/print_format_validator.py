# -*- coding: utf-8 -*-
"""
PrintFormatValidator module.
Validates GeneratedPrintFormat objects.
"""

from typing import Any, List

from ai_app_factory.generators.print_format_generator_models import GeneratedPrintFormat
from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import ValidationExecutionError


class PrintFormatValidator(BaseValidator):
    """
    Validates GeneratedPrintFormat instances against structural requirements.
    """

    def supports(self, target: Any) -> bool:
        """Checks if the target is a GeneratedPrintFormat."""
        return isinstance(target, GeneratedPrintFormat)

    def validate(self, target: Any) -> List[str]:
        """
        Validates GeneratedPrintFormat properties.
        """
        if not self.supports(target):
            return [f"Target is not supported by {self.name()}."]

        errors: List[str] = []

        # Verify name exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.name, "name")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify doctype exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.doctype, "doctype")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify json_definition exists and is a dict
        try:
            self._ensure_dict(target.json_definition, "json_definition")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify html is string
        try:
            self._ensure_string(target.html, "html")
        except ValidationExecutionError as e:
            errors.append(str(e))

        return errors
