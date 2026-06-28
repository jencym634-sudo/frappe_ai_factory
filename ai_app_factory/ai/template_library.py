# -*- coding: utf-8 -*-
"""
TemplateLibrary module.
Centralized repository of built-in PromptTemplate definitions for Frappe/ERP apps.
"""

from typing import Any, Dict, List, Optional

from ai_app_factory.ai.prompt_models import PromptTemplate
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine


class TemplateLibrary:
    """
    Defines, organizes, and exposes built-in, reusable PromptTemplates.
    """

    def __init__(self) -> None:
        """Initializes the TemplateLibrary and loads all built-in templates."""
        self._templates: Dict[str, PromptTemplate] = {}
        self._load_templates()

    def exists(self, name: str) -> bool:
        """Checks if a template exists in the library (case-insensitive)."""
        return name.strip().lower() in self._templates

    def get(self, name: str) -> PromptTemplate:
        """
        Retrieves a copy of a built-in PromptTemplate by name (case-insensitive).

        Args:
            name (str): Name of the template.

        Returns:
            PromptTemplate: The requested template.

        Raises:
            KeyError: If the template is not found.
        """
        norm_name = name.strip().lower()
        if norm_name not in self._templates:
            raise KeyError(f"Template '{name}' not found in the library.")
        
        t = self._templates[norm_name]
        # Return a copy to prevent mutation
        return PromptTemplate(
            name=t.name,
            description=t.description,
            category=t.category,
            version=t.version,
            system_prompt=t.system_prompt,
            user_prompt=t.user_prompt,
            required_variables=list(t.required_variables),
            metadata=dict(t.metadata) if t.metadata else None
        )

    def list_templates(self) -> List[str]:
        """Lists all template names in deterministic sorted order."""
        return sorted(list(self._templates.keys()))

    def list_categories(self) -> List[str]:
        """Lists all categories in deterministic sorted order."""
        categories = {t.category for t in self._templates.values()}
        return sorted(list(categories))

    def get_by_category(self, category: str) -> List[PromptTemplate]:
        """
        Retrieves all templates belonging to a category (case-insensitive).
        """
        norm_cat = category.strip().lower()
        results = []
        for t in self._templates.values():
            if t.category.strip().lower() == norm_cat:
                # Return a copy
                results.append(PromptTemplate(
                    name=t.name,
                    description=t.description,
                    category=t.category,
                    version=t.version,
                    system_prompt=t.system_prompt,
                    user_prompt=t.user_prompt,
                    required_variables=list(t.required_variables),
                    metadata=dict(t.metadata) if t.metadata else None
                ))
        return sorted(results, key=lambda x: x.name.lower())

    def register_into(self, engine: PromptTemplateEngine) -> None:
        """
        Registers all built-in templates into a PromptTemplateEngine registry.
        """
        for t in self._templates.values():
            engine.register_template(t)

    def _load_templates(self) -> None:
        """Internal helper to load all built-in PromptTemplate definitions."""
        builders = [
            self._build_requirement_template,
            self._build_doctype_template,
            self._build_workspace_template,
            self._build_report_template,
            self._build_dashboard_template,
            self._build_validation_template,
            self._build_repair_template,
            self._build_print_format_template,
            self._build_webform_template,
            self._build_api_template,
            self._build_fixture_template,
        ]
        for builder in builders:
            t = builder()
            self._templates[t.name.strip().lower()] = t

    def _build_requirement_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="requirement_analysis",
            description="Analyzes requirements to structure them into modules and DocTypes.",
            category="Analysis",
            version="1.0.0",
            system_prompt="You are a Frappe analyst. Analyze requirements and structure them.",
            user_prompt="Analyze the following requirements: {prompt}",
            required_variables=["prompt"],
            metadata={"stage": "planning"}
        )

    def _build_doctype_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="doctype_generation",
            description="Generates DocType JSON specifications for Frappe framework.",
            category="Generation",
            version="1.0.0",
            system_prompt="You generate JSON configuration files for Frappe DocTypes in {app_name}.",
            user_prompt="Generate DocType details for {doctype_name} with fields: {fields}.",
            required_variables=["app_name", "doctype_name", "fields"],
            metadata={"stage": "generation"}
        )

    def _build_workspace_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="workspace_generation",
            description="Generates standard Frappe workspace configurations.",
            category="Generation",
            version="1.0.0",
            system_prompt="You are a workspace config generator for Frappe application {app_name}.",
            user_prompt="Configure workspace: {workspace_name}.",
            required_variables=["app_name", "workspace_name"],
            metadata={"stage": "generation"}
        )

    def _build_report_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="report_generation",
            description="Generates custom SQL/Script report configurations.",
            category="Generation",
            version="1.0.0",
            system_prompt="You generate custom reports in Frappe app {app_name}.",
            user_prompt="Generate SQL/Script report details for {report_name} using query: {query}.",
            required_variables=["app_name", "report_name", "query"],
            metadata={"stage": "generation"}
        )

    def _build_dashboard_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="dashboard_generation",
            description="Generates dashboard and card widgets definitions.",
            category="Generation",
            version="1.0.0",
            system_prompt="You generate standard Frappe Dashboard settings for app {app_name}.",
            user_prompt="Create dashboard details for {dashboard_name}.",
            required_variables=["app_name", "dashboard_name"],
            metadata={"stage": "generation"}
        )

    def _build_validation_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="validation",
            description="Validates code syntax and Frappe API compliance.",
            category="Validation",
            version="1.0.0",
            system_prompt="You perform validation checks on the supplied rules.",
            user_prompt="Validate python code:\n{code}\nAgainst rules:\n{rules}",
            required_variables=["code", "rules"],
            metadata={"stage": "validation"}
        )

    def _build_repair_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="repair",
            description="Applies self-healing to fix py/js files.",
            category="Self-Healing",
            version="1.0.0",
            system_prompt="You are a self-healing engine. Fix code based on error traceback.",
            user_prompt="Fix error: {error} in code:\n{code}",
            required_variables=["code", "error"],
            metadata={"stage": "repair"}
        )

    def _build_print_format_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="print_format_generation",
            description="Generates HTML templates for print formatting.",
            category="Generation",
            version="1.0.0",
            system_prompt="You generate HTML print formats for DocType {doctype}.",
            user_prompt="Create format named {format_name}.",
            required_variables=["doctype", "format_name"],
            metadata={"stage": "generation"}
        )

    def _build_webform_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="webform_generation",
            description="Generates standard HTML forms for web interfaces.",
            category="Generation",
            version="1.0.0",
            system_prompt="You are a web form builder for DocType {doctype}.",
            user_prompt="Create web form: {form_name}.",
            required_variables=["doctype", "form_name"],
            metadata={"stage": "generation"}
        )

    def _build_api_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="api_generation",
            description="Generates whitelisted REST API endpoints.",
            category="Generation",
            version="1.0.0",
            system_prompt="You write whitelisted python API endpoints in module {module}.",
            user_prompt="Create API function: {function_name}.",
            required_variables=["module", "function_name"],
            metadata={"stage": "generation"}
        )

    def _build_fixture_template(self) -> PromptTemplate:
        return PromptTemplate(
            name="fixture_generation",
            description="Generates JSON files for exporting database fixtures.",
            category="Generation",
            version="1.0.0",
            system_prompt="You are a Frappe database fixtures generator.",
            user_prompt="Export initial custom records for DocType: {doctype_name}.",
            required_variables=["doctype_name"],
            metadata={"stage": "generation"}
        )
