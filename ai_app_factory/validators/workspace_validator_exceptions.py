# -*- coding: utf-8 -*-
"""
Exceptions for WorkspaceValidator.
"""

from ai_app_factory.validators.base_validator_exceptions import BaseValidatorError


class WorkspaceValidatorError(BaseValidatorError):
    """Base exception for WorkspaceValidator errors."""
    pass


class WorkspaceValidationError(WorkspaceValidatorError):
    """Raised when Workspace structural validation fails."""
    pass
