# -*- coding: utf-8 -*-
"""
Custom exceptions for the AIAppFactory facade.
"""


class AIAppFactoryError(Exception):
    """Base exception for all AIAppFactory errors."""
    pass


class AIAppFactoryConfigurationError(AIAppFactoryError):
    """Raised when the AIAppFactory is configured incorrectly."""
    pass


class AIAppFactoryExecutionError(AIAppFactoryError):
    """Raised when an execution error occurs in the AIAppFactory."""
    pass
