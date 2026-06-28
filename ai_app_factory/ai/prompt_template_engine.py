# -*- coding: utf-8 -*-
"""
PromptTemplateEngine module.
Manages and renders reusable, provider-agnostic prompt templates.
"""

import string
import threading
from typing import Any, Dict, List, Set

from ai_app_factory.ai.ai_models import AIRequest
from ai_app_factory.ai.prompt_exceptions import (
    TemplateAlreadyExistsError,
    TemplateNotFoundError,
    TemplateValidationError,
    TemplateRenderingError,
)
from ai_app_factory.ai.prompt_models import PromptTemplate


class PromptTemplateEngine:
    """
    Thread-safe in-memory registry and rendering engine for prompt templates.
    """

    def __init__(self) -> None:
        """Initializes the engine with an empty template registry and lock."""
        self._lock = threading.Lock()
        self._registry: Dict[str, PromptTemplate] = {}

    def _normalize_name(self, name: str) -> str:
        """
        Normalizes the template name by stripping whitespace and lowercasing.

        Args:
            name (str): Raw template name.

        Returns:
            str: Normalized template name.

        Raises:
            TemplateValidationError: If the name is empty or invalid.
        """
        if not isinstance(name, str):
            raise TemplateValidationError("Template name must be a string.")
        
        normalized = name.strip().lower()
        if not normalized:
            raise TemplateValidationError("Template name cannot be empty.")
        return normalized

    def _extract_placeholders(self, text: str) -> Set[str]:
        """
        Extracts variable placeholder names from a format string.
        """
        try:
            placeholders = set()
            for _, field_name, _, _ in string.Formatter().parse(text):
                if field_name is not None:
                    # Resolve base variable name (e.g. 'var.attr' or 'var[0]' -> 'var')
                    base_name = field_name.split('.')[0].split('[')[0]
                    if base_name:
                        placeholders.add(base_name)
            return placeholders
        except ValueError as e:
            raise TemplateValidationError(f"Invalid format placeholder syntax: {str(e)}") from e

    def validate_template(self, template: PromptTemplate) -> None:
        """
        Validates structural completeness and placeholder declaration accuracy.

        Args:
            template (PromptTemplate): Template instance to validate.

        Raises:
            TemplateValidationError: If validation checks fail.
        """
        if not isinstance(template, PromptTemplate):
            raise TemplateValidationError("Invalid template type. Must be a PromptTemplate instance.")

        # Field type checks
        if not isinstance(template.name, str) or not template.name.strip():
            raise TemplateValidationError("Template name must be a non-empty string.")
        if not isinstance(template.category, str) or not template.category.strip():
            raise TemplateValidationError("Template category must be a non-empty string.")
        if not isinstance(template.version, str) or not template.version.strip():
            raise TemplateValidationError("Template version must be a non-empty string.")
        if not isinstance(template.system_prompt, str):
            raise TemplateValidationError("Template system_prompt must be a string.")
        if not isinstance(template.user_prompt, str):
            raise TemplateValidationError("Template user_prompt must be a string.")
        if not isinstance(template.required_variables, list) or not all(isinstance(v, str) for v in template.required_variables):
            raise TemplateValidationError("required_variables must be a List[str].")

        # Validate format syntax in system and user prompts
        sys_placeholders = self._extract_placeholders(template.system_prompt)
        user_placeholders = self._extract_placeholders(template.user_prompt)
        all_placeholders = sys_placeholders.union(user_placeholders)

        # Enforce that every placeholder present in the prompts is declared in required_variables
        req_vars_set = set(template.required_variables)
        for ph in all_placeholders:
            if ph not in req_vars_set:
                raise TemplateValidationError(
                    f"Placeholder '{ph}' found in prompt template but not declared in required_variables."
                )

    def register_template(self, template: PromptTemplate) -> None:
        """
        Registers a template inside the in-memory registry.

        Args:
            template (PromptTemplate): Template instance to register.

        Raises:
            TemplateValidationError: If template fails structure checks.
            TemplateAlreadyExistsError: If template name is already taken.
        """
        self.validate_template(template)
        norm_name = self._normalize_name(template.name)

        with self._lock:
            if norm_name in self._registry:
                raise TemplateAlreadyExistsError(f"Template with name '{template.name}' is already registered.")
            self._registry[norm_name] = template

    def unregister_template(self, name: str) -> None:
        """
        Removes a template from the registry.

        Args:
            name (str): Name of the template to remove.

        Raises:
            TemplateNotFoundError: If the template name is not registered.
        """
        norm_name = self._normalize_name(name)

        with self._lock:
            if norm_name not in self._registry:
                raise TemplateNotFoundError(f"Template '{name}' not found.")
            del self._registry[norm_name]

    def get_template(self, name: str) -> PromptTemplate:
        """
        Retrieves a registered template.

        Args:
            name (str): Name of the template.

        Returns:
            PromptTemplate: The requested template.

        Raises:
            TemplateNotFoundError: If the template name is not registered.
        """
        norm_name = self._normalize_name(name)

        with self._lock:
            if norm_name not in self._registry:
                raise TemplateNotFoundError(f"Template '{name}' not found.")
            return self._registry[norm_name]

    def template_exists(self, name: str) -> bool:
        """
        Checks if a template exists in the registry.

        Args:
            name (str): Name of the template.

        Returns:
            bool: True if exists, False otherwise.
        """
        try:
            norm_name = self._normalize_name(name)
            with self._lock:
                return norm_name in self._registry
        except TemplateValidationError:
            return False

    def list_templates(self) -> List[str]:
        """
        Lists all registered template names in deterministic sorted order.

        Returns:
            List[str]: Sorted list of template names.
        """
        with self._lock:
            return sorted(list(self._registry.keys()))

    def render(self, name: str, variables: Dict[str, Any]) -> AIRequest:
        """
        Renders a template's placeholders and constructs a provider-agnostic AIRequest.

        Args:
            name (str): Name of the template to render.
            variables (Dict[str, Any]): Placeholders variables values.

        Returns:
            AIRequest: Rendered AI Request configuration.

        Raises:
            TemplateNotFoundError: If template is missing.
            TemplateRenderingError: If required variables are missing or formatting fails.
        """
        template = self.get_template(name)

        # Enforce that all declared required variables are supplied
        for rv in template.required_variables:
            if rv not in variables:
                raise TemplateRenderingError(
                    f"Missing required rendering variable: '{rv}' for template '{template.name}'."
                )

        try:
            rendered_sys = template.system_prompt.format(**variables)
            rendered_user = template.user_prompt.format(**variables)
        except Exception as e:
            raise TemplateRenderingError(f"Failed to render template text: {str(e)}") from e

        # Construct request metadata
        meta = {
            "template_name": template.name,
            "template_version": template.version,
            "template_category": template.category,
        }
        if template.metadata:
            meta.update(template.metadata)

        return AIRequest(
            prompt=rendered_user,
            system_prompt=rendered_sys,
            metadata=meta,
        )
