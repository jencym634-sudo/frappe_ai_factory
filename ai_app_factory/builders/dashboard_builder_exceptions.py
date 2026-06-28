# -*- coding: utf-8 -*-
"""
Custom exceptions for DashboardBuilder.
"""

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError


class DashboardBuilderError(BaseBuilderError):
    """Base exception for DashboardBuilder errors."""
    pass


class DashboardBuildError(DashboardBuilderError):
    """Raised when writing the Dashboard directory or files fails."""
    pass


class DashboardBuildValidationError(DashboardBuilderError):
    """Raised when validating the GeneratedDashboard object fails."""
    pass
