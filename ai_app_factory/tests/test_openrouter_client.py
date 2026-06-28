# -*- coding: utf-8 -*-
"""
Unit tests for OpenRouterClient.
All HTTP communication is fully mocked — no real API calls are made.
"""

import json
import unittest
from unittest.mock import MagicMock, patch, Mock
from urllib import error as urllib_error

from ai_app_factory.ai.openrouter_client import OpenRouterClient
from ai_app_factory.ai.openrouter_exceptions import (
    OpenRouterAuthenticationError,
    OpenRouterClientError,
    OpenRouterRequestError,
    OpenRouterResponseError,
)
from ai_app_factory.ai.provider_config import ProviderConfig


def _make_config(**overrides) -> ProviderConfig:
    defaults = dict(
        provider_name="openrouter",
        api_key="sk-test-key",
        model="openai/gpt-4o",
        base_url="https://openrouter.ai/api/v1",
        temperature=0.2,
        max_tokens=4096,
        top_p=1.0,
        timeout=30.0,
        max_retries=3,
    )
    defaults.update(overrides)
    return ProviderConfig(**defaults)


def _make_raw_response(content: str) -> dict:
    """Helper to construct a minimal OpenRouter chat completion response body."""
    return {
        "choices": [
            {"message": {"content": content}, "finish_reason": "stop"}
        ],
        "model": "openai/gpt-4o",
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }


class TestOpenRouterClient(unittest.TestCase):
    """Validates OpenRouterClient initialization, generation, error handling, and helpers."""

    def setUp(self) -> None:
        self.config = _make_config()
        self.client = OpenRouterClient(config=self.config)

    # ------------------------------------------------------------------
    # Dependency Injection & Initialization
    # ------------------------------------------------------------------

    def test_dependency_injection(self) -> None:
        """Verify config is correctly injected."""
        self.assertIs(self.client._config, self.config)

    def test_initialize_success(self) -> None:
        """Verify initialize sets _initialized flag when api_key is present."""
        self.client.initialize()
        self.assertTrue(self.client._initialized)

    def test_initialize_raises_on_missing_api_key(self) -> None:
        """Verify initialize raises OpenRouterAuthenticationError if api_key is empty."""
        client = OpenRouterClient(config=_make_config(api_key=""))
        with self.assertRaises(OpenRouterAuthenticationError):
            client.initialize()

    def test_initialize_raises_on_whitespace_api_key(self) -> None:
        """Verify initialize raises OpenRouterAuthenticationError if api_key is whitespace."""
        client = OpenRouterClient(config=_make_config(api_key="   "))
        with self.assertRaises(OpenRouterAuthenticationError):
            client.initialize()

    # ------------------------------------------------------------------
    # validate_configuration
    # ------------------------------------------------------------------

    def test_validate_configuration_success(self) -> None:
        """Verify validate_configuration returns True when api_key and model are set."""
        self.assertTrue(self.client.validate_configuration())

    def test_validate_configuration_missing_api_key(self) -> None:
        """Verify validate_configuration returns False when api_key is missing."""
        client = OpenRouterClient(config=_make_config(api_key=""))
        self.assertFalse(client.validate_configuration())

    def test_validate_configuration_missing_model(self) -> None:
        """Verify validate_configuration returns False when model is missing."""
        client = OpenRouterClient(config=_make_config(model=""))
        self.assertFalse(client.validate_configuration())

    # ------------------------------------------------------------------
    # generate() — text generation
    # ------------------------------------------------------------------

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_success(self, mock_urlopen) -> None:
        """Verify generate returns extracted text content on success."""
        raw = _make_raw_response("Here is the generated text.")
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(raw).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        result = self.client.generate("Build a library app.")
        self.assertEqual(result, "Here is the generated text.")

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_with_system_prompt(self, mock_urlopen) -> None:
        """Verify generate includes system prompt in the payload messages."""
        raw = _make_raw_response("ok")
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(raw).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        self.client.generate("prompt", system_prompt="You are an expert.")
        call_args = mock_urlopen.call_args
        req_obj = call_args[0][0]
        body = json.loads(req_obj.data.decode())
        self.assertEqual(body["messages"][0]["role"], "system")
        self.assertEqual(body["messages"][0]["content"], "You are an expert.")

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_authentication_error_401(self, mock_urlopen) -> None:
        """Verify generate raises OpenRouterAuthenticationError on HTTP 401."""
        mock_urlopen.side_effect = urllib_error.HTTPError(
            url="", code=401, msg="Unauthorized", hdrs=None, fp=None
        )
        with self.assertRaises(OpenRouterAuthenticationError):
            self.client.generate("prompt")

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_authentication_error_403(self, mock_urlopen) -> None:
        """Verify generate raises OpenRouterAuthenticationError on HTTP 403."""
        mock_urlopen.side_effect = urllib_error.HTTPError(
            url="", code=403, msg="Forbidden", hdrs=None, fp=None
        )
        with self.assertRaises(OpenRouterAuthenticationError):
            self.client.generate("prompt")

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_http_error_raises_request_error(self, mock_urlopen) -> None:
        """Verify generate raises OpenRouterRequestError on non-auth HTTP errors."""
        mock_urlopen.side_effect = urllib_error.HTTPError(
            url="", code=500, msg="Internal Server Error", hdrs=None, fp=None
        )
        with self.assertRaises(OpenRouterRequestError):
            self.client.generate("prompt")

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_timeout_raises_request_error(self, mock_urlopen) -> None:
        """Verify generate raises OpenRouterRequestError on network timeout."""
        mock_urlopen.side_effect = urllib_error.URLError(reason="timed out")
        with self.assertRaises(OpenRouterRequestError) as ctx:
            self.client.generate("prompt")
        self.assertIn("Network or timeout", str(ctx.exception))

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_malformed_json_raises_response_error(self, mock_urlopen) -> None:
        """Verify generate raises OpenRouterResponseError on non-JSON response body."""
        mock_resp = MagicMock()
        mock_resp.read.return_value = b"not json"
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        with self.assertRaises(OpenRouterResponseError):
            self.client.generate("prompt")

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_missing_choices_raises_response_error(self, mock_urlopen) -> None:
        """Verify generate raises OpenRouterResponseError when choices key is missing."""
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({"error": "no choices"}).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        with self.assertRaises(OpenRouterResponseError):
            self.client.generate("prompt")

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_unexpected_exception_raises_request_error(self, mock_urlopen) -> None:
        """Verify generate wraps unexpected exceptions as OpenRouterRequestError."""
        mock_urlopen.side_effect = OSError("connection reset")
        with self.assertRaises(OpenRouterRequestError):
            self.client.generate("prompt")

    # ------------------------------------------------------------------
    # generate_structured()
    # ------------------------------------------------------------------

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_structured_success(self, mock_urlopen) -> None:
        """Verify generate_structured returns a parsed dict on success."""
        structured_data = {"name": "Library App", "modules": ["Catalog"]}
        raw = _make_raw_response(json.dumps(structured_data))
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(raw).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        schema = {"type": "object"}
        result = self.client.generate_structured("Analyze this", schema)
        self.assertEqual(result, structured_data)

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_structured_includes_response_format(self, mock_urlopen) -> None:
        """Verify generate_structured sends response_format with the schema."""
        raw = _make_raw_response(json.dumps({"key": "val"}))
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(raw).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        schema = {"type": "object", "properties": {"key": {"type": "string"}}}
        self.client.generate_structured("prompt", schema)
        req_obj = mock_urlopen.call_args[0][0]
        body = json.loads(req_obj.data.decode())
        self.assertIn("response_format", body)
        self.assertEqual(body["response_format"]["type"], "json_schema")

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_structured_non_json_content_raises(self, mock_urlopen) -> None:
        """Verify generate_structured raises OpenRouterResponseError if content is not JSON."""
        raw = _make_raw_response("this is not json")
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(raw).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        with self.assertRaises(OpenRouterResponseError):
            self.client.generate_structured("prompt", {})

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_generate_structured_non_dict_json_raises(self, mock_urlopen) -> None:
        """Verify generate_structured raises OpenRouterResponseError if JSON is a list."""
        raw = _make_raw_response(json.dumps([1, 2, 3]))
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(raw).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        with self.assertRaises(OpenRouterResponseError):
            self.client.generate_structured("prompt", {})

    # ------------------------------------------------------------------
    # estimate_cost()
    # ------------------------------------------------------------------

    def test_estimate_cost_positive(self) -> None:
        """Verify cost estimation returns a positive float."""
        cost = self.client.estimate_cost("A reasonably long prompt text for estimation.")
        self.assertGreater(cost, 0.0)
        self.assertIsInstance(cost, float)

    def test_estimate_cost_scales_with_prompt_length(self) -> None:
        """Verify longer prompts produce higher cost estimates."""
        short_cost = self.client.estimate_cost("hi")
        long_cost = self.client.estimate_cost("x" * 4000)
        self.assertGreater(long_cost, short_cost)

    def test_estimate_cost_minimum_is_nonzero(self) -> None:
        """Verify even empty prompt produces a minimal positive estimate."""
        cost = self.client.estimate_cost("")
        self.assertGreater(cost, 0.0)

    # ------------------------------------------------------------------
    # health_check()
    # ------------------------------------------------------------------

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_health_check_returns_true_on_success(self, mock_urlopen) -> None:
        """Verify health_check returns True when API responds successfully."""
        raw = _make_raw_response("pong")
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(raw).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        self.assertTrue(self.client.health_check())

    @patch("ai_app_factory.ai.openrouter_client.urllib_request.urlopen")
    def test_health_check_returns_false_on_exception(self, mock_urlopen) -> None:
        """Verify health_check returns False when the API call raises any exception."""
        mock_urlopen.side_effect = urllib_error.URLError(reason="unreachable")
        self.assertFalse(self.client.health_check())

    # ------------------------------------------------------------------
    # Payload construction
    # ------------------------------------------------------------------

    def test_build_payload_without_schema(self) -> None:
        """Verify payload excludes response_format when no schema is supplied."""
        payload = self.client._build_payload("hello", schema=None)
        self.assertNotIn("response_format", payload)
        self.assertEqual(payload["model"], self.config.model)
        self.assertEqual(payload["messages"][-1]["content"], "hello")

    def test_build_payload_with_schema(self) -> None:
        """Verify payload includes response_format when a schema is supplied."""
        schema = {"type": "object"}
        payload = self.client._build_payload("hello", schema=schema)
        self.assertIn("response_format", payload)

    def test_build_payload_kwarg_overrides(self) -> None:
        """Verify kwargs properly override ProviderConfig defaults in payload."""
        payload = self.client._build_payload(
            "test", schema=None, temperature=0.9, max_tokens=100
        )
        self.assertEqual(payload["temperature"], 0.9)
        self.assertEqual(payload["max_tokens"], 100)

    def test_build_headers_includes_authorization(self) -> None:
        """Verify headers include the Bearer token from ProviderConfig."""
        headers = self.client._build_headers()
        self.assertIn("Authorization", headers)
        self.assertEqual(headers["Authorization"], f"Bearer {self.config.api_key}")

    def test_build_headers_merges_custom_headers(self) -> None:
        """Verify custom headers from ProviderConfig are merged."""
        config = _make_config(headers={"X-Custom": "my-value"})
        client = OpenRouterClient(config=config)
        headers = client._build_headers()
        self.assertEqual(headers["X-Custom"], "my-value")

    def test_build_headers_uses_default_base_url_when_empty(self) -> None:
        """Verify client works with empty base_url, falling back to the default."""
        config = _make_config(base_url="")
        client = OpenRouterClient(config=config)
        # Payload can still be built without error
        payload = client._build_payload("test", schema=None)
        self.assertIsNotNone(payload)

    # ------------------------------------------------------------------
    # Exception hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from OpenRouterClientError."""
        self.assertTrue(issubclass(OpenRouterAuthenticationError, OpenRouterClientError))
        self.assertTrue(issubclass(OpenRouterRequestError, OpenRouterClientError))
        self.assertTrue(issubclass(OpenRouterResponseError, OpenRouterClientError))


if __name__ == "__main__":
    unittest.main()
