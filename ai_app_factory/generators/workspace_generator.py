# -*- coding: utf-8 -*-
"""
WorkspaceGenerator module.
Converts RequirementAnalysis workspace specifications into Frappe Workspace JSON definitions.
"""

import json
from typing import Any, Dict, List

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.workspace_generator_exceptions import (
    WorkspaceGenerationError,
    WorkspaceValidationError,
)
from ai_app_factory.generators.workspace_generator_models import GeneratedWorkspace


_TEMPLATE_NAME = "workspace_generation"
_REQUIRED_WORKSPACE_FIELDS = {"name", "label"}
_LIST_FIELDS = ("charts", "shortcuts", "links")


class WorkspaceGenerator:
    """
    Converts each workspace specification from a RequirementAnalysis into a
    Frappe-compatible Workspace JSON definition.

    Responsibilities:
    - Iterate workspace specs from RequirementAnalysis.
    - Render prompts via PromptTemplateEngine.
    - Execute AI generation via AIExecutor.
    - Parse and validate generated JSON.
    - Return typed GeneratedWorkspace instances.

    Contains no provider creation, requirement analysis, or HTTP logic.
    """

    def __init__(
        self,
        prompt_engine: PromptTemplateEngine,
        ai_executor: AIExecutor,
    ) -> None:
        """
        Initializes the WorkspaceGenerator with its required collaborators.

        Args:
            prompt_engine (PromptTemplateEngine): Engine for rendering prompt templates.
            ai_executor (AIExecutor): Executor for dispatching AI generation requests.
        """
        self._prompt_engine = prompt_engine
        self._ai_executor = ai_executor

    def generate(self, analysis: RequirementAnalysis) -> List[GeneratedWorkspace]:
        """
        Generates Frappe Workspace definitions for every workspace in the analysis.

        Args:
            analysis (RequirementAnalysis): Structured application specification.

        Returns:
            List[GeneratedWorkspace]: One entry per workspace specification.

        Raises:
            WorkspaceValidationError: If input type or a definition is structurally invalid.
            WorkspaceGenerationError: If any rendering or AI execution step fails.
        """
        if not isinstance(analysis, RequirementAnalysis):
            raise WorkspaceValidationError(
                "analysis must be a RequirementAnalysis instance."
            )

        results: List[GeneratedWorkspace] = []
        for workspace_spec in analysis.workspaces:
            results.append(self._generate_single(workspace_spec, analysis))
        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_single(
        self,
        workspace_spec: Dict[str, Any],
        analysis: RequirementAnalysis,
    ) -> GeneratedWorkspace:
        """Generates a single Frappe Workspace from a spec dictionary."""
        workspace_name = self._extract_name(workspace_spec)
        shortcuts_repr = self._extract_shortcuts(workspace_spec)

        rendered_request = self._render_template(
            app_name=analysis.application_name,
            workspace_name=workspace_name,
        )
        response = self._execute(rendered_request, workspace_name)
        json_definition = self._parse_response(response, workspace_name)
        self._validate_definition(json_definition, workspace_name)
        return self._build_result(
            workspace_name=workspace_name,
            json_definition=json_definition,
            spec=workspace_spec,
        )

    def _extract_name(self, workspace_spec: Dict[str, Any]) -> str:
        """Extracts and validates the workspace name from the spec."""
        name = workspace_spec.get("name", "")
        if not isinstance(name, str) or not name.strip():
            raise WorkspaceValidationError(
                f"Workspace spec is missing a valid 'name' field: {workspace_spec}"
            )
        return name.strip()

    def _extract_shortcuts(self, workspace_spec: Dict[str, Any]) -> str:
        """Extracts the shortcuts list from the spec as a JSON string for templating."""
        shortcuts = workspace_spec.get("shortcuts", [])
        if isinstance(shortcuts, list):
            return json.dumps(shortcuts)
        return str(shortcuts)

    def _render_template(self, app_name: str, workspace_name: str) -> AIRequest:
        """
        Renders the workspace_generation template into an AIRequest.

        Raises:
            WorkspaceGenerationError: If template rendering fails.
        """
        variables = {
            "app_name": app_name,
            "workspace_name": workspace_name,
        }
        try:
            return self._prompt_engine.render(_TEMPLATE_NAME, variables)
        except Exception as exc:
            raise WorkspaceGenerationError(
                f"Template rendering failed for workspace '{workspace_name}': {exc}"
            ) from exc

    def _execute(self, request: AIRequest, workspace_name: str) -> AIResponse:
        """
        Executes an AIRequest through the AIExecutor.

        Raises:
            WorkspaceGenerationError: If AI execution fails.
        """
        try:
            return self._ai_executor.execute(request)
        except Exception as exc:
            raise WorkspaceGenerationError(
                f"AI execution failed for workspace '{workspace_name}': {exc}"
            ) from exc

    def _parse_response(self, response: AIResponse, workspace_name: str) -> Dict[str, Any]:
        """
        Parses the AI response into a Workspace JSON definition dict.

        Supports structured_content and text JSON (with optional Markdown fences).

        Raises:
            WorkspaceGenerationError: If content is empty, not valid JSON, or not a dict.
        """
        if response.structured_content and isinstance(response.structured_content, dict):
            return response.structured_content

        content = response.content
        if not content or not content.strip():
            raise WorkspaceGenerationError(
                f"Empty AI response for workspace '{workspace_name}'."
            )

        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            stripped = "\n".join(lines[1:-1]) if len(lines) > 2 else stripped

        try:
            result = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise WorkspaceGenerationError(
                f"AI response for workspace '{workspace_name}' is not valid JSON: {exc}"
            ) from exc

        if not isinstance(result, dict):
            raise WorkspaceGenerationError(
                f"AI response for workspace '{workspace_name}' is not a JSON object."
            )
        return result

    def _validate_definition(
        self, definition: Dict[str, Any], workspace_name: str
    ) -> None:
        """
        Validates required fields and list-field types in the generated definition.

        Raises:
            WorkspaceValidationError: If any required field is missing or mistyped.
        """
        missing = _REQUIRED_WORKSPACE_FIELDS - set(definition.keys())
        if missing:
            raise WorkspaceValidationError(
                f"Generated workspace '{workspace_name}' is missing required fields: {missing}"
            )

        for list_field in _LIST_FIELDS:
            value = definition.get(list_field, [])
            if not isinstance(value, list):
                raise WorkspaceValidationError(
                    f"Workspace '{workspace_name}': '{list_field}' must be a list, "
                    f"got {type(value).__name__}."
                )
            if value and not all(isinstance(item, dict) for item in value):
                raise WorkspaceValidationError(
                    f"Workspace '{workspace_name}': '{list_field}' must contain only dicts."
                )

    def _build_result(
        self,
        workspace_name: str,
        json_definition: Dict[str, Any],
        spec: Dict[str, Any],
    ) -> GeneratedWorkspace:
        """Constructs a GeneratedWorkspace from the validated definition."""
        charts: List[Dict[str, Any]] = json_definition.get("charts", [])
        shortcuts: List[Dict[str, Any]] = json_definition.get("shortcuts", [])
        links: List[Dict[str, Any]] = json_definition.get("links", [])
        label: str = json_definition.get("label", workspace_name)

        return GeneratedWorkspace(
            name=workspace_name,
            label=label,
            json_definition=json_definition,
            charts=charts,
            shortcuts=shortcuts,
            links=links,
            metadata={
                "original_spec": spec,
                "shortcut_count": len(shortcuts),
                "chart_count": len(charts),
                "link_count": len(links),
            },
        )
