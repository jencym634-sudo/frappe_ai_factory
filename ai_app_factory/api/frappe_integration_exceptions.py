# -*- coding: utf-8 -*-
"""
Exception hierarchy for the Frappe Integration Layer.
"""


class FrappeIntegrationError(Exception):
    """Base exception for all Frappe Integration Layer errors."""
    pass


class FrappeConfigurationError(FrappeIntegrationError):
    """Raised when integration or configuration inputs are invalid."""
    pass


class FrappeExecutionError(FrappeIntegrationError):
    """Raised when application generation or facade execution fails."""
    pass
