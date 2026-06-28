# -*- coding: utf-8 -*-
"""
AppGenerationOrchestrator module.
Central workflow engine coordinating the end-to-end AI app generation pipeline.
"""

import time
from typing import Any, Dict, List

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.app_generation_exceptions import (
    AppGenerationError,
    AppGenerationExecutionError,
    AppGenerationValidationError,
)
from ai_app_factory.ai.app_generation_models import AppGenerationResult
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai.provider_config import ProviderConfig
from ai_app_factory.ai.provider_factory import ProviderFactory
from ai_app_factory.ai.requirement_analyzer import RequirementAnalyzer
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.ai.template_library import TemplateLibrary


# Template names that will be rendered per generation run.
_GENERATION_TEMPLATES = [
    "doctype_generation",
    "workspace_generation",
    "report_generation",
    "dashboard_generation",
]


class AppGenerationOrchestrator:
    """
    Coordinates the full application generation workflow.

    Wires ProviderFactory, TemplateLibrary, PromptTemplateEngine,
    RequirementAnalyzer, and AIExecutor together without containing
    any provider-specific, parsing, or rendering logic.
    """

    def __init__(
        self,
        provider_factory: ProviderFactory,
        template_library: TemplateLibrary,
        prompt_engine: PromptTemplateEngine,
        requirement_analyzer: RequirementAnalyzer,
        ai_executor: AIExecutor,
    ) -> None:
        """
        Initializes the orchestrator with all required collaborators.

        Args:
            provider_factory (ProviderFactory): Factory for creating provider instances.
            template_library (TemplateLibrary): Library of built-in prompt templates.
            prompt_engine (PromptTemplateEngine): Engine for rendering templates into AIRequests.
            requirement_analyzer (RequirementAnalyzer): Analyzer for structured requirement parsing.
            ai_executor (AIExecutor): Executor for dispatching AI generation requests.
        """
        self._provider_factory = provider_factory
        self._template_library = template_library
        self._prompt_engine = prompt_engine
        self._requirement_analyzer = requirement_analyzer
        self._ai_executor = ai_executor

    def generate(
        self,
        provider_config: ProviderConfig,
        request: AIRequest,
    ) -> AppGenerationResult:
        """
        Executes the end-to-end application generation pipeline.

        Workflow:
            1. Create and initialize provider via ProviderFactory.
            2. Analyze requirements using RequirementAnalyzer.
            3. Load generation templates from TemplateLibrary.
            4. Render templates into AIRequests using PromptTemplateEngine.
            5. Execute rendered requests via AIExecutor.
            6. Aggregate responses and return AppGenerationResult.

        Args:
            provider_config (ProviderConfig): Configuration for the AI provider.
            request (AIRequest): The natural language generation request.

        Returns:
            AppGenerationResult: Complete generation outcome.

        Raises:
            AppGenerationValidationError: If config or request are invalid.
            AppGenerationExecutionError: If any pipeline stage fails.
        """
        if not isinstance(provider_config, ProviderConfig):
            raise AppGenerationValidationError(
                "provider_config must be a ProviderConfig instance."
            )
        if not isinstance(request, AIRequest):
            raise AppGenerationValidationError(
                "request must be an AIRequest instance."
            )

        start_time = time.perf_counter()
        warnings: List[str] = []

        provider = self._create_provider(provider_config)
        analysis = self._analyze_requirements(request)
        warnings.extend(analysis.warnings)

        rendered_requests = self._render_templates(analysis)
        generated_responses = self._execute_generation(rendered_requests)

        elapsed = time.perf_counter() - start_time
        total_cost = sum(r.estimated_cost for r in generated_responses.values())

        return self._build_result(
            analysis=analysis,
            rendered_requests=rendered_requests,
            generated_responses=generated_responses,
            elapsed=elapsed,
            total_cost=total_cost,
            provider_name=self._resolve_provider_name(provider_config),
            warnings=warnings,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _create_provider(self, provider_config: ProviderConfig) -> AIProviderBase:
        """
        Creates and initializes a provider instance via ProviderFactory.

        Args:
            provider_config (ProviderConfig): Provider configuration.

        Returns:
            AIProviderBase: Initialized provider instance.

        Raises:
            AppGenerationExecutionError: If provider creation or initialization fails.
        """
        try:
            return self._provider_factory.create(provider_config)
        except Exception as exc:
            raise AppGenerationExecutionError(
                f"Provider creation failed: {exc}"
            ) from exc

    def _analyze_requirements(self, request: AIRequest) -> RequirementAnalysis:
        """
        Delegates requirement analysis to RequirementAnalyzer.

        Args:
            request (AIRequest): The raw user requirement request.

        Returns:
            RequirementAnalysis: Structured analysis result.

        Raises:
            AppGenerationExecutionError: If analysis fails.
        """
        try:
            return self._requirement_analyzer.analyze(request)
        except Exception as exc:
            raise AppGenerationExecutionError(
                f"Requirement analysis failed: {exc}"
            ) from exc

    def _render_templates(
        self, analysis: RequirementAnalysis
    ) -> Dict[str, AIRequest]:
        """
        Loads and renders generation templates using the analysis context.

        Args:
            analysis (RequirementAnalysis): Structured app specification.

        Returns:
            Dict[str, AIRequest]: Map of template name to rendered AIRequest.

        Raises:
            AppGenerationExecutionError: If template rendering fails.
        """
        rendered: Dict[str, AIRequest] = {}
        variables: Dict[str, Any] = {
            "app_name": analysis.application_name,
            "prompt": analysis.description,
        }

        for template_name in _GENERATION_TEMPLATES:
            if not self._template_library.exists(template_name):
                continue

            template = self._template_library.get(template_name)

            # Register template into engine if not already registered.
            if not self._prompt_engine.template_exists(template_name):
                try:
                    self._prompt_engine.register_template(template)
                except Exception:
                    # Already registered by a concurrent call or previous run — safe to ignore.
                    pass

            # Build per-template variables, falling back gracefully for missing keys.
            render_vars = self._build_render_variables(template.required_variables, variables, analysis)

            try:
                rendered[template_name] = self._prompt_engine.render(template_name, render_vars)
            except Exception as exc:
                raise AppGenerationExecutionError(
                    f"Template rendering failed for '{template_name}': {exc}"
                ) from exc

        return rendered

    def _execute_generation(
        self, rendered_requests: Dict[str, AIRequest]
    ) -> Dict[str, AIResponse]:
        """
        Executes all rendered AIRequests through AIExecutor.

        Args:
            rendered_requests (Dict[str, AIRequest]): Map of template → request.

        Returns:
            Dict[str, AIResponse]: Map of template → response.

        Raises:
            AppGenerationExecutionError: If any execution call fails.
        """
        responses: Dict[str, AIResponse] = {}
        for name, req in rendered_requests.items():
            try:
                responses[name] = self._ai_executor.execute(req)
            except Exception as exc:
                raise AppGenerationExecutionError(
                    f"AI execution failed for template '{name}': {exc}"
                ) from exc
        return responses

    def _build_result(
        self,
        analysis: RequirementAnalysis,
        rendered_requests: Dict[str, AIRequest],
        generated_responses: Dict[str, AIResponse],
        elapsed: float,
        total_cost: float,
        provider_name: str,
        warnings: List[str],
    ) -> AppGenerationResult:
        """
        Constructs the final AppGenerationResult from all pipeline outputs.
        """
        return AppGenerationResult(
            requirement_analysis=analysis,
            generated_requests=rendered_requests,
            generated_responses=generated_responses,
            execution_time_seconds=elapsed,
            estimated_cost=total_cost,
            provider_name=provider_name,
            success=True,
            warnings=warnings,
            metadata={
                "template_count": len(rendered_requests),
                "response_count": len(generated_responses),
            },
        )

    def _build_render_variables(
        self,
        required_variables: List[str],
        base_variables: Dict[str, Any],
        analysis: RequirementAnalysis,
    ) -> Dict[str, Any]:
        """
        Builds a render variable dict satisfying all required_variables for a template.
        Falls back to safe defaults for unknown keys.
        """
        # Extended pool of variables from analysis
        pool: Dict[str, Any] = {
            "app_name": analysis.application_name,
            "prompt": analysis.description,
            "doctype_name": (analysis.doctypes[0]["name"] if analysis.doctypes else "DocType"),
            "workspace_name": (analysis.workspaces[0]["name"] if analysis.workspaces else "Main"),
            "report_name": (analysis.reports[0]["name"] if analysis.reports else "Report"),
            "dashboard_name": (analysis.dashboards[0]["name"] if analysis.dashboards else "Dashboard"),
            "fields": str([d.get("name", "") for d in analysis.doctypes]),
            "query": "SELECT * FROM tabDocType",
        }
        pool.update(base_variables)
        return {k: pool.get(k, f"<{k}>") for k in required_variables}

    def _resolve_provider_name(self, config: ProviderConfig) -> str:
        """Returns the normalized provider name from config."""
        return config.provider_name.strip().lower() if config.provider_name else "unknown"
