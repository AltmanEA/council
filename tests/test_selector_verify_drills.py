"""Regression drills for selector verifier hardening (BLG-sess-v3--7/-8/-9/-10/-12/-14).

Cycle 3 coverage floor — TDD: tests written BEFORE implementation.
Uses unittest + stdlib only. Module loaded via importlib (fails with ImportError
before the verify file is created -- red baseline, anti-reversed-TDD).

All paths are resolved relative to repo_root = Path(__file__).resolve().parent.parent.
"""
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

# ── Path resolution ────────────────────────────────────────────────────────

_WORKTREE = __import__("pathlib").Path(__file__).resolve().parent
_ROOT = _WORKTREE.parent  # repo root / worktree root

_VERIFY_PATH = str(_ROOT / "tools" / "selector_verify.py")
_REAL_MANIFEST = str(_ROOT / "docs-manifest.yaml")


def _sha256_file(path):
    """Return hex SHA-256 of a file on disk."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def _load_verify():
    """Load selector_verify module via importlib (may fail if not yet created).

    Raises ImportError when source file is absent or spec/loader unavailable.
    """
    spec = importlib.util.spec_from_file_location(
        "selector_verify", _VERIFY_PATH
    )
    if spec is None or spec.loader is None:
        raise ImportError(
            f"Verify module spec unavailable at {_VERIFY_PATH}"
        )
    module = importlib.util.module_from_spec(spec)
    sys.modules["selector_verify"] = module
    spec.loader.exec_module(module)
    return module


def _maybe_load():
    """Try loading the verify module; return (module, False) on success,
    (None, True) on failure (for callers that want to check explicitly)."""
    try:
        return (_load_verify(), False)
    except (ImportError, FileNotFoundError):
        return (None, True)


# ── Helpers ─────────────────────────────────────────────────────────────────

_GOOD_ENVELOPE_TEMPLATE = {
    "output": {
        "task_summary": "stub",
        "ranked_ids": [],
        "disclaimer": "",
        "discoverable": {},
        "interim_form": "Layer 2",
        "gap": {"core": {}},
        "hint_acknowledgement": "hints applied",
        "truncated": False,
        "manifest_sha256": "PLACEHOLDER_HASH",
        "form": "Layer 2",
        "contract_version": "2.0.0",
        "facts": [],
        "sources": [],
        "modes": {"docs": "on", "code": "off"},
        "integrity": {},
    },
    "audit": {
        "tokens_used": 100,
        "files_read": 2,
        "audits_written": 0,
        "manifest_sha256_verified": True,
        "enforceability": {},
    },
    "audit_path": "",
}


def _build_envelope(**overrides):
    """Deep-copy the template and apply overrides."""
    env = json.loads(json.dumps(_GOOD_ENVELOPE_TEMPLATE))
    for dotted_key, value in overrides.items():
        _deep_set(env, dotted_key.replace("__", "."), value)
    return env


def _deep_set(obj, dotted_key, value):
    """Set obj['a']['b'] = value given 'a.b'."""
    parts = dotted_key.split(".")
    cur = obj
    for p in parts[:-1]:
        if p not in cur:
            cur[p] = {}
        cur = cur[p]
    cur[parts[-1]] = value


# ── Test wrapper helper ────────────────────────────────────────────────────

def _vfy():
    """Return the cached selector_verify module, or call self.fail()."""
    mod, fail = _maybe_load()
    if fail:
        raise AssertionError(
            "selector_verify module missing — red baseline"
        )
    return mod


# ════════════════════════════════════════════════════════════════════════════
# D2-F2: Token ceiling regression drill (--8)
# CEILING_TOKENS = 8000 per .agents/skills/selector/SKILL.md §Budgets and
# Truncation
# ════════════════════════════════════════════════════════════════════════════

class TestTokenCeilingDrill(unittest.TestCase):
    """replay: tokens_used > 8000 → fail with 'exceeds ceiling 8000'.

    Verifier must enforce the module-level constant CEILING_TOKENS = 8000
    (source: .agents/skills/selector/SKILL.md §Budgets and Truncation).
    Tokens within [0, 8000] pass. After implementation these tests go GREEN.
    """

    def test_tokens_exceeds_ceiling_fails(self):
        """tokens_used=999999 must produce a fail verdict with violation
        containing 'exceeds ceiling 8000' in counter_assertions."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                audit__tokens_used=999999,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "fail")
            proc = result["procedures"]["counter_assertions"]
            self.assertGreater(proc["failed"], 0)
            violations_text = " ".join(proc.get("violations", []))
            self.assertIn("exceeds ceiling 8000", violations_text,
                          f"Expected 'exceeds ceiling 8000' in violations: "
                          f"{proc['violations']}")

    def test_tokens_at_ceiling_passes(self):
        """tokens_used=8000 must NOT be flagged by ceiling check."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                audit__tokens_used=8000,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            # Should not fail due to ceiling; verdict may be pass/fail on other checks
            proc = result["procedures"]["counter_assertions"]
            ceiling_violations = [
                v for v in proc.get("violations", [])
                if "ceiling" in v.lower()
            ]
            self.assertEqual(len(ceiling_violations), 0,
                             f"tokens_used=8000 should not trigger ceiling violation: "
                             f"{proc['violations']}")

    def test_tokens_just_over_ceiling_fails(self):
        """tokens_used=8001 must be flagged by ceiling check."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                audit__tokens_used=8001,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["counter_assertions"]
            ceiling_violations = [
                v for v in proc.get("violations", [])
                if "ceiling" in v.lower()
            ]
            self.assertGreater(len(ceiling_violations), 0,
                               f"tokens_used=8001 should trigger ceiling violation: "
                               f"{proc['violations']}")


