# -*- coding: utf-8 -*-
"""
Exception hierarchy for the ProviderFactory module.
"""


class ProviderFactoryError(Exception):
    """Base exception for all ProviderFactory errors."""
    pass


class UnsupportedProviderError(ProviderFactoryError):
    """Raised when a requested provider is not registered in the factory."""
    pass


class ProviderRegistrationError(ProviderFactoryError):
    """Raised when a provider registration attempt fails (e.g. duplicate name)."""
    pass


class ProviderFactoryValidationError(ProviderFactoryError):
    """Raised when a provider name or class fails structural validation."""
    pass
