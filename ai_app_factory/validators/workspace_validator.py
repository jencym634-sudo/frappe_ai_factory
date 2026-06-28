# -*- coding: utf-8 -*-
"""
WorkspaceValidator module.
Validates GeneratedWorkspace objects.
"""

from typing import Any, List

from ai_app_factory.generators.workspace_generator_models import GeneratedWorkspace
from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import ValidationExecutionError


class WorkspaceValidator(BaseValidator):
    """
    Validates GeneratedWorkspace instances against structural requirements.
    """

    def supports(self, target: Any) -> bool:
        """Checks if the target is a GeneratedWorkspace."""
        return isinstance(target, GeneratedWorkspace)

    def validate(self, target: Any) -> List[str]:
        """
        Validates GeneratedWorkspace properties.
        """
        if not self.supports(target):
            return [f"Target is not supported by {self.name()}."]

        errors: List[str] = []

        # Verify name exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.name, "name")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify label exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.label, "label")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify json_definition exists and is a dict
        try:
            self._ensure_dict(target.json_definition, "json_definition")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify charts is List[Dict]
        try:
            self._ensure_list_of_dicts(target.charts, "charts")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify shortcuts is List[Dict]
        try:
            self._ensure_list_of_dicts(target.shortcuts, "shortcuts")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify links is List[Dict]
        try:
            self._ensure_list_of_dicts(target.links, "links")
        except ValidationExecutionError as e:
            errors.append(str(e))

        return errors
