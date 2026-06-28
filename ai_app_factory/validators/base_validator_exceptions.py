# -*- coding: utf-8 -*-
"""
Exception hierarchy for the BaseValidator.
"""


class BaseValidatorError(Exception):
    """Base exception for all Validator errors."""
    pass


class ValidationExecutionError(BaseValidatorError):
    """Raised when a validation check fails or an error is encountered during execution."""
    pass


class ValidationConfigurationError(BaseValidatorError):
    """Raised when a validator is incorrectly configured."""
    pass
