# -*- coding: utf-8 -*-
"""
Unit tests for PrintFormatGenerator.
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
from ai_app_factory.generators.print_format_generator import PrintFormatGenerator
from ai_app_factory.generators.print_format_generator_exceptions import (
    PrintFormatGenerationError,
    PrintFormatGeneratorError,
    PrintFormatValidationError,
)
from ai_app_factory.generators.print_format_generator_models import GeneratedPrintFormat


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
        confidence_score=0.88,
        raw_response=None,
    )
    defaults.update(overrides)
    print_formats = defaults.pop("print_formats", [{"name": "Patient Receipt", "doctype": "Patient"}])
    analysis = RequirementAnalysis(**defaults)
    # Dynamically inject print_formats list
    analysis.print_formats = print_formats
    return analysis


def _make_valid_definition(name: str = "Patient Receipt", doctype: str = "Patient") -> Dict:
    return {
        "name": name,
        "doctype": doctype,
        "html": "<div class='receipt'>Receipt</div>",
    }


class TestPrintFormatGenerator(unittest.TestCase):
    """Validates PrintFormatGenerator generation, parsing, validation, and error handling."""

    def setUp(self) -> None:
        self.mock_prompt_engine = MagicMock(spec=PromptTemplateEngine)
        self.mock_ai_executor = MagicMock(spec=AIExecutor)
        self.generator = PrintFormatGenerator(
            prompt_engine=self.mock_prompt_engine,
            ai_executor=self.mock_ai_executor,
        )
        self.analysis = _make_analysis()

        # Default happy-path mocks
        self.mock_prompt_engine.render.return_value = AIRequest(prompt="Generate Print Format.")
        valid_def = _make_valid_definition("Patient Receipt", "Patient")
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
        """Verify generate() raises PrintFormatValidationError on invalid input type."""
        with self.assertRaises(PrintFormatValidationError):
            self.generator.generate("not_an_analysis")  # type: ignore

    def test_generate_print_formats_not_a_list_raises(self) -> None:
        """Verify generate() raises PrintFormatValidationError if print_formats attribute is not a list."""
        analysis = _make_analysis()
        analysis.print_formats = "not_a_list"  # type: ignore
        with self.assertRaises(PrintFormatValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("must be a list", str(ctx.exception))

    # ------------------------------------------------------------------
    # Successful Generation
    # ------------------------------------------------------------------

    def test_generate_returns_list_of_generated_print_formats(self) -> None:
        """Verify generate() returns one GeneratedPrintFormat per format in analysis."""
        results = self.generator.generate(self.analysis)
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], GeneratedPrintFormat)

    def test_generate_print_format_name_and_doctype_are_correct(self) -> None:
        """Verify generated print format has the correct name and doctype."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].name, "Patient Receipt")
        self.assertEqual(results[0].doctype, "Patient")

    def test_generate_multiple_print_formats(self) -> None:
        """Verify generate() produces one result per print format in analysis."""
        analysis = _make_analysis(print_formats=[
            {"name": "Receipt A", "doctype": "Patient"},
            {"name": "Receipt B", "doctype": "Visitor"},
        ])
        self.mock_ai_executor.execute.side_effect = [
            AIResponse(content=json.dumps(_make_valid_definition("Receipt A", "Patient"))),
            AIResponse(content=json.dumps(_make_valid_definition("Receipt B", "Visitor"))),
        ]
        results = self.generator.generate(analysis)
        self.assertEqual(len(results), 2)
        names = {r.name for r in results}
        self.assertIn("Receipt A", names)
        self.assertIn("Receipt B", names)

    def test_generate_empty_print_formats_returns_empty_list(self) -> None:
        """Verify generate() returns an empty list when analysis has no print formats."""
        analysis = _make_analysis(print_formats=[])
        results = self.generator.generate(analysis)
        self.assertEqual(results, [])

    def test_generate_delegates_render_to_prompt_engine(self) -> None:
        """Verify generate() calls prompt_engine.render() for each print format."""
        self.generator.generate(self.analysis)
        self.mock_prompt_engine.render.assert_called_once()

    def test_generate_delegates_execute_to_ai_executor(self) -> None:
        """Verify generate() calls ai_executor.execute() for each print format."""
        self.generator.generate(self.analysis)
        self.mock_ai_executor.execute.assert_called_once()

    # ------------------------------------------------------------------
    # Structured Content Path
    # ------------------------------------------------------------------

    def test_generate_uses_structured_content_when_present(self) -> None:
        """Verify generate() prefers AIResponse.structured_content over content text."""
        valid_def = _make_valid_definition("Patient Receipt", "Patient")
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
        """Verify generate() raises PrintFormatGenerationError if rendering fails."""
        self.mock_prompt_engine.render.side_effect = Exception("Render failure")
        with self.assertRaises(PrintFormatGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Template rendering failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # AI Execution Failure
    # ------------------------------------------------------------------

    def test_generate_ai_execution_failure_raises(self) -> None:
        """Verify generate() raises PrintFormatGenerationError if AI execution fails."""
        self.mock_ai_executor.execute.side_effect = Exception("AI error")
        with self.assertRaises(PrintFormatGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("AI execution failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # JSON Parsing Failures
    # ------------------------------------------------------------------

    def test_generate_invalid_json_raises(self) -> None:
        """Verify generate() raises PrintFormatGenerationError for non-JSON content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="not json")
        with self.assertRaises(PrintFormatGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_generate_empty_content_raises(self) -> None:
        """Verify generate() raises PrintFormatGenerationError for empty response content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="")
        with self.assertRaises(PrintFormatGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Empty AI response", str(ctx.exception))

    def test_generate_json_array_raises(self) -> None:
        """Verify generate() raises PrintFormatGenerationError if response is a JSON array."""
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps([1, 2, 3]))
        with self.assertRaises(PrintFormatGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not a JSON object", str(ctx.exception))

    def test_generate_strips_markdown_code_fences(self) -> None:
        """Verify generate() strips markdown code fences from response content."""
        valid_def = _make_valid_definition("Patient Receipt", "Patient")
        fenced = f"```json\n{json.dumps(valid_def)}\n```"
        self.mock_ai_executor.execute.return_value = AIResponse(content=fenced)
        results = self.generator.generate(self.analysis)
        self.assertEqual(len(results), 1)

    # ------------------------------------------------------------------
    # Validation Failures
    # ------------------------------------------------------------------

    def test_generate_missing_required_field_raises(self) -> None:
        """Verify generate() raises PrintFormatValidationError for missing required fields."""
        incomplete = {"name": "Patient Receipt"}  # Missing 'doctype'
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(incomplete))
        with self.assertRaises(PrintFormatValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("missing required fields", str(ctx.exception))

    def test_generate_spec_missing_name_raises(self) -> None:
        """Verify generate() raises PrintFormatValidationError for spec with missing name."""
        analysis = _make_analysis(print_formats=[{"doctype": "Patient"}])
        with self.assertRaises(PrintFormatValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'name'", str(ctx.exception))

    def test_generate_spec_missing_doctype_raises(self) -> None:
        """Verify generate() raises PrintFormatValidationError for spec with missing doctype."""
        analysis = _make_analysis(print_formats=[{"name": "Receipt"}])
        with self.assertRaises(PrintFormatValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'doctype'", str(ctx.exception))

    # ------------------------------------------------------------------
    # Metadata Preservation
    # ------------------------------------------------------------------

    def test_generate_metadata_preserves_original_spec(self) -> None:
        """Verify metadata preserves the original print format spec."""
        results = self.generator.generate(self.analysis)
        self.assertIn("original_spec", results[0].metadata)
        self.assertEqual(results[0].metadata["original_spec"]["name"], "Patient Receipt")

    def test_generate_html_from_definition(self) -> None:
        """Verify the html field is taken from the generated JSON definition."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].html, "<div class='receipt'>Receipt</div>")

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from PrintFormatGeneratorError."""
        self.assertTrue(issubclass(PrintFormatValidationError, PrintFormatGeneratorError))
        self.assertTrue(issubclass(PrintFormatGenerationError, PrintFormatGeneratorError))


if __name__ == "__main__":
    unittest.main()
