"""Tests for moderator.orchestrator (Moderator + FakeStore) — anti-reversed TDD iteration 1."""

import unittest

from moderator.orchestrator import Moderator, FakeStore


# ---------------------------------------------------------------------------
# Test helpers matching the spec contract
# ---------------------------------------------------------------------------

CORE = ["architect", "security", "designer"]


def _agree(role_id):
    return {"role_id": role_id, "status": "agree"}


def _concerns(role_id):
    return {"role_id": role_id, "status": "concerns"}


def _blocked_scope(role_id):
    return {"role_id": role_id, "status": "blocked-in-scope"}


def _blocked_esc(role_id, reason="irresolvable-conflict"):
    return {"role_id": role_id, "status": "blocked-escalation", "escalation_reason": reason}


def _mkstore(**manifest_extra):
    base = {
        "session_id": "sess-r",
        "mode": "session",
        "current_phase": 2,
        "phase_state": "active",
        "no_consensus_budget": 3,
        "pending_operator_action": None,
    }
    store = FakeStore()
    store.create_session({**base, **manifest_extra})
    return store


# ===========================================================================
# TestAdvanceAfterTask
# ===========================================================================

class TestAdvanceAfterTask(unittest.TestCase):
    """§Module 5 – advance_after_task transitions and escalations."""

    def test_clean(self):
        m = Moderator(_mkstore(), core_roles=CORE)
        roles_statuses = [{"role_id": r_, "status": "agree", "extraction": "parsed"} for r_ in CORE]
        r = m.advance_after_task(roles_statuses)
        self.assertEqual(r["to_state"], 3)

    def test_invalid_format(self):
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        roles_statuses = [
            {"role_id": r_, "status": "agree", "extraction": "parsed"} for r_ in CORE
        ]
        # Inject one invalid-format entry into role_statuses
        roles_statuses[0]["extraction"] = "invalid-format"
        r = m.advance_after_task(roles_statuses)
        self.assertEqual(r["to_state"], "awaiting-operator")
        self.assertEqual(r["reason"], "information-gap")
        # Verify escalation.opened event exists
        events = store.read_events_list()
        esc_opened = [ev for ev in events if ev.get("event_type") == "escalation.opened"]
        self.assertTrue(len(esc_opened) > 0)
        self.assertEqual(store.read_manifest()["phase_state"], "awaiting-operator")
        self.assertIsNotNone(store.read_open_escalation())
        manifest_pending = store.read_manifest().get("pending_operator_action")
        self.assertIsNotNone(manifest_pending)

    def test_missing_core_role(self):
        store = _mkstore()
        m = Moderator(store, core_roles=["architect", "security"])  # designer missing from active roles but CORE says all three needed... Actually: check the logic.
        # Per guard_phase2_blocked: a role in core_roles not present among statuses' role_id → risk-threshold-breach
        # Here we pass only architect and security statuses, and CORE=["architect","security"] — all present → clean actually
        # Need to test the real case from task description: missing "security" from statuses
        m2 = Moderator(store, core_roles=CORE)  # CORE = [architect, security, designer]
        roles_statuses = [
            {"role_id": "architect", "status": "agree", "extraction": "parsed"},
            {"role_id": "designer", "status": "agree", "extraction": "parsed"},
            # security is MISSING from statuses
        ]
        r = m2.advance_after_task(roles_statuses)
        self.assertEqual(r["to_state"], "awaiting-operator")
        self.assertEqual(r["reason"], "risk-threshold-breach")


# ===========================================================================
# TestCheckConsensus
# ===========================================================================

