# -*- coding: utf-8 -*-
"""
DocTypeGenerator module.
Converts RequirementAnalysis output into production-ready Frappe DocType definitions.
"""

import json
from typing import Any, Dict, List, Optional

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.doctype_generator_exceptions import (
    DocTypeGenerationError,
    DocTypeValidationError,
)
from ai_app_factory.generators.doctype_generator_models import GeneratedDocType


# Required top-level keys every valid Frappe DocType JSON must contain.
_REQUIRED_DOCTYPE_FIELDS = {"name", "module", "fields"}

# Template used for DocType generation.
_TEMPLATE_NAME = "doctype_generation"

# Default permission structure for generated DocTypes.
_DEFAULT_PERMISSIONS: List[Dict[str, Any]] = [
    {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1},
]


class DocTypeGenerator:
    """
    Converts each DocType specification from a RequirementAnalysis into a
    Frappe-compatible DocType JSON definition using PromptTemplateEngine and AIExecutor.

    Responsibilities:
    - Iterate doctype specs from RequirementAnalysis.
    - Render prompts via PromptTemplateEngine.
    - Execute AI generation via AIExecutor.
    - Parse and validate generated JSON.
    - Return typed GeneratedDocType instances.

    This class performs no provider creation, requirement analysis, or HTTP calls.
    """

    def __init__(
        self,
        prompt_engine: PromptTemplateEngine,
        ai_executor: AIExecutor,
    ) -> None:
        """
        Initializes the DocTypeGenerator with its required collaborators.

        Args:
            prompt_engine (PromptTemplateEngine): Engine for rendering prompt templates.
            ai_executor (AIExecutor): Executor for dispatching AI generation requests.
        """
        self._prompt_engine = prompt_engine
        self._ai_executor = ai_executor

    def generate(self, analysis: RequirementAnalysis) -> List[GeneratedDocType]:
        """
        Generates Frappe DocType definitions for every DocType in the analysis.

        Args:
            analysis (RequirementAnalysis): Structured application specification.

        Returns:
            List[GeneratedDocType]: One entry per DocType specification.

        Raises:
            DocTypeGenerationError: If any rendering or AI execution step fails.
            DocTypeValidationError: If a generated definition fails validation.
        """
        if not isinstance(analysis, RequirementAnalysis):
            raise DocTypeValidationError(
                "analysis must be a RequirementAnalysis instance."
            )

        results: List[GeneratedDocType] = []

        for doctype_spec in analysis.doctypes:
            generated = self._generate_single(
                doctype_spec=doctype_spec,
                analysis=analysis,
            )
            results.append(generated)

        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_single(
        self,
        doctype_spec: Dict[str, Any],
        analysis: RequirementAnalysis,
    ) -> GeneratedDocType:
        """
        Generates a single Frappe DocType definition from a spec dictionary.

        Args:
            doctype_spec (Dict[str, Any]): Single DocType spec from RequirementAnalysis.
            analysis (RequirementAnalysis): Parent analysis for application context.

        Returns:
            GeneratedDocType: Fully populated DocType result.

        Raises:
            DocTypeGenerationError: If rendering or execution fails.
            DocTypeValidationError: If the generated definition is structurally invalid.
        """
        doctype_name = self._extract_name(doctype_spec)
        fields_repr = self._extract_fields(doctype_spec)

        rendered_request = self._render_template(
            app_name=analysis.application_name,
            doctype_name=doctype_name,
            fields=fields_repr,
        )

        response = self._execute(rendered_request, doctype_name)
        json_definition = self._parse_response(response, doctype_name)
        self._validate_definition(json_definition, doctype_name)

        return self._build_result(
            doctype_name=doctype_name,
            module=analysis.application_name,
            json_definition=json_definition,
            spec=doctype_spec,
        )

    def _extract_name(self, doctype_spec: Dict[str, Any]) -> str:
        """Extracts and validates the DocType name from the spec."""
        name = doctype_spec.get("name", "")
        if not isinstance(name, str) or not name.strip():
            raise DocTypeValidationError(
                f"DocType spec is missing a valid 'name' field: {doctype_spec}"
            )
        return name.strip()

    def _extract_fields(self, doctype_spec: Dict[str, Any]) -> str:
        """Extracts the fields list from the spec as a JSON string for templating."""
        raw_fields = doctype_spec.get("fields", [])
        if isinstance(raw_fields, list):
            return json.dumps(raw_fields)
        return str(raw_fields)

    def _render_template(
        self, app_name: str, doctype_name: str, fields: str
    ) -> AIRequest:
        """
        Renders the doctype_generation template into an AIRequest.

        Args:
            app_name (str): Application name from the analysis.
            doctype_name (str): Name of the DocType to generate.
            fields (str): JSON string representation of DocType fields.

        Returns:
            AIRequest: Rendered request ready for execution.

        Raises:
            DocTypeGenerationError: If template rendering fails.
        """
        variables = {
            "app_name": app_name,
            "doctype_name": doctype_name,
            "fields": fields,
        }
        try:
            return self._prompt_engine.render(_TEMPLATE_NAME, variables)
        except Exception as exc:
            raise DocTypeGenerationError(
                f"Template rendering failed for DocType '{doctype_name}': {exc}"
            ) from exc

    def _execute(self, request: AIRequest, doctype_name: str) -> AIResponse:
        """
        Executes an AIRequest through the AIExecutor.

        Args:
            request (AIRequest): Rendered generation request.
            doctype_name (str): Name used in error messages.

        Returns:
            AIResponse: The raw AI response.

        Raises:
            DocTypeGenerationError: If AI execution fails.
        """
        try:
            return self._ai_executor.execute(request)
        except Exception as exc:
            raise DocTypeGenerationError(
                f"AI execution failed for DocType '{doctype_name}': {exc}"
            ) from exc

    def _parse_response(self, response: AIResponse, doctype_name: str) -> Dict[str, Any]:
        """
        Parses the AI response content into a DocType JSON definition.

        Args:
            response (AIResponse): The AI generation response.
            doctype_name (str): Name used in error messages.

        Returns:
            Dict[str, Any]: Parsed JSON definition.

        Raises:
            DocTypeGenerationError: If content is empty or not valid JSON.
        """
        # Use structured_content if present, else parse text content.
        if response.structured_content and isinstance(response.structured_content, dict):
            return response.structured_content

        content = response.content
        if not content or not content.strip():
            raise DocTypeGenerationError(
                f"Empty AI response for DocType '{doctype_name}'."
            )

        # Strip markdown code fences if present.
        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            stripped = "\n".join(lines[1:-1]) if len(lines) > 2 else stripped

        try:
            result = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise DocTypeGenerationError(
                f"AI response for DocType '{doctype_name}' is not valid JSON: {exc}"
            ) from exc

        if not isinstance(result, dict):
            raise DocTypeGenerationError(
                f"AI response for DocType '{doctype_name}' is not a JSON object."
            )
        return result

    def _validate_definition(
        self, definition: Dict[str, Any], doctype_name: str
    ) -> None:
        """
        Validates that a generated definition contains required Frappe DocType fields.

        Args:
            definition (Dict[str, Any]): Parsed DocType JSON.
            doctype_name (str): Name used in error messages.

        Raises:
            DocTypeValidationError: If any required field is missing.
        """
        missing = _REQUIRED_DOCTYPE_FIELDS - set(definition.keys())
        if missing:
            raise DocTypeValidationError(
                f"Generated DocType '{doctype_name}' is missing required fields: {missing}"
            )

        if not isinstance(definition.get("fields"), list):
            raise DocTypeValidationError(
                f"DocType '{doctype_name}': 'fields' must be a list."
            )

    def _build_result(
        self,
        doctype_name: str,
        module: str,
        json_definition: Dict[str, Any],
        spec: Dict[str, Any],
    ) -> GeneratedDocType:
        """
        Constructs a GeneratedDocType from the validated definition.

        Args:
            doctype_name (str): Canonical DocType name.
            module (str): Application module name.
            json_definition (Dict[str, Any]): Validated Frappe DocType JSON.
            spec (Dict[str, Any]): Original spec from RequirementAnalysis.

        Returns:
            GeneratedDocType: Fully populated result object.
        """
        permissions: List[Dict[str, Any]] = json_definition.get(
            "permissions", list(_DEFAULT_PERMISSIONS)
        )
        indexes: List[Dict[str, Any]] = json_definition.get("indexes", [])
        controller_code: str = json_definition.get("controller_code", "")

        return GeneratedDocType(
            name=doctype_name,
            module=module,
            json_definition=json_definition,
            controller_code=controller_code,
            permissions=permissions,
            indexes=indexes,
            metadata={
                "original_spec": spec,
                "field_count": len(json_definition.get("fields", [])),
            },
        )
