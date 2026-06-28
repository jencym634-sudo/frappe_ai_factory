# -*- coding: utf-8 -*-
"""
DocTypeValidator module.
Validates GeneratedDocType objects.
"""

from typing import Any, List

from ai_app_factory.generators.doctype_generator_models import GeneratedDocType
from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import ValidationExecutionError


class DocTypeValidator(BaseValidator):
    """
    Validates GeneratedDocType instances against structural requirements.
    """

    def supports(self, target: Any) -> bool:
        """Checks if the target is a GeneratedDocType."""
        return isinstance(target, GeneratedDocType)

    def validate(self, target: Any) -> List[str]:
        """
        Validates GeneratedDocType properties.
        """
        if not self.supports(target):
            return [f"Target is not supported by {self.name()}."]

        errors: List[str] = []

        # Verify name exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.name, "name")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify module exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.module, "module")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify json_definition exists and is a dict
        try:
            self._ensure_dict(target.json_definition, "json_definition")
            if isinstance(target.json_definition, dict):
                # Verify fields exists in json_definition and is List[Dict]
                self._ensure_required_fields(target.json_definition, {"fields"})
                self._ensure_list_of_dicts(target.json_definition["fields"], "json_definition.fields")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify permissions is List[Dict]
        try:
            self._ensure_list_of_dicts(target.permissions, "permissions")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify indexes is List[Dict]
        try:
            self._ensure_list_of_dicts(target.indexes, "indexes")
        except ValidationExecutionError as e:
            errors.append(str(e))

        return errors
