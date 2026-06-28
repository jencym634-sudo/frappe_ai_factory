# -*- coding: utf-8 -*-
"""
AIExecutor module.
Centralized AI execution orchestrator — provider-agnostic, retry-capable.
"""

import time
import uuid
from typing import Any, Dict, Optional

from ai_app_factory.ai.ai_executor_exceptions import (
    AIExecutionError,
    AIRetryExceededError,
)
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.provider_base import AIProviderBase


_DEFAULT_MAX_RETRIES = 3


class AIExecutor:
    """
    Centralized orchestrator for executing AI requests through an injected provider.

    Responsibilities:
    - Validate provider before execution.
    - Dispatch text and structured generation requests.
    - Measure latency and estimate cost.
    - Populate standardized AIResponse objects.
    - Retry transient failures up to a configurable limit.
    """

    def __init__(
        self,
        provider: AIProviderBase,
        max_retries: int = _DEFAULT_MAX_RETRIES,
    ) -> None:
        """
        Initializes the AIExecutor with an injected provider.

        Args:
            provider (AIProviderBase): A concrete AI provider implementation.
            max_retries (int): Maximum retry attempts for transient failures.

        Raises:
            ValueError: If max_retries is negative.
        """
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative.")
        self._provider = provider
        self._max_retries = max_retries

    def health_check(self) -> bool:
        """
        Delegates health check to the underlying provider.

        Returns:
            bool: True if provider is operational, False otherwise.
        """
        try:
            return self._provider.health_check()
        except Exception:
            return False

    def estimate_cost(self, request: AIRequest) -> float:
        """
        Estimates the cost of executing a request.

        Args:
            request (AIRequest): The request to estimate.

        Returns:
            float: Estimated cost in USD.

        Raises:
            AIExecutionError: If cost estimation fails.
        """
        try:
            return self._provider.estimate_cost(request.prompt)
        except Exception as exc:
            raise AIExecutionError(f"Cost estimation failed: {exc}") from exc

    def execute(self, request: AIRequest) -> AIResponse:
        """
        Executes a standard text generation request.

        Args:
            request (AIRequest): The generation request.

        Returns:
            AIResponse: Standardized response with content, metrics, and metadata.

        Raises:
            AIExecutionError: If provider configuration is invalid.
            AIRetryExceededError: If all retry attempts are exhausted.
        """
        self._assert_provider_valid()

        def _call() -> str:
            return self._provider.generate(
                prompt=request.prompt,
                system_prompt=request.system_prompt,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                top_p=request.top_p,
            )

        content, latency = self._execute_with_retry(_call)
        cost = self._safe_estimate_cost(request)
        provider_id = self._resolve_provider_id(request)

        return self._build_response(
            content=content,
            structured_content=None,
            model=request.model,
            provider=provider_id,
            estimated_cost=cost,
            latency_seconds=latency,
        )

    def execute_structured(
        self, request: AIRequest, schema: Dict[str, Any]
    ) -> AIResponse:
        """
        Executes a structured JSON generation request.

        Args:
            request (AIRequest): The generation request.
            schema (Dict[str, Any]): Target JSON schema for structured output.

        Returns:
            AIResponse: Standardized response with structured_content and metrics.

        Raises:
            AIExecutionError: If provider configuration is invalid.
            AIRetryExceededError: If all retry attempts are exhausted.
        """
        self._assert_provider_valid()

        def _call() -> Dict[str, Any]:
            return self._provider.generate_structured(
                prompt=request.prompt,
                schema=schema,
                system_prompt=request.system_prompt,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                top_p=request.top_p,
            )

        structured, latency = self._execute_with_retry(_call)
        cost = self._safe_estimate_cost(request)
        provider_id = self._resolve_provider_id(request)

        return self._build_response(
            content="",
            structured_content=structured,
            model=request.model,
            provider=provider_id,
            estimated_cost=cost,
            latency_seconds=latency,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _assert_provider_valid(self) -> None:
        """Raises AIExecutionError if provider configuration is not valid."""
        try:
            is_valid = self._provider.validate_configuration()
        except Exception as exc:
            raise AIExecutionError(
                f"Provider configuration check raised an error: {exc}"
            ) from exc

        if not is_valid:
            raise AIExecutionError(
                "Provider configuration is invalid. Aborting execution."
            )

    def _execute_with_retry(self, call) -> tuple:
        """
        Executes a callable with retry logic for transient failures.

        Args:
            call: A zero-argument callable wrapping the provider call.

        Returns:
            tuple: (result, latency_seconds)

        Raises:
            AIRetryExceededError: If all attempts fail.
        """
        last_exc: Optional[Exception] = None

        for attempt in range(1, self._max_retries + 2):
            try:
                start = time.perf_counter()
                result = call()
                latency = time.perf_counter() - start
                return result, latency
            except Exception as exc:
                last_exc = exc
                if attempt > self._max_retries:
                    break

        raise AIRetryExceededError(
            f"All {self._max_retries + 1} execution attempt(s) failed. "
            f"Last error: {last_exc}"
        ) from last_exc

    def _measure_latency(self, call) -> tuple:
        """
        Wraps a callable to measure its wall-clock execution time.

        Args:
            call: A zero-argument callable.

        Returns:
            tuple: (result, latency_seconds)
        """
        start = time.perf_counter()
        result = call()
        return result, time.perf_counter() - start

    def _safe_estimate_cost(self, request: AIRequest) -> float:
        """Returns cost estimate or 0.0 if estimation fails."""
        try:
            return self._provider.estimate_cost(request.prompt)
        except Exception:
            return 0.0

    def _resolve_provider_id(self, request: AIRequest) -> str:
        """
        Resolves the provider identifier without coupling to concrete class names.
        Priority: request.metadata["provider"] > provider.provider_name attribute > "unknown"
        """
        if request.metadata and "provider" in request.metadata:
            return str(request.metadata["provider"])
        if hasattr(self._provider, "provider_name"):
            return str(getattr(self._provider, "provider_name"))
        return "unknown"

    def _build_response(
        self,
        content: str,
        structured_content: Optional[Dict[str, Any]],
        model: str,
        provider: str,
        estimated_cost: float,
        latency_seconds: float,
        finish_reason: str = "stop",
        request_id: str = "",
    ) -> AIResponse:
        """
        Constructs a standardized AIResponse object.

        Args:
            content (str): Text generation output.
            structured_content (Optional[Dict]): Structured JSON output if applicable.
            model (str): Model identifier used for the request.
            provider (str): Provider identifier string.
            estimated_cost (float): Estimated cost in USD.
            latency_seconds (float): Measured wall-clock latency.
            finish_reason (str): Reason the generation completed.
            request_id (str): Optional unique request identifier.

        Returns:
            AIResponse: Fully populated response object.
        """
        return AIResponse(
            content=content,
            structured_content=structured_content,
            model=model,
            provider=provider,
            estimated_cost=estimated_cost,
            latency_seconds=latency_seconds,
            finish_reason=finish_reason,
            request_id=request_id or str(uuid.uuid4()),
        )
