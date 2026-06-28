# -*- coding: utf-8 -*-
"""
Model definitions for Generator Layer output.
"""

from dataclasses import dataclass
from typing import Any, Dict, List

from ai_app_factory.generators.dashboard_generator_models import GeneratedDashboard
from ai_app_factory.generators.doctype_generator_models import GeneratedDocType
from ai_app_factory.generators.fixture_generator_models import GeneratedFixture
from ai_app_factory.generators.print_format_generator_models import GeneratedPrintFormat
from ai_app_factory.generators.report_generator_models import GeneratedReport
from ai_app_factory.generators.webform_generator_models import GeneratedWebForm
from ai_app_factory.generators.workspace_generator_models import GeneratedWorkspace


@dataclass
class GenerationResult:
    """
    Represents the unified result of the generator layer orchestration.
    """
    generated_doctypes: List[GeneratedDocType]
    generated_workspaces: List[GeneratedWorkspace]
    generated_reports: List[GeneratedReport]
    generated_dashboards: List[GeneratedDashboard]
    generated_print_formats: List[GeneratedPrintFormat]
    generated_webforms: List[GeneratedWebForm]
    generated_fixtures: List[GeneratedFixture]

    success: bool
    errors: Dict[str, List[str]]
    warnings: List[str]

    execution_time_seconds: float
    metadata: Dict[str, Any]
