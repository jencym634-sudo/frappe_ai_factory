# -*- coding: utf-8 -*-
"""
Custom exceptions for ApplicationPipeline.
"""


class PipelineError(Exception):
    """Base exception for all pipeline errors."""
    pass


class PipelineExecutionError(PipelineError):
    """Raised when an unexpected execution error occurs in the pipeline."""
    pass


class PipelineConfigurationError(PipelineError):
    """Raised when the pipeline is configured incorrectly."""
    pass
