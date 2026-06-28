# -*- coding: utf-8 -*-
"""
Exceptions for PrintFormatValidator.
"""

from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError


class PrintFormatValidatorError(BaseValidatorError):
    """Base exception for PrintFormatValidator errors."""
    pass


class PrintFormatValidationError(PrintFormatValidatorError):
    """Raised when PrintFormat structural validation fails."""
    pass
