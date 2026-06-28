# -*- coding: utf-8 -*-
"""
BuildOrchestrator module.
Coordinates builder discovery, instance caching, execution delegation, and result aggregation.
"""

import time
from pathlib import Path
from typing import Any, Dict, List, Union

from ai_app_factory.builders.build_orchestrator_exceptions import (
    BuildExecutionError,
    BuildOrchestratorError,
)
from ai_app_factory.builders.builder_models import BuildResult
from ai_app_factory.builders.builder_registry import BuilderRegistry


class BuildOrchestrator:
    """
    Orchestrates the build process of multiple generated artifacts by discovering,
    caching, and delegating to the appropriate concrete builders.
    """

    def __init__(self, builder_registry: BuilderRegistry, output_root: Union[str, Path] = None) -> None:
        """
        Initializes the BuildOrchestrator.

        Args:
            builder_registry (BuilderRegistry): The registry managing builder classes.
            output_root (Union[str, Path], optional): Root directory where builders generate files.

        Raises:
            BuildOrchestratorError: If configuration is invalid.
        """
        if builder_registry is None:
            raise BuildOrchestratorError("builder_registry must not be None.")
        if not isinstance(builder_registry, BuilderRegistry):
            raise BuildOrchestratorError("builder_registry must be an instance of BuilderRegistry.")

        self.builder_registry = builder_registry
        self.output_root = Path(output_root) if output_root is not None else None

    def build(self, artifacts: List[Any], overwrite: bool = True) -> BuildResult:
        """
        Builds a list of artifacts, coordinating builder discovery, delegation, and result merging.

        Args:
            artifacts (List[Any]): The list of artifacts to build.
            overwrite (bool): Whether to overwrite pre-existing files.

        Returns:
            BuildResult: The aggregated build result.
        """
        start_time = time.time()
        errors: Dict[str, str] = {}
        successful_builds: List[Any] = []
        failed_builds: List[Any] = []
        results: List[BuildResult] = []
        
        # Track builder mapping and execution times for metadata
        builder_mapping: Dict[str, str] = {}
        artifact_execution_times: Dict[str, float] = {}

        # 1. Load and cache all builder instances once for this run
        builders = self._load_builders()

        # 2. Process each artifact exactly once
        for artifact in artifacts:
            # Determine artifact key/name for error tracking
            artifact_key = (
                getattr(artifact, "name", None)
                or getattr(artifact, "fixture_type", None)
            )
            if not artifact_key or not isinstance(artifact_key, str):
                artifact_key = type(artifact).__name__

            try:
                # Discover supporting builder
                builder = self._find_builder(artifact, builders)
                if builder is None:
                    # No builder found
                    self._record_failure(
                        errors,
                        "unsupported_artifacts",
                        f"No builder supports artifact of type {type(artifact).__name__}.",
                    )
                    failed_builds.append(artifact)
                    continue

                builder_mapping[artifact_key] = builder.name()

                # Delegate the build
                artifact_start = time.time()
                result = self._build_artifact(builder, artifact, overwrite)
                artifact_elapsed = time.time() - artifact_start
                artifact_execution_times[artifact_key] = artifact_elapsed

                # Verify result is a valid BuildResult
                if not isinstance(result, BuildResult):
                    self._record_failure(
                        errors,
                        artifact_key,
                        f"Builder '{builder.name()}' returned invalid build result type: {type(result).__name__}.",
                    )
                    failed_builds.append(artifact)
                    continue

                # Add to results for merging
                results.append(result)

            except BuildExecutionError as exc:
                self._record_failure(errors, artifact_key, str(exc))
                failed_builds.append(artifact)
            except Exception as exc:
                self._record_failure(
                    errors,
                    artifact_key,
                    f"Unexpected error during orchestration build: {exc}",
                )
                failed_builds.append(artifact)

        elapsed_time = time.time() - start_time

        # 3. Merge individual results and compile final metadata
        return self._merge_build_results(
            results,
            errors,
            successful_builds,
            failed_builds,
            elapsed_time,
            builder_mapping,
            artifact_execution_times,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_builders(self) -> List[Any]:
        """
        Loads and instantiates all registered builders from the registry once.
        """
        builders = []
        for name in self.builder_registry.supported_builders():
            try:
                if self.output_root is not None:
                    builder = self.builder_registry.create(name, self.output_root)
                else:
                    builder = self.builder_registry.create(name)
                builders.append(builder)
            except Exception as exc:
                raise BuildExecutionError(
                    f"Failed to load builder '{name}' from registry: {exc}"
                ) from exc
        return builders

    def _find_builder(self, artifact: Any, builders: List[Any]) -> Any:
        """
        Finds the single builder from the cached instances that supports the artifact.
        """
        matched = [b for b in builders if b.supports(artifact)]

        if not matched:
            return None

        if len(matched) > 1:
            matched_names = [b.name() for b in matched]
            raise BuildExecutionError(
                f"Multiple builders claim support for artifact of type "
                f"{type(artifact).__name__}: {matched_names}."
            )

        return matched[0]

    def _build_artifact(self, builder: Any, artifact: Any, overwrite: bool) -> Any:
        """
        Delegates the build call to the concrete builder.
        """
        return builder.build(artifact, overwrite=overwrite)

    def _record_failure(self, errors: Dict[str, str], key: str, error: str) -> None:
        """
        Records build failure message under a specific key.
        """
        errors[key] = error

    def _merge_build_results(
        self,
        results: List[BuildResult],
        errors: Dict[str, str],
        successful_builds: List[Any],
        failed_builds: List[Any],
        elapsed_time: float,
        builder_mapping: Dict[str, str],
        artifact_execution_times: Dict[str, float],
    ) -> BuildResult:
        """
        Combines individual BuildResults into a consolidated BuildResult.
        """
        # Incorporate errors and list entries from child results
        for res in results:
            successful_builds.extend(res.successful_builds)
            failed_builds.extend(res.failed_builds)
            for k, v in res.errors.items():
                self._record_failure(errors, k, v)

        success = len(errors) == 0

        metadata = self._build_summary_metadata(
            results,
            errors,
            builder_mapping,
            artifact_execution_times,
        )

        return BuildResult(
            success=success,
            successful_builds=successful_builds,
            failed_builds=failed_builds,
            errors=errors,
            execution_time_seconds=elapsed_time,
            metadata=metadata,
        )

    def _build_summary_metadata(
        self,
        results: List[BuildResult],
        errors: Dict[str, str],
        builder_mapping: Dict[str, str],
        artifact_execution_times: Dict[str, float],
    ) -> Dict[str, Any]:
        """
        Compiles structural summary metadata across all build targets.
        """
        builders_used = sorted(list(set(builder_mapping.values())))

        # Define default counts
        artifact_counts = {
            "doctype": 0,
            "workspace": 0,
            "report": 0,
            "dashboard": 0,
            "print_format": 0,
            "web_form": 0,
            "fixture": 0,
        }

        # Map builder class name to count type key
        builder_to_type = {
            "DocTypeBuilder": "doctype",
            "WorkspaceBuilder": "workspace",
            "ReportBuilder": "report",
            "DashboardBuilder": "dashboard",
            "PrintFormatBuilder": "print_format",
            "WebFormBuilder": "web_form",
            "FixtureBuilder": "fixture",
        }

        # Count artifacts based on the builder they mapped to
        for builder_name in builder_mapping.values():
            cleaned_name = builder_name
            if cleaned_name.startswith("Mock"):
                cleaned_name = cleaned_name[4:]
            type_key = builder_to_type.get(cleaned_name)
            if type_key in artifact_counts:
                artifact_counts[type_key] += 1

        successful_count = 0
        failed_count = 0

        # Calculate successful/failed counts
        for res in results:
            successful_count += len(res.successful_builds)
            failed_count += len(res.failed_builds)
        
        # Add failed count for artifacts that failed validation/orchestration discovery
        # (they don't have child results but are in the main errors dict)
        orchestration_failures = len(errors) - len([k for res in results for k in res.errors])
        failed_count += max(0, orchestration_failures)

        total_count = successful_count + failed_count

        return {
            "builders_used": builders_used,
            "builder_mapping": builder_mapping,
            "artifact_counts": artifact_counts,
            "artifact_execution_times": artifact_execution_times,
            "total_artifacts": total_count,
            "successful_artifacts": successful_count,
            "failed_artifacts": failed_count,
        }
