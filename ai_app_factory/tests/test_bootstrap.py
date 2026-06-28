# -*- coding: utf-8 -*-
"""
Unit tests for Bootstrap and Dependency Injection container.
"""

import unittest
from unittest.mock import MagicMock, patch

from ai_app_factory.ai.ai_executor import AIExecutor
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.provider_base import AIProviderBase
from ai_app_factory.ai_app_factory import AIAppFactory
from ai_app_factory.bootstrap.bootstrap import Bootstrap
from ai_app_factory.bootstrap.bootstrap_exceptions import (
    BootstrapConfigurationError,
    BootstrapInitializationError,
)
from ai_app_factory.builders.builder_registry import BuilderRegistry
from ai_app_factory.pipelines.application_pipeline import ApplicationPipeline
from ai_app_factory.validators.validator_registry import ValidatorRegistry


class TestBootstrap(unittest.TestCase):
    """
    Validates Bootstrap configuration merging, type checking, singleton caching,
    lazy initialization, graph wiring correctness, and exception wrapping.
    """

    def test_constructor_validation_and_merging(self) -> None:
        """Verify configuration validation and merger policies."""
        # 1. Invalid configuration type
        with self.assertRaises(BootstrapConfigurationError) as ctx_type:
            Bootstrap("not_a_dict")  # type: ignore
        self.assertIn("Configuration must be a dictionary", str(ctx_type.exception))

        # 2. Unknown configuration keys
        with self.assertRaises(BootstrapConfigurationError) as ctx_unknown:
            Bootstrap({"unknown_key": "val"})
        self.assertIn("Unknown configuration key: 'unknown_key'", str(ctx_unknown.exception))

        # 3. Invalid key value types
        invalid_types = [
            ("provider", 123),
            ("model", True),
            ("temperature", "hot"),
            ("max_tokens", 4.5),
            ("output_directory", 999),
            ("overwrite", "yes"),
            ("api_key", False),
            ("base_url", 1.0),
        ]
        for key, val in invalid_types:
            with self.subTest(key=key, val=val):
                with self.assertRaises(BootstrapConfigurationError) as ctx:
                    Bootstrap({key: val})
                self.assertIn(f"Configuration key '{key}' expected", str(ctx.exception))

        # 4. Default configuration parameters
        boot_def = Bootstrap()
        cfg_def = boot_def._config
        self.assertEqual(cfg_def["provider"], "openrouter")
        self.assertEqual(cfg_def["model"], "google/gemini-2.5-flash")
        self.assertEqual(cfg_def["temperature"], 0.2)
        self.assertEqual(cfg_def["max_tokens"], 4096)
        self.assertTrue(cfg_def["overwrite"])

        # 5. Merging custom parameters
        boot_cust = Bootstrap({
            "provider": "custom_provider",
            "model": "custom_model",
            "temperature": 0.7,
            "max_tokens": 1000,
        })
        cfg_cust = boot_cust._config
        self.assertEqual(cfg_cust["provider"], "custom_provider")
        self.assertEqual(cfg_cust["model"], "custom_model")
        self.assertEqual(cfg_cust["temperature"], 0.7)
        self.assertEqual(cfg_cust["max_tokens"], 1000)

    def test_singleton_reuse_and_lazy_initialization(self) -> None:
        """Verify singleton instance sharing and lazy initialization rules."""
        boot = Bootstrap()

        # 1. Assert initial state is None (lazy initialization)
        self.assertIsNone(boot._prompt_engine)
        self.assertIsNone(boot._ai_executor)
        self.assertIsNone(boot._builder_registry)
        self.assertIsNone(boot._validator_registry)
        self.assertIsNone(boot._provider)

        # 2. Get prompt engine and verify reuse
        pe1 = boot._get_prompt_engine()
        pe2 = boot._get_prompt_engine()
        self.assertIsInstance(pe1, PromptTemplateEngine)
        self.assertIs(pe1, pe2)
        self.assertIs(boot._prompt_engine, pe1)

        # 3. Get builder registry and verify built-ins are registered
        br1 = boot._get_builder_registry()
        br2 = boot._get_builder_registry()
        self.assertIsInstance(br1, BuilderRegistry)
        self.assertIs(br1, br2)
        self.assertIs(boot._builder_registry, br1)
        self.assertTrue(br1.exists("doctype"))
        self.assertTrue(br1.exists("workspace"))

        # 4. Get validator registry and verify built-ins are registered
        vr1 = boot._get_validator_registry()
        vr2 = boot._get_validator_registry()
        self.assertIsInstance(vr1, ValidatorRegistry)
        self.assertIs(vr1, vr2)
        self.assertIs(boot._validator_registry, vr1)
        self.assertTrue(vr1.exists("doctype"))
        self.assertTrue(vr1.exists("workspace"))

        # 5. Get AI executor & provider and verify singletons
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test_key"}):
            exec1 = boot._get_ai_executor()
            exec2 = boot._get_ai_executor()
            self.assertIsInstance(exec1, AIExecutor)
            self.assertIs(exec1, exec2)
            self.assertIs(boot._ai_executor, exec1)

            prov1 = boot._get_provider()
            prov2 = boot._get_provider()
            self.assertIsInstance(prov1, AIProviderBase)
            self.assertIs(prov1, prov2)
            self.assertIs(boot._provider, prov1)
            self.assertIs(exec1._provider, prov1)

    def test_multiple_bootstrap_instances_isolation(self) -> None:
        """Verify different Bootstrap instances remain isolated from each other."""
        boot1 = Bootstrap()
        boot2 = Bootstrap()

        br1 = boot1._get_builder_registry()
        br2 = boot2._get_builder_registry()
        self.assertIsNot(br1, br2)

        pe1 = boot1._get_prompt_engine()
        pe2 = boot2._get_prompt_engine()
        self.assertIsNot(pe1, pe2)

    def test_complete_dependency_graph_wiring(self) -> None:
        """Verify build() and build_pipeline() return correctly wired instances."""
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test_key"}):
            boot = Bootstrap()

            # 1. Build pipeline
            pipeline = boot.build_pipeline()
            self.assertIsInstance(pipeline, ApplicationPipeline)
            self.assertIs(pipeline._requirement_analyzer._provider, boot._get_provider())
            self.assertIs(pipeline._generation_orchestrator._doctype_generator._prompt_engine, boot._get_prompt_engine())
            self.assertIs(pipeline._generation_orchestrator._doctype_generator._ai_executor, boot._get_ai_executor())
            self.assertIs(pipeline._validation_orchestrator._registry, boot._get_validator_registry())
            self.assertIs(pipeline._build_orchestrator.builder_registry, boot._get_builder_registry())

            # 2. Build facade
            factory = boot.build()
            self.assertIsInstance(factory, AIAppFactory)
            self.assertIs(factory._pipeline, pipeline)

    def test_individual_factory_methods(self) -> None:
        """Verify the individual factory methods return correct instances."""
        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test_key"}):
            boot = Bootstrap()
            self.assertIsInstance(boot._build_prompt_engine(), PromptTemplateEngine)
            self.assertIsInstance(boot._build_ai_executor(), AIExecutor)
            self.assertIs(boot._build_prompt_engine(), boot._get_prompt_engine())
            self.assertIs(boot._build_ai_executor(), boot._get_ai_executor())

            analyzer = boot._build_requirement_analyzer()
            self.assertIs(analyzer._provider, boot._get_provider())

            gen_orch = boot._build_generation_orchestrator()
            self.assertIs(gen_orch._doctype_generator._prompt_engine, boot._get_prompt_engine())

            val_orch = boot._build_validation_orchestrator()
            self.assertIs(val_orch._registry, boot._get_validator_registry())

            build_orch = boot._build_build_orchestrator()
            self.assertIs(build_orch.builder_registry, boot._get_builder_registry())

            pipeline = boot._build_application_pipeline()
            self.assertIsInstance(pipeline, ApplicationPipeline)

    def test_provider_initialization_failure_wrapping(self) -> None:
        """Verify initialization errors are caught and wrapped in BootstrapInitializationError."""
        # Force authentication failure by omitting API key and env key
        with patch.dict("os.environ", {}, clear=True):
            boot = Bootstrap({"api_key": ""})
            with self.assertRaises(BootstrapInitializationError) as ctx:
                boot.build_pipeline()
            self.assertIn("AI Provider creation failed", str(ctx.exception))

            # Verify general pipelining errors are wrapped
            boot2 = Bootstrap()
            with patch.object(boot2, "_build_requirement_analyzer", side_effect=ValueError("Boom")):
                with self.assertRaises(BootstrapInitializationError) as ctx_err:
                    boot2.build_pipeline()
                self.assertIn("Failed to build pipeline", str(ctx_err.exception))
                self.assertIsInstance(ctx_err.exception.__cause__, ValueError)


if __name__ == "__main__":
    unittest.main()
