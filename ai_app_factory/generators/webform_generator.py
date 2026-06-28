# -*- coding: utf-8 -*-
"""
WebFormGenerator module.
Converts RequirementAnalysis web form specifications into Frappe Web Form JSON definitions.
"""

import json
from typing import Any, Dict, List

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.webform_generator_exceptions import (
    WebFormGenerationError,
    WebFormValidationError,
)
from ai_app_factory.generators.webform_generator_models import GeneratedWebForm


_TEMPLATE_NAME = "webform_generation"
_REQUIRED_FIELDS = {"name", "doctype"}
_LIST_FIELDS = ("fields",)


class WebFormGenerator:
    """
    Converts each web form specification from a RequirementAnalysis into a
    Frappe-compatible Web Form JSON definition.

    Responsibilities:
    - Iterate web form specs from RequirementAnalysis.
    - Render prompts via PromptTemplateEngine.
    - Execute AI generation via AIExecutor.
    - Parse and validate generated JSON.
    - Return typed GeneratedWebForm instances.

    Contains no provider creation, requirement analysis, or HTTP logic.
    """

    def __init__(
        self,
        prompt_engine: PromptTemplateEngine,
        ai_executor: AIExecutor,
    ) -> None:
        """
        Initializes the WebFormGenerator with its required collaborators.

        Args:
            prompt_engine (PromptTemplateEngine): Engine for rendering prompt templates.
            ai_executor (AIExecutor): Executor for dispatching AI generation requests.
        """
        self._prompt_engine = prompt_engine
        self._ai_executor = ai_executor

    def generate(self, analysis: RequirementAnalysis) -> List[GeneratedWebForm]:
        """
        Generates Frappe Web Form definitions for every web form in the analysis.

        Args:
            analysis (RequirementAnalysis): Structured application specification.

        Returns:
            List[GeneratedWebForm]: One entry per web form specification.

        Raises:
            WebFormValidationError: If input type or a generated definition is structurally invalid.
            WebFormGenerationError: If any rendering or AI execution step fails.
        """
        if not isinstance(analysis, RequirementAnalysis):
            raise WebFormValidationError(
                "analysis must be a RequirementAnalysis instance."
            )

        webforms = analysis.webforms
        if not isinstance(webforms, list):
            raise WebFormValidationError(
                "webforms section must be a list."
            )

        results: List[GeneratedWebForm] = []
        for spec in webforms:
            results.append(self._generate_single(spec, analysis))
        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_single(
        self,
        spec: Dict[str, Any],
        analysis: RequirementAnalysis,
    ) -> GeneratedWebForm:
        """Generates a single Frappe Web Form from a spec dictionary."""
        form_name = self._extract_name(spec)
        doctype = self._extract_doctype(spec)

        rendered_request = self._render_template(
            doctype=doctype,
            form_name=form_name,
        )
        response = self._execute(rendered_request, form_name)
        json_definition = self._parse_response(response, form_name)
        self._validate_definition(json_definition, form_name)
        return self._build_result(
            form_name=form_name,
            doctype=doctype,
            json_definition=json_definition,
            spec=spec,
        )

    def _extract_name(self, spec: Dict[str, Any]) -> str:
        """Extracts and validates the web form name from the spec."""
        name = spec.get("name", "")
        if not isinstance(name, str) or not name.strip():
            raise WebFormValidationError(
                f"Web Form spec is missing a valid 'name' field: {spec}"
            )
        return name.strip()

    def _extract_doctype(self, spec: Dict[str, Any]) -> str:
        """Extracts and validates the doctype name from the spec."""
        doctype = spec.get("doctype", "")
        if not isinstance(doctype, str) or not doctype.strip():
            raise WebFormValidationError(
                f"Web Form spec is missing a valid 'doctype' field: {spec}"
            )
        return doctype.strip()

    def _render_template(self, doctype: str, form_name: str) -> AIRequest:
        """
        Renders the webform_generation template into an AIRequest.

        Raises:
            WebFormGenerationError: If template rendering fails.
        """
        variables = {
            "doctype": doctype,
            "form_name": form_name,
        }
        try:
            return self._prompt_engine.render(_TEMPLATE_NAME, variables)
        except Exception as exc:
            raise WebFormGenerationError(
                f"Template rendering failed for web form '{form_name}': {exc}"
            ) from exc

    def _execute(self, request: AIRequest, form_name: str) -> AIResponse:
        """
        Executes an AIRequest through the AIExecutor.

        Raises:
            WebFormGenerationError: If AI execution fails.
        """
        try:
            return self._ai_executor.execute(request)
        except Exception as exc:
            raise WebFormGenerationError(
                f"AI execution failed for web form '{form_name}': {exc}"
            ) from exc

    def _parse_response(self, response: AIResponse, form_name: str) -> Dict[str, Any]:
        """
        Parses the AI response into a Web Form JSON definition dict.

        Supports structured_content and text JSON (with optional Markdown fences).

        Raises:
            WebFormGenerationError: If content is empty, not valid JSON, or not a dict.
        """
        if response.structured_content and isinstance(response.structured_content, dict):
            return response.structured_content

        content = response.content
        if not content or not content.strip():
            raise WebFormGenerationError(
                f"Empty AI response for web form '{form_name}'."
            )

        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            stripped = "\n".join(lines[1:-1]) if len(lines) > 2 else stripped

        try:
            result = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise WebFormGenerationError(
                f"AI response for web form '{form_name}' is not valid JSON: {exc}"
            ) from exc

        if not isinstance(result, dict):
            raise WebFormGenerationError(
                f"AI response for web form '{form_name}' is not a JSON object."
            )
        return result

    def _validate_definition(
        self, definition: Dict[str, Any], form_name: str
    ) -> None:
        """
        Validates required fields and list-field types in the generated definition.

        Raises:
            WebFormValidationError: If any required field is missing or mistyped.
        """
        missing = _REQUIRED_FIELDS - set(definition.keys())
        if missing:
            raise WebFormValidationError(
                f"Generated web form '{form_name}' is missing required fields: {missing}"
            )

        for list_field in _LIST_FIELDS:
            value = definition.get(list_field, [])
            if not isinstance(value, list):
                raise WebFormValidationError(
                    f"Web Form '{form_name}': '{list_field}' must be a list, "
                    f"got {type(value).__name__}."
                )
            if value and not all(isinstance(item, dict) for item in value):
                raise WebFormValidationError(
                    f"Web Form '{form_name}': '{list_field}' must contain only dicts."
                )

    def _build_result(
        self,
        form_name: str,
        doctype: str,
        json_definition: Dict[str, Any],
        spec: Dict[str, Any],
    ) -> GeneratedWebForm:
        """Constructs a GeneratedWebForm from the validated definition."""
        fields: List[Dict[str, Any]] = json_definition.get("fields", [])
        title: str = json_definition.get("title", form_name)
        success_message: str = json_definition.get("success_message", "")

        return GeneratedWebForm(
            name=form_name,
            doctype=doctype,
            json_definition=json_definition,
            title=title,
            fields=fields,
            success_message=success_message,
            metadata={
                "original_spec": spec,
                "field_count": len(fields),
                "has_success_message": bool(success_message),
            },
        )
