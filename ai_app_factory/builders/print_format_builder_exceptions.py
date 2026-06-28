# -*- coding: utf-8 -*-
"""
Custom exceptions for PrintFormatBuilder.
"""

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError


class PrintFormatBuilderError(BaseBuilderError):
    """Base exception for PrintFormatBuilder errors."""
    pass


class PrintFormatBuildError(PrintFormatBuilderError):
    """Raised when writing the PrintFormat directory or files fails."""
    pass


class PrintFormatBuildValidationError(PrintFormatBuilderError):
    """Raised when validating the GeneratedPrintFormat object fails."""
    pass
