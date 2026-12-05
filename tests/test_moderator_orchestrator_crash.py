"""Tests for moderator.orchestrator.crash — anti-reversed TDD iteration 1."""

import unittest

from moderator.orchestrator.crash import RecoveryResult, recover


# ---------------------------------------------------------------------------
# Local mini-fake (no runtime import needed)
# ---------------------------------------------------------------------------

class _CrashStore:
    """Minimal in-memory store implementing crash_resume() + mark_failed()."""

    def __init__(self, resume_phase=1, discarded_tmp=0, manifest_ok=True, failed=False):
        self._resume_phase = resume_phase
        self._discarded_tmp = discarded_tmp
        self._manifest_ok = manifest_ok
        self._failed = failed
        self.failed_called = False

    def crash_resume(self):
        class ResumeResult:
            def __init__(rself, phase, discarded, ok, fail):
                rself.resume_phase = phase
                rself.discarded_tmp = discarded
                rself.manifest_ok = ok
                rself.failed = fail
        return ResumeResult(
            self._resume_phase,
            self._discarded_tmp,
            self._manifest_ok,
            self._failed,
        )

    def mark_failed(self):
        self.failed_called = True


# ===========================================================================
# Tests
# ===========================================================================

class TestRecoveryResultSlots(unittest.TestCase):
    """§Module 3 – RecoveryResult must carry attributes."""

    def test_fields_exist(self):
        r = RecoveryResult(resume_phase=3, discarded_tmp=2, manifest_ok=True, failed=False)
        self.assertEqual(r.resume_phase, 3)
        self.assertEqual(r.discarded_tmp, 2)
        self.assertTrue(r.manifest_ok)
        self.assertFalse(r.failed)


class TestMapsFields(unittest.TestCase):
    """§Module 3 – recover maps all fields from ResumeResult to RecoveryResult."""

    def test_maps_fields(self):
        store = _CrashStore(resume_phase=3, discarded_tmp=2, manifest_ok=True, failed=False)
        result = recover(store)
        self.assertEqual(result.resume_phase, 3)
        self.assertEqual(result.discarded_tmp, 2)
        self.assertTrue(result.manifest_ok)
        self.assertFalse(result.failed)


class TestFailedMarksSession(unittest.TestCase):
    """§Module 3 – when failed=True, mark_failed is called and returned field is True."""

    def test_failed_marks_session(self):
        store = _CrashStore(resume_phase=1, discarded_tmp=0, manifest_ok=False, failed=True)
        result = recover(store)
        self.assertTrue(result.failed)
        self.assertTrue(store.failed_called)


class TestFailedNeverRaises(unittest.TestCase):
    """§Module 3 – recover NEVER raises on a broken manifest."""

    def test_failed_never_raises(self):
        store = _CrashStore(resume_phase=1, discarded_tmp=0, manifest_ok=False, failed=True)
        # Must NOT raise
        result = recover(store)
        self.assertTrue(result.failed)


if __name__ == "__main__":
    unittest.main()
