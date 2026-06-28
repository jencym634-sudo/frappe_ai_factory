# -*- coding: utf-8 -*-
"""
Unit tests for WebFormGenerator.
All collaborators are fully mocked — no real network calls.
"""

import json
import unittest
from typing import Dict
from unittest.mock import MagicMock

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.webform_generator import WebFormGenerator
from ai_app_factory.generators.webform_generator_exceptions import (
    WebFormGenerationError,
    WebFormGeneratorError,
    WebFormValidationError,
)
from ai_app_factory.generators.webform_generator_models import GeneratedWebForm


def _make_analysis(**overrides) -> RequirementAnalysis:
    defaults = dict(
        application_name="hospital_app",
        application_title="Hospital Management System",
        description="Manages patients and staff.",
        modules=["Hospital"],
        doctypes=[],
        reports=[],
        dashboards=[],
        workspaces=[],
        roles=[],
        workflows=[],
        integrations=[],
        assumptions=[],
        warnings=[],
        print_formats=[],
        webforms=[{"name": "Patient Registration", "doctype": "Patient"}],
        confidence_score=0.88,
        raw_response=None,
    )
    defaults.update(overrides)
    return RequirementAnalysis(**defaults)


def _make_valid_definition(name: str = "Patient Registration", doctype: str = "Patient") -> Dict:
    return {
        "name": name,
        "doctype": doctype,
        "title": f"{name} Web Form",
        "fields": [{"fieldname": "patient_name", "label": "Full Name", "fieldtype": "Data"}],
    }


