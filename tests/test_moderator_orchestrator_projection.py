"""Tests for moderator.orchestrator.projection — anti-reversed TDD iteration 1."""

import unittest

from moderator.orchestrator.projection import project


# ---------------------------------------------------------------------------
# Local mini-fake (no runtime import needed)
# ---------------------------------------------------------------------------

class _ProjStore:
    """Minimal in-memory store implementing the projection surface."""

    def __init__(self, manifest=None, events=None, open_esc=None):
        self._manifest = manifest
        self._events = events or []
        self._open_esc = open_esc

    def read_manifest(self):
        return self._manifest

    def read_events_list(self):
        return self._events

    def read_open_escalation(self):
        return self._open_esc


# ===========================================================================
# test_returns_exact_ten_keys
# ===========================================================================

class TestProjectionKeys(unittest.TestCase):
    """§Module 4 – EXACTLY 10 keys."""

    def test_returns_exact_ten_keys(self):
        manifest = {
            "session_id": "sess-a",
            "mode": "session",
            "current_phase": 3,
            "phase_state": "active",
            "pending_operator_action": None,
            "artifacts": {"phase-1": "phase-1.json"},
        }
        store = _ProjStore(manifest=manifest, events=[], open_esc=None)
        result = project(store)
        expected_keys = {
            "session_id", "mode", "current_phase", "phase_state",
            "pending_operator_action", "escalation_id", "resume_phase",
            "last_event_id", "changed_since_last_view", "artifacts",
        }
        self.assertEqual(set(result.keys()), expected_keys)
        # Values from manifest/events/escalation
        self.assertEqual(result["session_id"], "sess-a")
        self.assertEqual(result["current_phase"], 3)
        self.assertIsNone(result["escalation_id"])
        self.assertIsNone(result["resume_phase"])
        self.assertIsNone(result["last_event_id"])
        self.assertEqual(result["changed_since_last_view"], [])
        self.assertEqual(result["artifacts"], manifest["artifacts"])


# ===========================================================================
# test_open_escalation_fields
# ===========================================================================

class TestOpenEscalationFields(unittest.TestCase):
    """§Module 4 – extraction from open escalation record."""

    def test_open_escalation_fields(self):
        manifest = {
            "session_id": "sess-a",
            "mode": "session",
            "current_phase": 3,
            "phase_state": "active",
            "pending_operator_action": "decision needed",
            "artifacts": {},
        }
        open_esc = {
            "escalation_id": "esc-1",
            "resume_phase": 2,
            "resolution": {"state": "pending"},
        }
        store = _ProjStore(manifest=manifest, events=[], open_esc=open_esc)
        result = project(store)
        self.assertEqual(result["escalation_id"], "esc-1")
        self.assertEqual(result["resume_phase"], 2)
        self.assertEqual(result["pending_operator_action"], "decision needed")


# ===========================================================================
# test_last_event_and_changed
# ===========================================================================

class TestLastEventAndChanged(unittest.TestCase):
    """§Module 4 – last_event_id, changed_since_last_view slicing."""

    def _make_event(self, eid):
        return {"event_id": eid, "data": f"payload-{eid}"}

    def test_last_event_id(self):
        events = [
            self._make_event("e1"),
            self._make_event("e2"),
            self._make_event("e3"),
        ]
        store = _ProjStore(manifest={}, events=events, open_esc=None)
        result = project(store)
        self.assertEqual(result["last_event_id"], "e3")

    def test_changed_since_last_view_after_e1(self):
        events = [
            self._make_event("e1"),
            self._make_event("e2"),
            self._make_event("e3"),
        ]
        store = _ProjStore(manifest={}, events=events, open_esc=None)
        result = project(store, last_event_id="e1")
        changed_ids = [ev["event_id"] for ev in result["changed_since_last_view"]]
        self.assertEqual(changed_ids, ["e2", "e3"])

    def test_changed_since_last_view_no_last_event(self):
        events = [
            self._make_event("e1"),
            self._make_event("e2"),
            self._make_event("e3"),
        ]
        store = _ProjStore(manifest={}, events=events, open_esc=None)
        result = project(store, last_event_id=None)
        changed_ids = [ev["event_id"] for ev in result["changed_since_last_view"]]
        self.assertEqual(changed_ids, ["e1", "e2", "e3"])

    def test_changed_since_last_view_unknown_event(self):
        events = [
            self._make_event("e1"),
            self._make_event("e2"),
            self._make_event("e3"),
        ]
        store = _ProjStore(manifest={}, events=events, open_esc=None)
        result = project(store, last_event_id="unknown")
        changed_ids = [ev["event_id"] for ev in result["changed_since_last_view"]]
        self.assertEqual(changed_ids, ["e1", "e2", "e3"])


# ===========================================================================
# test_missing_manifest_no_raise
# ===========================================================================

class TestMissingManifest(unittest.TestCase):
    """§Module 4 – missing manifest → no raise, where-fields are None."""

    def test_missing_manifest_no_raise(self):
        store = _ProjStore(manifest=None, events=[], open_esc=None)
        result = project(store)
        self.assertIsNone(result["session_id"])
        self.assertIsNone(result["current_phase"])
        self.assertEqual(result["artifacts"], {})


if __name__ == "__main__":
    unittest.main()
