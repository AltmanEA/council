"""Tests for moderator.orchestrator.transitions — anti-reversed TDD iteration 1."""

import unittest

from moderator.orchestrator.transitions import (
    guard_phase2_ready,
    guard_phase2_blocked,
    guard_phase3_to4,
    guard_phase3_repeat,
    Phase4Decision,
    route_phase4,
    ACTIVE_PHASES,
    TERMINAL_STATES,
    PHASE_STATES,
)


class TestConstants(unittest.TestCase):
    """§Module 1 constants."""

    def test_ACTIVE_PHASES(self):
        self.assertEqual(ACTIVE_PHASES, frozenset({1, 2, 3, 4, 5}))

    def test_TERMINAL_STATES(self):
        self.assertEqual(TERMINAL_STATES, frozenset({"awaiting-operator", "resolved", "failed"}))

    def test_PHASE_STATES_contains_active(self):
        self.assertIn("active", PHASE_STATES)


class TestGuardPhase2Ready(unittest.TestCase):
    """Every branch of guard_phase2_ready."""

    def _roles(self, extraction="parsed"):
        return [{"role_id": "r1", "status": "complete", "extraction": extraction}]

    def test_all_parsed(self):
        self.assertTrue(guard_phase2_ready(["r1"], self._roles()))

    def test_one_missing_extraction(self):
        roles = [
            {"role_id": "r1", "status": "complete", "extraction": "parsed"},
            {"role_id": "r2", "status": "pending", "extraction": "invalid-format"},
        ]
        self.assertFalse(guard_phase2_ready(["r1", "r2"], roles))

    def test_role_absent_from_statuses(self):
        roles = [{"role_id": "r1", "status": "complete", "extraction": "parsed"}]
        self.assertFalse(guard_phase2_ready(["r1", "r_missing"], roles))

    def test_empty_active_roles(self):
        self.assertTrue(guard_phase2_ready([], []))


class TestGuardPhase2Blocked(unittest.TestCase):
    """Each priority path of guard_phase2_blocked."""

    def _make(self, role_id, status="complete", extraction="parsed"):
        return {"role_id": role_id, "status": status, "extraction": extraction}

    def test_information_gap_takes_precedence(self):
        """invalid-format present AND missing core role → 'information-gap'."""
        statuses = [self._make("architect"), self._make("designer", extraction="invalid-format")]
        result = guard_phase2_blocked(["architect", "security"], statuses, ["architect", "security", "designer"])
        self.assertEqual(result, "information-gap")

    def test_information_gap_only(self):
        statuses = [self._make("architect", extraction="invalid-format")]
        result = guard_phase2_blocked(["architect"], statuses, [])
        self.assertEqual(result, "information-gap")

    def test_risk_threshold_breach(self):
        """Missing core role 'security'."""
        statuses = [self._make("architect"), self._make("designer")]
        result = guard_phase2_blocked(
            ["architect", "security", "designer"],
            statuses,
            ["architect", "security", "designer"],
        )
        self.assertEqual(result, "risk-threshold-breach")

    def test_clean_all_passed(self):
        statuses = [self._make("architect"), self._make("security"), self._make("designer")]
        result = guard_phase2_blocked(
            ["architect", "security", "designer"],
            statuses,
            ["architect", "security", "designer"],
        )
        self.assertIsNone(result)


class TestGuardPhase3To4(unittest.TestCase):
    """Boolean table for guard_phase3_to4."""

    def test_true_true(self):
        self.assertTrue(guard_phase3_to4(True, True))

    def test_true_false(self):
        self.assertTrue(guard_phase3_to4(True, False))

    def test_false_false(self):
        self.assertTrue(guard_phase3_to4(False, False))

    def test_false_true(self):
        self.assertFalse(guard_phase3_to4(False, True))


class TestGuardPhase3Repeat(unittest.TestCase):
    """Boolean cases for guard_phase3_repeat."""

    def test_blocked_and_budget(self):
        self.assertTrue(guard_phase3_repeat(True, 5))

    def test_not_blocked(self):
        self.assertFalse(guard_phase3_repeat(False, 5))

    def test_blocked_no_budget(self):
        self.assertFalse(guard_phase3_repeat(True, 0))


class TestRoutePhase4(unittest.TestCase):
    """Every row of the Phase-4 decision table."""

    def _check(self, outcome, budget, esc_reason=None):
        d = route_phase4(outcome, budget, esc_reason)
        self.assertIsInstance(d, Phase4Decision)
        return d

    def test_consensus(self):
        d = self._check("consensus", 3)
        self.assertEqual(d.to_state, 5)
        self.assertEqual(d.kind, "advance")
        self.assertIsNone(d.escalate_reason)
        self.assertFalse(d.decrement)

    def test_conditional(self):
        d = self._check("conditional", 3)
        self.assertEqual(d.to_state, 5)
        self.assertEqual(d.kind, "advance")
        self.assertIsNone(d.escalate_reason)
        self.assertFalse(d.decrement)

    def test_no_consensus_budget_gt_0(self):
        d = self._check("no-consensus", 3)
        self.assertEqual(d.to_state, 3)
        self.assertEqual(d.kind, "repeat")
        self.assertTrue(d.decrement)
        self.assertIsNone(d.escalate_reason)

    def test_no_consensus_budget_zero(self):
        d = self._check("no-consensus", 0)
        self.assertEqual(d.to_state, "awaiting-operator")
        self.assertEqual(d.kind, "escalate")
        self.assertEqual(d.escalate_reason, "information-gap")
        self.assertFalse(d.decrement)

    def test_blocked_escalation_resolvable(self):
        d = self._check("blocked-escalation", 3, "irresolvable-conflict")
        self.assertEqual(d.to_state, "awaiting-operator")
        self.assertEqual(d.kind, "escalate")
        self.assertEqual(d.escalate_reason, "irresolvable-conflict")
        self.assertFalse(d.decrement)

    def test_blocked_escalation_fail_safe(self):
        d = self._check("blocked-escalation", 3, "bogus-not-a-reason")
        self.assertEqual(d.to_state, "awaiting-operator")
        self.assertEqual(d.kind, "escalate")
        self.assertEqual(d.escalate_reason, "information-gap")

    def test_unknown_outcome(self):
        d = self._check("weird", 3)
        self.assertEqual(d.to_state, "awaiting-operator")
        self.assertEqual(d.kind, "escalate")
        self.assertEqual(d.escalate_reason, "information-gap")


if __name__ == "__main__":
    unittest.main()
