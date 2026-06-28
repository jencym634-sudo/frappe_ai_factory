# -*- coding: utf-8 -*-
"""
CommandRunner module.
The unified, isolated operating system execution engine for the AI App Factory.
Abstracts subprocess complexities, enforces safe execution parameters, and
provides orchestration hooks and retry mechanisms.
"""

import os
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Final, List, Optional

from ai_app_factory.core.command_exceptions import (
    CommandExecutionError,
    CommandTimeoutError,
    CommandValidationError,
)
from ai_app_factory.core.command_models import CommandConfig, CommandResult

EXIT_CODE_TIMEOUT: Final[int] = -1
EXIT_CODE_ERROR: Final[int] = -2


class CommandRunner:
    """
    Generic execution engine for all OS and subsystem commands.
    Provides safe defaults, strict validation, and deterministic result handling.
    """

    def validate_command(self, command: List[str], config: CommandConfig) -> None:
        """
        Validates the safety and structural integrity of the execution request.
        
        Args:
            command (List[str]): The target command and its arguments.
            config (CommandConfig): Execution parameters.
            
        Raises:
            CommandValidationError: If any safety or type validation fails.
        """
        self._validate_command(command)
        self._validate_config(config)
        self._validate_working_directory(config)

    def _validate_command(self, command: List[str]) -> None:
        """Validates the command list payload for structural integrity."""
        if not isinstance(command, list):
            raise CommandValidationError(f"Command must be a list of strings, got {type(command)}")
        
        if not command:
            raise CommandValidationError("Command list cannot be empty.")
            
        for idx, arg in enumerate(command):
            if not isinstance(arg, str):
                raise CommandValidationError(f"Command argument at index {idx} is not a string: {arg}")
            if not arg.strip():
                raise CommandValidationError(f"Command argument at index {idx} is empty or whitespace.")

    def _validate_config(self, config: CommandConfig) -> None:
        """Validates configuration parameters for execution safety."""
        if config.timeout <= 0:
            raise CommandValidationError(f"Timeout must be greater than zero, got {config.timeout}")
            
        if config.retries < 0:
            raise CommandValidationError(f"Retries cannot be negative, got {config.retries}")

    def _validate_working_directory(self, config: CommandConfig) -> None:
        """Validates the optional execution working directory exists."""
        if config.cwd:
            target_path = Path(config.cwd)
            if not target_path.exists() or not target_path.is_dir():
                raise CommandValidationError(f"Configured working directory does not exist: {config.cwd}")

    def sanitize_environment(self, custom_env: Optional[Dict[Any, Any]]) -> Dict[str, str]:
        """
        Merges existing os.environ with custom environment variables securely.
        
        Args:
            custom_env (dict, optional): Custom environment overrides.
            
        Returns:
            Dict[str, str]: Fully sanitized string-only environment dictionary.
            
        Raises:
            CommandValidationError: If any provided environment key is None.
        """
        env = os.environ.copy()
        if custom_env:
            for key, value in custom_env.items():
                if key is None:
                    raise CommandValidationError("Environment variable keys cannot be None.")
                env[str(key)] = str(value)
        return env

    def run(self, command: List[str], config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Executes a command subprocess based on the provided configuration.
        Manages dry-run logic, hooks, and delegates to the internal retry handler.
        
        Args:
            command (List[str]): Command list to execute.
            config (CommandConfig, optional): Settings for the execution.
            
        Returns:
            CommandResult: Structured execution state and output buffer.
        """
        cfg = config or CommandConfig()
        
        self.validate_command(command, cfg)
        
        if cfg.dry_run:
            self.before_execute(command, cfg)
            result = self._build_result(
                command=command,
                cfg=cfg,
                exit_code=0,
                stdout="[DRY RUN] Command skipped.",
                stderr="",
                start_iso=datetime.now().isoformat(),
                duration=0.0,
                attempt=1
            )
            self.after_execute(result)
            return result
            
        return self._execute_with_retry(command, cfg)

    def run_checked(self, command: List[str], config: Optional[CommandConfig] = None) -> CommandResult:
        """
        Executes a command and forces an exception on failure.
        
        Args:
            command (List[str]): Command list to execute.
            config (CommandConfig, optional): Settings for the execution.
            
        Returns:
            CommandResult: Structured execution state.
            
        Raises:
            CommandExecutionError: If the process exit_code is not 0.
        """
        result = self.run(command, config)
        if not result.success:
            self.on_failure(result)
            raise CommandExecutionError(
                f"Command '{' '.join(result.command)}' failed with exit code {result.exit_code}. "
                f"Stderr: {result.stderr.strip()}"
            )
        return result

    def _execute_with_retry(self, command: List[str], config: CommandConfig) -> CommandResult:
        """
        Internal implementation encapsulating standard library subprocess execution
        and iteration mechanisms for automatic retry backoff loops.
        """
        max_attempts = 1 + config.retries
        attempt = 1
        last_result = None
        
        while attempt <= max_attempts:
            if attempt > 1:
                self.on_retry(command, attempt, config)
                time.sleep(config.retry_delay)
                
            last_result = self._execute_once(command, config, attempt)
            
            if last_result.success:
                return last_result
                
            if last_result.timed_out and attempt == max_attempts:
                raise CommandTimeoutError(f"Command timed out after {config.timeout}s: {' '.join(command)}")
                
            attempt += 1
            
        return last_result  # type: ignore

    def _execute_once(self, command: List[str], config: CommandConfig, attempt: int) -> CommandResult:
        """
        Performs a single subprocess invocation block.
        """
        env = self.sanitize_environment(config.env)
        resolved_cwd = config.cwd or str(Path.cwd())
        
        self.before_execute(command, config)
        
        start_iso = datetime.now().isoformat()
        start_perf = time.perf_counter()
        
        try:
            process = subprocess.run(
                command,
                cwd=resolved_cwd,
                env=env,
                shell=config.shell,
                capture_output=True,
                text=True,
                encoding=config.encoding,
                errors=config.errors,
                timeout=config.timeout
            )
            
            duration = time.perf_counter() - start_perf
            
            result = self._build_result(
                command=command,
                cfg=config,
                exit_code=process.returncode,
                stdout=process.stdout,
                stderr=process.stderr,
                start_iso=start_iso,
                duration=duration,
                attempt=attempt
            )
            
            self.after_execute(result)
            return result
            
        except subprocess.TimeoutExpired as e:
            duration = time.perf_counter() - start_perf
            
            # Subprocess might not decode output if it timed out, so ensure string
            stdout = e.stdout.decode(config.encoding, config.errors) if isinstance(e.stdout, bytes) else str(e.stdout or "")
            stderr = e.stderr.decode(config.encoding, config.errors) if isinstance(e.stderr, bytes) else str(e.stderr or "")
            
            result = self._build_result(
                command=command,
                cfg=config,
                exit_code=EXIT_CODE_TIMEOUT,
                stdout=stdout,
                stderr=stderr,
                start_iso=start_iso,
                duration=duration,
                attempt=attempt,
                timed_out=True
            )
            
            self.after_execute(result)
            return result
        
        except Exception as e:
            duration = time.perf_counter() - start_perf
            
            result = self._build_result(
                command=command,
                cfg=config,
                exit_code=EXIT_CODE_ERROR,
                stdout="",
                stderr=str(e),
                start_iso=start_iso,
                duration=duration,
                attempt=attempt
            )
            self.after_execute(result)
            return result

    def _build_result(
        self, 
        command: List[str], 
        cfg: CommandConfig, 
        exit_code: int, 
        stdout: str, 
        stderr: str, 
        start_iso: str, 
        duration: float, 
        attempt: int, 
        timed_out: bool = False
    ) -> CommandResult:
        """
        Helper method to construct the immutable CommandResult dataclass payload.
        """
        return CommandResult(
            command=command,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            success=(exit_code == 0),
            duration_seconds=duration,
            attempt_number=attempt,
            start_time=start_iso,
            end_time=datetime.now().isoformat(),
            timed_out=timed_out,
            working_directory=cfg.cwd or str(Path.cwd())
        )

    # Execution Extension Hooks
    
    def before_execute(self, command: List[str], config: CommandConfig) -> None:
        """Triggered right before the subprocess is invoked."""
        pass

    def after_execute(self, result: CommandResult) -> None:
        """Triggered right after the subprocess completes (whether success or fail)."""
        pass
        
    def on_retry(self, command: List[str], attempt_number: int, config: CommandConfig) -> None:
        """Triggered before executing a retry loop iteration."""
        pass
        
    def on_failure(self, result: CommandResult) -> None:
        """Triggered specifically when run_checked fails and raises an error."""
        pass
