# -*- coding: utf-8 -*-
"""
AI Provider Configuration models.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ProviderCapabilities:
    """
    Represents the functional capabilities supported by a specific AI provider.
    """
    supports_chat: bool = True
    supports_streaming: bool = False
    supports_structured_output: bool = False
    supports_function_calling: bool = False
    supports_vision: bool = False
    supports_embeddings: bool = False
    supports_image_generation: bool = False
    supports_audio: bool = False
    supports_reasoning: bool = False


@dataclass
class ProviderConfig:
    """
    Represents the complete connection and execution configuration for an AI provider.
    """
    provider_name: str
    display_name: str = ""
    enabled: bool = True
    api_key: str = ""
    base_url: str = ""
    model: str = ""
    organization: str = ""
    api_version: str = ""
    timeout: float = 60.0
    max_retries: int = 3
    temperature: float = 0.2
    max_tokens: int = 4096
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    headers: Optional[Dict[str, str]] = None
    metadata: Optional[Dict[str, Any]] = None
