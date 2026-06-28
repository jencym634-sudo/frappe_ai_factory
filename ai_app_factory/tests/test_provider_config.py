# -*- coding: utf-8 -*-
"""
Unit tests for Provider Configuration models.
"""

import unittest
from typing import Any, Dict

from ai_app_factory.ai.provider_config import ProviderCapabilities, ProviderConfig


class TestProviderConfig(unittest.TestCase):
    """Validates ProviderConfig and ProviderCapabilities model creation, defaults, and field preservation."""

    def test_capabilities_default_initialization(self) -> None:
        """Verify default values of ProviderCapabilities fields."""
        caps = ProviderCapabilities()
        self.assertTrue(caps.supports_chat)
        self.assertFalse(caps.supports_streaming)
        self.assertFalse(caps.supports_structured_output)
        self.assertFalse(caps.supports_function_calling)
        self.assertFalse(caps.supports_vision)
        self.assertFalse(caps.supports_embeddings)
        self.assertFalse(caps.supports_image_generation)
        self.assertFalse(caps.supports_audio)
        self.assertFalse(caps.supports_reasoning)

    def test_capabilities_custom_initialization(self) -> None:
        """Verify custom values of ProviderCapabilities fields."""
        caps = ProviderCapabilities(
            supports_chat=False,
            supports_streaming=True,
            supports_structured_output=True,
            supports_function_calling=True,
            supports_vision=True,
            supports_embeddings=True,
            supports_image_generation=True,
            supports_audio=True,
            supports_reasoning=True
        )
        self.assertFalse(caps.supports_chat)
        self.assertTrue(caps.supports_streaming)
        self.assertTrue(caps.supports_structured_output)
        self.assertTrue(caps.supports_function_calling)
        self.assertTrue(caps.supports_vision)
        self.assertTrue(caps.supports_embeddings)
        self.assertTrue(caps.supports_image_generation)
        self.assertTrue(caps.supports_audio)
        self.assertTrue(caps.supports_reasoning)

    def test_config_default_initialization(self) -> None:
        """Verify default values of ProviderConfig fields."""
        cfg = ProviderConfig(provider_name="openai")
        self.assertEqual(cfg.provider_name, "openai")
        self.assertEqual(cfg.display_name, "")
        self.assertTrue(cfg.enabled)
        self.assertEqual(cfg.api_key, "")
        self.assertEqual(cfg.base_url, "")
        self.assertEqual(cfg.model, "")
        self.assertEqual(cfg.organization, "")
        self.assertEqual(cfg.api_version, "")
        self.assertEqual(cfg.timeout, 60.0)
        self.assertEqual(cfg.max_retries, 3)
        self.assertEqual(cfg.temperature, 0.2)
        self.assertEqual(cfg.max_tokens, 4096)
        self.assertEqual(cfg.top_p, 1.0)
        self.assertEqual(cfg.frequency_penalty, 0.0)
        self.assertEqual(cfg.presence_penalty, 0.0)
        self.assertIsNone(cfg.headers)
        self.assertIsNone(cfg.metadata)

    def test_config_custom_initialization(self) -> None:
        """Verify custom values of ProviderConfig fields."""
        headers = {"Authorization": "Bearer key"}
        meta = {"region": "us-east"}
        cfg = ProviderConfig(
            provider_name="gemini",
            display_name="Google Gemini",
            enabled=False,
            api_key="secret",
            base_url="https://api.google.com",
            model="gemini-1.5-pro",
            organization="org123",
            api_version="v1beta",
            timeout=30.0,
            max_retries=5,
            temperature=0.8,
            max_tokens=1000,
            top_p=0.9,
            frequency_penalty=0.1,
            presence_penalty=0.2,
            headers=headers,
            metadata=meta
        )
        self.assertEqual(cfg.provider_name, "gemini")
        self.assertEqual(cfg.display_name, "Google Gemini")
        self.assertFalse(cfg.enabled)
        self.assertEqual(cfg.api_key, "secret")
        self.assertEqual(cfg.base_url, "https://api.google.com")
        self.assertEqual(cfg.model, "gemini-1.5-pro")
        self.assertEqual(cfg.organization, "org123")
        self.assertEqual(cfg.api_version, "v1beta")
        self.assertEqual(cfg.timeout, 30.0)
        self.assertEqual(cfg.max_retries, 5)
        self.assertEqual(cfg.temperature, 0.8)
        self.assertEqual(cfg.max_tokens, 1000)
        self.assertEqual(cfg.top_p, 0.9)
        self.assertEqual(cfg.frequency_penalty, 0.1)
        self.assertEqual(cfg.presence_penalty, 0.2)
        self.assertEqual(cfg.headers, headers)
        self.assertEqual(cfg.metadata, meta)

    def test_dataclass_equality(self) -> None:
        """Verify dataclass equality functions correctly."""
        caps1 = ProviderCapabilities()
        caps2 = ProviderCapabilities()
        caps3 = ProviderCapabilities(supports_chat=False)
        self.assertEqual(caps1, caps2)
        self.assertNotEqual(caps1, caps3)

        cfg1 = ProviderConfig(provider_name="openai")
        cfg2 = ProviderConfig(provider_name="openai")
        cfg3 = ProviderConfig(provider_name="gemini")
        self.assertEqual(cfg1, cfg2)
        self.assertNotEqual(cfg1, cfg3)


if __name__ == "__main__":
    unittest.main()