class TestCheckConsensus(unittest.TestCase):
    """§Module 5 – check_consensus routes verdict via route_phase4."""

    def _make_statuses(self, *statuses_with_ids):
        """Helper: build list of status dicts from pairs like ('architect', 'agree')."""
        return [{"role_id": rid, "status": st} for rid, st in statuses_with_ids]

    def test_all_agree(self):
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        roles_statuses = self._make_statuses(
            ("architect", "agree"),
            ("security", "agree"),
            ("designer", "agree"),
        )
        r = m.check_consensus(roles_statuses)
        self.assertEqual(r["to_state"], 5)

    def test_one_concerns(self):
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        roles_statuses = self._make_statuses(
            ("architect", "agree"),
            ("security", "concerns"),
            ("designer", "agree"),
        )
        r = m.check_consensus(roles_statuses)
        # conditional → advance → 5
        self.assertEqual(r["to_state"], 5)

    def test_blocked_in_scope_decrements(self):
        store = _mkstore(no_consensus_budget=3)
        m = Moderator(store, core_roles=CORE)
        roles_statuses = self._make_statuses(
            ("architect", "agree"),
            ("security", "agree"),
            ("designer", "blocked-in-scope"),
        )
        r = m.check_consensus(roles_statuses)
        self.assertEqual(r["to_state"], 3)
        self.assertTrue(r.get("decremented"))
        self.assertEqual(store.read_manifest()["no_consensus_budget"], 2)

    def test_blocked_in_scope_budget_zero(self):
        store = _mkstore(no_consensus_budget=0)
        m = Moderator(store, core_roles=CORE)
        roles_statuses = self._make_statuses(
            ("architect", "agree"),
            ("security", "agree"),
            ("designer", "blocked-in-scope"),
        )
        r = m.check_consensus(roles_statuses)
        self.assertEqual(r["to_state"], "awaiting-operator")
        self.assertEqual(r["reason"], "information-gap")
        events = store.read_events_list()
        esc_opened = [ev for ev in events if ev.get("event_type") == "escalation.opened"]
        self.assertTrue(len(esc_opened) > 0)

    def test_blocked_escalation(self):
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        roles_statuses = self._make_statuses(
            ("architect", "agree"),
            ("security", "agree"),
            ("designer", "blocked-escalation"),
        )
        # Add escalation_reason directly since _blocked_esc helper uses it
        roles_statuses[2]["escalation_reason"] = "irresolvable-conflict"
        r = m.check_consensus(roles_statuses)
        self.assertEqual(r["to_state"], "awaiting-operator")
        self.assertEqual(r["reason"], "irresolvable-conflict")

    def test_empty_statuses_with_core_roles(self):
        """Empty status list with core_roles present → evaluate_consensus gives
        blocked-escalation/risk-threshold-breach → awaiting-operator."""
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        r = m.check_consensus([])
        self.assertEqual(r["to_state"], "awaiting-operator")
        self.assertEqual(r["reason"], "risk-threshold-breach")


# ===========================================================================
# TestStatusAndRecover
# ===========================================================================

class TestStatusAndRecover(unittest.TestCase):
    """§Module 5 – status (projection) and recover."""

    def test_status_last_event(self):
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        store.emit({"event_id": "e1"})
        store.emit({"event_id": "e2"})
        status_result = m.status()
        self.assertEqual(status_result["last_event_id"], "e2")

    def test_status_changed_since_last_view(self):
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        store.emit({"event_id": "e1"})
        store.emit({"event_id": "e2"})
        changed = m.status(last_event_id="e1")["changed_since_last_view"]
        self.assertEqual(len(changed), 1)
        self.assertEqual(changed[0]["event_id"], "e2")

    def test_recover_resume_phase(self):
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        result = m.recover()
        self.assertEqual(result.resume_phase, 2)
        self.assertFalse(result.failed)


# ===========================================================================
# TestEscalateConvenience
# ===========================================================================

class TestEscalateConvenience(unittest.TestCase):
    """§Module 5 – escalate convenience method."""

    def test_escalate_returns_record(self):
        store = _mkstore()
        m = Moderator(store, core_roles=CORE)
        r = m.escalate(
            reason="information-gap",
            blocker="need X",
            resume_phase=3,
            operator_request="answer Q",
        )
        self.assertEqual(r["reason"], "information-gap")
        self.assertEqual(r["blocker"], "need X")
        self.assertEqual(r["resume_phase"], 3)
        self.assertIsNotNone(store.read_open_escalation())
        events = store.read_events_list()
        esc_opened = [ev for ev in events if ev.get("event_type") == "escalation.opened"]
        self.assertTrue(len(esc_opened) > 0)


if __name__ == "__main__":
    unittest.main()
