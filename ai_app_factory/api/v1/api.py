# -*- coding: utf-8 -*-
"""
Frappe Whitelisted V1 API Endpoints for the AI App Factory.
"""

from typing import Any, Dict, Optional

# Import frappe directly in production code without fallbacks.
# Mocking is isolated entirely within the test files.
import frappe

from ai_app_factory.api.frappe_adapter import FrappeAdapter
from ai_app_factory.api.frappe_integration_exceptions import (
    FrappeConfigurationError,
    FrappeIntegrationError,
)
from ai_app_factory.api.integration_models import GenerationRequest


def _parse_bool(val: Any) -> bool:
    """
    Parses various parameter types into boolean.
    """
    if isinstance(val, str):
        return val.lower() in ("true", "1", "yes")
    return bool(val)


@frappe.whitelist()
def generate_application(
    prompt: Optional[str] = None,
    requirements_file: Optional[str] = None,
    output_path: Optional[str] = None,
    overwrite: Any = False,
    dry_run: Any = False,
    on_progress: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Frappe whitelisted API method to generate a complete application.
    """
    # Parameter fallback to form_dict if empty
    if not prompt and hasattr(frappe, "form_dict"):
        prompt = frappe.form_dict.get("prompt")
    if not requirements_file and hasattr(frappe, "form_dict"):
        requirements_file = frappe.form_dict.get("requirements_file")
    if not output_path and hasattr(frappe, "form_dict"):
        output_path = frappe.form_dict.get("output_path")
    if not overwrite and hasattr(frappe, "form_dict"):
        overwrite = frappe.form_dict.get("overwrite")
    if not dry_run and hasattr(frappe, "form_dict"):
        dry_run = frappe.form_dict.get("dry_run")

    overwrite_bool = _parse_bool(overwrite)
    dry_run_bool = _parse_bool(dry_run)

    # 1. Input Validation using GenerationRequest
    req = GenerationRequest(
        prompt=prompt,
        requirements_file=requirements_file,
        output_path=output_path,
        overwrite=overwrite_bool,
        dry_run=dry_run_bool,
    )

    try:
        req.validate()
    except FrappeConfigurationError as exc:
        frappe.throw(str(exc), exc=frappe.ValidationError)

    # 2. Call stateless FrappeAdapter
    adapter = FrappeAdapter()
    try:
        if req.prompt:
            res = adapter.generate_from_prompt(
                prompt=req.prompt,
                output_path=req.output_path,
                overwrite=req.overwrite,
                dry_run=req.dry_run,
                on_progress=on_progress,
            )
        else:
            res = adapter.generate_from_file(
                requirements_file=req.requirements_file,
                output_path=req.output_path,
                overwrite=req.overwrite,
                dry_run=req.dry_run,
                on_progress=on_progress,
            )
        # 3. Response Serialization
        return res.to_dict()

    except FrappeIntegrationError as exc:
        # 4. Exception translation
        frappe.throw(str(exc), exc=frappe.ValidationError)
    except Exception as exc:
        frappe.throw(f"Unexpected generation failure: {exc}", exc=frappe.ValidationError)


@frappe.whitelist()
def health() -> Dict[str, Any]:
    """
    Exposes health check via Frappe API.
    """
    try:
        healthy = FrappeAdapter().health_check()
        return {"healthy": healthy}
    except Exception as exc:
        frappe.throw(f"Health check failed: {exc}", exc=frappe.ValidationError)


@frappe.whitelist()
def version() -> Dict[str, Any]:
    """
    Exposes version info.
    """
    try:
        return FrappeAdapter().version()
    except Exception as exc:
        frappe.throw(f"Version query failed: {exc}", exc=frappe.ValidationError)


@frappe.whitelist()
def supported_artifacts() -> Dict[str, Any]:
    """
    Exposes supported artifact types.
    """
    try:
        return {"artifacts": FrappeAdapter().supported_artifacts()}
    except Exception as exc:
        frappe.throw(f"Supported artifacts query failed: {exc}", exc=frappe.ValidationError)


@frappe.whitelist()
def supported_pipeline() -> Dict[str, Any]:
    """
    Exposes pipeline sequencing stages.
    """
    try:
        return {"pipeline": FrappeAdapter().supported_pipeline()}
    except Exception as exc:
        frappe.throw(f"Supported pipeline query failed: {exc}", exc=frappe.ValidationError)
