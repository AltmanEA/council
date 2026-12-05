"""Tests for moderator.scenario.registry constants."""

import unittest

# All registry names are imported through the package; they will fail until
# implementation exists — that is the expected red baseline.
from moderator.scenario import (
    CORE_ROLES,
    EXTENDED_ROLES,
    ALL_REGISTRY,
    ROLE_DISPLAY,
    MAX_ROLES,
    DEFAULT_FULL_CORE,
    is_core,
    is_registered,
)


class TestCoreRoles(unittest.TestCase):
    def test_core_roles_tuple(self):
        self.assertEqual(CORE_ROLES, ("architect", "security", "designer"))

    def test_core_roles_type(self):
        self.assertIsInstance(CORE_ROLES, tuple)


class TestExtendedRoles(unittest.TestCase):
    def test_extended_roles_tuple(self):
        self.assertEqual(EXTENDED_ROLES, ("operations",))

    def test_extended_roles_type(self):
        self.assertIsInstance(EXTENDED_ROLES, tuple)


class TestAllRegistry(unittest.TestCase):
    def test_contains_all_four(self):
        expected = frozenset(("architect", "security", "designer", "operations"))
        self.assertEqual(ALL_REGISTRY, expected)

    def test_is_frozenset(self):
        self.assertIsInstance(ALL_REGISTRY, frozenset)

    def test_union_of_core_and_extended(self):
        combined = frozenset(CORE_ROLES) | frozenset(EXTENDED_ROLES)
        self.assertEqual(ALL_REGISTRY, combined)


class TestRoleDisplay(unittest.TestCase):
    def test_display_for_architect(self):
        self.assertEqual(ROLE_DISPLAY["architect"], "Architect")

    def test_display_for_security(self):
        self.assertEqual(ROLE_DISPLAY["security"], "Reliability & Security Specialist")

    def test_display_for_designer(self):
        self.assertEqual(ROLE_DISPLAY["designer"], "Human-Centric Designer")

    def test_display_for_operations(self):
        self.assertEqual(ROLE_DISPLAY["operations"], "Operations Engineer")

    def test_display_has_all_slugs(self):
        for slug in ("architect", "security", "designer", "operations"):
            self.assertIn(slug, ROLE_DISPLAY)

    def test_display_keys_match_registry(self):
        self.assertEqual(set(ROLE_DISPLAY.keys()), ALL_REGISTRY)


class TestMaxRoles(unittest.TestCase):
    def test_max_roles_value(self):
        self.assertEqual(MAX_ROLES, 5)

    def test_max_roles_int(self):
        self.assertIsInstance(MAX_ROLES, int)


class TestDefaultFullCore(unittest.TestCase):
    def test_default_full_core_equals_core(self):
        self.assertIs(DEFAULT_FULL_CORE, CORE_ROLES)

    def test_default_full_core_content(self):
        self.assertEqual(DEFAULT_FULL_CORE, ("architect", "security", "designer"))


class TestIsCore(unittest.TestCase):
    def test_core_slugs_return_true(self):
        for slug in ("architect", "security", "designer"):
            with self.subTest(slug=slug):
                self.assertTrue(is_core(slug))

    def test_extended_slug_returns_false(self):
        self.assertFalse(is_core("operations"))

    def test_unknown_slug_returns_false(self):
        self.assertFalse(is_core("unknown"))


class TestIsRegistered(unittest.TestCase):
    def test_all_registry_slugs_return_true(self):
        for slug in ("architect", "security", "designer", "operations"):
            with self.subTest(slug=slug):
                self.assertTrue(is_registered(slug))

    def test_unknown_slug_returns_false(self):
        self.assertFalse(is_registered("phantom"))
