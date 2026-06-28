# -*- coding: utf-8 -*-
"""
ReportValidator module.
Validates GeneratedReport objects.
"""

from typing import Any, List

from ai_app_factory.generators.report_generator_models import GeneratedReport
from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import ValidationExecutionError


class ReportValidator(BaseValidator):
    """
    Validates GeneratedReport instances against structural requirements.
    """

    def supports(self, target: Any) -> bool:
        """Checks if the target is a GeneratedReport."""
        return isinstance(target, GeneratedReport)

    def validate(self, target: Any) -> List[str]:
        """
        Validates GeneratedReport properties.
        """
        if not self.supports(target):
            return [f"Target is not supported by {self.name()}."]

        errors: List[str] = []

        # Verify name exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.name, "name")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify report_type exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.report_type, "report_type")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify json_definition exists and is a dict
        try:
            self._ensure_dict(target.json_definition, "json_definition")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify columns is List[Dict]
        try:
            self._ensure_list_of_dicts(target.columns, "columns")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify filters is List[Dict]
        try:
            self._ensure_list_of_dicts(target.filters, "filters")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify query is string
        try:
            self._ensure_string(target.query, "query")
        except ValidationExecutionError as e:
            errors.append(str(e))

        return errors
