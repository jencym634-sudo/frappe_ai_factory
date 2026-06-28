# -*- coding: utf-8 -*-
"""
WebFormBuilder concrete module.
Converts GeneratedWebForm objects into concrete folder/file assets on disk.
"""

import re
import time
from pathlib import Path
from typing import Any, Dict, List, Union

from ai_app_factory.builders.base_builder import BaseBuilder
from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.builder_models import BuildResult
from ai_app_factory.builders.web_form_builder_exceptions import (
    WebFormBuildError,
    WebFormBuildValidationError,
)
from ai_app_factory.generators.webform_generator_models import GeneratedWebForm


class WebFormBuilder(BaseBuilder):
    """
    Concrete builder responsible for generating Frappe WebForm folders,
    JSON definitions, and init files on disk.
    """

    def __init__(self, output_root: Union[str, Path]) -> None:
        """
        Initializes the WebFormBuilder with an output root path.

        Args:
            output_root (Union[str, Path]): Root directory where the modules are generated.
        """
        self.output_root = Path(output_root)

    def supports(self, target: Any) -> bool:
        """
        Checks if the target is supported by this builder.
        """
        return isinstance(target, GeneratedWebForm)

    def build(self, target: Any, overwrite: bool = True) -> BuildResult:
        """
        Builds a single GeneratedWebForm directory and file assets.

        Args:
            target (GeneratedWebForm): The GeneratedWebForm to build.
            overwrite (bool): Whether to overwrite pre-existing files.

        Returns:
            BuildResult: BuildResult containing success status and metadata.

        Raises:
            WebFormBuildValidationError: If target validation fails.
            WebFormBuildError: If folder creation or file writing fails.
        """
        start_time = time.time()

        try:
            self._validate_target(target)

            # Resolve module
            module = self._resolve_module(target)

            # Convert name & module to Frappe safe names
            module_dir = self._safe_path_name(module)
            webform_dir = self._safe_path_name(target.name)

            # Compute paths using pathlib.Path
            target_dir = self.output_root / module_dir / "web_form" / webform_dir

            # Pipeline execution
            self._create_output_directory(target_dir)

            files_written: List[Path] = []

            json_path = self._write_json_definition(target_dir, target, overwrite)
            files_written.append(json_path)

            supporting_files = self._write_supporting_files(target_dir, target, overwrite)
            files_written.extend(supporting_files)

            metadata = self._build_metadata(target, target_dir, files_written)

        except WebFormBuildValidationError:
            raise
        except BaseBuilderError as exc:
            raise WebFormBuildError(
                f"Failed to build WebForm files for '{target.name}': {exc}"
            ) from exc
        except Exception as exc:
            raise WebFormBuildError(
                f"Unexpected failure while building WebForm '{target.name}': {exc}"
            ) from exc

        execution_time = time.time() - start_time

        return BuildResult(
            success=True,
            successful_builds=[target],
            failed_builds=[],
            errors={},
            execution_time_seconds=execution_time,
            metadata=metadata,
        )

    # ------------------------------------------------------------------
    # Pipeline methods
    # ------------------------------------------------------------------

    def _validate_target(self, target: Any) -> None:
        """
        Validates target properties before execution.
        """
        if not self.supports(target):
            raise WebFormBuildValidationError(
                f"Target must be of type GeneratedWebForm, got {type(target).__name__}."
            )

        self._ensure_not_none(target)
        try:
            self._ensure_non_empty_string(getattr(target, "name", ""), "name")
            self._ensure_non_empty_string(getattr(target, "doctype", ""), "doctype")
            self._ensure_dict(getattr(target, "json_definition", None), "json_definition")
            
            # Ensure module is resolvable
            self._resolve_module(target)
        except BaseBuilderError as exc:
            raise WebFormBuildValidationError(str(exc)) from exc

    def _safe_path_name(self, name: str) -> str:
        """
        Converts the name into a lowercase, underscore-separated name,
        collapsing duplicate underscores and removing invalid chars.
        """
        val = name.strip().lower()
        val = val.replace(" ", "_").replace("-", "_")
        val = re.sub(r'_+', '_', val)
        val = re.sub(r'[^a-z0-9_]', '', val)
        return val

    def _create_output_directory(self, target_dir: Path) -> None:
        """
        Creates output directory using BaseBuilder helper.
        """
        self._create_directory(str(target_dir))

    def _write_json_definition(self, target_dir: Path, target: Any, overwrite: bool) -> Path:
        """
        Writes main json definition to target_dir, preserving success_message.
        """
        webform_dir = self._safe_path_name(target.name)
        json_path = target_dir / f"{webform_dir}.json"
        
        # Preserve success_message inside JSON
        success_message = getattr(target, "success_message", None)
        if success_message:
            target.json_definition["success_message"] = success_message
            
        self._write_json(str(json_path), target.json_definition, overwrite=overwrite)
        return json_path

    def _write_supporting_files(self, target_dir: Path, target: Any, overwrite: bool) -> List[Path]:
        """
        Writes __init__.py files.
        """
        written: List[Path] = []
        init_path = target_dir / "__init__.py"
        self._write_text(str(init_path), "", overwrite=overwrite)
        written.append(init_path)
        return written

    def _build_metadata(self, target: Any, target_dir: Path, files_written: List[Path]) -> Dict[str, Any]:
        """
        Builds and returns standardized metadata structure.
        """
        module = self._resolve_module(target)
        return {
            "artifact_type": "web_form",
            "artifact_name": target.name,
            "module": module,
            "output_directory": str(target_dir.resolve()),
            "files_written": [str(p.resolve()) for p in files_written],
            "relative_paths": [str(p.relative_to(self.output_root)) for p in files_written],
        }

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    def _resolve_module(self, target: Any) -> str:
        """
        Dynamically resolves the module for a web form.
        """
        module = getattr(target, "module", None)
        if not module and isinstance(target.json_definition, dict):
            module = target.json_definition.get("module")
        if not module and isinstance(target.metadata, dict):
            module = target.metadata.get("module")
            
        if not module or not isinstance(module, str) or not module.strip():
            raise WebFormBuildValidationError("Module name could not be resolved.")
        return module.strip()
