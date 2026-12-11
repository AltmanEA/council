"""Tests for moderator.orchestrator.escalation — anti-reversed TDD iteration 1."""

import unittest

from moderator.orchestrator.escalation import (
    build_escalation_record,
    open_escalation,
    check_timeout,
    apply_fallback_strategy,
    resolve_escalation,
)


# ---------------------------------------------------------------------------
# Minimal in-memory FakeStore for open/resolve tests
# ---------------------------------------------------------------------------

class _RecordingStore:
    """Minimal in-memory store implementing the surface that escalation.py calls."""

    def __init__(self):
        self.written_escalations = {}
        self.updated_escalations = []
        self.awaiting_calls = []
        self.emit_calls = []

    def write_escalation(self, record):
        key = record["escalation_id"]
        self.written_escalations[key] = record
        return record

    def set_awaiting(self, record):
        self.awaiting_calls.append(record)

    def emit(self, event_dict):
        self.emit_calls.append(event_dict)

    def read_escalation(self, escalation_id):
        return self.written_escalations.get(escalation_id)

    def update_escalation(self, record):
        self.updated_escalations.append(record)

    # Methods not used by these two functions but present on the surface:
    def mark_failed(self):
        pass

    def create_session(self, data):
        return data

    def read_manifest(self):
        return {}

    def write_phase(self, data):
        pass

    def set_manifest(self, **fields):
        pass

    def read_events_list(self):
        return []

    def read_open_escalation(self):
        pending = [r for r in self.written_escalations.values()
                    if r["resolution"]["state"] == "pending"]
        return pending[0] if pending else None

    def crash_resume(self):
        class ResumeResult:
            resume_phase = 2
            discarded_tmp = ""
            manifest_ok = True
            failed = False
        return ResumeResult()


# ---------------------------------------------------------------------------
# Test helpers / defaults
# ---------------------------------------------------------------------------

_ESC_ID = "esc-001"
_SESSION_ID = "sess-x1"
_DEFAULTS = dict(
    session_id=_SESSION_ID,
    escalation_id=_ESC_ID,
    reason="information-gap",
    resume_phase=2,
    blocker="missing input",
    raised_by_role="analyst",
)


def _build(**extra):
    kwargs = dict(_DEFAULTS, **extra)
    return build_escalation_record(**kwargs)


# ===========================================================================
# build_escalation_record
# ===========================================================================

class TestBuildEscalationRecordValid(unittest.TestCase):
    """Valid record returns dict with all required keys."""

    def test_valid_record(self):
        rec = _build()
        expected_keys = {
            "escalation_id", "session_id", "raised_by_role", "raised_by_system",
            "reason", "severity", "blocker", "positions", "operator_request",
            "fallback_strategy", "timeout_at", "resolution", "resume_phase",
        }
        self.assertEqual(set(rec.keys()), expected_keys)
        self.assertEqual(rec["escalation_id"], _ESC_ID)
        self.assertEqual(rec["session_id"], _SESSION_ID)
        self.assertEqual(rec["resolution"]["state"], "pending")
        self.assertIsNone(rec["resolution"]["note"])
        self.assertIsNone(rec["resolution"]["operator_id"])
        self.assertIsNone(rec["resolution"]["resolved_at"])


class TestBuildReasonValidation(unittest.TestCase):
    """reason must be in valid enum."""

    def test_reason_must_be_valid_enum(self):
        with self.assertRaises(ValueError):
            _build(reason="not-a-reason")


class TestBuildBlockerValidation(unittest.TestCase):
    """blocker must be str 1..2000 inclusive."""

    def test_blocker_empty_rejected(self):
        with self.assertRaises(ValueError):
            _build(blocker="")

    def test_blocker_too_long_rejected(self):
        with self.assertRaises(ValueError):
            _build(blocker="x" * 2001)

    def test_blocker_max_length_ok(self):
        # 2000 chars is OK
        rec = _build(blocker="x" * 2000)
        self.assertEqual(len(rec["blocker"]), 2000)

    def test_blocker_one_char_ok(self):
        rec = _build(blocker="x")
        self.assertEqual(rec["blocker"], "x")


class TestBuildOriginRequired(unittest.TestCase):
    """At least one of raised_by_role / raised_by_system must be non-null."""

    def test_origin_required(self):
        with self.assertRaises(ValueError):
            _build(raised_by_role=None, raised_by_system=None)


class TestSystemRaised(unittest.TestCase):
    """raised_by_system-only is valid."""

    def test_system_raised_ok(self):
        rec = _build(
            raised_by_role=None,
            raised_by_system="sys-lock-timeout",
            reason="infrastructure-error",
            fallback_strategy="none",
            timeout_at=None,
        )
        self.assertEqual(rec["raised_by_role"], None)
        self.assertEqual(rec["raised_by_system"], "sys-lock-timeout")
        self.assertEqual(rec["reason"], "infrastructure-error")
        self.assertEqual(rec["fallback_strategy"], "none")
        self.assertIsNone(rec["timeout_at"])


class TestSeverityValidation(unittest.TestCase):
    """severity must be in {low, medium, high, critical}."""

    def test_severity_must_be_valid(self):
        with self.assertRaises(ValueError):
            _build(severity="urgent")

    def test_valid_severities(self):
        for sev in ("low", "medium", "high", "critical"):
            rec = _build(severity=sev)
            self.assertEqual(rec["severity"], sev)


