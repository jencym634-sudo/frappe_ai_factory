# -*- coding: utf-8 -*-
"""
PrintFormatGenerator module.
Converts RequirementAnalysis print format specifications into Frappe Print Format JSON definitions.
"""

import json
from typing import Any, Dict, List

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.print_format_generator_exceptions import (
    PrintFormatGenerationError,
    PrintFormatValidationError,
)
from ai_app_factory.generators.print_format_generator_models import GeneratedPrintFormat


_TEMPLATE_NAME = "print_format_generation"
_REQUIRED_FIELDS = {"name", "doctype"}


class PrintFormatGenerator:
    """
    Converts each print format specification from a RequirementAnalysis into a
    Frappe-compatible Print Format JSON definition.

    Responsibilities:
    - Iterate print format specs from RequirementAnalysis.
    - Render prompts via PromptTemplateEngine.
    - Execute AI generation via AIExecutor.
    - Parse and validate generated JSON.
    - Return typed GeneratedPrintFormat instances.

    Contains no provider creation, requirement analysis, or HTTP logic.
    """

    def __init__(
        self,
        prompt_engine: PromptTemplateEngine,
        ai_executor: AIExecutor,
    ) -> None:
        """
        Initializes the PrintFormatGenerator with its required collaborators.

        Args:
            prompt_engine (PromptTemplateEngine): Engine for rendering prompt templates.
            ai_executor (AIExecutor): Executor for dispatching AI generation requests.
        """
        self._prompt_engine = prompt_engine
        self._ai_executor = ai_executor

    def generate(self, analysis: RequirementAnalysis) -> List[GeneratedPrintFormat]:
        """
        Generates Frappe Print Format definitions for every print format in the analysis.

        Args:
            analysis (RequirementAnalysis): Structured application specification.

        Returns:
            List[GeneratedPrintFormat]: One entry per print format specification.

        Raises:
            PrintFormatValidationError: If input type or a generated definition is structurally invalid.
            PrintFormatGenerationError: If any rendering or AI execution step fails.
        """
        if not isinstance(analysis, RequirementAnalysis):
            raise PrintFormatValidationError(
                "analysis must be a RequirementAnalysis instance."
            )

        print_formats = analysis.print_formats
        if not isinstance(print_formats, list):
            raise PrintFormatValidationError(
                "print_formats section must be a list."
            )

        results: List[GeneratedPrintFormat] = []
        for spec in print_formats:
            results.append(self._generate_single(spec, analysis))
        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_single(
        self,
        spec: Dict[str, Any],
        analysis: RequirementAnalysis,
    ) -> GeneratedPrintFormat:
        """Generates a single Frappe Print Format from a spec dictionary."""
        format_name = self._extract_name(spec)
        doctype = self._extract_doctype(spec)

        rendered_request = self._render_template(
            doctype=doctype,
            format_name=format_name,
        )
        response = self._execute(rendered_request, format_name)
        json_definition = self._parse_response(response, format_name)
        self._validate_definition(json_definition, format_name)
        return self._build_result(
            format_name=format_name,
            doctype=doctype,
            json_definition=json_definition,
            spec=spec,
        )

    def _extract_name(self, spec: Dict[str, Any]) -> str:
        """Extracts and validates the format name from the spec."""
        name = spec.get("name", "")
        if not isinstance(name, str) or not name.strip():
            raise PrintFormatValidationError(
                f"Print Format spec is missing a valid 'name' field: {spec}"
            )
        return name.strip()

    def _extract_doctype(self, spec: Dict[str, Any]) -> str:
        """Extracts and validates the doctype name from the spec."""
        doctype = spec.get("doctype", "")
        if not isinstance(doctype, str) or not doctype.strip():
            raise PrintFormatValidationError(
                f"Print Format spec is missing a valid 'doctype' field: {spec}"
            )
        return doctype.strip()

    def _render_template(self, doctype: str, format_name: str) -> AIRequest:
        """
        Renders the print_format_generation template into an AIRequest.

        Raises:
            PrintFormatGenerationError: If template rendering fails.
        """
        variables = {
            "doctype": doctype,
            "format_name": format_name,
        }
        try:
            return self._prompt_engine.render(_TEMPLATE_NAME, variables)
        except Exception as exc:
            raise PrintFormatGenerationError(
                f"Template rendering failed for print format '{format_name}': {exc}"
            ) from exc

    def _execute(self, request: AIRequest, format_name: str) -> AIResponse:
        """
        Executes an AIRequest through the AIExecutor.

        Raises:
            PrintFormatGenerationError: If AI execution fails.
        """
        try:
            return self._ai_executor.execute(request)
        except Exception as exc:
            raise PrintFormatGenerationError(
                f"AI execution failed for print format '{format_name}': {exc}"
            ) from exc

    def _parse_response(self, response: AIResponse, format_name: str) -> Dict[str, Any]:
        """
        Parses the AI response into a Print Format JSON definition dict.

        Supports structured_content and text JSON (with optional Markdown fences).

        Raises:
            PrintFormatGenerationError: If content is empty, not valid JSON, or not a dict.
        """
        if response.structured_content and isinstance(response.structured_content, dict):
            return response.structured_content

        content = response.content
        if not content or not content.strip():
            raise PrintFormatGenerationError(
                f"Empty AI response for print format '{format_name}'."
            )

        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            stripped = "\n".join(lines[1:-1]) if len(lines) > 2 else stripped

        try:
            result = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise PrintFormatGenerationError(
                f"AI response for print format '{format_name}' is not valid JSON: {exc}"
            ) from exc

        if not isinstance(result, dict):
            raise PrintFormatGenerationError(
                f"AI response for print format '{format_name}' is not a JSON object."
            )
        return result

    def _validate_definition(
        self, definition: Dict[str, Any], format_name: str
    ) -> None:
        """
        Validates required fields in the generated definition.

        Raises:
            PrintFormatValidationError: If any required field is missing.
        """
        missing = _REQUIRED_FIELDS - set(definition.keys())
        if missing:
            raise PrintFormatValidationError(
                f"Generated print format '{format_name}' is missing required fields: {missing}"
            )

    def _build_result(
        self,
        format_name: str,
        doctype: str,
        json_definition: Dict[str, Any],
        spec: Dict[str, Any],
    ) -> GeneratedPrintFormat:
        """Constructs a GeneratedPrintFormat from the validated definition."""
        html: str = json_definition.get("html", "")
        return GeneratedPrintFormat(
            name=format_name,
            doctype=doctype,
            json_definition=json_definition,
            html=html,
            metadata={
                "original_spec": spec,
                "has_custom_html": bool(html),
            },
        )
