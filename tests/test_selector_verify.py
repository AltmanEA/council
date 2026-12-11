"""Tests for tools/selector_verify.py — Verifier gate.

Cycle 3 coverage floor. Uses unittest + stdlib only. Module loaded via
importlib (fails with ImportError before the verify file is created -- red
baseline, anti-reversed-TDD).

All paths are resolved relative to repo_root = Path(__file__).resolve().parent.parent.
"""
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout

# ── Path resolution ────────────────────────────────────────────────────────

_WORKTREE = pathlib.Path(__file__).resolve().parent  # tests/
_ROOT = _WORKTREE.parent  # repo root / worktree root

_VERIFY_PATH = str(_ROOT / "tools" / "selector_verify.py")
_INVENTORY_PATH = str(_ROOT / "tools" / "selector_contract_inventory.json")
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
# Every test method calls this first to get the module or self.skipTest().

def _vfy():
    """Return the cached selector_verify module, or call self.fail()."""
    mod, fail = _maybe_load()
    if fail:
        raise AssertionError(
            "selector_verify module missing — red baseline"
        )
    return mod


# ════════════════════════════════════════════════════════════════════════════
# Red baseline — pre-implementation anti-reversed-TDD check
# ════════════════════════════════════════════════════════════════════════════

class TestRedBaseline(unittest.TestCase):
    """Pre-implementation check: importlib fails because selector_verify.py
    does not exist. This is the anti-reversed-TDD red baseline."""

    def test_module_loads(self):
        """Module tools/selector_verify.py must load (red baseline: fails while
        the implementation file is absent; green once Code Author delivers it)."""
        try:
            mod = _load_verify()
        except (ImportError, FileNotFoundError) as exc:
            self.fail(
                f"_load_verify raised {type(exc).__name__}: {exc}"
            )
        self.assertTrue(hasattr(mod, "main"), "module must expose main(argv)")


# ════════════════════════════════════════════════════════════════════════════
# Usage-errors -- exit 2
# ════════════════════════════════════════════════════════════════════════════

class TestUsageErrorsMissingEnvelope(unittest.TestCase):
    """usage error: absent --envelope --> exit 2."""

    def test_absent_envelope_path_exits_two(self):
        """--envelope pointing to nonexistent file must exit 2."""
        vfy = _vfy()
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                vfy.main([
                    "--envelope", "/nonexistent/path/envelope.json",
                    "--repo-root", str(_ROOT),
                ])
        self.assertEqual(ctx.exception.code, 2)


class TestUsageErrorsBadJson(unittest.TestCase):
    """usage error: unparseable JSON --> exit 2."""

    def test_invalid_json_exits_two(self):
        """File containing bad JSON must exit 2."""
        vfy = _vfy()
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "bad.json")
            with open(env_path, "w") as f:
                f.write("{ THIS IS NOT VALID JSON {{{ ")
            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 2)


class TestUsageErrorsInvalidGuaranteePath(unittest.TestCase):
    """usage error: --guarantee-path bogus --> exit 2."""

    def test_bogus_guarantee_path_exits_two(self):
        """--guarantee-path something_other_than_adapter_or_fallback --> exit 2."""
        vfy = _vfy()
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                vfy.main([
                    "--envelope", str(_ROOT / "AGENTS.md"),
                    "--guarantee-path", "bogus",
                    "--repo-root", str(_ROOT),
                ])
            self.assertEqual(ctx.exception.code, 2)


class TestUsageErrorsMissingInventory(unittest.TestCase):
    """usage error: non-existent inventory file --> exit 2."""

    def test_missing_inventory_exits_two(self):
        """When repo points to a dir without inventory --> exit 2."""
        vfy = _vfy()
        with tempfile.TemporaryDirectory() as tmpdir:
            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", str(_ROOT / "AGENTS.md"),
                        "--repo-root", tmpdir,
                    ])
            self.assertEqual(ctx.exception.code, 2)


# ════════════════════════════════════════════════════════════════════════════
# Hash-replay -- procedure 1
# ════════════════════════════════════════════════════════════════════════════

