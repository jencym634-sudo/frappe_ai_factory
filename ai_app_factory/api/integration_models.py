# -*- coding: utf-8 -*-
"""
Data structures and serialization schemas for the Frappe Integration Layer.
"""

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ai_app_factory.api.frappe_integration_exceptions import FrappeConfigurationError
from ai_app_factory.pipelines.pipeline_models import PipelineResult


@dataclass
class GenerationRequest:
    """
    Validation and container for generation request payloads.
    """
    prompt: Optional[str] = None
    requirements_file: Optional[str] = None
    output_path: Optional[str] = None
    overwrite: bool = False
    dry_run: bool = False

    def validate(self) -> None:
        """
        Validates the request parameters.
        Raises FrappeConfigurationError on invalid input.
        """
        # Exactly one of prompt or requirements_file
        has_prompt = self.prompt is not None
        has_file = self.requirements_file is not None

        if (not has_prompt and not has_file) or (has_prompt and has_file):
            raise FrappeConfigurationError("Exactly one of 'prompt' or 'requirements_file' must be supplied.")

        # Clean/trim prompt
        if self.prompt is not None:
            trimmed = self.prompt.strip()
            if not trimmed:
                raise FrappeConfigurationError("Prompt cannot be empty.")
            self.prompt = trimmed

        # Clean/verify file
        if self.requirements_file is not None:
            if not os.path.exists(self.requirements_file):
                raise FrappeConfigurationError(f"Requirements file not found: {self.requirements_file}")
            try:
                with open(self.requirements_file, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                if not content:
                    raise FrappeConfigurationError(f"Requirements file is empty: {self.requirements_file}")
            except Exception as exc:
                raise FrappeConfigurationError(f"Failed to read requirements file: {exc}") from exc

        # Output path mandatory unless dry_run=True
        if not self.output_path and not self.dry_run:
            raise FrappeConfigurationError("Output path is mandatory unless dry_run is enabled.")


@dataclass
class GenerationResponse:
    """
    Container for generation response payloads.
    """
    success: bool
    execution_time_seconds: float
    output_directory: Optional[str] = None
    artifacts_count: int = 0
    validation_passed: bool = False
    build_executed: bool = False
    errors: Dict[str, List[str]] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_pipeline_result(cls, result: PipelineResult, output_directory: Optional[str]) -> "GenerationResponse":
        """
        Creates a GenerationResponse from a PipelineResult.
        """
        meta = result.metadata or {}
        counts = meta.get("artifact_counts", {})
        return cls(
            success=result.success,
            execution_time_seconds=result.execution_time_seconds,
            output_directory=output_directory,
            artifacts_count=counts.get("generated", 0),
            validation_passed=meta.get("validation_passed", False),
            build_executed=meta.get("build_executed", False),
            errors=result.errors or {},
            warnings=result.warnings or [],
            metadata=meta,
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes request/response fields to a primitive JSON dictionary.
        Casts all fields (like Path objects, datetimes, etc.) to primitive strings/types.
        """
        raw_dict = {
            "success": self.success,
            "execution_time_seconds": self.execution_time_seconds,
            "output_directory": self.output_directory,
            "artifacts_count": self.artifacts_count,
            "validation_passed": self.validation_passed,
            "build_executed": self.build_executed,
            "errors": self.errors,
            "warnings": self.warnings,
            "metadata": self.metadata,
        }

        # Use json dumps/loads to coerce all complex objects (like Path, datetimes) to primitive types
        try:
            return json.loads(json.dumps(raw_dict, default=str))
        except Exception:
            return raw_dict
