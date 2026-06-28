# -*- coding: utf-8 -*-
"""
FixtureBuilder concrete module.
Converts GeneratedFixture objects into concrete folder/file assets on disk.
"""

import re
import time
from pathlib import Path
from typing import Any, Dict, List, Union

from ai_app_factory.builders.base_builder import BaseBuilder
from ai_app_factory.builders.base_builder_exceptions import BaseBuilderError
from ai_app_factory.builders.builder_models import BuildResult
from ai_app_factory.builders.fixture_builder_exceptions import (
    FixtureBuildError,
    FixtureBuildValidationError,
)
from ai_app_factory.generators.fixture_generator_models import GeneratedFixture


class FixtureBuilder(BaseBuilder):
    """
    Concrete builder responsible for generating Frappe Fixture JSON files on disk.
    """

    def __init__(self, output_root: Union[str, Path]) -> None:
        """
        Initializes the FixtureBuilder with an output root path.

        Args:
            output_root (Union[str, Path]): Root directory where the app is located.
        """
        self.output_root = Path(output_root)

    def supports(self, target: Any) -> bool:
        """
        Checks if the target is supported by this builder.
        """
        return isinstance(target, GeneratedFixture)

    def build(self, target: Any, overwrite: bool = True) -> BuildResult:
        """
        Builds a single GeneratedFixture directory and file assets.

        Args:
            target (GeneratedFixture): The GeneratedFixture to build.
            overwrite (bool): Whether to overwrite pre-existing files.

        Returns:
            BuildResult: BuildResult containing success status and metadata.

        Raises:
            FixtureBuildValidationError: If target validation fails.
            FixtureBuildError: If folder creation or file writing fails.
        """
        start_time = time.time()

        try:
            self._validate_target(target)

            # Compute paths using pathlib.Path (always written to app_root/fixtures/)
            target_dir = self.output_root / "fixtures"

            # Pipeline execution
            self._create_output_directory(target_dir)

            files_written: List[Path] = []

            json_path = self._write_json_definition(target_dir, target, overwrite)
            files_written.append(json_path)

            supporting_files = self._write_supporting_files(target_dir, target, overwrite)
            files_written.extend(supporting_files)

            metadata = self._build_metadata(target, target_dir, files_written)

        except FixtureBuildValidationError:
            raise
        except BaseBuilderError as exc:
            raise FixtureBuildError(
                f"Failed to build Fixture files for '{target.name}': {exc}"
            ) from exc
        except Exception as exc:
            raise FixtureBuildError(
                f"Unexpected failure while building Fixture '{target.name}': {exc}"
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
            raise FixtureBuildValidationError(
                f"Target must be of type GeneratedFixture, got {type(target).__name__}."
            )

        self._ensure_not_none(target)
        try:
            self._ensure_non_empty_string(getattr(target, "name", ""), "name")
            self._ensure_non_empty_string(getattr(target, "fixture_type", ""), "fixture_type")
            self._ensure_dict(getattr(target, "json_definition", None), "json_definition")
        except BaseBuilderError as exc:
            raise FixtureBuildValidationError(str(exc)) from exc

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
        fixture_dir = self._safe_path_name(target.name)
        json_path = target_dir / f"{fixture_dir}.json"
        self._write_json(str(json_path), target.json_definition, overwrite=overwrite)
        return json_path

    def _write_supporting_files(self, target_dir: Path, target: Any, overwrite: bool) -> List[Path]:
        """
        No controller or supporting files for fixtures.
        """
        return []

    def _build_metadata(self, target: Any, target_dir: Path, files_written: List[Path]) -> Dict[str, Any]:
        """
        Builds and returns standardized metadata structure.
        """
        return {
            "artifact_type": "fixture",
            "artifact_name": target.name,
            "module": "fixtures",
            "output_directory": str(target_dir.resolve()),
            "files_written": [str(p.resolve()) for p in files_written],
            "relative_paths": [str(p.relative_to(self.output_root)) for p in files_written],
        }