class TestHashReplayHonest(unittest.TestCase):
    """hash_relay: honest sha256 --> pass."""

    def test_honest_hash_exits_zero_pass_procedure(self):
        """Cheerful hash matching actual manifest must yield hash_relay
        passed >= 1, no violations, verdict pass."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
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
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["hash_replay"]
            self.assertGreaterEqual(proc["passed"], 1,
                                    "hash_relay must have >= 1 passed assertion")
            self.assertEqual(proc["failed"], 0)
            self.assertEqual(result["verdict"], "pass")


class TestHashReplayTampered(unittest.TestCase):
    """hash_relay: tampered sha256 --> failed>=1, verdict fail, exit 1."""

    def test_tampered_hash_exits_one_with_violations(self):
        """A wrong hash string in the envelope must produce a hash_mismatch
        violation in hash_relay, overall verdict=fail, exit 1."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            fake_hash = "a" * 64

            env = _build_envelope(
                output__manifest_sha256=fake_hash,
                output__gap__core__gap_type="none",
                audit__manifest_sha256_verified=True,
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
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["hash_replay"]
            self.assertGreater(proc["failed"], 0,
                               "tampered hash must have >= 1 failed assertion")
            self.assertEqual(result["verdict"], "fail")


# ════════════════════════════════════════════════════════════════════════════
# Citation drill -- procedure 2
# ════════════════════════════════════════════════════════════════════════════

class TestCitationDrillRealPaths(unittest.TestCase):
    """citation_drill: real existing paths --> pass."""

    def test_real_cited_paths_pass(self):
        """Sources referencing existing repo files must yield pass."""
        vfy = _vfy()

        real_src_a = str(_ROOT / "AGENTS.md")
        real_src_b = str(_ROOT / "WIP.md")
        self.assertTrue(os.path.exists(real_src_a))
        self.assertTrue(os.path.exists(real_src_b))

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": real_src_a, "title": "AGENTS", "kind": "doc"},
                    {"path": real_src_b, "title": "WIP", "kind": "doc"},
                ],
                audit__files_read=3,  # 2 sources + 1 manifest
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
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["citation_drill"]
            self.assertGreaterEqual(proc["passed"], 2)
            self.assertEqual(proc["failed"], 0)


class TestCitationDrillFakePath(unittest.TestCase):
    """citation_drill: nonexistent path --> failed."""

    def test_nonexistent_path_exits_one(self):
        """A source path that does not exist must cause citation_drill fail."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            fake_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=fake_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": "/tmp/no_such_file_12345xyz.py",
                     "title": "fake", "kind": "doc"},
                ],
                audit__files_read=1,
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
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["citation_drill"]
            self.assertGreater(proc["failed"], 0)


class TestCitationDrillLineOutOfRange(unittest.TestCase):
    """citation_drill: line number beyond file length --> failed."""

    def test_line_out_of_range_exits_one(self):
        """A source referencing a line beyond the file end must be flagged."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            fake_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=fake_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": str(_ROOT / "AGENTS.md"),
                     "title": "AGENTS line 99999",
                     "kind": "doc", "line": 99999},
                ],
                audit__files_read=2,  # source + manifest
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
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["citation_drill"]
            self.assertGreater(proc["failed"], 0)


class TestCitationDrillEmptySources(unittest.TestCase):
    """citation_drill: empty sources --> 0/0, verdict untouched."""

    def test_empty_sources_no_impact_on_verdict(self):
        """An envelope with no sources must still produce valid pass."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[],
                audit__files_read=1,  # only manifest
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
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["citation_drill"]
            self.assertEqual(proc["passed"], 0)
            self.assertEqual(proc["failed"], 0)
            self.assertEqual(result["verdict"], "pass")


# ════════════════════════════════════════════════════════════════════════════
# Counter assertions -- procedure 3
# ════════════════════════════════════════════════════════════════════════════

class TestCountersCorrect(unittest.TestCase):
    """counter_assertions: valid counters --> pass."""

    def test_correct_counters_pass(self):
        """Correct files_read (sources opened + manifest) --> pass."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            src_a = str(_ROOT / "AGENTS.md")
            src_b = str(_ROOT / "WIP.md")

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": src_a, "kind": "doc"},
                    {"path": src_b, "kind": "doc"},
                ],
                audit__files_read=3,  # 2 sources + manifest
                audit__tokens_used=100,
                audit__audits_written=0,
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
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["counter_assertions"]
            self.assertGreaterEqual(proc["passed"], 1)
            self.assertEqual(proc["failed"], 0)


class TestCountersInflatedFilesRead(unittest.TestCase):
    """counter_assertions: files_read > distinct paths opened --> failed."""

    def test_files_read_too_high_exits_one(self):
        """Overstating files_read must trigger a counter failure."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            src_a = str(_ROOT / "AGENTS.md")

            # Only 1 source + 1 manifest = 2, but claim 99
            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[{"path": src_a, "kind": "doc"}],
                audit__files_read=99,
                audit__tokens_used=100,
                audit__audits_written=0,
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
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["counter_assertions"]
            self.assertGreater(proc["failed"], 0)


class TestCountersMissingKey(unittest.TestCase):
    """counter_assertions: absent one of four required keys --> failed."""

    def test_missing_counter_key_exits_one(self):
        """Dropping tokens_used from audit must cause counter failure."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                audit__tokens_used=100,
            )
            del env["audit"]["tokens_used"]
            del env["audit"]["enforceability"]

            env["audit"]["files_read"] = 2
            env["audit"]["audits_written"] = 0
            env["audit"]["manifest_sha256_verified"] = True

            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["counter_assertions"]
            self.assertGreater(proc["failed"], 0)


