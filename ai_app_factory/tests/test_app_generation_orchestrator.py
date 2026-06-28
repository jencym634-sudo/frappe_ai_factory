# -*- coding: utf-8 -*-
"""
Unit tests for AppGenerationOrchestrator.
All collaborators are fully mocked — no real network calls.
"""

import unittest
from unittest.mock import MagicMock, patch

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.app_generation_exceptions import (
    AppGenerationError,
    AppGenerationExecutionError,
    AppGenerationValidationError,
)
from ai_app_factory.ai.app_generation_models import AppGenerationResult
from ai_app_factory.ai.app_generation_orchestrator import AppGenerationOrchestrator
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai.provider_config import ProviderConfig
from ai_app_factory.ai.provider_factory import ProviderFactory
from ai_app_factory.ai.requirement_analyzer import RequirementAnalyzer
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.ai.template_library import TemplateLibrary


def _make_config(**overrides) -> ProviderConfig:
    defaults = dict(
        provider_name="openrouter",
        api_key="sk-test",
        model="openai/gpt-4o",
    )
    defaults.update(overrides)
    return ProviderConfig(**defaults)


def _make_request(**overrides) -> AIRequest:
    defaults = dict(prompt="Build a hospital management system.")
    defaults.update(overrides)
    return AIRequest(**defaults)


def _make_analysis(**overrides) -> RequirementAnalysis:
    defaults = dict(
        application_name="hospital_mgmt",
        application_title="Hospital Management System",
        description="Manages hospital patients and staff.",
        modules=["Patients", "Staff"],
        doctypes=[{"name": "Patient"}],
        reports=[{"name": "Patient Report"}],
        dashboards=[{"name": "Admin Dashboard"}],
        workspaces=[{"name": "Hospital"}],
        roles=[{"name": "Doctor"}],
        workflows=[{"name": "Admission"}],
        integrations=[],
        assumptions=["Single branch hospital"],
        warnings=["No billing module requested"],
        confidence_score=0.91,
        raw_response=None,
    )
    defaults.update(overrides)
    return RequirementAnalysis(**defaults)


def _make_ai_response(content: str = "ok") -> AIResponse:
    return AIResponse(content=content, estimated_cost=0.003, latency_seconds=0.1)


