# -*- coding: utf-8 -*-
"""
Unit tests for AIExecutor.
All external dependencies and providers are fully mocked.
"""

import unittest
from unittest.mock import MagicMock, patch, call

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_executor_exceptions import (
    AIExecutionError,
    AIRetryExceededError,
)
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.provider_base import AIProviderBase


class TestAIExecutor(unittest.TestCase):
    """Validates AIExecutor execution, retry, cost, health, and response construction."""

    def setUp(self) -> None:
        self.mock_provider = MagicMock(spec=AIProviderBase)
        self.mock_provider.validate_configuration.return_value = True
        self.executor = AIExecutor(provider=self.mock_provider, max_retries=2)
        self.request = AIRequest(prompt="Build a library app.")

    # ------------------------------------------------------------------
    # Dependency Injection
    # ------------------------------------------------------------------

    def test_dependency_injection(self) -> None:
        """Verify provider is correctly injected."""
        self.assertIs(self.executor._provider, self.mock_provider)

    def test_negative_max_retries_raises(self) -> None:
        """Verify negative max_retries raises ValueError."""
        with self.assertRaises(ValueError):
            AIExecutor(provider=self.mock_provider, max_retries=-1)

    # ------------------------------------------------------------------
    # Health Check
    # ------------------------------------------------------------------

    def test_health_check_delegates_to_provider(self) -> None:
        """Verify health_check returns True when provider is healthy."""
        self.mock_provider.health_check.return_value = True
        self.assertTrue(self.executor.health_check())
        self.mock_provider.health_check.assert_called_once()

    def test_health_check_returns_false_on_exception(self) -> None:
        """Verify health_check returns False when provider raises."""
        self.mock_provider.health_check.side_effect = RuntimeError("Down")
        self.assertFalse(self.executor.health_check())

    # ------------------------------------------------------------------
    # Cost Estimation
    # ------------------------------------------------------------------

    def test_estimate_cost_success(self) -> None:
        """Verify cost estimation delegates to provider."""
        self.mock_provider.estimate_cost.return_value = 0.0025
        cost = self.executor.estimate_cost(self.request)
        self.assertEqual(cost, 0.0025)
        self.mock_provider.estimate_cost.assert_called_with(self.request.prompt)

    def test_estimate_cost_raises_on_provider_failure(self) -> None:
        """Verify cost estimation raises AIExecutionError on provider failure."""
        self.mock_provider.estimate_cost.side_effect = Exception("API down")
        with self.assertRaises(AIExecutionError) as ctx:
            self.executor.estimate_cost(self.request)
        self.assertIn("Cost estimation failed", str(ctx.exception))

    # ------------------------------------------------------------------
    # execute() — text generation
    # ------------------------------------------------------------------

    def test_execute_success_returns_ai_response(self) -> None:
        """Verify execute returns a valid AIResponse on successful generation."""
        self.mock_provider.generate.return_value = "Generated text"
        self.mock_provider.estimate_cost.return_value = 0.001

        response = self.executor.execute(self.request)

        self.assertIsInstance(response, AIResponse)
        self.assertEqual(response.content, "Generated text")
        self.assertIsNone(response.structured_content)
        self.assertGreater(response.latency_seconds, 0)
        self.assertEqual(response.finish_reason, "stop")
        self.assertNotEqual(response.request_id, "")

    def test_execute_provider_validation_failure_raises(self) -> None:
        """Verify execute raises AIExecutionError if provider validation fails."""
        self.mock_provider.validate_configuration.return_value = False
        with self.assertRaises(AIExecutionError) as ctx:
            self.executor.execute(self.request)
        self.assertIn("invalid", str(ctx.exception))

    def test_execute_provider_validation_exception_raises(self) -> None:
        """Verify execute raises AIExecutionError if validate_configuration raises."""
        self.mock_provider.validate_configuration.side_effect = RuntimeError("cfg err")
        with self.assertRaises(AIExecutionError) as ctx:
            self.executor.execute(self.request)
        self.assertIn("raised an error", str(ctx.exception))

    def test_execute_uses_metadata_provider_id(self) -> None:
        """Verify execute resolves provider ID from request metadata."""
        self.mock_provider.generate.return_value = "ok"
        self.mock_provider.estimate_cost.return_value = 0.0
        req = AIRequest(prompt="test", metadata={"provider": "openrouter"})
        response = self.executor.execute(req)
        self.assertEqual(response.provider, "openrouter")

    def test_execute_uses_provider_name_attribute(self) -> None:
        """Verify execute falls back to provider.provider_name attribute."""
        self.mock_provider.generate.return_value = "ok"
        self.mock_provider.estimate_cost.return_value = 0.0
        self.mock_provider.provider_name = "gemini-pro"
        response = self.executor.execute(self.request)
        self.assertEqual(response.provider, "gemini-pro")

    def test_execute_falls_back_to_unknown_provider(self) -> None:
        """Verify execute falls back to 'unknown' if no provider identifier available."""
        self.mock_provider.generate.return_value = "ok"
        self.mock_provider.estimate_cost.return_value = 0.0
        # Remove provider_name if it was set
        if hasattr(self.mock_provider, "provider_name"):
            del self.mock_provider.provider_name
        response = self.executor.execute(self.request)
        self.assertEqual(response.provider, "unknown")

    # ------------------------------------------------------------------
    # execute_structured()
    # ------------------------------------------------------------------

    def test_execute_structured_success(self) -> None:
        """Verify execute_structured returns AIResponse with structured_content."""
        schema = {"type": "object", "properties": {"name": {"type": "string"}}}
        self.mock_provider.generate_structured.return_value = {"name": "Library App"}
        self.mock_provider.estimate_cost.return_value = 0.005

        response = self.executor.execute_structured(self.request, schema)

        self.assertIsInstance(response, AIResponse)
        self.assertEqual(response.structured_content, {"name": "Library App"})
        self.assertEqual(response.content, "")
        self.assertGreater(response.latency_seconds, 0)

    def test_execute_structured_provider_validation_failure_raises(self) -> None:
        """Verify execute_structured raises AIExecutionError on validation failure."""
        self.mock_provider.validate_configuration.return_value = False
        with self.assertRaises(AIExecutionError):
            self.executor.execute_structured(self.request, {})

    # ------------------------------------------------------------------
    # Retry Logic
    # ------------------------------------------------------------------

    def test_execute_retries_on_transient_failure(self) -> None:
        """Verify execute retries and succeeds after transient failures."""
        self.mock_provider.generate.side_effect = [
            Exception("transient error 1"),
            Exception("transient error 2"),
            "Generated on third attempt",
        ]
        self.mock_provider.estimate_cost.return_value = 0.0

        response = self.executor.execute(self.request)
        self.assertEqual(response.content, "Generated on third attempt")
        self.assertEqual(self.mock_provider.generate.call_count, 3)

    def test_execute_raises_retry_exceeded_when_all_fail(self) -> None:
        """Verify AIRetryExceededError is raised after all retry attempts fail."""
        self.mock_provider.generate.side_effect = Exception("permanent error")

        with self.assertRaises(AIRetryExceededError) as ctx:
            self.executor.execute(self.request)

        self.assertIn("attempt(s) failed", str(ctx.exception))
        # max_retries=2 means 3 total attempts
        self.assertEqual(self.mock_provider.generate.call_count, 3)

    def test_execute_structured_raises_retry_exceeded(self) -> None:
        """Verify AIRetryExceededError is raised for structured generation after all retries."""
        self.mock_provider.generate_structured.side_effect = Exception("structured fail")

        with self.assertRaises(AIRetryExceededError):
            self.executor.execute_structured(self.request, {})

    def test_zero_retries_fails_immediately(self) -> None:
        """Verify executor with max_retries=0 makes exactly one attempt then raises."""
        executor_no_retry = AIExecutor(provider=self.mock_provider, max_retries=0)
        self.mock_provider.generate.side_effect = Exception("fail")

        with self.assertRaises(AIRetryExceededError):
            executor_no_retry.execute(self.request)

        self.assertEqual(self.mock_provider.generate.call_count, 1)

    # ------------------------------------------------------------------
    # Latency Measurement
    # ------------------------------------------------------------------

    def test_latency_is_measured_and_populated(self) -> None:
        """Verify latency_seconds is non-zero and present in AIResponse."""
        self.mock_provider.generate.return_value = "ok"
        self.mock_provider.estimate_cost.return_value = 0.0

        response = self.executor.execute(self.request)
        self.assertIsInstance(response.latency_seconds, float)
        self.assertGreaterEqual(response.latency_seconds, 0.0)

    # ------------------------------------------------------------------
    # Response Construction
    # ------------------------------------------------------------------

    def test_build_response_populates_all_fields(self) -> None:
        """Verify _build_response constructs a fully populated AIResponse."""
        response = self.executor._build_response(
            content="hello",
            structured_content={"key": "val"},
            model="gpt-4",
            provider="openai",
            estimated_cost=0.01,
            latency_seconds=0.5,
            finish_reason="stop",
            request_id="test-id-123",
        )
        self.assertEqual(response.content, "hello")
        self.assertEqual(response.structured_content, {"key": "val"})
        self.assertEqual(response.model, "gpt-4")
        self.assertEqual(response.provider, "openai")
        self.assertEqual(response.estimated_cost, 0.01)
        self.assertEqual(response.latency_seconds, 0.5)
        self.assertEqual(response.finish_reason, "stop")
        self.assertEqual(response.request_id, "test-id-123")

    def test_build_response_auto_generates_request_id(self) -> None:
        """Verify _build_response auto-generates a UUID if request_id is empty."""
        response = self.executor._build_response(
            content="",
            structured_content=None,
            model="",
            provider="",
            estimated_cost=0.0,
            latency_seconds=0.0,
        )
        self.assertNotEqual(response.request_id, "")

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify exception hierarchy is correct."""
        from ai_app_factory.ai.ai_executor_exceptions import AIExecutorError

        self.assertTrue(issubclass(AIExecutionError, AIExecutorError))
        self.assertTrue(issubclass(AIRetryExceededError, AIExecutorError))


if __name__ == "__main__":
    unittest.main()
