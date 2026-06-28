# -*- coding: utf-8 -*-
"""
Exception hierarchy for the FixtureGenerator.
"""


class FixtureGeneratorError(Exception):
    """Base exception for all FixtureGenerator errors."""
    pass


class FixtureValidationError(FixtureGeneratorError):
    """Raised when a generated Fixture definition fails structural validation."""
    pass


class FixtureGenerationError(FixtureGeneratorError):
    """Raised when generation fails (template rendering, AI execution, or JSON parsing)."""
    pass
