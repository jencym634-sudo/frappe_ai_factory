# -*- coding: utf-8 -*-
"""
Unit tests for AIProviderBase.
"""

import unittest
from typing import Any, Dict

from ai_app_factory.ai.provider_base import AIProviderBase


class DummyProvider(AIProviderBase):
    """A minimal dummy implementation of AIProviderBase for testing."""

    def __init__(self) -> None:
        self.initialized = False

    def initialize(self) -> None:
        self.initialized = True

    def validate_configuration(self) -> bool:
        return True

    def generate(self, prompt: str, **kwargs: Any) -> str:
        return f"Response to: {prompt}"

    def generate_structured(self, prompt: str, schema: Dict[str, Any], **kwargs: Any) -> Dict[str, Any]:
        return {"response": f"Structured response to: {prompt}", "schema": schema}

    def estimate_cost(self, prompt: str, **kwargs: Any) -> float:
        return 0.005

    def health_check(self) -> bool:
        return True


class IncompleteProvider(AIProviderBase):
    """An incomplete implementation missing all abstract methods."""
    pass


class TestProviderBase(unittest.TestCase):
    """Validates AIProviderBase contract enforcement, direct instantiation blocking, and subclassing."""

    def test_cannot_instantiate_base_class_directly(self) -> None:
        """Verify that AIProviderBase cannot be instantiated directly."""
        with self.assertRaises(TypeError):
            AIProviderBase()  # type: ignore

    def test_cannot_instantiate_incomplete_subclass(self) -> None:
        """Verify that a subclass missing abstract methods cannot be instantiated."""
        with self.assertRaises(TypeError):
            IncompleteProvider()  # type: ignore

    def test_successful_subclass_instantiation(self) -> None:
        """Verify that a subclass implementing all abstract methods can be instantiated and used."""
        provider = DummyProvider()
        self.assertIsInstance(provider, AIProviderBase)

        # Verify all methods are callable and return expected values
        provider.initialize()
        self.assertTrue(provider.initialized)
        self.assertTrue(provider.validate_configuration())
        self.assertEqual(provider.generate("hello"), "Response to: hello")
        self.assertEqual(
            provider.generate_structured("hello", {"type": "object"}),
            {"response": "Structured response to: hello", "schema": {"type": "object"}}
        )
        self.assertEqual(provider.estimate_cost("hello"), 0.005)
        self.assertTrue(provider.health_check())


if __name__ == "__main__":
    unittest.main()
