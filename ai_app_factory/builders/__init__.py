# -*- coding: utf-8 -*-
"""
Central registration for built-in builders in the Builder Layer.
"""

from ai_app_factory.builders.builder_registry import BuilderRegistry
from ai_app_factory.builders.doctype_builder import DocTypeBuilder
from ai_app_factory.builders.workspace_builder import WorkspaceBuilder
from ai_app_factory.builders.report_builder import ReportBuilder
from ai_app_factory.builders.dashboard_builder import DashboardBuilder
from ai_app_factory.builders.print_format_builder import PrintFormatBuilder
from ai_app_factory.builders.web_form_builder import WebFormBuilder
from ai_app_factory.builders.fixture_builder import FixtureBuilder


def register_builtin_builders(registry: BuilderRegistry) -> None:
    """
    Registers all default builder classes into the provided BuilderRegistry.
    Can be called multiple times safely without raising duplicate registration errors.

    Args:
        registry (BuilderRegistry): The registry to populate.
    """
    builders_map = {
        "doctype": DocTypeBuilder,
        "workspace": WorkspaceBuilder,
        "report": ReportBuilder,
        "dashboard": DashboardBuilder,
        "print_format": PrintFormatBuilder,
        "web_form": WebFormBuilder,
        "fixture": FixtureBuilder,
    }

    for name, builder_cls in builders_map.items():
        if not registry.exists(name):
            registry.register(name, builder_cls)
