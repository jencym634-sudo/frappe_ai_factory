# -*- coding: utf-8 -*-
"""
Models for the RequirementAnalyzer.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ai_app_factory.ai.ai_models import AIResponse


@dataclass
class RequirementAnalysis:
    """
    Represents the structured analysis of natural language requirements.
    """
    application_name: str
    application_title: str
    description: str
    modules: List[str]
    doctypes: List[Dict[str, Any]]
    reports: List[Dict[str, Any]]
    dashboards: List[Dict[str, Any]]
    workspaces: List[Dict[str, Any]]
    roles: List[Dict[str, Any]]
    workflows: List[Dict[str, Any]]
    integrations: List[Dict[str, Any]]
    assumptions: List[str]
    warnings: List[str]
    confidence_score: float
    print_formats: List[Dict[str, Any]] = field(default_factory=list)
    webforms: List[Dict[str, Any]] = field(default_factory=list)
    fixtures: List[Dict[str, Any]] = field(default_factory=list)
    raw_response: Optional[AIResponse] = None

