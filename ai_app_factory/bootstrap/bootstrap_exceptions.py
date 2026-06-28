# -*- coding: utf-8 -*-
"""
Custom exceptions for the Bootstrap and Dependency Injection Layer.
"""


class BootstrapError(Exception):
    """Base exception for all bootstrap errors."""
    pass


class BootstrapConfigurationError(BootstrapError):
    """Raised when the configuration validation fails."""
    pass


class BootstrapInitializationError(BootstrapError):
    """Raised when dependency graph initialization fails."""
    pass
