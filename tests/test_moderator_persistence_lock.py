"""Contract tests for ``moderator.persistence.lock`` — flock-only lock contract.

Groups:
  (a) TestLockAcquireRelease — acquire/release round-trip, idempotent release.
  (b) TestDoubleAcquireTimeout — second fd with small timeout -> acquired False.
  (c) TestEscalationRecordFields — build_lock_escalation carries correct fields.
  (d) TestNoPidMarkerFile — no PID owner-marker file created; lock content ignored.
  (e) TestFuserBestEffortNone — subprocess monkeypatch: fuser returns None safely.
  (f) TestLockContentEmpty — lock file is never read/written; exists only as flock anchor.

Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest
import os
import json
import tempfile


class TestLockAcquireRelease(unittest.TestCase):
    """Basic acquire and release work correctly."""

    def test_acquire_returns_acquired_true(self):
        from moderator.persistence.lock import SessionLock  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            lock_path = os.path.join(td, ".lock")
            lock = SessionLock(lock_path, timeout=0.05)
            try:
                result = lock.acquire()
                self.assertTrue(result.acquired)
            finally:
                lock.release()

    def test_release_idempotent_when_not_acquired(self):
        from moderator.persistence.lock import SessionLock  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            lock_path = os.path.join(td, ".lock")
            lock = SessionLock(lock_path, timeout=0.05)
            # Never acquired — release must not crash
            lock.release()
            lock.release()  # double release also safe

    def test_release_after_acquire_succeeds(self):
        from moderator.persistence.lock import SessionLock  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            lock_path = os.path.join(td, ".lock")
            lock = SessionLock(lock_path, timeout=0.05)
            try:
                result = lock.acquire()
                self.assertTrue(result.acquired)
            finally:
                lock.release()  # should not raise

    def test_reacquire_after_release(self):
        from moderator.persistence.lock import SessionLock  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            lock_path = os.path.join(td, ".lock")
            lock = SessionLock(lock_path, timeout=0.05)
            try:
                r1 = lock.acquire()
                self.assertTrue(r1.acquired)
            finally:
                lock.release()

            r2 = lock.acquire()
            self.assertTrue(r2.acquired)
            lock.release()


class TestDoubleAcquireTimeout(unittest.TestCase):
    """Second FD acquires first time; then second acquire times out."""

    def test_second_fd_times_out_fast(self):
        """Hold a lock via one fd, then another fd must fail quickly."""
        import fcntl
        from moderator.persistence.lock import SessionLock  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            lock_path = os.path.join(td, ".lock")

            # First holder opens and acquires
            fd1 = open(lock_path, "w")
            fcntl.flock(fd1.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

            try:
                lock2 = SessionLock(lock_path, timeout=0.05)
                result = lock2.acquire()
                self.assertFalse(result.acquired)
                self.assertTrue(result.timeout)
                self.assertIsNotNone(result.holder_pid or True)  # may be int or None
            finally:
                lock2.release()
                fd1.close()

    def test_timeout_result_has_holder_info(self):
        """AcquireResult on timeout includes holder_pid (best-effort int|None)."""
        import fcntl
        from moderator.persistence.lock import SessionLock  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            lock_path = os.path.join(td, ".lock")

            fd1 = open(lock_path, "w")
            fcntl.flock(fd1.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

            try:
                lock2 = SessionLock(lock_path, timeout=0.05)
                result = lock2.acquire()
                self.assertFalse(result.acquired)
                # holder_pid should be set (int or None from best-effort fuser)
                self.assertIn("holder_pid", dir(result) or [result.__dict__.get('holder_pid')])
            finally:
                fd1.close()
                lock2.release()


class TestEscalationRecordFields(unittest.TestCase):
    """build_lock_escalation returns an EscalationRecord dict with required fields."""

    REQUIRED_FIELDS = [
        "raised_by_system", "reason", "fallback_strategy",
        "timeout_at", "severity", "resolution", "blocker", "operator_request",
    ]

    def test_all_required_fields_present(self):
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402

        record = build_lock_escalation("/tmp/sessions/sess-test/.lock", "sess-test")

        for field in self.REQUIRED_FIELDS:
            self.assertIn(field, record, f"Missing field: {field}")

    def test_raised_by_system_is_sys_lock_timeout(self):
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402

        record = build_lock_escalation("/tmp/sessions/sess-x/.lock", "sess-x")
        self.assertEqual(record["raised_by_system"], "sys-lock-timeout")

    def test_reason_is_infrastructure_error(self):
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402

        record = build_lock_escalation("/tmp/sessions/sess-x/.lock", "sess-x")
        self.assertEqual(record["reason"], "infrastructure-error")

    def test_fallback_strategy_is_none(self):
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402

        record = build_lock_escalation("/tmp/sessions/sess-x/.lock", "sess-x")
        self.assertEqual(record["fallback_strategy"], "none")

    def test_timeout_at_is_none(self):
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402

        record = build_lock_escalation("/tmp/sessions/sess-x/.lock", "sess-x")
        self.assertIsNone(record["timeout_at"])

    def test_severity_is_high(self):
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402

        record = build_lock_escalation("/tmp/sessions/sess-x/.lock", "sess-x")
        self.assertEqual(record["severity"], "high")

    def test_resolution_state_pending(self):
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402

        record = build_lock_escalation("/tmp/sessions/sess-x/.lock", "sess-x")
        self.assertIsInstance(record["resolution"], dict)
        self.assertEqual(record["resolution"]["state"], "pending")

    def test_blocker_length_within_limit(self):
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402

        record = build_lock_escalation("/tmp/sessions/sess-x/.lock", "sess-x")
        self.assertLessEqual(len(record["blocker"]), 2000)


class TestNoPidMarkerFile(unittest.TestCase):
    """Lock MUST NOT create any PID-owner-marker file."""

    def test_no_pid_marker_created(self):
        from moderator.persistence.lock import SessionLock  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            lock_path = os.path.join(td, ".lock")
            lock = SessionLock(lock_path, timeout=0.05)
            try:
                lock.acquire()
                # Only .lock should exist
                contents = os.listdir(td)
                self.assertEqual(contents, [".lock"])
                # Check that other potential pid markers don't appear
                for candidate in [".lock.pid", ".lock.owner", ".lock.marker"]:
                    self.assertNotIn(candidate, contents)
            finally:
                lock.release()

    def test_lock_file_content_not_read_or_written(self):
        """The lock file's content is intentionally empty — we verify it stays that way."""
        from moderator.persistence.lock import SessionLock  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            lock_path = os.path.join(td, ".lock")
            lock = SessionLock(lock_path, timeout=0.05)
            try:
                lock.acquire()
                # File should be empty (flock anchor only)
                content = open(lock_path).read()
                self.assertEqual(content, "")
            finally:
                lock.release()


class TestFuserBestEffortNone(unittest.TestCase):
    """When fuser/subprocess fails, build_lock_escalation still works gracefully."""

    def test_subprocess_failure_handled_gracefully(self):
        """Monkeypatch subprocess to always fail; escalation should still produce valid record."""
        from moderator.persistence.lock import build_lock_escalation  # noqa: E402
        from unittest.mock import patch  # noqa: E402
        import subprocess

        with patch.object(subprocess, 'run', side_effect=subprocess.SubprocessError("simulated failure")):
            record = build_lock_escalation("/tmp/sessions/sess-mock/.lock", "sess-mock")
            self.assertEqual(record["raised_by_system"], "sys-lock-timeout")
            self.assertEqual(record["reason"], "infrastructure-error")
            self.assertEqual(record["fallback_strategy"], "none")


if __name__ == "__main__":
    unittest.main()
