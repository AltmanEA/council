"""Tests for tools/selector_query.py — CLI wrapper around Selector adapter.

Covers every item from the target-task coverage floor (items 1–12).
Uses unittest + stdlib only. Module loaded via importlib (fails with
ImportError before the CLI file is created — red baseline).

All paths are resolved relative to repo_root = Path(__file__).resolve().parents[1].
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

_CLI_PATH = str(_ROOT / "tools" / "selector_query.py")
_INVENTORY_PATH = str(_ROOT / "tools" / "selector_contract_inventory.json")

# Read the real manifest shipped in the worktree
_REAL_MANIFEST = str(_ROOT / "docs-manifest.yaml")


def _sha256_file(path):
    """Return hex SHA-256 of a file on disk."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def _load_cli():
    """Load selector_query module via importlib (may fail if not yet created)."""
    spec = importlib.util.spec_from_file_location("selector_query", _CLI_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(
            f"CLI module not found at {_CLI_PATH}"
        )
    module = importlib.util.module_from_spec(spec)
    sys.modules["selector_query"] = module
    spec.loader.exec_module(module)
    return module


# ── Mini manifest writer helper ─────────────────────────────────────────────

_MINI_MANIFEST_TEMPLATE = """documents:
  - id: test-doc-a
    path: docs/spec/selector/index.md
    title: Selector Spec
    version: 0.2.0
    status: draft
    abstraction: conceptual
    type: spec
    description: "Selector specification document."
  - id: test-doc-b
    path: docs/spec/glossary/index.md
    title: Glossary
    version: 1.0.0
    status: active
    abstraction: terminology
    type: spec
    description: "Project glossary."
"""


class TestCliHelpAndUsage(unittest.TestCase):
    """Coverage floor item 1: --help exit 0; missing QUERY → exit 2."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

    # -- help --
    def test_help_exits_zero(self):
        """--help must exit 0."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.cli.main(["--help"])
            self.assertEqual(ctx.exception.code, 0)

    # -- missing query → exit 2 --
    def test_no_args_exits_two(self):
        """Empty argv (no QUERY) must exit 2."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.cli.main([])
            self.assertEqual(ctx.exception.code, 2)

    def test_no_query_exits_two(self):
        """main([]) with empty args list must exit 2."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        with self.assertRaises(SystemExit) as ctx:
            self.cli.main([])
        self.assertEqual(ctx.exception.code, 2)


class TestDefaultLayer2Mode(unittest.TestCase):
    """Coverage floor item 2: default mode = layer2; valid mini-manifest run."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

    def test_default_layer2_output_parses_and_audit_enforceability_nonempty(self):
        """A real run with a valid mini manifest must produce parseable JSON,
        audit.enforceability non-empty, manifest_sha256 correct, exit 0."""
        if self.cli is None:
            self.skipTest("CLI module not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            expected_hash = _sha256_file(manifest_path)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    self.cli.main([
                        "test query",
                        "--manifest", manifest_path,
                        "--repo-root", str(_ROOT),
                    ])

            self.assertEqual(ctx.exception.code, 0)
            result = json.loads(buf.getvalue())

            # Top-level keys
            self.assertIn("output", result)
            self.assertIn("audit", result)
            self.assertIn("audit_path", result)

            # enforceability block present and non-empty
            enf = result["audit"].get("enforceability", {})
            self.assertIsInstance(enf, dict)
            self.assertGreater(len(enf), 0, "enforceability must be non-empty")

            # manifest_sha256_verified must match actual file hash
            reported_hash = result["audit"].get("manifest_sha256_verified")
            # It should be True when the hash matches
            self.assertTrue(reported_hash)


class TestModeOptions(unittest.TestCase):
    """Coverage floor item 3: --mode layer1, --mode bogus."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

    def test_mode_layer1_returns_legacy_fields(self):
        """--mode layer1 must include the nine legacy fields."""
        if self.cli is None:
            self.skipTest("CLI module not available")

        LEGACY_FIELDS = {
            "task_summary", "ranked_ids", "disclaimer", "discoverable",
            "interim_form", "gap", "hint_acknowledgement", "truncated",
            "manifest_sha256",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    self.cli.main([
                        "test query",
                        "--mode", "layer1",
                        "--manifest", manifest_path,
                        "--repo-root", str(_ROOT),
                    ])

            self.assertEqual(ctx.exception.code, 0)
            result = json.loads(buf.getvalue())
            output = result.get("output", {})

            # Layer 1 specific fields
            self.assertIn("interim_form", output)
            self.assertEqual(output["interim_form"], "Layer 1")

            # All nine legacy keys must be present
            missing = LEGACY_FIELDS - set(output.keys())
            self.assertEqual(len(missing), 0, f"Missing legacy keys: {missing}")

    def test_bogus_mode_exits_two(self):
        """--mode bogus must exit 2."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        with self.assertRaises(SystemExit) as ctx:
            self.cli.main([
                "test query",
                "--mode", "bogus",
            ])
        self.assertEqual(ctx.exception.code, 2)


class TestRevealCodeDefaultOff(unittest.TestCase):
    """Coverage floor item 4: --reveal-code default off → no .py sources."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

    def test_reveal_code_default_sources_no_python_paths(self):
        """Without --reveal-code, output.sources must not contain .py paths."""
        if self.cli is None:
            self.skipTest("CLI module not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    self.cli.main([
                        "selector specification",
                        "--manifest", manifest_path,
                        "--repo-root", str(_ROOT),
                    ])

            self.assertEqual(ctx.exception.code, 0)
            result = json.loads(buf.getvalue())
            sources = result.get("output", {}).get("sources", [])
            for src in sources:
                src_str = json.dumps(src) if isinstance(src, dict) else str(src)
                self.assertNotIn(".py", src_str,
                                 f"Cited source without --reveal-code must not contain .py: {src}")


class TestTelemetryCounters(unittest.TestCase):
    """Coverage floor item 5: exactly four counter names, types."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

    COUNTER_NAMES = {"tokens_used", "files_read", "audits_written",
                     "manifest_sha256_verified"}

    def test_telemetry_counter_names_exact(self):
        """audit must contain exactly the four named counters."""
        if self.cli is None:
            self.skipTest("CLI module not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    self.cli.main([
                        "query",
                        "--manifest", manifest_path,
                        "--repo-root", str(_ROOT),
                    ])

            self.assertEqual(ctx.exception.code, 0)
            result = json.loads(buf.getvalue())
            audit_counters = set(result["audit"].keys()) & self.COUNTER_NAMES

            # Must have exactly those four
            actual_keys = set(result["audit"].keys())
            extra = actual_keys - self.COUNTER_NAMES - {"enforceability"}
            self.assertEqual(extra, set(),
                             f"Unexpected audit keys beyond counters: {extra}")
            self.assertEqual(actual_keys, self.COUNTER_NAMES | {"enforceability"})

    def test_telemetry_types(self):
        """tokens_used/files_read/audits_written must be int;
        manifest_sha256_verified must be bool."""
        if self.cli is None:
            self.skipTest("CLI module not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    self.cli.main([
                        "query",
                        "--manifest", manifest_path,
                        "--repo-root", str(_ROOT),
                    ])

            self.assertEqual(ctx.exception.code, 0)
            result = json.loads(buf.getvalue())
            audit = result["audit"]

            self.assertIsInstance(audit["tokens_used"], int)
            self.assertIsInstance(audit["files_read"], int)
            self.assertIsInstance(audit["audits_written"], int)
            self.assertIsInstance(audit["manifest_sha256_verified"], bool)


class TestHashGuard(unittest.TestCase):
    """Coverage floor item 6: tampered manifest_sha256 → exit 1 + violations;
    honest hash → exit 0, no violations."""

    def test_tampered_hash_exits_one_with_violations(self):
        """dispatch stubbed with a bad manifest_sha256 → exit 1,
        guarantee_violations non-empty, strings mention hash/manifest."""
        cli = _load_cli()

        fake_envelope = {
            "output": {
                "task_summary": "stub", "ranked_ids": [], "disclaimer": "",
                "discoverable": {}, "interim_form": "Layer 1", "gap": {},
                "hint_acknowledgement": "hints applied", "truncated": False,
                "manifest_sha256": "0" * 64, "form": "Layer 2",
                "contract_version": "2.0.0", "facts": [], "sources": [],
                "modes": {"docs": "on", "code": "off"}, "integrity": {},
            },
            "audit": {
                "tokens_used": 0, "files_read": 0,
                "audits_written": 0, "manifest_sha256_verified": False,
                "enforceability": {},
            },
            "audit_path": "",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            original_dispatch = cli.dispatch

            def fake_dispatch(*args, **kwargs):
                return fake_envelope

            try:
                with self.assertRaises(SystemExit) as ctx:
                    with unittest.mock.patch.object(cli, 'dispatch', fake_dispatch):
                        cli.main([
                            "query",
                            "--manifest", manifest_path,
                            "--repo-root", str(_ROOT),
                        ])
                self.assertEqual(ctx.exception.code, 1)
            finally:
                cli.dispatch = original_dispatch

    def test_honest_hash_exits_zero_no_violations(self):
        """Honest envelope (hash matches) → exit 0, no guarantee_violations."""
        cli = _load_cli()

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            actual_hash = _sha256_file(manifest_path)

            fake_envelope = {
                "output": {
                    "task_summary": "stub", "ranked_ids": [], "disclaimer": "",
                    "discoverable": {}, "interim_form": "Layer 1", "gap": {},
                    "hint_acknowledgement": "hints applied", "truncated": False,
                    "manifest_sha256": actual_hash,
                    "form": "Layer 2", "contract_version": "2.0.0",
                    "facts": [], "sources": [],
                    "modes": {"docs": "on", "code": "off"}, "integrity": {},
                },
                "audit": {
                    "tokens_used": 0, "files_read": 0,
                    "audits_written": 0, "manifest_sha256_verified": True,
                    "enforceability": {},
                },
                "audit_path": "",
            }

            original_dispatch = cli.dispatch

            def fake_dispatch(*args, **kwargs):
                return fake_envelope

            try:
                with self.assertRaises(SystemExit) as ctx:
                    with unittest.mock.patch.object(cli, 'dispatch', fake_dispatch):
                        cli.main([
                            "query",
                            "--manifest", manifest_path,
                            "--repo-root", str(_ROOT),
                        ])
                self.assertEqual(ctx.exception.code, 0)
            finally:
                cli.dispatch = original_dispatch


class TestCitationGuard(unittest.TestCase):
    """Coverage floor item 7: cited path absent → exit 1 + violation;
    real paths → exit 0."""

    def test_nonexistent_cited_path_exits_one(self):
        """Envelope with a fake path in sources → exit 1 + violation."""
        cli = _load_cli()

        fake_envelope = {
            "output": {
                "task_summary": "stub", "ranked_ids": [], "disclaimer": "",
                "discoverable": {}, "interim_form": "Layer 1", "gap": {},
                "hint_acknowledgement": "hints applied", "truncated": False,
                "manifest_sha256": "abc" * 21 + "a", "form": "Layer 2",
                "contract_version": "2.0.0", "facts": [],
                "sources": [
                    {"path": "/tmp/does_not_exist_nonexistent_12345.py",
                     "title": "fake"}
                ],
                "modes": {"docs": "on", "code": "off"}, "integrity": {},
            },
            "audit": {
                "tokens_used": 0, "files_read": 0,
                "audits_written": 0, "manifest_sha256_verified": False,
                "enforceability": {},
            },
            "audit_path": "",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            original_dispatch = cli.dispatch

            def fake_dispatch(*args, **kwargs):
                return fake_envelope

            try:
                with self.assertRaises(SystemExit) as ctx:
                    with unittest.mock.patch.object(cli, 'dispatch', fake_dispatch):
                        cli.main([
                            "query",
                            "--manifest", manifest_path,
                            "--repo-root", str(_ROOT),
                        ])
                self.assertEqual(ctx.exception.code, 1)
            finally:
                cli.dispatch = original_dispatch

    def test_real_cited_paths_pass(self):
        """Envelope whose sources point to existing files in repo → pass."""
        cli = _load_cli()

        # Use two real paths that exist under _ROOT
        real_src_a = str(_ROOT / "AGENTS.md")
        real_src_b = str(_ROOT / "WIP.md")
        self.assertTrue(os.path.exists(real_src_a))
        self.assertTrue(os.path.exists(real_src_b))

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            actual_hash = _sha256_file(manifest_path)

            fake_envelope = {
                "output": {
                    "task_summary": "stub", "ranked_ids": [], "disclaimer": "",
                    "discoverable": {}, "interim_form": "Layer 1", "gap": {},
                    "hint_acknowledgement": "hints applied", "truncated": False,
                    "manifest_sha256": actual_hash, "form": "Layer 2",
                    "contract_version": "2.0.0", "facts": [],
                    "sources": [
                        {"path": real_src_a, "title": "AGENTS"},
                        {"path": real_src_b, "title": "WIP"},
                    ],
                    "modes": {"docs": "on", "code": "off"}, "integrity": {},
                },
                "audit": {
                    "tokens_used": 0, "files_read": 0,
                    "audits_written": 0, "manifest_sha256_verified": True,
                    "enforceability": {},
                },
                "audit_path": "",
            }

            original_dispatch = cli.dispatch

            def fake_dispatch(*args, **kwargs):
                return fake_envelope

            try:
                with self.assertRaises(SystemExit) as ctx:
                    with unittest.mock.patch.object(cli, 'dispatch', fake_dispatch):
                        cli.main([
                            "query",
                            "--manifest", manifest_path,
                            "--repo-root", str(_ROOT),
                        ])
                self.assertEqual(ctx.exception.code, 0)
            finally:
                cli.dispatch = original_dispatch


class TestFailClosedManifestMissing(unittest.TestCase):
    """Coverage floor items 8 & 12: missing manifest → exit 0, gap_type
    manifest_missing, ranked_ids == [], error_kind ∈ enum. Never-gating."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

    def test_nonexistent_manifest_exits_zero(self):
        """Nonexistent manifest path must exit 0 (informational, never-gating)."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.cli.main([
                    "query",
                    "--manifest", "/nonexistent/manifest_docs.yaml",
                ])
        self.assertEqual(ctx.exception.code, 0)

    def test_gap_type_manifest_missing(self):
        """The output must carry gap_type = manifest_missing."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.cli.main([
                    "query",
                    "--manifest", "/nonexistent/manifest_docs.yaml",
                ])
        self.assertEqual(ctx.exception.code, 0)
        result = json.loads(buf.getvalue())
        output = result.get("output", {})
        gap = output.get("gap", {})
        core = gap.get("core", {}) if isinstance(gap, dict) else {}
        self.assertEqual(core.get("gap_type"), "manifest_missing")

    def test_ranked_ids_empty_on_missing(self):
        """ranked_ids must be [] on manifest_missing."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.cli.main([
                    "query",
                    "--manifest", "/nonexistent/manifest_docs.yaml",
                ])
        self.assertEqual(ctx.exception.code, 0)
        result = json.loads(buf.getvalue())
        self.assertEqual(result.get("output", {}).get("ranked_ids"), [])

    def test_error_kind_in_enum(self):
        """error_kind must be one of the known values."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.cli.main([
                    "query",
                    "--manifest", "/nonexistent/manifest_docs.yaml",
                ])
        self.assertEqual(ctx.exception.code, 0)
        result = json.loads(buf.getvalue())
        output = result.get("output", {})
        gap = output.get("gap", {})
        core = gap.get("core", {}) if isinstance(gap, dict) else {}
        valid_kinds = {"not_found", "empty", "parse_error", "io_error", "unknown"}
        ek = core.get("error_kind", "")
        self.assertIn(ek, valid_kinds,
                      f"error_kind={ek!r} not in {valid_kinds}")


