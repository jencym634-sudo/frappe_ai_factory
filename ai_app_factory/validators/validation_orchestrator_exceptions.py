# -*- coding: utf-8 -*-
"""
Exceptions for ValidationOrchestrator.
"""


class ValidationOrchestratorError(Exception):
    """Base exception for ValidationOrchestrator errors."""
    pass


class ValidationExecutionError(ValidationOrchestratorError):
    """Raised when orchestrator execution fails or encounters invalid registry configuration."""
    pass
