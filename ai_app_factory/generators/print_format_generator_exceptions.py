# -*- coding: utf-8 -*-
"""
Exception hierarchy for the PrintFormatGenerator.
"""


class PrintFormatGeneratorError(Exception):
    """Base exception for all PrintFormatGenerator errors."""
    pass


class PrintFormatValidationError(PrintFormatGeneratorError):
    """Raised when a generated Print Format definition fails structural validation."""
    pass


class PrintFormatGenerationError(PrintFormatGeneratorError):
    """Raised when generation fails (template rendering, AI execution, or JSON parsing)."""
    pass
