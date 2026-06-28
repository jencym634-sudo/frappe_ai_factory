# -*- coding: utf-8 -*-
"""
Exceptions for DocTypeValidator.
"""

from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError


class DocTypeValidatorError(BaseValidatorError):
    """Base exception for DocTypeValidator errors."""
    pass


class DocTypeValidationError(DocTypeValidatorError):
    """Raised when DocType structural validation fails."""
    pass
