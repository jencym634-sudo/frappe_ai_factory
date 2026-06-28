# -*- coding: utf-8 -*-
"""
ApplicationPipeline module.
Coordinates the end-to-end execution of the AI App Factory workflow.
"""

import time
from typing import Any, Dict, List, Optional

from ai_app_factory.ai.ai_models import AIRequest
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.ai.requirement_analyzer import RequirementAnalyzer
from ai_app_factory.builders.build_orchestrator import BuildOrchestrator
from ai_app_factory.builders.builder_models import BuildResult
from ai_app_factory.generators.generation_models import GenerationResult
from ai_app_factory.generators.generation_orchestrator import GenerationOrchestrator
from ai_app_factory.pipelines.pipeline_exceptions import (
    PipelineConfigurationError,
    PipelineExecutionError,
)
from ai_app_factory.pipelines.pipeline_models import PipelineResult
from ai_app_factory.validators.validation_models import ValidationResult
from ai_app_factory.validators.validation_orchestrator import ValidationOrchestrator


class ApplicationPipeline:
    """
    Coordinates the execution of Requirement Analysis, Generation,
    Validation, and Build stages into a unified pipeline flow.
    """

    def __init__(
        self,
        requirement_analyzer: RequirementAnalyzer,
        generation_orchestrator: GenerationOrchestrator,
        validation_orchestrator: ValidationOrchestrator,
        build_orchestrator: BuildOrchestrator,
    ) -> None:
        """
        Initializes the ApplicationPipeline.

        Args:
            requirement_analyzer (RequirementAnalyzer): Analyzer for NL requirements.
            generation_orchestrator (GenerationOrchestrator): Orchestrates generators.
            validation_orchestrator (ValidationOrchestrator): Orchestrates validators.
            build_orchestrator (BuildOrchestrator): Orchestrates builders.

        Raises:
            PipelineConfigurationError: If any collaborator is None or incorrect type.
        """
        deps = {
            "requirement_analyzer": (requirement_analyzer, RequirementAnalyzer),
            "generation_orchestrator": (generation_orchestrator, GenerationOrchestrator),
            "validation_orchestrator": (validation_orchestrator, ValidationOrchestrator),
            "build_orchestrator": (build_orchestrator, BuildOrchestrator),
        }

        for name, (dep, expected_type) in deps.items():
            if dep is None:
                raise PipelineConfigurationError(f"Dependency '{name}' must not be None.")
            if not isinstance(dep, expected_type):
                raise PipelineConfigurationError(
                    f"Dependency '{name}' must be an instance of {expected_type.__name__}."
                )

        self._requirement_analyzer = requirement_analyzer
        self._generation_orchestrator = generation_orchestrator
        self._validation_orchestrator = validation_orchestrator
        self._build_orchestrator = build_orchestrator

    def run(
        self,
        request: AIRequest,
        overwrite: bool = True,
        dry_run: bool = False,
        on_progress: Optional[Any] = None,
    ) -> PipelineResult:
        """
        Executes the full pipeline in a deterministic order.

        Args:
            request (AIRequest): Input requirements for the app.
            overwrite (bool): Whether to overwrite files during build.
            dry_run (bool): If True, skips building phase.
            on_progress (Optional[Callable[[Dict[str, Any]], None]]): Callback for progress updates.

        Returns:
            PipelineResult: The aggregated status of all pipeline stages.

        Raises:
            PipelineExecutionError: On unexpected system or programming exceptions.
        """
        if not isinstance(request, AIRequest):
            raise PipelineExecutionError("request must be a valid AIRequest instance.")

        start_time = time.time()
        stage_times = {
            "analysis": 0.0,
            "generation": 0.0,
            "validation": 0.0,
            "build": 0.0,
        }
        errors: Dict[str, List[str]] = {}
        warnings: List[str] = []

        # Outputs of each stage
        analysis: Optional[RequirementAnalysis] = None
        gen_result: Optional[GenerationResult] = None
        val_result: Optional[ValidationResult] = None
        build_result: Optional[BuildResult] = None

        # Flags for metadata
        validation_passed = False
        build_executed = False

        # 1. Stage 1: Requirement Analysis
        self._emit_progress(on_progress, "analysis", "Analyzing Requirements...", 20)
        analysis = self._analyze_requirements(request, stage_times)

        # 2. Stage 2: Generation
        self._emit_progress(on_progress, "generation", "Generating Artifacts...", 40)
        gen_result = self._generate_artifacts(analysis, stage_times)
        if gen_result.warnings:
            warnings.extend(gen_result.warnings)

        if not gen_result.success:
            self._merge_errors(errors, "generation", gen_result.errors)
            # Stop early
            elapsed = time.time() - start_time
            metadata = self._build_pipeline_metadata(
                stage_times=stage_times,
                counts={"generated": 0, "validated": 0, "built": 0},
                val_passed=validation_passed,
                build_executed=build_executed,
                elapsed_time=elapsed,
            )
            self._emit_progress(on_progress, "complete", "Completed.", 100)
            return PipelineResult(
                analysis=analysis,
                generation_result=gen_result,
                validation_result=None,
                build_result=None,
                success=False,
                execution_time_seconds=elapsed,
                errors=errors,
                warnings=warnings,
                metadata=metadata,
            )

        # 3. Stage 3: Validation
        self._emit_progress(on_progress, "validation", "Validating Artifacts...", 60)
        artifacts = self._collect_generated_artifacts(gen_result)
        val_result = self._validate_artifacts(artifacts, stage_times)
        if val_result.warnings:
            warnings.extend(val_result.warnings)

        validation_passed = val_result.success

        if not val_result.success:
            self._merge_errors(errors, "validation", val_result.errors)
            # Skip build completely
            elapsed = time.time() - start_time
            metadata = self._build_pipeline_metadata(
                stage_times=stage_times,
                counts={"generated": len(artifacts), "validated": len(artifacts), "built": 0},
                val_passed=validation_passed,
                build_executed=build_executed,
                elapsed_time=elapsed,
            )
            self._emit_progress(on_progress, "complete", "Completed.", 100)
            return PipelineResult(
                analysis=analysis,
                generation_result=gen_result,
                validation_result=val_result,
                build_result=None,
                success=False,
                execution_time_seconds=elapsed,
                errors=errors,
                warnings=warnings,
                metadata=metadata,
            )

        # 4. Stage 4: Build / Dry Run
        if dry_run:
            elapsed = time.time() - start_time
            metadata = self._build_pipeline_metadata(
                stage_times=stage_times,
                counts={
                    "generated": len(artifacts),
                    "validated": len(artifacts),
                    "built": 0,
                },
                val_passed=validation_passed,
                build_executed=False,
                elapsed_time=elapsed,
            )
            self._emit_progress(on_progress, "complete", "Dry Run Completed.", 100)
            return PipelineResult(
                analysis=analysis,
                generation_result=gen_result,
                validation_result=val_result,
                build_result=None,
                success=True,
                execution_time_seconds=elapsed,
                errors=errors,
                warnings=warnings,
                metadata=metadata,
            )

        build_executed = True
        self._emit_progress(on_progress, "build", "Building Application...", 80)
        build_result = self._build_artifacts(artifacts, overwrite, stage_times)
        
        if not build_result.success:
            self._merge_errors(errors, "build", build_result.errors)

        success = len(errors) == 0
        elapsed = time.time() - start_time
        
        metadata = self._build_pipeline_metadata(
            stage_times=stage_times,
            counts={
                "generated": len(artifacts),
                "validated": len(artifacts),
                "built": len(build_result.successful_builds) if build_result.success else 0,
            },
            val_passed=validation_passed,
            build_executed=build_executed,
            elapsed_time=elapsed,
        )

        self._emit_progress(on_progress, "complete", "Completed.", 100)
        return PipelineResult(
            analysis=analysis,
            generation_result=gen_result,
            validation_result=val_result,
            build_result=build_result,
            success=success,
            execution_time_seconds=elapsed,
            errors=errors,
            warnings=warnings,
            metadata=metadata,
        )

    def _emit_progress(self, on_progress: Optional[Any], stage: str, message: str, percentage: int) -> None:
        if on_progress is not None:
            try:
                on_progress({
                    "stage": stage,
                    "message": message,
                    "percentage": percentage,
                    "timestamp": time.time(),
                })
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Private SRP helpers
    # ------------------------------------------------------------------

    def _analyze_requirements(
        self, request: AIRequest, stage_times: Dict[str, float]
    ) -> RequirementAnalysis:
        """
        Executes and times the Requirement Analysis stage.
        """
        start = time.time()
        try:
            res = self._requirement_analyzer.analyze(request)
            stage_times["analysis"] = time.time() - start
            return res
        except Exception as exc:
            wrapped = PipelineExecutionError(f"Requirement Analysis failed: {exc}")
            wrapped.__cause__ = exc
            raise wrapped

    def _generate_artifacts(
        self, analysis: RequirementAnalysis, stage_times: Dict[str, float]
    ) -> GenerationResult:
        """
        Executes and times the Generation stage.
        """
        start = time.time()
        try:
            res = self._generation_orchestrator.generate(analysis)
            stage_times["generation"] = time.time() - start
            return res
        except Exception as exc:
            wrapped = PipelineExecutionError(f"Generation failed: {exc}")
            wrapped.__cause__ = exc
            raise wrapped

    def _collect_generated_artifacts(self, gen_result: GenerationResult) -> List[Any]:
        """
        Flattens generated artifacts into an ordered list.
        Order: DocTypes, Workspaces, Reports, Dashboards, Print Formats, Web Forms, Fixtures.
        """
        return (
            gen_result.generated_doctypes
            + gen_result.generated_workspaces
            + gen_result.generated_reports
            + gen_result.generated_dashboards
            + gen_result.generated_print_formats
            + gen_result.generated_webforms
            + gen_result.generated_fixtures
        )

    def _validate_artifacts(
        self, artifacts: List[Any], stage_times: Dict[str, float]
    ) -> ValidationResult:
        """
        Executes and times the Validation stage.
        """
        start = time.time()
        try:
            res = self._validation_orchestrator.validate(artifacts)
            stage_times["validation"] = time.time() - start
            return res
        except Exception as exc:
            wrapped = PipelineExecutionError(f"Validation failed: {exc}")
            wrapped.__cause__ = exc
            raise wrapped

    def _build_artifacts(
        self, artifacts: List[Any], overwrite: bool, stage_times: Dict[str, float]
    ) -> BuildResult:
        """
        Executes and times the Build stage.
        """
        start = time.time()
        try:
            res = self._build_orchestrator.build(artifacts, overwrite=overwrite)
            stage_times["build"] = time.time() - start
            return res
        except Exception as exc:
            wrapped = PipelineExecutionError(f"Build failed: {exc}")
            wrapped.__cause__ = exc
            raise wrapped

    def _build_pipeline_metadata(
        self,
        stage_times: Dict[str, float],
        counts: Dict[str, int],
        val_passed: bool,
        build_executed: bool,
        elapsed_time: float,
    ) -> Dict[str, Any]:
        """
        Compiles execution summary statistics.
        """
        return {
            "pipeline_execution_order": ["analysis", "generation", "validation", "build"],
            "stage_execution_times": stage_times,
            "artifact_counts": {
                "generated": counts.get("generated", 0),
                "validated": counts.get("validated", 0),
                "built": counts.get("built", 0),
            },
            "generated_artifacts": counts.get("generated", 0),
            "validated_artifacts": counts.get("validated", 0),
            "built_artifacts": counts.get("built", 0),
            "validation_passed": val_passed,
            "build_executed": build_executed,
            "total_execution_time": elapsed_time,
        }

    def _merge_errors(
        self, errors: Dict[str, List[str]], key: str, stage_errors: Dict[str, Any]
    ) -> None:
        """
        Merges error collections from stages into the unified errors collection.
        """
        for k, v in stage_errors.items():
            combined_key = f"{key}.{k}"
            if isinstance(v, list):
                errors.setdefault(combined_key, []).extend(v)
            else:
                errors.setdefault(combined_key, []).append(str(v))
