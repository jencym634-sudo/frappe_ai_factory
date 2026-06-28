# -*- coding: utf-8 -*-
"""
ProviderRegistry module.
Generic, thread-safe, and provider-agnostic registry for managing AI providers.
"""

import threading
from typing import Any, Dict, List, Type

from ai_app_factory.registry.provider_registry_exceptions import (
    ProviderAlreadyRegisteredError,
    ProviderNotFoundError,
    ProviderValidationError,
)


class ProviderRegistry:
    """
    Thread-safe registry for registering and discovering AI provider implementations.

    This class remains completely provider-agnostic and maintains a map of provider
    names to their corresponding provider classes/implementations.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._registry: Dict[str, Type[Any]] = {}

    def register(self, name: str, provider_cls: Type[Any]) -> None:
        """
        Registers an AI provider implementation class with a unique name.

        Args:
            name (str): Unique name of the provider (e.g. 'openai').
            provider_cls (Type[Any]): The class/implementation of the provider.

        Raises:
            ProviderAlreadyRegisteredError: If a provider with the same name is already registered.
            ProviderValidationError: If name is empty or not a string.
        """
        normalized_name = self._normalize_name(name)

        with self._lock:
            if normalized_name in self._registry:
                raise ProviderAlreadyRegisteredError(
                    f"Provider '{normalized_name}' is already registered."
                )
            self._registry[normalized_name] = provider_cls

    def unregister(self, name: str) -> None:
        """
        Unregisters an AI provider by name.

        Args:
            name (str): Name of the provider to unregister.

        Raises:
            ProviderNotFoundError: If the provider is not registered.
            ProviderValidationError: If name is empty or not a string.
        """
        normalized_name = self._normalize_name(name)

        with self._lock:
            if normalized_name not in self._registry:
                raise ProviderNotFoundError(
                    f"Provider '{normalized_name}' is not registered."
                )
            del self._registry[normalized_name]

    def get(self, name: str) -> Type[Any]:
        """
        Retrieves the provider class registered under the given name.

        Args:
            name (str): Name of the provider.

        Returns:
            Type[Any]: The registered provider class/implementation.

        Raises:
            ProviderNotFoundError: If the provider is not registered.
            ProviderValidationError: If name is empty or not a string.
        """
        normalized_name = self._normalize_name(name)

        with self._lock:
            if normalized_name not in self._registry:
                raise ProviderNotFoundError(
                    f"Provider '{normalized_name}' is not registered."
                )
            return self._registry[normalized_name]

    def exists(self, name: str) -> bool:
        """
        Checks whether a provider is registered.

        Args:
            name (str): Name of the provider.

        Returns:
            bool: True if registered, False otherwise.
        """
        try:
            normalized_name = self._normalize_name(name)
        except ProviderValidationError:
            return False

        with self._lock:
            return normalized_name in self._registry

    def list_providers(self) -> List[str]:
        """
        Returns a sorted list of all registered provider names.

        Returns:
            List[str]: Sorted list of registered provider names.
        """
        with self._lock:
            return sorted(list(self._registry.keys()))

    def _normalize_name(self, name: str) -> str:
        """
        Validates and normalizes the provider name.

        Args:
            name (str): The provider name to validate and normalize.

        Returns:
            str: The normalized (stripped and lowercased) provider name.

        Raises:
            ProviderValidationError: If the name is not a non-empty string.
        """
        if not isinstance(name, str) or not name.strip():
            raise ProviderValidationError("Provider name must be a non-empty string.")
        return name.strip().lower()
