# -*- coding: utf-8 -*-
"""
OpenRouterClient module.
Concrete AIProviderBase implementation for the OpenRouter API.
"""

import json
from typing import Any, Dict, List, Optional
from urllib import error as urllib_error, request as urllib_request

from ai_app_factory.ai.openrouter_exceptions import (
    OpenRouterAuthenticationError,
    OpenRouterRequestError,
    OpenRouterResponseError,
)
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai.provider_config import ProviderConfig


_DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"

# Cost per 1K tokens (USD) — used for estimation when the API does not return usage.
_COST_PER_1K_TOKENS = 0.002


class OpenRouterClient(AIProviderBase):
    """
    Concrete AI provider implementation for OpenRouter.

    Communicates with the OpenRouter REST API to provide text and structured
    JSON generation. All configuration is injected through ProviderConfig;
    no credentials or endpoints are hardcoded.
    """

    provider_name: str = "openrouter"

    def __init__(self, config: ProviderConfig) -> None:
        """
        Initializes the OpenRouterClient with the supplied configuration.

        Args:
            config (ProviderConfig): Full provider configuration including API key and model.
        """
        self._config = config
        self._initialized: bool = False

    # ------------------------------------------------------------------
    # AIProviderBase — required public methods
    # ------------------------------------------------------------------

    def initialize(self) -> None:
        """
        Validates the configuration and marks the client as initialized.

        Raises:
            OpenRouterAuthenticationError: If the API key is missing.
        """
        if not self._config.api_key or not self._config.api_key.strip():
            raise OpenRouterAuthenticationError(
                "OpenRouter API key is missing. Set api_key in ProviderConfig."
            )
        self._initialized = True

    def validate_configuration(self) -> bool:
        """
        Returns True if all required configuration values are present and non-empty.

        Returns:
            bool: True if valid, False otherwise.
        """
        required = [self._config.api_key, self._config.model]
        return all(isinstance(v, str) and v.strip() for v in required)

    def generate(self, prompt: str, **kwargs: Any) -> str:
        """
        Generates a plain-text completion for the given prompt.

        Args:
            prompt (str): The instruction or query.
            **kwargs: Optional overrides (system_prompt, temperature, max_tokens, top_p).

        Returns:
            str: The generated text content.

        Raises:
            OpenRouterAuthenticationError: On 401/403 HTTP responses.
            OpenRouterRequestError: On network or HTTP errors.
            OpenRouterResponseError: On malformed API responses.
        """
        payload = self._build_payload(prompt, schema=None, **kwargs)
        raw = self._send_request(payload)
        return self._parse_response(raw)

    def generate_structured(
        self, prompt: str, schema: Dict[str, Any], **kwargs: Any
    ) -> Dict[str, Any]:
        """
        Generates a structured JSON response conforming to the supplied schema.

        Args:
            prompt (str): The instruction or query.
            schema (Dict[str, Any]): JSON schema the response must conform to.
            **kwargs: Optional overrides.

        Returns:
            Dict[str, Any]: Parsed JSON response matching the schema.

        Raises:
            OpenRouterAuthenticationError: On authentication failures.
            OpenRouterRequestError: On network errors.
            OpenRouterResponseError: On malformed or non-JSON responses.
        """
        payload = self._build_payload(prompt, schema=schema, **kwargs)
        raw = self._send_request(payload)
        return self._parse_structured_response(raw)

    def estimate_cost(self, prompt: str, **kwargs: Any) -> float:
        """
        Estimates the cost of executing the prompt using a token-based heuristic.

        Args:
            prompt (str): The prompt text to evaluate.
            **kwargs: Ignored.

        Returns:
            float: Estimated cost in USD.
        """
        # ~4 characters per token heuristic
        estimated_tokens = max(1, len(prompt) // 4)
        return round(estimated_tokens / 1000.0 * _COST_PER_1K_TOKENS, 6)

    def health_check(self) -> bool:
        """
        Sends a minimal request to verify the OpenRouter API is reachable.

        Returns:
            bool: True if the API responds successfully, False otherwise.
        """
        try:
            payload = self._build_payload(
                prompt="ping",
                schema=None,
                max_tokens=1,
            )
            self._send_request(payload)
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_headers(self) -> Dict[str, str]:
        """
        Constructs the HTTP request headers from ProviderConfig.

        Returns:
            Dict[str, str]: Headers dictionary for the API request.
        """
        headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._config.api_key}",
            "HTTP-Referer": "https://github.com/ai-app-factory",
            "X-Title": "AI App Factory",
        }
        if self._config.headers:
            headers.update(self._config.headers)
        return headers

    def _build_payload(
        self,
        prompt: str,
        schema: Optional[Dict[str, Any]],
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        Constructs the JSON request payload for the OpenRouter chat completions endpoint.

        Args:
            prompt (str): The user-facing prompt.
            schema (Optional[Dict[str, Any]]): JSON schema for structured output, or None.
            **kwargs: Optional overrides for system_prompt, temperature, max_tokens, top_p.

        Returns:
            Dict[str, Any]: The complete payload dictionary.
        """
        system_prompt: str = kwargs.get("system_prompt", "")
        temperature: float = float(kwargs.get("temperature", self._config.temperature))
        max_tokens: int = int(kwargs.get("max_tokens", self._config.max_tokens))
        top_p: float = float(kwargs.get("top_p", self._config.top_p))

        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: Dict[str, Any] = {
            "model": self._config.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": top_p,
        }

        if schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "structured_response",
                    "strict": True,
                    "schema": schema,
                },
            }

        return payload

    def _send_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sends an HTTP POST request to the OpenRouter chat completions endpoint.

        Args:
            payload (Dict[str, Any]): The JSON request body.

        Returns:
            Dict[str, Any]: The parsed JSON API response.

        Raises:
            OpenRouterAuthenticationError: On HTTP 401 or 403.
            OpenRouterRequestError: On HTTP errors, timeouts, or network failures.
            OpenRouterResponseError: On non-JSON or empty responses.
        """
        base_url = (self._config.base_url or _DEFAULT_BASE_URL).rstrip("/")
        url = f"{base_url}/chat/completions"
        headers = self._build_headers()
        body = json.dumps(payload).encode("utf-8")

        req = urllib_request.Request(
            url=url,
            data=body,
            headers=headers,
            method="POST",
        )

        try:
            with urllib_request.urlopen(req, timeout=self._config.timeout) as resp:
                raw_body = resp.read().decode("utf-8")
        except urllib_error.HTTPError as exc:
            if exc.code in (401, 403):
                raise OpenRouterAuthenticationError(
                    f"Authentication failed (HTTP {exc.code}): {exc.reason}"
                ) from exc
            raise OpenRouterRequestError(
                f"HTTP error {exc.code}: {exc.reason}"
            ) from exc
        except urllib_error.URLError as exc:
            raise OpenRouterRequestError(
                f"Network or timeout error: {exc.reason}"
            ) from exc
        except Exception as exc:
            raise OpenRouterRequestError(
                f"Unexpected error during request: {exc}"
            ) from exc

        try:
            return json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise OpenRouterResponseError(
                f"Response is not valid JSON: {exc}"
            ) from exc

    def _parse_response(self, raw: Dict[str, Any]) -> str:
        """
        Extracts the text content from an OpenRouter chat completions response.

        Args:
            raw (Dict[str, Any]): The full API response dictionary.

        Returns:
            str: The generated text from the first choice.

        Raises:
            OpenRouterResponseError: If the expected fields are absent.
        """
        try:
            return raw["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise OpenRouterResponseError(
                f"Unexpected response structure: {exc}. Raw: {raw}"
            ) from exc

    def _parse_structured_response(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extracts and parses a structured JSON content block from the API response.

        Args:
            raw (Dict[str, Any]): The full API response dictionary.

        Returns:
            Dict[str, Any]: Parsed structured data.

        Raises:
            OpenRouterResponseError: If content is absent or not valid JSON.
        """
        content = self._parse_response(raw)
        try:
            result = json.loads(content)
            if not isinstance(result, dict):
                raise OpenRouterResponseError(
                    f"Structured response content is not a JSON object: {type(result)}"
                )
            return result
        except json.JSONDecodeError as exc:
            raise OpenRouterResponseError(
                f"Structured response content is not valid JSON: {exc}"
            ) from exc
