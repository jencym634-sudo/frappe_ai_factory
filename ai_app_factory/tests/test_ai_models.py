# -*- coding: utf-8 -*-
"""
Unit tests for AI Request and Response Models.
"""

import unittest
from typing import Any, Dict, List

from ai_app_factory.ai.ai_models import AIRequest, AIResponse


class TestAIModels(unittest.TestCase):
    """Validates AIRequest and AIResponse model creation, defaults, and field preservation."""

    def test_request_default_initialization(self) -> None:
        """Verify default values of AIRequest fields."""
        req = AIRequest(prompt="Test prompt")
        self.assertEqual(req.prompt, "Test prompt")
        self.assertEqual(req.system_prompt, "")
        self.assertEqual(req.model, "")
        self.assertEqual(req.temperature, 0.2)
        self.assertEqual(req.max_tokens, 2048)
        self.assertEqual(req.top_p, 1.0)
        self.assertEqual(req.frequency_penalty, 0.0)
        self.assertEqual(req.presence_penalty, 0.0)
        self.assertIsNone(req.stop_sequences)
        self.assertIsNone(req.metadata)

    def test_request_custom_initialization(self) -> None:
        """Verify custom values of AIRequest fields."""
        metadata = {"key": "val"}
        stop = ["\n"]
        req = AIRequest(
            prompt="Hello",
            system_prompt="Be helpful",
            model="gpt-4",
            temperature=0.7,
            max_tokens=100,
            top_p=0.9,
            frequency_penalty=0.5,
            presence_penalty=0.3,
            stop_sequences=stop,
            metadata=metadata
        )
        self.assertEqual(req.prompt, "Hello")
        self.assertEqual(req.system_prompt, "Be helpful")
        self.assertEqual(req.model, "gpt-4")
        self.assertEqual(req.temperature, 0.7)
        self.assertEqual(req.max_tokens, 100)
        self.assertEqual(req.top_p, 0.9)
        self.assertEqual(req.frequency_penalty, 0.5)
        self.assertEqual(req.presence_penalty, 0.3)
        self.assertEqual(req.stop_sequences, stop)
        self.assertEqual(req.metadata, metadata)

    def test_response_default_initialization(self) -> None:
        """Verify default values of AIResponse fields."""
        res = AIResponse(content="Test response")
        self.assertEqual(res.content, "Test response")
        self.assertIsNone(res.structured_content)
        self.assertEqual(res.model, "")
        self.assertEqual(res.provider, "")
        self.assertEqual(res.prompt_tokens, 0)
        self.assertEqual(res.completion_tokens, 0)
        self.assertEqual(res.total_tokens, 0)
        self.assertEqual(res.estimated_cost, 0.0)
        self.assertEqual(res.latency_seconds, 0.0)
        self.assertEqual(res.finish_reason, "")
        self.assertEqual(res.request_id, "")
        self.assertIsNone(res.raw_response)

    def test_response_custom_initialization(self) -> None:
        """Verify custom values of AIResponse fields."""
        structured = {"result": "ok"}
        raw = {"raw": "dict"}
        res = AIResponse(
            content="Hello World",
            structured_content=structured,
            model="claude-3",
            provider="anthropic",
            prompt_tokens=10,
            completion_tokens=20,
            total_tokens=30,
            estimated_cost=0.0015,
            latency_seconds=1.5,
            finish_reason="stop",
            request_id="req_123",
            raw_response=raw
        )
        self.assertEqual(res.content, "Hello World")
        self.assertEqual(res.structured_content, structured)
        self.assertEqual(res.model, "claude-3")
        self.assertEqual(res.provider, "anthropic")
        self.assertEqual(res.prompt_tokens, 10)
        self.assertEqual(res.completion_tokens, 20)
        self.assertEqual(res.total_tokens, 30)
        self.assertEqual(res.estimated_cost, 0.0015)
        self.assertEqual(res.latency_seconds, 1.5)
        self.assertEqual(res.finish_reason, "stop")
        self.assertEqual(res.request_id, "req_123")
        self.assertEqual(res.raw_response, raw)

    def test_dataclass_equality(self) -> None:
        """Verify that equality works as expected for dataclasses."""
        req1 = AIRequest(prompt="test")
        req2 = AIRequest(prompt="test")
        req3 = AIRequest(prompt="different")
        self.assertEqual(req1, req2)
        self.assertNotEqual(req1, req3)

        res1 = AIResponse(content="test")
        res2 = AIResponse(content="test")
        res3 = AIResponse(content="different")
        self.assertEqual(res1, res2)
        self.assertNotEqual(res1, res3)


if __name__ == "__main__":
    unittest.main()
