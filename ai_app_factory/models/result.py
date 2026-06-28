# -*- coding: utf-8 -*-
"""
Result models module.
Defines structured dataclasses for generation results, verification results,
execution metrics, and timestamps.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class GenerationTimestamps:
    """Tracks chronological lifecycle timestamps of a generation session."""

    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    started_at: str = ""
    completed_at: str = ""
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ExecutionMetrics:
    """Tracks token consumption, estimated monetary cost, and API latencies."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0
    latency_seconds: float = 0.0
    request_count: int = 0


@dataclass
class VerificationResult:
    """Represents the outcome of a single validation or verification check."""

    check_name: str
    passed: bool
    details: Optional[str] = None


@dataclass
class GenerationResult:
    """Represents the final result of an application generation workflow run."""

    generation_id: str
    success: bool
    error_message: Optional[str] = None
    generated_modules: List[str] = field(default_factory=list)
    generated_doctypes: List[str] = field(default_factory=list)
    git_commit_hash: Optional[str] = None
    duration_seconds: float = 0.0
