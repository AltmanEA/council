"""Tests for moderator.scenario.validation.validate_scenario."""

import unittest

from moderator.scenario import ScenarioError, validate_scenario


class TestMissingRequiredFields(unittest.TestCase):
    """Each missing required field must raise ScenarioError."""

    def test_missing_scenario_id(self):
        with self.assertRaises(ScenarioError):
            validate_scenario({"roles": ["architect"], "no_consensus_budget": 1})

    def test_empty_scenario_id(self):
        with self.assertRaises(ScenarioError):
            validate_scenario({"scenario_id": "", "roles": ["architect"], "no_consensus_budget": 1})

    def test_missing_roles(self):
        with self.assertRaises(ScenarioError):
            validate_scenario({"scenario_id": "x", "no_consensus_budget": 1})

    def test_empty_roles_raises(self):
        # roles list length >= 1 is required (length <= MAX_ROLES already covered separately)
        with self.assertRaises(ScenarioError):
            validate_scenario({"scenario_id": "x", "roles": [], "no_consensus_budget": 1})

    def test_missing_no_consensus_budget(self):
        with self.assertRaises(ScenarioError):
            validate_scenario({"scenario_id": "x", "roles": ["architect"]})


class TestUnknownRole(unittest.TestCase):
    def test_unknown_role_name_raises_val002(self):
        data = {"scenario_id": "bad", "roles": ["phantom-role"], "no_consensus_budget": 1}
        with self.assertRaises(ScenarioError) as ctx:
            validate_scenario(data)
        self.assertEqual(ctx.exception.code, "VAL.002")


class TestMaxRolesExceeded(unittest.TestCase):
    def test_roles_longer_than_max_raises_val006(self):
        six_roles = ["architect", "security", "designer", "operations", "ph", "ps"]
        data = {"scenario_id": "big", "roles": six_roles, "no_consensus_budget": 1}
        with self.assertRaises(ScenarioError) as ctx:
            validate_scenario(data)
        self.assertEqual(ctx.exception.code, "VAL.006")


class TestNoConsensusBudget(unittest.TestCase):
    def test_negative_budget_raises(self):
        data = {"scenario_id": "x", "roles": ["architect"], "no_consensus_budget": -1}
        with self.assertRaises(ScenarioError):
            validate_scenario(data)

    def test_non_int_budget_raises(self):
        data = {"scenario_id": "x", "roles": ["architect"], "no_consensus_budget": 3.5}
        with self.assertRaises(ScenarioError):
            validate_scenario(data)

    def test_string_budget_raises(self):
        data = {"scenario_id": "x", "roles": ["architect"], "no_consensus_budget": "five"}
        with self.assertRaises(ScenarioError):
            validate_scenario(data)

    def test_zero_budget_ok(self):
        data = {"scenario_id": "x", "roles": ["architect"], "no_consensus_budget": 0}
        validate_scenario(data)   # should not raise

    def test_positive_int_budget_ok(self):
        data = {"scenario_id": "x", "roles": ["architect"], "no_consensus_budget": 42}
        validate_scenario(data)


class TestUnknownTopLevelKeys(unittest.TestCase):
    """Extra top-level keys must be permitted, not rejected."""

    def test_extra_keys_permitted(self):
        data = {
            "scenario_id": "ok",
            "roles": ["architect"],
            "no_consensus_budget": 2,
            "metadata": {"author": "test"},
            "output": {"format": "json"},
            "round_timeout_minutes": 30,
            "some_arbitrary_key": [1, 2, 3],
        }
        validate_scenario(data)   # should not raise


class TestOptionalKeyTypes(unittest.TestCase):
    def test_role_activation_must_be_dict(self):
        data = {
            "scenario_id": "x",
            "roles": ["architect"],
            "no_consensus_budget": 1,
            "role_activation": "not-a-dict",
        }
        with self.assertRaises(ScenarioError):
            validate_scenario(data)

    def test_protocol_must_be_dict(self):
        data = {
            "scenario_id": "x",
            "roles": ["architect"],
            "no_consensus_budget": 1,
            "protocol": "not-a-dict",
        }
        with self.assertRaises(ScenarioError):
            validate_scenario(data)

    def test_safety_must_be_dict(self):
        data = {
            "scenario_id": "x",
            "roles": ["architect"],
            "no_consensus_budget": 1,
            "safety": "not-a-dict",
        }
        with self.assertRaises(ScenarioError):
            validate_scenario(data)

    def test_version_name_description_must_be_str(self):
        data = {
            "scenario_id": "x",
            "roles": ["architect"],
            "no_consensus_budget": 1,
            "version": 123,
        }
        with self.assertRaises(ScenarioError):
            validate_scenario(data)


class TestValidMinimum(unittest.TestCase):
    def test_minimal_valid_scenario(self):
        data = {"scenario_id": "min", "roles": ["architect"], "no_consensus_budget": 0}
        validate_scenario(data)   # must not raise
