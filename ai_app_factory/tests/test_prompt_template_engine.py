# -*- coding: utf-8 -*-
"""
Unit tests for PromptTemplateEngine.
"""

import threading
import unittest
from typing import Any, Dict, List

from ai_app_factory.ai.ai_models import AIRequest
from ai_app_factory.ai.prompt_exceptions import (
    TemplateAlreadyExistsError,
    TemplateNotFoundError,
    TemplateValidationError,
    TemplateRenderingError,
)
from ai_app_factory.ai.prompt_models import PromptTemplate
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine


class TestPromptTemplateEngine(unittest.TestCase):
    """Validates PromptTemplateEngine, template validation, thread safety, and rendering."""

    def setUp(self) -> None:
        self.engine = PromptTemplateEngine()
        self.valid_template = PromptTemplate(
            name="Analyze_Requirements",
            description="Analyzes requirements.",
            category="Analysis",
            version="1.0.0",
            system_prompt="You are a system analyst specializing in {domain}.",
            user_prompt="Map the following input to DocTypes: {input_text}.",
            required_variables=["domain", "input_text"],
            metadata={"priority": "high"}
        )

    def test_registration_success(self) -> None:
        """Verify successful template registration and properties retrieval."""
        self.engine.register_template(self.valid_template)
        self.assertTrue(self.engine.template_exists("Analyze_Requirements"))
        self.assertTrue(self.engine.template_exists("analyze_requirements"))  # case-insensitive check

        stored = self.engine.get_template("analyze_requirements")
        self.assertEqual(stored.name, "Analyze_Requirements")
        self.assertEqual(stored.description, "Analyzes requirements.")

    def test_duplicate_registration_raises(self) -> None:
        """Verify duplicate template registration raises TemplateAlreadyExistsError."""
        self.engine.register_template(self.valid_template)
        with self.assertRaises(TemplateAlreadyExistsError):
            self.engine.register_template(self.valid_template)

    def test_unregister_template_success(self) -> None:
        """Verify successful template removal from registry."""
        self.engine.register_template(self.valid_template)
        self.assertTrue(self.engine.template_exists("Analyze_Requirements"))
        
        self.engine.unregister_template("analyze_requirements")
        self.assertFalse(self.engine.template_exists("Analyze_Requirements"))

    def test_unregister_template_not_found_raises(self) -> None:
        """Verify unregistering a non-existent template raises TemplateNotFoundError."""
        with self.assertRaises(TemplateNotFoundError):
            self.engine.unregister_template("missing")

    def test_get_template_not_found_raises(self) -> None:
        """Verify template retrieval raises TemplateNotFoundError on missing names."""
        with self.assertRaises(TemplateNotFoundError):
            self.engine.get_template("missing")

    def test_list_templates_deterministic_sorted(self) -> None:
        """Verify list_templates returns normalized keys in deterministic sorted order."""
        t1 = PromptTemplate(
            name="Z_template", description="Z", category="cat", version="1",
            system_prompt="sys", user_prompt="usr", required_variables=[]
        )
        t2 = PromptTemplate(
            name="A_template", description="A", category="cat", version="1",
            system_prompt="sys", user_prompt="usr", required_variables=[]
        )
        self.engine.register_template(t1)
        self.engine.register_template(t2)
        
        lst = self.engine.list_templates()
        self.assertEqual(lst, ["a_template", "z_template"])

    def test_validation_missing_fields_raises(self) -> None:
        """Verify template validation detects invalid field configurations."""
        # 1. Non-PromptTemplate instance
        with self.assertRaises(TemplateValidationError):
            self.engine.validate_template("not a template")  # type: ignore

        # 2. Empty/Whitespace name
        bad = PromptTemplate(
            name="   ", description="desc", category="cat", version="1",
            system_prompt="", user_prompt="", required_variables=[]
        )
        with self.assertRaises(TemplateValidationError):
            self.engine.register_template(bad)

        # 3. Invalid types
        bad = PromptTemplate(
            name="bad", description="desc", category=123, version="1",  # type: ignore
            system_prompt="", user_prompt="", required_variables=[]
        )
        with self.assertRaises(TemplateValidationError):
            self.engine.register_template(bad)

    def test_validation_undeclared_placeholder_raises(self) -> None:
        """Verify that undeclared placeholders in prompt format strings raise TemplateValidationError."""
        bad = PromptTemplate(
            name="Undeclared",
            description="Analyzes requirements.",
            category="Analysis",
            version="1.0.0",
            system_prompt="Welcome {name}.",
            user_prompt="Render this: {value}.",
            required_variables=["name"]  # missing "value"
        )
        with self.assertRaises(TemplateValidationError) as ctx:
            self.engine.validate_template(bad)
        self.assertIn("Placeholder 'value' found in prompt template", str(ctx.exception))

    def test_validation_malformed_syntax_placeholder_raises(self) -> None:
        """Verify that syntax errors in braces placeholders raise TemplateValidationError."""
        bad = PromptTemplate(
            name="Malformed",
            description="desc",
            category="cat",
            version="1",
            system_prompt="Welcome {name",  # unclosed brace
            user_prompt="text",
            required_variables=["name"]
        )
        with self.assertRaises(TemplateValidationError) as ctx:
            self.engine.validate_template(bad)
        self.assertIn("Invalid format placeholder syntax", str(ctx.exception))

    def test_rendering_success(self) -> None:
        """Verify correct rendering placeholder substitution and AIRequest creation."""
        self.engine.register_template(self.valid_template)
        vars_dict = {"domain": "Health", "input_text": "Hospital Records"}

        req = self.engine.render("Analyze_Requirements", vars_dict)
        self.assertIsInstance(req, AIRequest)
        self.assertEqual(req.system_prompt, "You are a system analyst specializing in Health.")
        self.assertEqual(req.prompt, "Map the following input to DocTypes: Hospital Records.")
        self.assertEqual(req.metadata["template_name"], "Analyze_Requirements")
        self.assertEqual(req.metadata["priority"], "high")

    def test_rendering_missing_variables_raises(self) -> None:
        """Verify rendering raises TemplateRenderingError if required variables are missing."""
        self.engine.register_template(self.valid_template)
        incomplete_vars = {"domain": "Health"}  # missing "input_text"
        with self.assertRaises(TemplateRenderingError) as ctx:
            self.engine.render("Analyze_Requirements", incomplete_vars)
        self.assertIn("Missing required rendering variable", str(ctx.exception))

    def test_rendering_formatting_exception_raises(self) -> None:
        """Verify that unexpected formatting runtime exceptions are converted to TemplateRenderingError."""
        # e.g. supplying placeholder format variables that cause issues, or bad template mappings
        # Wait, if we declare required_variables correctly but python format raises some other error, 
        # like index out of range or key error due to attributes.
        t = PromptTemplate(
            name="attr_test",
            description="desc",
            category="cat",
            version="1",
            system_prompt="{obj.attr}",
            user_prompt="ok",
            required_variables=["obj"]
        )
        self.engine.register_template(t)
        with self.assertRaises(TemplateRenderingError) as ctx:
            # Pass integer 123 which does not have "attr"
            self.engine.render("attr_test", {"obj": 123})
        self.assertIn("Failed to render template text", str(ctx.exception))

    def test_thread_safety(self) -> None:
        """Verify concurrent registration and retrieval works correctly and does not race."""
        engine = PromptTemplateEngine()
        templates = []
        for i in range(50):
            templates.append(PromptTemplate(
                name=f"Template_{i}",
                description="desc",
                category="cat",
                version="1.0",
                system_prompt="sys",
                user_prompt="usr",
                required_variables=[]
            ))

        errors = []

        def worker(template: PromptTemplate) -> None:
            try:
                engine.register_template(template)
                self.assertTrue(engine.template_exists(template.name))
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=worker, args=(t,)) for t in templates]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0, f"Encountered thread safety errors: {errors}")
        self.assertEqual(len(engine.list_templates()), 50)

    def test_registry_isolation(self) -> None:
        """Verify that separate engine instances maintain isolated registries."""
        engine1 = PromptTemplateEngine()
        engine2 = PromptTemplateEngine()

        engine1.register_template(self.valid_template)
        self.assertTrue(engine1.template_exists(self.valid_template.name))
        self.assertFalse(engine2.template_exists(self.valid_template.name))

    def test_dataclass_equality(self) -> None:
        """Verify PromptTemplate equality functions correctly."""
        t1 = PromptTemplate("n", "d", "c", "v", "sys", "usr", [])
        t2 = PromptTemplate("n", "d", "c", "v", "sys", "usr", [])
        t3 = PromptTemplate("diff", "d", "c", "v", "sys", "usr", [])
        self.assertEqual(t1, t2)
        self.assertNotEqual(t1, t3)


if __name__ == "__main__":
    unittest.main()
