# -*- coding: utf-8 -*-
"""
Exception hierarchy for the OpenRouterClient.
"""


class OpenRouterClientError(Exception):
    """Base exception for all OpenRouterClient errors."""
    pass


class OpenRouterAuthenticationError(OpenRouterClientError):
    """Raised when the API key is missing, invalid, or rejected (HTTP 401/403)."""
    pass


class OpenRouterRequestError(OpenRouterClientError):
    """Raised when the HTTP request fails (network timeout, connection error, HTTP 4xx/5xx)."""
    pass


class OpenRouterResponseError(OpenRouterClientError):
    """Raised when the API response is malformed, empty, or cannot be parsed."""
    pass
