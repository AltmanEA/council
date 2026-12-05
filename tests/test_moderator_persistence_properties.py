"""Property-based tests for ``moderator.persistence`` using Hypothesis.

Covers invariants that must hold regardless of implementation:
  (a) TestManifestHashPure — hash is pure function of content.
  (b) TestAtomicWriteRoundTrip — write N random bytes then read == write.
  (c) TestHighestCompleteMonotonic — appending complete phases in order is monotonic.

Direct ``from hypothesis import given, strategies as st, settings`` — no try/skipIf.
Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest

from hypothesis import given, settings, strategies as st


# ---------------------------------------------------------------------------
# Strategies defined inside helpers so they are only consumed by @given
# ---------------------------------------------------------------------------

def _valid_session_id():
    """Strategy producing a valid session_id matching ^sess-[a-z0-9][a-z0-9-]{2,63}$."""
    return st.builds(
        lambda base: f"sess-{base}",
        base=st.from_regex(r"^[a-z0-9][a-z0-9-]{2,63}$"),
    )


def _manifest_content_strategy():
    """Strategy yielding a SessionManifest dict WITHOUT manifest_hash or previous_manifest_hash."""
    return st.builds(
        dict,
        schema_version=st.just(1),
        session_id=_valid_session_id(),
        mode=st.sampled_from(["moderator", "fallback"]),
        scenario_id=st.from_regex(r"^sc-[a-z0-9]+$"),
        task_ref=st.text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyz./-"),
        current_phase=st.integers(min_value=0, max_value=5),
        excluded_core_roles=st.lists(st.from_regex(r"^[a-z][a-z0-9-]*$"), min_size=0, max_size=4),
        no_consensus_budget=st.integers(min_value=0, max_value=10),
        phase_state=st.sampled_from(["active", "awaiting-operator", "resolved", "failed"]),
        active_roles=st.lists(st.from_regex(r"^[a-z][a-z0-9-]*$"), min_size=0, max_size=8),
        configuration_source=st.sampled_from(["auto_generated", "operator_edited", "mixed"]),
        artifacts=st.dictionaries(st.text(max_size=20), st.text(max_size=100)),
        created_at=st.from_regex(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"),
        updated_at=st.from_regex(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"),
    )


# ---------------------------------------------------------------------------
# Import under test — will fail until moderator.persistence is implemented
# ---------------------------------------------------------------------------
from moderator.persistence.manifest import compute_manifest_hash  # noqa: E402
from moderator.persistence.atomic import atomic_write  # noqa: E402
from moderator.persistence.phase import highest_complete_phase  # noqa: E402
from moderator.persistence.paths import session_dir  # noqa: E402


# ---------------------------------------------------------------------------
# (a) TestManifestHashPure
# ---------------------------------------------------------------------------

class TestManifestHashPure(unittest.TestCase):
    """manifest hash is a pure function of content (same dict -> same hash)."""

    @settings(max_examples=50, deadline=None)
    @given(content=_manifest_content_strategy())
    def test_same_dict_yields_same_hash(self, content):
        h1 = compute_manifest_hash(content)
        h2 = compute_manifest_hash(dict(content))
        self.assertEqual(h1, h2)

    @settings(max_examples=50, deadline=None)
    @given(content=_manifest_content_strategy())
    def test_modified_field_changes_hash(self, content):
        """Any change to a hashed field changes the hash with high probability."""
        original_hash = compute_manifest_hash(content)
        # Modify current_phase — this IS hashed
        modified = dict(content)
        modified["current_phase"] = content["current_phase"] + 1
        new_hash = compute_manifest_hash(modified)
        self.assertNotEqual(original_hash, new_hash)

    @settings(max_examples=30, deadline=None)
    @given(content=_manifest_content_strategy())
    def test_hash_is_always_64_hex_chars(self, content):
        h = compute_manifest_hash(content)
        self.assertRegex(h, r"^[0-9a-f]{64}$")

    @settings(max_examples=50, deadline=None)
    @given(content=_manifest_content_strategy(), fake_hash=st.text(min_size=10, max_size=20))
    def test_setting_manifest_hash_does_not_change_result(self, content, fake_hash):
        """Adding manifest_hash field does NOT affect the computed hash."""
        h_no_hash = compute_manifest_hash(content)
        content_with_hash = dict(content, manifest_hash=fake_hash)
        h_with_hash = compute_manifest_hash(content_with_hash)
        self.assertEqual(h_no_hash, h_with_hash)


# ---------------------------------------------------------------------------
# (b) TestAtomicWriteRoundTrip
# ---------------------------------------------------------------------------

class TestAtomicWriteRoundTrip(unittest.TestCase):
    """atomic_write of N random bytes then read back == written value."""

    @settings(max_examples=30, deadline=None)
    @given(data_bytes=st.binary(min_size=0, max_size=8192))
    def test_roundtrip_binary(self, data_bytes):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            path = f"{td}/blob.dat"
            atomic_write(path, data_bytes)
            result = open(path, "rb").read()
            self.assertEqual(result, data_bytes)

    @settings(max_examples=30, deadline=None)
    @given(text_data=st.text(min_size=0, max_size=4096))
    def test_roundtrip_text(self, text_data):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            path = f"{td}/text.txt"
            atomic_write(path, text_data)
            result = open(path, "rb").read()
            self.assertEqual(result, text_data.encode("utf-8"))


# ---------------------------------------------------------------------------
# (c) TestHighestCompleteMonotonic
# ---------------------------------------------------------------------------

class TestHighestCompleteMonotonic(unittest.TestCase):
    """highest_complete_phase is monotonic under appending complete phases in order."""

    @settings(max_examples=50, deadline=None)
    @given(n_phases=st.integers(min_value=1, max_value=5))
    def test_monotonic_under_ordered_appending(self, n_phases):
        import tempfile
        from moderator.persistence.phase import write_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            prev_highest = 0
            for i in range(1, n_phases + 1):
                write_phase(td, {
                    "schema_version": 1,
                    "phase_id": i,
                    "status": "complete",
                    "artifacts": [],
                    "updated_at": "2026-12-04T00:00:00Z",
                })
                current = highest_complete_phase(td)
                self.assertGreaterEqual(current, prev_highest)
                self.assertEqual(current, i)
                prev_highest = current

    @settings(max_examples=20, deadline=None)
    @given(start=st.integers(min_value=1, max_value=3), count=st.integers(min_value=1, max_value=3))
    def test_monotonic_after_gap_inserted_later(self, start, count):
        """Insert a gap at start+2, then fill it; highest should go up monotonically."""
        import tempfile
        from moderator.persistence.phase import write_phase  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            # Write 1 and 2, skip 3, write 4
            if start <= 2:
                write_phase(td, {"schema_version": 1, "phase_id": 1, "status": "complete", "artifacts": [], "updated_at": "T"})
            if start <= 3:
                write_phase(td, {"schema_version": 1, "phase_id": 2, "status": "complete", "artifacts": [], "updated_at": "T"})

            h_before = highest_complete_phase(td)

            # Fill in the gap
            write_phase(td, {"schema_version": 1, "phase_id": 3, "status": "complete", "artifacts": [], "updated_at": "T"})
            h_after = highest_complete_phase(td)

            self.assertGreaterEqual(h_after, h_before)


# ---------------------------------------------------------------------------
# (d) TestSessionIdValidationViaPaths
# ---------------------------------------------------------------------------

class TestSessionIdValidation(unittest.TestCase):
    """session_dir validates session_id format — rejects invalid identifiers."""

    @settings(max_examples=50, deadline=None)
    @given(sid=_valid_session_id())
    def test_valid_session_id_accepted(self, sid):
        """Valid session IDs produce a joinable path."""
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            path = session_dir(td, sid)
            self.assertIsInstance(path, str)
            self.assertTrue(path.endswith(f"/{sid}"))

    @settings(max_examples=30, deadline=None)
    @given(bad_sid=st.one_of(
        st.from_regex(r"^sess-\W"),           # bad char after sess-
        st.from_regex(r"^not-sess-.*$"),      # wrong prefix
        st.from_regex(r"^sess-$"),             # too short
        st.from_regex(r"^/absolute/path$"),    # absolute path
        st.from_regex(r"\.\./\.\."),           # traversal
    ))
    def test_invalid_session_id_raises_value_error(self, bad_sid):
        """Invalid session IDs raise ValueError."""
        with self.assertRaises(ValueError):
            session_dir("/tmp/root", bad_sid)


if __name__ == "__main__":
    unittest.main()