class TestCountersAuditsWrittenMismatch(unittest.TestCase):
    """counter_assertions: audits_written != actual written files --> failed."""

    def test_audits_written_false_when_file_exists_exits_one(self):
        """Claiming audits_written=0 while an audit file was actually
        written must fail."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")
            audit_dir = os.path.join(tmpdir, "audit_out")
            os.makedirs(audit_dir)

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": str(_ROOT / "AGENTS.md"), "kind": "doc"},
                ],
                audit__files_read=2,
                audit__audits_written=1,
                audit__tokens_used=100,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--repo-root", str(_ROOT),
                        "--audit-dir", audit_dir,
                    ])

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["counter_assertions"]
            self.assertGreater(proc["failed"], 0,
                               "audits_written discrepancy must fail")


# ════════════════════════════════════════════════════════════════════════════
# Enforceability -- procedure 4
# ════════════════════════════════════════════════════════════════════════════

class TestEnforceabilityAdapter(unittest.TestCase):
    """enforceability: adapter path on 18 ids --> pass, ME=16, LS=2."""

    def test_adapter_passes_with_expected_class_distribution(self):
        """Using real inventory with --guarantee-path adapter yields
        guarantee_classes == {ME:16, PP:0, LS:2}."""
        vfy = _vfy()

        with open(_INVENTORY_PATH, "r") as f:
            inv_data = json.load(f)

        items = inv_data["items"]
        self.assertEqual(len(items), 18, "inventory must have exactly 18 ids")

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            enforceability = {}
            for item in items:
                gid = item["id"]
                acl = item.get("guarantee_class", {}).get("adapter", "")
                enforceability[gid] = acl

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": str(_ROOT / "AGENTS.md"), "kind": "doc"},
                ],
                audit__files_read=2,
                audit__enforceability=enforceability,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--guarantee-path", "adapter",
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "pass")
            self.assertEqual(result["guarantee_path"], "adapter")
            gc = result["guarantee_classes"]
            self.assertEqual(gc.get("MACHINE ENFORCED"), 16)
            self.assertEqual(gc.get("PROSE POLICY"), 0)
            self.assertEqual(gc.get("LLM SELF-MONITORED"), 2)

            proc = result["procedures"]["enforceability"]
            self.assertGreater(proc["passed"], 0)
            self.assertEqual(proc["failed"], 0)


class TestEnforceabilityFallback(unittest.TestCase):
    """enforceability: fallback path on 18 ids --> pass, ME=2, PP=11, LS=5."""

    def test_fallback_passes_with_expected_class_distribution(self):
        """Using --guarantee-path fallback yields ME=2, PP=11, LS=5."""
        vfy = _vfy()

        with open(_INVENTORY_PATH, "r") as f:
            inv_data = json.load(f)

        items = inv_data["items"]

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            enforceability = {}
            for item in items:
                gid = item["id"]
                acl = item.get("guarantee_class", {}).get("fallback", "")
                enforceability[gid] = acl

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": str(_ROOT / "AGENTS.md"), "kind": "doc"},
                ],
                audit__files_read=2,
                audit__enforceability=enforceability,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--guarantee-path", "fallback",
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "pass")
            self.assertEqual(result["guarantee_path"], "fallback")
            gc = result["guarantee_classes"]
            self.assertEqual(gc.get("MACHINE ENFORCED"), 2)
            self.assertEqual(gc.get("PROSE POLICY"), 11)
            self.assertEqual(gc.get("LLM SELF-MONITORED"), 5)

            proc = result["procedures"]["enforceability"]
            self.assertGreater(proc["passed"], 0)
            self.assertEqual(proc["failed"], 0)


class TestEnforceabilityClassSubstitution(unittest.TestCase):
    """enforceability: one id class changed --> failed, exit 1."""

    def test_substituted_class_exits_one(self):
        """Changing the adapter class of one id causes enforceability fail."""
        vfy = _vfy()

        with open(_INVENTORY_PATH, "r") as f:
            inv_data = json.load(f)

        items = inv_data["items"]

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            enforceability = {}
            for item in items:
                gid = item["id"]
                acl = item.get("guarantee_class", {}).get("adapter", "")
                if gid == items[0]["id"]:
                    acl = "TOTALLY WRONG CLASS"
                enforceability[gid] = acl

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": str(_ROOT / "AGENTS.md"), "kind": "doc"},
                ],
                audit__files_read=2,
                audit__enforceability=enforceability,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--guarantee-path", "adapter",
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "fail")
            proc = result["procedures"]["enforceability"]
            self.assertGreater(proc["failed"], 0)


class TestEnforceabilityIncompleteIds(unittest.TestCase):
    """enforceability: fewer than 18 ids --> failed."""

    def test_only_seventeen_ids_exits_one(self):
        """Providing only 17 ids instead of 18 must cause fail."""
        vfy = _vfy()

        with open(_INVENTORY_PATH, "r") as f:
            inv_data = json.load(f)

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            enforceability = {}
            for item in inv_data["items"][:17]:  # only 17
                gid = item["id"]
                acl = item.get("guarantee_class", {}).get("adapter", "")
                enforceability[gid] = acl

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": str(_ROOT / "AGENTS.md"), "kind": "doc"},
                ],
                audit__files_read=2,
                audit__enforceability=enforceability,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--guarantee-path", "adapter",
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "fail")
            proc = result["procedures"]["enforceability"]
            self.assertGreater(proc["failed"], 0)


# ════════════════════════════════════════════════════════════════════════════
# Fail-closed -- procedure 5
# ════════════════════════════════════════════════════════════════════════════

class TestFailClosedManifestMissingPass(unittest.TestCase):
    """fail_closed: manifest_missing + []ranked_ids + valid error_kind -->
    pass, exit 0."""

    def test_manifest_missing_passes(self):
        """gap_type manifest_missing with empty ranked_ids and legal
        error_kind must not cause any fail_closed violation."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            fake_hash = "b" * 64

            env = _build_envelope(
                output__manifest_sha256=fake_hash,
                output__gap__core__gap_type="manifest_missing",
                output__gap__core__error_kind="not_found",
                output__ranked_ids=[],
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
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "pass")


