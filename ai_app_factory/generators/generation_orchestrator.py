# -*- coding: utf-8 -*-
"""
GenerationOrchestrator module.
Coordinates the execution of all Generator Layer components.
"""

import time
from typing import Any, Dict, List

from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.dashboard_generator import DashboardGenerator
from ai_app_factory.generators.doctype_generator import DocTypeGenerator
from ai_app_factory.generators.fixture_generator import FixtureGenerator
from ai_app_factory.generators.generation_models import GenerationResult
from ai_app_factory.generators.generation_orchestrator_exceptions import (
    GenerationExecutionError,
    GenerationOrchestratorError,
)
from ai_app_factory.generators.print_format_generator import PrintFormatGenerator
from ai_app_factory.generators.report_generator import ReportGenerator
from ai_app_factory.generators.webform_generator import WebFormGenerator
from ai_app_factory.generators.workspace_generator import WorkspaceGenerator


class GenerationOrchestrator:
    """
    Coordinates the Generator Layer by executing concrete generators in a deterministic order,
    collecting artifacts, and aggregating results/errors.
    """

    def __init__(
        self,
        doctype_generator: DocTypeGenerator,
        workspace_generator: WorkspaceGenerator,
        report_generator: ReportGenerator,
        dashboard_generator: DashboardGenerator,
        print_format_generator: PrintFormatGenerator,
        webform_generator: WebFormGenerator,
        fixture_generator: FixtureGenerator,
    ) -> None:
        """
        Initializes the GenerationOrchestrator.

        Args:
            doctype_generator (DocTypeGenerator): The generator for DocTypes.
            workspace_generator (WorkspaceGenerator): The generator for Workspaces.
            report_generator (ReportGenerator): The generator for Reports.
            dashboard_generator (DashboardGenerator): The generator for Dashboards.
            print_format_generator (PrintFormatGenerator): The generator for Print Formats.
            webform_generator (WebFormGenerator): The generator for Web Forms.
            fixture_generator (FixtureGenerator): The generator for Fixtures.

        Raises:
            GenerationOrchestratorError: If configuration or type validation fails.
        """
        generators = {
            "doctype_generator": (doctype_generator, DocTypeGenerator),
            "workspace_generator": (workspace_generator, WorkspaceGenerator),
            "report_generator": (report_generator, ReportGenerator),
            "dashboard_generator": (dashboard_generator, DashboardGenerator),
            "print_format_generator": (print_format_generator, PrintFormatGenerator),
            "webform_generator": (webform_generator, WebFormGenerator),
            "fixture_generator": (fixture_generator, FixtureGenerator),
        }

        for name, (gen, expected_type) in generators.items():
            if gen is None:
                raise GenerationOrchestratorError(f"Dependency '{name}' must not be None.")
            if not isinstance(gen, expected_type):
                raise GenerationOrchestratorError(
                    f"Dependency '{name}' must be an instance of {expected_type.__name__}."
                )

        self._doctype_generator = doctype_generator
        self._workspace_generator = workspace_generator
        self._report_generator = report_generator
        self._dashboard_generator = dashboard_generator
        self._print_format_generator = print_format_generator
        self._webform_generator = webform_generator
        self._fixture_generator = fixture_generator

    def generate(self, analysis: RequirementAnalysis) -> GenerationResult:
        """
        Runs the full generator layer in deterministic order.

        Args:
            analysis (RequirementAnalysis): The parsed user requirements.

        Returns:
            GenerationResult: Merged results containing all generated artifacts, timings, and metadata.

        Raises:
            GenerationExecutionError: If analysis parameter is invalid.
        """
        if not isinstance(analysis, RequirementAnalysis):
            raise GenerationExecutionError("analysis must be a valid RequirementAnalysis instance.")

        start_time = time.time()
        errors: Dict[str, List[str]] = {}
        execution_times: Dict[str, float] = {}

        # 1. Deterministic Execution Pipeline (DocTypes -> Workspaces -> Reports -> Dashboards -> Print Formats -> Web Forms -> Fixtures)
        doctypes = self._execute_generator(self._doctype_generator, "doctype", analysis, errors, execution_times)
        workspaces = self._execute_generator(self._workspace_generator, "workspace", analysis, errors, execution_times)
        reports = self._execute_generator(self._report_generator, "report", analysis, errors, execution_times)
        dashboards = self._execute_generator(self._dashboard_generator, "dashboard", analysis, errors, execution_times)
        print_formats = self._execute_generator(self._print_format_generator, "print_format", analysis, errors, execution_times)
        webforms = self._execute_generator(self._webform_generator, "webform", analysis, errors, execution_times)
        fixtures = self._execute_generator(self._fixture_generator, "fixture", analysis, errors, execution_times)

        elapsed = time.time() - start_time

        return self._merge_results(
            doctypes,
            workspaces,
            reports,
            dashboards,
            print_formats,
            webforms,
            fixtures,
            errors,
            execution_times,
            elapsed,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _execute_generator(
        self,
        generator: Any,
        generator_name: str,
        analysis: RequirementAnalysis,
        errors: Dict[str, List[str]],
        execution_times: Dict[str, float],
    ) -> List[Any]:
        """
        Executes a single generator, times it, validates return types, and logs any failures.
        """
        start = time.time()
        try:
            res = generator.generate(analysis)
            # Validate return type
            if not isinstance(res, list):
                errors[generator_name] = [
                    f"Generator '{generator.__class__.__name__}' returned invalid type: {type(res).__name__} (expected list)."
                ]
                return []
            
            # Record execution time
            execution_times[generator_name] = time.time() - start
            return res

        except Exception as exc:
            wrapped = GenerationExecutionError(
                f"Generator '{generator.__class__.__name__}' raised an exception: {exc}"
            )
            wrapped.__cause__ = exc
            errors[generator_name] = [str(wrapped)]
            execution_times[generator_name] = time.time() - start
            return []

    def _merge_results(
        self,
        doctypes: List[Any],
        workspaces: List[Any],
        reports: List[Any],
        dashboards: List[Any],
        print_formats: List[Any],
        webforms: List[Any],
        fixtures: List[Any],
        errors: Dict[str, List[str]],
        execution_times: Dict[str, float],
        elapsed: float,
    ) -> GenerationResult:
        """
        Packages outcomes into the final GenerationResult object.
        """
        success = len(errors) == 0

        counts = {
            "doctypes": len(doctypes),
            "workspaces": len(workspaces),
            "reports": len(reports),
            "dashboards": len(dashboards),
            "print_formats": len(print_formats),
            "webforms": len(webforms),
            "fixtures": len(fixtures),
        }

        metadata = self._build_metadata(execution_times, counts, errors)

        return GenerationResult(
            generated_doctypes=doctypes,
            generated_workspaces=workspaces,
            generated_reports=reports,
            generated_dashboards=dashboards,
            generated_print_formats=print_formats,
            generated_webforms=webforms,
            generated_fixtures=fixtures,
            success=success,
            errors=errors,
            warnings=[],
            execution_time_seconds=elapsed,
            metadata=metadata,
        )

    def _build_metadata(
        self,
        times: Dict[str, float],
        counts: Dict[str, int],
        errors: Dict[str, List[str]],
    ) -> Dict[str, Any]:
        """
        Compiles structural summary metadata.
        """
        execution_order = [
            "doctype",
            "workspace",
            "report",
            "dashboard",
            "print_format",
            "webform",
            "fixture",
        ]

        successful_generators = [name for name in execution_order if name not in errors]
        failed_generators = [name for name in execution_order if name in errors]
        total_generated = sum(counts.values())

        return {
            "execution_order": execution_order,
            "generator_execution_times": times,
            "artifact_counts": counts,
            "successful_generators": successful_generators,
            "failed_generators": failed_generators,
            "total_generated": total_generated,
        }
