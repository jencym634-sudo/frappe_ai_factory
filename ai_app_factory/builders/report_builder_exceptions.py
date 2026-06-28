# -*- coding: utf-8 -*-
"""
Custom exceptions for ReportBuilder.
"""

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError


class ReportBuilderError(BaseBuilderError):
    """Base exception for ReportBuilder errors."""
    pass


class ReportBuildError(ReportBuilderError):
    """Raised when writing the Report directory or files fails."""
    pass


class ReportBuildValidationError(ReportBuilderError):
    """Raised when validating the GeneratedReport object fails."""
    pass