# ════════════════════════════════════════════════════════════════════════════
# --9: Injection guard regression drill
# ════════════════════════════════════════════════════════════════════════════

class TestInjectionGuardDrill(unittest.TestCase):
    """replay: integrity.injection_detected=true → injection_guard procedure
    adds violation, verdict fails.

    Also covers:
      - injection_detected=false → pass, no injection-violations
      - integrity absent (Layer-1 envelope) → 0 failed in injection_guard
      - malformed values (non-boolean, negative int) → violation 'malformed'
    """

    def test_injection_detected_true_fails(self):
        """injection_detected=True + injection_count >= 1 → fail, violation
        contains 'injection detected'."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__integrity__injection_detected=True,
                output__integrity__injection_count=1,
                output__integrity__sources_verified=True,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "fail")
            proc = result["procedures"]["injection_guard"]
            self.assertGreater(proc["failed"], 0)
            violations_text = " ".join(proc.get("violations", []))
            self.assertIn("injection detected", violations_text.lower(),
                          f"Expected 'injection detected' in violations: "
                          f"{proc['violations']}")

    def test_injection_detected_false_passes(self):
        """injection_detected=False → pass, no injection-related violations."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__integrity__injection_detected=False,
                output__integrity__injection_count=0,
                output__integrity__sources_verified=True,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["injection_guard"]
            self.assertEqual(proc["passed"], 1)
            injection_violations = [
                v for v in proc.get("violations", [])
                if "injection" in v.lower()
            ]
            self.assertEqual(len(injection_violations), 0,
                             f"No injection violations expected: "
                             f"{proc['violations']}")

    def test_integrity_absent_layer1_no_injection_violations(self):
        """Layer-1 envelope without integrity object → injection_guard reports
        0 failed, no violation entries added."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
            )
            del env["output"]["integrity"]  # Layer-1: no integrity section
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["injection_guard"]
            self.assertEqual(proc["failed"], 0,
                             f"injection_guard must have 0 failed for Layer-1: "
                             f"{proc}")

    def test_injection_malformed_non_boolean(self):
        """injection_detected='yes' (string instead of bool) → violation
        'malformed'."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__integrity__injection_detected="yes",
                output__integrity__injection_count=1,
                output__integrity__sources_verified=True,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["injection_guard"]
            self.assertGreater(proc["failed"], 0)
            violations_text = " ".join(proc.get("violations", []))
            self.assertIn("malformed", violations_text.lower(),
                          f"Expected 'malformed' in violations: "
                          f"{proc['violations']}")

    def test_injection_malformed_negative_count(self):
        """injection_count=-1 → violation 'malformed'."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__integrity__injection_detected=False,
                output__integrity__injection_count=-1,
                output__integrity__sources_verified=True,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["injection_guard"]
            self.assertGreater(proc["failed"], 0)
            violations_text = " ".join(proc.get("violations", []))
            self.assertIn("malformed", violations_text.lower(),
                          f"Expected 'malformed' in violations: "
                          f"{proc['violations']}")


# ════════════════════════════════════════════════════════════════════════════
# --12: Integrity-dup regression drill (manifest_sha256 removal)
# ════════════════════════════════════════════════════════════════════════════

class TestIntegrityDupRemovalDrill(unittest.TestCase):
    """replay: two envelopes identical except integrity.manifest_sha256
    tampered, while output.manifest_sha256 is correct → same verdict.

    Rationale (consensus --12): integrity.manifest_sha256 is DEAD FIELD —
    removed from schema required+properties, fixture, layer2 filler, roles.
    After removal a tampered-value envelope cannot hijack the verdict.

    NOTE: In the pre-removal state both still hash-pass (the field is ignored);
    post-removal the schema owner rejects stale field + both remain pass.
    This test asserts they produce IDENTICAL verdicts regardless.
    """

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(
            _ROOT, ".agents", "skills", "selector", "contract",
            "output.layer2.schema.json",
        ), encoding="utf-8") as f:
            schema = json.load(f)
        cls.valid_schema_keys = set(
            schema["properties"]["integrity"]["properties"].keys()
        )
        cls.valid_schema_required = set(
            schema["properties"]["integrity"]["required"]
        )

    def test_both_envelopes_same_verdict_despite_tampered_integrity_sha(self):
        """Two envelopes differ ONLY in integrity.manifest_sha256: one valid
        (real sha256 of _REAL_MANIFEST), one tampered (all zeros). Both must
        yield identical verdicts."""
        vfy = _vfy()

        real_manifest_sha = _sha256_file(_REAL_MANIFEST)
        fake_manifest_sha = "0" * 64

        results = []
        for label, integrity_sha in [("valid", real_manifest_sha),
                                      ("tampered", fake_manifest_sha)]:
            with tempfile.TemporaryDirectory() as tmpdir:
                env_path = os.path.join(tmpdir, "env.json")

                env = _build_envelope(
                    output__manifest_sha256=real_manifest_sha,
                    output__gap__core__gap_type="none",
                    output__integrity__manifest_sha256=integrity_sha,
                    output__integrity__injection_detected=False,
                    output__integrity__injection_count=0,
                    output__integrity__sources_verified=True,
                )
                with open(env_path, "w") as f:
                    json.dump(env, f)

                buf = io.StringIO()
                with redirect_stdout(buf):
                    try:
                        vfy.main([
                            "--envelope", env_path,
                            "--repo-root", str(_ROOT),
                        ])
                    except SystemExit as exc:
                        pass

                result = json.loads(buf.getvalue())
                results.append((label, result["verdict"]))

        self.assertEqual(results[0][1], results[1][1],
                         f"Both envelopes must yield the same verdict "
                         f"(got {results[0]} vs {results[1]})")

    def test_schema_integrity_no_manifest_sha256_property(self):
        """Schema integrity.properties must NOT contain manifest_sha256."""
        with open(os.path.join(
            _ROOT, ".agents", "skills", "selector", "contract",
            "output.layer2.schema.json",
        ), encoding="utf-8") as f:
            schema = json.load(f)
        integrity_props = schema["properties"]["integrity"].get("properties", {})
        self.assertNotIn("manifest_sha256", integrity_props,
                         "integrity.manifest_sha256 must be absent from "
                         "schema properties")

    def test_schema_integrity_no_manifest_sha256_required(self):
        """Schema integrity.required must NOT list manifest_sha256."""
        with open(os.path.join(
            _ROOT, ".agents", "skills", "selector", "contract",
            "output.layer2.schema.json",
        ), encoding="utf-8") as f:
            schema = json.load(f)
        integrity_req = schema["properties"]["integrity"].get("required", [])
        self.assertNotIn("manifest_sha256", integrity_req,
                         "integrity.manifest_sha256 must be absent from "
                         "schema required list")

    def test_fixture_valid_no_integrity_manifest_sha256(self):
        """Fixture output.layer2.valid.json integrity must not have
        manifest_sha256 key."""
        with open(os.path.join(
            _ROOT, ".agents", "skills", "selector", "fixtures",
            "output.layer2.valid.json",
        ), encoding="utf-8") as f:
            fixture = json.load(f)
        self.assertNotIn("manifest_sha256", fixture.get("integrity", {}),
                         "Fixture integrity must not have manifest_sha256")

    def test_fixture_has_injection_fields(self):
        """Fixture integrity must retain injection_detected and injection_count
        (they are live consumers, only manifest_sha256 is dead)."""
        with open(os.path.join(
            _ROOT, ".agents", "skills", "selector", "fixtures",
            "output.layer2.valid.json",
        ), encoding="utf-8") as f:
            fixture = json.load(f)
        integrity = fixture.get("integrity", {})
        self.assertIn("injection_detected", integrity)
        self.assertIn("injection_count", integrity)
        self.assertIn("sources_verified", integrity)


# ════════════════════════════════════════════════════════════════════════════
# --10: files_read exact-range regression drill
# Lower bound = EXACT observed distinct-opened-paths count
# ════════════════════════════════════════════════════════════════════════════

class TestFilesReadExactRangeDrill(unittest.TestCase):
    """replay: files_read must equal the exact count of observed distinct paths
    (cited sources opened + manifest). Claim outside [exact, exact] → fail."""

    def test_files_read_exactly_correct_passes(self):
        """3 real source files + manifest = 4 observed; files_read=4 → pass."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            src_files = []
            for i in range(3):
                p = os.path.join(tmpdir, f"src_{i:02d}.md")
                with open(p, "w") as f:
                    f.write(f"source {i}\n")
                src_files.append(p)

            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            sources = [{"path": p, "kind": "doc"} for p in src_files]

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=sources,
                audit__files_read=4,  # exactly 3 sources + 1 manifest
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "pass")
            proc = result["procedures"]["counter_assertions"]
            self.assertEqual(proc["failed"], 0)

    def test_files_read_inflated_fails_out_of_range(self):
        """3 real source files + manifest = 4 observed; files_read=40
        (claim too high) → FAIL violation 'out of range [4, 40]'."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            src_files = []
            for i in range(3):
                p = os.path.join(tmpdir, f"src_{i:02d}.md")
                with open(p, "w") as f:
                    f.write(f"source {i}\n")
                src_files.append(p)

            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            sources = [{"path": p, "kind": "doc"} for p in src_files]

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=sources,
                audit__files_read=40,  # inflated: 4 ≤ 40 ≤ 40 passes upper bound
                                            # but out of range from exact 4
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "fail")
            proc = result["procedures"]["counter_assertions"]
            self.assertGreater(proc["failed"], 0)
            violations_text = " ".join(proc.get("violations", []))
            self.assertIn("out of range", violations_text.lower(),
                          f"Expected 'out of range' in violations: "
                          f"{proc['violations']}")


# ════════════════════════════════════════════════════════════════════════════
# BLG-sess-v3--11: audits_written counts only selector-<call-id>.md files
# (SKILL.md §Audit Artifact naming convention) — any arbitrarily-named file
# no longer validates the claim.
# ════════════════════════════════════════════════════════════════════════════

class TestAuditNamePatternDrill(unittest.TestCase):
    """replay: audits_written must match files named selector-<call-id>.md."""

    def _run_with_audit_files(self, filenames, claim):
        vfy = _vfy()
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")
            audit_dir = os.path.join(tmpdir, "audit_out")
            os.makedirs(audit_dir)
            for name in filenames:
                with open(os.path.join(audit_dir, name), "w") as fh:
                    fh.write("# Selector audit\n")

            actual_hash = _sha256_file(_REAL_MANIFEST)
            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": str(_ROOT / "AGENTS.md"), "kind": "doc"},
                ],
                audit__files_read=2,
                audit__audits_written=claim,
                audit__tokens_used=100,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            try:
                with redirect_stdout(buf):
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                        "--audit-dir", audit_dir,
                    ])
            except SystemExit:
                pass
            return json.loads(buf.getvalue())

    def test_properly_named_audit_file_counts(self):
        """claim=1 with one selector-SEL-X-001.md file → counter passes."""
        result = self._run_with_audit_files(
            ["selector-SEL-X-001.md"], claim=1)
        proc = result["procedures"]["counter_assertions"]
        audit_violations = [
            v for v in proc.get("violations", [])
            if "audits_written" in v
        ]
        self.assertEqual(audit_violations, [],
                         f"properly-named audit file must count: "
                         f"{proc['violations']}")

    def test_arbitrarily_named_file_does_not_count(self):
        """claim=1 with one 'notes.md' file → actual 0 → fail with
        audits_written discrepancy."""
        result = self._run_with_audit_files(["notes.md"], claim=1)
        proc = result["procedures"]["counter_assertions"]
        audit_violations = [
            v for v in proc.get("violations", [])
            if "audits_written" in v
        ]
        self.assertGreater(
            len(audit_violations), 0,
            "arbitrarily-named file must NOT validate the audits_written "
            f"claim: {proc['violations']}")


if __name__ == "__main__":
    unittest.main()
