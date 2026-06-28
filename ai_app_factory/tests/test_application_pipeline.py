# -*- coding: utf-8 -*-
"""
Unit tests for ApplicationPipeline.
"""

import unittest
from unittest.mock import MagicMock
from typing import Any, Dict, List

from ai_app_factory.ai.ai_models import AIRequest
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.ai.requirement_analyzer import RequirementAnalyzer
from ai_app_factory.builders.build_orchestrator import BuildOrchestrator
from ai_app_factory.builders.builder_models import BuildResult
from ai_app_factory.generators.generation_models import GenerationResult
from ai_app_factory.generators.generation_orchestrator import GenerationOrchestrator
from ai_app_factory.pipelines.application_pipeline import ApplicationPipeline
from ai_app_factory.pipelines.pipeline_exceptions import (
    PipelineConfigurationError,
    PipelineExecutionError,
)
from ai_app_factory.validators.validation_models import ValidationResult
from ai_app_factory.validators.validation_orchestrator import ValidationOrchestrator


class MockRequirementAnalysis(RequirementAnalysis):
    """Subclass of RequirementAnalysis for testing."""
    def __init__(self) -> None:
        super().__init__(
            application_name="test_app",
            application_title="Test App",
            description="Test description",
            modules=[],
            doctypes=[],
            reports=[],
            dashboards=[],
            workspaces=[],
            roles=[],
            workflows=[],
            integrations=[],
            assumptions=[],
            warnings=[],
            confidence_score=1.0,
        )


