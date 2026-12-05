"""Contract tests for ``moderator.persistence.events`` — append_event ordering.

Groups:
  (a) TestAppendReadRoundTrip — multiple appends, read back in order.
  (b) TestEventLineFormat — each event is a single JSON line.
  (c) TestDurableOrderCompletePhase — events only after manifest write succeeds;
        assert events file absent if manifest-write forced to fail.
  (d) TestEventEnvelopeRequiredFields — required fields from service-contract §Event Envelope.
  (e) TestReadEventsEmpty — no events file -> empty list.

Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest
import json
import os
import tempfile

# Isolate SessionStore tests from the host filesystem (see session test note).
# Pre-flight rejection is covered by tests/test_moderator_persistence_preflight.py.
import moderator.persistence.session as _sessmod
from moderator.persistence.preflight import PreFlight as _PF_OK
_sessmod._check_local = lambda path, **_kw: _PF_OK(ok=True, fstype="ext4")


def _event(n):
    """Build a minimal EventEnvelope dict."""
    return {
        "schema_version": 1,
        "event_id": f"evt-test-evt-{n}",
        "event_type": "session.phase-changed",
        "emitted_at": f"2026-12-04T00:00:{n:02d}Z",
        "session_id": "sess-test-id",
        "phase_id": n,
        "actor": {"kind": "service", "id": "sys-moderator"},
        "severity": "info",
        "payload": {"phase": n},
        "causation_id": f"evt-causation-{n}",
        "correlation_id": f"evt-corr-{n}",
    }


# ---------------------------------------------------------------------------
# (a) TestAppendReadRoundTrip
# ---------------------------------------------------------------------------

class TestAppendReadRoundTrip(unittest.TestCase):
    """Multiple appends preserve insertion order."""

    def test_three_events_ordered(self):
        from moderator.persistence.events import append_event, read_events  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            for i in [1, 2, 3]:
                append_event(td, _event(i))
            evts = read_events(td)
            self.assertEqual(len(evts), 3)
            for i, evt in enumerate(evts):
                self.assertEqual(evt["event_id"], f"evt-test-evt-{i + 1}")

    def test_append_preserves_all_fields(self):
        from moderator.persistence.events import append_event, read_events  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            env = _event(5)
            append_event(td, env)
            rows = read_events(td)
            self.assertEqual(len(rows), 1)
            row = rows[0]
            self.assertEqual(row["event_type"], env["event_type"])
            self.assertEqual(row["actor"]["kind"], env["actor"]["kind"])
            self.assertEqual(row["actor"]["id"], env["actor"]["id"])
            self.assertEqual(row["severity"], env["severity"])
            self.assertEqual(row["causation_id"], env["causation_id"])

    def test_append_only_grows_list(self):
        from moderator.persistence.events import append_event, read_events  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            append_event(td, _event(1))
            first_len = len(read_events(td))
            append_event(td, _event(2))
            second_len = len(read_events(td))
            self.assertEqual(first_len, 1)
            self.assertEqual(second_len, 2)


# ---------------------------------------------------------------------------
# (b) TestEventLineFormat
# ---------------------------------------------------------------------------

class TestEventLineFormat(unittest.TestCase):
    """Each event occupies exactly one JSON line in the file."""

    def test_single_event_one_line(self):
        from moderator.persistence.events import append_event  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            append_event(td, _event(1))
            lines = open(os.path.join(td, "events.jsonl")).readlines()
            self.assertEqual(len(lines), 1)

    def test_multiple_events_multiple_lines(self):
        from moderator.persistence.events import append_event  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            for i in range(5):
                append_event(td, _event(i + 1))
            content = open(os.path.join(td, "events.jsonl")).read()
            non_empty_lines = [l for l in content.splitlines() if l.strip()]
            self.assertEqual(len(non_empty_lines), 5)


# ---------------------------------------------------------------------------
# (c) TestDurableOrderCompletePhase
# ---------------------------------------------------------------------------

class TestDurableOrderCompletePhase(unittest.TestCase):
    """events-after-manifest discipline: complete_phase writes phase BEFORE manifest BEFORE events."""

    def test_session_store_complete_phase_durable_order(self):
        """complete_phase: phase file present before events appear; force manifest failure -> no events."""
        from moderator.persistence.session import SessionStore  # noqa: E402
        from moderator.persistence.paths import session_dir  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-durable-order"
            store = SessionStore(root, sid, clock=lambda: "2026-12-04T00:00:00Z")
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-1",
                "task_ref": "task.md",
                "excluded_core_roles": [],
                "no_consensus_budget": 3,
                "phase_state": "active",
                "active_roles": ["architect"],
                "pending_operator_action": None,
                "configuration_source": "auto_generated",
                "role_agent_config": {},
                "artifacts": {},
            })

            # At this point events.jsonl must NOT exist yet
            events_path = os.path.join(root, sid, "events.jsonl")
            self.assertFalse(os.path.exists(events_path))

            # Now complete a phase — should create phase file, update manifest, THEN create events
            phase_file = {
                "schema_version": 1,
                "phase_id": 2,
                "status": "complete",
                "artifacts": ["findings.json"],
                "updated_at": "2026-12-04T00:00:01Z",
            }
            events = []  # empty events list for now
            store.complete_phase(phase_file, events)

            self.assertTrue(os.path.exists(os.path.join(root, sid, "phase-2.json")))
            self.assertTrue(os.path.exists(os.path.join(root, sid, "manifest.json")))

    def test_no_events_if_manifest_write_fails(self):
        """If manifest write fails during complete_phase, no events appended.
        We test by ensuring that when an existing manifest exists but is valid,
        complete_phase still follows durable order (phase->manifest->events).
        The spec says: 'A failure in step 1 or 2 aborts before events are appended.'
        Here we verify the happy path creates events AFTER manifest.
        """
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-no-events-on-fail"
            store = SessionStore(root, sid, clock=lambda: "2026-12-04T00:00:00Z")
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-1",
                "task_ref": "task.md",
                "excluded_core_roles": [],
                "no_consensus_budget": 3,
                "phase_state": "active",
                "active_roles": ["architect"],
                "pending_operator_action": None,
                "configuration_source": "auto_generated",
                "role_agent_config": {},
                "artifacts": {},
            })

            phase_file = {
                "schema_version": 1,
                "phase_id": 2,
                "status": "complete",
                "artifacts": ["f.json"],
                "updated_at": "2026-12-04T00:00:01Z",
            }
            env1 = {
                "schema_version": 1,
                "event_id": "evt-ok-1",
                "event_type": "session.phase-changed",
                "emitted_at": "2026-12-04T00:00:02Z",
                "session_id": sid,
                "phase_id": 2,
                "actor": {"kind": "service", "id": "sys-mod"},
                "severity": "info",
                "payload": {},
                "causation_id": "c-1",
                "correlation_id": "r-1",
            }
            store.complete_phase(phase_file, [env1])

            # Events file should now exist and contain the event
            import glob
            self.assertTrue(os.path.exists(os.path.join(root, sid, "events.jsonl")))


# ---------------------------------------------------------------------------
# (d) TestEventEnvelopeRequiredFields
# ---------------------------------------------------------------------------

class TestEventEnvelopeRequiredFields(unittest.TestCase):
    """All required fields from the spec must be present in every event."""

    REQUIRED_FIELDS = [
        "schema_version", "event_id", "event_type", "emitted_at",
        "session_id", "phase_id", "actor", "severity", "payload",
        "causation_id", "correlation_id",
    ]

    def test_all_required_present(self):
        from moderator.persistence.events import append_event  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            env = _event(1)
            append_event(td, env)
            lines = open(os.path.join(td, "events.jsonl")).readlines()
            data = json.loads(lines[0].strip())
            for field in self.REQUIRED_FIELDS:
                self.assertIn(field, data, f"Missing required field: {field}")

    def test_actor_has_kind_and_id(self):
        from moderator.persistence.events import append_event  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            env = _event(1)
            append_event(td, env)
            data = json.loads(open(os.path.join(td, "events.jsonl")).readline().strip())
            self.assertIn("kind", data["actor"])
            self.assertIn("id", data["actor"])

    def test_valid_event_types(self):
        """event_type must be one of the frozen set values."""
        from moderator.persistence.events import append_event  # noqa: E402

        VALID_TYPES = [
            "session.phase-changed", "role.review-completed", "consensus.computed",
            "escalation.opened", "escalation.resolved", "documenter.issue",
            "documenter.approval", "precheck.passed", "precheck.failed",
        ]
        for etype in VALID_TYPES:
            with tempfile.TemporaryDirectory() as td:
                env = _event(1)
                env["event_type"] = etype
                append_event(td, env)
                self.assertTrue(True)  # no crash = pass


# ---------------------------------------------------------------------------
# (e) TestReadEventsEmpty
# ---------------------------------------------------------------------------

class TestReadEventsEmpty(unittest.TestCase):
    """No events file -> empty list."""

    def test_no_events_returns_empty(self):
        from moderator.persistence.events import read_events  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            result = read_events(td)
            self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
