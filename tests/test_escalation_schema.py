"""Schema contract tests for IMP-4 escalation (slice S1, impl-imp4-escalation).

Refs: target-task.md Acceptance criteria п.1; consensus D1 verbatim field names.
RED baseline expected: escalation object/timeout_seconds/review_rework_streak absent, phase has "escalated".
"""
import json, unittest
from pathlib import Path

HELPERS = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "implementation" / "helpers"
CYCLE_SCHEMA = HELPERS / "cycle-state.schema.json"
VERDICT_SCHEMA = HELPERS / "verdict.schema.json"
ESCALATION_FIELDS = {"state", "raised_at", "delivered_at", "channel", "payload_sha256",
                     "message_id", "attempts", "recipient", "outcome", "outcome_at",
                     "outcome_defaulted", "outcome_verbatim_path", "skill_version"}
NULLABLE_STRINGS = ("delivered_at", "payload_sha256", "message_id", "outcome_at", "outcome_verbatim_path")

def load(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)

def types_of(p):
    t = p.get("type")
    return set(t) if isinstance(t, list) else ({t} if t else set())

class TestSchemasParse(unittest.TestCase):
    def test_both_schemas_are_valid_json(self):  # (14)
        for p in (CYCLE_SCHEMA, VERDICT_SCHEMA):
            self.assertTrue(p.is_file(), f"schema file missing: {p}")
            load(p)  # raises on invalid JSON

class TestCycleStateSchema(unittest.TestCase):
    def setUp(self):
        self.s = load(CYCLE_SCHEMA)
        self.props = self.s["properties"]
    def field(self, name):
        p = self.props.get(name)
        self.assertIsNotNone(p, f"schema field missing: properties.{name}")
        return p
    def esc(self, name):
        esc = self.field("escalation")
        self.assertIn("object", types_of(esc), "escalation.type must allow object")
        props = esc.get("properties")
        self.assertIsNotNone(props, "escalation.properties missing")
        p = props.get(name)
        self.assertIsNotNone(p, f"escalation.properties.{name} missing")
        return p
    def test_phase_enum_drops_escalated_keeps_legacy(self):  # (1)
        e = self.field("phase").get("enum")
        self.assertIsNotNone(e, "phase.enum missing")
        self.assertNotIn("escalated", e, 'phase enum must no longer contain "escalated"')
        for v in ("pre-gate", "write-code", "merge", "done"):
            self.assertIn(v, e, f"phase enum must keep legacy value {v}")
    def test_status_enum_keeps_escalated(self):  # (2)
        e = self.field("status").get("enum")
        self.assertIsNotNone(e, "status.enum missing")
        self.assertIn("escalated", e, 'status enum must keep "escalated"')
    def test_timeout_seconds_is_number(self):  # (3)
        self.assertEqual(self.field("timeout_seconds").get("type"), "number", "timeout_seconds.type must be number")
    def test_review_rework_streak_integer_min_zero(self):  # (4)
        p = self.field("review_rework_streak")
        self.assertEqual(p.get("type"), "integer", "review_rework_streak.type must be integer")
        self.assertEqual(p.get("minimum"), 0, "review_rework_streak.minimum must be 0")
    def test_escalation_is_nullable_object(self):  # (5)
        t = types_of(self.field("escalation"))
        self.assertIn("object", t, "escalation.type must allow object")
        self.assertIn("null", t, "escalation must be nullable")
    def test_escalation_properties_exactly_13_verbatim_fields(self):  # (6)
        props = self.field("escalation").get("properties")
        self.assertIsNotNone(props, "escalation.properties missing")
        self.assertEqual(set(props), ESCALATION_FIELDS, "escalation.properties must be exactly the 13 D1 verbatim fields")
    def test_escalation_state_enum(self):  # (7)
        self.assertEqual(self.esc("state").get("enum"), ["pending", "delivered", "answered"], "state enum mismatch")
    def test_escalation_channel_enum(self):  # (8)
        self.assertEqual(self.esc("channel").get("enum"), ["aside", "in-chat", None], "channel enum mismatch")
    def test_escalation_outcome_closed_enum(self):  # (9)
        e = self.esc("outcome").get("enum")
        self.assertIsNotNone(e, "escalation.properties.outcome.enum missing")
        self.assertEqual(set(e), {"fix_by_steps", "confirm_zero", "defer", "close_as_is", "rescope", None}, "outcome must be the closed 5-value enum + null")
    def test_escalation_attempts_recipient_defaulted(self):  # (10)
        a = self.esc("attempts")
        self.assertEqual((a.get("type"), a.get("minimum")), ("integer", 0), "attempts must be integer >= 0")
        self.assertEqual(self.esc("recipient").get("const"), "current-environment-operator", "recipient const mismatch")
        self.assertEqual(self.esc("outcome_defaulted").get("type"), "boolean", "outcome_defaulted.type must be boolean")
    def test_escalation_string_field_types(self):  # (11)
        for name in ("raised_at", "skill_version"):
            self.assertEqual(self.esc(name).get("type"), "string", f"escalation.properties.{name} must be string")
        for name in NULLABLE_STRINGS:
            p = self.esc(name)
            self.assertTrue("null" in types_of(p) or None in (p.get("enum") or []), f"escalation.properties.{name} must allow null")
    def test_required_list_unchanged_legacy_valid(self):  # (12)
        expected = ["run_id", "iteration", "phase", "status", "fail_count", "progress", "worktree", "session"]
        self.assertEqual(self.s["required"], expected, "required must stay exactly this list (escalation NOT required)")
    def test_stop_reason_enum_additive_contract_missing(self):  # (13)
        e = self.field("stop_reason").get("enum")
        self.assertIsNotNone(e, "stop_reason.enum missing")
        self.assertEqual(set(e), {"TIMEOUT", "GOVERNANCE", "MAX_ITERATIONS", "CRITICAL_BLOCKER",
                                  "REVIEW_REWORK_EXHAUSTED", "HOST_RULES_INVALID",
                                  "CONTRACT_MISSING", None},
                         "stop_reason enum = original 6 values + additive CONTRACT_MISSING + null")

if __name__ == "__main__":
    unittest.main()