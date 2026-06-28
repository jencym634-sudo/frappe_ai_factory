# -*- coding: utf-8 -*-
"""
Exception hierarchy for the ReportGenerator.
"""


class ReportGeneratorError(Exception):
    """Base exception for all ReportGenerator errors."""
    pass


class ReportValidationError(ReportGeneratorError):
    """Raised when a generated Report definition fails structural validation."""
    pass


class ReportGenerationError(ReportGeneratorError):
    """Raised when generation fails (template rendering, AI execution, or JSON parsing)."""
    pass
