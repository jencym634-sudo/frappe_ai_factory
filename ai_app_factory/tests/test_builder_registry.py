# -*- coding: utf-8 -*-
"""
Unit tests for BuilderRegistry.
"""

import abc
import threading
import unittest
from typing import Any, List

from ai_app_factory.builders import register_builtin_builders
from ai_app_factory.builders.builder_registry import BuilderRegistry
from ai_app_factory.builders.builder_registry_exceptions import (
    BuilderNotFoundError,
    BuilderRegistrationError,
    BuilderRegistryError,
    BuilderValidationError,
)


class MockBuilder:
    """A concrete dummy builder for testing."""
    def __init__(self, value: int = 42) -> None:
        self.value = value


class MockBuilderArgs:
    """A concrete dummy builder with required arguments."""
    def __init__(self, val_a: int, val_b: str) -> None:
        self.val_a = val_a
        self.val_b = val_b


class MockFaultyBuilder:
    """A builder whose constructor raises an exception."""
    def __init__(self, *args, **kwargs) -> None:
        raise ValueError("Simulated constructor failure")


class MockAbstractBuilder(abc.ABC):
    """An abstract builder class."""
    @abc.abstractmethod
    def build(self) -> None:
        pass


class TestBuilderRegistry(unittest.TestCase):
    """Verifies BuilderRegistry registration, lookup, thread safety, and exception behavior."""

    def test_exception_hierarchy(self) -> None:
        """Verify BuilderRegistry exceptions inherit correctly."""
        self.assertTrue(issubclass(BuilderRegistrationError, BuilderRegistryError))
        self.assertTrue(issubclass(BuilderNotFoundError, BuilderRegistryError))
        self.assertTrue(issubclass(BuilderValidationError, BuilderRegistryError))
        self.assertTrue(issubclass(BuilderRegistryError, Exception))

    def test_registration_and_lookup(self) -> None:
        """Verify registration, lookup (exists), unregistration, and supported_builders."""
        registry = BuilderRegistry()
        
        self.assertFalse(registry.exists("mock"))
        self.assertEqual(registry.supported_builders(), [])

        # Register
        registry.register("mock", MockBuilder)
        self.assertTrue(registry.exists("mock"))
        self.assertTrue(registry.exists("  MOCK  "))  # case-insensitive and whitespace-trimmed
        self.assertEqual(registry.supported_builders(), ["mock"])

        # Unregister
        registry.unregister("mock")
        self.assertFalse(registry.exists("mock"))
        self.assertEqual(registry.supported_builders(), [])

    def test_duplicate_registration_raises(self) -> None:
        """Verify duplicate registrations raise BuilderRegistrationError."""
        registry = BuilderRegistry()
        registry.register("mock", MockBuilder)

        with self.assertRaises(BuilderRegistrationError) as ctx:
            registry.register("mock", MockBuilder)
        self.assertIn("already registered", str(ctx.exception))

    def test_invalid_names_raise(self) -> None:
        """Verify invalid name types or empty names raise BuilderRegistrationError."""
        registry = BuilderRegistry()

        for invalid_name in [None, "", "   ", 123]:
            with self.assertRaises(BuilderRegistrationError):
                registry.register(invalid_name, MockBuilder)  # type: ignore

    def test_invalid_classes_raise(self) -> None:
        """Verify registering non-class targets or abstract classes raises BuilderRegistrationError."""
        registry = BuilderRegistry()

        # Non-class
        with self.assertRaises(BuilderRegistrationError) as ctx1:
            registry.register("mock_instance", MockBuilder())  # type: ignore
        self.assertIn("must be a class", str(ctx1.exception))

        # Abstract class
        with self.assertRaises(BuilderRegistrationError) as ctx2:
            registry.register("mock_abstract", MockAbstractBuilder)
        self.assertIn("Cannot register abstract class", str(ctx2.exception))

    def test_unregister_not_found_raises(self) -> None:
        """Verify unregistering a non-existent builder raises BuilderNotFoundError."""
        registry = BuilderRegistry()
        with self.assertRaises(BuilderNotFoundError):
            registry.unregister("non_existent")

    def test_create_and_constructor_arguments(self) -> None:
        """Verify create() instantiates builders with arguments correctly."""
        registry = BuilderRegistry()
        registry.register("mock_args", MockBuilderArgs)

        # Create with positional and keyword arguments
        instance = registry.create("mock_args", 100, val_b="hello")
        self.assertIsInstance(instance, MockBuilderArgs)
        self.assertEqual(instance.val_a, 100)
        self.assertEqual(instance.val_b, "hello")

    def test_create_not_found_raises(self) -> None:
        """Verify create() for non-existent builder raises BuilderNotFoundError."""
        registry = BuilderRegistry()
        with self.assertRaises(BuilderNotFoundError):
            registry.create("non_existent")

    def test_create_constructor_failures_wrap_exception(self) -> None:
        """Verify builder constructor exceptions are wrapped with original causes preserved."""
        registry = BuilderRegistry()
        registry.register("faulty", MockFaultyBuilder)

        with self.assertRaises(BuilderRegistryError) as ctx:
            registry.create("faulty")
        
        self.assertIn("Failed to instantiate builder", str(ctx.exception))
        # Verify cause chain
        self.assertIsInstance(ctx.exception.__cause__, ValueError)
        self.assertEqual(str(ctx.exception.__cause__), "Simulated constructor failure")

    def test_register_builtin_builders(self) -> None:
        """Verify register_builtin_builders executes successfully and safely multiple times."""
        registry = BuilderRegistry()

        # Execute once
        register_builtin_builders(registry)
        # Verify supported_builders reflects all built-in builders
        expected = ["dashboard", "doctype", "fixture", "print_format", "report", "web_form", "workspace"]
        self.assertEqual(sorted(registry.supported_builders()), expected)

        # Execute again (should not raise duplicates)
        register_builtin_builders(registry)
        self.assertEqual(sorted(registry.supported_builders()), expected)

    def test_thread_safety(self) -> None:
        """Verify thread-safety of BuilderRegistry under concurrent registration operations."""
        registry = BuilderRegistry()
        errors: List[Exception] = []

        def worker(num: int) -> None:
            try:
                registry.register(f"thread_{num}", MockBuilder)
            except Exception as e:
                errors.append(e)

        threads = []
        for i in range(50):
            t = threading.Thread(target=worker, args=(i,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        self.assertEqual(errors, [])
        self.assertEqual(len(registry.supported_builders()), 50)


if __name__ == "__main__":
    unittest.main()