class TestWebFormGenerator(unittest.TestCase):
    """Validates WebFormGenerator generation, parsing, validation, and error handling."""

    def setUp(self) -> None:
        self.mock_prompt_engine = MagicMock(spec=PromptTemplateEngine)
        self.mock_ai_executor = MagicMock(spec=AIExecutor)
        self.generator = WebFormGenerator(
            prompt_engine=self.mock_prompt_engine,
            ai_executor=self.mock_ai_executor,
        )
        self.analysis = _make_analysis()

        # Default happy-path mocks
        self.mock_prompt_engine.render.return_value = AIRequest(prompt="Generate Patient Registration Web Form.")
        valid_def = _make_valid_definition("Patient Registration", "Patient")
        self.mock_ai_executor.execute.return_value = AIResponse(
            content=json.dumps(valid_def),
            structured_content=None,
        )

    # ------------------------------------------------------------------
    # Dependency Injection
    # ------------------------------------------------------------------

    def test_dependency_injection(self) -> None:
        """Verify collaborators are correctly injected."""
        self.assertIs(self.generator._prompt_engine, self.mock_prompt_engine)
        self.assertIs(self.generator._ai_executor, self.mock_ai_executor)

    # ------------------------------------------------------------------
    # Input Validation
    # ------------------------------------------------------------------

    def test_generate_invalid_analysis_type_raises(self) -> None:
        """Verify generate() raises WebFormValidationError on invalid input type."""
        with self.assertRaises(WebFormValidationError):
            self.generator.generate("not_an_analysis")  # type: ignore

    def test_generate_webforms_not_a_list_raises(self) -> None:
        """Verify generate() raises WebFormValidationError if webforms is not a list."""
        analysis = _make_analysis(webforms="not_a_list")  # type: ignore
        with self.assertRaises(WebFormValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("webforms section must be a list", str(ctx.exception))

    # ------------------------------------------------------------------
    # Successful Generation
    # ------------------------------------------------------------------

    def test_generate_returns_list_of_generated_webforms(self) -> None:
        """Verify generate() returns one GeneratedWebForm per web form in analysis."""
        results = self.generator.generate(self.analysis)
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], GeneratedWebForm)

    def test_generate_webform_name_and_doctype_are_correct(self) -> None:
        """Verify generated web form has the correct name and doctype."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].name, "Patient Registration")
        self.assertEqual(results[0].doctype, "Patient")

    def test_generate_multiple_webforms(self) -> None:
        """Verify generate() produces one result per web form in analysis."""
        analysis = _make_analysis(webforms=[
            {"name": "Form A", "doctype": "Patient"},
            {"name": "Form B", "doctype": "Visitor"},
        ])
        self.mock_ai_executor.execute.side_effect = [
            AIResponse(content=json.dumps(_make_valid_definition("Form A", "Patient"))),
            AIResponse(content=json.dumps(_make_valid_definition("Form B", "Visitor"))),
        ]
        results = self.generator.generate(analysis)
        self.assertEqual(len(results), 2)
        names = {r.name for r in results}
        self.assertIn("Form A", names)
        self.assertIn("Form B", names)

    def test_generate_empty_webforms_returns_empty_list(self) -> None:
        """Verify generate() returns an empty list when analysis has no web forms."""
        analysis = _make_analysis(webforms=[])
        results = self.generator.generate(analysis)
        self.assertEqual(results, [])

    def test_generate_delegates_render_to_prompt_engine(self) -> None:
        """Verify generate() calls prompt_engine.render() for each web form."""
        self.generator.generate(self.analysis)
        self.mock_prompt_engine.render.assert_called_once()

    def test_generate_delegates_execute_to_ai_executor(self) -> None:
        """Verify generate() calls ai_executor.execute() for each web form."""
        self.generator.generate(self.analysis)
        self.mock_ai_executor.execute.assert_called_once()

    # ------------------------------------------------------------------
    # Structured Content Path
    # ------------------------------------------------------------------

    def test_generate_uses_structured_content_when_present(self) -> None:
        """Verify generate() prefers AIResponse.structured_content over content text."""
        valid_def = _make_valid_definition("Patient Registration", "Patient")
        self.mock_ai_executor.execute.return_value = AIResponse(
            content="",
            structured_content=valid_def,
        )
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].json_definition, valid_def)

    # ------------------------------------------------------------------
    # Template Rendering Failure
    # ------------------------------------------------------------------

    def test_generate_template_render_failure_raises(self) -> None:
        """Verify generate() raises WebFormGenerationError if rendering fails."""
        self.mock_prompt_engine.render.side_effect = Exception("Render failure")
        with self.assertRaises(WebFormGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Template rendering failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # AI Execution Failure
    # ------------------------------------------------------------------

    def test_generate_ai_execution_failure_raises(self) -> None:
        """Verify generate() raises WebFormGenerationError if AI execution fails."""
        self.mock_ai_executor.execute.side_effect = Exception("AI error")
        with self.assertRaises(WebFormGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("AI execution failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # JSON Parsing Failures
    # ------------------------------------------------------------------

    def test_generate_invalid_json_raises(self) -> None:
        """Verify generate() raises WebFormGenerationError for non-JSON content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="not json")
        with self.assertRaises(WebFormGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_generate_empty_content_raises(self) -> None:
        """Verify generate() raises WebFormGenerationError for empty response content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="")
        with self.assertRaises(WebFormGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Empty AI response", str(ctx.exception))

    def test_generate_json_array_raises(self) -> None:
        """Verify generate() raises WebFormGenerationError if response is a JSON array."""
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps([1, 2, 3]))
        with self.assertRaises(WebFormGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not a JSON object", str(ctx.exception))

    def test_generate_strips_markdown_code_fences(self) -> None:
        """Verify generate() strips markdown code fences from response content."""
        valid_def = _make_valid_definition("Patient Registration", "Patient")
        fenced = f"```json\n{json.dumps(valid_def)}\n```"
        self.mock_ai_executor.execute.return_value = AIResponse(content=fenced)
        results = self.generator.generate(self.analysis)
        self.assertEqual(len(results), 1)

    # ------------------------------------------------------------------
    # Validation Failures
    # ------------------------------------------------------------------

    def test_generate_missing_required_field_raises(self) -> None:
        """Verify generate() raises WebFormValidationError for missing required fields."""
        incomplete = {"name": "Patient Registration"}  # Missing 'doctype'
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(incomplete))
        with self.assertRaises(WebFormValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("missing required fields", str(ctx.exception))

    def test_generate_invalid_fields_type_raises(self) -> None:
        """Verify generate() raises WebFormValidationError if fields is not a list."""
        bad = {"name": "Patient Registration", "doctype": "Patient", "fields": "not_a_list"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(WebFormValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_fields_with_non_dict_items_raises(self) -> None:
        """Verify generate() raises WebFormValidationError if fields contains non-dicts."""
        bad = {"name": "Patient Registration", "doctype": "Patient", "fields": ["not_a_dict"]}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(WebFormValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must contain only dicts", str(ctx.exception))

    def test_generate_spec_missing_name_raises(self) -> None:
        """Verify generate() raises WebFormValidationError for spec with missing name."""
        analysis = _make_analysis(webforms=[{"doctype": "Patient"}])
        with self.assertRaises(WebFormValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'name'", str(ctx.exception))

    def test_generate_spec_missing_doctype_raises(self) -> None:
        """Verify generate() raises WebFormValidationError for spec with missing doctype."""
        analysis = _make_analysis(webforms=[{"name": "Form"}])
        with self.assertRaises(WebFormValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'doctype'", str(ctx.exception))

    # ------------------------------------------------------------------
    # Metadata Preservation
    # ------------------------------------------------------------------

    def test_generate_metadata_contains_field_count(self) -> None:
        """Verify metadata contains field_count."""
        results = self.generator.generate(self.analysis)
        meta = results[0].metadata
        self.assertIn("field_count", meta)

    def test_generate_metadata_preserves_original_spec(self) -> None:
        """Verify metadata preserves the original web form spec."""
        results = self.generator.generate(self.analysis)
        self.assertIn("original_spec", results[0].metadata)
        self.assertEqual(results[0].metadata["original_spec"]["name"], "Patient Registration")

    def test_generate_title_from_definition(self) -> None:
        """Verify the title field is taken from the generated JSON definition."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].title, "Patient Registration Web Form")

    def test_generate_optional_lists_default_to_empty(self) -> None:
        """Verify fields default to empty lists when absent."""
        minimal = {"name": "Patient Registration", "doctype": "Patient"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(minimal))
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].fields, [])

    def test_generate_preserves_success_message(self) -> None:
        """Verify success_message is correctly parsed and preserved."""
        definition = _make_valid_definition("Patient Registration", "Patient")
        definition["success_message"] = "Submitted successfully!"
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(definition))
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].success_message, "Submitted successfully!")
        self.assertTrue(results[0].metadata["has_success_message"])

    def test_generate_empty_success_message_defaults_correctly(self) -> None:
        """Verify empty success_message defaults to empty string and sets metadata has_success_message to False."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].success_message, "")
        self.assertFalse(results[0].metadata["has_success_message"])

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from WebFormGeneratorError."""
        self.assertTrue(issubclass(WebFormValidationError, WebFormGeneratorError))
        self.assertTrue(issubclass(WebFormGenerationError, WebFormGeneratorError))


if __name__ == "__main__":
    unittest.main()
