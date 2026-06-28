# -*- coding: utf-8 -*-
"""
Unit tests for ProviderRegistry.
"""

import threading
import unittest
from typing import Any

from ai_app_factory.registry.provider_registry import ProviderRegistry
from ai_app_factory.registry.provider_registry_exceptions import (
    ProviderAlreadyRegisteredError,
    ProviderNotFoundError,
    ProviderValidationError,
)


class DummyProviderOpenAI:
    pass


class DummyProviderGemini:
    pass


class TestProviderRegistry(unittest.TestCase):
    """Validates ProviderRegistry registration, retrieval, thread-safety, and error states."""

    def setUp(self) -> None:
        self.registry = ProviderRegistry()

    def test_registry_isolation(self) -> None:
        """Verify different instances of ProviderRegistry are isolated from each other."""
        other_registry = ProviderRegistry()
        self.registry.register("openai", DummyProviderOpenAI)
        
        self.assertTrue(self.registry.exists("openai"))
        self.assertFalse(other_registry.exists("openai"))

    def test_successful_registration_and_exists(self) -> None:
        """Verify registering a provider and checking its existence."""
        self.assertFalse(self.registry.exists("openai"))
        self.registry.register("openai", DummyProviderOpenAI)
        self.assertTrue(self.registry.exists("openai"))
        self.assertTrue(self.registry.exists("  OPENAI  "))  # normalization test

    def test_invalid_registration_arguments(self) -> None:
        """Verify invalid name arguments raise ProviderValidationError."""
        with self.assertRaises(ProviderValidationError):
            self.registry.register("", DummyProviderOpenAI)
        with self.assertRaises(ProviderValidationError):
            self.registry.register("   ", DummyProviderOpenAI)
        with self.assertRaises(ProviderValidationError):
            self.registry.register(None, DummyProviderOpenAI)  # type: ignore

    def test_duplicate_registration_raises(self) -> None:
        """Verify duplicate registrations raise ProviderAlreadyRegisteredError."""
        self.registry.register("openai", DummyProviderOpenAI)
        with self.assertRaises(ProviderAlreadyRegisteredError):
            self.registry.register("openai", DummyProviderOpenAI)
        with self.assertRaises(ProviderAlreadyRegisteredError):
            self.registry.register("  OpenAI  ", DummyProviderGemini)

    def test_successful_retrieval(self) -> None:
        """Verify retrieving a registered provider class."""
        self.registry.register("openai", DummyProviderOpenAI)
        provider_cls = self.registry.get("openai")
        self.assertIs(provider_cls, DummyProviderOpenAI)

        # check normalization
        provider_cls_normalized = self.registry.get("  OpenAI  ")
        self.assertIs(provider_cls_normalized, DummyProviderOpenAI)

    def test_retrieval_invalid_arguments_raises(self) -> None:
        """Verify get() raises ProviderValidationError on invalid name input."""
        with self.assertRaises(ProviderValidationError):
            self.registry.get("")
        with self.assertRaises(ProviderValidationError):
            self.registry.get("   ")
        with self.assertRaises(ProviderValidationError):
            self.registry.get(None)  # type: ignore

    def test_missing_provider_retrieval_raises(self) -> None:
        """Verify get() raises ProviderNotFoundError for unregistered provider."""
        with self.assertRaises(ProviderNotFoundError):
            self.registry.get("gemini")

    def test_unregister_provider(self) -> None:
        """Verify unregistering a provider removes it successfully."""
        self.registry.register("openai", DummyProviderOpenAI)
        self.assertTrue(self.registry.exists("openai"))

        self.registry.unregister("openai")
        self.assertFalse(self.registry.exists("openai"))

        # Try to unregister again, should raise ProviderNotFoundError
        with self.assertRaises(ProviderNotFoundError):
            self.registry.unregister("openai")

    def test_unregister_invalid_arguments_raises(self) -> None:
        """Verify unregister() raises ProviderValidationError on invalid name input."""
        with self.assertRaises(ProviderValidationError):
            self.registry.unregister("")
        with self.assertRaises(ProviderValidationError):
            self.registry.unregister("   ")
        with self.assertRaises(ProviderValidationError):
            self.registry.unregister(None)  # type: ignore

    def test_list_providers_sorted(self) -> None:
        """Verify list_providers returns names in deterministic sorted order."""
        self.assertEqual(self.registry.list_providers(), [])

        self.registry.register("gemini", DummyProviderGemini)
        self.registry.register("openai", DummyProviderOpenAI)
        self.registry.register("anthropic", DummyProviderGemini)

        self.assertEqual(
            self.registry.list_providers(),
            ["anthropic", "gemini", "openai"]
        )

    def test_exists_invalid_arguments(self) -> None:
        """Verify exists() handles invalid inputs gracefully by returning False."""
        self.assertFalse(self.registry.exists(""))
        self.assertFalse(self.registry.exists("   "))
        self.assertFalse(self.registry.exists(None))  # type: ignore

    def test_thread_safe_registration(self) -> None:
        """Verify concurrent registrations do not result in race conditions."""
        errors = []

        def worker(provider_name: str, provider_cls: Any) -> None:
            try:
                self.registry.register(provider_name, provider_cls)
            except Exception as e:
                errors.append(e)

        threads = []
        for i in range(50):
            t = threading.Thread(
                target=worker,
                args=(f"provider_{i}", DummyProviderOpenAI)
            )
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0, f"Encountered registration errors: {errors}")
        self.assertEqual(len(self.registry.list_providers()), 50)


if __name__ == "__main__":
    unittest.main()
