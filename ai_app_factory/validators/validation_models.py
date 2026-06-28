# -*- coding: utf-8 -*-
"""
ValidationResult data model.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class ValidationResult:
    """
    Represents the unified summary of a validation orchestrator pass.
    """
    success: bool
    errors: Dict[str, List[str]]
    warnings: List[str]
    validated_objects: int
    failed_objects: int
    execution_time_seconds: float
    metadata: Dict[str, Any]
