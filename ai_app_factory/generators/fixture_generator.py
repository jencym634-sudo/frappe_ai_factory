# -*- coding: utf-8 -*-
"""
FixtureGenerator module.
Converts RequirementAnalysis fixture specifications into Frappe Fixture JSON definitions.
"""

import json
from typing import Any, Dict, List

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.fixture_generator_exceptions import (
    FixtureGenerationError,
    FixtureValidationError,
)
from ai_app_factory.generators.fixture_generator_models import GeneratedFixture


_TEMPLATE_NAME = "fixture_generation"
_REQUIRED_FIELDS = {"fixture_type", "name"}
_LIST_FIELDS = ("records",)


class FixtureGenerator:
    """
    Converts each fixture specification from a RequirementAnalysis into a
    Frappe-compatible Fixture JSON definition.

    Responsibilities:
    - Iterate fixture specs from RequirementAnalysis.
    - Render prompts via PromptTemplateEngine.
    - Execute AI generation via AIExecutor.
    - Parse and validate generated JSON.
    - Return typed GeneratedFixture instances.

    Contains no provider creation, requirement analysis, or HTTP logic.
    """

    def __init__(
        self,
        prompt_engine: PromptTemplateEngine,
        ai_executor: AIExecutor,
    ) -> None:
        """
        Initializes the FixtureGenerator with its required collaborators.

        Args:
            prompt_engine (PromptTemplateEngine): Engine for rendering prompt templates.
            ai_executor (AIExecutor): Executor for dispatching AI generation requests.
        """
        self._prompt_engine = prompt_engine
        self._ai_executor = ai_executor

    def generate(self, analysis: RequirementAnalysis) -> List[GeneratedFixture]:
        """
        Generates Frappe Fixture definitions for every fixture in the analysis.

        Args:
            analysis (RequirementAnalysis): Structured application specification.

        Returns:
            List[GeneratedFixture]: One entry per fixture specification.

        Raises:
            FixtureValidationError: If input type or a generated definition is structurally invalid.
            FixtureGenerationError: If any rendering or AI execution step fails.
        """
        if not isinstance(analysis, RequirementAnalysis):
            raise FixtureValidationError(
                "analysis must be a RequirementAnalysis instance."
            )

        fixtures = analysis.fixtures
        if not isinstance(fixtures, list):
            raise FixtureValidationError(
                "fixtures section must be a list."
            )

        results: List[GeneratedFixture] = []
        for spec in fixtures:
            results.append(self._generate_single(spec, analysis))
        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_single(
        self,
        spec: Dict[str, Any],
        analysis: RequirementAnalysis,
    ) -> GeneratedFixture:
        """Generates a single Frappe Fixture from a spec dictionary."""
        fixture_type = self._extract_fixture_type(spec)
        name = self._extract_name(spec)

        rendered_request = self._render_template(
            fixture_type=fixture_type,
        )
        response = self._execute(rendered_request, name)
        json_definition = self._parse_response(response, name)
        self._validate_definition(json_definition, name)
        return self._build_result(
            fixture_type=fixture_type,
            name=name,
            json_definition=json_definition,
            spec=spec,
        )

    def _extract_fixture_type(self, spec: Dict[str, Any]) -> str:
        """Extracts and validates the fixture type from the spec."""
        fixture_type = spec.get("fixture_type", "")
        if not isinstance(fixture_type, str) or not fixture_type.strip():
            raise FixtureValidationError(
                f"Fixture spec is missing a valid 'fixture_type' field: {spec}"
            )
        return fixture_type.strip()

    def _extract_name(self, spec: Dict[str, Any]) -> str:
        """Extracts and validates the fixture name from the spec."""
        name = spec.get("name", "")
        if not isinstance(name, str) or not name.strip():
            raise FixtureValidationError(
                f"Fixture spec is missing a valid 'name' field: {spec}"
            )
        return name.strip()

    def _render_template(self, fixture_type: str) -> AIRequest:
        """
        Renders the fixture_generation template into an AIRequest.

        Raises:
            FixtureGenerationError: If template rendering fails.
        """
        variables = {
            "doctype_name": fixture_type,
        }
        try:
            return self._prompt_engine.render(_TEMPLATE_NAME, variables)
        except Exception as exc:
            raise FixtureGenerationError(
                f"Template rendering failed for fixture type '{fixture_type}': {exc}"
            ) from exc

    def _execute(self, request: AIRequest, name: str) -> AIResponse:
        """
        Executes an AIRequest through the AIExecutor.

        Raises:
            FixtureGenerationError: If AI execution fails.
        """
        try:
            return self._ai_executor.execute(request)
        except Exception as exc:
            raise FixtureGenerationError(
                f"AI execution failed for fixture '{name}': {exc}"
            ) from exc

    def _parse_response(self, response: AIResponse, name: str) -> Dict[str, Any]:
        """
        Parses the AI response into a Fixture JSON definition dict.

        Supports structured_content and text JSON (with optional Markdown fences).

        Raises:
            FixtureGenerationError: If content is empty, not valid JSON, or not a dict.
        """
        if response.structured_content and isinstance(response.structured_content, dict):
            return response.structured_content

        content = response.content
        if not content or not content.strip():
            raise FixtureGenerationError(
                f"Empty AI response for fixture '{name}'."
            )

        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            stripped = "\n".join(lines[1:-1]) if len(lines) > 2 else stripped

        try:
            result = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise FixtureGenerationError(
                f"AI response for fixture '{name}' is not valid JSON: {exc}"
            ) from exc

        if not isinstance(result, dict):
            raise FixtureGenerationError(
                f"AI response for fixture '{name}' is not a JSON object."
            )
        return result

    def _validate_definition(
        self, definition: Dict[str, Any], name: str
    ) -> None:
        """
        Validates required fields and list-field types in the generated definition.

        Raises:
            FixtureValidationError: If any required field is missing or mistyped.
        """
        missing = _REQUIRED_FIELDS - set(definition.keys())
        if missing:
            raise FixtureValidationError(
                f"Generated fixture '{name}' is missing required fields: {missing}"
            )

        for list_field in _LIST_FIELDS:
            value = definition.get(list_field, [])
            if not isinstance(value, list):
                raise FixtureValidationError(
                    f"Fixture '{name}': '{list_field}' must be a list, "
                    f"got {type(value).__name__}."
                )
            if value and not all(isinstance(item, dict) for item in value):
                raise FixtureValidationError(
                    f"Fixture '{name}': '{list_field}' must contain only dicts."
                )

    def _build_result(
        self,
        fixture_type: str,
        name: str,
        json_definition: Dict[str, Any],
        spec: Dict[str, Any],
    ) -> GeneratedFixture:
        """Constructs a GeneratedFixture from the validated definition."""
        records: List[Dict[str, Any]] = json_definition.get("records", [])

        return GeneratedFixture(
            fixture_type=fixture_type,
            name=name,
            json_definition=json_definition,
            records=records,
            metadata={
                "original_spec": spec,
                "record_count": len(records),
            },
        )
