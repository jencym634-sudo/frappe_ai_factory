# -*- coding: utf-8 -*-
"""
Result model for the ReportGenerator.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class GeneratedReport:
    """
    Encapsulates the complete output of a single Report generation run.
    """
    name: str
    report_type: str
    json_definition: Dict[str, Any]
    columns: List[Dict[str, Any]] = field(default_factory=list)
    filters: List[Dict[str, Any]] = field(default_factory=list)
    query: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
