# -*- coding: utf-8 -*-
"""
ValidatorRegistry module.
Central registry for validator classes and dynamic instantiation.
"""

import inspect
import threading
from typing import Any, Dict, List, Type

from ai_app_factory.validators.validator_registry_exceptions import (
    ValidatorNotFoundError,
    ValidatorRegistrationError,
    ValidatorRegistryError,
)


class ValidatorRegistry:
    """
    Thread-safe, validator-agnostic central registry for registering, lookup,
    and dynamic instantiation of validation components.
    """

    def __init__(self) -> None:
        """Initializes the ValidatorRegistry with a thread lock and registry map."""
        self._lock = threading.Lock()
        self._registry: Dict[str, Type] = {}

    def register(self, name: str, validator_class: Type) -> None:
        """
        Registers a validator class under a unique name.

        Args:
            name (str): The name to register the validator under.
            validator_class (Type): The validator class.

        Raises:
            ValidatorRegistrationError: If name is invalid, duplicate, not a class,
                                         or represents an abstract class.
        """
        with self._lock:
            normalized_name = self._normalize_validator_name(name)
            self._validate_validator(normalized_name, validator_class)
            self._registry[normalized_name] = validator_class

    def unregister(self, name: str) -> None:
        """
        Unregisters a validator class by name.

        Args:
            name (str): The name of the validator to unregister.

        Raises:
            ValidatorNotFoundError: If the validator is not registered.
        """
        with self._lock:
            normalized_name = self._normalize_validator_name(name)
            if normalized_name not in self._registry:
                raise ValidatorNotFoundError(
                    f"Validator '{name}' is not registered."
                )
            del self._registry[normalized_name]

    def create(self, name: str, *args, **kwargs):
        """
        Instantiates a registered validator with constructor arguments.

        Args:
            name (str): The registered name of the validator.
            *args: Positional arguments for the constructor.
            **kwargs: Keyword arguments for the constructor.

        Returns:
            object: An instance of the requested validator class.

        Raises:
            ValidatorNotFoundError: If the validator is not found in the registry.
            ValidatorRegistryError: If instantiation fails due to a constructor exception.
        """
        with self._lock:
            normalized_name = self._normalize_validator_name(name)
            if normalized_name not in self._registry:
                raise ValidatorNotFoundError(
                    f"Validator '{name}' is not registered."
                )
            validator_class = self._registry[normalized_name]

        try:
            return validator_class(*args, **kwargs)
        except Exception as exc:
            raise ValidatorRegistryError(
                f"Failed to instantiate validator '{name}': {exc}"
            ) from exc

    def exists(self, name: str) -> bool:
        """
        Checks if a validator is registered.

        Args:
            name (str): The name of the validator.

        Returns:
            bool: True if registered, False otherwise.
        """
        with self._lock:
            # We must handle normalization safely to check presence
            try:
                normalized_name = self._normalize_validator_name(name)
            except ValidatorRegistrationError:
                return False
            return normalized_name in self._registry

    def supported_validators(self) -> List[str]:
        """
        Lists all registered validator names in sorted order.

        Returns:
            List[str]: List of normalized registered validator names.
        """
        with self._lock:
            return sorted(list(self._registry.keys()))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _normalize_validator_name(self, name: str) -> str:
        """
        Trims and lowercases the validator name.

        Args:
            name (str): The raw name string.

        Returns:
            str: Normalized validator name.

        Raises:
            ValidatorRegistrationError: If the name is empty or not a string.
        """
        if not isinstance(name, str) or not name.strip():
            raise ValidatorRegistrationError(
                "Validator name must be a non-empty string."
            )
        return name.strip().lower()

    def _validate_validator(self, name: str, validator_class: Type) -> None:
        """
        Validates validator class structure and registration rules.

        Args:
            name (str): The normalized validator name.
            validator_class (Type): The validator class.

        Raises:
            ValidatorRegistrationError: If verification checks fail.
        """
        if name in self._registry:
            raise ValidatorRegistrationError(
                f"Validator with name '{name}' is already registered."
            )

        if not inspect.isclass(validator_class):
            raise ValidatorRegistrationError(
                f"Registration target for '{name}' must be a class, got {type(validator_class).__name__}."
            )

        if inspect.isabstract(validator_class):
            raise ValidatorRegistrationError(
                f"Cannot register abstract class for validator '{name}'."
            )
