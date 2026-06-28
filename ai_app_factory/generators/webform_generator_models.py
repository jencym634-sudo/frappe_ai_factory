# -*- coding: utf-8 -*-
"""
Result model for the WebFormGenerator.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class GeneratedWebForm:
    """
    Encapsulates the complete output of a single Web Form generation run.
    """
    name: str
    doctype: str
    json_definition: Dict[str, Any]
    title: str = ""
    fields: List[Dict[str, Any]] = field(default_factory=list)
    success_message: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
