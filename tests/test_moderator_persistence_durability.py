"""Contract tests for ``moderator.persistence.durability`` — disk-durability probe.

Groups:
  (a) TestProbeDurablePrimitivesReal — probe on real tmpdir, all checks pass,
      cleanup removes probe directory.
  (b) TestProbeNonexistentParent — probe on nonexistent parent → never raises,
      ok=False, every check is False.
  (c) TestFlockExclusivity — the flock_exclusive check's own exclusivity logic.

Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest
import os
import tempfile


class TestProbeDurablePrimitivesReal(unittest.TestCase):
    """All three checks pass on a real local filesystem."""

    def test_all_checks_pass_on_real_dir(self):
        from moderator.persistence.durability import (  # noqa: E402
            probe_durable_primitives,
        )
        with tempfile.TemporaryDirectory() as td:
            result = probe_durable_primitives(td)
            self.assertTrue(result.ok)
            self.assertEqual(len(result.checks), 3)
            self.assertTrue(result.checks["atomic_replace"])
            self.assertTrue(result.checks["dir_fsync"])
            self.assertTrue(result.checks["flock_exclusive"])
            # Verify the probe subdirectory was cleaned up
            probe_dirs = [
                d for d in os.listdir(td) if d.startswith(".durability-probe-")
            ]
            self.assertEqual(len(probe_dirs), 0)

    def test_result_has_correct_slots(self):
        """Result object has __slots__ with ok, checks, detail."""
        from moderator.persistence.durability import (  # noqa: E402
            DurabilityProbe,
        )
        self.assertIsInstance(DurabilityProbe.__slots__, tuple)
        for attr in ("ok", "checks", "detail"):
            self.assertIn(attr, DurabilityProbe.__slots__)

    def test_result_isinstance_of_DurabilityProbe(self):
        from moderator.persistence.durability import (  # noqa: E402
            DurabilityProbe,
            probe_durable_primitives,
        )
        with tempfile.TemporaryDirectory() as td:
            result = probe_durable_primitives(td)
            self.assertIsInstance(result, DurabilityProbe)

    def test_detail_empty_on_pass(self):
        from moderator.persistence.durability import (  # noqa: E402
            probe_durable_primitives,
        )
        with tempfile.TemporaryDirectory() as td:
            result = probe_durable_primitives(td)
            self.assertEqual(result.detail, "")


class TestProbeNonexistentParent(unittest.TestCase):
    """Probe on a path that cannot work never raises; ok=False."""

    def test_nonexistent_parent_ok_false(self):
        from moderator.persistence.durability import (  # noqa: E402
            probe_durable_primitives,
        )
        with tempfile.TemporaryDirectory() as td:
            bad_path = os.path.join(td, "no-such-dir", "sub")
            result = probe_durable_primitives(bad_path)
            self.assertFalse(result.ok)
            self.assertFalse(result.checks.get("atomic_replace"))
            self.assertFalse(result.checks.get("dir_fsync"))
            self.assertFalse(result.checks.get("flock_exclusive"))

    def test_never_raises_on_absent_root(self):
        from moderator.persistence.durability import (  # noqa: E402
            probe_durable_primitives,
        )
        result = probe_durable_primitives(
            "/this/path/does/not/exist/at/all/fakerty"
        )
        self.assertFalse(result.ok)


class TestFlockExclusivity(unittest.TestCase):
    """The flock_exclusive check verifies second LOCK_EX|LOCK_NB fails."""

    def test_flock_exclusive_included_in_checks(self):
        from moderator.persistence.durability import (  # noqa: E402
            probe_durable_primitives,
        )
        with tempfile.TemporaryDirectory() as td:
            result = probe_durable_primitives(td)
            self.assertIn("flock_exclusive", result.checks)


if __name__ == "__main__":
    unittest.main()
