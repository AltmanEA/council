"""Telemetry counter tests for the Selector fallback wrapper (action item A2).

Consensus sess-selector-documenter-implementation-strategy, A2: the fallback
skill wrapper must report four telemetry counters in every audit record:

    tokens_used              int  — deterministic estimate of the output payload
    files_read               int  — distinct files opened for reading by the call
    audits_written           int  — audit markdown files written by the call
    manifest_sha256_verified bool — manifest checksum computed AND manifest parsed

Counters live in the returned ``audit`` dict (both layers, both the normal and
the fail-closed branch) and are rendered in a ``## Telemetry`` section of the
markdown audit file.  The ``output`` contract is untouched (additive contract:
validators see no new keys).

Uses unittest + stdlib only.  Modules loaded via importlib, matching the
adapter path (see test_selector_failclosed_contract.py).
"""
import importlib.util
import json
import os
import pathlib
import tempfile
import unittest

_ROOT = pathlib.Path(__file__).resolve().parents[1]
_RUNTIME_DIR = _ROOT / ".agents" / "skills" / "selector" / "runtime"
_LAYER2_DIR = _ROOT / ".agents" / "skills" / "selector" / "layer2"
_FIXTURE_DIR = _ROOT / ".agents" / "skills" / "selector" / "fixtures"
_MANIFEST_SAMPLE = str(_FIXTURE_DIR / "manifest.sample.yaml")
_MANIFEST_POISONED = str(_FIXTURE_DIR / "manifest.poisoned.yaml")

TELEMETRY_KEYS = (
    "tokens_used",
    "files_read",
    "audits_written",
    "manifest_sha256_verified",
)


