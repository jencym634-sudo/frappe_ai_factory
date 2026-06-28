# -*- coding: utf-8 -*-
"""
Bootstrap class.
Constructs, configures, and wires the complete AI App Factory dependency graph.
"""

import os
import threading
from pathlib import Path
from typing import Any, Dict, Optional

# AI components
from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai.provider_config import ProviderConfig
from ai_app_factory.ai.provider_factory import ProviderFactory
from ai_app_factory.ai.requirement_analyzer import RequirementAnalyzer
# Facade
from ai_app_factory.ai_app_factory.ai_app_factory import AIAppFactory
from ai_app_factory.bootstrap.bootstrap_exceptions import (
    BootstrapConfigurationError,
    BootstrapInitializationError,
)
# Builders
from ai_app_factory.builders import register_builtin_builders
from ai_app_factory.builders.build_orchestrator import BuildOrchestrator
from ai_app_factory.builders.builder_registry import BuilderRegistry
# Generators
from ai_app_factory.generators.dashboard_generator import DashboardGenerator
from ai_app_factory.generators.doctype_generator import DocTypeGenerator
from ai_app_factory.generators.fixture_generator import FixtureGenerator
from ai_app_factory.generators.generation_orchestrator import GenerationOrchestrator
from ai_app_factory.generators.print_format_generator import PrintFormatGenerator
from ai_app_factory.generators.report_generator import ReportGenerator
from ai_app_factory.generators.webform_generator import WebFormGenerator
from ai_app_factory.generators.workspace_generator import WorkspaceGenerator
# Pipelines
from ai_app_factory.pipelines.application_pipeline import ApplicationPipeline
# Validators
from ai_app_factory.validators import register_builtin_validators
from ai_app_factory.validators.validation_orchestrator import ValidationOrchestrator
from ai_app_factory.validators.validator_registry import ValidatorRegistry

SUPPORTED_KEYS = {
    "provider",
    "model",
    "temperature",
    "max_tokens",
    "output_directory",
    "overwrite",
    "api_key",
    "base_url",
}


