# -*- coding: utf-8 -*-
"""
Unit tests for BuildOrchestrator.
"""

import unittest
from typing import Any, Dict, List

from ai_app_factory.builders.build_orchestrator import BuildOrchestrator
from ai_app_factory.builders.build_orchestrator_exceptions import (
    BuildExecutionError,
    BuildOrchestratorError,
)
from ai_app_factory.builders.builder_models import BuildResult
from ai_app_factory.builders.builder_registry import BuilderRegistry


class MockArtifact:
    """A generic mock artifact."""
    def __init__(self, name: str, artifact_type: str) -> None:
        self.name = name
        self.artifact_type = artifact_type


class BaseMockBuilder:
    """Base mock builder for testing."""
    def __init__(self, output_root: Any = None) -> None:
        self.output_root = output_root

    def supports(self, target: Any) -> bool:
        return False

    def name(self) -> str:
        return self.__class__.__name__

    def build(self, target: Any, overwrite: bool = True) -> BuildResult:
        return BuildResult(
            success=True,
            successful_builds=[target],
            failed_builds=[],
            errors={},
            execution_time_seconds=0.005,
            metadata={"artifact_name": getattr(target, "name", "unknown")}
        )


class MockDocTypeBuilder(BaseMockBuilder):
    def supports(self, target: Any) -> bool:
        return getattr(target, "artifact_type", None) == "doctype"


class MockWorkspaceBuilder(BaseMockBuilder):
    def supports(self, target: Any) -> bool:
        return getattr(target, "artifact_type", None) == "workspace"


class MockReportBuilder(BaseMockBuilder):
    def supports(self, target: Any) -> bool:
        return getattr(target, "artifact_type", None) == "report"


class MockFaultyBuilder(BaseMockBuilder):
    def supports(self, target: Any) -> bool:
        return getattr(target, "artifact_type", None) == "faulty"

    def build(self, target: Any, overwrite: bool = True) -> BuildResult:
        raise ValueError("Simulated build failure")


class MockInvalidResultBuilder(BaseMockBuilder):
    def supports(self, target: Any) -> bool:
        return getattr(target, "artifact_type", None) == "invalid_result"

    def build(self, target: Any, overwrite: bool = True) -> Any:
        return "not_a_build_result"


