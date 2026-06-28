# -*- coding: utf-8 -*-
"""
Builder models.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class BuildResult:
    """
    Represents the unified summary of a build orchestration pass.
    """
    success: bool
    successful_builds: List[Any] = field(default_factory=list)
    failed_builds: List[Any] = field(default_factory=list)
    errors: Dict[str, str] = field(default_factory=dict)
    execution_time_seconds: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
