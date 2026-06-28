# -*- coding: utf-8 -*-
"""
Unit tests for DashboardGenerator.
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
from ai_app_factory.generators.dashboard_generator import DashboardGenerator
from ai_app_factory.generators.dashboard_generator_exceptions import (
    DashboardGenerationError,
    DashboardGeneratorError,
    DashboardValidationError,
)
from ai_app_factory.generators.dashboard_generator_models import GeneratedDashboard


def _make_analysis(**overrides) -> RequirementAnalysis:
    defaults = dict(
        application_name="hospital_app",
        application_title="Hospital Management System",
        description="Manages patients and staff.",
        modules=["Hospital"],
        doctypes=[],
        reports=[],
        dashboards=[{"name": "Hospital Overview", "charts": [{"chart_name": "Admissions"}]}],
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


def _make_valid_definition(name: str = "Hospital Overview") -> Dict:
    return {
        "name": name,
        "title": f"{name} Dashboard",
        "charts": [{"chart_name": "Admissions"}],
        "cards": [{"card_name": "Bed Occupancy"}],
        "number_cards": [{"label": "Total Patients", "value": 150}],
    }


class TestDashboardGenerator(unittest.TestCase):
    """Validates DashboardGenerator generation, parsing, validation, and error handling."""

    def setUp(self) -> None:
        self.mock_prompt_engine = MagicMock(spec=PromptTemplateEngine)
        self.mock_ai_executor = MagicMock(spec=AIExecutor)
        self.generator = DashboardGenerator(
            prompt_engine=self.mock_prompt_engine,
            ai_executor=self.mock_ai_executor,
        )
        self.analysis = _make_analysis()

        # Default happy-path mocks
        self.mock_prompt_engine.render.return_value = AIRequest(prompt="Generate Hospital Overview Dashboard.")
        valid_def = _make_valid_definition("Hospital Overview")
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
        """Verify generate() raises DashboardValidationError on invalid input type."""
        with self.assertRaises(DashboardValidationError):
            self.generator.generate("not_an_analysis")  # type: ignore

    # ------------------------------------------------------------------
    # Successful Generation
    # ------------------------------------------------------------------

    def test_generate_returns_list_of_generated_dashboards(self) -> None:
        """Verify generate() returns one GeneratedDashboard per dashboard in analysis."""
        results = self.generator.generate(self.analysis)
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], GeneratedDashboard)

    def test_generate_dashboard_name_is_correct(self) -> None:
        """Verify generated dashboard has the correct name from the spec."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].name, "Hospital Overview")

    def test_generate_multiple_dashboards(self) -> None:
        """Verify generate() produces one result per dashboard in analysis."""
        analysis = _make_analysis(dashboards=[
            {"name": "Dashboard A"},
            {"name": "Dashboard B"},
        ])
        self.mock_ai_executor.execute.side_effect = [
            AIResponse(content=json.dumps(_make_valid_definition("Dashboard A"))),
            AIResponse(content=json.dumps(_make_valid_definition("Dashboard B"))),
        ]
        results = self.generator.generate(analysis)
        self.assertEqual(len(results), 2)
        names = {r.name for r in results}
        self.assertIn("Dashboard A", names)
        self.assertIn("Dashboard B", names)

    def test_generate_empty_dashboards_returns_empty_list(self) -> None:
        """Verify generate() returns an empty list when analysis has no dashboards."""
        analysis = _make_analysis(dashboards=[])
        results = self.generator.generate(analysis)
        self.assertEqual(results, [])

    def test_generate_delegates_render_to_prompt_engine(self) -> None:
        """Verify generate() calls prompt_engine.render() for each dashboard."""
        self.generator.generate(self.analysis)
        self.mock_prompt_engine.render.assert_called_once()

    def test_generate_delegates_execute_to_ai_executor(self) -> None:
        """Verify generate() calls ai_executor.execute() for each dashboard."""
        self.generator.generate(self.analysis)
        self.mock_ai_executor.execute.assert_called_once()

    # ------------------------------------------------------------------
    # Structured Content Path
    # ------------------------------------------------------------------

    def test_generate_uses_structured_content_when_present(self) -> None:
        """Verify generate() prefers AIResponse.structured_content over content text."""
        valid_def = _make_valid_definition("Hospital Overview")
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
        """Verify generate() raises DashboardGenerationError if rendering fails."""
        self.mock_prompt_engine.render.side_effect = Exception("Render failure")
        with self.assertRaises(DashboardGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Template rendering failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # AI Execution Failure
    # ------------------------------------------------------------------

    def test_generate_ai_execution_failure_raises(self) -> None:
        """Verify generate() raises DashboardGenerationError if AI execution fails."""
        self.mock_ai_executor.execute.side_effect = Exception("AI error")
        with self.assertRaises(DashboardGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("AI execution failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # JSON Parsing Failures
    # ------------------------------------------------------------------

    def test_generate_invalid_json_raises(self) -> None:
        """Verify generate() raises DashboardGenerationError for non-JSON content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="not json")
        with self.assertRaises(DashboardGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_generate_empty_content_raises(self) -> None:
        """Verify generate() raises DashboardGenerationError for empty response content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="")
        with self.assertRaises(DashboardGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Empty AI response", str(ctx.exception))

    def test_generate_json_array_raises(self) -> None:
        """Verify generate() raises DashboardGenerationError if response is a JSON array."""
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps([1, 2, 3]))
        with self.assertRaises(DashboardGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not a JSON object", str(ctx.exception))

    def test_generate_strips_markdown_code_fences(self) -> None:
        """Verify generate() strips markdown code fences from response content."""
        valid_def = _make_valid_definition("Hospital Overview")
        fenced = f"```json\n{json.dumps(valid_def)}\n```"
        self.mock_ai_executor.execute.return_value = AIResponse(content=fenced)
        results = self.generator.generate(self.analysis)
        self.assertEqual(len(results), 1)

    # ------------------------------------------------------------------
    # Validation Failures
    # ------------------------------------------------------------------

    def test_generate_missing_required_field_raises(self) -> None:
        """Verify generate() raises DashboardValidationError for missing required fields."""
        incomplete = {"name": "Hospital Overview"}  # Missing 'title'
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(incomplete))
        with self.assertRaises(DashboardValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("missing required fields", str(ctx.exception))

    def test_generate_invalid_charts_type_raises(self) -> None:
        """Verify generate() raises DashboardValidationError if charts is not a list."""
        bad = {"name": "Hospital Overview", "title": "Overview", "charts": "not_a_list"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(DashboardValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_invalid_cards_type_raises(self) -> None:
        """Verify generate() raises DashboardValidationError if cards is not a list."""
        bad = {"name": "Hospital Overview", "title": "Overview", "cards": "bad"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(DashboardValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_invalid_number_cards_type_raises(self) -> None:
        """Verify generate() raises DashboardValidationError if number_cards is not a list."""
        bad = {"name": "Hospital Overview", "title": "Overview", "number_cards": 42}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(DashboardValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_charts_with_non_dict_items_raises(self) -> None:
        """Verify generate() raises DashboardValidationError if charts contains non-dicts."""
        bad = {"name": "Hospital Overview", "title": "Overview", "charts": ["not_a_dict"]}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(DashboardValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must contain only dicts", str(ctx.exception))

    def test_generate_cards_with_non_dict_items_raises(self) -> None:
        """Verify generate() raises DashboardValidationError if cards contains non-dicts."""
        bad = {"name": "Hospital Overview", "title": "Overview", "cards": ["not_a_dict"]}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(DashboardValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must contain only dicts", str(ctx.exception))

    def test_generate_number_cards_with_non_dict_items_raises(self) -> None:
        """Verify generate() raises DashboardValidationError if number_cards contains non-dicts."""
        bad = {"name": "Hospital Overview", "title": "Overview", "number_cards": ["not_a_dict"]}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(DashboardValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must contain only dicts", str(ctx.exception))

    def test_generate_spec_missing_name_raises(self) -> None:
        """Verify generate() raises DashboardValidationError for spec with missing name."""
        analysis = _make_analysis(dashboards=[{"charts": []}])
        with self.assertRaises(DashboardValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'name'", str(ctx.exception))

    # ------------------------------------------------------------------
    # Metadata Preservation
    # ------------------------------------------------------------------

    def test_generate_metadata_contains_counts(self) -> None:
        """Verify metadata contains chart_count, card_count, and number_card_count."""
        results = self.generator.generate(self.analysis)
        meta = results[0].metadata
        self.assertIn("chart_count", meta)
        self.assertIn("card_count", meta)
        self.assertIn("number_card_count", meta)

    def test_generate_metadata_preserves_original_spec(self) -> None:
        """Verify metadata preserves the original dashboard spec."""
        results = self.generator.generate(self.analysis)
        self.assertIn("original_spec", results[0].metadata)
        self.assertEqual(results[0].metadata["original_spec"]["name"], "Hospital Overview")

    def test_generate_title_from_definition(self) -> None:
        """Verify the title field is taken from the generated JSON definition."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].title, "Hospital Overview Dashboard")

    def test_generate_optional_lists_default_to_empty(self) -> None:
        """Verify charts/cards/number_cards default to empty lists when absent."""
        minimal = {"name": "Hospital Overview", "title": "Hospital Overview"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(minimal))
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].charts, [])
        self.assertEqual(results[0].cards, [])
        self.assertEqual(results[0].number_cards, [])

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from DashboardGeneratorError."""
        self.assertTrue(issubclass(DashboardValidationError, DashboardGeneratorError))
        self.assertTrue(issubclass(DashboardGenerationError, DashboardGeneratorError))


if __name__ == "__main__":
    unittest.main()
