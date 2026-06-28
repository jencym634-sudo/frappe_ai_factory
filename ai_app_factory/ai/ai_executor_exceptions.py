# -*- coding: utf-8 -*-
"""
Exception hierarchy for the AIExecutor module.
"""


class AIExecutorError(Exception):
    """Base exception for all AIExecutor errors."""
    pass


class AIExecutionError(AIExecutorError):
    """Raised when an AI generation call fails (single attempt or non-transient)."""
    pass


class AIRetryExceededError(AIExecutorError):
    """Raised when all retry attempts are exhausted."""
    pass
