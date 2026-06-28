# -*- coding: utf-8 -*-
"""
Exceptions for WebFormValidator.
"""

from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError


class WebFormValidatorError(BaseValidatorError):
    """Base exception for WebFormValidator errors."""
    pass


class WebFormValidationError(WebFormValidatorError):
    """Raised when WebForm structural validation fails."""
    pass
