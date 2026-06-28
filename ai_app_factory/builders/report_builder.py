# -*- coding: utf-8 -*-
"""
ReportBuilder concrete module.
Converts GeneratedReport objects into concrete folder/file assets on disk.
"""

import re
import time
from pathlib import Path
from typing import Any, Dict, List, Union

from ai_app_factory.builders.base_builder import BaseBuilder
from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.builder_models import BuildResult
from ai_app_factory.builders.report_builder_exceptions import (
    ReportBuildError,
    ReportBuildValidationError,
)
from ai_app_factory.generators.report_generator_models import GeneratedReport


class ReportBuilder(BaseBuilder):
    """
    Concrete builder responsible for generating Frappe Report folders,
    JSON definitions, python controllers, and init files on disk.
    """

    def __init__(self, output_root: Union[str, Path]) -> None:
        """
        Initializes the ReportBuilder with an output root path.

        Args:
            output_root (Union[str, Path]): Root directory where the modules are generated.
        """
        self.output_root = Path(output_root)

    def supports(self, target: Any) -> bool:
        """
        Checks if the target is supported by this builder.
        """
        return isinstance(target, GeneratedReport)

    def build(self, target: Any, overwrite: bool = True) -> BuildResult:
        """
        Builds a single GeneratedReport directory and file assets.

        Args:
            target (GeneratedReport): The GeneratedReport to build.
            overwrite (bool): Whether to overwrite pre-existing files.

        Returns:
            BuildResult: BuildResult containing success status and metadata.

        Raises:
            ReportBuildValidationError: If target validation fails.
            ReportBuildError: If folder creation or file writing fails.
        """
        start_time = time.time()

        try:
            self._validate_target(target)

            # Resolve module
            module = self._resolve_module(target)

            # Convert name & module to Frappe safe names
            module_dir = self._safe_path_name(module)
            report_dir = self._safe_path_name(target.name)

            # Compute paths using pathlib.Path
            target_dir = self.output_root / module_dir / "report" / report_dir

            # Pipeline execution
            self._create_output_directory(target_dir)

            files_written: List[Path] = []

            json_path = self._write_json_definition(target_dir, target, overwrite)
            files_written.append(json_path)

            supporting_files = self._write_supporting_files(target_dir, target, overwrite)
            files_written.extend(supporting_files)

            metadata = self._build_metadata(target, target_dir, files_written)

        except ReportBuildValidationError:
            raise
        except BaseBuilderError as exc:
            raise ReportBuildError(
                f"Failed to build Report files for '{target.name}': {exc}"
            ) from exc
        except Exception as exc:
            raise ReportBuildError(
                f"Unexpected failure while building Report '{target.name}': {exc}"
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
            raise ReportBuildValidationError(
                f"Target must be of type GeneratedReport, got {type(target).__name__}."
            )

        self._ensure_not_none(target)
        try:
            self._ensure_non_empty_string(getattr(target, "name", ""), "name")
            self._ensure_non_empty_string(getattr(target, "report_type", ""), "report_type")
            self._ensure_dict(getattr(target, "json_definition", None), "json_definition")
            
            # Ensure module is resolvable
            self._resolve_module(target)
        except BaseBuilderError as exc:
            raise ReportBuildValidationError(str(exc)) from exc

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
        Writes main json definition to target_dir.
        """
        report_dir = self._safe_path_name(target.name)
        json_path = target_dir / f"{report_dir}.json"
        self._write_json(str(json_path), target.json_definition, overwrite=overwrite)
        return json_path

    def _write_supporting_files(self, target_dir: Path, target: Any, overwrite: bool) -> List[Path]:
        """
        Writes report python file and __init__.py files.
        """
        written: List[Path] = []
        report_dir = self._safe_path_name(target.name)

        # Check if python controller is required or present
        controller_code = target.metadata.get("controller_code") or ""
        # If it's a Script Report and no controller code was provided, use query as code or a default template
        if not controller_code and target.report_type == "Script Report":
            query_code = getattr(target, "query", "")
            if query_code and ("def execute" in query_code or "import" in query_code):
                controller_code = query_code

        if controller_code or target.report_type == "Script Report":
            if not controller_code:
                controller_code = (
                    "# -*- coding: utf-8 -*-\n"
                    "import frappe\n\n"
                    "def execute(filters=None):\n"
                    "    columns, data = [], []\n"
                    "    return columns, data\n"
                )
            controller_path = target_dir / f"{report_dir}.py"
            self._write_text(str(controller_path), controller_code, overwrite=overwrite)
            written.append(controller_path)

        # __init__.py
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
            "artifact_type": "report",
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
        Dynamically resolves the module for a report.
        """
        module = getattr(target, "module", None)
        if not module and isinstance(target.json_definition, dict):
            module = target.json_definition.get("module")
        if not module and isinstance(target.metadata, dict):
            module = target.metadata.get("module")
            
        if not module or not isinstance(module, str) or not module.strip():
            raise ReportBuildValidationError("Module name could not be resolved.")
        return module.strip()
