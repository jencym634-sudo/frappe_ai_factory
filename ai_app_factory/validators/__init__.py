# -*- coding: utf-8 -*-
"""
Central registration for the built-in validators in the Validation Layer.
"""

from ai_app_factory.validators.dashboard_validator import DashboardValidator
from ai_app_factory.validators.doctype_validator import DocTypeValidator
from ai_app_factory.validators.fixture_validator import FixtureValidator
from ai_app_factory.validators.print_format_validator import PrintFormatValidator
from ai_app_factory.validators.report_validator import ReportValidator
from ai_app_factory.validators.validator_registry import ValidatorRegistry
from ai_app_factory.validators.webform_validator import WebFormValidator
from ai_app_factory.validators.workspace_validator import WorkspaceValidator


def register_builtin_validators(registry: ValidatorRegistry) -> None:
    """
    Registers all default validation classes into the provided ValidatorRegistry.
    
    Args:
        registry (ValidatorRegistry): The registry to populate.
    """
    registry.register("doctype", DocTypeValidator)
    registry.register("workspace", WorkspaceValidator)
    registry.register("report", ReportValidator)
    registry.register("dashboard", DashboardValidator)
    registry.register("print_format", PrintFormatValidator)
    registry.register("webform", WebFormValidator)
    registry.register("fixture", FixtureValidator)
