# -*- coding: utf-8 -*-
"""
Validation and Repair models module.
Defines structured dataclasses for validation results and self-healing repair results.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class ValidationResult:
    """Represents the results returned from a Validation Layer check."""

    validator: str
    passed: bool
    errors: List[str] = field(default_factory=list)
    sanitized_schema: Optional[Dict[str, Any]] = None


@dataclass
class RepairResult:
    """Represents the results of a Self-Healing Repair phase execution."""

    action: str
    error_type: str
    success: bool
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    new_schema: Optional[Dict[str, Any]] = None
