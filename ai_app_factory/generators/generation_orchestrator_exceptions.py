# -*- coding: utf-8 -*-
"""
Custom exceptions for GenerationOrchestrator.
"""


class GenerationOrchestratorError(Exception):
    """Base exception for all GenerationOrchestrator errors."""
    pass


class GenerationExecutionError(GenerationOrchestratorError):
    """Raised when a generation execution step fails or configuration is invalid."""
    pass
