# -*- coding: utf-8 -*-
"""
Frappe Integration API package.
"""

from ai_app_factory.api.frappe_adapter import FrappeAdapter
from ai_app_factory.api.frappe_integration_exceptions import (
    FrappeIntegrationError,
    FrappeConfigurationError,
    FrappeExecutionError,
)
from ai_app_factory.api.integration_models import (
    GenerationRequest,
    GenerationResponse,
)

__all__ = [
    "FrappeAdapter",
    "FrappeIntegrationError",
    "FrappeConfigurationError",
    "FrappeExecutionError",
    "GenerationRequest",
    "GenerationResponse",
]
