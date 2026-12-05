"""Contract tests for ``moderator.persistence.manifest`` — hash chain.

Groups:
  (a) TestManifestHashStable — deterministic hash of same content, different content -> different hash.
  (b) TestManifestChainWrite — null previous_hash on first write, chained on second.
  (c) TestValidateChainIO002 — tampered manifest raises IO.002; broken chain detection.
  (d) TestManifestMissingError — missing manifest file.
  (e) TestFirstWriteNull — first manifest has previous_manifest_hash=None.
  (f) TestComputeHashOmitsManifestHash — manifest_hash field excluded from computation.

Note: implementations do not exist yet → these tests fail on import.
That is correct Baseline behaviour (anti-reversed-TDD).
"""
import unittest
import json
import os
import tempfile


def _minimal_manifest_dict(**overrides):
    """Build a minimal SessionManifest dict as specified."""
    d = {
        "schema_version": 1,
        "session_id": "sess-test-id",
        "mode": "moderator",
        "scenario_id": "scenario-default",
        "task_ref": "task.md",
        "current_phase": 1,
        "excluded_core_roles": [],
        "no_consensus_budget": 3,
        "phase_state": "active",
        "active_roles": ["architect", "security"],
        "pending_operator_action": None,
        "configuration_source": "auto_generated",
        "role_agent_config": {},
        "artifacts": {},
        "created_at": "2026-12-04T00:00:00Z",
        "updated_at": "2026-12-04T00:00:00Z",
        "previous_manifest_hash": None,
        "manifest_hash": None,
    }
    d.update(overrides)
    return d


# ---------------------------------------------------------------------------
# (a) TestManifestHashStable
# ---------------------------------------------------------------------------

class TestManifestHashStable(unittest.TestCase):
    """compute_manifest_hash is a pure function of the input dict."""

    def test_same_dict_yields_same_hash(self):
        from moderator.persistence.manifest import compute_manifest_hash  # noqa: E402

        d1 = _minimal_manifest_dict(session_id="sess-alpha")
        h1 = compute_manifest_hash(d1)
        d2 = _minimal_manifest_dict(session_id="sess-alpha")
        h2 = compute_manifest_hash(d2)
        self.assertEqual(h1, h2)

    def test_different_content_different_hash(self):
        from moderator.persistence.manifest import compute_manifest_hash  # noqa: E402

        d1 = _minimal_manifest_dict(current_phase=1)
        d2 = _minimal_manifest_dict(current_phase=2)
        h1 = compute_manifest_hash(d1)
        h2 = compute_manifest_hash(d2)
        self.assertNotEqual(h1, h2)

    def test_hash_is_sha256_hex_64_chars(self):
        from moderator.persistence.manifest import compute_manifest_hash  # noqa: E402

        h = compute_manifest_hash(_minimal_manifest_dict())
        self.assertRegex(h, r"^[0-9a-f]{64}$")

    def test_hash_excludes_manifest_hash_field(self):
        """Two dicts with identical fields except manifest_hash should produce SAME hash."""
        from moderator.persistence.manifest import compute_manifest_hash  # noqa: E402

        d1 = _minimal_manifest_dict()
        d2 = _minimal_manifest_dict(manifest_hash="0" * 64)  # fake existing hash
        h1 = compute_manifest_hash(d1)
        h2 = compute_manifest_hash(d2)
        self.assertEqual(h1, h2)

    def test_hash_includes_previous_manifest_hash(self):
        """previous_manifest_hash IS included in the hash computation."""
        from moderator.persistence.manifest import compute_manifest_hash  # noqa: E402

        d1 = _minimal_manifest_dict(previous_manifest_hash=None)
        d2 = _minimal_manifest_dict(previous_manifest_hash="aaa...a" * 8)
        h1 = compute_manifest_hash(d1)
        h2 = compute_manifest_hash(d2)
        self.assertNotEqual(h1, h2)


# ---------------------------------------------------------------------------
# (b) TestManifestChainWrite
# ---------------------------------------------------------------------------

class TestManifestChainWrite(unittest.TestCase):
    """write_manifest sets previous and current hashes then writes atomically."""

    def test_write_sets_both_hashes(self):
        from moderator.persistence.manifest import write_manifest  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            d = _minimal_manifest_dict(previous_manifest_hash=None, manifest_hash=None)
            result = write_manifest(td, d, previous_hash=None)
            self.assertIsNotNone(result["manifest_hash"])
            self.assertIsNone(result["previous_manifest_hash"])
            # Verify file exists
            self.assertTrue(os.path.exists(os.path.join(td, "manifest.json")))

    def test_chain_two_writes(self):
        from moderator.persistence.manifest import write_manifest, validate_chain  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            d1 = _minimal_manifest_dict(previous_manifest_hash=None, manifest_hash=None, current_phase=1)
            r1 = write_manifest(td, d1, previous_hash=None)

            d2 = _minimal_manifest_dict(previous_manifest_hash=r1["manifest_hash"], manifest_hash=None, current_phase=2)
            r2 = write_manifest(td, d2, previous_hash=r1["manifest_hash"])

            self.assertEqual(r2["previous_manifest_hash"], r1["manifest_hash"])
            validate_chain(td)


