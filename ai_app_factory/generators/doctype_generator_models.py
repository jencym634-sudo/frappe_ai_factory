# -*- coding: utf-8 -*-
"""
Result model for the DocTypeGenerator.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class GeneratedDocType:
    """
    Encapsulates the complete output of a single DocType generation run.
    """
    name: str
    module: str
    json_definition: Dict[str, Any]
    controller_code: str
    permissions: List[Dict[str, Any]] = field(default_factory=list)
    indexes: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
