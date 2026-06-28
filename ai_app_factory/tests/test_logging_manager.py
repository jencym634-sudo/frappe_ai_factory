# -*- coding: utf-8 -*-
"""
Unit tests for LoggingManager.
Mocks the underlying Python logging module completely.
"""

import logging
import unittest
from unittest.mock import MagicMock, patch

from ai_app_factory.managers.logging_manager import (
    LoggingManager,
    LoggingManagerError,
)


class TestLoggingManager(unittest.TestCase):
    """Validates LoggingManager delegation, metadata processing, and domain logging."""

    def setUp(self) -> None:
        self.mock_logger_patcher = patch("ai_app_factory.managers.logging_manager.logging.getLogger")
        self.mock_get_logger = self.mock_logger_patcher.start()
        self.mock_logger = MagicMock(spec=logging.Logger)
        self.mock_get_logger.return_value = self.mock_logger
        self.manager = LoggingManager("test_logger")

    def tearDown(self) -> None:
        self.mock_logger_patcher.stop()

    def test_logger_initialization(self) -> None:
        """Verify logger is initialized with name and default debug level."""
        self.mock_get_logger.assert_called_once_with("test_logger")
        self.mock_logger.setLevel.assert_called_once_with(logging.DEBUG)

    def test_debug_delegates(self) -> None:
        """Verify debug() delegates to the underlying logger."""
        self.manager.debug("debug message")
        self.mock_logger.debug.assert_called_once()
        log_arg = self.mock_logger.debug.call_args[0][0]
        self.assertIn("debug message", log_arg)

    def test_info_delegates(self) -> None:
        """Verify info() delegates to the underlying logger."""
        self.manager.info("info message")
        self.mock_logger.info.assert_called_once()
        log_arg = self.mock_logger.info.call_args[0][0]
        self.assertIn("info message", log_arg)

    def test_warning_delegates(self) -> None:
        """Verify warning() delegates to the underlying logger."""
        self.manager.warning("warning message")
        self.mock_logger.warning.assert_called_once()
        log_arg = self.mock_logger.warning.call_args[0][0]
        self.assertIn("warning message", log_arg)

    def test_error_delegates(self) -> None:
        """Verify error() delegates to the underlying logger."""
        self.manager.error("error message")
        self.mock_logger.error.assert_called_once()
        log_arg = self.mock_logger.error.call_args[0][0]
        self.assertIn("error message", log_arg)

    def test_critical_delegates(self) -> None:
        """Verify critical() delegates to the underlying logger."""
        self.manager.critical("critical message")
        self.mock_logger.critical.assert_called_once()
        log_arg = self.mock_logger.critical.call_args[0][0]
        self.assertIn("critical message", log_arg)

    def test_exception_delegates(self) -> None:
        """Verify exception() delegates with exc_info=True."""
        try:
            raise ValueError("Test error")
        except ValueError as e:
            self.manager.exception("exception occurred", exc=e)
            
        self.mock_logger.exception.assert_called_once()
        log_arg = self.mock_logger.exception.call_args[0][0]
        self.assertIn("exception occurred", log_arg)
        exc_info_arg = self.mock_logger.exception.call_args[1]["exc_info"]
        self.assertIsInstance(exc_info_arg, ValueError)

    def test_structured_metadata_preservation(self) -> None:
        """Verify metadata is formatted and appended to the message."""
        metadata = {"key1": "value1", "key2": 123}
        self.manager.info("msg", metadata)
        log_arg = self.mock_logger.info.call_args[0][0]
        self.assertIn("key1=value1", log_arg)
        self.assertIn("key2=123", log_arg)

    def test_audit_logging(self) -> None:
        """Verify audit() structures the log correctly under INFO level."""
        self.manager.audit(action="deploy", actor="admin", metadata={"env": "prod"})
        self.mock_logger.info.assert_called_once()
        log_arg = self.mock_logger.info.call_args[0][0]
        self.assertIn("[AUDIT] deploy", log_arg)
        self.assertIn("channel=audit", log_arg)
        self.assertIn("action=deploy", log_arg)
        self.assertIn("actor=admin", log_arg)
        self.assertIn("env=prod", log_arg)

    def test_generation_logging(self) -> None:
        """Verify generation() structures the log correctly under INFO level."""
        self.manager.generation(generation_id="g123", event="started", metadata={"step": 1})
        self.mock_logger.info.assert_called_once()
        log_arg = self.mock_logger.info.call_args[0][0]
        self.assertIn("[GENERATION] started", log_arg)
        self.assertIn("channel=generation", log_arg)
        self.assertIn("generation_id=g123", log_arg)
        self.assertIn("step=1", log_arg)

    def test_validation_logging_passed(self) -> None:
        """Verify validation() structures passed validation correctly under INFO level."""
        self.manager.validation(generation_id="g123", rule="check_syntax", passed=True)
        self.mock_logger.log.assert_called_once()
        level, msg = self.mock_logger.log.call_args[0]
        self.assertEqual(level, logging.INFO)
        self.assertIn("[VALIDATION] check_syntax PASSED", msg)
        self.assertIn("rule=check_syntax", msg)
        self.assertIn("passed=True", msg)

    def test_validation_logging_failed(self) -> None:
        """Verify validation() structures failed validation correctly under WARNING level."""
        self.manager.validation(generation_id="g123", rule="check_syntax", passed=False)
        self.mock_logger.log.assert_called_once()
        level, msg = self.mock_logger.log.call_args[0]
        self.assertEqual(level, logging.WARNING)
        self.assertIn("[VALIDATION] check_syntax FAILED", msg)
        self.assertIn("passed=False", msg)

    def test_repair_logging_success(self) -> None:
        """Verify repair() structures successful repair under INFO level."""
        self.manager.repair(generation_id="g123", repair_type="fix_imports", success=True)
        self.mock_logger.log.assert_called_once()
        level, msg = self.mock_logger.log.call_args[0]
        self.assertEqual(level, logging.INFO)
        self.assertIn("[REPAIR] fix_imports SUCCEEDED", msg)

    def test_repair_logging_failed(self) -> None:
        """Verify repair() structures failed repair under ERROR level."""
        self.manager.repair(generation_id="g123", repair_type="fix_imports", success=False)
        self.mock_logger.log.assert_called_once()
        level, msg = self.mock_logger.log.call_args[0]
        self.assertEqual(level, logging.ERROR)
        self.assertIn("[REPAIR] fix_imports FAILED", msg)

    def test_exception_hierarchy(self) -> None:
        """Verify exception hierarchy structure."""
        self.assertTrue(issubclass(LoggingManagerError, Exception))


if __name__ == "__main__":
    unittest.main()
