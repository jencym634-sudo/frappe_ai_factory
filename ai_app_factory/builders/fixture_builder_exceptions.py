# -*- coding: utf-8 -*-
"""
Custom exceptions for FixtureBuilder.
"""

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError


class FixtureBuilderError(BaseBuilderError):
    """Base exception for FixtureBuilder errors."""
    pass


class FixtureBuildError(FixtureBuilderError):
    """Raised when writing the Fixture directory or files fails."""
    pass


class FixtureBuildValidationError(FixtureBuilderError):
    """Raised when validating the GeneratedFixture object fails."""
    pass
