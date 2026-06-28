# -*- coding: utf-8 -*-
"""
Exception hierarchy for the RequirementAnalyzer.
"""


class RequirementAnalyzerError(Exception):
    """Base exception for all RequirementAnalyzer failures."""
    pass


class RequirementAnalysisError(RequirementAnalyzerError):
    """Raised for validation or configuration issues in RequirementAnalyzer."""
    pass


class RequirementParsingError(RequirementAnalyzerError):
    """Raised when the AI provider's response fails strict parsing."""
    pass
