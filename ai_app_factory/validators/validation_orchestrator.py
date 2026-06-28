# -*- coding: utf-8 -*-
"""
ValidationOrchestrator module.
Coordinates validator discovery and execution.
"""

import time
from datetime import datetime, timezone
from typing import Any, Dict, List

from ai_app_factory.validators.validation_models import ValidationResult
from ai_app_factory.validators.validation_orchestrator_exceptions import (
    ValidationExecutionError,
)
from ai_app_factory.validators.validator_registry import ValidatorRegistry


class ValidationOrchestrator:
    """
    Orchestrates the validation of generated artifacts by discovering and delegating
    to appropriate validators registered in the ValidatorRegistry.
    """

    def __init__(self, registry: ValidatorRegistry) -> None:
        self._registry = registry

    def validate(self, artifacts: List[Any]) -> ValidationResult:
        """
        Validates a list of artifacts, aggregating any errors.

        Args:
            artifacts (List[Any]): The list of generated artifacts to validate.

        Returns:
            ValidationResult: The consolidated validation result.
        """
        start_time = time.time()
        timestamp = datetime.now(timezone.utc).isoformat()
        errors: Dict[str, List[str]] = {}
        warnings: List[str] = []

        validated_objects = 0
        failed_objects = 0

        for artifact in artifacts:
            # Determine the key for recording errors
            if isinstance(artifact, dict):
                artifact_key = artifact.get("name") or artifact.get("fixture_type")
            else:
                artifact_key = getattr(artifact, "name", None)
                if not artifact_key or not isinstance(artifact_key, str):
                    artifact_key = getattr(artifact, "fixture_type", None)

            if not artifact_key or not isinstance(artifact_key, str):
                artifact_key = type(artifact).__name__

            try:
                validator = self._find_validator(artifact)
                if not validator:
                    self._record_error(
                        errors,
                        "unsupported_artifacts",
                        f"No validator supports artifact of type {type(artifact).__name__}.",
                    )
                    failed_objects += 1
                    continue

                validated_objects += 1
                artifact_errors = self._validate_artifact(validator, artifact)
                if artifact_errors:
                    for err in artifact_errors:
                        self._record_error(errors, artifact_key, err)
                    failed_objects += 1
            except ValidationExecutionError as exc:
                self._record_error(errors, artifact_key, str(exc))
                failed_objects += 1
            except Exception as exc:
                self._record_error(
                    errors,
                    artifact_key,
                    f"Unexpected error during validation: {exc}",
                )
                failed_objects += 1

        execution_time = time.time() - start_time

        return self._build_result(
            success=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            validated_objects=validated_objects,
            failed_objects=failed_objects,
            execution_time_seconds=execution_time,
            timestamp=timestamp,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _find_validator(self, artifact: Any) -> Any:
        """
        Discovers the validator from the registry that supports the given artifact.
        """
        matched = []
        for name in self._registry.supported_validators():
            try:
                validator = self._registry.create(name)
            except Exception as exc:
                raise ValidationExecutionError(
                    f"Failed to create validator '{name}' from registry."
                ) from exc

            if validator.supports(artifact):
                matched.append(validator)

        if not matched:
            return None

        if len(matched) > 1:
            matched_names = [v.name() for v in matched]
            raise ValidationExecutionError(
                f"Multiple validators claim support for artifact of type "
                f"{type(artifact).__name__}: {matched_names}."
            )

        return matched[0]

    def _validate_artifact(self, validator: Any, artifact: Any) -> List[str]:
        """
        Delegates validation of the artifact to the validator.
        """
        try:
            return validator.validate(artifact)
        except Exception as exc:
            raise ValidationExecutionError(
                f"Exception occurred during validation by '{validator.name()}': {exc}"
            ) from exc

    def _record_error(
        self, errors: Dict[str, List[str]], key: str, error: str
    ) -> None:
        """
        Helper to append validation error messages under a specific key.
        """
        if key not in errors:
            errors[key] = []
        errors[key].append(error)

    def _build_result(
        self,
        success: bool,
        errors: Dict[str, List[str]],
        warnings: List[str],
        validated_objects: int,
        failed_objects: int,
        execution_time_seconds: float,
        timestamp: str,
    ) -> ValidationResult:
        """
        Constructs the final ValidationResult with strong metadata.
        """
        supported_types = self._registry.supported_validators()
        metadata = {
            "validator_count": len(supported_types),
            "supported_artifact_types": supported_types,
            "timestamp": timestamp,
        }
        return ValidationResult(
            success=success,
            errors=errors,
            warnings=warnings,
            validated_objects=validated_objects,
            failed_objects=failed_objects,
            execution_time_seconds=execution_time_seconds,
            metadata=metadata,
        )
