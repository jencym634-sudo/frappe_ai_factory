# -*- coding: utf-8 -*-
"""
Unit tests for WorkspaceGenerator.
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
from ai_app_factory.generators.workspace_generator import WorkspaceGenerator
from ai_app_factory.generators.workspace_generator_exceptions import (
    WorkspaceGenerationError,
    WorkspaceGeneratorError,
    WorkspaceValidationError,
)
from ai_app_factory.generators.workspace_generator_models import GeneratedWorkspace


def _make_analysis(**overrides) -> RequirementAnalysis:
    defaults = dict(
        application_name="hospital_app",
        application_title="Hospital Management System",
        description="Manages patients and staff.",
        modules=["Hospital"],
        doctypes=[],
        reports=[],
        dashboards=[],
        workspaces=[{"name": "Hospital", "shortcuts": [{"label": "Patients", "link_to": "Patient"}]}],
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


def _make_valid_definition(name: str = "Hospital") -> Dict:
    return {
        "name": name,
        "label": f"{name} Workspace",
        "charts": [{"chart_name": "Admissions"}],
        "shortcuts": [{"label": "Patients", "link_to": "Patient"}],
        "links": [{"label": "Reports", "link_to": "/reports"}],
    }


class TestWorkspaceGenerator(unittest.TestCase):
    """Validates WorkspaceGenerator generation, parsing, validation, and error handling."""

    def setUp(self) -> None:
        self.mock_prompt_engine = MagicMock(spec=PromptTemplateEngine)
        self.mock_ai_executor = MagicMock(spec=AIExecutor)
        self.generator = WorkspaceGenerator(
            prompt_engine=self.mock_prompt_engine,
            ai_executor=self.mock_ai_executor,
        )
        self.analysis = _make_analysis()

        # Default happy-path mocks
        self.mock_prompt_engine.render.return_value = AIRequest(prompt="Generate Hospital Workspace.")
        valid_def = _make_valid_definition("Hospital")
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
        """Verify generate() raises WorkspaceValidationError on invalid input type."""
        with self.assertRaises(WorkspaceValidationError):
            self.generator.generate("not_an_analysis")  # type: ignore

    # ------------------------------------------------------------------
    # Successful Generation
    # ------------------------------------------------------------------

    def test_generate_returns_list_of_generated_workspaces(self) -> None:
        """Verify generate() returns one GeneratedWorkspace per workspace in analysis."""
        results = self.generator.generate(self.analysis)
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], GeneratedWorkspace)

    def test_generate_workspace_name_is_correct(self) -> None:
        """Verify generated workspace has the correct name from the spec."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].name, "Hospital")

    def test_generate_multiple_workspaces(self) -> None:
        """Verify generate() produces one result per workspace in analysis."""
        analysis = _make_analysis(workspaces=[
            {"name": "Hospital", "shortcuts": []},
            {"name": "Admin", "shortcuts": []},
        ])
        self.mock_ai_executor.execute.side_effect = [
            AIResponse(content=json.dumps(_make_valid_definition("Hospital"))),
            AIResponse(content=json.dumps(_make_valid_definition("Admin"))),
        ]
        results = self.generator.generate(analysis)
        self.assertEqual(len(results), 2)
        names = {r.name for r in results}
        self.assertIn("Hospital", names)
        self.assertIn("Admin", names)

    def test_generate_empty_workspaces_returns_empty_list(self) -> None:
        """Verify generate() returns an empty list when analysis has no workspaces."""
        analysis = _make_analysis(workspaces=[])
        results = self.generator.generate(analysis)
        self.assertEqual(results, [])

    def test_generate_delegates_render_to_prompt_engine(self) -> None:
        """Verify generate() calls prompt_engine.render() for each workspace."""
        self.generator.generate(self.analysis)
        self.mock_prompt_engine.render.assert_called_once()

    def test_generate_delegates_execute_to_ai_executor(self) -> None:
        """Verify generate() calls ai_executor.execute() for each workspace."""
        self.generator.generate(self.analysis)
        self.mock_ai_executor.execute.assert_called_once()

    # ------------------------------------------------------------------
    # Structured Content Path
    # ------------------------------------------------------------------

    def test_generate_uses_structured_content_when_present(self) -> None:
        """Verify generate() prefers AIResponse.structured_content over content text."""
        valid_def = _make_valid_definition("Hospital")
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
        """Verify generate() raises WorkspaceGenerationError if rendering fails."""
        self.mock_prompt_engine.render.side_effect = Exception("Render failure")
        with self.assertRaises(WorkspaceGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Template rendering failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # AI Execution Failure
    # ------------------------------------------------------------------

    def test_generate_ai_execution_failure_raises(self) -> None:
        """Verify generate() raises WorkspaceGenerationError if AI execution fails."""
        self.mock_ai_executor.execute.side_effect = Exception("AI error")
        with self.assertRaises(WorkspaceGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("AI execution failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # JSON Parsing Failures
    # ------------------------------------------------------------------

    def test_generate_invalid_json_raises(self) -> None:
        """Verify generate() raises WorkspaceGenerationError for non-JSON content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="not json")
        with self.assertRaises(WorkspaceGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_generate_empty_content_raises(self) -> None:
        """Verify generate() raises WorkspaceGenerationError for empty response content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="")
        with self.assertRaises(WorkspaceGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Empty AI response", str(ctx.exception))

    def test_generate_json_array_raises(self) -> None:
        """Verify generate() raises WorkspaceGenerationError if response is a JSON array."""
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps([1, 2, 3]))
        with self.assertRaises(WorkspaceGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not a JSON object", str(ctx.exception))

    def test_generate_strips_markdown_code_fences(self) -> None:
        """Verify generate() strips markdown code fences from response content."""
        valid_def = _make_valid_definition("Hospital")
        fenced = f"```json\n{json.dumps(valid_def)}\n```"
        self.mock_ai_executor.execute.return_value = AIResponse(content=fenced)
        results = self.generator.generate(self.analysis)
        self.assertEqual(len(results), 1)

    # ------------------------------------------------------------------
    # Validation Failures
    # ------------------------------------------------------------------

    def test_generate_missing_required_field_raises(self) -> None:
        """Verify generate() raises WorkspaceValidationError for missing required fields."""
        incomplete = {"name": "Hospital"}  # Missing 'label'
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(incomplete))
        with self.assertRaises(WorkspaceValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("missing required fields", str(ctx.exception))

    def test_generate_invalid_charts_type_raises(self) -> None:
        """Verify generate() raises WorkspaceValidationError if charts is not a list."""
        bad = {"name": "Hospital", "label": "Hospital", "charts": "not_a_list"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(WorkspaceValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_invalid_shortcuts_type_raises(self) -> None:
        """Verify generate() raises WorkspaceValidationError if shortcuts is not a list."""
        bad = {"name": "Hospital", "label": "Hospital", "shortcuts": "bad"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(WorkspaceValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_invalid_links_type_raises(self) -> None:
        """Verify generate() raises WorkspaceValidationError if links is not a list."""
        bad = {"name": "Hospital", "label": "Hospital", "links": 42}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(WorkspaceValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_charts_with_non_dict_items_raises(self) -> None:
        """Verify generate() raises WorkspaceValidationError if charts contains non-dicts."""
        bad = {"name": "Hospital", "label": "Hospital", "charts": ["not_a_dict"]}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(WorkspaceValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must contain only dicts", str(ctx.exception))

    def test_generate_spec_missing_name_raises(self) -> None:
        """Verify generate() raises WorkspaceValidationError for spec with missing name."""
        analysis = _make_analysis(workspaces=[{"shortcuts": []}])
        with self.assertRaises(WorkspaceValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'name'", str(ctx.exception))

    # ------------------------------------------------------------------
    # Metadata Preservation
    # ------------------------------------------------------------------

    def test_generate_metadata_contains_counts(self) -> None:
        """Verify metadata contains shortcut_count, chart_count, and link_count."""
        results = self.generator.generate(self.analysis)
        meta = results[0].metadata
        self.assertIn("shortcut_count", meta)
        self.assertIn("chart_count", meta)
        self.assertIn("link_count", meta)

    def test_generate_metadata_preserves_original_spec(self) -> None:
        """Verify metadata preserves the original workspace spec."""
        results = self.generator.generate(self.analysis)
        self.assertIn("original_spec", results[0].metadata)
        self.assertEqual(results[0].metadata["original_spec"]["name"], "Hospital")

    def test_generate_label_from_definition(self) -> None:
        """Verify the label field is taken from the generated JSON definition."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].label, "Hospital Workspace")

    def test_generate_label_defaults_to_name_when_absent(self) -> None:
        """Verify the label defaults to name when absent from the generated definition."""
        no_label = {"name": "Hospital", "label": "Hospital"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(no_label))
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].label, "Hospital")

    def test_generate_optional_lists_default_to_empty(self) -> None:
        """Verify charts/shortcuts/links default to empty lists when absent."""
        minimal = {"name": "Hospital", "label": "Hospital"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(minimal))
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].charts, [])
        self.assertEqual(results[0].shortcuts, [])
        self.assertEqual(results[0].links, [])

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from WorkspaceGeneratorError."""
        self.assertTrue(issubclass(WorkspaceValidationError, WorkspaceGeneratorError))
        self.assertTrue(issubclass(WorkspaceGenerationError, WorkspaceGeneratorError))


if __name__ == "__main__":
    unittest.main()
