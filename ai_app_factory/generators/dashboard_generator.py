# -*- coding: utf-8 -*-
"""
DashboardGenerator module.
Converts RequirementAnalysis dashboard specifications into Frappe Dashboard JSON definitions.
"""

import json
from typing import Any, Dict, List

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.dashboard_generator_exceptions import (
    DashboardGenerationError,
    DashboardValidationError,
)
from ai_app_factory.generators.dashboard_generator_models import GeneratedDashboard


_TEMPLATE_NAME = "dashboard_generation"
_REQUIRED_DASHBOARD_FIELDS = {"name", "title"}
_LIST_FIELDS = ("charts", "cards", "number_cards")


class DashboardGenerator:
    """
    Converts each dashboard specification from a RequirementAnalysis into a
    Frappe-compatible Dashboard JSON definition.

    Responsibilities:
    - Iterate dashboard specs from RequirementAnalysis.
    - Render prompts via PromptTemplateEngine.
    - Execute AI generation via AIExecutor.
    - Parse and validate generated JSON.
    - Return typed GeneratedDashboard instances.

    Contains no provider creation, requirement analysis, or HTTP logic.
    """

    def __init__(
        self,
        prompt_engine: PromptTemplateEngine,
        ai_executor: AIExecutor,
    ) -> None:
        """
        Initializes the DashboardGenerator with its required collaborators.

        Args:
            prompt_engine (PromptTemplateEngine): Engine for rendering prompt templates.
            ai_executor (AIExecutor): Executor for dispatching AI generation requests.
        """
        self._prompt_engine = prompt_engine
        self._ai_executor = ai_executor

    def generate(self, analysis: RequirementAnalysis) -> List[GeneratedDashboard]:
        """
        Generates Frappe Dashboard definitions for every dashboard in the analysis.

        Args:
            analysis (RequirementAnalysis): Structured application specification.

        Returns:
            List[GeneratedDashboard]: One entry per dashboard specification.

        Raises:
            DashboardValidationError: If input type or a generated definition is structurally invalid.
            DashboardGenerationError: If any rendering or AI execution step fails.
        """
        if not isinstance(analysis, RequirementAnalysis):
            raise DashboardValidationError(
                "analysis must be a RequirementAnalysis instance."
            )

        results: List[GeneratedDashboard] = []
        for dashboard_spec in analysis.dashboards:
            results.append(self._generate_single(dashboard_spec, analysis))
        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_single(
        self,
        dashboard_spec: Dict[str, Any],
        analysis: RequirementAnalysis,
    ) -> GeneratedDashboard:
        """Generates a single Frappe Dashboard from a spec dictionary."""
        dashboard_name = self._extract_name(dashboard_spec)
        charts_repr = self._extract_charts(dashboard_spec)

        rendered_request = self._render_template(
            app_name=analysis.application_name,
            dashboard_name=dashboard_name,
            charts=charts_repr,
        )
        response = self._execute(rendered_request, dashboard_name)
        json_definition = self._parse_response(response, dashboard_name)
        self._validate_definition(json_definition, dashboard_name)
        return self._build_result(
            dashboard_name=dashboard_name,
            json_definition=json_definition,
            spec=dashboard_spec,
        )

    def _extract_name(self, dashboard_spec: Dict[str, Any]) -> str:
        """Extracts and validates the dashboard name from the spec."""
        name = dashboard_spec.get("name", "")
        if not isinstance(name, str) or not name.strip():
            raise DashboardValidationError(
                f"Dashboard spec is missing a valid 'name' field: {dashboard_spec}"
            )
        return name.strip()

    def _extract_charts(self, dashboard_spec: Dict[str, Any]) -> str:
        """Extracts the charts list from the spec as a JSON string for templating."""
        charts = dashboard_spec.get("charts", [])
        if isinstance(charts, list):
            return json.dumps(charts)
        return str(charts)

    def _render_template(
        self, app_name: str, dashboard_name: str, charts: str
    ) -> AIRequest:
        """
        Renders the dashboard_generation template into an AIRequest.

        Raises:
            DashboardGenerationError: If template rendering fails.
        """
        variables = {
            "app_name": app_name,
            "dashboard_name": dashboard_name,
            "charts": charts,
        }
        try:
            return self._prompt_engine.render(_TEMPLATE_NAME, variables)
        except Exception as exc:
            raise DashboardGenerationError(
                f"Template rendering failed for dashboard '{dashboard_name}': {exc}"
            ) from exc

    def _execute(self, request: AIRequest, dashboard_name: str) -> AIResponse:
        """
        Executes an AIRequest through the AIExecutor.

        Raises:
            DashboardGenerationError: If AI execution fails.
        """
        try:
            return self._ai_executor.execute(request)
        except Exception as exc:
            raise DashboardGenerationError(
                f"AI execution failed for dashboard '{dashboard_name}': {exc}"
            ) from exc

    def _parse_response(self, response: AIResponse, dashboard_name: str) -> Dict[str, Any]:
        """
        Parses the AI response into a Dashboard JSON definition dict.

        Supports structured_content and text JSON (with optional Markdown fences).

        Raises:
            DashboardGenerationError: If content is empty, not valid JSON, or not a dict.
        """
        if response.structured_content and isinstance(response.structured_content, dict):
            return response.structured_content

        content = response.content
        if not content or not content.strip():
            raise DashboardGenerationError(
                f"Empty AI response for dashboard '{dashboard_name}'."
            )

        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            stripped = "\n".join(lines[1:-1]) if len(lines) > 2 else stripped

        try:
            result = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise DashboardGenerationError(
                f"AI response for dashboard '{dashboard_name}' is not valid JSON: {exc}"
            ) from exc

        if not isinstance(result, dict):
            raise DashboardGenerationError(
                f"AI response for dashboard '{dashboard_name}' is not a JSON object."
            )
        return result

    def _validate_definition(
        self, definition: Dict[str, Any], dashboard_name: str
    ) -> None:
        """
        Validates required fields and list-field types in the generated definition.

        Raises:
            DashboardValidationError: If any required field is missing or mistyped.
        """
        missing = _REQUIRED_DASHBOARD_FIELDS - set(definition.keys())
        if missing:
            raise DashboardValidationError(
                f"Generated dashboard '{dashboard_name}' is missing required fields: {missing}"
            )

        for list_field in _LIST_FIELDS:
            value = definition.get(list_field, [])
            if not isinstance(value, list):
                raise DashboardValidationError(
                    f"Dashboard '{dashboard_name}': '{list_field}' must be a list, "
                    f"got {type(value).__name__}."
                )
            if value and not all(isinstance(item, dict) for item in value):
                raise DashboardValidationError(
                    f"Dashboard '{dashboard_name}': '{list_field}' must contain only dicts."
                )

    def _build_result(
        self,
        dashboard_name: str,
        json_definition: Dict[str, Any],
        spec: Dict[str, Any],
    ) -> GeneratedDashboard:
        """Constructs a GeneratedDashboard from the validated definition."""
        charts: List[Dict[str, Any]] = json_definition.get("charts", [])
        cards: List[Dict[str, Any]] = json_definition.get("cards", [])
        number_cards: List[Dict[str, Any]] = json_definition.get("number_cards", [])
        title: str = json_definition.get("title", dashboard_name)

        return GeneratedDashboard(
            name=dashboard_name,
            title=title,
            json_definition=json_definition,
            charts=charts,
            cards=cards,
            number_cards=number_cards,
            metadata={
                "original_spec": spec,
                "chart_count": len(charts),
                "card_count": len(cards),
                "number_card_count": len(number_cards),
            },
        )
