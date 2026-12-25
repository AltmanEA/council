"""Schema contract tests for subagent rules (slice S1, impl-imp3).

Refs: target-task.md Acceptance criteria п.1; consensus D1/D2 fields.
Anti-reversed-TDD: fields analyst_red_streak / analyst_l1_model / bound_exception
(cycle-state) and model (verdict) are absent today => RED baseline expected.
"""
import json, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HELPERS = REPO / ".agents" / "skills" / "implementation" / "helpers"
CYCLE_SCHEMA = HELPERS / "cycle-state.schema.json"
VERDICT_SCHEMA = HELPERS / "verdict.schema.json"


def load(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


class TestSchemasParse(unittest.TestCase):
    def test_both_schemas_are_valid_json(self):  # (1)
        for p in (CYCLE_SCHEMA, VERDICT_SCHEMA):
            self.assertTrue(p.is_file(), f"schema file missing: {p}")
            load(p)  # raises on invalid JSON


class TestCycleStateSchema(unittest.TestCase):
    def setUp(self):
        self.s = load(CYCLE_SCHEMA)
        self.props = self.s["properties"]

    def test_analyst_red_streak_integer_min_zero(self):  # (2)
        p = self.props.get("analyst_red_streak")
        self.assertIsNotNone(p, "schema field missing: properties.analyst_red_streak")
        self.assertEqual(p["type"], "integer")
        self.assertEqual(p["minimum"], 0)

    def test_analyst_l1_model_allows_string_and_null(self):  # (3)
        p = self.props.get("analyst_l1_model")
        self.assertIsNotNone(p, "schema field missing: properties.analyst_l1_model")
        self.assertIn("string", p["type"])
        self.assertIn("null", p["type"])

    def test_bound_exception_allows_string_and_null(self):  # (4)
        p = self.props.get("bound_exception")
        self.assertIsNotNone(p, "schema field missing: properties.bound_exception")
        self.assertIn("string", p["type"])
        self.assertIn("null", p["type"])

    def test_required_list_unchanged(self):  # (5)
        expected = {"run_id", "iteration", "phase", "status", "fail_count",
                    "progress", "worktree", "session"}
        self.assertEqual(set(self.s["required"]), expected,
                         "required list must stay exactly the original set")


class TestVerdictSchema(unittest.TestCase):
    def setUp(self):
        self.s = load(VERDICT_SCHEMA)
        self.props = self.s["properties"]

    def test_model_field_is_string(self):  # (6)
        p = self.props.get("model")
        self.assertIsNotNone(p, "schema field missing: properties.model")
        self.assertEqual(p["type"], "string")

    def test_required_list_unchanged(self):  # (7)
        expected = ["pass", "progress", "reasons", "next_steps", "critical_blocker"]
        self.assertEqual(self.s["required"], expected,
                         "required list must stay the original order")


if __name__ == "__main__":
    unittest.main()