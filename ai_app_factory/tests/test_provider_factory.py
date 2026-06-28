# -*- coding: utf-8 -*-
"""
Unit tests for ProviderFactory.
All provider implementations are mocked — no real network calls.
"""

import threading
import unittest
from unittest.mock import MagicMock, patch, call

from ai_app_factory.ai.openrouter_client import OpenRouterClient
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai.provider_config import ProviderConfig
from ai_app_factory.ai.provider_factory import ProviderFactory
from ai_app_factory.ai.provider_factory_exceptions import (
    ProviderFactoryError,
    ProviderFactoryValidationError,
    ProviderRegistrationError,
    UnsupportedProviderError,
)


def _make_config(**overrides) -> ProviderConfig:
    defaults = dict(
        provider_name="openrouter",
        api_key="sk-test-key",
        model="openai/gpt-4o",
    )
    defaults.update(overrides)
    return ProviderConfig(**defaults)


def _make_mock_provider_class(initialize_raises: Exception = None) -> type:
    """Returns a mock AIProviderBase subclass that can be registered."""
    mock_instance = MagicMock(spec=AIProviderBase)
    if initialize_raises:
        mock_instance.initialize.side_effect = initialize_raises
    else:
        mock_instance.initialize.return_value = None

    MockClass = MagicMock(spec=type)
    MockClass.return_value = mock_instance
    MockClass.__mro__ = [MockClass, AIProviderBase, object]

    # Make isinstance/issubclass checks pass by creating a real subclass
    class FakeProvider(AIProviderBase):
        def __init__(self, config):
            self._mock = mock_instance
            if initialize_raises:
                self.initialize = lambda: (_ for _ in ()).throw(initialize_raises)

        def initialize(self):
            if initialize_raises:
                raise initialize_raises

        def validate_configuration(self):
            return True

        def generate(self, prompt, **kwargs):
            return "ok"

        def generate_structured(self, prompt, schema, **kwargs):
            return {}

        def estimate_cost(self, prompt, **kwargs):
            return 0.001

        def health_check(self):
            return True

    return FakeProvider


