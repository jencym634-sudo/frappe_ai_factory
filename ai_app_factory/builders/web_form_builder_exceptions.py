# -*- coding: utf-8 -*-
"""
Custom exceptions for WebFormBuilder.
"""

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError


class WebFormBuilderError(BaseBuilderError):
    """Base exception for WebFormBuilder errors."""
    pass


class WebFormBuildError(WebFormBuilderError):
    """Raised when writing the WebForm directory or files fails."""
    pass


class WebFormBuildValidationError(WebFormBuilderError):
    """Raised when validating the GeneratedWebForm object fails."""
    pass
