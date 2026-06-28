# -*- coding: utf-8 -*-
"""
ProviderFactory module.
Centralized, thread-safe factory for creating and registering AI provider instances.
"""

import threading
from typing import Dict, List, Type

from ai_app_factory.ai.openrouter_client import OpenRouterClient
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai.provider_config import ProviderConfig
from ai_app_factory.ai.provider_factory_exceptions import (
    ProviderFactoryError,
    ProviderFactoryValidationError,
    ProviderRegistrationError,
    UnsupportedProviderError,
)


class ProviderFactory:
    """
    Thread-safe factory responsible for creating and managing AI provider instances.

    All concrete providers must be registered here before use. No other module
    is permitted to instantiate provider classes directly.
    """

    def __init__(self) -> None:
        """Initializes the factory with an empty registry and registers default providers."""
        self._lock = threading.Lock()
        self._registry: Dict[str, Type[AIProviderBase]] = {}
        self._register_defaults()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def register(
        self,
        provider_name: str,
        provider_class: Type[AIProviderBase],
    ) -> None:
        """
        Registers a provider class under a normalized name.

        Args:
            provider_name (str): Unique name for the provider (e.g. "openrouter").
            provider_class (Type[AIProviderBase]): The concrete provider class to register.

        Raises:
            ProviderFactoryValidationError: If the name is invalid or class is not a subclass.
            ProviderRegistrationError: If a provider with this name is already registered.
        """
        norm_name = self._validate_provider_name(provider_name)

        if not (isinstance(provider_class, type) and issubclass(provider_class, AIProviderBase)):
            raise ProviderFactoryValidationError(
                f"'{provider_class}' is not a valid AIProviderBase subclass."
            )

        with self._lock:
            if norm_name in self._registry:
                raise ProviderRegistrationError(
                    f"Provider '{provider_name}' is already registered. "
                    "Use unregister() first to replace it."
                )
            self._registry[norm_name] = provider_class

    def unregister(self, provider_name: str) -> None:
        """
        Removes a registered provider from the factory.

        Args:
            provider_name (str): Name of the provider to remove.

        Raises:
            UnsupportedProviderError: If the provider is not registered.
        """
        norm_name = self._normalize_provider_name(provider_name)

        with self._lock:
            if norm_name not in self._registry:
                raise UnsupportedProviderError(
                    f"Provider '{provider_name}' is not registered."
                )
            del self._registry[norm_name]

    def create(self, config: ProviderConfig) -> AIProviderBase:
        """
        Creates and initializes a provider instance from the supplied ProviderConfig.

        Args:
            config (ProviderConfig): Full provider configuration including provider_name.

        Returns:
            AIProviderBase: An initialized, ready-to-use provider instance.

        Raises:
            ProviderFactoryValidationError: If config is invalid.
            UnsupportedProviderError: If the provider_name is not registered.
            ProviderFactoryError: If provider instantiation or initialization fails.
        """
        if not isinstance(config, ProviderConfig):
            raise ProviderFactoryValidationError(
                "config must be a ProviderConfig instance."
            )

        norm_name = self._validate_provider_name(config.provider_name)

        with self._lock:
            provider_class = self._registry.get(norm_name)

        if provider_class is None:
            raise UnsupportedProviderError(
                f"Provider '{config.provider_name}' is not registered. "
                f"Available: {self.supported_providers()}"
            )

        try:
            instance: AIProviderBase = provider_class(config=config)
        except Exception as exc:
            raise ProviderFactoryError(
                f"Failed to instantiate provider '{config.provider_name}': {exc}"
            ) from exc

        try:
            instance.initialize()
        except Exception as exc:
            raise ProviderFactoryError(
                f"Provider '{config.provider_name}' initialization failed: {exc}"
            ) from exc

        return instance

    def exists(self, provider_name: str) -> bool:
        """
        Checks whether a provider is registered in the factory.

        Args:
            provider_name (str): Name of the provider.

        Returns:
            bool: True if registered, False otherwise.
        """
        try:
            norm_name = self._normalize_provider_name(provider_name)
            with self._lock:
                return norm_name in self._registry
        except ProviderFactoryValidationError:
            return False

    def supported_providers(self) -> List[str]:
        """
        Returns a deterministic alphabetically sorted list of registered provider names.

        Returns:
            List[str]: Sorted provider name list.
        """
        with self._lock:
            return sorted(list(self._registry.keys()))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _normalize_provider_name(self, name: str) -> str:
        """
        Strips whitespace and lowercases the provider name.

        Args:
            name (str): Raw provider name.

        Returns:
            str: Normalized name.

        Raises:
            ProviderFactoryValidationError: If the result is empty.
        """
        if not isinstance(name, str):
            raise ProviderFactoryValidationError(
                "Provider name must be a string."
            )
        normalized = name.strip().lower()
        if not normalized:
            raise ProviderFactoryValidationError(
                "Provider name cannot be empty or whitespace-only."
            )
        return normalized

    def _validate_provider_name(self, name: str) -> str:
        """
        Validates and normalizes a provider name.

        Args:
            name (str): Raw provider name.

        Returns:
            str: Normalized, validated provider name.

        Raises:
            ProviderFactoryValidationError: If validation fails.
        """
        return self._normalize_provider_name(name)

    def _register_defaults(self) -> None:
        """Registers the built-in default providers at factory initialization."""
        self._registry["openrouter"] = OpenRouterClient