class TestResumePhaseRange(unittest.TestCase):
    """resume_phase must be 1..5 inclusive."""

    def test_zero_rejected(self):
        with self.assertRaises(ValueError):
            _build(resume_phase=0)

    def test_six_rejected(self):
        with self.assertRaises(ValueError):
            _build(resume_phase=6)

    def test_valid_range(self):
        for rp in range(1, 6):
            rec = _build(resume_phase=rp)
            self.assertEqual(rec["resume_phase"], rp)


# ===========================================================================
# check_timeout
# ===========================================================================

class TestCheckTimeout(unittest.TestCase):
    """check_timeout(record, now_iso) → bool."""

    def test_no_timeout_at(self):
        rec = _build(timeout_at=None)
        self.assertFalse(check_timeout(rec, "2026-01-02T00:00:00+00:00"))

    def test_expired_pending(self):
        rec = _build(timeout_at="2026-01-01T00:00:00+00:00")
        self.assertTrue(check_timeout(rec, "2026-01-02T00:00:00+00:00"))

    def test_not_expired(self):
        rec = _build(timeout_at="2026-01-02T00:00:00+00:00")
        self.assertFalse(check_timeout(rec, "2026-01-01T00:00:00+00:00"))

    def test_expired_but_resolved(self):
        rec = _build(timeout_at="2026-01-01T00:00:00+00:00")
        rec["resolution"]["state"] = "accepted"
        self.assertFalse(check_timeout(rec, "2026-01-02T00:00:00+00:00"))


# ===========================================================================
# apply_fallback_strategy
# ===========================================================================

class TestApplyFallbackStrategy(unittest.TestCase):

    def test_none(self):
        rec = _build(fallback_strategy="none")
        self.assertEqual(apply_fallback_strategy(rec), "halt")

    def test_continue_default(self):
        rec = _build(fallback_strategy="continue-default")
        self.assertEqual(apply_fallback_strategy(rec), "proceed-default")

    def test_abort(self):
        rec = _build(fallback_strategy="abort")
        self.assertEqual(apply_fallback_strategy(rec), "abort")

    def test_unknown(self):
        rec = _build(fallback_strategy="weird")
        self.assertEqual(apply_fallback_strategy(rec), "halt")


# ===========================================================================
# open_escalation / resolve_escalation
# ===========================================================================

class TestOpenEscalation(unittest.TestCase):
    """open_escalation calls persist→set_awaiting→emit in order."""

    def test_calls_write_set_awaiting_emit(self):
        store = _RecordingStore()
        rec = _build()
        open_escalation(store, rec, phase_id=2)

        self.assertIn(rec["escalation_id"], store.written_escalations)
        self.assertEqual(len(store.awaiting_calls), 1)
        self.assertEqual(len(store.emit_calls), 1)

        evt = store.emit_calls[0]
        self.assertEqual(evt["event_type"], "escalation.opened")
        payload = evt["payload"]
        self.assertEqual(payload["escalation_id"], _ESC_ID)

    def test_emit_payload_reason(self):
        store = _RecordingStore()
        rec = _build()
        open_escalation(store, rec, phase_id=2)
        payload = store.emit_calls[0]["payload"]
        self.assertEqual(payload["reason"], "information-gap")


class TestResolveEscalation(unittest.TestCase):
    """resolve_escalation accepted→resume_phase; rejected→None."""

    def test_accepted_returns_resume_phase(self):
        store = _RecordingStore()
        rec = _build()
        open_escalation(store, rec, phase_id=2)
        result = resolve_escalation(
            store,
            escalation_id=_ESC_ID,
            resolution="accepted",
            operator_id="admin",
            now_iso="2026-01-02T00:00:00+00:00",
        )
        self.assertEqual(result, 2)

    def test_rejected_returns_none(self):
        store = _RecordingStore()
        _build()
        open_escalation(store, _build(), phase_id=2)
        result = resolve_escalation(
            store,
            escalation_id=_ESC_ID,
            resolution="rejected",
            operator_id="admin",
            now_iso="2026-01-02T00:00:00+00:00",
        )
        self.assertIsNone(result)

    def test_require_authenticated_operator(self):
        store = _RecordingStore()
        _build()
        open_escalation(store, _build(), phase_id=2)
        with self.assertRaises(ValueError):
            resolve_escalation(
                store,
                escalation_id=_ESC_ID,
                resolution="accepted",
                operator_id="",
                now_iso="2026-01-02T00:00:00+00:00",
            )

    def test_require_non_none_operator(self):
        store = _RecordingStore()
        _build()
        open_escalation(store, _build(), phase_id=2)
        with self.assertRaises(ValueError):
            resolve_escalation(
                store,
                escalation_id=_ESC_ID,
                resolution="accepted",
                operator_id=None,
                now_iso="2026-01-02T00:00:00+00:00",
            )

    def test_missing_escalation_returns_none(self):
        store = _RecordingStore()
        result = resolve_escalation(
            store,
            escalation_id="no-such-id",
            resolution="accepted",
            operator_id="admin",
            now_iso="2026-01-02T00:00:00+00:00",
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
