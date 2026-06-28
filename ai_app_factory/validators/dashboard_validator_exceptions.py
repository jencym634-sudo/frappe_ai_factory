# -*- coding: utf-8 -*-
"""
Exceptions for DashboardValidator.
"""

from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError


class DashboardValidatorError(BaseValidatorError):
    """Base exception for DashboardValidator errors."""
    pass


class DashboardValidationError(DashboardValidatorError):
    """Raised when Dashboard structural validation fails."""
    pass
