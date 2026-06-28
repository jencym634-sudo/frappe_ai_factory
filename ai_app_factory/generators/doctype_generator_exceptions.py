# -*- coding: utf-8 -*-
"""
Exception hierarchy for the DocTypeGenerator.
"""


class DocTypeGeneratorError(Exception):
    """Base exception for all DocTypeGenerator errors."""
    pass


class DocTypeValidationError(DocTypeGeneratorError):
    """Raised when a generated DocType fails structural or field validation."""
    pass


class DocTypeGenerationError(DocTypeGeneratorError):
    """Raised when generation fails (template rendering, AI execution, or JSON parsing)."""
    pass
