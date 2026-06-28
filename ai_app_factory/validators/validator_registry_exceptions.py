# -*- coding: utf-8 -*-
"""
Exception hierarchy for the ValidatorRegistry.
"""


class ValidatorRegistryError(Exception):
    """Base exception for all ValidatorRegistry errors."""
    pass


class ValidatorRegistrationError(ValidatorRegistryError):
    """Raised when registering a validator fails (validation, type, duplicate, etc.)."""
    pass


class ValidatorNotFoundError(ValidatorRegistryError):
    """Raised when a requested validator is not found in the registry."""
    pass


class ValidatorValidationError(ValidatorRegistryError):
    """Raised when a validator fails structural check."""
    pass
