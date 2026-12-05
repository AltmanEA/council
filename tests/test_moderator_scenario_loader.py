"""Tests for moderator.scenario.loader.ScenarioLoader (hermetic, no real docs)."""

import os
import tempfile
import unittest
import yaml

from moderator.scenario import ScenarioLoader, ScenarioError, ScenarioNotFound


class TestScenarioLoader(unittest.TestCase):
    """Hermetic tests: every test writes its own YAML fixtures into a temp dir."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.td.cleanup()

    # -- basic loading by id ------------------------------------------------

    def test_load_by_id(self):
        with open(os.path.join(self.td.name, "my-scenario.yaml"), "w") as f:
            yaml.dump(
                {"scenario_id": "my-scenario", "roles": ["architect"], "no_consensus_budget": 3},
                f,
            )
        loader = ScenarioLoader(scenarios_dir=self.td.name)
        result = loader.load("my-scenario")
        self.assertEqual(result["scenario_id"], "my-scenario")
        self.assertIn("roles", result)

    def test_missing_file_raises_not_found(self):
        loader = ScenarioLoader(scenarios_dir=self.td.name)
        with self.assertRaises(ScenarioNotFound):
            loader.load("nonexistent")

    # -- fallback on None / empty -------------------------------------------

    def test_fallback_on_none(self):
        with open(os.path.join(self.td.name, "default-council-session.yaml"), "w") as f:
            yaml.dump(
                {
                    "scenario_id": "the-default-fallback",   # unique field proves which file was loaded
                    "roles": ["designer"],
                    "no_consensus_budget": 1,
                },
                f,
            )
        loader = ScenarioLoader(scenarios_dir=self.td.name)
        result = loader.load(None)
        self.assertEqual(result["scenario_id"], "the-default-fallback")

    def test_fallback_on_empty_string(self):
        with open(os.path.join(self.td.name, "default-council-session.yaml"), "w") as f:
            yaml.dump(
                {
                    "scenario_id": "fallback-from-empty",
                    "roles": ["security"],
                    "no_consensus_budget": 2,
                },
                f,
            )
        loader = ScenarioLoader(scenarios_dir=self.td.name)
        result = loader.load("")
        self.assertEqual(result["scenario_id"], "fallback-from-empty")

    def test_load_default_convenience(self):
        with open(os.path.join(self.td.name, "default-council-session.yaml"), "w") as f:
            yaml.dump(
                {
                    "scenario_id": "def-alternative",
                    "roles": ["architect"],
                    "no_consensus_budget": 0,
                },
                f,
            )
        loader = ScenarioLoader(scenarios_dir=self.td.name)
        result = loader.load_default()
        self.assertEqual(result["scenario_id"], "def-alternative")

    # -- YAML parse error ---------------------------------------------------

    def test_invalid_yaml_raises_scenario_error(self):
        with open(os.path.join(self.td.name, "bad-yaml.yaml"), "w") as f:
            f.write("{{{{invalid yaml ::::}}}")
        loader = ScenarioLoader(scenarios_dir=self.td.name)
        with self.assertRaises(ScenarioError):
            loader.load("bad-yaml")

    # -- roles resolved via display name vs slug ----------------------------

    def test_roles_via_display_names(self):
        with open(os.path.join(self.td.name, "disp.yaml"), "w") as f:
            yaml.dump(
                {
                    "scenario_id": "disp",
                    "roles": ["Architect", "Human-Centric Designer"],
                    "no_consensus_budget": 1,
                },
                f,
            )
        loader = ScenarioLoader(scenarios_dir=self.td.name)
        result = loader.load("disp")
        # Display names are mapped back to slugs
        self.assertEqual(set(result["roles"]), {"architect", "designer"})

    def test_roles_via_slugs(self):
        with open(os.path.join(self.td.name, "slugged.yaml"), "w") as f:
            yaml.dump(
                {
                    "scenario_id": "slugged",
                    "roles": ["security", "operations"],
                    "no_consensus_budget": 2,
                },
                f,
            )
        loader = ScenarioLoader(scenarios_dir=self.td.name)
        result = loader.load("slugged")
        self.assertEqual(set(result["roles"]), {"security", "operations"})
