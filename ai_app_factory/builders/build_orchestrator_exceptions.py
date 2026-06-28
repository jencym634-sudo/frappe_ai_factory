# -*- coding: utf-8 -*-
"""
Custom exceptions for BuildOrchestrator.
"""


class BuildOrchestratorError(Exception):
    """Base exception for BuildOrchestrator errors."""
    pass


class BuildExecutionError(BuildOrchestratorError):
    """Raised when a fatal build execution error occurs."""
    pass
