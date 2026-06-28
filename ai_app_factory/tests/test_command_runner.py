# -*- coding: utf-8 -*-
"""
Unit tests for the CommandRunner module and its related dependencies.
"""

import os
import sys
import unittest
from pathlib import Path
from typing import List

from ai_app_factory.core.command_exceptions import (
    CommandExecutionError,
    CommandRunnerError,
    CommandTimeoutError,
    CommandValidationError,
)
from ai_app_factory.core.command_models import CommandConfig, CommandResult
from ai_app_factory.core.command_runner import (
    EXIT_CODE_ERROR,
    EXIT_CODE_TIMEOUT,
    CommandRunner,
)


class MockHookRunner(CommandRunner):
    """Subclass capturing internal hook invocations for testing assertion."""
    
    def __init__(self) -> None:
        super().__init__()
        self.hooks_called = {
            "before_execute": 0,
            "after_execute": 0,
            "on_retry": 0,
            "on_failure": 0
        }
        
    def before_execute(self, command: List[str], config: CommandConfig) -> None:
        self.hooks_called["before_execute"] += 1

    def after_execute(self, result: CommandResult) -> None:
        self.hooks_called["after_execute"] += 1
        
    def on_retry(self, command: List[str], attempt_number: int, config: CommandConfig) -> None:
        self.hooks_called["on_retry"] += 1
        
    def on_failure(self, result: CommandResult) -> None:
        self.hooks_called["on_failure"] += 1


