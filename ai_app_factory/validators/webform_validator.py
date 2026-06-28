# -*- coding: utf-8 -*-
"""
WebFormValidator module.
Validates GeneratedWebForm objects.
"""

from typing import Any, List

from ai_app_factory.generators.webform_generator_models import GeneratedWebForm
from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import ValidationExecutionError


class WebFormValidator(BaseValidator):
    """
    Validates GeneratedWebForm instances against structural requirements.
    """

    def supports(self, target: Any) -> bool:
        """Checks if the target is a GeneratedWebForm."""
        return isinstance(target, GeneratedWebForm)

    def validate(self, target: Any) -> List[str]:
        """
        Validates GeneratedWebForm properties.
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

        # Verify title exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.title, "title")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify json_definition exists and is a dict
        try:
            self._ensure_dict(target.json_definition, "json_definition")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify fields is List[Dict]
        try:
            self._ensure_list_of_dicts(target.fields, "fields")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify success_message is string
        try:
            self._ensure_string(target.success_message, "success_message")
        except ValidationExecutionError as e:
            errors.append(str(e))

        return errors
