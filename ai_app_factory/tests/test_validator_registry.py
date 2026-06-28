# -*- coding: utf-8 -*-
"""
Unit tests for ValidatorRegistry.
"""

import abc
import threading
import unittest
from typing import List

from ai_app_factory.validators.validator_registry import ValidatorRegistry
from ai_app_factory.validators.validator_registry_exceptions import (
    ValidatorNotFoundError,
    ValidatorRegistrationError,
    ValidatorRegistryError,
)


class MockValidator:
    """A standard mock validator class for testing."""
    def __init__(self, value: int = 10, fail: bool = False) -> None:
        if fail:
            raise ValueError("Constructor failure triggered.")
        self.value = value


class AbstractValidator(abc.ABC):
    """An abstract class that should be rejected by registration."""
    @abc.abstractmethod
    def validate(self) -> bool:
        pass


class TestValidatorRegistry(unittest.TestCase):
    """Validates registration, lookup, creation, thread-safety, and exceptions."""

    def setUp(self) -> None:
        self.registry = ValidatorRegistry()

    # ------------------------------------------------------------------
    # Exception Hierarchy
    # ------------------------------------------------------------------

    def test_exception_hierarchy(self) -> None:
        """Verify ValidatorRegistry custom exceptions inherit correctly."""
        self.assertTrue(issubclass(ValidatorRegistrationError, ValidatorRegistryError))
        self.assertTrue(issubclass(ValidatorNotFoundError, ValidatorRegistryError))

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def test_registration_success(self) -> None:
        """Verify registering a valid class succeeds and normalizes names."""
        self.registry.register("MockVal", MockValidator)
        self.assertTrue(self.registry.exists("MockVal"))
        self.assertTrue(self.registry.exists("mockval"))
        self.assertTrue(self.registry.exists("  mockval  "))

    def test_registration_duplicate_raises(self) -> None:
        """Verify registering duplicate name raises ValidatorRegistrationError."""
        self.registry.register("mock", MockValidator)
        with self.assertRaises(ValidatorRegistrationError) as ctx:
            self.registry.register("MOCK", MockValidator)
        self.assertIn("already registered", str(ctx.exception))

    def test_registration_invalid_name_raises(self) -> None:
        """Verify registering with empty or whitespace-only name raises error."""
        with self.assertRaises(ValidatorRegistrationError):
            self.registry.register("", MockValidator)
        with self.assertRaises(ValidatorRegistrationError):
            self.registry.register("   ", MockValidator)
        with self.assertRaises(ValidatorRegistrationError):
            self.registry.register(None, MockValidator)  # type: ignore

    def test_registration_invalid_class_raises(self) -> None:
        """Verify registering a non-class raises ValidatorRegistrationError."""
        with self.assertRaises(ValidatorRegistrationError) as ctx:
            self.registry.register("not_class", "just a string")  # type: ignore
        self.assertIn("must be a class", str(ctx.exception))

    def test_registration_abstract_class_raises(self) -> None:
        """Verify registering an abstract class raises ValidatorRegistrationError."""
        with self.assertRaises(ValidatorRegistrationError) as ctx:
            self.registry.register("abstract", AbstractValidator)
        self.assertIn("Cannot register abstract class", str(ctx.exception))

    # ------------------------------------------------------------------
    # Lookup & Unregister
    # ------------------------------------------------------------------

    def test_exists_checks(self) -> None:
        """Verify exists returns correct values for various cases."""
        self.assertFalse(self.registry.exists("mock"))
        self.assertFalse(self.registry.exists(""))
        self.assertFalse(self.registry.exists(None))  # type: ignore
        
        self.registry.register("mock", MockValidator)
        self.assertTrue(self.registry.exists("mock"))

    def test_supported_validators(self) -> None:
        """Verify supported_validators returns sorted registered names."""
        self.assertEqual(self.registry.supported_validators(), [])
        
        self.registry.register("val_c", MockValidator)
        self.registry.register("val_a", MockValidator)
        self.registry.register("val_b", MockValidator)
        
        self.assertEqual(
            self.registry.supported_validators(),
            ["val_a", "val_b", "val_c"]
        )

    def test_unregister_success(self) -> None:
        """Verify unregistering removes a validator from registry."""
        self.registry.register("mock", MockValidator)
        self.assertTrue(self.registry.exists("mock"))
        
        self.registry.unregister("mock")
        self.assertFalse(self.registry.exists("mock"))

    def test_unregister_unknown_raises(self) -> None:
        """Verify unregistering unknown validator raises ValidatorNotFoundError."""
        with self.assertRaises(ValidatorNotFoundError) as ctx:
            self.registry.unregister("unknown")
        self.assertIn("not registered", str(ctx.exception))

    # ------------------------------------------------------------------
    # Creation
    # ------------------------------------------------------------------

    def test_create_success(self) -> None:
        """Verify create instantiates validator with correct args and kwargs."""
        self.registry.register("mock", MockValidator)
        instance = self.registry.create("mock", 42, fail=False)
        self.assertIsInstance(instance, MockValidator)
        self.assertEqual(instance.value, 42)

    def test_create_unknown_raises(self) -> None:
        """Verify create raises ValidatorNotFoundError for unregistered validator."""
        with self.assertRaises(ValidatorNotFoundError) as ctx:
            self.registry.create("unknown")
        self.assertIn("not registered", str(ctx.exception))

    def test_create_constructor_failure_wrapping(self) -> None:
        """Verify constructor errors are wrapped in ValidatorRegistryError and preserve chain."""
        self.registry.register("mock", MockValidator)
        with self.assertRaises(ValidatorRegistryError) as ctx:
            self.registry.create("mock", fail=True)
        
        self.assertIn("Failed to instantiate validator", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, ValueError)

    # ------------------------------------------------------------------
    # Thread Safety
    # ------------------------------------------------------------------

    def test_concurrent_registration_creation_lookup(self) -> None:
        """Verify registry behaves correctly and remains consistent under heavy concurrency."""
        num_threads = 20
        threads: List[threading.Thread] = []
        errors: List[Exception] = []

        def worker(index: int) -> None:
            name = f"ThreadVal_{index}"
            try:
                # Concurrent registration
                self.registry.register(name, MockValidator)
                
                # Concurrent exists lookup
                if not self.registry.exists(name):
                    raise AssertionError(f"Expected {name} to exist.")
                
                # Concurrent creation
                instance = self.registry.create(name, value=index)
                if not isinstance(instance, MockValidator) or instance.value != index:
                    raise AssertionError(f"Instance verification failed for {name}.")
                
                # Concurrent list inspection
                supported = self.registry.supported_validators()
                if name.lower() not in supported:
                    raise AssertionError(f"Expected {name} in supported list.")
            except Exception as e:
                errors.append(e)

        for i in range(num_threads):
            t = threading.Thread(target=worker, args=(i,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        # If any thread raised an error, fail test
        if errors:
            self.fail(f"Concurrent execution failed with errors: {errors}")

        # Final consistency check
        supported_final = self.registry.supported_validators()
        self.assertEqual(len(supported_final), num_threads)


if __name__ == "__main__":
    unittest.main()