class TestCommandRunner(unittest.TestCase):
    """Test suite validating operating system execution, configuration logic, and error boundaries."""

    def setUp(self) -> None:
        self.runner = CommandRunner()

    # --- Models & Exceptions Tests ---

    def test_command_models(self) -> None:
        """Verify models can be initialized cleanly."""
        cfg = CommandConfig(timeout=30.0, retries=1, encoding="ascii")
        self.assertEqual(cfg.timeout, 30.0)
        self.assertEqual(cfg.retries, 1)
        self.assertEqual(cfg.encoding, "ascii")
        
        result = CommandResult(command=["echo", "1"])
        self.assertEqual(result.exit_code, -1)
        self.assertFalse(result.success)

    def test_command_exceptions(self) -> None:
        """Verify the exception hierarchy."""
        self.assertTrue(issubclass(CommandValidationError, CommandRunnerError))
        self.assertTrue(issubclass(CommandExecutionError, CommandRunnerError))
        self.assertTrue(issubclass(CommandTimeoutError, CommandRunnerError))

    def test_exit_code_constants(self) -> None:
        """Verify the module exit code constants evaluate exactly to -1 and -2."""
        self.assertEqual(EXIT_CODE_TIMEOUT, -1)
        self.assertEqual(EXIT_CODE_ERROR, -2)

    # --- Validation Logic Tests ---

    def test_validation_command_type(self) -> None:
        """Verify exceptions are raised when passing invalid command structures."""
        cfg = CommandConfig()
        with self.assertRaises(CommandValidationError):
            self.runner.run("echo hello", cfg)  # type: ignore

    def test_validation_empty_command(self) -> None:
        """Verify exceptions are raised for empty command lists."""
        with self.assertRaises(CommandValidationError):
            self.runner.run([], CommandConfig())

    def test_validation_empty_args(self) -> None:
        """Verify exceptions are raised for whitespace or empty arguments, including executable."""
        with self.assertRaises(CommandValidationError):
            self.runner.run(["", "arg"], CommandConfig())
        with self.assertRaises(CommandValidationError):
            self.runner.run(["echo", " "], CommandConfig())

    def test_validation_timeout(self) -> None:
        """Verify timeout must be strictly positive."""
        with self.assertRaises(CommandValidationError):
            self.runner.run(["echo", "1"], CommandConfig(timeout=0))
        with self.assertRaises(CommandValidationError):
            self.runner.run(["echo", "1"], CommandConfig(timeout=-5))

    def test_validation_retries(self) -> None:
        """Verify retries cannot be negative."""
        with self.assertRaises(CommandValidationError):
            self.runner.run(["echo", "1"], CommandConfig(retries=-1))

    def test_validation_working_directory(self) -> None:
        """Verify exception is raised if the target working directory doesn't exist."""
        with self.assertRaises(CommandValidationError):
            self.runner.run(["echo", "1"], CommandConfig(cwd="/tmp/does_not_exist_ever_99999"))

    # --- Sanitization & Environment Tests ---

    def test_sanitize_environment_isolation(self) -> None:
        """Verify environment dictionaries never mutate os.environ."""
        os.environ["SYS_KEY"] = "SYS_VAL"
        initial_os_environ_id = id(os.environ)
        
        custom_env = {"NEW_KEY": 123, "ANOTHER": "val"}
        sanitized = self.runner.sanitize_environment(custom_env)
        
        self.assertNotEqual(id(sanitized), initial_os_environ_id)
        self.assertEqual(sanitized["SYS_KEY"], "SYS_VAL")
        self.assertNotIn("NEW_KEY", os.environ)

    def test_sanitize_environment_stringification(self) -> None:
        """Verify environment values of type int and bool correctly serialize to string primitives."""
        custom_env = {"INT_KEY": 404, "BOOL_KEY": True, "FALSE_KEY": False}
        sanitized = self.runner.sanitize_environment(custom_env)
        
        self.assertEqual(sanitized["INT_KEY"], "404")
        self.assertTrue(isinstance(sanitized["INT_KEY"], str))
        
        self.assertEqual(sanitized["BOOL_KEY"], "True")
        self.assertTrue(isinstance(sanitized["BOOL_KEY"], str))
        
        self.assertEqual(sanitized["FALSE_KEY"], "False")
        self.assertTrue(isinstance(sanitized["FALSE_KEY"], str))

    def test_sanitize_environment_none_keys(self) -> None:
        """Verify sanitize_environment strictly raises CommandValidationError on None keys."""
        with self.assertRaises(CommandValidationError):
            self.runner.sanitize_environment({None: "value"})

    # --- Execution Logic Tests ---

    def test_run_success(self) -> None:
        """Verify basic execution correctly returns a success result payload."""
        cmd = [sys.executable, "-c", "print('hello world')"]
        result = self.runner.run(cmd)
        
        self.assertTrue(result.success)
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.stdout.strip(), "hello world")
        self.assertEqual(result.stderr, "")
        self.assertTrue(result.duration_seconds > 0)
        self.assertEqual(result.attempt_number, 1)
        self.assertFalse(result.timed_out)

    def test_run_failure(self) -> None:
        """Verify failing execution properly records non-zero codes and stderr."""
        cmd = [sys.executable, "-c", "import sys; sys.stderr.write('error msg'); sys.exit(2)"]
        result = self.runner.run(cmd)
        
        self.assertFalse(result.success)
        self.assertEqual(result.exit_code, 2)
        self.assertEqual(result.stderr, "error msg")

    def test_stdout_and_stderr_concurrently(self) -> None:
        """Verify both stdout and stderr can be captured simultaneously."""
        cmd = [sys.executable, "-c", "import sys; print('out'); sys.stderr.write('err')"]
        result = self.runner.run(cmd)
        
        self.assertEqual(result.stdout.strip(), "out")
        self.assertEqual(result.stderr.strip(), "err")

    def test_run_checked_success(self) -> None:
        """Verify run_checked passes through successful results seamlessly."""
        cmd = [sys.executable, "-c", "pass"]
        result = self.runner.run_checked(cmd)
        self.assertTrue(result.success)

    def test_run_checked_failure(self) -> None:
        """Verify run_checked explicitly raises an error if the process fails."""
        cmd = [sys.executable, "-c", "import sys; sys.exit(1)"]
        with self.assertRaises(CommandExecutionError):
            self.runner.run_checked(cmd)

    def test_timeout(self) -> None:
        """Verify timeout limits properly kill the process and raise exceptions."""
        cmd = [sys.executable, "-c", "import time; time.sleep(3)"]
        cfg = CommandConfig(timeout=0.2)
        
        with self.assertRaises(CommandTimeoutError):
            self.runner.run(cmd, cfg)

    def test_retry_loop_exhaustion(self) -> None:
        """Verify the retry configuration exhausts all retries and logs attempt numbers."""
        cmd = [sys.executable, "-c", "import sys; sys.exit(1)"]
        cfg = CommandConfig(retries=2, retry_delay=0.1)
        
        result = self.runner.run(cmd, cfg)
        
        self.assertFalse(result.success)
        self.assertEqual(result.attempt_number, 3) # 1 initial + 2 retries

    def test_dry_run_mode(self) -> None:
        """Verify dry-run mode skips subprocess execution and returns a mocked result."""
        cmd = ["this_command_does_not_exist_at_all"]
        cfg = CommandConfig(dry_run=True)
        
        result = self.runner.run(cmd, cfg)
        
        self.assertTrue(result.success)
        self.assertEqual(result.exit_code, 0)
        self.assertIn("[DRY RUN]", result.stdout)

    def test_unicode_output_and_encoding(self) -> None:
        """Verify utf-8 special characters decode correctly with encoding parameter."""
        cmd = [sys.executable, "-c", "print('こんにちは')"]
        cfg = CommandConfig(encoding="utf-8")
        result = self.runner.run(cmd, cfg)
        self.assertEqual(result.stdout.strip(), "こんにちは")

    def test_command_not_found(self) -> None:
        """Verify command missing scenarios (FileNotFoundError) are caught and handled."""
        cmd = ["some_fake_nonexistent_executable_12345"]
        result = self.runner.run(cmd)
        self.assertFalse(result.success)
        self.assertEqual(result.exit_code, EXIT_CODE_ERROR)
        self.assertIn("No such file or directory", result.stderr)

    def test_large_output(self) -> None:
        """Verify capturing large stdout streams does not deadlock."""
        cmd = [sys.executable, "-c", "print('X' * 100000)"]
        result = self.runner.run(cmd)
        self.assertTrue(result.success)
        self.assertEqual(len(result.stdout.strip()), 100000)

    # --- Hook Subclassing Tests ---

    def test_hook_invocations(self) -> None:
        """Verify extension hooks are properly called across execution cycles."""
        mock_runner = MockHookRunner()
        cmd = [sys.executable, "-c", "import sys; sys.exit(1)"]
        cfg = CommandConfig(retries=1, retry_delay=0.01)
        
        # Test basic hooks and retry hook
        mock_runner.run(cmd, cfg)
        self.assertEqual(mock_runner.hooks_called["before_execute"], 2)
        self.assertEqual(mock_runner.hooks_called["after_execute"], 2)
        self.assertEqual(mock_runner.hooks_called["on_retry"], 1)
        self.assertEqual(mock_runner.hooks_called["on_failure"], 0)
        
        # Test failure hook via run_checked
        try:
            mock_runner.run_checked(cmd, CommandConfig(retries=0))
        except CommandExecutionError:
            pass
            
        self.assertEqual(mock_runner.hooks_called["on_failure"], 1)


if __name__ == "__main__":
    unittest.main()
