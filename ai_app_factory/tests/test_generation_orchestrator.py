# -*- coding: utf-8 -*-
"""
Unit tests for GenerationOrchestrator.
"""

import unittest
from unittest.mock import MagicMock
from typing import Any, List

from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.generators.dashboard_generator import DashboardGenerator
from ai_app_factory.generators.doctype_generator import DocTypeGenerator
from ai_app_factory.generators.fixture_generator import FixtureGenerator
from ai_app_factory.generators.generation_orchestrator import GenerationOrchestrator
from ai_app_factory.generators.generation_orchestrator_exceptions import (
    GenerationExecutionError,
    GenerationOrchestratorError,
)
from ai_app_factory.generators.print_format_generator import PrintFormatGenerator
from ai_app_factory.generators.report_generator import ReportGenerator
from ai_app_factory.generators.webform_generator import WebFormGenerator
from ai_app_factory.generators.workspace_generator import WorkspaceGenerator


class MockRequirementAnalysis(RequirementAnalysis):
    """Subclass of RequirementAnalysis for testing."""
    def __init__(self, data: dict = None) -> None:
        if data is None:
            data = {
                "application_name": "test_app",
                "application_title": "Test App",
                "description": "Test description",
                "modules": [],
                "doctypes": [],
                "workspaces": [],
                "reports": [],
                "dashboards": [],
                "print_formats": [],
                "webforms": [],
                "fixtures": [],
                "roles": [],
                "workflows": [],
                "integrations": [],
                "assumptions": [],
                "warnings": [],
                "confidence_score": 1.0,
            }
        super().__init__(**data)


