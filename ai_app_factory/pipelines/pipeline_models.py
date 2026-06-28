# -*- coding: utf-8 -*-
"""
Model definitions for ApplicationPipeline.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.builders.builder_models import BuildResult
from ai_app_factory.generators.generation_models import GenerationResult
from ai_app_factory.validators.validation_models import ValidationResult


@dataclass
class PipelineResult:
    """
    Represents the unified result of the ApplicationPipeline run.
    """
    analysis: Optional[RequirementAnalysis]
    generation_result: Optional[GenerationResult]
    validation_result: Optional[ValidationResult]
    build_result: Optional[BuildResult]

    success: bool
    execution_time_seconds: float
    errors: Dict[str, List[str]]
    warnings: List[str]
    metadata: Dict[str, Any]
