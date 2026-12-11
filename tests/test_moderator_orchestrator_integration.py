"""Integration tests for ``moderator.persistence.session.SessionStore`` used through
the ``Moderator`` orchestrator over a REAL disk filesystem.

Groups:
  (a) TestStoreSurface — hasattr + basic round-trip for each of the 11 surface
      methods (read_manifest, set_manifest, mark_failed, set_awaiting,
      write_phase, emit, read_events_list, write_escalation, read_escalation,
      read_open_escalation, update_escalation).
  (b) TestModeratorEndToEnd — Moderator(store, core_roles) end-to-end flows:
      advance_after_task, check_consensus, escalation opening on disk.
  (c) TestDrillC3NeverRaise — crash-recovery regression proof-gate after
      hash-chain breakage.

Every test uses a real tempfile.TemporaryDirectory and a real
SessionStore instance (not FakeStore).

Note: many methods referenced here may not yet be implemented on
SessionStore; if they raise AttributeError/ImportError that is correct
anti-reversed-TDD baseline behaviour.
"""
import unittest
import os
import json
import tempfile


# ── Preflight isolation (identical pattern to test_moderator_persistence_session.py) ──

import moderator.persistence.session as _sessmod
from moderator.persistence.preflight import PreFlight as _PF_OK
_sessmod._check_local = lambda path, **_kw: _PF_OK(ok=True, fstype="ext4")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_store(root, sid, clock_val="2026-12-04T00:00:00Z"):
    """Helper: create a SessionStore with an injectable monotonic clock."""
    from moderator.persistence.session import SessionStore
    counter = [0]

    def clock():
        counter[0] += 1
        return f"{clock_val[:-1]}{counter[0]:03d}Z"

    return SessionStore(root, sid, clock=clock), clock_val


BASE_MANIFEST = {
    "mode": "session",
    "scenario_id": "sc-integration",
    "task_ref": "target-task.md",
    "excluded_core_roles": [],
    "no_consensus_budget": 3,
    "phase_state": "active",
    "active_roles": ["architect", "security", "designer"],
    "pending_operator_action": None,
    "configuration_source": "auto_generated",
    "role_agent_config": {},
    "artifacts": {},
}


def _ev(etype, phase, sid, eid):
    """Build a minimal valid event dict.

    ``event_type`` defaults to ``session.phase-changed`` which is a valid enum value.
    """
    return {
        "schema_version": 1,
        "event_id": eid,
        "event_type": etype,
        "emitted_at": "2026-12-04T00:01:00Z",
        "session_id": sid,
        "phase_id": phase,
        "actor": {"kind": "system", "id": "itest"},
        "severity": "info",
        "payload": {},
    }


def _complete_phases(store, root, sid, phases):
    """Write full event-converts for each phase number in *phases*.

    Each call writes one phase-N.json, updates manifest, and appends two events.
    """
    for n in phases:
        pf = {
            "schema_version": 1,
            "phase_id": n,
            "status": "complete",
            "artifacts": [],
            "updated_at": f"2026-12-04T00:{n:02d}:00Z",
        }
        ev1 = _ev("session.phase-changed", n, sid, f"evt-{n}-start")
        ev2 = _ev("session.phase-changed", n, sid, f"evt-{n}-end")
        store.complete_phase(pf, [ev1, ev2])

    # Small delay so clock produces distinct timestamps
    return pf