class Bootstrap:
    """
    Dependency Injection Container and Bootsrapper.
    Manages component creation, lifecycle, configuration, and caching.
    """

    def __init__(self, configuration: Optional[Dict[str, Any]] = None) -> None:
        """
        Initializes the container, merges configuration and sets up caching.

        Args:
            configuration (Optional[Dict[str, Any]]): Custom config values.

        Raises:
            BootstrapConfigurationError: If validation fails.
        """
        self._lock = threading.RLock()
        self._config = self._validate_and_merge_config(configuration)

        # Cache for singletons (lazy initialization)
        self._prompt_engine: Optional[PromptTemplateEngine] = None
        self._ai_executor: Optional[AIExecutor] = None
        self._builder_registry: Optional[BuilderRegistry] = None
        self._validator_registry: Optional[ValidatorRegistry] = None
        self._provider: Optional[AIProviderBase] = None
        self._pipeline: Optional[ApplicationPipeline] = None
        self._facade: Optional[AIAppFactory] = None

    # -------------------------------------------------------------------------
    # Public APIs
    # -------------------------------------------------------------------------

    def build(self) -> AIAppFactory:
        """
        Builds and returns the fully configured AIAppFactory facade.

        Returns:
            AIAppFactory: Complete wired facade instance.
        """
        with self._lock:
            if self._facade is None:
                pipeline = self.build_pipeline()
                self._facade = AIAppFactory(pipeline=pipeline)
            return self._facade

    def build_pipeline(self) -> ApplicationPipeline:
        """
        Builds and returns the ApplicationPipeline coordinate controller.

        Returns:
            ApplicationPipeline: Fully wired execution pipeline.
        """
        with self._lock:
            if self._pipeline is None:
                try:
                    requirement_analyzer = self._build_requirement_analyzer()
                    generation_orchestrator = self._build_generation_orchestrator()
                    validation_orchestrator = self._build_validation_orchestrator()
                    build_orchestrator = self._build_build_orchestrator()

                    self._pipeline = ApplicationPipeline(
                        requirement_analyzer=requirement_analyzer,
                        generation_orchestrator=generation_orchestrator,
                        validation_orchestrator=validation_orchestrator,
                        build_orchestrator=build_orchestrator,
                    )
                except Exception as exc:
                    if isinstance(exc, (BootstrapConfigurationError, BootstrapInitializationError)):
                        raise
                    wrapped = BootstrapInitializationError(f"Failed to build pipeline: {exc}")
                    wrapped.__cause__ = exc
                    raise wrapped
            return self._pipeline

    def build_builder_registry(self) -> BuilderRegistry:
        """
        Helper method to get BuilderRegistry with built-in builders registered.

        Returns:
            BuilderRegistry: Fully loaded builder registry.
        """
        return self._get_builder_registry()

    def build_validator_registry(self) -> ValidatorRegistry:
        """
        Helper method to get ValidatorRegistry with built-in validators registered.

        Returns:
            ValidatorRegistry: Fully loaded validator registry.
        """
        return self._get_validator_registry()

    # -------------------------------------------------------------------------
    # Internal Lazy Factory Methods (Singletons and Shared Services)
    # -------------------------------------------------------------------------

    def _get_prompt_engine(self) -> PromptTemplateEngine:
        with self._lock:
            if self._prompt_engine is None:
                self._prompt_engine = PromptTemplateEngine()
            return self._prompt_engine

    def _get_builder_registry(self) -> BuilderRegistry:
        with self._lock:
            if self._builder_registry is None:
                self._builder_registry = BuilderRegistry()
                register_builtin_builders(self._builder_registry)
            return self._builder_registry

    def _get_validator_registry(self) -> ValidatorRegistry:
        with self._lock:
            if self._validator_registry is None:
                self._validator_registry = ValidatorRegistry()
                register_builtin_validators(self._validator_registry)
            return self._validator_registry

    def _get_provider(self) -> AIProviderBase:
        with self._lock:
            if self._provider is None:
                try:
                    provider_factory = ProviderFactory()
                    api_key = self._config.get("api_key")
                    if api_key is None:
                        api_key = os.getenv("OPENROUTER_API_KEY")
                    if api_key is None:
                        api_key = "mock_key"

                    base_url = self._config.get("base_url")
                    if base_url is None:
                        base_url = os.getenv("OPENROUTER_BASE_URL") or ""

                    provider_config = ProviderConfig(
                        provider_name=self._config["provider"],
                        api_key=api_key,
                        model=self._config["model"],
                        temperature=self._config["temperature"],
                        max_tokens=self._config["max_tokens"],
                        base_url=base_url,
                    )
                    provider = provider_factory.create(provider_config)
                    provider.initialize()
                    self._provider = provider
                except Exception as exc:
                    wrapped = BootstrapInitializationError(f"AI Provider creation failed: {exc}")
                    wrapped.__cause__ = exc
                    raise wrapped
            return self._provider

    def _get_ai_executor(self) -> AIExecutor:
        with self._lock:
            if self._ai_executor is None:
                provider = self._get_provider()
                self._ai_executor = AIExecutor(provider=provider)
            return self._ai_executor

    # -------------------------------------------------------------------------
    # Internal Graph-wiring Factory Methods
    # -------------------------------------------------------------------------

    def _build_prompt_engine(self) -> PromptTemplateEngine:
        return self._get_prompt_engine()

    def _build_ai_executor(self) -> AIExecutor:
        return self._get_ai_executor()

    def _build_requirement_analyzer(self) -> RequirementAnalyzer:
        provider = self._get_provider()
        return RequirementAnalyzer(provider=provider)

    def _build_generation_orchestrator(self) -> GenerationOrchestrator:
        prompt_engine = self._get_prompt_engine()
        ai_executor = self._get_ai_executor()

        doctype_gen = DocTypeGenerator(prompt_engine, ai_executor)
        workspace_gen = WorkspaceGenerator(prompt_engine, ai_executor)
        report_gen = ReportGenerator(prompt_engine, ai_executor)
        dashboard_gen = DashboardGenerator(prompt_engine, ai_executor)
        print_format_gen = PrintFormatGenerator(prompt_engine, ai_executor)
        webform_gen = WebFormGenerator(prompt_engine, ai_executor)
        fixture_gen = FixtureGenerator(prompt_engine, ai_executor)

        return GenerationOrchestrator(
            doctype_generator=doctype_gen,
            workspace_generator=workspace_gen,
            report_generator=report_gen,
            dashboard_generator=dashboard_gen,
            print_format_generator=print_format_gen,
            webform_generator=webform_gen,
            fixture_generator=fixture_gen,
        )

    def _build_validation_orchestrator(self) -> ValidationOrchestrator:
        registry = self._get_validator_registry()
        return ValidationOrchestrator(registry=registry)

    def _build_build_orchestrator(self) -> BuildOrchestrator:
        registry = self._get_builder_registry()
        out_dir = self._config["output_directory"]
        output_root = Path(out_dir) if out_dir else None
        return BuildOrchestrator(
            builder_registry=registry,
            output_root=output_root,
        )

    def _build_application_pipeline(self) -> ApplicationPipeline:
        return self.build_pipeline()

    # -------------------------------------------------------------------------
    # Helper Validation / Configuration
    # -------------------------------------------------------------------------

    def _validate_and_merge_config(self, custom: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validates configuration types and merges with default configurations.
        """
        defaults = {
            "provider": "openrouter",
            "model": "google/gemini-2.5-flash",
            "temperature": 0.2,
            "max_tokens": 4096,
            "output_directory": os.getenv("AI_APP_FACTORY_OUTPUT_ROOT"),
            "overwrite": True,
            "api_key": None,
            "base_url": None,
        }

        if custom is None:
            return defaults

        if not isinstance(custom, dict):
            raise BootstrapConfigurationError("Configuration must be a dictionary.")

        # Reject unknown keys
        for key in custom.keys():
            if key not in SUPPORTED_KEYS:
                raise BootstrapConfigurationError(
                    f"Unknown configuration key: '{key}'"
                )

        merged = dict(defaults)
        merged.update(custom)

        # Validate types
        self._validate_type(merged, "provider", str)
        self._validate_type(merged, "model", str)
        self._validate_type(merged, "temperature", (float, int))
        self._validate_type(merged, "max_tokens", int)
        self._validate_type(merged, "output_directory", (str, Path, type(None)))
        self._validate_type(merged, "overwrite", bool)
        self._validate_type(merged, "api_key", (str, type(None)))
        self._validate_type(merged, "base_url", (str, type(None)))

        return merged

    def _validate_type(self, config: Dict[str, Any], key: str, expected_type: Any) -> None:
        val = config.get(key)
        if val is not None and not isinstance(val, expected_type):
            raise BootstrapConfigurationError(
                f"Configuration key '{key}' expected {expected_type}, got {type(val)}."
            )
