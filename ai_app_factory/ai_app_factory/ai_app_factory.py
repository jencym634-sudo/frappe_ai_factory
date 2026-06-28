# -*- coding: utf-8 -*-
"""
AIAppFactory facade module.
Exposes a single, high-level API for the complete AI App Factory framework.
"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from ai_app_factory.ai.ai_models import AIRequest
from ai_app_factory.ai_app_factory.ai_app_factory_exceptions import (
    AIAppFactoryConfigurationError,
    AIAppFactoryExecutionError,
)
from ai_app_factory.pipelines.application_pipeline import ApplicationPipeline
from ai_app_factory.pipelines.pipeline_models import PipelineResult


class AIAppFactory:
    """
    Public facade exposing unified framework operations.
    This class is the only entry point consumed by external interfaces.
    """

    def __init__(self, pipeline: ApplicationPipeline) -> None:
        """
        Initializes the AIAppFactory facade.

        Args:
            pipeline (ApplicationPipeline): The underlying application pipeline.

        Raises:
            AIAppFactoryConfigurationError: If pipeline is None or invalid type.
        """
        if pipeline is None:
            raise AIAppFactoryConfigurationError("pipeline must not be None.")
        if not isinstance(pipeline, ApplicationPipeline):
            raise AIAppFactoryConfigurationError(
                "pipeline must be an instance of ApplicationPipeline."
            )
        self._pipeline = pipeline

    @classmethod
    def create_default(cls) -> "AIAppFactory":
        """
        Factory method to bootstrap the complete AIAppFactory dependency graph.

        Returns:
            AIAppFactory: A fully-configured framework instance.
        """
        try:
            from ai_app_factory.bootstrap import Bootstrap
            return Bootstrap().build()
        except Exception as exc:
            wrapped = AIAppFactoryConfigurationError(
                f"Failed to bootstrap default AIAppFactory: {exc}"
            )
            wrapped.__cause__ = exc
            raise wrapped

    def generate_application(
        self,
        request: AIRequest,
        overwrite: bool = True,
        dry_run: bool = False,
        on_progress: Optional[Any] = None,
    ) -> PipelineResult:
        """
        Primary entry point to generate a complete application from requirements.

        Args:
            request (AIRequest): Structured or raw natural language request.
            overwrite (bool): Whether to overwrite files on build.
            dry_run (bool): If True, skips building phase.
            on_progress (Optional[Callable[[Dict[str, Any]], None]]): Callback for progress updates.

        Returns:
            PipelineResult: The consolidated execution result.

        Raises:
            AIAppFactoryExecutionError: If an unexpected error occurs during execution.
        """
        if not isinstance(request, AIRequest):
            raise AIAppFactoryExecutionError("request must be an instance of AIRequest.")

        try:
            return self._pipeline.run(
                request,
                overwrite=overwrite,
                dry_run=dry_run,
                on_progress=on_progress,
            )
        except Exception as exc:
            wrapped = AIAppFactoryExecutionError(f"Application generation failed: {exc}")
            wrapped.__cause__ = exc
            raise wrapped

    def health_check(self) -> bool:
        """
        Verifies that all pipeline components are correctly initialized.

        Returns:
            bool: True if pipeline is operational, False otherwise.
        """
        try:
            if not self._pipeline:
                return False
            # Check private attributes safely
            has_analyzer = getattr(self._pipeline, "_requirement_analyzer", None) is not None
            has_gen = getattr(self._pipeline, "_generation_orchestrator", None) is not None
            has_val = getattr(self._pipeline, "_validation_orchestrator", None) is not None
            has_build = getattr(self._pipeline, "_build_orchestrator", None) is not None

            return all([has_analyzer, has_gen, has_val, has_build])
        except Exception:
            return False

    def version(self) -> Dict[str, Any]:
        """
        Returns structured framework and versioning details.

        Returns:
            Dict[str, Any]: Versioning metadata.
        """
        return {
            "framework": "AI App Factory",
            "version": "1.0.0",
            "pipeline_version": "1.0.0",
            "supported_generators": 7,
            "supported_validators": 7,
            "supported_builders": 7,
        }

    def supported_artifacts(self) -> List[str]:
        """
        Lists all artifacts generated and built by this framework.

        Returns:
            List[str]: Artifact type tags.
        """
        return [
            "doctypes",
            "workspaces",
            "reports",
            "dashboards",
            "print_formats",
            "webforms",
            "fixtures",
        ]

    def supported_pipeline(self) -> List[str]:
        """
        Lists execution phases in execution sequence.

        Returns:
            List[str]: Pipeline phase names.
        """
        return ["requirement_analysis", "generation", "validation", "build"]

    def configuration(self) -> Dict[str, Any]:
        """
        Exposes a safe, read-only configuration snapshot of the framework.

        Returns:
            Dict[str, Any]: Configuration details.
        """
        return {
            "pipeline_configured": self._pipeline is not None,
            "framework_version": "1.0.0",
            "supported_generators": 7,
            "supported_validators": 7,
            "supported_builders": 7,
        }
