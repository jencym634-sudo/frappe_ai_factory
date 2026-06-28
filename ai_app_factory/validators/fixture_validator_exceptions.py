# -*- coding: utf-8 -*-
"""
Exceptions for FixtureValidator.
"""

from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError


class FixtureValidatorError(BaseValidatorError):
    """Base exception for FixtureValidator errors."""
    pass


class FixtureValidationError(FixtureValidatorError):
    """Raised when Fixture structural validation fails."""
    pass
