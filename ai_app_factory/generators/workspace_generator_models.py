# -*- coding: utf-8 -*-
"""
Result model for the WorkspaceGenerator.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class GeneratedWorkspace:
    """
    Encapsulates the complete output of a single Workspace generation run.
    """
    name: str
    label: str
    json_definition: Dict[str, Any]
    charts: List[Dict[str, Any]] = field(default_factory=list)
    shortcuts: List[Dict[str, Any]] = field(default_factory=list)
    links: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
