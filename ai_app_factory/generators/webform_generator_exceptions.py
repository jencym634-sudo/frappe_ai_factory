# -*- coding: utf-8 -*-
"""
Exception hierarchy for the WebFormGenerator.
"""


class WebFormGeneratorError(Exception):
    """Base exception for all WebFormGenerator errors."""
    pass


class WebFormValidationError(WebFormGeneratorError):
    """Raised when a generated Web Form definition fails structural validation."""
    pass


class WebFormGenerationError(WebFormGeneratorError):
    """Raised when generation fails (template rendering, AI execution, or JSON parsing)."""
    pass
