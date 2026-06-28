# -*- coding: utf-8 -*-
"""
Exception hierarchy for the Provider Registry.
"""


class ProviderRegistryError(Exception):
    """Base exception for all provider registry related errors."""
    pass


class ProviderAlreadyRegisteredError(ProviderRegistryError):
    """Raised when trying to register a provider name that is already registered."""
    pass


class ProviderNotFoundError(ProviderRegistryError):
    """Raised when trying to retrieve or unregister a provider that does not exist."""
    pass


class ProviderValidationError(ProviderRegistryError):
    """Raised when a provider name validation check fails."""
    pass