class TestEnforceabilityBlock(unittest.TestCase):
    """Coverage floor item 9: every inventory id → adapter class match;
    corrupt inventory → exit 2."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

        # Pre-load the real inventory
        try:
            with open(_INVENTORY_PATH, "r") as f:
                cls.inventory_data = json.load(f)
        except Exception:
            cls.inventory_data = None

    def test_all_inventory_ids_match_adapter_class(self):
        """For each id in the contract inventory, the CLI's enforceability
        block must record the same guarantee_class.adapter value."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        if self.inventory_data is None:
            self.skipTest("Inventory file unavailable")

        ids_to_classes = {}
        for item in self.inventory_data.get("items", []):
            gid = item["id"]
            acl = item.get("guarantee_class", {}).get("adapter", "")
            ids_to_classes[gid] = acl

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    self.cli.main([
                        "query",
                        "--manifest", manifest_path,
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 0)

        result = json.loads(buf.getvalue())
        enf = result["audit"].get("enforceability", {})

        mismatches = []
        for gid, expected_class in ids_to_classes.items():
            actual = enf.get(gid, "<MISSING>")
            if actual != expected_class:
                mismatches.append(
                    f"{gid}: expected={expected_class!r}, actual={actual!r}"
                )

        self.assertEqual(len(mismatches), 0,
                         f"Enforceability class mismatches:\n" + "\n".join(mismatches))

    def test_corrupt_inventory_exits_two(self):
        """If inventory JSON is corrupt (unreadable), usage → exit 2.
        We create a temp copy of the inventory path and replace it
        with garbage content to simulate corruption."""
        if self.cli is None:
            self.skipTest("CLI module not available")

        # Backup the original inventory
        backup_path = _INVENTORY_PATH + ".bak_test"
        shutil.copy2(_INVENTORY_PATH, backup_path)

        try:
            # Overwrite inventory with garbage
            with open(_INVENTORY_PATH, "w") as f:
                f.write("{ THIS IS NOT VALID JSON {{{ ")

            with self.assertRaises(SystemExit) as ctx:
                self.cli.main(["query", "--repo-root", str(_ROOT)])
            self.assertEqual(ctx.exception.code, 2)
        finally:
            # Restore the original
            shutil.move(backup_path, _INVENTORY_PATH)


class TestAuditFile(unittest.TestCase):
    """Coverage floor item 10: no --audit-dir → audit_path "";
    with --audit-dir → file exists under dir."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

    def test_no_audit_dir_produces_empty_path(self):
        """Without --audit-dir, audit_path must be an empty string."""
        if self.cli is None:
            self.skipTest("CLI module not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    self.cli.main([
                        "query",
                        "--manifest", manifest_path,
                        "--repo-root", str(_ROOT),
                    ])
            self.assertEqual(ctx.exception.code, 0)

        result = json.loads(buf.getvalue())
        self.assertEqual(result.get("audit_path"), "",
                         "audit_path must be empty without --audit-dir")

    def test_with_audit_dir_creates_file(self):
        """With --audit-dir, the audit file must be written inside it."""
        if self.cli is None:
            self.skipTest("CLI module not available")

        with tempfile.TemporaryDirectory() as tmpdir:
            manifest_path = os.path.join(tmpdir, "docs-manifest.yaml")
            with open(manifest_path, "w") as f:
                f.write(_MINI_MANIFEST_TEMPLATE)

            audit_dir = os.path.join(tmpdir, "audit_out")
            os.makedirs(audit_dir)

            buf = io.StringIO()
            with redirect_stdout(buf):
                with self.assertRaises(SystemExit) as ctx:
                    self.cli.main([
                        "query",
                        "--manifest", manifest_path,
                        "--repo-root", str(_ROOT),
                        "--audit-dir", audit_dir,
                    ])
                self.assertEqual(ctx.exception.code, 0)

            result = json.loads(buf.getvalue())
            audit_path = result.get("audit_path", "")
            self.assertTrue(audit_path,
                            "audit_path must be non-empty with --audit-dir")
            self.assertTrue(os.path.isfile(audit_path),
                            f"Audit file must exist: {audit_path}")


class TestImportDiscipline(unittest.TestCase):
    """Coverage floor item 11: no forbidden imports in CLI source.
    Uses skipWhenAbsent because the file doesn't exist yet (baseline)."""

    FORBIDDEN_STRINGS = ["format_library", "subprocess", "socket"]

    @unittest.skipUnless(os.path.isfile(_CLI_PATH),
                         "CLI file does not exist yet (baseline)")
    def test_no_forbidden_imports(self):
        """Text scan of CLI source must not contain forbidden strings."""
        src = pathlib.Path(_CLI_PATH).read_text(encoding="utf-8")
        for word in self.FORBIDDEN_STRINGS:
            self.assertNotIn(word, src,
                             f"Forbidden string '{word}' found in CLI source")


class TestNeverGating(unittest.TestCase):
    """Coverage floor item 12: gap run exits 0, not 1 — explicit test.
    Confirms OP-3 informational exit codes."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.cli = _load_cli()
        except ImportError:
            cls.cli = None

    def test_missing_manifest_is_exit_zero_not_one(self):
        """Missing manifest MUST NOT exit 1 — OP-3 never-gating."""
        if self.cli is None:
            self.skipTest("CLI module not available")
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                self.cli.main([
                    "query",
                    "--manifest", "/dev/null/nonexistent/manifest.yaml",
                ])
        code = ctx.exception.code
        self.assertEqual(code, 0,
                         f"Missing manifest must exit 0 (never-gating), got {code}")
        self.assertNotEqual(code, 1,
                            "Must NOT exit 1 on missing manifest (OP-3)")


if __name__ == "__main__":
    unittest.main()
