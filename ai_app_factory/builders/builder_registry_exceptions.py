# -*- coding: utf-8 -*-
"""
Custom exception hierarchy for BuilderRegistry.
"""


class BuilderRegistryError(Exception):
    """Base exception for all BuilderRegistry errors."""
    pass


class BuilderRegistrationError(BuilderRegistryError):
    """Raised when registering a builder fails (e.g. invalid type, abstract class)."""
    pass


class BuilderNotFoundError(BuilderRegistryError):
    """Raised when a builder lookup or unregistration fails because it was not found."""
    pass


class BuilderValidationError(BuilderRegistryError):
    """Raised when validating a builder name or class fails."""
    pass