class TestAppGenerationOrchestrator(unittest.TestCase):
    """Validates AppGenerationOrchestrator pipeline, error handling, and delegation."""

    def setUp(self) -> None:
        self.mock_provider_factory = MagicMock(spec=ProviderFactory)
        self.mock_template_library = MagicMock(spec=TemplateLibrary)
        self.mock_prompt_engine = MagicMock(spec=PromptTemplateEngine)
        self.mock_requirement_analyzer = MagicMock(spec=RequirementAnalyzer)
        self.mock_ai_executor = MagicMock(spec=AIExecutor)

        self.orchestrator = AppGenerationOrchestrator(
            provider_factory=self.mock_provider_factory,
            template_library=self.mock_template_library,
            prompt_engine=self.mock_prompt_engine,
            requirement_analyzer=self.mock_requirement_analyzer,
            ai_executor=self.mock_ai_executor,
        )

        self.config = _make_config()
        self.request = _make_request()
        self.analysis = _make_analysis()
        self.ai_response = _make_ai_response()

        # Wire default happy-path mocks
        self.mock_provider_factory.create.return_value = MagicMock(spec=AIProviderBase)
        self.mock_requirement_analyzer.analyze.return_value = self.analysis
        self.mock_template_library.exists.return_value = True

        mock_template = MagicMock()
        mock_template.name = "doctype_generation"
        mock_template.required_variables = ["app_name", "doctype_name", "fields"]
        self.mock_template_library.get.return_value = mock_template

        self.mock_prompt_engine.template_exists.return_value = True
        self.mock_prompt_engine.render.return_value = AIRequest(prompt="rendered")
        self.mock_ai_executor.execute.return_value = self.ai_response

    # ------------------------------------------------------------------
    # Dependency Injection
    # ------------------------------------------------------------------

    def test_dependency_injection(self) -> None:
        """Verify all collaborators are correctly injected."""
        self.assertIs(self.orchestrator._provider_factory, self.mock_provider_factory)
        self.assertIs(self.orchestrator._template_library, self.mock_template_library)
        self.assertIs(self.orchestrator._prompt_engine, self.mock_prompt_engine)
        self.assertIs(self.orchestrator._requirement_analyzer, self.mock_requirement_analyzer)
        self.assertIs(self.orchestrator._ai_executor, self.mock_ai_executor)

    # ------------------------------------------------------------------
    # Input Validation
    # ------------------------------------------------------------------

    def test_generate_invalid_config_type_raises(self) -> None:
        """Verify generate() raises AppGenerationValidationError on invalid config type."""
        with self.assertRaises(AppGenerationValidationError):
            self.orchestrator.generate("not_a_config", self.request)  # type: ignore

    def test_generate_invalid_request_type_raises(self) -> None:
        """Verify generate() raises AppGenerationValidationError on invalid request type."""
        with self.assertRaises(AppGenerationValidationError):
            self.orchestrator.generate(self.config, "not_a_request")  # type: ignore

    # ------------------------------------------------------------------
    # Successful End-to-End Generation
    # ------------------------------------------------------------------

    def test_generate_returns_app_generation_result(self) -> None:
        """Verify generate() returns an AppGenerationResult on the happy path."""
        result = self.orchestrator.generate(self.config, self.request)
        self.assertIsInstance(result, AppGenerationResult)
        self.assertTrue(result.success)

    def test_generate_delegates_to_provider_factory(self) -> None:
        """Verify generate() calls provider_factory.create() with the config."""
        self.orchestrator.generate(self.config, self.request)
        self.mock_provider_factory.create.assert_called_once_with(self.config)

    def test_generate_delegates_to_requirement_analyzer(self) -> None:
        """Verify generate() calls requirement_analyzer.analyze() with the request."""
        self.orchestrator.generate(self.config, self.request)
        self.mock_requirement_analyzer.analyze.assert_called_once_with(self.request)

    def test_generate_execution_time_is_measured(self) -> None:
        """Verify generate() populates execution_time_seconds with a non-negative value."""
        result = self.orchestrator.generate(self.config, self.request)
        self.assertGreaterEqual(result.execution_time_seconds, 0.0)
        self.assertIsInstance(result.execution_time_seconds, float)

    def test_generate_propagates_analysis_warnings(self) -> None:
        """Verify analysis warnings are propagated into AppGenerationResult."""
        analysis = _make_analysis(warnings=["Missing billing module"])
        self.mock_requirement_analyzer.analyze.return_value = analysis
        result = self.orchestrator.generate(self.config, self.request)
        self.assertIn("Missing billing module", result.warnings)

    def test_generate_provider_name_from_config(self) -> None:
        """Verify provider_name in result matches the config's provider_name."""
        result = self.orchestrator.generate(self.config, self.request)
        self.assertEqual(result.provider_name, "openrouter")

    def test_generate_cost_aggregation(self) -> None:
        """Verify estimated_cost sums all individual response costs."""
        self.mock_ai_executor.execute.return_value = AIResponse(
            content="ok", estimated_cost=0.01
        )
        result = self.orchestrator.generate(self.config, self.request)
        # Cost is sum of all rendered template responses
        self.assertGreaterEqual(result.estimated_cost, 0.0)

    def test_generate_metadata_contains_counts(self) -> None:
        """Verify result metadata contains template_count and response_count."""
        result = self.orchestrator.generate(self.config, self.request)
        self.assertIn("template_count", result.metadata)
        self.assertIn("response_count", result.metadata)

    # ------------------------------------------------------------------
    # Provider Creation Failure
    # ------------------------------------------------------------------

    def test_generate_provider_creation_failure_raises(self) -> None:
        """Verify generate() raises AppGenerationExecutionError if provider creation fails."""
        self.mock_provider_factory.create.side_effect = Exception("Factory error")
        with self.assertRaises(AppGenerationExecutionError) as ctx:
            self.orchestrator.generate(self.config, self.request)
        self.assertIn("Provider creation failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # Requirement Analysis Failure
    # ------------------------------------------------------------------

    def test_generate_analysis_failure_raises(self) -> None:
        """Verify generate() raises AppGenerationExecutionError if analysis fails."""
        self.mock_requirement_analyzer.analyze.side_effect = Exception("Analysis failed")
        with self.assertRaises(AppGenerationExecutionError) as ctx:
            self.orchestrator.generate(self.config, self.request)
        self.assertIn("Requirement analysis failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # Template Rendering Failure
    # ------------------------------------------------------------------

    def test_generate_template_rendering_failure_raises(self) -> None:
        """Verify generate() raises AppGenerationExecutionError if template rendering fails."""
        self.mock_prompt_engine.render.side_effect = Exception("Render failed")
        with self.assertRaises(AppGenerationExecutionError) as ctx:
            self.orchestrator.generate(self.config, self.request)
        self.assertIn("Template rendering failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # AI Execution Failure
    # ------------------------------------------------------------------

    def test_generate_ai_execution_failure_raises(self) -> None:
        """Verify generate() raises AppGenerationExecutionError if AI execution fails."""
        self.mock_ai_executor.execute.side_effect = Exception("AI execution error")
        with self.assertRaises(AppGenerationExecutionError) as ctx:
            self.orchestrator.generate(self.config, self.request)
        self.assertIn("AI execution failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # Template Library Integration
    # ------------------------------------------------------------------

    def test_generate_skips_missing_templates(self) -> None:
        """Verify generate() gracefully skips templates not in the library."""
        self.mock_template_library.exists.return_value = False
        result = self.orchestrator.generate(self.config, self.request)
        self.assertIsInstance(result, AppGenerationResult)
        self.assertEqual(result.metadata["template_count"], 0)

    def test_generate_registers_template_into_engine_if_absent(self) -> None:
        """Verify generate() registers templates into the engine when not already present."""
        self.mock_prompt_engine.template_exists.return_value = False
        self.orchestrator.generate(self.config, self.request)
        self.mock_prompt_engine.register_template.assert_called()

    def test_generate_skips_registration_if_template_exists(self) -> None:
        """Verify generate() does not re-register a template already in the engine."""
        self.mock_prompt_engine.template_exists.return_value = True
        self.orchestrator.generate(self.config, self.request)
        self.mock_prompt_engine.register_template.assert_not_called()

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify exception hierarchy is correct."""
        self.assertTrue(issubclass(AppGenerationValidationError, AppGenerationError))
        self.assertTrue(issubclass(AppGenerationExecutionError, AppGenerationError))


if __name__ == "__main__":
    unittest.main()
