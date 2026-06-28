# -*- coding: utf-8 -*-
"""
BuilderRegistry module.
Central registry for builder classes and dynamic instantiation.
"""

import inspect
import threading
from typing import Any, Dict, List, Type

from ai_app_factory.builders.builder_registry_exceptions import (
    BuilderNotFoundError,
    BuilderRegistrationError,
    BuilderRegistryError,
)


class BuilderRegistry:
    """
    Thread-safe, builder-agnostic central registry for registering, lookup,
    and dynamic instantiation of builder components.
    """

    def __init__(self) -> None:
        """Initializes the BuilderRegistry with a thread lock and registry map."""
        self._lock = threading.Lock()
        self._registry: Dict[str, Type] = {}

    def register(self, name: str, builder_class: Type) -> None:
        """
        Registers a builder class under a unique name.

        Args:
            name (str): The name to register the builder under.
            builder_class (Type): The builder class.

        Raises:
            BuilderRegistrationError: If name is invalid, duplicate, not a class,
                                       or represents an abstract class.
        """
        with self._lock:
            normalized_name = self._normalize_builder_name(name)
            self._validate_builder(normalized_name, builder_class)
            self._registry[normalized_name] = builder_class

    def unregister(self, name: str) -> None:
        """
        Unregisters a builder class by name.

        Args:
            name (str): The name of the builder to unregister.

        Raises:
            BuilderNotFoundError: If the builder is not registered.
        """
        with self._lock:
            normalized_name = self._normalize_builder_name(name)
            if normalized_name not in self._registry:
                raise BuilderNotFoundError(
                    f"Builder '{name}' is not registered."
                )
            del self._registry[normalized_name]

    def create(self, name: str, *args, **kwargs) -> Any:
        """
        Instantiates a registered builder with constructor arguments.

        Args:
            name (str): The registered name of the builder.
            *args: Positional arguments for the constructor.
            **kwargs: Keyword arguments for the constructor.

        Returns:
            Any: An instance of the requested builder class.

        Raises:
            BuilderNotFoundError: If the builder is not found in the registry.
            BuilderRegistryError: If instantiation fails due to a constructor exception.
        """
        with self._lock:
            normalized_name = self._normalize_builder_name(name)
            if normalized_name not in self._registry:
                raise BuilderNotFoundError(
                    f"Builder '{name}' is not registered."
                )
            builder_class = self._registry[normalized_name]

        try:
            return builder_class(*args, **kwargs)
        except Exception as exc:
            raise BuilderRegistryError(
                f"Failed to instantiate builder '{name}': {exc}"
            ) from exc

    def exists(self, name: str) -> bool:
        """
        Checks if a builder is registered.

        Args:
            name (str): The name of the builder.

        Returns:
            bool: True if registered, False otherwise.
        """
        with self._lock:
            try:
                normalized_name = self._normalize_builder_name(name)
            except BuilderRegistrationError:
                return False
            return normalized_name in self._registry

    def supported_builders(self) -> List[str]:
        """
        Lists all registered builder names in sorted order.

        Returns:
            List[str]: List of normalized registered builder names.
        """
        with self._lock:
            return sorted(list(self._registry.keys()))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _normalize_builder_name(self, name: str) -> str:
        """
        Trims and lowercases the builder name.

        Args:
            name (str): The raw name string.

        Returns:
            str: Normalized builder name.

        Raises:
            BuilderRegistrationError: If the name is empty or not a string.
        """
        if not isinstance(name, str) or not name.strip():
            raise BuilderRegistrationError(
                "Builder name must be a non-empty string."
            )
        return name.strip().lower()

    def _validate_builder(self, name: str, builder_class: Type) -> None:
        """
        Validates builder class structure and registration rules.

        Args:
            name (str): The normalized builder name.
            builder_class (Type): The builder class.

        Raises:
            BuilderRegistrationError: If verification checks fail.
        """
        if name in self._registry:
            raise BuilderRegistrationError(
                f"Builder with name '{name}' is already registered."
            )

        if not inspect.isclass(builder_class):
            raise BuilderRegistrationError(
                f"Registration target for '{name}' must be a class, got {type(builder_class).__name__}."
            )

        if inspect.isabstract(builder_class):
            raise BuilderRegistrationError(
                f"Cannot register abstract class for builder '{name}'."
            )
