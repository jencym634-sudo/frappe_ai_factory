# -*- coding: utf-8 -*-
"""
Exception hierarchy for the DashboardGenerator.
"""


class DashboardGeneratorError(Exception):
    """Base exception for all DashboardGenerator errors."""
    pass


class DashboardValidationError(DashboardGeneratorError):
    """Raised when a generated Dashboard definition fails structural validation."""
    pass


class DashboardGenerationError(DashboardGeneratorError):
    """Raised when generation fails (template rendering, AI execution, or JSON parsing)."""
    pass
