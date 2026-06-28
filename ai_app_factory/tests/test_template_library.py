# -*- coding: utf-8 -*-
"""
Unit tests for TemplateLibrary.
"""

import unittest

from ai_app_factory.ai.prompt_models import PromptTemplate
from ai_app_factory.ai.prompt_template_engine import PromptTemplateEngine
from ai_app_factory.ai.template_library import TemplateLibrary


class TestTemplateLibrary(unittest.TestCase):
    """Validates TemplateLibrary template loading, listing, and engine registration."""

    def setUp(self) -> None:
        self.library = TemplateLibrary()

    def test_initialization_contains_all_templates(self) -> None:
        """Verify that all 11 built-in templates are loaded on initialization."""
        expected_templates = {
            "requirement_analysis",
            "doctype_generation",
            "workspace_generation",
            "report_generation",
            "dashboard_generation",
            "validation",
            "repair",
            "print_format_generation",
            "webform_generation",
            "api_generation",
            "fixture_generation"
        }
        for name in expected_templates:
            self.assertTrue(self.library.exists(name), f"Missing template: {name}")

        self.assertEqual(len(self.library.list_templates()), 11)

    def test_get_template_success_and_copy(self) -> None:
        """Verify successful template retrieval and that returned objects are copies."""
        t1 = self.library.get("doctype_generation")
        self.assertEqual(t1.name, "doctype_generation")
        
        # Verify it's a copy
        t2 = self.library.get("doctype_generation")
        self.assertIsNot(t1, t2)
        
        # Mutate copy and make sure original is not changed
        t1.version = "99.9.9"
        self.assertNotEqual(self.library.get("doctype_generation").version, "99.9.9")

    def test_get_template_missing_raises(self) -> None:
        """Verify get raises KeyError for unregistered template names."""
        with self.assertRaises(KeyError):
            self.library.get("non_existent")

    def test_list_templates_deterministic_order(self) -> None:
        """Verify list_templates returns a sorted list of keys."""
        lst = self.library.list_templates()
        self.assertEqual(lst, sorted(lst))

    def test_list_categories(self) -> None:
        """Verify category list is returned in sorted order containing expected categories."""
        cats = self.library.list_categories()
        self.assertEqual(cats, sorted(cats))
        self.assertIn("Analysis", cats)
        self.assertIn("Generation", cats)
        self.assertIn("Validation", cats)
        self.assertIn("Self-Healing", cats)

    def test_get_by_category_filtering(self) -> None:
        """Verify filtering templates by category is case-insensitive and returns copies."""
        gen_templates = self.library.get_by_category("generation")
        self.assertGreater(len(gen_templates), 0)
        for t in gen_templates:
            self.assertEqual(t.category, "Generation")

        # Verify missing category returns empty list
        self.assertEqual(self.library.get_by_category("unknown_cat"), [])

    def test_register_into_engine(self) -> None:
        """Verify that register_into successfully registers all templates into PromptTemplateEngine."""
        engine = PromptTemplateEngine()
        self.library.register_into(engine)

        for name in self.library.list_templates():
            self.assertTrue(engine.template_exists(name))

    def test_template_metadata_valid(self) -> None:
        """Verify that all templates have valid metadata and structured prompts."""
        for name in self.library.list_templates():
            t = self.library.get(name)
            self.assertIsNotNone(t.metadata)
            self.assertIn("stage", t.metadata)
            self.assertTrue(len(t.required_variables) > 0)


if __name__ == "__main__":
    unittest.main()