class TestStoreSurface(unittest.TestCase):
    """hasattr + round-trip assertions for every method on the persistence surface."""

    @classmethod
    def setUpClass(cls):
        # Collect method names once; every test asserts presence.
        from moderator.persistence.session import SessionStore
        _METHOD_NAMES = [
            "read_manifest",
            "set_manifest",
            "mark_failed",
            "set_awaiting",
            "write_phase",
            "emit",
            "read_events_list",
            "write_escalation",
            "read_escalation",
            "read_open_escalation",
            "update_escalation",
        ]
        cls._surface_methods = []
        for name in _METHOD_NAMES:
            assert hasattr(SessionStore, name), f"SessionStore missing method: {name}"
            cls._surface_methods.append(name)

    def _prepare(self):
        """Return (store, root, sid) ready for testing."""
        root = tempfile.mkdtemp()
        sid = "sess-surface-test"
        store, _ = _make_store(root, sid)
        store.create_session(BASE_MANIFEST)
        return store, root, sid

    # ── Manifest methods ────────────────────────────────────────────────

    def test_read_manifest_returns_dict(self):
        store, _, _ = self._prepare()
        result = store.read_manifest()
        self.assertIsInstance(result, dict)
        self.assertIn("session_id", result)
        self.assertEqual(result["session_id"], "sess-surface-test")

    def test_read_manifest_new_store_is_none(self):
        from moderator.persistence.session import SessionStore
        root = tempfile.mkdtemp()
        store = SessionStore(root, "sess-nomake", clock=lambda: "")
        result = store.read_manifest()
        self.assertIsNone(result)

    def test_set_manifest_roundtrip(self):
        store, _, _ = self._prepare()
        store.set_manifest(phase_state="x")
        self.assertEqual(store.read_manifest()["phase_state"], "x")

    # ── State transitions ───────────────────────────────────────────────

    def test_mark_failed_sets_failed_state(self):
        store, _, _ = self._prepare()
        store.mark_failed()
        self.assertEqual(store.read_manifest()["phase_state"], "failed")

    def test_set_awaiting_sets_awaiting_state_and_request(self):
        store, _, _ = self._prepare()
        record = {"operator_request": "do it"}
        store.set_awaiting(record)
        manifest = store.read_manifest()
        self.assertEqual(manifest["phase_state"], "awaiting-operator")
        self.assertEqual(manifest["pending_operator_action"], "do it")

    # ── Phase / event methods ───────────────────────────────────────────

    def test_write_phase_creates_file(self):
        store, _, sid = self._prepare()
        pf = {"schema_version": 1, "phase_id": 2, "status": "complete",
              "artifacts": [], "updated_at": "2026-12-04T00:02:00Z"}
        store.write_phase(pf)
        phase_path = os.path.join(store.directory, "phase-2.json")
        self.assertTrue(os.path.exists(phase_path))

    def test_emit_and_read_events(self):
        store, _, sid = self._prepare()
        evt = _ev("session.phase-changed", 1, sid, "evt-surf-e1")
        store.emit(evt)
        events = store.read_events_list()
        self.assertTrue(len(events) >= 1)
        found = False
        for e in events:
            if e.get("event_id") == "evt-surf-e1":
                self.assertEqual(e["event_type"], "session.phase-changed")
                found = True
                break
        self.assertTrue(found, "event not found in read_events_list")

    # ── Escalation methods ──────────────────────────────────────────────

    def test_write_read_escalation_roundtrip(self):
        from moderator.orchestrator.escalation import build_escalation_record
        store, _, sid = self._prepare()
        esc_id = "esc-surface-001"
        rec = build_escalation_record(
            session_id=sid,
            escalation_id=esc_id,
            reason="information-gap",
            resume_phase=2,
            blocker="test-blocker-for-roundtrip",
            raised_by_system="sys-test",
            operator_request="resolve",
        )
        returned = store.write_escalation(rec)
        self.assertIsNotNone(returned)
        self.assertEqual(returned["escalation_id"], esc_id)
        self.assertEqual(returned["resolution"]["state"], "pending")

        readback = store.read_escalation(esc_id)
        self.assertIsNotNone(readback)
        self.assertEqual(readback["escalation_id"], esc_id)
        self.assertEqual(readback["reason"], "information-gap")

    def test_read_open_escalation_pending(self):
        from moderator.orchestrator.escalation import build_escalation_record
        store, _, sid = self._prepare()
        esc_id = "esc-open-pending"
        rec = build_escalation_record(
            session_id=sid,
            escalation_id=esc_id,
            reason="risk-threshold-breach",
            resume_phase=3,
            blocker="blocked-by-risk",
            raised_by_role="architect",
            operator_request="approve risk",
        )
        store.write_escalation(rec)
        open_esc = store.read_open_escalation()
        self.assertIsNotNone(open_esc)
        self.assertEqual(open_esc["escalation_id"], esc_id)
        self.assertEqual(open_esc["resolution"]["state"], "pending")

    def test_update_escalation_closes_open(self):
        from moderator.orchestrator.escalation import build_escalation_record
        store, _, sid = self._prepare()
        esc_id = "esc-update-close"
        rec = build_escalation_record(
            session_id=sid,
            escalation_id=esc_id,
            reason="irresolvable-conflict",
            resume_phase=2,
            blocker="conflicting designs",
            raised_by_system="sys-design",
            operator_request="choose design",
        )
        store.write_escalation(rec)
        # Before update, should be open
        self.assertIsNotNone(store.read_open_escalation())

        # Update resolution state to accepted
        rec["resolution"] = {
            "state": "accepted",
            "note": None,
            "operator_id": "op-1",
            "resolved_at": "2026-12-04T00:05:00Z",
        }
        store.update_escalation(rec)

        # After update, must no longer appear as open
        self.assertIsNone(store.read_open_escalation())

    def test_read_escalation_missing_returns_none(self):
        store, _, _ = self._prepare()
        result = store.read_escalation("esc-does-not-exist")
        self.assertIsNone(result)


