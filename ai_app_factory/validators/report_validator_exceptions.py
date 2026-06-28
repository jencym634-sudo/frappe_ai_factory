# -*- coding: utf-8 -*-
"""
Exceptions for ReportValidator.
"""

from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError


class ReportValidatorError(BaseValidatorError):
    """Base exception for ReportValidator errors."""
    pass


class ReportValidationError(ReportValidatorError):
    """Raised when Report structural validation fails."""
    pass
