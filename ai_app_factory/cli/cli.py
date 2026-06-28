# -*- coding: utf-8 -*-
"""
Official Command Line Interface (CLI) for AI App Factory.
Provides entry points to invoke application generation, versioning, health checks, etc.
"""

import argparse
import json
import logging
import os
import sys
import time
from typing import Any, Dict, List, Optional

from ai_app_factory.ai.ai_models import AIRequest
from ai_app_factory.bootstrap.bootstrap import Bootstrap
from ai_app_factory.bootstrap.bootstrap_exceptions import (
    BootstrapConfigurationError,
    BootstrapInitializationError,
)
from ai_app_factory.cli.cli_exceptions import (
    CLIConfigurationError,
    CLIExecutionError,
)
from ai_app_factory.models.serialization import ModelSerializer
from ai_app_factory.pipelines.pipeline_models import PipelineResult


class AIAppFactoryCLI:
    """
    Main entry point for command parsing and execution formatting in the CLI layer.
    """

    def __init__(self) -> None:
        self.logger = logging.getLogger("ai_app_factory.cli")
        self.logger.setLevel(logging.INFO)
        self._log_handler: Optional[logging.Handler] = None
        self.quiet = False
        self.verbose = False
        self.format = "text"

    def run(self, argv: Optional[List[str]] = None) -> int:
        """
        Parses CLI arguments, instantiates Bootstrap, runs the action, and returns exit code.

        Exit codes:
          0 -> Success
          1 -> Validation Failure
          2 -> Configuration Error
          3 -> Execution Error
          130 -> Keyboard Interrupt (Ctrl+C)
        """
        parser = self._build_parser()

        try:
            args = parser.parse_args(argv)

            # Quiet / Verbose modes (global-ish configuration)
            self.quiet = getattr(args, "quiet", False)
            self.verbose = getattr(args, "verbose", False)
            self.format = getattr(args, "format", "text")

            # 1. Global Info Commands
            if args.version:
                return self._show_version()
            if args.health:
                return self._run_health_check()
            if args.artifacts:
                return self._show_artifacts()
            if args.pipeline:
                return self._show_pipeline()

            if args.command != "generate":
                # No subcommand and no global flag
                parser.print_help()
                return 2

            # Setup logging if requested
            if args.log_file:
                self._setup_logging(args.log_file)

            # 2. Subcommand generate
            return self._execute_generate_command(args)

        except KeyboardInterrupt:
            # Return code 130 and format trace message
            sys.stderr.write("\n✗ Generation interrupted by user.\n")
            self.logger.info("Generation interrupted by user.")
            return 130

        except argparse.ArgumentError as exc:
            self._print(f"✗ Argument parsing error: {exc}", force=True, is_error=True)
            return 2

        except SystemExit as exc:
            # Preserves --help exiting correctly
            return exc.code

        except CLIConfigurationError as exc:
            self._print(f"✗ Configuration error: {exc}", force=True, is_error=True)
            return 2

        except BootstrapConfigurationError as exc:
            self._print(f"✗ Configuration error: {exc}", force=True, is_error=True)
            return 2

        except (CLIExecutionError, BootstrapInitializationError) as exc:
            self._print(f"✗ Execution error: {exc}", force=True, is_error=True)
            return 3

        except Exception as exc:
            self._print(f"✗ Unexpected execution error: {exc}", force=True, is_error=True)
            self.logger.exception("Unexpected CLI failure.")
            return 3

        finally:
            self._cleanup_logging()

    # -------------------------------------------------------------------------
    # Internal Helpers: Command Execution
    # -------------------------------------------------------------------------

    def _execute_generate_command(self, args: argparse.Namespace) -> int:
        # Load user requirements (file vs prompt)
        prompt_content = self._get_requirements_content(args)

        # Precedence: CLI args > Config file > Bootstrap defaults
        config = self._load_configuration(
            config_path=args.config,
            cli_output=args.output,
            cli_overwrite=args.overwrite,
        )

        # Bootstrap facade
        boot = Bootstrap(configuration=config)
        factory = boot.build()

        request = AIRequest(prompt=prompt_content)

        # Execution callback
        on_progress = self._on_progress_callback if (not self.quiet and self.format == "text") else None

        # Execute
        result = factory.generate_application(
            request=request,
            overwrite=config.get("overwrite", True),
            dry_run=args.dry_run,
            on_progress=on_progress,
        )

        # Display result
        self._display_result(result, config)

        if not result.success:
            # Check if validation failed (errors present in validation)
            has_val_errors = any(k.startswith("validation") for k in result.errors.keys())
            if has_val_errors:
                return 1
            return 3

        return 0

    # -------------------------------------------------------------------------
    # Internal Helpers: Display and Formats
    # -------------------------------------------------------------------------

    def _display_result(self, result: PipelineResult, config: Dict[str, Any]) -> None:
        if self.format == "json":
            # output JSON directly to stdout
            dict_data = ModelSerializer.to_dict(result)
            sys.stdout.write(json.dumps(dict_data, indent=2) + "\n")
            sys.stdout.flush()
            return

        # Format: text
        if result.success:
            self._print("\n✓ Application generated successfully", force=True)
        else:
            self._print("\n✗ Generation failed", force=True, is_error=True)

        if result.success:
            output_dir = config.get("output_directory") or os.getenv("AI_APP_FACTORY_OUTPUT_ROOT") or "./apps"
            self._print(f"  Output directory: {output_dir}", force=True)
            self._print(f"  Total execution time: {result.execution_time_seconds:.2f}s", force=True)
            self._print(f"  Generated artifacts: {result.metadata.get('artifact_counts', {}).get('generated', 0)}", force=True)
            self._print(f"  Validation status: Passed", force=True)

        # Warnings
        if result.warnings:
            self._print("\nWarnings:", force=True)
            for warning in result.warnings:
                self._print(f"  - {warning}", force=True)

        # Group and display errors on failure
        if not result.success and result.errors:
            self._display_errors(result.errors)

        # Verbose details
        if self.verbose:
            self._print("\nExecution Metadata:")
            self._print(f"  Stage Timings: {result.metadata.get('stage_execution_times')}")
            self._print(f"  Artifact Counts: {result.metadata.get('artifact_counts')}")
            self._print(f"  Validation Passed: {result.metadata.get('validation_passed')}")
            self._print(f"  Build Executed: {result.metadata.get('build_executed')}")

    def _display_errors(self, errors: Dict[str, List[str]]) -> None:
        grouped = {
            "Analysis": [],
            "Generation": [],
            "Validation": [],
            "Build": [],
            "Other": [],
        }

        for k, errs in errors.items():
            parts = k.split(".", 1)
            prefix = parts[0].lower()
            sub_key = parts[1] if len(parts) > 1 else k

            if prefix == "analysis":
                group = "Analysis"
            elif prefix == "generation":
                group = "Generation"
            elif prefix == "validation":
                group = "Validation"
            elif prefix == "build":
                group = "Build"
            else:
                group = "Other"

            for err in errs:
                grouped[group].append(f"  - [{sub_key}] {err}")

        for group, msgs in grouped.items():
            if msgs:
                self._print(f"\n{group} Errors:", force=True, is_error=True)
                for msg in msgs:
                    self._print(msg, force=True, is_error=True)

    def _on_progress_callback(self, event: Dict[str, Any]) -> None:
        self.logger.info(f"Progress [{event['stage']}]: {event['message']} ({event['percentage']}%)")
        sys.stdout.write(f"* {event['message']}\n")
        sys.stdout.flush()

    def _print(self, message: str, force: bool = False, is_error: bool = False) -> None:
        # Log message
        if is_error:
            self.logger.error(message)
        else:
            self.logger.info(message)

        # Output to console if allowed
        if not self.quiet or force:
            stream = sys.stderr if is_error else sys.stdout
            stream.write(message + "\n")
            stream.flush()

    # -------------------------------------------------------------------------
    # Global Info Commands Executions
    # -------------------------------------------------------------------------

    def _show_version(self) -> int:
        try:
            boot = Bootstrap()
            factory = boot.build()
            v = factory.version()
            self._print(f"{v['framework']} v{v['version']}", force=True)
            return 0
        except Exception as exc:
            self._print(f"✗ Version check failed: {exc}", force=True, is_error=True)
            return 2

    def _run_health_check(self) -> int:
        try:
            boot = Bootstrap()
            factory = boot.build()
            if factory.health_check():
                self._print("✓ System is healthy", force=True)
                return 0
            else:
                self._print("✗ System is unhealthy", force=True, is_error=True)
                return 3
        except Exception as exc:
            self._print(f"✗ Health check failed: {exc}", force=True, is_error=True)
            return 2

    def _show_artifacts(self) -> int:
        try:
            boot = Bootstrap()
            factory = boot.build()
            artifacts = factory.supported_artifacts()
            self._print("Supported Artifacts:", force=True)
            for art in artifacts:
                self._print(f"  - {art}", force=True)
            return 0
        except Exception as exc:
            self._print(f"✗ Artifacts check failed: {exc}", force=True, is_error=True)
            return 2

    def _show_pipeline(self) -> int:
        try:
            boot = Bootstrap()
            factory = boot.build()
            stages = factory.supported_pipeline()
            self._print("Pipeline Stages:", force=True)
            for stage in stages:
                self._print(f"  - {stage}", force=True)
            return 0
        except Exception as exc:
            self._print(f"✗ Pipeline check failed: {exc}", force=True, is_error=True)
            return 2

    # -------------------------------------------------------------------------
    # Configuration and Argument Resolvers
    # -------------------------------------------------------------------------

    def _get_requirements_content(self, args: argparse.Namespace) -> str:
        if args.requirements_file:
            if args.prompt:
                raise CLIConfigurationError("Cannot specify both requirements file and --prompt.")
            req_path = args.requirements_file
            if not os.path.exists(req_path):
                raise CLIConfigurationError(f"Requirements file not found: {req_path}")
            try:
                with open(req_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                if not content:
                    raise CLIConfigurationError(f"Requirements file is empty: {req_path}")
                return content
            except Exception as exc:
                raise CLIConfigurationError(f"Failed to read requirements file: {exc}") from exc
        elif args.prompt:
            content = args.prompt.strip()
            if not content:
                raise CLIConfigurationError("Prompt cannot be empty.")
            return content
        else:
            raise CLIConfigurationError("Must specify either a requirements file or --prompt.")

    def _load_configuration(
        self,
        config_path: Optional[str],
        cli_output: Optional[str],
        cli_overwrite: Optional[bool],
    ) -> Dict[str, Any]:
        config: Dict[str, Any] = {}

        # 1. Load config file if provided
        if config_path:
            if not os.path.exists(config_path):
                raise CLIConfigurationError(f"Configuration file not found: {config_path}")
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    file_config = json.load(f)
                if not isinstance(file_config, dict):
                    raise CLIConfigurationError("Configuration file must contain a JSON object.")
                config.update(file_config)
            except json.JSONDecodeError as exc:
                raise CLIConfigurationError(f"Invalid JSON in config file: {exc}") from exc
            except Exception as exc:
                raise CLIConfigurationError(f"Failed to read config file: {exc}") from exc

        # 2. Merge CLI arguments (highest precedence)
        if cli_output is not None:
            config["output_directory"] = cli_output
        if cli_overwrite is not None:
            config["overwrite"] = cli_overwrite

        return config

    # -------------------------------------------------------------------------
    # Setup and cleanup logging
    # -------------------------------------------------------------------------

    def _setup_logging(self, log_path: str) -> None:
        try:
            self._cleanup_logging()
            # Ensure folder exists
            dir_name = os.path.dirname(log_path)
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)
            self._log_handler = logging.FileHandler(log_path, encoding="utf-8")
            self._log_handler.setFormatter(
                logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
            )
            self.logger.addHandler(self._log_handler)
        except Exception as exc:
            raise CLIConfigurationError(f"Failed to initialize log file: {exc}") from exc

    def _cleanup_logging(self) -> None:
        if self._log_handler:
            try:
                self._log_handler.close()
                self.logger.removeHandler(self._log_handler)
            except Exception:
                pass
            self._log_handler = None

    # -------------------------------------------------------------------------
    # Argparse Parser Construction
    # -------------------------------------------------------------------------

    def _build_parser(self) -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="ai-app-factory",
            description="Official Command Line Interface for the AI App Factory.",
            add_help=True,
        )

        # Global command options
        parser.add_argument(
            "--version",
            action="store_true",
            help="Show framework version details and exit.",
        )
        parser.add_argument(
            "--health",
            action="store_true",
            help="Verify framework component initialization.",
        )
        parser.add_argument(
            "--artifacts",
            action="store_true",
            help="List all supported generated artifact types.",
        )
        parser.add_argument(
            "--pipeline",
            action="store_true",
            help="Show execution pipeline stages in sequence.",
        )

        subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

        # Subcommand: generate
        gen_parser = subparsers.add_parser(
            "generate",
            help="Generate a complete Frappe application from requirements.",
        )

        # Positional requirements file
        gen_parser.add_argument(
            "requirements_file",
            nargs="?",
            default=None,
            help="Path to the natural language requirements text file.",
        )

        # Prompt input
        gen_parser.add_argument(
            "--prompt",
            default=None,
            help="Raw prompt specifying application requirements.",
        )

        # Configuration options
        gen_parser.add_argument(
            "--output",
            "-o",
            default=None,
            help="Custom target directory for generated code files.",
        )
        gen_parser.add_argument(
            "--overwrite",
            action="store_true",
            default=None,
            help="Overwrite existing application files in destination directory.",
        )
        gen_parser.add_argument(
            "--config",
            "-c",
            default=None,
            help="Path to JSON configuration file.",
        )

        # Behavior modes
        gen_parser.add_argument(
            "--quiet",
            action="store_true",
            help="Only display overall success or error output.",
        )
        gen_parser.add_argument(
            "--verbose",
            action="store_true",
            help="Display detailed metadata, stage timings, and validation summaries.",
        )
        gen_parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Run requirement analysis, generation, and validation. Skip writing to disk.",
        )

        # Output formatting
        gen_parser.add_argument(
            "--format",
            choices=["text", "json"],
            default="text",
            help="Format output display options (text or json).",
        )

        # Logging configuration
        gen_parser.add_argument(
            "--log-file",
            default=None,
            help="Target path to output logging events to.",
        )

        return parser
