# -*- coding: utf-8 -*-
"""
JSON Schema for RequirementAnalysis response structure.
"""

REQUIREMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "application_name": {"type": "string"},
        "application_title": {"type": "string"},
        "description": {"type": "string"},
        "modules": {
            "type": "array",
            "items": {"type": "string"}
        },
        "doctypes": {
            "type": "array",
            "items": {"type": "object"}
        },
        "reports": {
            "type": "array",
            "items": {"type": "object"}
        },
        "dashboards": {
            "type": "array",
            "items": {"type": "object"}
        },
        "workspaces": {
            "type": "array",
            "items": {"type": "object"}
        },
        "roles": {
            "type": "array",
            "items": {"type": "object"}
        },
        "workflows": {
            "type": "array",
            "items": {"type": "object"}
        },
        "integrations": {
            "type": "array",
            "items": {"type": "object"}
        },
        "assumptions": {
            "type": "array",
            "items": {"type": "string"}
        },
        "warnings": {
            "type": "array",
            "items": {"type": "string"}
        },
        "print_formats": {
            "type": "array",
            "items": {"type": "object"}
        },
        "webforms": {
            "type": "array",
            "items": {"type": "object"}
        },
        "fixtures": {
            "type": "array",
            "items": {"type": "object"}
        },
        "confidence_score": {"type": "number"}
    },
    "required": [
        "application_name",
        "application_title",
        "description",
        "modules",
        "doctypes",
        "reports",
        "dashboards",
        "workspaces",
        "roles",
        "workflows",
        "integrations",
        "assumptions",
        "warnings",
        "print_formats",
        "webforms",
        "fixtures",
        "confidence_score"
    ]
}