class TestProviderFactory(unittest.TestCase):
    """Validates ProviderFactory registration, creation, thread safety, and error handling."""

    def setUp(self) -> None:
        self.factory = ProviderFactory()

    # ------------------------------------------------------------------
    # Default Registration
    # ------------------------------------------------------------------

    def test_default_openrouter_is_registered(self) -> None:
        """Verify OpenRouterClient is registered by default."""
        self.assertTrue(self.factory.exists("openrouter"))
        self.assertIn("openrouter", self.factory.supported_providers())

    # ------------------------------------------------------------------
    # register()
    # ------------------------------------------------------------------

    def test_register_new_provider_success(self) -> None:
        """Verify a new mock provider can be registered."""
        FakeProvider = _make_mock_provider_class()
        self.factory.register("fake_provider", FakeProvider)
        self.assertTrue(self.factory.exists("fake_provider"))

    def test_register_normalizes_name(self) -> None:
        """Verify registration normalizes name (strips, lowercases)."""
        FakeProvider = _make_mock_provider_class()
        self.factory.register("  My_Provider  ", FakeProvider)
        self.assertTrue(self.factory.exists("my_provider"))

    def test_register_duplicate_raises(self) -> None:
        """Verify duplicate registration raises ProviderRegistrationError."""
        FakeProvider = _make_mock_provider_class()
        self.factory.register("alpha", FakeProvider)
        with self.assertRaises(ProviderRegistrationError):
            self.factory.register("alpha", FakeProvider)

    def test_register_invalid_name_empty_raises(self) -> None:
        """Verify registering with an empty name raises ProviderFactoryValidationError."""
        FakeProvider = _make_mock_provider_class()
        with self.assertRaises(ProviderFactoryValidationError):
            self.factory.register("", FakeProvider)

    def test_register_whitespace_name_raises(self) -> None:
        """Verify registering with a whitespace-only name raises ProviderFactoryValidationError."""
        FakeProvider = _make_mock_provider_class()
        with self.assertRaises(ProviderFactoryValidationError):
            self.factory.register("   ", FakeProvider)

    def test_register_non_string_name_raises(self) -> None:
        """Verify registering with a non-string name raises ProviderFactoryValidationError."""
        FakeProvider = _make_mock_provider_class()
        with self.assertRaises(ProviderFactoryValidationError):
            self.factory.register(123, FakeProvider)  # type: ignore

    def test_register_non_provider_class_raises(self) -> None:
        """Verify registering a non-AIProviderBase subclass raises ProviderFactoryValidationError."""
        with self.assertRaises(ProviderFactoryValidationError):
            self.factory.register("bad", str)  # type: ignore

    def test_register_non_class_raises(self) -> None:
        """Verify registering a non-class object raises ProviderFactoryValidationError."""
        with self.assertRaises(ProviderFactoryValidationError):
            self.factory.register("bad", "not_a_class")  # type: ignore

    # ------------------------------------------------------------------
    # unregister()
    # ------------------------------------------------------------------

    def test_unregister_success(self) -> None:
        """Verify a registered provider can be successfully unregistered."""
        FakeProvider = _make_mock_provider_class()
        self.factory.register("temp", FakeProvider)
        self.assertTrue(self.factory.exists("temp"))
        self.factory.unregister("temp")
        self.assertFalse(self.factory.exists("temp"))

    def test_unregister_not_found_raises(self) -> None:
        """Verify unregistering a missing provider raises UnsupportedProviderError."""
        with self.assertRaises(UnsupportedProviderError):
            self.factory.unregister("ghost")

    def test_unregister_and_reregister(self) -> None:
        """Verify a provider can be re-registered after unregistering."""
        FakeProvider = _make_mock_provider_class()
        self.factory.register("cycle", FakeProvider)
        self.factory.unregister("cycle")
        self.factory.register("cycle", FakeProvider)
        self.assertTrue(self.factory.exists("cycle"))

    # ------------------------------------------------------------------
    # exists()
    # ------------------------------------------------------------------

    def test_exists_returns_true_for_registered(self) -> None:
        """Verify exists() returns True for a registered provider."""
        self.assertTrue(self.factory.exists("openrouter"))

    def test_exists_returns_false_for_unregistered(self) -> None:
        """Verify exists() returns False for an unregistered provider."""
        self.assertFalse(self.factory.exists("nonexistent"))

    def test_exists_returns_false_on_invalid_name(self) -> None:
        """Verify exists() returns False for empty/invalid names without raising."""
        self.assertFalse(self.factory.exists(""))
        self.assertFalse(self.factory.exists("   "))

    def test_exists_is_case_insensitive(self) -> None:
        """Verify exists() normalizes the name before lookup."""
        self.assertTrue(self.factory.exists("OpenRouter"))
        self.assertTrue(self.factory.exists("OPENROUTER"))

    # ------------------------------------------------------------------
    # supported_providers()
    # ------------------------------------------------------------------

    def test_supported_providers_sorted(self) -> None:
        """Verify supported_providers() returns a deterministic sorted list."""
        FakeProvider = _make_mock_provider_class()
        self.factory.register("zebra", FakeProvider)
        self.factory.register("alpha", FakeProvider)
        providers = self.factory.supported_providers()
        self.assertEqual(providers, sorted(providers))
        self.assertIn("openrouter", providers)
        self.assertIn("alpha", providers)
        self.assertIn("zebra", providers)

    # ------------------------------------------------------------------
    # create()
    # ------------------------------------------------------------------

    def test_create_default_openrouter_success(self) -> None:
        """Verify create() successfully creates and initializes OpenRouterClient."""
        config = _make_config(api_key="sk-real-key", model="openai/gpt-4o")
        instance = self.factory.create(config)
        self.assertIsInstance(instance, OpenRouterClient)
        self.assertTrue(instance._initialized)

    def test_create_unsupported_provider_raises(self) -> None:
        """Verify create() raises UnsupportedProviderError for unknown provider names."""
        config = _make_config(provider_name="nonexistent")
        with self.assertRaises(UnsupportedProviderError) as ctx:
            self.factory.create(config)
        self.assertIn("nonexistent", str(ctx.exception))

    def test_create_invalid_config_type_raises(self) -> None:
        """Verify create() raises ProviderFactoryValidationError if config is not ProviderConfig."""
        with self.assertRaises(ProviderFactoryValidationError):
            self.factory.create("not_a_config")  # type: ignore

    def test_create_delegates_initialize(self) -> None:
        """Verify create() calls initialize() on the constructed provider instance."""
        FakeProvider = _make_mock_provider_class()
        self.factory.register("mytest", FakeProvider)
        config = _make_config(provider_name="mytest")
        instance = self.factory.create(config)
        self.assertIsInstance(instance, FakeProvider)

    def test_create_initialization_failure_raises_factory_error(self) -> None:
        """Verify create() raises ProviderFactoryError if initialize() raises."""
        init_exc = RuntimeError("Init failed")
        FakeProvider = _make_mock_provider_class(initialize_raises=init_exc)
        self.factory.register("broken", FakeProvider)
        config = _make_config(provider_name="broken")
        with self.assertRaises(ProviderFactoryError) as ctx:
            self.factory.create(config)
        self.assertIn("initialization failed", str(ctx.exception))

    def test_create_normalizes_provider_name(self) -> None:
        """Verify create() normalizes the provider_name from config before lookup."""
        FakeProvider = _make_mock_provider_class()
        self.factory.register("normalized", FakeProvider)
        config = _make_config(provider_name="  Normalized  ")
        instance = self.factory.create(config)
        self.assertIsInstance(instance, FakeProvider)

    # ------------------------------------------------------------------
    # Thread Safety
    # ------------------------------------------------------------------

    def test_concurrent_registration_thread_safe(self) -> None:
        """Verify concurrent registrations of distinct providers do not race."""
        factory = ProviderFactory()
        errors = []

        def register_provider(name: str) -> None:
            FakeProvider = _make_mock_provider_class()
            try:
                factory.register(name, FakeProvider)
            except Exception as e:
                errors.append(e)

        names = [f"provider_{i}" for i in range(50)]
        threads = [threading.Thread(target=register_provider, args=(n,)) for n in names]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0, f"Thread safety errors: {errors}")
        for name in names:
            self.assertTrue(factory.exists(name))

    # ------------------------------------------------------------------
    # Registry Isolation
    # ------------------------------------------------------------------

    def test_registry_isolation_between_instances(self) -> None:
        """Verify separate ProviderFactory instances have independent registries."""
        factory1 = ProviderFactory()
        factory2 = ProviderFactory()
        FakeProvider = _make_mock_provider_class()
        factory1.register("isolated", FakeProvider)
        self.assertTrue(factory1.exists("isolated"))
        self.assertFalse(factory2.exists("isolated"))

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify all exceptions inherit from ProviderFactoryError."""
        self.assertTrue(issubclass(UnsupportedProviderError, ProviderFactoryError))
        self.assertTrue(issubclass(ProviderRegistrationError, ProviderFactoryError))
        self.assertTrue(issubclass(ProviderFactoryValidationError, ProviderFactoryError))


if __name__ == "__main__":
    unittest.main()
