# -*- coding: utf-8 -*-
"""
Result model for the AppGenerationOrchestrator.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List

from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.requirement_models import RequirementAnalysis


@dataclass
class AppGenerationResult:
    """
    Encapsulates the complete outcome of a single application generation run.
    """
    requirement_analysis: RequirementAnalysis
    generated_requests: Dict[str, AIRequest]
    generated_responses: Dict[str, AIResponse]
    execution_time_seconds: float
    estimated_cost: float
    provider_name: str
    success: bool
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