# ---------------------------------------------------------------------------
# (c) TestValidateChainIO002
# ---------------------------------------------------------------------------

class TestValidateChainIO002(unittest.TestCase):
    """validate_chain raises ManifestChainError(code='IO.002') on tampering."""

    def test_tampered_manifest_hash_raises_io002(self):
        from moderator.persistence.manifest import write_manifest, validate_chain  # noqa: E402
        from moderator.persistence.manifest import ManifestChainError  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            d = _minimal_manifest_dict(previous_manifest_hash=None, manifest_hash=None)
            r = write_manifest(td, d, previous_hash=None)

            # Tamper: change manifest_hash value in the stored JSON
            stored_path = os.path.join(td, "manifest.json")
            raw = json.load(open(stored_path))
            raw["manifest_hash"] = "corrupt" * 8
            json.dump(raw, open(stored_path, "w"), sort_keys=True)

            with self.assertRaises(ManifestChainError) as cm:
                validate_chain(td)
            self.assertEqual(cm.exception.code, "IO.002")

    def test_broken_previous_hash_chain(self):
        from moderator.persistence.manifest import write_manifest, validate_chain  # noqa: E402
        from moderator.persistence.manifest import ManifestChainError  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            d1 = _minimal_manifest_dict(previous_manifest_hash=None, manifest_hash=None, current_phase=1)
            r1 = write_manifest(td, d1, previous_hash=None)

            d2 = _minimal_manifest_dict(previous_manifest_hash=r1["manifest_hash"], manifest_hash=None, current_phase=2)
            r2 = write_manifest(td, d2, previous_hash=r1["manifest_hash"])

            # Tamper: corrupt the previous_manifest_hash that r2 points to
            stored_path = os.path.join(td, "manifest.json")
            raw = json.load(open(stored_path))
            raw["previous_manifest_hash"] = "tarnished-chain" * 4
            json.dump(raw, open(stored_path, "w"), sort_keys=True)

            with self.assertRaises(ManifestChainError) as cm:
                validate_chain(td)
            self.assertEqual(cm.exception.code, "IO.002")

    def test_valid_chain_passes_validation(self):
        from moderator.persistence.manifest import write_manifest, validate_chain  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            d = _minimal_manifest_dict(previous_manifest_hash=None, manifest_hash=None)
            write_manifest(td, d, previous_hash=None)
            validate_chain(td)  # should not raise


# ---------------------------------------------------------------------------
# (d) TestManifestMissingError
# ---------------------------------------------------------------------------

class TestManifestMissingError(unittest.TestCase):
    """Missing manifest must NOT raise IO.002 but ManifestMissingError."""

    def test_missing_manifest_raises_missing_error(self):
        from moderator.persistence.manifest import validate_chain  # noqa: E402
        from moderator.persistence.manifest import ManifestMissingError  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ManifestMissingError):
                validate_chain(td)

    def test_empty_directory_raises_missing(self):
        from moderator.persistence.manifest import validate_chain  # noqa: E402
        from moderator.persistence.manifest import ManifestMissingError  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ManifestMissingError):
                validate_chain(td)

    def test_other_file_not_manifest_is_missing(self):
        from moderator.persistence.manifest import validate_chain  # noqa: E402
        from moderator.persistence.manifest import ManifestMissingError  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            open(os.path.join(td, "phase-1.json"), "w").close()
            with self.assertRaises(ManifestMissingError):
                validate_chain(td)


# ---------------------------------------------------------------------------
# (e) TestFirstWriteNull
# ---------------------------------------------------------------------------

class TestFirstWriteNull(unittest.TestCase):
    """First write MUST have previous_manifest_hash = None/null."""

    def test_previous_hash_null_on_first_write(self):
        from moderator.persistence.manifest import write_manifest  # noqa: E402

        with tempfile.TemporaryDirectory() as td:
            d = _minimal_manifest_dict(previous_manifest_hash=None, manifest_hash=None)
            result = write_manifest(td, d, previous_hash=None)
            self.assertIsNone(result.get("previous_manifest_hash"))


if __name__ == "__main__":
    unittest.main()
