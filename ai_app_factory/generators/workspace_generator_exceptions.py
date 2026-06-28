# -*- coding: utf-8 -*-
"""
Exception hierarchy for the WorkspaceGenerator.
"""


class WorkspaceGeneratorError(Exception):
    """Base exception for all WorkspaceGenerator errors."""
    pass


class WorkspaceValidationError(WorkspaceGeneratorError):
    """Raised when a generated Workspace definition fails structural validation."""
    pass


class WorkspaceGenerationError(WorkspaceGeneratorError):
    """Raised when generation fails (template rendering, AI execution, or JSON parsing)."""
    pass
