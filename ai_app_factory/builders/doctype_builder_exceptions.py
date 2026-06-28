# -*- coding: utf-8 -*-
"""
Custom exceptions for DocTypeBuilder.
"""

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError


class DocTypeBuilderError(BaseBuilderError):
    """Base exception for DocTypeBuilder errors."""
    pass


class DocTypeBuildError(DocTypeBuilderError):
    """Raised when writing the DocType directory or files fails."""
    pass


class DocTypeBuildValidationError(DocTypeBuilderError):
    """Raised when validating the GeneratedDocType object fails."""
    pass
