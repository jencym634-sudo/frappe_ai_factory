# -*- coding: utf-8 -*-
"""
LoggingManager module.
Centralized, backend-agnostic logging abstraction for AI App Factory.
Delegates to Python's built-in logging module while exposing a clean,
stable public API that can be extended to future backends without
modifying any calling code.
"""

import logging
from datetime import datetime
from typing import Any, Dict, Optional


class LoggingManagerError(Exception):
    """Base exception for LoggingManager failures."""
    pass


class LoggingManager:
    """
    Standardizes all logging across the AI App Factory.

    Provides both standard severity methods and domain-specific channels
    (audit, generation, validation, repair) to support structured observability.

    Internally delegates to Python's `logging` module. The public API is
    backend-agnostic — callers are isolated from the underlying implementation.

    Args:
        name (str): Logger name. Typically the caller's module or class name.
        level (int): Minimum log level. Defaults to logging.DEBUG.
    """

    def __init__(self, name: str, level: int = logging.DEBUG) -> None:
        self._logger = logging.getLogger(name)
        self._logger.setLevel(level)

    # -------------------------------------------------------------------------
    # Standard Severity Methods
    # -------------------------------------------------------------------------

    def debug(self, message: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Logs a DEBUG-level message.

        Args:
            message (str): The log message.
            metadata (dict, optional): Structured key-value pairs to attach.
        """
        self._logger.debug(self._format(message, metadata))

    def info(self, message: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Logs an INFO-level message.

        Args:
            message (str): The log message.
            metadata (dict, optional): Structured key-value pairs to attach.
        """
        self._logger.info(self._format(message, metadata))

    def warning(self, message: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Logs a WARNING-level message.

        Args:
            message (str): The log message.
            metadata (dict, optional): Structured key-value pairs to attach.
        """
        self._logger.warning(self._format(message, metadata))

    def error(self, message: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Logs an ERROR-level message.

        Args:
            message (str): The log message.
            metadata (dict, optional): Structured key-value pairs to attach.
        """
        self._logger.error(self._format(message, metadata))

    def critical(self, message: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Logs a CRITICAL-level message.

        Args:
            message (str): The log message.
            metadata (dict, optional): Structured key-value pairs to attach.
        """
        self._logger.critical(self._format(message, metadata))

    def exception(
        self,
        message: str,
        exc: Optional[BaseException] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Logs an ERROR-level message with exception traceback information.

        Args:
            message (str): The log message.
            exc (BaseException, optional): The exception to attach. If not provided,
                the current exception context is used.
            metadata (dict, optional): Structured key-value pairs to attach.
        """
        self._logger.exception(self._format(message, metadata), exc_info=exc or True)

    # -------------------------------------------------------------------------
    # Domain-Specific Channels
    # -------------------------------------------------------------------------

    def audit(
        self,
        action: str,
        actor: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Logs a security or compliance audit event.

        Args:
            action (str): Description of the action taken.
            actor (str): Identifier of the actor performing the action.
            metadata (dict, optional): Additional audit context.
        """
        payload = {"channel": "audit", "action": action, "actor": actor}
        if metadata:
            payload.update(metadata)
        self._logger.info(self._format(f"[AUDIT] {action}", payload))

    def generation(
        self,
        generation_id: str,
        event: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Logs an event related to the application generation pipeline.

        Args:
            generation_id (str): Unique identifier for the generation run.
            event (str): Description of the generation lifecycle event.
            metadata (dict, optional): Additional generation context.
        """
        payload = {
            "channel": "generation",
            "generation_id": generation_id,
            "event": event,
        }
        if metadata:
            payload.update(metadata)
        self._logger.info(self._format(f"[GENERATION] {event}", payload))

    def validation(
        self,
        generation_id: str,
        rule: str,
        passed: bool,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Logs the result of a validation check.

        Args:
            generation_id (str): Unique identifier for the generation run.
            rule (str): The validation rule that was evaluated.
            passed (bool): Whether the validation passed.
            metadata (dict, optional): Additional validation context.
        """
        status = "PASSED" if passed else "FAILED"
        payload = {
            "channel": "validation",
            "generation_id": generation_id,
            "rule": rule,
            "passed": passed,
        }
        if metadata:
            payload.update(metadata)
        level = logging.INFO if passed else logging.WARNING
        self._logger.log(level, self._format(f"[VALIDATION] {rule} {status}", payload))

    def repair(
        self,
        generation_id: str,
        repair_type: str,
        success: bool,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Logs the outcome of a self-healing repair attempt.

        Args:
            generation_id (str): Unique identifier for the generation run.
            repair_type (str): Type of repair performed.
            success (bool): Whether the repair succeeded.
            metadata (dict, optional): Additional repair context.
        """
        status = "SUCCEEDED" if success else "FAILED"
        payload = {
            "channel": "repair",
            "generation_id": generation_id,
            "repair_type": repair_type,
            "success": success,
        }
        if metadata:
            payload.update(metadata)
        level = logging.INFO if success else logging.ERROR
        self._logger.log(level, self._format(f"[REPAIR] {repair_type} {status}", payload))

    # -------------------------------------------------------------------------
    # Internal Helpers
    # -------------------------------------------------------------------------

    def _format(self, message: str, metadata: Optional[Dict[str, Any]]) -> str:
        """
        Formats a log message with an ISO timestamp and optional structured metadata.

        Args:
            message (str): The primary log message.
            metadata (dict, optional): Key-value pairs to append.

        Returns:
            str: Formatted log message string.
        """
        ts = datetime.now().isoformat(timespec="seconds")
        if metadata:
            meta_str = " | ".join(f"{k}={v}" for k, v in metadata.items())
            return f"[{ts}] {message} | {meta_str}"
        return f"[{ts}] {message}"
