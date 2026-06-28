# -*- coding: utf-8 -*-
"""
Result model for the DashboardGenerator.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class GeneratedDashboard:
    """
    Encapsulates the complete output of a single Dashboard generation run.
    """
    name: str
    title: str
    json_definition: Dict[str, Any]
    charts: List[Dict[str, Any]] = field(default_factory=list)
    cards: List[Dict[str, Any]] = field(default_factory=list)
    number_cards: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
