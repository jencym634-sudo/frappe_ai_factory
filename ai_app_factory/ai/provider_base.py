# -*- coding: utf-8 -*-
"""
AIProviderBase module.
Defines the abstract interface that all AI providers must implement.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class AIProviderBase(ABC):
    """
    Abstract base class for all AI provider integrations in the AI App Factory.

    Ensures that every provider exposes a standard set of methods for
    initialization, configuration validation, text generation, structured output,
    cost estimation, and health status reporting.
    """

    @abstractmethod
    def initialize(self) -> None:
        """
        Initializes the underlying client library, connection, and API credentials.

        Raises:
            Exception: If initialization fails.
        """
        pass

    @abstractmethod
    def validate_configuration(self) -> bool:
        """
        Validates that all required configuration values (e.g. API keys, base URLs,
        model identifiers) are present and structurally correct.

        Returns:
            bool: True if configuration is valid, False otherwise.
        """
        pass

    @abstractmethod
    def generate(self, prompt: str, **kwargs: Any) -> str:
        """
        Generates a standard text completion response for a given prompt.

        Args:
            prompt (str): The natural language instruction or query.
            **kwargs (Any): Provider-specific generation parameters (e.g. temperature, max_tokens).

        Returns:
            str: The generated text content.

        Raises:
            Exception: If generation fails.
        """
        pass

    @abstractmethod
    def generate_structured(self, prompt: str, schema: Dict[str, Any], **kwargs: Any) -> Dict[str, Any]:
        """
        Generates a structured response adhering to the specified JSON schema.

        Args:
            prompt (str): The instruction or query.
            schema (dict): The target JSON schema structure.
            **kwargs (Any): Provider-specific parameters.

        Returns:
            dict: The parsed structured JSON response matching the schema.

        Raises:
            Exception: If generation or schema validation fails.
        """
        pass

    @abstractmethod
    def estimate_cost(self, prompt: str, **kwargs: Any) -> float:
        """
        Estimates the cost of executing the prompt in USD.

        Args:
            prompt (str): The prompt text to evaluate.
            **kwargs (Any): Additional context such as anticipated output tokens or specific model parameters.

        Returns:
            float: Estimated cost in USD (e.g. 0.0015).
        """
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """
        Performs a pre-flight sanity check or status check to verify the provider API
        is reachable and operational.

        Returns:
            bool: True if the provider is healthy, False otherwise.
        """
        pass
