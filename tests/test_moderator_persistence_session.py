"""Contract tests for ``moderator.persistence.session`` — SessionStore facade + crash resume.

Groups:
  (a) TestSessionCreate — create_session writes manifest with previous_manifest_hash=None.
  (b) TestCompletePhaseDurableOrder — phase->manifest->events order enforced.
  (c) TestCrashResumeValidChain — valid chain -> resume at highest contiguous complete.
  (d) TestCrashResumeBrokenChain — broken chain -> failed=True.
  (e) TestCrashResumeMissingLastPhaseTolerated — missing last phase file doesn't raise.
  (f) TestCrashResumeDiscardsTmp — .tmp files discarded, count returned.
  (g) TestClockInjection — deterministic clock for reproducible timestamps.

Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest
import os
import json
import tempfile

# Isolate from the host filesystem: unit tests here exercise SessionStore
# mechanics (manifest, durable order, crash-resume), NOT the filesystem
# pre-flight gate — that is covered in tests/test_moderator_persistence_preflight.py.
# /tmp may be overlayfs on the host, which the honest pre-flight rejects by
# contract, so stub the host-local check for these mechanic-focused tests.
import moderator.persistence.session as _sessmod
from moderator.persistence.preflight import PreFlight as _PF_OK
_sessmod._check_local = lambda path, **_kw: _PF_OK(ok=True, fstype="ext4")


def _make_store(root, sid, clock_val="2026-12-04T00:00:00Z"):
    """Helper: create a SessionStore with an injectable clock."""
    from moderator.persistence.session import SessionStore  # noqa: E402
    counter = [0]
    def clock():
        counter[0] += 1
        return f"{clock_val[:-1]}{counter[0]:03d}Z"
    return SessionStore(root, sid, clock=clock), clock_val


class TestSessionCreate(unittest.TestCase):
    """create_session runs preflight, acquires lock, writes manifest, releases lock."""

    def test_create_writes_manifest(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            store, _ = _make_store(root, "sess-create-test")
            result = store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-create",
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
            self.assertIn("manifest_hash", result)
            self.assertTrue(os.path.exists(
                os.path.join(root, "sess-create-test", "manifest.json")))

    def test_previous_manifest_hash_null(self):
        """First write must have previous_manifest_hash = None."""
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            store, _ = _make_store(root, "sess-prev-null")
            result = store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-prev",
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
            self.assertIsNone(result.get("previous_manifest_hash"))

    def test_creates_session_directory(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-mkdir-test"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-md",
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
            self.assertTrue(os.path.isdir(os.path.join(root, sid)))


class TestCompletePhaseDurableOrder(unittest.TestCase):
    """complete_phase enforces: phase file -> manifest -> events."""

    def test_complete_phase_creates_all_artifacts(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-complete-artifacts"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-cp",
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

            pf = {
                "schema_version": 1,
                "phase_id": 2,
                "status": "complete",
                "artifacts": ["review.json"],
                "updated_at": "2026-12-04T00:01:00Z",
            }
            envs = []  # no events for this test
            store.complete_phase(pf, envs)

            self.assertTrue(os.path.exists(
                os.path.join(root, sid, "phase-2.json")))
            self.assertTrue(os.path.exists(
                os.path.join(root, sid, "manifest.json")))

    def test_manifest_current_phase_updated(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-phase-update"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-cu",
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

            pf = {
                "schema_version": 1,
                "phase_id": 3,
                "status": "complete",
                "artifacts": [],
                "updated_at": "2026-12-04T00:02:00Z",
            }
            store.complete_phase(pf, [])

            manifest = json.load(open(os.path.join(root, sid, "manifest.json")))
            self.assertEqual(manifest["current_phase"], 3)

    def test_events_created_after_manifest(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-events-after"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-ea",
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

            pf = {
                "schema_version": 1,
                "phase_id": 2,
                "status": "complete",
                "artifacts": ["r.json"],
                "updated_at": "2026-12-04T00:01:00Z",
            }
            env = {
                "schema_version": 1,
                "event_id": "evt-dur-1",
                "event_type": "session.phase-changed",
                "emitted_at": "2026-12-04T00:01:01Z",
                "session_id": sid,
                "phase_id": 2,
                "actor": {"kind": "service", "id": "sys-mod"},
                "severity": "info",
                "payload": {},
                "causation_id": "c-1",
                "correlation_id": "r-1",
            }
            store.complete_phase(pf, [env])

            # Events should now be persisted
            evts_path = os.path.join(root, sid, "events.jsonl")
            self.assertTrue(os.path.exists(evts_path))
            lines = open(evts_path).readlines()
            self.assertEqual(len(lines), 1)
            evt = json.loads(lines[0])
            self.assertEqual(evt["event_id"], "evt-dur-1")


class TestCrashResumeValidChain(unittest.TestCase):
    """Valid chain: resume_phase = highest contiguous complete; .tmp discarded."""

    def test_resume_at_highest_contiguous(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-resume-valid"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-rv",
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

            # Write phases 1 and 2 complete
            for n in [1, 2]:
                pf = {
                    "schema_version": 1, "phase_id": n,
                    "status": "complete", "artifacts": [], "updated_at": f"2026-12-04T00:{n:02d}:00Z",
                }
                store.complete_phase(pf, [])

            # Phase 3 exists but partial
            phase_dir = os.path.join(root, sid)
            pf3_partial = {
                "schema_version": 1, "phase_id": 3,
                "status": "partial", "artifacts": [], "updated_at": "2026-12-04T00:03:00Z",
            }
            from moderator.persistence.atomic import atomic_write  # noqa: E402
            atomic_write(
                os.path.join(phase_dir, "phase-3.json"),
                json.dumps(pf3_partial, sort_keys=True),
            )

            result = store.crash_resume()
            self.assertEqual(result.resume_phase, 3)  # re-run incomplete phase 3
            self.assertFalse(result.failed)
            self.assertTrue(result.manifest_ok)

    def test_no_phases_yields_resume_zero(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-no-phases"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-np",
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
            result = store.crash_resume()
            self.assertEqual(result.resume_phase, 0)
            self.assertFalse(result.failed)


class TestCrashResumeBrokenChain(unittest.TestCase):
    """Broken manifest chain -> failed=True."""

    def test_tampered_manifest_makes_failed_true(self):
        from moderator.persistence.session import SessionStore  # noqa: E402
        from moderator.persistence.atomic import atomic_write  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-broken-chain"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-bc",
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

            # Tamper manifest hash
            manifest_path = os.path.join(root, sid, "manifest.json")
            raw = json.load(open(manifest_path))
            raw["manifest_hash"] = "bad" * 8
            atomic_write(manifest_path, json.dumps(raw, sort_keys=True))

            result = store.crash_resume()
            self.assertTrue(result.failed)
            self.assertFalse(result.manifest_ok)


class TestCrashResumeMissingLastPhaseTolerated(unittest.TestCase):
    """Missing last phase file does NOT raise — fall back to previous complete boundary."""

    def test_missing_phase_file_no_crash(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-missing-phase"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-mp",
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
            # No phases written at all
            result = store.crash_resume()
            self.assertFalse(result.failed)
            self.assertEqual(result.resume_phase, 0)


class TestCrashResumeDiscardsTmp(unittest.TestCase):
    """.tmp files are discarded during crash resume and count is returned."""

    def test_tmp_discarded_and_counted(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-discard-tmp"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-dt",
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

            # Create stray .tmp files
            session_dir = os.path.join(root, sid)
            open(os.path.join(session_dir, "stray.tmp"), "w").close()
            open(os.path.join(session_dir, "another.tmp"), "w").close()

            result = store.crash_resume()
            self.assertEqual(result.discarded_tmp, 2)

    def test_no_tmp_files_returns_zero(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-zero-tmp"
            store, _ = _make_store(root, sid)
            store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-zt",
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
            result = store.crash_resume()
            self.assertEqual(result.discarded_tmp, 0)


class TestClockInjection(unittest.TestCase):
    """Clock is injectable for determinism."""

    def test_clock_used_in_manifest_timestamps(self):
        from moderator.persistence.session import SessionStore  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            fixed_times = iter(["2026-01-01T00:00:00Z", "2026-01-01T00:00:01Z", "2026-01-01T00:00:02Z"])
            mock_clock = lambda: next(fixed_times)

            store = SessionStore(root, "sess-clock-inj", clock=mock_clock)
            result = store.create_session({
                "mode": "moderator",
                "scenario_id": "sc-clk",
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
            self.assertIsNotNone(result.get("created_at"))


class TestCompletePhasePreservesManifestFields(unittest.TestCase):
    """Regression: complete_phase must preserve ALL manifest fields and chain
    previous_manifest_hash (diff-review defect: it used to clobber the manifest
    with a minimal {schema_version,current_phase,updated_at} and previous=None)."""

    BASE = {
        "mode": "moderator", "scenario_id": "sc-cp", "task_ref": "task.md",
        "excluded_core_roles": [], "no_consensus_budget": 3, "phase_state": "active",
        "active_roles": ["architect", "security"], "pending_operator_action": None,
        "configuration_source": "auto_generated", "role_agent_config": {"architect": {}},
        "artifacts": {"phase-1": "phase-1.json"},
    }

    def test_preserves_fields_and_chains(self):
        from moderator.persistence.session import SessionStore  # noqa: E402
        from moderator.persistence.manifest import validate_chain  # noqa: E402

        with tempfile.TemporaryDirectory() as root:
            sid = "sess-cp-chain"
            store, _ = _make_store(root, sid)
            m1 = store.create_session(dict(self.BASE))
            # complete two phases; each must preserve all fields + chain the hash
            prev = m1["manifest_hash"]
            for n in (1, 2):
                store.complete_phase(
                    {"schema_version": 1, "phase_id": n, "status": "complete",
                     "artifacts": [], "updated_at": f"2026-12-04T00:{n:02d}:00Z"},
                    [],
                )
                cur = json.load(open(os.path.join(root, sid, "manifest.json")))
                self.assertEqual(cur["session_id"], sid)          # preserved
                self.assertEqual(cur["mode"], "moderator")        # preserved
                self.assertEqual(cur["active_roles"], ["architect", "security"])  # preserved
                self.assertEqual(cur["no_consensus_budget"], 3)   # preserved
                self.assertEqual(cur["current_phase"], n)         # updated
                self.assertEqual(cur["previous_manifest_hash"], prev)  # chained
                validate_chain(os.path.join(root, sid))           # chain valid
                prev = cur["manifest_hash"]


if __name__ == "__main__":
    unittest.main()
