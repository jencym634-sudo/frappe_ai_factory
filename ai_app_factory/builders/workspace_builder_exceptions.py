# -*- coding: utf-8 -*-
"""
Custom exceptions for WorkspaceBuilder.
"""

from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError


class WorkspaceBuilderError(BaseBuilderError):
    """Base exception for WorkspaceBuilder errors."""
    pass


class WorkspaceBuildError(WorkspaceBuilderError):
    """Raised when writing the Workspace directory or files fails."""
    pass


class WorkspaceBuildValidationError(WorkspaceBuilderError):
    """Raised when validating the GeneratedWorkspace object fails."""
    pass
