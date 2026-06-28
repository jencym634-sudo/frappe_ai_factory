# -*- coding: utf-8 -*-
"""
RequirementAnalyzer module.
Transforms natural language user requirements into structured app specifications.
"""

import time
from typing import Any, Dict, List

from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai.requirement_exceptions import (
    RequirementAnalysisError,
    RequirementParsingError,
)
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.ai.requirement_schema import REQUIREMENT_SCHEMA


class RequirementAnalyzer:
    """
    Transforms natural language application descriptions into structured specs using AI.
    """

    def __init__(self, provider: AIProviderBase) -> None:
        """
        Initializes the RequirementAnalyzer with an AI provider.

        Args:
            provider (AIProviderBase): Injected provider implementation.
        """
        self._provider = provider

    def validate_provider(self) -> bool:
        """
        Validates the injected provider's configuration.

        Returns:
            bool: True if configuration is valid, False otherwise.
        """
        try:
            return self._provider.validate_configuration()
        except Exception:
            return False

    def estimate_cost(self, request: AIRequest) -> float:
        """
        Estimates the cost of the requirement analysis request.

        Args:
            request (AIRequest): The analysis request parameters.

        Returns:
            float: Cost in USD.
        """
        try:
            return self._provider.estimate_cost(request.prompt)
        except Exception as e:
            raise RequirementAnalysisError(f"Cost estimation failed: {str(e)}") from e

    def health_check(self) -> bool:
        """
        Checks if the underlying AI provider is functional.

        Returns:
            bool: True if operational, False otherwise.
        """
        try:
            return self._provider.health_check()
        except Exception:
            return False

    def analyze(self, request: AIRequest) -> RequirementAnalysis:
        """
        Analyzes a natural language requirement and yields a structured specification.

        Args:
            request (AIRequest): Request container containing prompts and hyper-parameters.

        Returns:
            RequirementAnalysis: Strongly typed structured analysis model.

        Raises:
            RequirementAnalysisError: If provider validation or communication fails.
            RequirementParsingError: If provider returns empty or malformed structure.
        """
        if not self.validate_provider():
            raise RequirementAnalysisError("Provider configuration validation failed.")

        built_req = self._build_request(request)

        start_time = time.perf_counter()
        try:
            structured_data = self._provider.generate_structured(
                prompt=built_req.prompt,
                schema=REQUIREMENT_SCHEMA,
                system_prompt=built_req.system_prompt,
                temperature=built_req.temperature,
                max_tokens=built_req.max_tokens,
                top_p=built_req.top_p,
            )
        except Exception as e:
            raise RequirementAnalysisError(f"AI Generation failed: {str(e)}") from e
        
        latency = time.perf_counter() - start_time

        cost = 0.0
        try:
            cost = self._provider.estimate_cost(built_req.prompt)
        except Exception:
            pass

        # Extract provider identifier from metadata or fallback to provider instance.
        provider_id = "unknown"
        if built_req.metadata and "provider" in built_req.metadata:
            provider_id = str(built_req.metadata["provider"])
        elif hasattr(self._provider, "provider_name"):
            provider_id = str(getattr(self._provider, "provider_name"))

        ai_response = AIResponse(
            content="",
            structured_content=structured_data,
            model=built_req.model,
            provider=provider_id,
            estimated_cost=cost,
            latency_seconds=latency,
            finish_reason="stop",
        )

        return self._parse_response(ai_response)

    def _build_request(self, request: AIRequest) -> AIRequest:
        """
        Helper to construct/enrich the AIRequest before execution.
        """
        system_prompt = request.system_prompt or (
            "You are a systems analyst. Analyze requirements and map them exactly "
            "to the requested JSON schema."
        )
        return AIRequest(
            prompt=request.prompt,
            system_prompt=system_prompt,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            top_p=request.top_p,
            frequency_penalty=request.frequency_penalty,
            presence_penalty=request.presence_penalty,
            stop_sequences=request.stop_sequences,
            metadata=request.metadata,
        )

    def _parse_response(self, response: AIResponse) -> RequirementAnalysis:
        """
        Orchestrates validation and construction of the analysis output.
        """
        if response is None:
            raise RequirementParsingError("AIResponse is None.")

        data = response.structured_content
        if data is None or not isinstance(data, dict):
            raise RequirementParsingError("Response structured_content is empty or not a dictionary.")

        self._validate_response(data)
        return self._create_analysis(data, response)

    def _validate_response(self, data: Dict[str, Any]) -> None:
        """
        Enforces strict structure and types on the parsed provider response dictionary.
        """
        # Validate existence of required fields.
        for field_name in REQUIREMENT_SCHEMA["required"]:
            if field_name not in data:
                raise RequirementParsingError(f"Missing required field: {field_name}")

        # Check types and item types.
        str_fields = ["application_name", "application_title", "description"]
        for sf in str_fields:
            if not isinstance(data[sf], str):
                raise RequirementParsingError(f"Field {sf} must be a string.")

        list_str_fields = ["modules", "assumptions", "warnings"]
        for lsf in list_str_fields:
            if not isinstance(data[lsf], list) or not all(isinstance(x, str) for x in data[lsf]):
                raise RequirementParsingError(f"Field {lsf} must be a List[str].")

        list_dict_fields = [
            "doctypes", "reports", "dashboards", "workspaces",
            "roles", "workflows", "integrations", "print_formats", "webforms", "fixtures"
        ]
        for ldf in list_dict_fields:
            if not isinstance(data[ldf], list) or not all(isinstance(x, dict) for x in data[ldf]):
                raise RequirementParsingError(f"Field {ldf} must be a List[Dict[str, Any]].")

        if not isinstance(data["confidence_score"], (int, float)):
            raise RequirementParsingError("Field confidence_score must be a number.")

        score = float(data["confidence_score"])
        if not (0.0 <= score <= 1.0):
            raise RequirementParsingError(
                f"confidence_score ({score}) is outside the permitted range [0.0, 1.0]."
            )

    def _create_analysis(self, data: Dict[str, Any], response: AIResponse) -> RequirementAnalysis:
        """
        Constructs and returns a RequirementAnalysis instance.
        """
        return RequirementAnalysis(
            application_name=data["application_name"],
            application_title=data["application_title"],
            description=data["description"],
            modules=data["modules"],
            doctypes=data["doctypes"],
            reports=data["reports"],
            dashboards=data["dashboards"],
            workspaces=data["workspaces"],
            roles=data["roles"],
            workflows=data["workflows"],
            integrations=data["integrations"],
            assumptions=data["assumptions"],
            warnings=data["warnings"],
            confidence_score=float(data["confidence_score"]),
            print_formats=data["print_formats"],
            webforms=data["webforms"],
            fixtures=data["fixtures"],
            raw_response=response,
        )
