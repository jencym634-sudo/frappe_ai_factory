# -*- coding: utf-8 -*-
"""
Unit tests for the Model Layer refined dataclasses and serialization.
"""

from datetime import datetime
import unittest
import uuid
from ai_app_factory.models.context import GenerationContext
from ai_app_factory.models.result import (
    ExecutionMetrics,
    GenerationResult,
    GenerationTimestamps,
    VerificationResult,
)
from ai_app_factory.models.serialization import ModelSerializer
from ai_app_factory.models.validation_res import RepairResult, ValidationResult


class TestModelLayerRefinement(unittest.TestCase):
    """Test suite verifying refined models, type structures, serialization, and helper methods."""

    def test_new_dataclasses(self) -> None:
        """Verify initialization and fields of result and validation_res models."""
        # GenerationTimestamps
        ts = GenerationTimestamps()
        self.assertTrue(len(ts.created_at) > 0)
        self.assertEqual(ts.started_at, "")

        # ExecutionMetrics
        metrics = ExecutionMetrics(
            prompt_tokens=10,
            completion_tokens=20,
            total_tokens=30,
            estimated_cost=0.05,
            latency_seconds=1.2,
            request_count=1,
        )
        self.assertEqual(metrics.total_tokens, 30)
        self.assertEqual(metrics.estimated_cost, 0.05)

        # VerificationResult
        ver_res = VerificationResult(check_name="Linter", passed=True, details="No issues found")
        self.assertEqual(ver_res.check_name, "Linter")
        self.assertTrue(ver_res.passed)

        # GenerationResult
        gen_res = GenerationResult(
            generation_id="some-uuid",
            success=True,
            git_commit_hash="commit123",
            duration_seconds=4.5,
        )
        self.assertEqual(gen_res.generation_id, "some-uuid")
        self.assertTrue(gen_res.success)
        self.assertEqual(gen_res.git_commit_hash, "commit123")

        # ValidationResult
        val_res = ValidationResult(validator="JSONValidator", passed=True, errors=[])
        self.assertEqual(val_res.validator, "JSONValidator")
        self.assertTrue(val_res.passed)

        # RepairResult
        rep_res = RepairResult(action="Close bracket", error_type="JSONSyntax", success=True)
        self.assertEqual(rep_res.action, "Close bracket")
        self.assertTrue(rep_res.success)

    def test_generation_context_defaults(self) -> None:
        """Verify refined GenerationContext initializes with accurate default objects."""
        context = GenerationContext()
        self.assertIsInstance(context.timestamps, GenerationTimestamps)
        self.assertIsInstance(context.execution_metrics, ExecutionMetrics)
        self.assertEqual(context.validation_results, [])
        self.assertEqual(context.verification_results, [])
        self.assertEqual(context.repair_history, [])

    def test_uuid_uniqueness(self) -> None:
        """Verify that newly created contexts generate unique UUID keys."""
        c1 = GenerationContext()
        c2 = GenerationContext()
        self.assertNotEqual(c1.generation_id, c2.generation_id)
        # Check that it's a valid UUID structure
        self.assertEqual(len(c1.generation_id), 36)
        uuid.UUID(c1.generation_id)

    def test_add_typed_validation_result(self) -> None:
        """Verify only typed ValidationResult objects can be added."""
        context = GenerationContext()

        # Typed object
        typed_res = ValidationResult(validator="NamingValidator", passed=True)
        context.add_validation_result(typed_res)
        self.assertEqual(context.validation_results[-1], typed_res)
        self.assertIn("Validation step 'NamingValidator' result: PASSED", context.logs[-1])

    def test_add_typed_verification_result(self) -> None:
        """Verify only typed VerificationResult objects can be added."""
        context = GenerationContext()

        # Typed object
        typed_res = VerificationResult(check_name="AppCompileCheck", passed=True)
        context.add_verification_result(typed_res)
        self.assertEqual(context.verification_results[-1], typed_res)

    def test_add_typed_repair_record(self) -> None:
        """Verify only typed RepairResult objects can be added."""
        context = GenerationContext()

        # Typed object
        typed_res = RepairResult(action="Format fix", error_type="JSON", success=True)
        context.add_repair_record(typed_res)
        self.assertEqual(context.repair_history[-1], typed_res)

    def test_new_helper_methods(self) -> None:
        """Verify all new helper methods function correctly."""
        context = GenerationContext()

        # Modules helper methods
        context.add_generated_module("portal")
        self.assertIn("portal", context.generated_modules)
        context.remove_generated_module("portal")
        self.assertNotIn("portal", context.generated_modules)

        # DocType helper methods
        context.add_generated_doctype("Student")
        self.assertIn("Student", context.generated_doctypes)
        context.remove_generated_doctype("Student")
        self.assertNotIn("Student", context.generated_doctypes)

        # Alert helper methods
        context.add_error("E1")
        self.assertTrue(context.has_errors())
        context.clear_errors()
        self.assertFalse(context.has_errors())

        context.add_warning("W1")
        self.assertTrue(context.has_warnings())
        context.clear_warnings()
        self.assertFalse(context.has_warnings())

        # Success/Failure helper methods
        context.update_status("Success")
        self.assertTrue(context.is_successful())
        self.assertFalse(context.is_failed())

        context.update_status("Failed")
        self.assertTrue(context.is_failed())
        self.assertFalse(context.is_successful())

        # Progress helper methods
        context.update_progress(80)
        self.assertEqual(context.progress_percentage, 80)
        context.reset_progress()
        self.assertEqual(context.progress_percentage, 0)

        # Metrics helper methods
        self.assertEqual(context.execution_metrics.request_count, 0)
        context.increment_request_count()
        self.assertEqual(context.execution_metrics.request_count, 1)

    def test_model_serializer_dict(self) -> None:
        """Verify ModelSerializer to_dict and from_dict cycle recovers exact object states."""
        context = GenerationContext(
            application_name="hospital_mgmt",
            application_title="Hospital Management",
            target_site="hosp.local",
            ai_provider="gemini",
            ai_model="gemini-1.5-pro",
            prompt="hospital dashboard",
        )
        context.add_generated_module("clinical")
        context.add_generated_doctype("Doctor")
        context.add_warning("Minor lint alert")
        context.add_error("Major build crash")
        context.update_progress(45)
        context.update_status("Running")
        context.mark_stage("App Generation")

        # Add typed validator/verification/repair logs
        context.add_validation_result(ValidationResult("JSONValidator", True))
        context.add_verification_result(VerificationResult("SiteCheck", False, "Offline"))
        context.add_repair_record(RepairResult("Retry build", "SubprocessError", True))

        # Perform serialization
        data_dict = ModelSerializer.to_dict(context)
        self.assertEqual(data_dict["application_name"], "hospital_mgmt")
        self.assertEqual(data_dict["progress_percentage"], 45)
        self.assertEqual(data_dict["validation_results"][0]["validator"], "JSONValidator")
        self.assertEqual(data_dict["verification_results"][0]["check_name"], "SiteCheck")
        self.assertEqual(data_dict["repair_history"][0]["action"], "Retry build")

        # Perform deserialization
        restored = ModelSerializer.from_dict(GenerationContext, data_dict)
        self.assertEqual(restored.generation_id, context.generation_id)
        self.assertEqual(restored.application_name, "hospital_mgmt")
        self.assertEqual(restored.application_title, "Hospital Management")
        self.assertEqual(restored.target_site, "hosp.local")
        self.assertEqual(restored.ai_provider, "gemini")
        self.assertEqual(restored.ai_model, "gemini-1.5-pro")
        self.assertEqual(restored.prompt, "hospital dashboard")
        self.assertEqual(restored.current_status, "Running")
        self.assertEqual(restored.progress_percentage, 45)
        self.assertEqual(restored.current_stage, "App Generation")

        # Verify list elements type restoration
        self.assertEqual(len(restored.validation_results), 1)
        self.assertIsInstance(restored.validation_results[0], ValidationResult)
        self.assertEqual(restored.validation_results[0].validator, "JSONValidator")
        self.assertTrue(restored.validation_results[0].passed)

        self.assertEqual(len(restored.verification_results), 1)
        self.assertIsInstance(restored.verification_results[0], VerificationResult)
        self.assertEqual(restored.verification_results[0].check_name, "SiteCheck")
        self.assertFalse(restored.verification_results[0].passed)
        self.assertEqual(restored.verification_results[0].details, "Offline")

        self.assertEqual(len(restored.repair_history), 1)
        self.assertIsInstance(restored.repair_history[0], RepairResult)
        self.assertEqual(restored.repair_history[0].action, "Retry build")
        self.assertTrue(restored.repair_history[0].success)

        # Verify simple lists and dicts
        self.assertEqual(restored.generated_modules, ["clinical"])
        self.assertEqual(restored.generated_doctypes, ["Doctor"])
        self.assertEqual(restored.warnings, ["Minor lint alert"])
        self.assertEqual(restored.errors, ["Major build crash"])
        self.assertIn("Generation session context initialized.", restored.logs[0])

        # Verify nested dataclass attributes
        self.assertIsInstance(restored.timestamps, GenerationTimestamps)
        self.assertEqual(restored.timestamps.started_at, context.timestamps.started_at)
        self.assertIsInstance(restored.execution_metrics, ExecutionMetrics)
        self.assertEqual(restored.execution_metrics.request_count, context.execution_metrics.request_count)

    def test_model_serializer_json(self) -> None:
        """Verify ModelSerializer to_json and from_json cycle correctly formats strings."""
        val_res = ValidationResult("TestValidator", True, ["No error"])
        
        # Test serialization to JSON
        json_str = ModelSerializer.to_json(val_res, indent=2)
        self.assertIsInstance(json_str, str)
        self.assertIn('"validator": "TestValidator"', json_str)
        self.assertIn('"passed": true', json_str)
        
        # Test deserialization from JSON
        restored_res = ModelSerializer.from_json(ValidationResult, json_str)
        self.assertIsInstance(restored_res, ValidationResult)
        self.assertEqual(restored_res.validator, "TestValidator")
        self.assertTrue(restored_res.passed)
        self.assertEqual(restored_res.errors, ["No error"])
        
    def test_model_serializer_errors(self) -> None:
        """Verify ModelSerializer throws TypeError on non-dataclass objects."""
        with self.assertRaises(TypeError):
            ModelSerializer.to_dict({"not": "a dataclass"})
            
        with self.assertRaises(TypeError):
            ModelSerializer.from_dict(dict, {"not": "a dataclass"})


if __name__ == "__main__":
    unittest.main()
