# -*- coding: utf-8 -*-
"""
Exception hierarchy for the CLI Layer.
"""


class CLIError(Exception):
    """Base exception for all CLI-related errors."""
    pass


class CLIConfigurationError(CLIError):
    """Raised when configuration parameters or command arguments are invalid."""
    pass


class CLIExecutionError(CLIError):
    """Raised when pipeline execution fails unexpectedly."""
    pass
