# -*- coding: utf-8 -*-
"""
Result model for the PrintFormatGenerator.
"""

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class GeneratedPrintFormat:
    """
    Encapsulates the complete output of a single Print Format generation run.
    """
    name: str
    doctype: str
    json_definition: Dict[str, Any]
    html: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
