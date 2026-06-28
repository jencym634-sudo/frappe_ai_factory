# -*- coding: utf-8 -*-
"""
Unit tests for RequirementAnalyzer.
All external dependencies and providers are fully mocked.
"""

import unittest
from unittest.mock import MagicMock

from ai_app_factory.ai.ai_models import AIRequest, AIResponse
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai.requirement_analyzer import RequirementAnalyzer
from ai_app_factory.ai.requirement_exceptions import (
    RequirementAnalysisError,
    RequirementParsingError,
)
from ai_app_factory.ai.requirement_models import RequirementAnalysis
from ai_app_factory.ai.requirement_schema import REQUIREMENT_SCHEMA


class TestRequirementAnalyzer(unittest.TestCase):
    """Validates RequirementAnalyzer functionality, error handling, and delegation."""

    def setUp(self) -> None:
        self.mock_provider = MagicMock(spec=AIProviderBase)
        self.analyzer = RequirementAnalyzer(provider=self.mock_provider)
        
        self.valid_req = AIRequest(prompt="Build a library management system.")
        self.valid_structured_data = {
            "application_name": "library_mgmt",
            "application_title": "Library Management System",
            "description": "App to manage library books and members.",
            "modules": ["Catalog", "Members"],
            "doctypes": [{"name": "Book"}],
            "reports": [{"name": "Book List"}],
            "dashboards": [{"name": "Stats"}],
            "workspaces": [{"name": "Librarian"}],
            "roles": [{"name": "Librarian"}],
            "workflows": [{"name": "Approval"}],
            "integrations": [{"name": "Google Books"}],
            "assumptions": ["Assumes single branch."],
            "warnings": ["Warning 1"],
            "print_formats": [],
            "webforms": [],
            "fixtures": [],
            "confidence_score": 0.95
        }

    def test_dependency_injection(self) -> None:
        """Verify provider is correctly injected and referenced."""
        self.assertIs(self.analyzer._provider, self.mock_provider)

    def test_validate_provider_success(self) -> None:
        """Verify validate_provider returns True when provider validation succeeds."""
        self.mock_provider.validate_configuration.return_value = True
        self.assertTrue(self.analyzer.validate_provider())
        self.mock_provider.validate_configuration.assert_called_once()

    def test_validate_provider_failure(self) -> None:
        """Verify validate_provider returns False when provider validation fails or raises exception."""
        self.mock_provider.validate_configuration.return_value = False
        self.assertFalse(self.analyzer.validate_provider())

        self.mock_provider.validate_configuration.side_effect = ValueError("Invalid API Key")
        self.assertFalse(self.analyzer.validate_provider())

    def test_health_check_delegation(self) -> None:
        """Verify health_check calls underlying provider check."""
        self.mock_provider.health_check.return_value = True
        self.assertTrue(self.analyzer.health_check())
        self.mock_provider.health_check.assert_called_once()

        self.mock_provider.health_check.side_effect = RuntimeError("Service Unavailable")
        self.assertFalse(self.analyzer.health_check())

    def test_cost_estimation_delegation(self) -> None:
        """Verify cost estimation successfully delegates to provider."""
        self.mock_provider.estimate_cost.return_value = 0.0045
        cost = self.analyzer.estimate_cost(self.valid_req)
        self.assertEqual(cost, 0.0045)
        self.mock_provider.estimate_cost.assert_called_once_with(self.valid_req.prompt)

    def test_cost_estimation_failure_raises(self) -> None:
        """Verify cost estimation failure raises RequirementAnalysisError."""
        self.mock_provider.estimate_cost.side_effect = Exception("API error")
        with self.assertRaises(RequirementAnalysisError):
            self.analyzer.estimate_cost(self.valid_req)

    def test_analyze_provider_validation_failure_raises(self) -> None:
        """Verify analyze raises RequirementAnalysisError if provider is not configured properly."""
        self.mock_provider.validate_configuration.return_value = False
        with self.assertRaises(RequirementAnalysisError) as ctx:
            self.analyzer.analyze(self.valid_req)
        self.assertIn("validation failed", str(ctx.exception))

    def test_analyze_provider_generation_failure_raises(self) -> None:
        """Verify analyze raises RequirementAnalysisError on provider generation failure."""
        self.mock_provider.validate_configuration.return_value = True
        self.mock_provider.generate_structured.side_effect = Exception("Connection Timeout")

        with self.assertRaises(RequirementAnalysisError) as ctx:
            self.analyzer.analyze(self.valid_req)
        self.assertIn("AI Generation failed", str(ctx.exception))

    def test_analyze_successful_with_metadata_provider(self) -> None:
        """Verify analyze maps successful response and respects metadata provider key."""
        self.mock_provider.validate_configuration.return_value = True
        self.mock_provider.generate_structured.return_value = self.valid_structured_data
        self.mock_provider.estimate_cost.return_value = 0.012

        req = AIRequest(prompt="Build app.", metadata={"provider": "meta-openai"})
        analysis = self.analyzer.analyze(req)

        self.assertIsInstance(analysis, RequirementAnalysis)
        self.assertEqual(analysis.raw_response.provider, "meta-openai")

    def test_analyze_successful_with_fallback_provider_prop(self) -> None:
        """Verify analyze falls back to provider property for provider identifier."""
        self.mock_provider.validate_configuration.return_value = True
        self.mock_provider.generate_structured.return_value = self.valid_structured_data
        self.mock_provider.estimate_cost.return_value = 0.012
        
        # Inject provider_name attribute to test fallback
        self.mock_provider.provider_name = "custom-gemini"

        analysis = self.analyzer.analyze(self.valid_req)
        self.assertEqual(analysis.raw_response.provider, "custom-gemini")

    def test_parse_response_none_raises(self) -> None:
        """Verify parsing raises RequirementParsingError if response is None."""
        with self.assertRaises(RequirementParsingError) as ctx:
            self.analyzer._parse_response(None)  # type: ignore
        self.assertIn("AIResponse is None", str(ctx.exception))

    def test_parse_response_empty_structured_content_raises(self) -> None:
        """Verify parsing raises RequirementParsingError if structured_content is None or not a dict."""
        res_none = AIResponse(content="", structured_content=None)
        with self.assertRaises(RequirementParsingError):
            self.analyzer._parse_response(res_none)

        res_str = AIResponse(content="", structured_content="not a dict")  # type: ignore
        with self.assertRaises(RequirementParsingError):
            self.analyzer._parse_response(res_str)

    def test_parse_response_missing_required_fields_raises(self) -> None:
        """Verify parsing raises RequirementParsingError if required fields are missing."""
        bad_data = self.valid_structured_data.copy()
        del bad_data["application_name"]

        res = AIResponse(content="", structured_content=bad_data)
        with self.assertRaises(RequirementParsingError) as ctx:
            self.analyzer._parse_response(res)
        self.assertIn("Missing required field: application_name", str(ctx.exception))

    def test_parse_response_invalid_field_types_raises(self) -> None:
        """Verify parsing raises RequirementParsingError if types of fields are incorrect."""
        bad_data = self.valid_structured_data.copy()
        bad_data["application_name"] = 123  # type: ignore
        res = AIResponse(content="", structured_content=bad_data)
        with self.assertRaises(RequirementParsingError) as ctx:
            self.analyzer._parse_response(res)
        self.assertIn("must be a string", str(ctx.exception))

    def test_confidence_score_below_zero_raises(self) -> None:
        """Verify confidence score below 0.0 raises RequirementParsingError."""
        bad_data = self.valid_structured_data.copy()
        bad_data["confidence_score"] = -0.1
        res = AIResponse(content="", structured_content=bad_data)
        with self.assertRaises(RequirementParsingError) as ctx:
            self.analyzer._parse_response(res)
        self.assertIn("outside the permitted range", str(ctx.exception))

    def test_confidence_score_above_one_raises(self) -> None:
        """Verify confidence score above 1.0 raises RequirementParsingError."""
        bad_data = self.valid_structured_data.copy()
        bad_data["confidence_score"] = 1.1
        res = AIResponse(content="", structured_content=bad_data)
        with self.assertRaises(RequirementParsingError) as ctx:
            self.analyzer._parse_response(res)
        self.assertIn("outside the permitted range", str(ctx.exception))

    def test_schema_import_usage(self) -> None:
        """Verify the REQUIREMENT_SCHEMA imported from requirement_schema matches standard keys."""
        self.assertIn("application_name", REQUIREMENT_SCHEMA["properties"])
        self.assertIn("confidence_score", REQUIREMENT_SCHEMA["properties"])

    def test_validation_helper(self) -> None:
        """Verify the internal _validate_response helper directly."""
        self.analyzer._validate_response(self.valid_structured_data)
        
        # Should raise on bad dict
        with self.assertRaises(RequirementParsingError):
            self.analyzer._validate_response({})

    def test_analysis_construction_helper(self) -> None:
        """Verify the internal _create_analysis helper directly."""
        res = AIResponse(content="", structured_content=self.valid_structured_data)
        analysis = self.analyzer._create_analysis(self.valid_structured_data, res)
        self.assertIsInstance(analysis, RequirementAnalysis)
        self.assertEqual(analysis.application_name, "library_mgmt")
        self.assertIs(analysis.raw_response, res)

    def test_dataclass_equality(self) -> None:
        """Verify that RequirementAnalysis equality works correctly."""
        a1 = RequirementAnalysis(
            application_name="app", application_title="App", description="desc",
            modules=[], doctypes=[], reports=[], dashboards=[], workspaces=[],
            roles=[], workflows=[], integrations=[], assumptions=[], warnings=[],
            confidence_score=1.0
        )
        a2 = RequirementAnalysis(
            application_name="app", application_title="App", description="desc",
            modules=[], doctypes=[], reports=[], dashboards=[], workspaces=[],
            roles=[], workflows=[], integrations=[], assumptions=[], warnings=[],
            confidence_score=1.0
        )
        a3 = RequirementAnalysis(
            application_name="diff", application_title="App", description="desc",
            modules=[], doctypes=[], reports=[], dashboards=[], workspaces=[],
            roles=[], workflows=[], integrations=[], assumptions=[], warnings=[],
            confidence_score=1.0
        )
        self.assertEqual(a1, a2)
        self.assertNotEqual(a1, a3)


if __name__ == "__main__":
    unittest.main()
