# -*- coding: utf-8 -*-
"""
Unit tests for DocTypeGenerator.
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
from ai_app_factory.generators.doctype_generator import DocTypeGenerator
from ai_app_factory.generators.doctype_generator_exceptions import (
    DocTypeGenerationError,
    DocTypeGeneratorError,
    DocTypeValidationError,
)
from ai_app_factory.generators.doctype_generator_models import GeneratedDocType


def _make_analysis(**overrides) -> RequirementAnalysis:
    defaults = dict(
        application_name="library_app",
        application_title="Library Management System",
        description="Manages books and members.",
        modules=["Library"],
        doctypes=[{"name": "Book", "fields": [{"fieldname": "title", "fieldtype": "Data"}]}],
        reports=[],
        dashboards=[],
        workspaces=[],
        roles=[],
        workflows=[],
        integrations=[],
        assumptions=[],
        warnings=[],
        confidence_score=0.9,
        raw_response=None,
    )
    defaults.update(overrides)
    return RequirementAnalysis(**defaults)


def _make_valid_json_definition(name: str = "Book") -> Dict:
    return {
        "name": name,
        "module": "Library",
        "fields": [{"fieldname": "title", "fieldtype": "Data", "label": "Title"}],
        "permissions": [{"role": "System Manager", "read": 1}],
    }


class TestDocTypeGenerator(unittest.TestCase):
    """Validates DocTypeGenerator generation, parsing, validation, and error handling."""

    def setUp(self) -> None:
        self.mock_prompt_engine = MagicMock(spec=PromptTemplateEngine)
        self.mock_ai_executor = MagicMock(spec=AIExecutor)
        self.generator = DocTypeGenerator(
            prompt_engine=self.mock_prompt_engine,
            ai_executor=self.mock_ai_executor,
        )
        self.analysis = _make_analysis()

        # Default happy-path mocks
        self.mock_prompt_engine.render.return_value = AIRequest(prompt="Generate Book DocType.")
        valid_def = _make_valid_json_definition("Book")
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
        """Verify generate() raises DocTypeValidationError on invalid input type."""
        with self.assertRaises(DocTypeValidationError):
            self.generator.generate("not_an_analysis")  # type: ignore

    # ------------------------------------------------------------------
    # Successful Generation
    # ------------------------------------------------------------------

    def test_generate_returns_list_of_generated_doctypes(self) -> None:
        """Verify generate() returns one GeneratedDocType per DocType in analysis."""
        results = self.generator.generate(self.analysis)
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], GeneratedDocType)

    def test_generate_doctype_name_is_correct(self) -> None:
        """Verify generated DocType has the correct name from the analysis spec."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].name, "Book")

    def test_generate_multiple_doctypes(self) -> None:
        """Verify generate() produces one result per DocType in analysis."""
        analysis = _make_analysis(doctypes=[
            {"name": "Book", "fields": []},
            {"name": "Member", "fields": []},
        ])
        self.mock_ai_executor.execute.side_effect = [
            AIResponse(content=json.dumps(_make_valid_json_definition("Book"))),
            AIResponse(content=json.dumps(_make_valid_json_definition("Member"))),
        ]
        results = self.generator.generate(analysis)
        self.assertEqual(len(results), 2)
        names = {r.name for r in results}
        self.assertIn("Book", names)
        self.assertIn("Member", names)

    def test_generate_empty_doctypes_returns_empty_list(self) -> None:
        """Verify generate() returns an empty list when analysis has no doctypes."""
        analysis = _make_analysis(doctypes=[])
        results = self.generator.generate(analysis)
        self.assertEqual(results, [])

    def test_generate_delegates_render_to_prompt_engine(self) -> None:
        """Verify generate() calls prompt_engine.render() for each DocType."""
        self.generator.generate(self.analysis)
        self.mock_prompt_engine.render.assert_called_once()

    def test_generate_delegates_execute_to_ai_executor(self) -> None:
        """Verify generate() calls ai_executor.execute() for each DocType."""
        self.generator.generate(self.analysis)
        self.mock_ai_executor.execute.assert_called_once()

    # ------------------------------------------------------------------
    # Structured Content Path
    # ------------------------------------------------------------------

    def test_generate_uses_structured_content_when_present(self) -> None:
        """Verify generate() uses AIResponse.structured_content when available."""
        valid_def = _make_valid_json_definition("Book")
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
        """Verify generate() raises DocTypeGenerationError if rendering fails."""
        self.mock_prompt_engine.render.side_effect = Exception("Render failure")
        with self.assertRaises(DocTypeGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Template rendering failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # AI Execution Failure
    # ------------------------------------------------------------------

    def test_generate_ai_execution_failure_raises(self) -> None:
        """Verify generate() raises DocTypeGenerationError if AI execution fails."""
        self.mock_ai_executor.execute.side_effect = Exception("AI error")
        with self.assertRaises(DocTypeGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("AI execution failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # JSON Parsing Failures
    # ------------------------------------------------------------------

    def test_generate_invalid_json_raises(self) -> None:
        """Verify generate() raises DocTypeGenerationError for non-JSON content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="not json")
        with self.assertRaises(DocTypeGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_generate_empty_content_raises(self) -> None:
        """Verify generate() raises DocTypeGenerationError for empty response content."""
        self.mock_ai_executor.execute.return_value = AIResponse(content="")
        with self.assertRaises(DocTypeGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("Empty AI response", str(ctx.exception))

    def test_generate_json_list_raises(self) -> None:
        """Verify generate() raises DocTypeGenerationError if response is a JSON list."""
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps([1, 2, 3]))
        with self.assertRaises(DocTypeGenerationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("not a JSON object", str(ctx.exception))

    def test_generate_strips_markdown_code_fences(self) -> None:
        """Verify generate() strips markdown code fences from response content."""
        valid_def = _make_valid_json_definition("Book")
        fenced = f"```json\n{json.dumps(valid_def)}\n```"
        self.mock_ai_executor.execute.return_value = AIResponse(content=fenced)
        results = self.generator.generate(self.analysis)
        self.assertEqual(len(results), 1)

    # ------------------------------------------------------------------
    # Validation Failures
    # ------------------------------------------------------------------

    def test_generate_missing_required_field_raises(self) -> None:
        """Verify generate() raises DocTypeValidationError for missing required JSON fields."""
        incomplete = {"name": "Book"}  # Missing 'module' and 'fields'
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(incomplete))
        with self.assertRaises(DocTypeValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("missing required fields", str(ctx.exception))

    def test_generate_non_list_fields_raises(self) -> None:
        """Verify generate() raises DocTypeValidationError if 'fields' is not a list."""
        bad = {"name": "Book", "module": "Library", "fields": "not_a_list"}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(bad))
        with self.assertRaises(DocTypeValidationError) as ctx:
            self.generator.generate(self.analysis)
        self.assertIn("must be a list", str(ctx.exception))

    def test_generate_spec_missing_name_raises(self) -> None:
        """Verify generate() raises DocTypeValidationError for spec with missing name."""
        analysis = _make_analysis(doctypes=[{"fields": []}])  # No 'name' key
        with self.assertRaises(DocTypeValidationError) as ctx:
            self.generator.generate(analysis)
        self.assertIn("missing a valid 'name'", str(ctx.exception))

    # ------------------------------------------------------------------
    # Metadata Preservation
    # ------------------------------------------------------------------

    def test_generate_metadata_contains_field_count(self) -> None:
        """Verify metadata includes field_count from the generated definition."""
        results = self.generator.generate(self.analysis)
        self.assertIn("field_count", results[0].metadata)
        self.assertEqual(results[0].metadata["field_count"], 1)

    def test_generate_metadata_preserves_original_spec(self) -> None:
        """Verify metadata preserves the original doctype spec from RequirementAnalysis."""
        results = self.generator.generate(self.analysis)
        self.assertIn("original_spec", results[0].metadata)
        self.assertEqual(results[0].metadata["original_spec"]["name"], "Book")

    def test_generate_permissions_default_when_absent(self) -> None:
        """Verify default permissions are applied when not in generated definition."""
        no_perms = {"name": "Book", "module": "Library", "fields": []}
        self.mock_ai_executor.execute.return_value = AIResponse(content=json.dumps(no_perms))
        results = self.generator.generate(self.analysis)
        self.assertGreater(len(results[0].permissions), 0)

    def test_generate_module_from_analysis_application_name(self) -> None:
        """Verify the module field is taken from analysis.application_name."""
        results = self.generator.generate(self.analysis)
        self.assertEqual(results[0].module, "library_app")

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from DocTypeGeneratorError."""
        self.assertTrue(issubclass(DocTypeValidationError, DocTypeGeneratorError))
        self.assertTrue(issubclass(DocTypeGenerationError, DocTypeGeneratorError))


if __name__ == "__main__":
    unittest.main()
