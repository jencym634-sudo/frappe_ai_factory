# -*- coding: utf-8 -*-
"""
Exceptions for BaseBuilder.
"""


class BaseBuilderError(Exception):
    """Base exception for all BaseBuilder errors."""
    pass


class BuildExecutionError(BaseBuilderError):
    """Raised when target validation or file/directory writing fails."""
    pass


class BuildConfigurationError(BaseBuilderError):
    """Raised when configuration issues prevent the builder from executing."""
    pass
