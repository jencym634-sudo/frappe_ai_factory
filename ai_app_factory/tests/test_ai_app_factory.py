# -*- coding: utf-8 -*-
"""
Unit tests for AIAppFactory.
"""

import unittest
from unittest.mock import MagicMock, patch

from ai_app_factory.ai.ai_models import AIRequest
from ai_app_factory.ai_app_factory import (
    AIAppFactory,
    AIAppFactoryConfigurationError,
    AIAppFactoryExecutionError,
)
from ai_app_factory.pipelines.application_pipeline import ApplicationPipeline
from ai_app_factory.pipelines.pipeline_models import PipelineResult


class TestAIAppFactory(unittest.TestCase):
    """
    Validates AIAppFactory API boundaries, delegation, configurations, and exception wrapping.
    """

    def setUp(self) -> None:
        self.mock_pipeline = MagicMock(spec=ApplicationPipeline)
        self.request = AIRequest(prompt="Develop an HR Management system")
        
        self.pipeline_result = PipelineResult(
            analysis=None,
            generation_result=None,
            validation_result=None,
            build_result=None,
            success=True,
            execution_time_seconds=0.15,
            errors={},
            warnings=[],
            metadata={}
        )
        self.mock_pipeline.run.return_value = self.pipeline_result

    def test_constructor_validation(self) -> None:
        """Verify constructor rejects None and invalid dependency types."""
        # 1. Reject None
        with self.assertRaises(AIAppFactoryConfigurationError) as ctx_none:
            AIAppFactory(pipeline=None)  # type: ignore
        self.assertIn("pipeline must not be None", str(ctx_none.exception))

        # 2. Reject incorrect type
        with self.assertRaises(AIAppFactoryConfigurationError) as ctx_type:
            AIAppFactory(pipeline="not_a_pipeline")  # type: ignore
        self.assertIn("pipeline must be an instance of ApplicationPipeline", str(ctx_type.exception))

    def test_generate_application_delegation_and_overwrite(self) -> None:
        """Verify request and overwrite parameters propagate exactly to the pipeline run."""
        factory = AIAppFactory(pipeline=self.mock_pipeline)

        # First run: default overwrite
        res = factory.generate_application(self.request)
        self.assertEqual(res, self.pipeline_result)
        self.mock_pipeline.run.assert_called_with(self.request, overwrite=True, dry_run=False, on_progress=None)

        # Second run: custom overwrite
        factory.generate_application(self.request, overwrite=False)
        self.mock_pipeline.run.assert_called_with(self.request, overwrite=False, dry_run=False, on_progress=None)

    def test_generate_application_forwarding_dry_run_and_progress(self) -> None:
        """Verify dry_run and on_progress are correctly forwarded to the pipeline."""
        factory = AIAppFactory(pipeline=self.mock_pipeline)
        cb = lambda x: None
        factory.generate_application(self.request, dry_run=True, on_progress=cb)
        self.mock_pipeline.run.assert_called_with(self.request, overwrite=True, dry_run=True, on_progress=cb)

    def test_generate_application_invalid_request(self) -> None:
        """Verify generate_application raises AIAppFactoryExecutionError on invalid request."""
        factory = AIAppFactory(pipeline=self.mock_pipeline)
        with self.assertRaises(AIAppFactoryExecutionError) as ctx:
            factory.generate_application("not_a_request")  # type: ignore
        self.assertIn("request must be an instance of AIRequest", str(ctx.exception))

    def test_generate_application_unexpected_exception(self) -> None:
        """Verify unexpected pipeline errors are caught, wrapped, and preserve cause chain."""
        self.mock_pipeline.run.side_effect = RuntimeError("Database down")
        factory = AIAppFactory(pipeline=self.mock_pipeline)

        with self.assertRaises(AIAppFactoryExecutionError) as ctx:
            factory.generate_application(self.request)

        self.assertIn("Application generation failed: Database down", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, RuntimeError)

    def test_health_check(self) -> None:
        """Verify health check logic detects completeness of pipeline configuration."""
        # 1. Fully operational pipeline
        self.mock_pipeline._requirement_analyzer = MagicMock()
        self.mock_pipeline._generation_orchestrator = MagicMock()
        self.mock_pipeline._validation_orchestrator = MagicMock()
        self.mock_pipeline._build_orchestrator = MagicMock()

        factory = AIAppFactory(pipeline=self.mock_pipeline)
        self.assertTrue(factory.health_check())

        # 2. Missing component
        self.mock_pipeline._requirement_analyzer = None
        self.assertFalse(factory.health_check())

    def test_static_info_apis(self) -> None:
        """Verify version, supported artifacts, supported pipeline, and config snapshot return values."""
        factory = AIAppFactory(pipeline=self.mock_pipeline)

        # Version API
        v = factory.version()
        self.assertEqual(v["framework"], "AI App Factory")
        self.assertEqual(v["version"], "1.0.0")

        # Supported artifacts
        artifacts = factory.supported_artifacts()
        self.assertEqual(
            artifacts,
            ["doctypes", "workspaces", "reports", "dashboards", "print_formats", "webforms", "fixtures"]
        )

        # Supported pipeline stages
        pipeline_stages = factory.supported_pipeline()
        self.assertEqual(pipeline_stages, ["requirement_analysis", "generation", "validation", "build"])

        # Read-only configuration snapshot
        cfg = factory.configuration()
        self.assertTrue(cfg["pipeline_configured"])
        self.assertEqual(cfg["framework_version"], "1.0.0")

    def test_multiple_sequential_executions(self) -> None:
        """Verify multiple consecutive executions work correctly without sharing mutable pipeline states."""
        factory = AIAppFactory(pipeline=self.mock_pipeline)

        res1 = factory.generate_application(self.request)
        res2 = factory.generate_application(self.request)
        self.assertEqual(res1, self.pipeline_result)
        self.assertEqual(res2, self.pipeline_result)
        self.assertEqual(self.mock_pipeline.run.call_count, 2)

    def test_create_default_bootstrap(self) -> None:
        """Verify create_default boots the complete dependency graph and returns a valid AIAppFactory."""
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "dummy_test_key"}):
            factory = AIAppFactory.create_default()
            self.assertIsInstance(factory, AIAppFactory)
            self.assertTrue(factory.health_check())

    def test_create_default_bootstrap_failure(self) -> None:
        """Verify create_default wraps bootstrap failures in AIAppFactoryConfigurationError."""
        # Force a bootstrap failure by making os.getenv raise an error
        with patch("os.getenv", side_effect=RuntimeError("OS access error")):
            with self.assertRaises(AIAppFactoryConfigurationError) as ctx:
                AIAppFactory.create_default()
            self.assertIn("Failed to bootstrap default AIAppFactory", str(ctx.exception))
            self.assertIsInstance(ctx.exception.__cause__, RuntimeError)


if __name__ == "__main__":
    unittest.main()