class TestGenerationOrchestrator(unittest.TestCase):
    """Verifies GenerationOrchestrator constructor validation, generator execution, caching, and results merging."""

    def setUp(self) -> None:
        # Create mocks of all seven generator dependencies
        self.doctype_gen = MagicMock(spec=DocTypeGenerator)
        self.workspace_gen = MagicMock(spec=WorkspaceGenerator)
        self.report_gen = MagicMock(spec=ReportGenerator)
        self.dashboard_gen = MagicMock(spec=DashboardGenerator)
        self.print_format_gen = MagicMock(spec=PrintFormatGenerator)
        self.webform_gen = MagicMock(spec=WebFormGenerator)
        self.fixture_gen = MagicMock(spec=FixtureGenerator)

        # Set default mock return values to empty lists
        self.doctype_gen.generate.return_value = []
        self.workspace_gen.generate.return_value = []
        self.report_gen.generate.return_value = []
        self.dashboard_gen.generate.return_value = []
        self.print_format_gen.generate.return_value = []
        self.webform_gen.generate.return_value = []
        self.fixture_gen.generate.return_value = []

    def _get_orchestrator(self) -> GenerationOrchestrator:
        return GenerationOrchestrator(
            doctype_generator=self.doctype_gen,
            workspace_generator=self.workspace_gen,
            report_generator=self.report_gen,
            dashboard_generator=self.dashboard_gen,
            print_format_generator=self.print_format_gen,
            webform_generator=self.webform_gen,
            fixture_generator=self.fixture_gen,
        )

    def test_constructor_validation(self) -> None:
        """Verify constructor rejects None and incorrect dependency types."""
        # 1. Reject None dependency
        with self.assertRaises(GenerationOrchestratorError) as ctx_none:
            GenerationOrchestrator(
                doctype_generator=None,  # type: ignore
                workspace_generator=self.workspace_gen,
                report_generator=self.report_gen,
                dashboard_generator=self.dashboard_gen,
                print_format_generator=self.print_format_gen,
                webform_generator=self.webform_gen,
                fixture_generator=self.fixture_gen,
            )
        self.assertIn("Dependency 'doctype_generator' must not be None", str(ctx_none.exception))

        # 2. Reject incorrect type dependency
        with self.assertRaises(GenerationOrchestratorError) as ctx_type:
            GenerationOrchestrator(
                doctype_generator=self.doctype_gen,
                workspace_generator="not_a_workspace_generator",  # type: ignore
                report_generator=self.report_gen,
                dashboard_generator=self.dashboard_gen,
                print_format_generator=self.print_format_gen,
                webform_generator=self.webform_gen,
                fixture_generator=self.fixture_gen,
            )
        self.assertIn("Dependency 'workspace_generator' must be an instance of WorkspaceGenerator", str(ctx_type.exception))

    def test_invalid_analysis_validation(self) -> None:
        """Verify generate rejects invalid analysis parameter using GenerationExecutionError."""
        orchestrator = self._get_orchestrator()
        with self.assertRaises(GenerationExecutionError) as ctx:
            orchestrator.generate("not_a_requirement_analysis")  # type: ignore
        self.assertIn("analysis must be a valid RequirementAnalysis instance", str(ctx.exception))

    def test_successful_orchestration(self) -> None:
        """Verify successful orchestration across all seven types, metadata structure, and execution timings."""
        # Setup mock returns with sample artifacts
        self.doctype_gen.generate.return_value = ["doctype_artifact"]
        self.workspace_gen.generate.return_value = ["workspace_artifact"]
        self.report_gen.generate.return_value = ["report_artifact"]
        self.dashboard_gen.generate.return_value = ["dashboard_artifact"]
        self.print_format_gen.generate.return_value = ["print_format_artifact"]
        self.webform_gen.generate.return_value = ["webform_artifact"]
        self.fixture_gen.generate.return_value = ["fixture_artifact"]

        orchestrator = self._get_orchestrator()
        analysis = MockRequirementAnalysis()
        result = orchestrator.generate(analysis)

        self.assertTrue(result.success)
        self.assertEqual(result.errors, {})
        self.assertEqual(result.generated_doctypes, ["doctype_artifact"])
        self.assertEqual(result.generated_workspaces, ["workspace_artifact"])
        self.assertEqual(result.generated_reports, ["report_artifact"])
        self.assertEqual(result.generated_dashboards, ["dashboard_artifact"])
        self.assertEqual(result.generated_print_formats, ["print_format_artifact"])
        self.assertEqual(result.generated_webforms, ["webform_artifact"])
        self.assertEqual(result.generated_fixtures, ["fixture_artifact"])
        
        # Verify metadata
        meta = result.metadata
        self.assertEqual(
            meta["execution_order"],
            ["doctype", "workspace", "report", "dashboard", "print_format", "webform", "fixture"],
        )
        self.assertEqual(meta["total_generated"], 7)
        self.assertEqual(
            meta["successful_generators"],
            ["doctype", "workspace", "report", "dashboard", "print_format", "webform", "fixture"],
        )
        self.assertEqual(meta["failed_generators"], [])
        
        # Verify timings and counts
        self.assertEqual(meta["artifact_counts"]["doctypes"], 1)
        self.assertIn("doctype", meta["generator_execution_times"])

    def test_deterministic_execution_order(self) -> None:
        """Verify that generators are executed in the exact deterministic order."""
        call_order = []

        self.doctype_gen.generate.side_effect = lambda x: call_order.append("doctype") or []
        self.workspace_gen.generate.side_effect = lambda x: call_order.append("workspace") or []
        self.report_gen.generate.side_effect = lambda x: call_order.append("report") or []
        self.dashboard_gen.generate.side_effect = lambda x: call_order.append("dashboard") or []
        self.print_format_gen.generate.side_effect = lambda x: call_order.append("print_format") or []
        self.webform_gen.generate.side_effect = lambda x: call_order.append("webform") or []
        self.fixture_gen.generate.side_effect = lambda x: call_order.append("fixture") or []

        orchestrator = self._get_orchestrator()
        orchestrator.generate(MockRequirementAnalysis())

        expected_order = [
            "doctype",
            "workspace",
            "report",
            "dashboard",
            "print_format",
            "webform",
            "fixture",
        ]
        self.assertEqual(call_order, expected_order)

    def test_partial_failures_and_exception_wrapping(self) -> None:
        """Verify individual generator failures do not stop others, and exceptions are wrapped."""
        self.doctype_gen.generate.return_value = ["doctype_artifact"]
        # Workspace generator raises unexpected exception
        self.workspace_gen.generate.side_effect = RuntimeError("Workspace generator error")
        self.report_gen.generate.return_value = ["report_artifact"]

        orchestrator = self._get_orchestrator()
        result = orchestrator.generate(MockRequirementAnalysis())

        self.assertFalse(result.success)
        self.assertEqual(result.generated_doctypes, ["doctype_artifact"])
        self.assertEqual(result.generated_workspaces, [])
        self.assertEqual(result.generated_reports, ["report_artifact"])

        # Check wrapped exception in errors
        self.assertIn("workspace", result.errors)
        self.assertIn("raised an exception: Workspace generator error", result.errors["workspace"][0])
        
        # Verify metadata reflection
        meta = result.metadata
        self.assertIn("workspace", meta["failed_generators"])
        self.assertIn("doctype", meta["successful_generators"])
        self.assertEqual(meta["total_generated"], 2)

    def test_multiple_generator_failures(self) -> None:
        """Verify multiple failing generators are all aggregated correctly."""
        self.doctype_gen.generate.side_effect = TypeError("DocType generation issue")
        self.workspace_gen.generate.side_effect = ValueError("Workspace generation issue")

        orchestrator = self._get_orchestrator()
        result = orchestrator.generate(MockRequirementAnalysis())

        self.assertFalse(result.success)
        self.assertIn("doctype", result.errors)
        self.assertIn("workspace", result.errors)
        self.assertIn("DocType generation issue", result.errors["doctype"][0])
        self.assertIn("Workspace generation issue", result.errors["workspace"][0])

    def test_generators_returning_invalid_types(self) -> None:
        """Verify generator returning non-list type logs error and continues."""
        self.doctype_gen.generate.return_value = "not_a_list"
        self.workspace_gen.generate.return_value = ["workspace_artifact"]

        orchestrator = self._get_orchestrator()
        result = orchestrator.generate(MockRequirementAnalysis())

        self.assertFalse(result.success)
        self.assertEqual(result.generated_doctypes, [])
        self.assertEqual(result.generated_workspaces, ["workspace_artifact"])
        self.assertIn("doctype", result.errors)
        self.assertIn("returned invalid type", result.errors["doctype"][0])

    def test_empty_lists_and_empty_requirement_analysis(self) -> None:
        """Verify that generators returning empty lists work perfectly."""
        orchestrator = self._get_orchestrator()
        result = orchestrator.generate(MockRequirementAnalysis())
        self.assertTrue(result.success)
        self.assertEqual(result.metadata["total_generated"], 0)


if __name__ == "__main__":
    unittest.main()
