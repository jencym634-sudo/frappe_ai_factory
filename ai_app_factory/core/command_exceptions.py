# -*- coding: utf-8 -*-
"""
CommandRunner Exception Models.
Defines the specialized exception hierarchy for the CommandRunner module.
"""


class CommandRunnerError(Exception):
    """Base exception class for all CommandRunner errors."""
    pass


class CommandValidationError(CommandRunnerError):
    """Raised when a command fails pre-execution configuration and safety validation."""
    pass


class CommandExecutionError(CommandRunnerError):
    """Raised when a command executes but returns a non-zero exit code during run_checked."""
    pass


class CommandTimeoutError(CommandRunnerError):
    """Raised when a command execution exceeds the configured timeout threshold."""
    pass
