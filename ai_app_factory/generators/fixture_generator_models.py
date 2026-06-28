# -*- coding: utf-8 -*-
"""
Result model for the FixtureGenerator.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class GeneratedFixture:
    """
    Encapsulates the complete output of a single Fixture generation run.
    """
    fixture_type: str
    name: str
    json_definition: Dict[str, Any]
    records: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