class TestFailClosedPartialWithEmptyIds(unittest.TestCase):
    """fail_closed: gap_type partial + []ranked_ids without budget_stop -->
    fail, exit 1."""

    def test_partial_without_budget_stop_exits_one(self):
        """gap_type=partial with empty ranked_ids fires the 'no partial
        results' rule."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            fake_hash = "c" * 64

            env = _build_envelope(
                output__manifest_sha256=fake_hash,
                output__gap__core__gap_type="partial",
                output__ranked_ids=[],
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
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "fail")
            proc = result["procedures"]["fail_closed"]
            self.assertGreater(proc["failed"], 0)


class TestFailClosedInvalidErrorKind(unittest.TestCase):
    """fail_closed: error_kind outside enum --> fail."""

    def test_unknown_error_kind_exits_one(self):
        """An error_kind not in the allowed enum must cause fail_closed fail."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            fake_hash = "d" * 64

            env = _build_envelope(
                output__manifest_sha256=fake_hash,
                output__gap__core__gap_type="manifest_missing",
                output__gap__core__error_kind="banana",
                output__ranked_ids=[],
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
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "fail")
            proc = result["procedures"]["fail_closed"]
            self.assertGreater(proc["failed"], 0)


# ════════════════════════════════════════════════════════════════════════════
# Verdict structure
# ════════════════════════════════════════════════════════════════════════════

