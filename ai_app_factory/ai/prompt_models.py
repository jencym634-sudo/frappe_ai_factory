# -*- coding: utf-8 -*-
"""
Models for the PromptTemplateEngine.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class PromptTemplate:
    """
    Represents a reusable, versioned, category-based prompt template definition.
    """
    name: str
    description: str
    category: str
    version: str
    system_prompt: str
    user_prompt: str
    required_variables: List[str]
    metadata: Optional[Dict[str, Any]] = None
