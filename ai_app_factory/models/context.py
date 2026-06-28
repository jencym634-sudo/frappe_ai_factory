# -*- coding: utf-8 -*-
"""
GenerationContext model module.
Defines the central data structure used to track application generation state,
stages, validations, logs, metrics, and errors across the AI App Factory lifecycle.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List
import uuid

from ai_app_factory.models.result import (
    ExecutionMetrics,
    GenerationTimestamps,
    VerificationResult,
)
from ai_app_factory.models.validation_res import RepairResult, ValidationResult


@dataclass
class GenerationContext:
    """
    Central request and state tracking object passed across all layers of the
    AI App Factory application. Tracks the configuration, output progress, 
    warnings, logs, errors, and performance metrics of a single generation request.
    """

    # Primary Request Info
    generation_id: str = field(
        default_factory=lambda: str(uuid.uuid4()),
        metadata={"help": "Unique UUID for the generation session"},
    )
    application_name: str = field(
        default="",
        metadata={"help": "Target application name in snake_case (e.g. school_management)"},
    )
    application_title: str = field(
        default="",
        metadata={"help": "Target application user-friendly title (e.g. School Management)"},
    )
    target_site: str = field(
        default="",
        metadata={"help": "Target site to install the application on (e.g. school.local)"},
    )
    ai_provider: str = field(
        default="",
        metadata={"help": "AI Provider name (e.g. openai, gemini, anthropic)"},
    )
    ai_model: str = field(
        default="",
        metadata={"help": "AI Model name (e.g. gpt-4o, gemini-1.5-pro)"},
    )
    prompt: str = field(
        default="",
        metadata={"help": "Raw user prompt instructions for application requirements"},
    )

    # State & Execution Progress
    current_status: str = field(
        default="Pending",
        metadata={"help": "Current overall status (Pending, Validating, Generating, etc.)"},
    )
    progress_percentage: int = field(
        default=0,
        metadata={"help": "Overall progress percent indicator (0-100)"},
    )
    current_stage: str = field(
        default="Initialization",
        metadata={"help": "Current active step or workflow phase"},
    )

    # Validation & Verification Results
    validation_results: List[ValidationResult] = field(
        default_factory=list,
        metadata={"help": "List of multi-stage validation results"},
    )
    verification_results: List[VerificationResult] = field(
        default_factory=list,
        metadata={"help": "List of verification checks performed on generated assets"},
    )
    repair_history: List[RepairResult] = field(
        default_factory=list,
        metadata={"help": "Chronological history of self-healing repairs applied"},
    )

    # Generated Entities
    generated_modules: List[str] = field(
        default_factory=list,
        metadata={"help": "Modules generated in the application folder"},
    )
    generated_doctypes: List[str] = field(
        default_factory=list,
        metadata={"help": "DocTypes and Child Tables generated"},
    )
    generated_reports: List[str] = field(
        default_factory=list,
        metadata={"help": "Reports generated"},
    )
    generated_workspaces: List[str] = field(
        default_factory=list,
        metadata={"help": "Workspace layout dashboards generated"},
    )

    # Alerts & Diagnostic Tracking
    warnings: List[str] = field(
        default_factory=list,
        metadata={"help": "List of warning messages raised during generation"},
    )
    errors: List[str] = field(
        default_factory=list,
        metadata={"help": "List of error messages encountered during generation"},
    )
    logs: List[str] = field(
        default_factory=list,
        metadata={"help": "Chronological trace logs of the generation process"},
    )

    # Configuration, Metadata & Timestamps
    metadata: Dict[str, Any] = field(
        default_factory=dict,
        metadata={"help": "Generic key-value storage for extension metadata"},
    )
    timestamps: GenerationTimestamps = field(
        default_factory=GenerationTimestamps,
        metadata={"help": "Timestamp tracking for session milestones"},
    )
    execution_metrics: ExecutionMetrics = field(
        default_factory=ExecutionMetrics,
        metadata={"help": "AI token costs, duration counters, and metrics"},
    )

    def __post_init__(self) -> None:
        """Post-initialization checks and logging setup."""
        if not self.logs:
            self.add_log("Generation session context initialized.")

    def _touch_updated_at(self) -> None:
        """Internal helper to update the session updated_at timestamp."""
        self.timestamps.updated_at = datetime.now().isoformat()

    def add_log(self, message: str) -> None:
        """
        Adds a timestamped log entry to the session logs.
        
        Args:
            message (str): Log message description.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.logs.append(f"[{timestamp}] {message}")
        self._touch_updated_at()

    def add_warning(self, warning: str) -> None:
        """
        Appends a warning message to the context and logs the warning.
        
        Args:
            warning (str): Warning description.
        """
        self.warnings.append(warning)
        self.add_log(f"WARNING: {warning}")

    def add_error(self, error: str) -> None:
        """
        Appends an error message to the context and logs the error.
        
        Args:
            error (str): Error description.
        """
        self.errors.append(error)
        self.add_log(f"ERROR: {error}")

    def update_progress(self, percentage: int) -> None:
        """
        Updates the execution progress percentage (0-100 limit checks).
        
        Args:
            percentage (int): Progress percentage.
        """
        self.progress_percentage = max(0, min(100, percentage))
        self.add_log(f"Progress updated to {self.progress_percentage}%")

    def update_status(self, status: str) -> None:
        """
        Updates the overall status and registers transitions in timestamps.
        
        Args:
            status (str): Current status (e.g. Pending, Running, Success, Failed).
        """
        old_status = self.current_status
        self.current_status = status
        
        # Capture special lifecycle milestones
        now_iso = datetime.now().isoformat()
        if status.lower() == "running" and not self.timestamps.started_at:
            self.timestamps.started_at = now_iso
        elif status.lower() in ("success", "failed"):
            self.timestamps.completed_at = now_iso

        self.add_log(f"Status changed from '{old_status}' to '{self.current_status}'")

    def mark_stage(self, stage: str) -> None:
        """
        Sets the current execution stage name.
        
        Args:
            stage (str): Active workflow stage name (e.g. Validation, App Generation).
        """
        self.current_stage = stage
        self.add_log(f"Entered Stage: {self.current_stage}")

    def add_generated_module(self, module: str) -> None:
        """
        Tracks a newly generated module directory name.
        
        Args:
            module (str): Name of the module.
        """
        if module not in self.generated_modules:
            self.generated_modules.append(module)
            self.add_log(f"Generated module registered: '{module}'")

    def remove_generated_module(self, module: str) -> None:
        """
        Removes a generated module name if present.
        
        Args:
            module (str): Module name to remove.
        """
        if module in self.generated_modules:
            self.generated_modules.remove(module)
            self.add_log(f"Generated module removed: '{module}'")

    def add_generated_doctype(self, doctype: str) -> None:
        """
        Tracks a newly generated DocType or Child Table name.
        
        Args:
            doctype (str): Name of the DocType.
        """
        if doctype not in self.generated_doctypes:
            self.generated_doctypes.append(doctype)
            self.add_log(f"Generated DocType registered: '{doctype}'")

    def remove_generated_doctype(self, doctype: str) -> None:
        """
        Removes a generated DocType if present.
        
        Args:
            doctype (str): DocType name to remove.
        """
        if doctype in self.generated_doctypes:
            self.generated_doctypes.remove(doctype)
            self.add_log(f"Generated DocType removed: '{doctype}'")

    def add_validation_result(self, result: ValidationResult) -> None:
        """
        Appends a structured validator report object.
        
        Args:
            result (ValidationResult): Contains validation info.
        """
        self.validation_results.append(result)
        passed_str = "PASSED" if result.passed else "FAILED"
        self.add_log(f"Validation step '{result.validator}' result: {passed_str}")

    def add_verification_result(self, result: VerificationResult) -> None:
        """
        Appends a verification check result object.
        
        Args:
            result (VerificationResult): Contains verification info.
        """
        self.verification_results.append(result)
        passed_str = "PASSED" if result.passed else "FAILED"
        self.add_log(f"Verification check '{result.check_name}' result: {passed_str}")

    def add_repair_record(self, record: RepairResult) -> None:
        """
        Appends a self-healing action record.
        
        Args:
            record (RepairResult): Contains repair info.
        """
        self.repair_history.append(record)
        success_str = "SUCCEEDED" if record.success else "FAILED"
        self.add_log(f"Self-Healing Repair: '{record.action}' -> {success_str}")

    def clear_errors(self) -> None:
        """Clears the errors list."""
        self.errors.clear()
        self.add_log("Errors cleared.")

    def clear_warnings(self) -> None:
        """Clears the warnings list."""
        self.warnings.clear()
        self.add_log("Warnings cleared.")

    def has_errors(self) -> bool:
        """Returns True if errors exist."""
        return len(self.errors) > 0

    def has_warnings(self) -> bool:
        """Returns True if warnings exist."""
        return len(self.warnings) > 0

    def is_successful(self) -> bool:
        """Returns True if status is Success."""
        return self.current_status.lower() == "success"

    def is_failed(self) -> bool:
        """Returns True if status is Failed."""
        return self.current_status.lower() == "failed"

    def reset_progress(self) -> None:
        """Resets execution progress to 0%."""
        self.progress_percentage = 0
        self.add_log("Progress reset to 0%")

    def increment_request_count(self) -> None:
        """Increments the execution metrics API request count by 1."""
        self.execution_metrics.request_count += 1
        self.add_log(f"Request count incremented to {self.execution_metrics.request_count}")
