# -*- coding: utf-8 -*-
"""
Stateless adapter exposing AIAppFactory to Frappe.
"""

from typing import Any, Dict, List, Optional

from ai_app_factory.ai.ai_models import AIRequest
from ai_app_factory.api.frappe_integration_exceptions import (
    FrappeConfigurationError,
    FrappeExecutionError,
)
from ai_app_factory.api.integration_models import GenerationResponse
from ai_app_factory.bootstrap.bootstrap import Bootstrap
from ai_app_factory.bootstrap.bootstrap_exceptions import (
    BootstrapConfigurationError,
    BootstrapInitializationError,
)


class FrappeAdapter:
    """
    Stateless adapter translating inputs, outputs, and exceptions between
    Frappe context and the core AI App Factory framework.
    """

    def generate_from_prompt(
        self,
        prompt: str,
        output_path: str,
        overwrite: bool = False,
        dry_run: bool = False,
        on_progress: Optional[Any] = None,
    ) -> GenerationResponse:
        """
        Generates an application from a raw text prompt.
        """
        try:
            factory = self._get_factory(output_path, overwrite)
            request = AIRequest(prompt=prompt)
            result = factory.generate_application(
                request=request,
                overwrite=overwrite,
                dry_run=dry_run,
                on_progress=on_progress,
            )
            return GenerationResponse.from_pipeline_result(result, output_path)
        except (BootstrapConfigurationError, FrappeConfigurationError) as exc:
            raise FrappeConfigurationError(str(exc)) from exc
        except Exception as exc:
            raise FrappeExecutionError(f"Application generation failed: {exc}") from exc

    def generate_from_file(
        self,
        requirements_file: str,
        output_path: str,
        overwrite: bool = False,
        dry_run: bool = False,
        on_progress: Optional[Any] = None,
    ) -> GenerationResponse:
        """
        Generates an application from a requirements text file path.
        """
        try:
            # File reading/loading is handled in integration models validate
            # but we read it here to get the prompt
            with open(requirements_file, "r", encoding="utf-8") as f:
                prompt = f.read().strip()
            return self.generate_from_prompt(
                prompt=prompt,
                output_path=output_path,
                overwrite=overwrite,
                dry_run=dry_run,
                on_progress=on_progress,
            )
        except (BootstrapConfigurationError, FrappeConfigurationError) as exc:
            raise FrappeConfigurationError(str(exc)) from exc
        except Exception as exc:
            raise FrappeExecutionError(f"Application generation from file failed: {exc}") from exc

    def health_check(self) -> bool:
        """
        Delegates the framework health check.
        """
        try:
            return self._get_default_factory().health_check()
        except Exception as exc:
            raise FrappeExecutionError(f"Health check failed: {exc}") from exc

    def version(self) -> Dict[str, Any]:
        """
        Delegates the version info query.
        """
        try:
            return self._get_default_factory().version()
        except Exception as exc:
            raise FrappeExecutionError(f"Version query failed: {exc}") from exc

    def supported_artifacts(self) -> List[str]:
        """
        Delegates the supported artifacts list.
        """
        try:
            return self._get_default_factory().supported_artifacts()
        except Exception as exc:
            raise FrappeExecutionError(f"Supported artifacts query failed: {exc}") from exc

    def supported_pipeline(self) -> List[str]:
        """
        Delegates the pipeline stages list.
        """
        try:
            return self._get_default_factory().supported_pipeline()
        except Exception as exc:
            raise FrappeExecutionError(f"Pipeline stages query failed: {exc}") from exc

    # -------------------------------------------------------------------------
    # Private Factory Helpers
    # -------------------------------------------------------------------------

    def _get_factory(self, output_path: str, overwrite: bool) -> Any:
        config = {
            "output_directory": output_path,
            "overwrite": overwrite,
        }
        return Bootstrap(configuration=config).build()

    def _get_default_factory(self) -> Any:
        return Bootstrap().build()
