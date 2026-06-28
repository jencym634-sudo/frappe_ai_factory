# -*- coding: utf-8 -*-
"""
DashboardValidator module.
Validates GeneratedDashboard objects.
"""

from typing import Any, List

from ai_app_factory.generators.dashboard_generator_models import GeneratedDashboard
from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import ValidationExecutionError


class DashboardValidator(BaseValidator):
    """
    Validates GeneratedDashboard instances against structural requirements.
    """

    def supports(self, target: Any) -> bool:
        """Checks if the target is a GeneratedDashboard."""
        return isinstance(target, GeneratedDashboard)

    def validate(self, target: Any) -> List[str]:
        """
        Validates GeneratedDashboard properties.
        """
        if not self.supports(target):
            return [f"Target is not supported by {self.name()}."]

        errors: List[str] = []

        # Verify name exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.name, "name")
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

        # Verify charts is List[Dict]
        try:
            self._ensure_list_of_dicts(target.charts, "charts")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify cards is List[Dict]
        try:
            self._ensure_list_of_dicts(target.cards, "cards")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify number_cards is List[Dict]
        try:
            self._ensure_list_of_dicts(target.number_cards, "number_cards")
        except ValidationExecutionError as e:
            errors.append(str(e))

        return errors