class TestModeratorEndToEnd(unittest.TestCase):
    """Real SessionStore + Moderator orchestration end-to-end tests.

    NO skipTest guards: missing surface methods must fail these tests loudly
    (anti-reversed-TDD), never silently skip.
    """

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.sid = "sess-int-1"
        manifest = dict(BASE_MANIFEST)
        manifest["session_id"] = self.sid
        manifest["current_phase"] = 2
        manifest["phase_state"] = "active"
        manifest["pending_operator_action"] = None

        from moderator.persistence.session import SessionStore
        counter = [0]

        def clock():
            counter[0] += 1
            return f"2026-12-04T00:00:{counter[0]:02d}Z"

        self.store = SessionStore(self.root, self.sid, clock=clock)
        self.store.create_session(manifest)

        self.core_roles = ["architect", "security", "designer"]

        from moderator.orchestrator.runtime import Moderator
        self.moderator = Moderator(self.store, core_roles=self.core_roles)

    def _all_agree(self):
        return [{"role_id": r, "status": "agree", "extraction": "parsed"}
                for r in self.core_roles]

    def test_advance_clean(self):
        """When all core roles agree with parsed extraction → to_state == 3."""
        result = self.moderator.advance_after_task(self._all_agree())
        self.assertEqual(result["to_state"], 3)

    def test_consensus_advances(self):
        """All-agree consensus → to_state == 5 (terminal)."""
        status_in = [{"role_id": r, "status": "agree"} for r in self.core_roles]
        result = self.moderator.check_consensus(status_in)
        self.assertEqual(result["to_state"], 5)

    def test_consensus_repeat_decrements(self):
        """Second check_consensus with all blocked-in-scope repeats to state 3
        and decrements no_consensus_budget by 1."""
        first_result = self.moderator.check_consensus(
            [{"role_id": r, "status": "agree"} for r in self.core_roles]
        )
        self.assertEqual(first_result["to_state"], 5)

        second_result = self.moderator.check_consensus(
            [{"role_id": r, "status": "blocked-in-scope"} for r in self.core_roles]
        )
        self.assertEqual(second_result["to_state"], 3)
        self.assertTrue(second_result.get("decremented", False))

        manifest = self.store.read_manifest()
        self.assertEqual(manifest["no_consensus_budget"], 2)  # 3 - 1

    def test_escalation_opens_on_disk(self):
        """Consensus with blocked-escalation opens escalation on disk and
        sets phase_state to awaiting-operator."""
        statuses = [
            {"role_id": "architect", "status": "agree"},
            {"role_id": "security", "status": "agree"},
            {"role_id": "designer", "status": "blocked-escalation",
             "escalation_reason": "irresolvable-conflict"},
        ]
        result = self.moderator.check_consensus(statuses)
        self.assertEqual(result["to_state"], "awaiting-operator")

        manifest = self.store.read_manifest()
        self.assertEqual(manifest["phase_state"], "awaiting-operator")

        open_esc = self.store.read_open_escalation()
        self.assertIsNotNone(open_esc)
        self.assertEqual(open_esc["reason"], "irresolvable-conflict")

        events = self.store.read_events_list()
        esc_event_found = any(
            e.get("event_type") == "escalation.opened" for e in events
        )
        self.assertTrue(esc_event_found,
                        "escalation.opened event not found in events list")


class TestDrillC3NeverRaise(unittest.TestCase):
    """Regression proof-gate: even with a broken hash chain, recover() never raises.

    NO skipTest guards: this is the drill C3 regression — it must fail loudly
    if the surface is missing.
    """

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.sid = "sess-crash-drill"
        manifest = dict(BASE_MANIFEST)
        manifest["session_id"] = self.sid
        manifest["current_phase"] = 1

        from moderator.persistence.session import SessionStore
        counter = [0]

        def clock():
            counter[0] += 1
            return f"2026-12-04T00:00:{counter[0]:02d}Z"

        self.store = SessionStore(self.root, self.sid, clock=clock)
        self.store.create_session(manifest)

        # Complete phases 1, 2, 3 with full event-converts
        _complete_phases(self.store, self.root, self.sid, [1, 2, 3])

    def test_recover_after_hash_chain_break(self):
        """Tamper manifest.current_phase to 99, then recover must NOT raise
        and must produce failed=True, manifest_ok=False, phase_state=failed."""
        # Tamper: rewrite manifest with current_phase=99
        manifest_path = os.path.join(self.store.directory, "manifest.json")
        with open(manifest_path, "r") as fh:
            raw = json.load(fh)
        raw["current_phase"] = 99
        with open(manifest_path, "w") as fh:
            fh.write(json.dumps(raw, sort_keys=True))

        from moderator.orchestrator.crash import recover
        rr = recover(self.store)

        assert_failures_are_not_exceptions = True
        try:
            self.assertTrue(rr.failed)
            self.assertFalse(rr.manifest_ok)
            manifest_after = self.store.read_manifest()
            self.assertEqual(manifest_after["phase_state"], "failed")
        except AssertionError:
            assert_failures_are_not_exceptions = False
            raise

        self.assertTrue(assert_failures_are_not_exceptions,
                        "recover() did not raise – assertion group passed")


if __name__ == "__main__":
    unittest.main()
