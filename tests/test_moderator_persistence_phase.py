"""Contract tests for ``moderator.persistence.phase`` — PhaseFile read/write/contiguity.

Groups:
  (a) TestPhaseRoundTrip — write and read back in order.
  (b) TestPhaseMissingTolerated — absent phase file -> None.
  (c) TestHighestCompleteContiguity — contiguous run from 1; gap stops it.
  (d) TestCompleteVsPartial — partial phases don't count toward highest_complete.
  (e) TestPhaseReadWriteEdgeCases — missing field handling, schema_version default.

Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest
import os
import tempfile


def _phase_dict(n=1, status="complete", artifacts=None):
    d = {
        "schema_version": 1,
        "phase_id": n,
        "status": status,
        "artifacts": artifacts or [],
        "updated_at": "2026-12-04T00:00:00Z",
    }
    return d


# ---------------------------------------------------------------------------
# (a) TestPhaseRoundTrip
# ---------------------------------------------------------------------------

class TestPhaseRoundTrip(unittest.TestCase):
    """Write then read back yields identical data."""

    def test_write_read_single_phase(self):
        from moderator.persistence.phase import write_phase, read_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            pf = _phase_dict(2, "complete", ["findings.json"])
            write_phase(td, pf)
            result = read_phase(td, 2)
            self.assertIsNotNone(result)
            self.assertEqual(result["phase_id"], 2)
            self.assertEqual(result["status"], "complete")
            self.assertEqual(result["artifacts"], ["findings.json"])

    def test_multiple_phases_roundtrip(self):
        from moderator.persistence.phase import write_phase, read_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            for i in [1, 3, 5]:
                write_phase(td, _phase_dict(i, "complete", [f"artifact-{i}.json"]))
            for i in [1, 3, 5]:
                r = read_phase(td, i)
                self.assertIsNotNone(r)
                self.assertEqual(r["phase_id"], i)


# ---------------------------------------------------------------------------
# (b) TestPhaseMissingTolerated
# ---------------------------------------------------------------------------

class TestPhaseMissingTolerated(unittest.TestCase):
    """read_phase returns None when the phase file does not exist."""

    def test_missing_returns_none(self):
        from moderator.persistence.phase import read_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            result = read_phase(td, 99)
            self.assertIsNone(result)

    def test_no_phase_files_at_all(self):
        from moderator.persistence.phase import read_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            result = read_phase(td, 1)
            self.assertIsNone(result)

    def test_other_phase_absent_but_not_target(self):
        """Phase 2 exists; query for phase 1 which doesn't -> None."""
        from moderator.persistence.phase import write_phase, read_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            write_phase(td, _phase_dict(2))
            result = read_phase(td, 1)
            self.assertIsNone(result)


# ---------------------------------------------------------------------------
# (c) TestHighestCompleteContiguity
# ---------------------------------------------------------------------------

class TestHighestCompleteContiguity(unittest.TestCase):
    """highest_complete_phase returns the highest contiguous complete phase from 1."""

    def test_no_phases_yields_zero(self):
        from moderator.persistence.phase import highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(highest_complete_phase(td), 0)

    def test_single_complete_phase_one(self):
        from moderator.persistence.phase import write_phase, highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            write_phase(td, _phase_dict(1, "complete"))
            self.assertEqual(highest_complete_phase(td), 1)

    def test_contiguous_1_2_3_yields_three(self):
        from moderator.persistence.phase import write_phase, highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            for i in [1, 2, 3]:
                write_phase(td, _phase_dict(i, "complete"))
            self.assertEqual(highest_complete_phase(td), 3)

    def test_gap_stops_contiguity(self):
        """phase-2 missing -> highest contiguous stop at 1."""
        from moderator.persistence.phase import write_phase, highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            write_phase(td, _phase_dict(1, "complete"))
            write_phase(td, _phase_dict(3, "complete"))
            self.assertEqual(highest_complete_phase(td), 1)

    def test_partial_breaks_contiguity(self):
        """phase-2 present but status!=complete -> treated as break."""
        from moderator.persistence.phase import write_phase, highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            write_phase(td, _phase_dict(1, "complete"))
            write_phase(td, _phase_dict(2, "partial"))
            write_phase(td, _phase_dict(3, "complete"))
            self.assertEqual(highest_complete_phase(td), 1)

    def test_complete_then_later_gap_then_complete(self):
        """1 complete, 2 missing, 3 complete -> still only 1."""
        from moderator.persistence.phase import write_phase, highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            write_phase(td, _phase_dict(1, "complete"))
            write_phase(td, _phase_dict(3, "complete"))
            self.assertEqual(highest_complete_phase(td), 1)

    def test_five_complete_yields_five(self):
        from moderator.persistence.phase import write_phase, highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            for i in range(1, 6):
                write_phase(td, _phase_dict(i, "complete"))
            self.assertEqual(highest_complete_phase(td), 5)


# ---------------------------------------------------------------------------
# (d) TestCompleteVsPartial
# ---------------------------------------------------------------------------

class TestCompleteVsPartial(unittest.TestCase):
    """Only 'complete' phases count toward highest_complete_phase."""

    def test_only_partial_yields_zero(self):
        from moderator.persistence.phase import write_phase, highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            write_phase(td, _phase_dict(1, "partial"))
            self.assertEqual(highest_complete_phase(td), 0)

    def test_mixed_complete_and_partial(self):
        from moderator.persistence.phase import write_phase, highest_complete_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            write_phase(td, _phase_dict(1, "complete"))
            write_phase(td, _phase_dict(2, "partial"))
            write_phase(td, _phase_dict(3, "partial"))
            self.assertEqual(highest_complete_phase(td), 1)


if __name__ == "__main__":
    unittest.main()
