# -*- coding: utf-8 -*-
"""
BaseBuilder abstract module.
Defines the builder contract, build_many orchestration, and filesystem helpers.
"""

import json
import os
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List

from ai_app_factory.builders.base_builder_exceptions import BuildExecutionError
from ai_app_factory.builders.builder_models import BuildResult


class BaseBuilder(ABC):
    """
    Abstract base class for all builders in the AI App Factory.
    Provides standard file-writing and type-checking helper utilities.
    """

    def name(self) -> str:
        """
        Returns the builder name. By default returns class name.
        """
        return self.__class__.__name__

    @abstractmethod
    def supports(self, target: Any) -> bool:
        """
        Checks if the builder supports building the given target.
        """
        pass

    @abstractmethod
    def build(self, target: Any) -> Any:
        """
        Builds a single target.
        """
        pass

    def build_many(self, targets: List[Any]) -> BuildResult:
        """
        Orchestrates building a list of targets, aggregating successes and failures.

        Args:
            targets (List[Any]): List of targets to build.

        Returns:
            BuildResult: Unified summary of the build pass.
        """
        start_time = time.time()
        successful_builds: List[Any] = []
        failed_builds: List[Any] = []
        errors: Dict[str, str] = {}

        for target in targets:
            # Determine identifier/name for target
            target_key = getattr(target, "name", None)
            if not target_key or not isinstance(target_key, str):
                target_key = getattr(target, "fixture_type", None)
                if not target_key or not isinstance(target_key, str):
                    if isinstance(target, dict):
                        target_key = target.get("name") or target.get("fixture_type")
                    
            if not target_key or not isinstance(target_key, str):
                target_key = type(target).__name__

            # Check support
            if not self.supports(target):
                failed_builds.append(target)
                errors[target_key] = f"Builder '{self.name()}' does not support target of type {type(target).__name__}."
                continue

            try:
                result = self.build(target)
                successful_builds.append(result)
            except Exception as exc:
                failed_builds.append(target)
                errors[target_key] = str(exc)

        execution_time = time.time() - start_time
        success = len(errors) == 0

        return BuildResult(
            success=success,
            successful_builds=successful_builds,
            failed_builds=failed_builds,
            errors=errors,
            execution_time_seconds=execution_time,
            metadata={
                "builder_name": self.name(),
                "total_targets": len(targets)
            }
        )

    # ------------------------------------------------------------------
    # Protected structural and file validation helpers
    # ------------------------------------------------------------------

    def _ensure_not_none(self, target: Any) -> None:
        """Raises BuildExecutionError if the target is None."""
        if target is None:
            raise BuildExecutionError("Target must not be None.")

    def _ensure_dict(self, value: Any, field_name: str) -> None:
        """Raises BuildExecutionError if value is not a dictionary."""
        if not isinstance(value, dict):
            raise BuildExecutionError(
                f"Field '{field_name}' must be a dictionary, got {type(value).__name__}."
            )

    def _ensure_list(self, value: Any, field_name: str) -> None:
        """Raises BuildExecutionError if value is not a list."""
        if not isinstance(value, list):
            raise BuildExecutionError(
                f"Field '{field_name}' must be a list, got {type(value).__name__}."
            )

    def _ensure_string(self, value: Any, field_name: str) -> None:
        """Raises BuildExecutionError if value is not a string."""
        if not isinstance(value, str):
            raise BuildExecutionError(
                f"Field '{field_name}' must be a string, got {type(value).__name__}."
            )

    def _ensure_non_empty_string(self, value: Any, field_name: str) -> None:
        """Raises BuildExecutionError if value is not a non-empty string."""
        self._ensure_string(value, field_name)
        if not value.strip():
            raise BuildExecutionError(
                f"Field '{field_name}' must be a non-empty string."
            )

    def _ensure_directory(self, path: str) -> None:
        """Raises BuildExecutionError if path does not exist or is not a directory."""
        if not path:
            raise BuildExecutionError("Directory path must not be empty.")
        if not os.path.exists(path):
            raise BuildExecutionError(f"Directory '{path}' does not exist.")
        if not os.path.isdir(path):
            raise BuildExecutionError(f"Path '{path}' is not a directory.")

    def _ensure_file_path(self, path: str) -> None:
        """Raises BuildExecutionError if the parent directory of path is not a directory."""
        if not path:
            raise BuildExecutionError("File path must not be empty.")
        parent = os.path.dirname(os.path.abspath(path))
        if not os.path.exists(parent):
            raise BuildExecutionError(f"Parent directory '{parent}' for file '{path}' does not exist.")
        if not os.path.isdir(parent):
            raise BuildExecutionError(f"Parent path '{parent}' for file '{path}' is not a directory.")

    def _write_json(self, path: str, data: Any, overwrite: bool = True) -> None:
        """
        Writes data as JSON to path with UTF-8 encoding.
        If overwrite is False and file exists, writing is skipped.
        """
        self._ensure_file_path(path)
        if os.path.exists(path) and not overwrite:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as exc:
            raise BuildExecutionError(f"Failed to write JSON to '{path}': {exc}") from exc

    def _write_text(self, path: str, content: str, overwrite: bool = True) -> None:
        """
        Writes string content to path with UTF-8 encoding.
        If overwrite is False and file exists, writing is skipped.
        """
        self._ensure_file_path(path)
        if os.path.exists(path) and not overwrite:
            return

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception as exc:
            raise BuildExecutionError(f"Failed to write text to '{path}': {exc}") from exc

    def _create_directory(self, path: str) -> None:
        """
        Safely creates a directory and any parent directories if they don't exist.
        """
        if not path:
            raise BuildExecutionError("Directory path must not be empty.")
        try:
            os.makedirs(path, exist_ok=True)
        except Exception as exc:
            raise BuildExecutionError(f"Failed to create directory '{path}': {exc}") from exc
