# -*- coding: utf-8 -*-
"""
Unit tests for FixtureGenerator.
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
from ai_app_factory.generators.fixture_generator import FixtureGenerator
from ai_app_factory.generators.fixture_generator_exceptions import (
    FixtureGenerationError,
    FixtureGeneratorError,
    FixtureValidationError,
)
from ai_app_factory.generators.fixture_generator_models import GeneratedFixture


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
        webforms=[],
        fixtures=[{"fixture_type": "Custom Field", "name": "Patient custom fields"}],
        confidence_score=0.88,
        raw_response=None,
    )
    defaults.update(overrides)
    return RequirementAnalysis(**defaults)


def _make_valid_definition(fixture_type: str = "Custom Field", name: str = "Patient custom fields") -> Dict:
    return {
        "fixture_type": fixture_type,
        "name": name,
        "records": [{"fieldname": "middle_name", "label": "Middle Name", "fieldtype": "Data"}],
    }


class TestFixtureGenerator(unittest.TestCase):
    """Validates FixtureGenerator generation, parsing, validation, and error handling."""

    def setUp(self) -> None:
        self.mock_prompt_engine = MagicMock(spec=PromptTemplateEngine)
        self.mock_ai_executor = MagicMock(spec=AIExecutor)
        self.generator = FixtureGenerator(
            prompt_engine=self.mock_prompt_engine,
            ai_executor=self.mock_ai_executor,
        )
        self.analysis = _make_analysis()

        # Default happy-path mocks
        self.mock_prompt_engine.render.return_value = AIRequest(prompt="Generate Patient custom fields fixtures.")
        valid_def = _make_valid_definition("Custom Field", "Patient custom fields")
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
        """Verify generate() raises FixtureValidationError on invalid input type."""
        with self.assertRaises(FixtureValidationError):
            self.generator.generate("not_an_analysis")  # type: ignore

    def test_generate_fixtures_not_a_list_raises(self) -> None:
        """Verify generate() raises FixtureValidationError if fixtures is not a list."""
        analysis = _make_analysis(fixtures="not_a_list")  # type: ignore
        with self.assertRaises(FixtureValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("fixtures section must be a list", str(ctx.exception))

    # ------------------------------------------------------------------
    # Successful Generation
    # ------------------------------------------------------------------

    def test_generate_returns_list_of_generated_fixtures(self) -> None:
        """Verify generate() returns one GeneratedFixture per fixture in analysis."""
        results = self.generator.generate(self.analysis)
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], GeneratedFixture)

    def test_generate_fixture_type_and_name_are_correct(self) -> None:
        """Verify generated fixture has the correct fixture_type and name."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].fixture_type, "Custom Field")
        self.assertEqual(results[0].name, "Patient custom fields")

    def test_generate_multiple_fixtures(self) -> None:
        """Verify generate() produces one result per fixture in analysis."""
        analysis = _make_analysis(fixtures=[
            {"fixture_type": "Custom Field A", "name": "Field A"},
            {"fixture_type": "Custom Field B", "name": "Field B"},
        ])
        self.mock_ai_executor.execute.side_effect = [
            AIResponse(content=json.dumps(_make_valid_definition("Custom Field A", "Field A"))),
            AIResponse(content=json.dumps(_make_valid_definition("Custom Field B", "Field B"))),
        ]
        results = self.generator.generate(analysis)
        self.assertEqual(len(results), 2)
        names = {r.name for r in results}
        self.assertIn("Field A", names)
        self.assertIn("Field B", names)

    def test_generate_empty_fixtures_returns_empty_list(self) -> None:
        """Verify generate() returns an empty list when analysis has no fixtures."""
        analysis = _make_analysis(fixtures=[])
        results = self.generator.generate(analysis)
        self.assertEqual(results, [])

    def test_generate_delegates_render_to_prompt_engine(self) -> None:
        """Verify generate() calls prompt_engine.render() for each fixture."""
        self.generator.generate(self.analysis)
        self.mock_prompt_engine.render.assert_called_once()

    def test_generate_delegates_execute_to_ai_executor(self) -> None:
        """Verify generate() calls ai_executor.execute() for each fixture."""
        self.generator.generate(self.analysis)
        self.mock_ai_executor.execute.assert_called_once()

    # ------------------------------------------------------------------
    # Structured Content Path
    # ------------------------------------------------------------------

    def test_generate_uses_structured_content_when_present(self) -> None:
        """Verify generate() prefers AIResponse.structured_content over content text."""
        valid_def = _make_valid_definition("Custom Field", "Patient custom fields")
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
        """Verify generate() raises FixtureGenerationError if rendering fails."""
        self.mock_prompt_engine.render.side_effect = Exception("Render failure")
        with self.assertRaises(FixtureGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Template rendering failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # AI Execution Failure
    # ------------------------------------------------------------------

    def test_generate_ai_execution_failure_raises(self) -> None:
        """Verify generate() raises FixtureGenerationError if AI execution fails."""
        self.mock_ai_executor.execute.side_effect = Exception("AI error")
        with self.assertRaises(FixtureGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("AI execution failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # JSON Parsing Failures
    # ------------------------------------------------------------------

    def test_generate_invalid_json_raises(self) -> None:
        """Verify generate() raises FixtureGenerationError for non-JSON content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="not json")
        with self.assertRaises(FixtureGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_generate_empty_content_raises(self) -> None:
        """Verify generate() raises FixtureGenerationError for empty response content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="")
        with self.assertRaises(FixtureGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Empty AI response", str(ctx.exception))

    def test_generate_json_array_raises(self) -> None:
        """Verify generate() raises FixtureGenerationError if response is a JSON array."""
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps([1, 2, 3]))
        with self.assertRaises(FixtureGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not a JSON object", str(ctx.exception))

    def test_generate_strips_markdown_code_fences(self) -> None:
        """Verify generate() strips markdown code fences from response content."""
        valid_def = _make_valid_definition("Custom Field", "Patient custom fields")
        fenced = f"```json\n{json.dumps(valid_def)}\n```"
        self.mock_ai_executor.execute.return_value = AIResponse(content=fenced)
        results = self.generator.generate(self.analysis)
        self.assertEqual(len(results), 1)

    # ------------------------------------------------------------------
    # Validation Failures
    # ------------------------------------------------------------------

    def test_generate_missing_required_field_raises(self) -> None:
        """Verify generate() raises FixtureValidationError for missing required fields."""
        incomplete = {"name": "Patient custom fields"}  # Missing 'fixture_type'
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(incomplete))
        with self.assertRaises(FixtureValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("missing required fields", str(ctx.exception))

    def test_generate_invalid_records_type_raises(self) -> None:
        """Verify generate() raises FixtureValidationError if records is not a list."""
        bad = {"fixture_type": "Custom Field", "name": "Patient custom fields", "records": "not_a_list"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(FixtureValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_records_with_non_dict_items_raises(self) -> None:
        """Verify generate() raises FixtureValidationError if records contains non-dicts."""
        bad = {"fixture_type": "Custom Field", "name": "Patient custom fields", "records": ["not_a_dict"]}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(FixtureValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must contain only dicts", str(ctx.exception))

    def test_generate_spec_missing_fixture_type_raises(self) -> None:
        """Verify generate() raises FixtureValidationError for spec with missing fixture_type."""
        analysis = _make_analysis(fixtures=[{"name": "Fixture"}])
        with self.assertRaises(FixtureValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'fixture_type'", str(ctx.exception))

    def test_generate_spec_missing_name_raises(self) -> None:
        """Verify generate() raises FixtureValidationError for spec with missing name."""
        analysis = _make_analysis(fixtures=[{"fixture_type": "Custom Field"}])
        with self.assertRaises(FixtureValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'name'", str(ctx.exception))

    # ------------------------------------------------------------------
    # Metadata Preservation
    # ------------------------------------------------------------------

    def test_generate_metadata_contains_record_count(self) -> None:
        """Verify metadata contains record_count."""
        results = self.generator.generate(self.analysis)
        meta = results[0].metadata
        self.assertIn("record_count", meta)
        self.assertEqual(meta["record_count"], 1)

    def test_generate_metadata_preserves_original_spec(self) -> None:
        """Verify metadata preserves the original fixture spec."""
        results = self.generator.generate(self.analysis)
        self.assertIn("original_spec", results[0].metadata)
        self.assertEqual(results[0].metadata["original_spec"]["name"], "Patient custom fields")

    def test_generate_optional_lists_default_to_empty(self) -> None:
        """Verify records default to empty lists when absent."""
        minimal = {"fixture_type": "Custom Field", "name": "Patient custom fields"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(minimal))
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].records, [])

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from FixtureGeneratorError."""
        self.assertTrue(issubclass(FixtureValidationError, FixtureGeneratorError))
        self.assertTrue(issubclass(FixtureGenerationError, FixtureGeneratorError))

    # ------------------------------------------------------------------
    # Helper Methods
    # ------------------------------------------------------------------

    def test_helper_extract_fixture_type(self) -> None:
        """Verify private _extract_fixture_type helper method."""
        spec = {"fixture_type": "  Custom Field  ", "name": "Test"}
        self.assertEqual(self.generator._extract_fixture_type(spec), "Custom Field")

    def test_helper_extract_name(self) -> None:
        """Verify private _extract_name helper method."""
        spec = {"fixture_type": "Custom Field", "name": "  Test  "}
        self.assertEqual(self.generator._extract_name(spec), "Test")


if __name__ == "__main__":
    unittest.main()
