# -*- coding: utf-8 -*-
"""
Unit tests for ValidationOrchestrator.
"""

import unittest
from typing import Any, List
from unittest.mock import MagicMock

from ai_app_factory.validators.base_validator import BaseValidator
from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError
from ai_app_factory.validators.validation_models import ValidationResult
from ai_app_factory.validators.validation_orchestrator import ValidationOrchestrator
from ai_app_factory.validators.validation_orchestrator_exceptions import (
    ValidationExecutionError,
    ValidationOrchestratorError,
)
from ai_app_factory.validators.validator_registry import ValidatorRegistry


class MockRegistryValidatorA(BaseValidator):
    """Validator that supports dicts."""

    def supports(self, target: Any) -> bool:
        return isinstance(target, dict)

    def validate(self, target: Any) -> List[str]:
        if "error" in target:
            return ["Error from Validator A"]
        return []


class MockRegistryValidatorB(BaseValidator):
    """Validator that supports lists."""

    def supports(self, target: Any) -> bool:
        return isinstance(target, list)

    def validate(self, target: Any) -> List[str]:
        if not target:
            return ["Empty list error from Validator B"]
        return []


class MockConflictValidator(BaseValidator):
    """Validator that also supports dicts (for testing conflicts)."""

    def supports(self, target: Any) -> bool:
        return isinstance(target, dict)

    def validate(self, target: Any) -> List[str]:
        return []


class MockExceptionValidator(BaseValidator):
    """Validator that raises an exception during validation."""

    def supports(self, target: Any) -> bool:
        return isinstance(target, float)

    def validate(self, target: Any) -> List[str]:
        raise ValueError("Unexpected validation failure")


class TestValidationOrchestrator(unittest.TestCase):
    """Verifies ValidationOrchestrator delegation, registry discovery, and error aggregation."""

    def setUp(self) -> None:
        self.registry = ValidatorRegistry()
        self.registry.register("validator_a", MockRegistryValidatorA)
        self.registry.register("validator_b", MockRegistryValidatorB)
        self.orchestrator = ValidationOrchestrator(self.registry)

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify ValidationOrchestrator exceptions inherit correctly."""
        self.assertTrue(issubclass(ValidationExecutionError, ValidationOrchestratorError))
        self.assertTrue(issubclass(ValidationOrchestratorError, Exception))

    # ------------------------------------------------------------------
    # Successful Validation and Selection
    # ------------------------------------------------------------------

    def test_successful_validation(self) -> None:
        """Verify orchestrator successfully delegates to different validators and returns success."""
        artifacts = [{"name": "art_a"}, [1, 2, 3]]
        result = self.orchestrator.validate(artifacts)

        self.assertTrue(result.success)
        self.assertEqual(result.validated_objects, 2)
        self.assertEqual(result.failed_objects, 0)
        self.assertEqual(result.errors, {})
        self.assertGreater(result.execution_time_seconds, 0)
        
        # Check metadata
        self.assertEqual(result.metadata["validator_count"], 2)
        self.assertIn("validator_a", result.metadata["supported_artifact_types"])
        self.assertIsNotNone(result.metadata["timestamp"])

    # ------------------------------------------------------------------
    # Partial and Aggregated Failures
    # ------------------------------------------------------------------

    def test_partial_failures_and_error_aggregation(self) -> None:
        """Verify orchestrator aggregates errors and continues validating remaining objects."""
        # 1 valid dict, 1 invalid dict (Validator A returns errors), 1 empty list (Validator B returns errors)
        artifacts = [
            {"name": "valid_dict"},
            {"name": "invalid_dict", "error": True},
            []  # list type gets validated by Validator B
        ]
        # Since empty list [] doesn't have a name, it will key by type (list) -> list
        result = self.orchestrator.validate(artifacts)

        self.assertFalse(result.success)
        self.assertEqual(result.validated_objects, 3)
        self.assertEqual(result.failed_objects, 2)
        self.assertEqual(len(result.errors), 2)
        self.assertIn("Error from Validator A", result.errors["invalid_dict"])
        self.assertIn("Empty list error from Validator B", result.errors["list"])

    # ------------------------------------------------------------------
    # Multiple Validator Conflict
    # ------------------------------------------------------------------

    def test_multiple_validator_conflict(self) -> None:
        """Verify ValidationExecutionError is raised (and logged as failure) if multiple validators claim support."""
        self.registry.register("conflict_val", MockConflictValidator)
        # Validate a dict (both validator_a and conflict_val support dict)
        artifacts = [{"name": "conflict_test"}]
        
        result = self.orchestrator.validate(artifacts)
        self.assertFalse(result.success)
        self.assertEqual(result.failed_objects, 1)
        self.assertIn("conflict_test", result.errors)
        self.assertIn("Multiple validators claim support", result.errors["conflict_test"][0])

    # ------------------------------------------------------------------
    # Unsupported Artifact
    # ------------------------------------------------------------------

    def test_unsupported_artifact(self) -> None:
        """Verify unsupported artifact errors are recorded under 'unsupported_artifacts' key."""
        artifacts = ["unsupported_string"]
        result = self.orchestrator.validate(artifacts)

        self.assertFalse(result.success)
        self.assertEqual(result.validated_objects, 0)
        self.assertEqual(result.failed_objects, 1)
        self.assertIn("unsupported_artifacts", result.errors)
        self.assertIn("No validator supports artifact", result.errors["unsupported_artifacts"][0])

    # ------------------------------------------------------------------
    # Validator Exception Wrapping
    # ------------------------------------------------------------------

    def test_validator_exception_wrapping(self) -> None:
        """Verify unexpected validator exceptions are caught, wrapped, and recorded."""
        self.registry.register("exception_val", MockExceptionValidator)
        artifacts = [1.23]  # float type matches MockExceptionValidator

        result = self.orchestrator.validate(artifacts)
        self.assertFalse(result.success)
        self.assertEqual(result.failed_objects, 1)
        # Key will default to type float -> float
        self.assertIn("float", result.errors)
        self.assertIn("Exception occurred during validation", result.errors["float"][0])

    # ------------------------------------------------------------------
    # Registry Failures
    # ------------------------------------------------------------------

    def test_registry_create_failure(self) -> None:
        """Verify orchestrator wraps creation exceptions when the registry fails to instantiate."""
        mock_registry = MagicMock(spec=ValidatorRegistry)
        mock_registry.supported_validators.return_value = ["faulty_validator"]
        # registry.create raises an exception
        mock_registry.create.side_effect = Exception("Registry connection broken")

        orchestrator = ValidationOrchestrator(mock_registry)
        artifacts = [{"name": "test_art"}]
        result = orchestrator.validate(artifacts)

        self.assertFalse(result.success)
        self.assertEqual(result.failed_objects, 1)
        self.assertIn("test_art", result.errors)
        self.assertIn("Failed to create validator", result.errors["test_art"][0])


if __name__ == "__main__":
    unittest.main()
