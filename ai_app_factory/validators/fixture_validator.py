# -*- coding: utf-8 -*-
"""
FixtureValidator module.
Validates GeneratedFixture objects.
"""

from typing import Any, List

from ai_app_factory.generators.fixture_generator_models import GeneratedFixture
from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import ValidationExecutionError


class FixtureValidator(BaseValidator):
    """
    Validates GeneratedFixture instances against structural requirements.
    """

    def supports(self, target: Any) -> bool:
        """Checks if the target is a GeneratedFixture."""
        return isinstance(target, GeneratedFixture)

    def validate(self, target: Any) -> List[str]:
        """
        Validates GeneratedFixture properties.
        """
        if not self.supports(target):
            return [f"Target is not supported by {self.name()}."]

        errors: List[str] = []

        # Verify fixture_type exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.fixture_type, "fixture_type")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify name exists and is a non-empty string
        try:
            self._ensure_non_empty_string(target.name, "name")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify json_definition exists and is a dict
        try:
            self._ensure_dict(target.json_definition, "json_definition")
        except ValidationExecutionError as e:
            errors.append(str(e))

        # Verify records is List[Dict]
        try:
            self._ensure_list_of_dicts(target.records, "records")
        except ValidationExecutionError as e:
            errors.append(str(e))

        return errors
