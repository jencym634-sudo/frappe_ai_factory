# -*- coding: utf-8 -*-
"""
AI models representing request and response contracts.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class AIRequest:
    """
    Represents a complete, provider-agnostic AI generation request.
    """
    prompt: str
    system_prompt: str = ""
    model: str = ""
    temperature: float = 0.2
    max_tokens: int = 2048
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    stop_sequences: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class AIResponse:
    """
    Represents a unified, provider-agnostic response returned by any AI provider.
    """
    content: str
    structured_content: Optional[Dict[str, Any]] = None
    model: str = ""
    provider: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0
    latency_seconds: float = 0.0
    finish_reason: str = ""
    request_id: str = ""
    raw_response: Optional[Any] = None