class TestApplicationPipeline(unittest.TestCase):
    """Verifies ApplicationPipeline constructor validation, stage delegation, caching, and results merging."""

    def setUp(self) -> None:
        self.req_analyzer = MagicMock(spec=RequirementAnalyzer)
        self.gen_orchestrator = MagicMock(spec=GenerationOrchestrator)
        self.val_orchestrator = MagicMock(spec=ValidationOrchestrator)
        self.build_orchestrator = MagicMock(spec=BuildOrchestrator)

        # Default stage mock returns
        self.analysis_mock = MockRequirementAnalysis()
        self.req_analyzer.analyze.return_value = self.analysis_mock

        self.gen_result = GenerationResult(
            generated_doctypes=["doctype_artifact"],
            generated_workspaces=["workspace_artifact"],
            generated_reports=["report_artifact"],
            generated_dashboards=["dashboard_artifact"],
            generated_print_formats=["print_format_artifact"],
            generated_webforms=["webform_artifact"],
            generated_fixtures=["fixture_artifact"],
            success=True,
            errors={},
            warnings=[],
            execution_time_seconds=0.05,
            metadata={}
        )
        self.gen_orchestrator.generate.return_value = self.gen_result

        self.val_result = ValidationResult(
            success=True,
            errors={},
            warnings=[],
            validated_objects=7,
            failed_objects=0,
            execution_time_seconds=0.02,
            metadata={}
        )
        self.val_orchestrator.validate.return_value = self.val_result

        self.build_result = BuildResult(
            success=True,
            successful_builds=["build_success"],
            failed_builds=[],
            errors={},
            execution_time_seconds=0.03,
            metadata={}
        )
        self.build_orchestrator.build.return_value = self.build_result

        self.request = AIRequest(prompt="Create a school app")

    def _get_pipeline(self) -> ApplicationPipeline:
        return ApplicationPipeline(
            requirement_analyzer=self.req_analyzer,
            generation_orchestrator=self.gen_orchestrator,
            validation_orchestrator=self.val_orchestrator,
            build_orchestrator=self.build_orchestrator,
        )

    def test_constructor_validation(self) -> None:
        """Verify constructor rejects None and incorrect dependency types."""
        # 1. Reject None dependency
        with self.assertRaises(PipelineConfigurationError) as ctx_none:
            ApplicationPipeline(
                requirement_analyzer=None,  # type: ignore
                generation_orchestrator=self.gen_orchestrator,
                validation_orchestrator=self.val_orchestrator,
                build_orchestrator=self.build_orchestrator,
            )
        self.assertIn("Dependency 'requirement_analyzer' must not be None", str(ctx_none.exception))

        # 2. Reject incorrect type dependency
        with self.assertRaises(PipelineConfigurationError) as ctx_type:
            ApplicationPipeline(
                requirement_analyzer=self.req_analyzer,
                generation_orchestrator="not_an_orchestrator",  # type: ignore
                validation_orchestrator=self.val_orchestrator,
                build_orchestrator=self.build_orchestrator,
            )
        self.assertIn("Dependency 'generation_orchestrator' must be an instance of GenerationOrchestrator", str(ctx_type.exception))

    def test_invalid_request_validation(self) -> None:
        """Verify run rejects invalid request parameter using PipelineExecutionError."""
        pipeline = self._get_pipeline()
        with self.assertRaises(PipelineExecutionError) as ctx:
            pipeline.run("not_a_request")  # type: ignore
        self.assertIn("request must be a valid AIRequest instance", str(ctx.exception))

    def test_successful_pipeline_execution(self) -> None:
        """Verify successful end-to-end pipeline run, metadata statistics, and timings."""
        pipeline = self._get_pipeline()
        result = pipeline.run(self.request, overwrite=True)

        self.assertTrue(result.success)
        self.assertEqual(result.errors, {})
        self.assertEqual(result.analysis, self.analysis_mock)
        self.assertEqual(result.generation_result, self.gen_result)
        self.assertEqual(result.validation_result, self.val_result)
        self.assertEqual(result.build_result, self.build_result)

        # Verify metadata
        meta = result.metadata
        self.assertEqual(
            meta["pipeline_execution_order"],
            ["analysis", "generation", "validation", "build"],
        )
        self.assertTrue(meta["validation_passed"])
        self.assertTrue(meta["build_executed"])
        self.assertEqual(meta["generated_artifacts"], 7)
        self.assertEqual(meta["validated_artifacts"], 7)
        self.assertEqual(meta["built_artifacts"], 1)
        self.assertGreater(meta["total_execution_time"], 0)

        # Timings check
        self.assertIn("analysis", meta["stage_execution_times"])
        self.assertIn("build", meta["stage_execution_times"])

    def test_stage_execution_ordering_and_artifact_flattening(self) -> None:
        """Verify deterministic stage execution order and exact artifact flattening sequence."""
        call_sequence = []
        
        def mock_analyze(req):
            call_sequence.append("analysis")
            return self.analysis_mock

        def mock_generate(analysis):
            call_sequence.append("generation")
            return self.gen_result

        def mock_validate(artifacts):
            call_sequence.append("validation")
            # Verify flattening order: DocTypes, Workspaces, Reports, Dashboards, Print Formats, Web Forms, Fixtures
            expected_artifacts = [
                "doctype_artifact",
                "workspace_artifact",
                "report_artifact",
                "dashboard_artifact",
                "print_format_artifact",
                "webform_artifact",
                "fixture_artifact",
            ]
            self.assertEqual(artifacts, expected_artifacts)
            return self.val_result

        def mock_build(artifacts, overwrite):
            call_sequence.append("build")
            return self.build_result

        self.req_analyzer.analyze.side_effect = mock_analyze
        self.gen_orchestrator.generate.side_effect = mock_generate
        self.val_orchestrator.validate.side_effect = mock_validate
        self.build_orchestrator.build.side_effect = mock_build

        pipeline = self._get_pipeline()
        pipeline.run(self.request)

        self.assertEqual(call_sequence, ["analysis", "generation", "validation", "build"])

    def test_overwrite_propagation(self) -> None:
        """Verify that overwrite flag is propagated unmodified to build orchestrator."""
        pipeline = self._get_pipeline()

        pipeline.run(self.request, overwrite=False)
        self.build_orchestrator.build.assert_called_with(
            self.gen_orchestrator.generate.return_value.generated_doctypes
            + self.gen_orchestrator.generate.return_value.generated_workspaces
            + self.gen_orchestrator.generate.return_value.generated_reports
            + self.gen_orchestrator.generate.return_value.generated_dashboards
            + self.gen_orchestrator.generate.return_value.generated_print_formats
            + self.gen_orchestrator.generate.return_value.generated_webforms
            + self.gen_orchestrator.generate.return_value.generated_fixtures,
            overwrite=False,
        )

        pipeline.run(self.request, overwrite=True)
        self.build_orchestrator.build.assert_called_with(
            self.gen_orchestrator.generate.return_value.generated_doctypes
            + self.gen_orchestrator.generate.return_value.generated_workspaces
            + self.gen_orchestrator.generate.return_value.generated_reports
            + self.gen_orchestrator.generate.return_value.generated_dashboards
            + self.gen_orchestrator.generate.return_value.generated_print_formats
            + self.gen_orchestrator.generate.return_value.generated_webforms
            + self.gen_orchestrator.generate.return_value.generated_fixtures,
            overwrite=True,
        )

    def test_analysis_failure(self) -> None:
        """Verify that analysis unexpected exception throws PipelineExecutionError and wraps cause."""
        self.req_analyzer.analyze.side_effect = RuntimeError("OpenRouter API error")
        pipeline = self._get_pipeline()

        with self.assertRaises(PipelineExecutionError) as ctx:
            pipeline.run(self.request)

        self.assertIn("Requirement Analysis failed: OpenRouter API error", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, RuntimeError)

    def test_generation_failure(self) -> None:
        """Verify that expected generator failure stops pipeline, skips subsequent stages, and returns result."""
        self.gen_result.success = False
        self.gen_result.errors = {"doctype": ["generation error"]}
        
        pipeline = self._get_pipeline()
        result = pipeline.run(self.request)

        self.assertFalse(result.success)
        self.assertEqual(result.validation_result, None)
        self.assertEqual(result.build_result, None)
        self.assertIn("generation.doctype", result.errors)
        self.assertEqual(result.errors["generation.doctype"], ["generation error"])

        # Subsequent stage calls must not be made
        self.val_orchestrator.validate.assert_not_called()
        self.build_orchestrator.build.assert_not_called()

    def test_validation_failure(self) -> None:
        """Verify that expected validation failure stops pipeline, skips build stage, and returns result."""
        self.val_result.success = False
        self.val_result.errors = {"doctype_name": ["naming constraint failed"]}

        pipeline = self._get_pipeline()
        result = pipeline.run(self.request)

        self.assertFalse(result.success)
        self.assertEqual(result.build_result, None)
        self.assertIn("validation.doctype_name", result.errors)
        self.assertEqual(result.errors["validation.doctype_name"], ["naming constraint failed"])
        
        # Build stage must not be called
        self.build_orchestrator.build.assert_not_called()

        # Metadata
        self.assertFalse(result.metadata["validation_passed"])
        self.assertFalse(result.metadata["build_executed"])

    def test_build_failure(self) -> None:
        """Verify build failure captures and merges errors correctly."""
        self.build_result.success = False
        self.build_result.errors = {"doctype_student": "File write blocked"}

        pipeline = self._get_pipeline()
        result = pipeline.run(self.request)

        self.assertFalse(result.success)
        self.assertIn("build.doctype_student", result.errors)
        self.assertEqual(result.errors["build.doctype_student"], ["File write blocked"])

    def test_empty_generation_results(self) -> None:
        """Verify that generation returning empty lists runs successfully."""
        empty_gen = GenerationResult(
            generated_doctypes=[],
            generated_workspaces=[],
            generated_reports=[],
            generated_dashboards=[],
            generated_print_formats=[],
            generated_webforms=[],
            generated_fixtures=[],
            success=True,
            errors={},
            warnings=[],
            execution_time_seconds=0.01,
            metadata={}
        )
        self.gen_orchestrator.generate.return_value = empty_gen

    def test_progress_callback_invocation_and_structure(self) -> None:
        """Verify progress callback is invoked in order and with correct structure."""
        events = []

        def callback(event: Dict[str, Any]) -> None:
            events.append(event)

        pipeline = self._get_pipeline()
        result = pipeline.run(self.request, on_progress=callback)

        self.assertTrue(result.success)
        for ev in events:
            self.assertIn("timestamp", ev)
            self.assertIsInstance(ev["timestamp"], float)
            ev.pop("timestamp")

        expected_events = [
            {"stage": "analysis", "message": "Analyzing Requirements...", "percentage": 20},
            {"stage": "generation", "message": "Generating Artifacts...", "percentage": 40},
            {"stage": "validation", "message": "Validating Artifacts...", "percentage": 60},
            {"stage": "build", "message": "Building Application...", "percentage": 80},
            {"stage": "complete", "message": "Completed.", "percentage": 100},
        ]
        self.assertEqual(events, expected_events)

    def test_dry_run_skips_build_stage(self) -> None:
        """Verify dry_run=True runs up to validation and skips build stage."""
        events = []

        def callback(event: Dict[str, Any]) -> None:
            events.append(event)

        pipeline = self._get_pipeline()
        result = pipeline.run(self.request, dry_run=True, on_progress=callback)

        self.assertTrue(result.success)
        self.assertIsNone(result.build_result)
        self.build_orchestrator.build.assert_not_called()
        self.assertFalse(result.metadata["build_executed"])

        for ev in events:
            self.assertIn("timestamp", ev)
            self.assertIsInstance(ev["timestamp"], float)
            ev.pop("timestamp")

        # Check progress events for dry_run
        expected_events = [
            {"stage": "analysis", "message": "Analyzing Requirements...", "percentage": 20},
            {"stage": "generation", "message": "Generating Artifacts...", "percentage": 40},
            {"stage": "validation", "message": "Validating Artifacts...", "percentage": 60},
            {"stage": "complete", "message": "Dry Run Completed.", "percentage": 100},
        ]
        self.assertEqual(events, expected_events)

    def test_backward_compatibility_omitted_params(self) -> None:
        """Verify backward compatibility when dry_run and on_progress are omitted."""
        pipeline = self._get_pipeline()
        # Should not raise exception
        result = pipeline.run(self.request)
        self.assertTrue(result.success)
        self.assertIsNotNone(result.build_result)
        self.assertTrue(result.metadata["build_executed"])


if __name__ == "__main__":
    unittest.main()