def _load(name, path, subs=None):
    spec = importlib.util.spec_from_file_location(
        name, str(path), submodule_search_locations=subs
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    os.sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _assert_counter_types(test, audit):
    """All four counters present with correct types."""
    for key in TELEMETRY_KEYS:
        test.assertIn(key, audit, f"audit missing telemetry counter {key!r}")
    test.assertIsInstance(audit["tokens_used"], int)
    test.assertIsInstance(audit["files_read"], int)
    test.assertIsInstance(audit["audits_written"], int)
    test.assertIsInstance(audit["manifest_sha256_verified"], bool)
    test.assertGreaterEqual(audit["tokens_used"], 0)
    test.assertGreaterEqual(audit["files_read"], 0)
    test.assertGreaterEqual(audit["audits_written"], 0)


# ---------------------------------------------------------------------------
# Layer 1 — selector_runtime.run_query
# ---------------------------------------------------------------------------


class TestLayer1Telemetry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime = _load("selector_runtime", _RUNTIME_DIR / "selector_runtime.py")

    def test_counters_present_without_audit_dir(self):
        result = self.runtime.run_query(_MANIFEST_SAMPLE, "selector specification")
        _assert_counter_types(self, result["audit"])
        audit = result["audit"]
        self.assertEqual(audit["files_read"], 1)  # the manifest itself
        self.assertEqual(audit["audits_written"], 0)
        self.assertTrue(audit["manifest_sha256_verified"])
        self.assertGreater(audit["tokens_used"], 0)

    def test_counters_written_with_audit_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.runtime.run_query(
                _MANIFEST_SAMPLE,
                "selector specification",
                audit_dir=tmp,
                call_id="tel-l1-001",
            )
            _assert_counter_types(self, result["audit"])
            audit = result["audit"]
            self.assertEqual(audit["audits_written"], 1)
            self.assertTrue(result["audit_path"])
            text = _read(result["audit_path"])
            self.assertIn("## Telemetry", text)
            for key in TELEMETRY_KEYS:
                self.assertIn(f"{key}:", text)

    def test_fail_closed_counters(self):
        missing = os.path.join(str(_ROOT), "no-such-manifest-xyz.yaml")
        result = self.runtime.run_query(missing, "anything")
        _assert_counter_types(self, result["audit"])
        audit = result["audit"]
        self.assertEqual(audit["files_read"], 0)
        self.assertEqual(audit["audits_written"], 0)
        self.assertFalse(audit["manifest_sha256_verified"])

    def test_poisoned_manifest_counts_read(self):
        """Injected manifest: sanitized copy still parses → checksum verified."""
        result = self.runtime.run_query(_MANIFEST_POISONED, "anything")
        _assert_counter_types(self, result["audit"])
        audit = result["audit"]
        self.assertGreaterEqual(audit["files_read"], 1)
        self.assertTrue(audit["manifest_sha256_verified"])

    def test_unreadable_manifest_not_verified(self):
        """Directory as manifest: checksum fails → not verified, nothing read."""
        result = self.runtime.run_query(str(_FIXTURE_DIR), "anything")
        _assert_counter_types(self, result["audit"])
        audit = result["audit"]
        self.assertEqual(audit["files_read"], 0)
        self.assertFalse(audit["manifest_sha256_verified"])

    def test_telemetry_estimate_deterministic(self):
        """Same output payload → same tokens_used estimate (deterministic core)."""
        r1 = self.runtime.run_query(_MANIFEST_SAMPLE, "selector specification")
        r2 = self.runtime.run_query(_MANIFEST_SAMPLE, "selector specification")
        self.assertEqual(
            r1["audit"]["tokens_used"], r2["audit"]["tokens_used"]
        )


# ---------------------------------------------------------------------------
# Layer 2 — selector_layer2.run_query (current default)
# ---------------------------------------------------------------------------


class TestLayer2Telemetry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Preload Layer 1 first — the documented adapter dispatch path.
        cls.runtime = _load("selector_runtime", _RUNTIME_DIR / "selector_runtime.py")
        cls.layer2 = _load(
            "selector_layer2",
            _LAYER2_DIR / "selector_layer2.py",
            subs=[str(_LAYER2_DIR)],
        )

    def _run(self, manifest, audit_dir=None, **kw):
        return self.layer2.run_query(
            manifest,
            "selector specification",
            audit_dir=audit_dir,
            repo_root=str(_ROOT),
            **kw,
        )

    def test_counters_present_without_audit_dir(self):
        result = self._run(_MANIFEST_SAMPLE)
        _assert_counter_types(self, result["audit"])
        audit = result["audit"]
        self.assertGreaterEqual(audit["files_read"], 1)  # at least the manifest
        self.assertEqual(audit["audits_written"], 0)
        self.assertTrue(audit["manifest_sha256_verified"])
        self.assertGreater(audit["tokens_used"], 0)

    def test_counters_written_with_audit_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self._run(_MANIFEST_SAMPLE, audit_dir=tmp)
            _assert_counter_types(self, result["audit"])
            self.assertEqual(result["audit"]["audits_written"], 1)
            text = _read(result["audit_path"])
            self.assertIn("## Telemetry", text)
            for key in TELEMETRY_KEYS:
                self.assertIn(f"{key}:", text)

    def test_files_read_includes_scanned_docs(self):
        """With sources resolved, files_read exceeds the manifest alone."""
        result = self._run(_MANIFEST_SAMPLE)
        audit = result["audit"]
        # manifest.sample.yaml ships at least one existing doc source
        self.assertGreaterEqual(audit["files_read"], 2)

    def test_reveal_code_counts_code_reads(self):
        without = self._run(_MANIFEST_SAMPLE)
        with_code = self.layer2.run_query(
            _MANIFEST_SAMPLE,
            "selector",
            reveal_code=True,
            repo_root=str(_ROOT),
        )
        self.assertGreaterEqual(
            with_code["audit"]["files_read"],
            without["audit"]["files_read"],
        )

    def test_fail_closed_counters(self):
        missing = os.path.join(str(_ROOT), "no-such-manifest-xyz.yaml")
        result = self._run(missing)
        _assert_counter_types(self, result["audit"])
        audit = result["audit"]
        self.assertEqual(audit["files_read"], 0)
        self.assertEqual(audit["audits_written"], 0)
        self.assertFalse(audit["manifest_sha256_verified"])

    def test_telemetry_does_not_disturb_validators(self):
        """output contract untouched — validation_errors stays clean."""
        result = self._run(_MANIFEST_SAMPLE)
        self.assertEqual(result["audit"]["validation_errors"], [])
        for key in TELEMETRY_KEYS:
            self.assertNotIn(key, result["output"])


# ---------------------------------------------------------------------------
# Adapter surface — counters survive dispatch through layer2_adapter.run
# ---------------------------------------------------------------------------


class TestAdapterTelemetry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adapter = _load("selector_layer2_adapter", _RUNTIME_DIR / "layer2_adapter.py")

    def test_adapter_layer2_carries_telemetry(self):
        result = self.adapter.run(
            None, _MANIFEST_SAMPLE, "selector specification", repo_root=str(_ROOT)
        )
        _assert_counter_types(self, result["audit"])
        self.assertTrue(result["audit"]["manifest_sha256_verified"])

    def test_adapter_layer1_carries_telemetry(self):
        result = self.adapter.run("layer1", _MANIFEST_SAMPLE, "selector specification")
        _assert_counter_types(self, result["audit"])
        self.assertTrue(result["audit"]["manifest_sha256_verified"])


# ---------------------------------------------------------------------------
# Prose-contract sync — SKILL.md documents the counters (AGENTS.md §1.7)
# ---------------------------------------------------------------------------


class TestProseContract(unittest.TestCase):
    SKILL_PATH = _ROOT / ".agents" / "skills" / "selector" / "SKILL.md"
    AUDIT_TEMPLATE = _FIXTURE_DIR / "audit.template.md"

    def test_skill_documents_counters(self):
        text = _read(str(self.SKILL_PATH))
        for key in TELEMETRY_KEYS:
            self.assertIn(key, text, f"SKILL.md must name telemetry counter {key!r}")

    def test_audit_template_has_telemetry(self):
        text = _read(str(self.AUDIT_TEMPLATE))
        self.assertIn("## Telemetry", text)
        for key in TELEMETRY_KEYS:
            self.assertIn(key, text)


if __name__ == "__main__":
    unittest.main()
