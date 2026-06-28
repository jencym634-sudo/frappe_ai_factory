# -*- coding: utf-8 -*-
"""
CommandRunner Data Models.
Defines strict dataclasses for passing configuration and returning 
structured execution states from the CommandRunner.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class CommandConfig:
    """
    Configuration parameters regulating a CommandRunner execution request.
    
    Attributes:
        timeout (float): Max execution time in seconds.
        retries (int): Number of times to retry on failure.
        retry_delay (float): Seconds to wait before a retry.
        dry_run (bool): If True, short-circuits execution.
        cwd (str, optional): Target working directory path.
        env (Dict[str, str], optional): Environment variables to merge with os.environ.
        shell (bool): Use shell=True in subprocess (discouraged for security unless necessary).
        check (bool): If True, implicitly behaves like run_checked.
        encoding (str): Text encoding for subprocess stdout/stderr processing.
        errors (str): Error handling scheme for encoding decode issues.
        source (str): Identifier denoting the origin of the execution command. Expected values: 
                      BenchService, SiteManager, AppManager, GitManager, Workflow, Tests.
        stream (bool): Reserved for future real-time streaming support. Intentionally unused in the current implementation.
    """
    timeout: float = 60.0
    retries: int = 0
    retry_delay: float = 1.0
    dry_run: bool = False
    cwd: Optional[str] = None
    env: Optional[Dict[str, str]] = None
    shell: bool = False
    check: bool = False
    encoding: str = "utf-8"
    errors: str = "replace"
    source: str = "Unknown"
    stream: bool = False


@dataclass
class CommandResult:
    """
    Structured execution state payload returned after running a command.
    
    Attributes:
        command (List[str]): The exact command sequence executed.
        exit_code (int): Process exit code.
        stdout (str): Standard output buffer content.
        stderr (str): Standard error buffer content.
        success (bool): True if exit_code is exactly 0.
        duration_seconds (float): Precise execution duration.
        attempt_number (int): The final retry loop iteration number.
        start_time (str): Isoformatted start timestamp.
        end_time (str): Isoformatted end timestamp.
        timed_out (bool): Flag indicating if the process was killed due to timeout limit.
        working_directory (str): The resolved directory path where the command executed.
    """
    command: List[str]
    exit_code: int = -1
    stdout: str = ""
    stderr: str = ""
    success: bool = False
    duration_seconds: float = 0.0
    attempt_number: int = 1
    start_time: str = ""
    end_time: str = ""
    timed_out: bool = False
    working_directory: str = ""
