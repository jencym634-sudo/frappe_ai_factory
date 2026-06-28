# -*- coding: utf-8 -*-
"""
Unit tests for ReportGenerator.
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
from ai_app_factory.generators.report_generator import ReportGenerator
from ai_app_factory.generators.report_generator_exceptions import (
    ReportGenerationError,
    ReportGeneratorError,
    ReportValidationError,
)
from ai_app_factory.generators.report_generator_models import GeneratedReport


def _make_analysis(**overrides) -> RequirementAnalysis:
    defaults = dict(
        application_name="hospital_app",
        application_title="Hospital Management System",
        description="Manages patients and staff.",
        modules=["Hospital"],
        doctypes=[],
        reports=[{"name": "Monthly Admissions", "query": "SELECT * FROM tabPatient"}],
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
    return RequirementAnalysis(**defaults)


def _make_valid_definition(name: str = "Monthly Admissions") -> Dict:
    return {
        "name": name,
        "report_type": "Query Report",
        "columns": [{"fieldname": "patient_name", "label": "Patient Name", "fieldtype": "Data"}],
        "filters": [{"fieldname": "month", "label": "Month", "fieldtype": "Select"}],
        "query": "SELECT * FROM tabPatient",
    }


class TestReportGenerator(unittest.TestCase):
    """Validates ReportGenerator generation, parsing, validation, and error handling."""

    def setUp(self) -> None:
        self.mock_prompt_engine = MagicMock(spec=PromptTemplateEngine)
        self.mock_ai_executor = MagicMock(spec=AIExecutor)
        self.generator = ReportGenerator(
            prompt_engine=self.mock_prompt_engine,
            ai_executor=self.mock_ai_executor,
        )
        self.analysis = _make_analysis()

        # Default happy-path mocks
        self.mock_prompt_engine.render.return_value = AIRequest(prompt="Generate Monthly Admissions Report.")
        valid_def = _make_valid_definition("Monthly Admissions")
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
        """Verify generate() raises ReportValidationError on invalid input type."""
        with self.assertRaises(ReportValidationError):
            self.generator.generate("not_an_analysis")  # type: ignore

    # ------------------------------------------------------------------
    # Successful Generation
    # ------------------------------------------------------------------

    def test_generate_returns_list_of_generated_reports(self) -> None:
        """Verify generate() returns one GeneratedReport per report in analysis."""
        results = self.generator.generate(self.analysis)
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], GeneratedReport)

    def test_generate_report_name_is_correct(self) -> None:
        """Verify generated report has the correct name from the spec."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].name, "Monthly Admissions")

    def test_generate_multiple_reports(self) -> None:
        """Verify generate() produces one result per report in analysis."""
        analysis = _make_analysis(reports=[
            {"name": "Report A"},
            {"name": "Report B"},
        ])
        self.mock_ai_executor.execute.side_effect = [
            AIResponse(content=json.dumps(_make_valid_definition("Report A"))),
            AIResponse(content=json.dumps(_make_valid_definition("Report B"))),
        ]
        results = self.generator.generate(analysis)
        self.assertEqual(len(results), 2)
        names = {r.name for r in results}
        self.assertIn("Report A", names)
        self.assertIn("Report B", names)

    def test_generate_empty_reports_returns_empty_list(self) -> None:
        """Verify generate() returns an empty list when analysis has no reports."""
        analysis = _make_analysis(reports=[])
        results = self.generator.generate(analysis)
        self.assertEqual(results, [])

    def test_generate_delegates_render_to_prompt_engine(self) -> None:
        """Verify generate() calls prompt_engine.render() for each report."""
        self.generator.generate(self.analysis)
        self.mock_prompt_engine.render.assert_called_once()

    def test_generate_delegates_execute_to_ai_executor(self) -> None:
        """Verify generate() calls ai_executor.execute() for each report."""
        self.generator.generate(self.analysis)
        self.mock_ai_executor.execute.assert_called_once()

    # ------------------------------------------------------------------
    # Structured Content Path
    # ------------------------------------------------------------------

    def test_generate_uses_structured_content_when_present(self) -> None:
        """Verify generate() prefers AIResponse.structured_content over content text."""
        valid_def = _make_valid_definition("Monthly Admissions")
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
        """Verify generate() raises ReportGenerationError if rendering fails."""
        self.mock_prompt_engine.render.side_effect = Exception("Render failure")
        with self.assertRaises(ReportGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Template rendering failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # AI Execution Failure
    # ------------------------------------------------------------------

    def test_generate_ai_execution_failure_raises(self) -> None:
        """Verify generate() raises ReportGenerationError if AI execution fails."""
        self.mock_ai_executor.execute.side_effect = Exception("AI error")
        with self.assertRaises(ReportGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("AI execution failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # JSON Parsing Failures
    # ------------------------------------------------------------------

    def test_generate_invalid_json_raises(self) -> None:
        """Verify generate() raises ReportGenerationError for non-JSON content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="not json")
        with self.assertRaises(ReportGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_generate_empty_content_raises(self) -> None:
        """Verify generate() raises ReportGenerationError for empty response content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="")
        with self.assertRaises(ReportGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Empty AI response", str(ctx.exception))

    def test_generate_json_array_raises(self) -> None:
        """Verify generate() raises ReportGenerationError if response is a JSON array."""
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps([1, 2, 3]))
        with self.assertRaises(ReportGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not a JSON object", str(ctx.exception))

    def test_generate_strips_markdown_code_fences(self) -> None:
        """Verify generate() strips markdown code fences from response content."""
        valid_def = _make_valid_definition("Monthly Admissions")
        fenced = f"```json\n{json.dumps(valid_def)}\n```"
        self.mock_ai_executor.execute.return_value = AIResponse(content=fenced)
        results = self.generator.generate(self.analysis)
        self.assertEqual(len(results), 1)

    # ------------------------------------------------------------------
    # Validation Failures
    # ------------------------------------------------------------------

    def test_generate_missing_required_field_raises(self) -> None:
        """Verify generate() raises ReportValidationError for missing required fields."""
        incomplete = {"name": "Monthly Admissions"}  # Missing 'report_type'
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(incomplete))
        with self.assertRaises(ReportValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("missing required fields", str(ctx.exception))

    def test_generate_invalid_columns_type_raises(self) -> None:
        """Verify generate() raises ReportValidationError if columns is not a list."""
        bad = {"name": "Monthly Admissions", "report_type": "Query Report", "columns": "not_a_list"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(ReportValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_invalid_filters_type_raises(self) -> None:
        """Verify generate() raises ReportValidationError if filters is not a list."""
        bad = {"name": "Monthly Admissions", "report_type": "Query Report", "filters": "bad"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(ReportValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_columns_with_non_dict_items_raises(self) -> None:
        """Verify generate() raises ReportValidationError if columns contains non-dicts."""
        bad = {"name": "Monthly Admissions", "report_type": "Query Report", "columns": ["not_a_dict"]}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(ReportValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must contain only dicts", str(ctx.exception))

    def test_generate_spec_missing_name_raises(self) -> None:
        """Verify generate() raises ReportValidationError for spec with missing name."""
        analysis = _make_analysis(reports=[{"query": "SELECT 1"}])
        with self.assertRaises(ReportValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'name'", str(ctx.exception))

    # ------------------------------------------------------------------
    # Metadata Preservation
    # ------------------------------------------------------------------

    def test_generate_metadata_contains_counts(self) -> None:
        """Verify metadata contains column_count and filter_count."""
        results = self.generator.generate(self.analysis)
        meta = results[0].metadata
        self.assertIn("column_count", meta)
        self.assertIn("filter_count", meta)

    def test_generate_metadata_preserves_original_spec(self) -> None:
        """Verify metadata preserves the original report spec."""
        results = self.generator.generate(self.analysis)
        self.assertIn("original_spec", results[0].metadata)
        self.assertEqual(results[0].metadata["original_spec"]["name"], "Monthly Admissions")

    def test_generate_report_type_from_definition(self) -> None:
        """Verify the report_type field is taken from the generated JSON definition."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].report_type, "Query Report")

    def test_generate_optional_lists_default_to_empty(self) -> None:
        """Verify columns/filters default to empty lists when absent."""
        minimal = {"name": "Monthly Admissions", "report_type": "Query Report"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(minimal))
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].columns, [])
        self.assertEqual(results[0].filters, [])

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from ReportGeneratorError."""
        self.assertTrue(issubclass(ReportValidationError, ReportGeneratorError))
        self.assertTrue(issubclass(ReportGenerationError, ReportGeneratorError))


if __name__ == "__main__":
    unittest.main()
