# -*- coding: utf-8 -*-
"""
ReportGenerator module.
Converts RequirementAnalysis report specifications into Frappe Report JSON definitions.
"""

import json
from typing import Any, Dict, List

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.report_generator_exceptions import (
    ReportGenerationError,
    ReportValidationError,
)
from ai_app_factory.generators.report_generator_models import GeneratedReport


_TEMPLATE_NAME = "report_generation"
_REQUIRED_REPORT_FIELDS = {"name", "report_type"}
_LIST_FIELDS = ("columns", "filters")
_VALID_REPORT_TYPES = {
    "Query Report",
    "Script Report",
    "Report Builder",
    "Custom Report",
}


class ReportGenerator:
    """
    Converts each report specification from a RequirementAnalysis into a
    Frappe-compatible Report JSON definition.

    Responsibilities:
    - Iterate report specs from RequirementAnalysis.
    - Render prompts via PromptTemplateEngine.
    - Execute AI generation via AIExecutor.
    - Parse and validate generated JSON.
    - Return typed GeneratedReport instances.

    Contains no provider creation, requirement analysis, or HTTP logic.
    """

    def __init__(
        self,
        prompt_engine: PromptTemplateEngine,
        ai_executor: AIExecutor,
    ) -> None:
        """
        Initializes the ReportGenerator with its required collaborators.

        Args:
            prompt_engine (PromptTemplateEngine): Engine for rendering prompt templates.
            ai_executor (AIExecutor): Executor for dispatching AI generation requests.
        """
        self._prompt_engine = prompt_engine
        self._ai_executor = ai_executor

    def generate(self, analysis: RequirementAnalysis) -> List[GeneratedReport]:
        """
        Generates Frappe Report definitions for every report in the analysis.

        Args:
            analysis (RequirementAnalysis): Structured application specification.

        Returns:
            List[GeneratedReport]: One entry per report specification.

        Raises:
            ReportValidationError: If input type or a generated definition is structurally invalid.
            ReportGenerationError: If any rendering or AI execution step fails.
        """
        if not isinstance(analysis, RequirementAnalysis):
            raise ReportValidationError(
                "analysis must be a RequirementAnalysis instance."
            )

        results: List[GeneratedReport] = []
        for report_spec in analysis.reports:
            results.append(self._generate_single(report_spec, analysis))
        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_single(
        self,
        report_spec: Dict[str, Any],
        analysis: RequirementAnalysis,
    ) -> GeneratedReport:
        """Generates a single Frappe Report from a spec dictionary."""
        report_name = self._extract_name(report_spec)
        query_repr = self._extract_query(report_spec)

        rendered_request = self._render_template(
            app_name=analysis.application_name,
            report_name=report_name,
            query=query_repr,
        )
        response = self._execute(rendered_request, report_name)
        json_definition = self._parse_response(response, report_name)
        self._validate_definition(json_definition, report_name)
        return self._build_result(
            report_name=report_name,
            json_definition=json_definition,
            spec=report_spec,
        )

    def _extract_name(self, report_spec: Dict[str, Any]) -> str:
        """Extracts and validates the report name from the spec."""
        name = report_spec.get("name", "")
        if not isinstance(name, str) or not name.strip():
            raise ReportValidationError(
                f"Report spec is missing a valid 'name' field: {report_spec}"
            )
        return name.strip()

    def _extract_query(self, report_spec: Dict[str, Any]) -> str:
        """Extracts the SQL query from the spec, or returns a sensible default."""
        query = report_spec.get("query", "")
        return query if isinstance(query, str) else ""

    def _render_template(
        self, app_name: str, report_name: str, query: str
    ) -> AIRequest:
        """
        Renders the report_generation template into an AIRequest.

        Raises:
            ReportGenerationError: If template rendering fails.
        """
        variables = {
            "app_name": app_name,
            "report_name": report_name,
            "query": query,
        }
        try:
            return self._prompt_engine.render(_TEMPLATE_NAME, variables)
        except Exception as exc:
            raise ReportGenerationError(
                f"Template rendering failed for report '{report_name}': {exc}"
            ) from exc

    def _execute(self, request: AIRequest, report_name: str) -> AIResponse:
        """
        Executes an AIRequest through the AIExecutor.

        Raises:
            ReportGenerationError: If AI execution fails.
        """
        try:
            return self._ai_executor.execute(request)
        except Exception as exc:
            raise ReportGenerationError(
                f"AI execution failed for report '{report_name}': {exc}"
            ) from exc

    def _parse_response(self, response: AIResponse, report_name: str) -> Dict[str, Any]:
        """
        Parses the AI response into a Report JSON definition dict.

        Supports structured_content and text JSON (with optional Markdown fences).

        Raises:
            ReportGenerationError: If content is empty, not valid JSON, or not a dict.
        """
        if response.structured_content and isinstance(response.structured_content, dict):
            return response.structured_content

        content = response.content
        if not content or not content.strip():
            raise ReportGenerationError(
                f"Empty AI response for report '{report_name}'."
            )

        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            stripped = "\n".join(lines[1:-1]) if len(lines) > 2 else stripped

        try:
            result = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ReportGenerationError(
                f"AI response for report '{report_name}' is not valid JSON: {exc}"
            ) from exc

        if not isinstance(result, dict):
            raise ReportGenerationError(
                f"AI response for report '{report_name}' is not a JSON object."
            )
        return result

    def _validate_definition(
        self, definition: Dict[str, Any], report_name: str
    ) -> None:
        """
        Validates required fields and list-field types in the generated definition.

        Raises:
            ReportValidationError: If any required field is missing or mistyped.
        """
        missing = _REQUIRED_REPORT_FIELDS - set(definition.keys())
        if missing:
            raise ReportValidationError(
                f"Generated report '{report_name}' is missing required fields: {missing}"
            )

        for list_field in _LIST_FIELDS:
            value = definition.get(list_field, [])
            if not isinstance(value, list):
                raise ReportValidationError(
                    f"Report '{report_name}': '{list_field}' must be a list, "
                    f"got {type(value).__name__}."
                )
            if value and not all(isinstance(item, dict) for item in value):
                raise ReportValidationError(
                    f"Report '{report_name}': '{list_field}' must contain only dicts."
                )

    def _build_result(
        self,
        report_name: str,
        json_definition: Dict[str, Any],
        spec: Dict[str, Any],
    ) -> GeneratedReport:
        """Constructs a GeneratedReport from the validated definition."""
        columns: List[Dict[str, Any]] = json_definition.get("columns", [])
        filters: List[Dict[str, Any]] = json_definition.get("filters", [])
        query: str = json_definition.get("query", spec.get("query", ""))
        report_type: str = json_definition.get("report_type", "Query Report")

        return GeneratedReport(
            name=report_name,
            report_type=report_type,
            json_definition=json_definition,
            columns=columns,
            filters=filters,
            query=query,
            metadata={
                "original_spec": spec,
                "column_count": len(columns),
                "filter_count": len(filters),
            },
        )