class TestBuildOrchestrator(unittest.TestCase):
    """Verifies BuildOrchestrator constructor validation, builder selection, caching, and results merging."""

    def test_constructor_validation(self) -> None:
        """Verify constructor rejects None and non-BuilderRegistry instances."""
        # 1. Reject None
        with self.assertRaises(BuildOrchestratorError) as ctx_none:
            BuildOrchestrator(None)  # type: ignore
        self.assertIn("builder_registry must not be None", str(ctx_none.exception))

        # 2. Reject non-BuilderRegistry
        with self.assertRaises(BuildOrchestratorError) as ctx_invalid:
            BuildOrchestrator("not_a_registry")  # type: ignore
        self.assertIn("must be an instance of BuilderRegistry", str(ctx_invalid.exception))

    def test_exception_hierarchy(self) -> None:
        """Verify exceptions inherit correctly."""
        self.assertTrue(issubclass(BuildExecutionError, BuildOrchestratorError))
        self.assertTrue(issubclass(BuildOrchestratorError, Exception))

    def test_successful_orchestration_and_metadata(self) -> None:
        """Verify successful orchestration across multiple types, metadata structure, and timings."""
        registry = BuilderRegistry()
        registry.register("doctype", MockDocTypeBuilder)
        registry.register("workspace", MockWorkspaceBuilder)

        orchestrator = BuildOrchestrator(registry, output_root="/tmp/test_build")

        artifacts = [
            MockArtifact("Student", "doctype"),
            MockArtifact("Student Workspace", "workspace"),
        ]

        result = orchestrator.build(artifacts, overwrite=True)

        self.assertTrue(result.success)
        self.assertEqual(len(result.successful_builds), 2)
        self.assertEqual(result.failed_builds, [])
        self.assertEqual(result.errors, {})
        self.assertGreater(result.execution_time_seconds, 0)

        # Verify metadata structure
        meta = result.metadata
        self.assertEqual(meta["builders_used"], ["MockDocTypeBuilder", "MockWorkspaceBuilder"])
        self.assertEqual(
            meta["builder_mapping"],
            {"Student": "MockDocTypeBuilder", "Student Workspace": "MockWorkspaceBuilder"},
        )
        self.assertEqual(meta["total_artifacts"], 2)
        self.assertEqual(meta["successful_artifacts"], 2)
        self.assertEqual(meta["failed_artifacts"], 0)

        # Artifact counts validation
        self.assertEqual(meta["artifact_counts"]["doctype"], 1)
        self.assertEqual(meta["artifact_counts"]["workspace"], 1)
        self.assertEqual(meta["artifact_counts"]["report"], 0)

        # Artifact execution times
        self.assertIn("Student", meta["artifact_execution_times"])
        self.assertIn("Student Workspace", meta["artifact_execution_times"])
        self.assertGreaterEqual(meta["artifact_execution_times"]["Student"], 0)

    def test_builder_caching(self) -> None:
        """Verify that builders are instantiated exactly once per build run."""
        registry = BuilderRegistry()
        
        # Track instantiation counts
        instantiation_count = 0
        
        class MockCacheBuilder(BaseMockBuilder):
            def __init__(self, output_root: Any = None) -> None:
                nonlocal instantiation_count
                instantiation_count += 1
                super().__init__(output_root)

            def supports(self, target: Any) -> bool:
                return True

        registry.register("cache_builder", MockCacheBuilder)
        orchestrator = BuildOrchestrator(registry)

        artifacts = [
            MockArtifact("A", "any"),
            MockArtifact("B", "any"),
        ]

        result = orchestrator.build(artifacts)
        self.assertTrue(result.success)
        # Should only instantiate once despite two artifacts
        self.assertEqual(instantiation_count, 1)

    def test_overwrite_propagation(self) -> None:
        """Verify overwrite flag is correctly passed down to builders."""
        registry = BuilderRegistry()
        received_overwrite = None

        class MockOverwriteBuilder(BaseMockBuilder):
            def supports(self, target: Any) -> bool:
                return True

            def build(self, target: Any, overwrite: bool = True) -> BuildResult:
                nonlocal received_overwrite
                received_overwrite = overwrite
                return super().build(target, overwrite)

        registry.register("overwrite_builder", MockOverwriteBuilder)
        orchestrator = BuildOrchestrator(registry)

        orchestrator.build([MockArtifact("A", "any")], overwrite=False)
        self.assertFalse(received_overwrite)

        orchestrator.build([MockArtifact("A", "any")], overwrite=True)
        self.assertTrue(received_overwrite)

    def test_empty_artifacts_and_empty_registry(self) -> None:
        """Verify handling of empty artifact list and empty registry."""
        # 1. Empty artifacts
        registry = BuilderRegistry()
        registry.register("doctype", MockDocTypeBuilder)
        orchestrator = BuildOrchestrator(registry)

        result = orchestrator.build([])
        self.assertTrue(result.success)
        self.assertEqual(result.metadata["total_artifacts"], 0)

        # 2. Empty registry
        empty_registry = BuilderRegistry()
        orchestrator_empty = BuildOrchestrator(empty_registry)
        result_empty = orchestrator_empty.build([MockArtifact("A", "doctype")])
        
        self.assertFalse(result_empty.success)
        self.assertIn("unsupported_artifacts", result_empty.errors)
        self.assertEqual(result_empty.metadata["failed_artifacts"], 1)

    def test_unsupported_artifact(self) -> None:
        """Verify that unsupported artifacts are recorded in unsupported_artifacts."""
        registry = BuilderRegistry()
        registry.register("doctype", MockDocTypeBuilder)
        orchestrator = BuildOrchestrator(registry)

        artifacts = [
            MockArtifact("Student", "doctype"),
            MockArtifact("Unsupported Report", "report"),
        ]

        result = orchestrator.build(artifacts)
        self.assertFalse(result.success)
        self.assertIn("unsupported_artifacts", result.errors)
        self.assertEqual(len(result.successful_builds), 1)
        self.assertEqual(result.metadata["failed_artifacts"], 1)

    def test_duplicate_builder_match(self) -> None:
        """Verify duplicate builder matches record configuration error and continue."""
        registry = BuilderRegistry()
        
        # Two builders supporting the same type
        registry.register("doctype_1", MockDocTypeBuilder)
        registry.register("doctype_2", MockDocTypeBuilder)
        
        orchestrator = BuildOrchestrator(registry)

        artifacts = [MockArtifact("Student", "doctype")]
        result = orchestrator.build(artifacts)

        self.assertFalse(result.success)
        self.assertIn("Student", result.errors)
        self.assertIn("Multiple builders claim support", result.errors["Student"])
        self.assertEqual(result.metadata["failed_artifacts"], 1)

    def test_invalid_build_result(self) -> None:
        """Verify that builders returning non-BuildResult are handled gracefully."""
        registry = BuilderRegistry()
        registry.register("invalid", MockInvalidResultBuilder)

        orchestrator = BuildOrchestrator(registry)
        result = orchestrator.build([MockArtifact("Student", "invalid_result")])

        self.assertFalse(result.success)
        self.assertIn("Student", result.errors)
        self.assertIn("returned invalid build result type", result.errors["Student"])

    def test_registry_failures(self) -> None:
        """Verify instantiation or loading failures in the registry raise BuildExecutionError."""
        registry = BuilderRegistry()

        class MockBrokenInstantiator:
            def __init__(self, *args, **kwargs) -> None:
                raise RuntimeError("Registry creation failure")

        registry.register("broken", MockBrokenInstantiator)  # type: ignore

        orchestrator = BuildOrchestrator(registry)
        with self.assertRaises(BuildExecutionError) as ctx:
            orchestrator.build([MockArtifact("A", "any")])

        self.assertIn("Failed to load builder", str(ctx.exception))
        from ai_app_factory.builders.builder_registry_exceptions import BuilderRegistryError
        self.assertIsInstance(ctx.exception.__cause__, BuilderRegistryError)
        self.assertIsInstance(ctx.exception.__cause__.__cause__, RuntimeError)

    def test_partial_success(self) -> None:
        """Verify partial success where one builder succeeds and one raises an exception."""
        registry = BuilderRegistry()
        registry.register("doctype", MockDocTypeBuilder)
        registry.register("faulty", MockFaultyBuilder)

        orchestrator = BuildOrchestrator(registry)

        artifacts = [
            MockArtifact("Student", "doctype"),
            MockArtifact("Broken Report", "faulty"),
        ]

        result = orchestrator.build(artifacts)

        self.assertFalse(result.success)
        self.assertEqual(len(result.successful_builds), 1)
        self.assertEqual(len(result.failed_builds), 1)
        self.assertIn("Broken Report", result.errors)
        self.assertIn("Simulated build failure", result.errors["Broken Report"])


if __name__ == "__main__":
    unittest.main()
