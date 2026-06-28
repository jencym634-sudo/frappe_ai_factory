# -*- coding: utf-8 -*-
"""
Exceptions for the PromptTemplateEngine.
"""


class PromptTemplateError(Exception):
    """Base exception for all PromptTemplateEngine errors."""
    pass


class TemplateAlreadyExistsError(PromptTemplateError):
    """Raised when registering a template that already exists in the registry."""
    pass


class TemplateNotFoundError(PromptTemplateError):
    """Raised when looking up or rendering a template that does not exist."""
    pass


class TemplateValidationError(PromptTemplateError):
    """Raised when a template fails structural validation."""
    pass


class TemplateRenderingError(PromptTemplateError):
    """Raised when rendering a template fails due to missing or incorrect variables."""
    pass
