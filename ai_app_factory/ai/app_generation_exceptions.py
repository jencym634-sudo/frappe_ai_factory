# -*- coding: utf-8 -*-
"""
Exception hierarchy for the AppGenerationOrchestrator.
"""


class AppGenerationError(Exception):
    """Base exception for all AppGenerationOrchestrator errors."""
    pass


class AppGenerationValidationError(AppGenerationError):
    """Raised when input validation fails (e.g. invalid ProviderConfig or AIRequest)."""
    pass


class AppGenerationExecutionError(AppGenerationError):
    """Raised when the generation pipeline fails during execution."""
    pass