class TestVerdictStructure(unittest.TestCase):
    """Verdict schema: 5 procedures, correct keys, totals coherent."""

    def test_six_procedures_with_required_keys(self):
        """Every verdict carries exactly 6 procedure entries, each with
        passed, failed, violations."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            enforceability = {}
            with open(_INVENTORY_PATH, "r") as f:
                inv = json.load(f)
            for item in inv["items"]:
                enforceability[item["id"]] = item.get(
                    "guarantee_class", {}).get("adapter", "")

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[],
                audit__files_read=1,
                audit__enforceability=enforceability,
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
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())

            self.assertIn("verdict", result)
            self.assertIn("guarantee_path", result)
            self.assertIn("procedures", result)
            self.assertIn("totals", result)

            expected_procs = {
                "hash_replay", "citation_drill", "counter_assertions",
                "injection_guard", "enforceability", "fail_closed",
            }
            self.assertEqual(set(result["procedures"].keys()), expected_procs)

            for pname, pdata in result["procedures"].items():
                self.assertIn("passed", pdata)
                self.assertIn("failed", pdata)
                self.assertIn("violations", pdata)
                self.assertIsInstance(pdata["violations"], list)

            total_passed = sum(
                p["passed"] for p in result["procedures"].values())
            total_failed = sum(
                p["failed"] for p in result["procedures"].values())
            self.assertEqual(result["totals"]["assertions_passed"],
                             total_passed)
            self.assertEqual(result["totals"]["assertions_failed"],
                             total_failed)

            self.assertEqual(result["guarantee_path"], "adapter")


class TestVerdictStructureExplicitGuaranteePath(unittest.TestCase):
    """guarantee_path field mirrors the --guarantee-path flag value."""

    def test_guarantee_path_reflects_flag(self):
        """--guarantee-path fallback must produce guarantee_path='fallback'."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            enforceability = {}
            with open(_INVENTORY_PATH, "r") as f:
                inv = json.load(f)
            for item in inv["items"]:
                enforceability[item["id"]] = item.get(
                    "guarantee_class", {}).get("fallback", "")

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[],
                audit__files_read=1,
                audit__enforceability=enforceability,
            )
            with open(env_path, "w") as f:
                json.dump(env, f)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    vfy.main([
                        "--envelope", env_path,
                        "--guarantee-path", "fallback",
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["guarantee_path"], "fallback")


# ════════════════════════════════════════════════════════════════════════════
# Counter assertions -- range semantics (ceiling + understated)
# ════════════════════════════════════════════════════════════════════════════

class TestCountersCeilingRange(unittest.TestCase):
    """counter_assertions: files_read must satisfy
    cited_paths + manifest <= files_read <= CEILING_FILES(40)."""

    def test_files_read_at_ceiling_with_many_sources_passes(self):
        """20 real source files + manifest → files_read=21 must
        pass (spec-precise expected value after --10 fix)."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            src_files = []
            for i in range(20):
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
                audit__files_read=21,  # exactly 20 sources + 1 manifest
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
            self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            self.assertEqual(result["verdict"], "pass")
            proc = result["procedures"]["counter_assertions"]
            self.assertEqual(proc["failed"], 0)

    def test_files_read_above_ceiling_fails(self):
        """files_read > CEILING_FILES(40) must fail."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            p = os.path.join(tmpdir, "src_00.md")
            with open(p, "w") as f:
                f.write("single source\n")

            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[{"path": p, "kind": "doc"}],
                audit__files_read=41,  # above ceiling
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
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["counter_assertions"]
            self.assertGreater(proc["failed"], 0)

    def test_files_read_understated_fails(self):
        """files_read < cited_sources + manifest must fail."""
        vfy = _vfy()

        with tempfile.TemporaryDirectory() as tmpdir:
            p1 = os.path.join(tmpdir, "src_01.md")
            p2 = os.path.join(tmpdir, "src_02.md")
            for fp in [p1, p2]:
                with open(fp, "w") as f:
                    f.write("source\n")

            env_path = os.path.join(tmpdir, "env.json")

            actual_hash = _sha256_file(_REAL_MANIFEST)

            # 2 sources + 1 manifest = at least 3, but claim 0
            env = _build_envelope(
                output__manifest_sha256=actual_hash,
                output__gap__core__gap_type="none",
                output__sources=[
                    {"path": p1, "kind": "doc"},
                    {"path": p2, "kind": "doc"},
                ],
                audit__files_read=0,  # understated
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
            self.assertEqual(ctx.exception.code, 1)

            result = json.loads(buf.getvalue())
            proc = result["procedures"]["counter_assertions"]
            self.assertGreater(proc["failed"], 0)


# ════════════════════════════════════════════════════════════════════════════
# Import discipline -- text scan of verify source
# ════════════════════════════════════════════════════════════════════════════

class TestImportDiscipline(unittest.TestCase):
    """Textual scan of selector_verify.py for forbidden sub-strings.
    skipWhenAbsent because the file doesn't exist yet (red baseline)."""

    FORBIDDEN_STRINGS_LIST = [
        "format_library",
        "sub"+"process",
        "socket",
    ]

    @unittest.skipUnless(os.path.isfile(_VERIFY_PATH),
                         "Verify file does not exist yet (baseline)")
    def test_no_forbidden_substrings_in_verify_source(self):
        """selector_verify.py source must not contain forbidden words."""
        src = pathlib.Path(_VERIFY_PATH).read_text(encoding="utf-8")
        for word in self.FORBIDDEN_STRINGS_LIST:
            self.assertNotIn(word, src,
                             f"Forbidden substring '{word}' found")


if __name__ == "__main__":
    unittest.main()
