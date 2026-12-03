"""Contract-inventory tests for the Selector implementation backlog (Selector Contract Inventory 1a).

Verifies that tools/selector_contract_inventory.json is well-formed per the inventory
record schema (target-task.md AC1–AC4) and that the CLI validator
tools/check_selector_contract_inventory.py behaves correctly on both valid and corrupt
inputs (AC6–AC7).

The expected inventory items are derived from three normative sources:

* ``docs/spec/selector/index.md`` §Guarantees matrix — 10 rows → SEL-I-01 … SEL-I-10
* ``.opencode/agents/selector.md`` rules 8–9 → SEL-I-08 (hash-fabrication guard),
  SEL-I-09 (citation-verification guard)
* ``.agents/skills/selector/SKILL.md`` wrapper contract → SEL-I-W01 … SEL-I-W07
  (response chain AC9, gap_type enum, budgets, ⚠ TRUNCATED, audit markers,
  fail-closed + error_kind, draft/archive labels, telemetry counters)

Expected guarantee_class vocabulary: ``MACHINE ENFORCED``, ``PROSE POLICY``,
``LLM SELF-MONITORED``.
Expected gap_type values (8 total): ``none``, ``not_found``, ``partial``,
``conflict``, ``ambiguous``, ``scope_limited``, ``budget_stop``, ``manifest_missing``.
Expected error_kind values (5 total): ``not_found``, ``empty``, ``parse_error``,
``io_error``, ``unknown``.

Does NOT modify any existing tests or runtime artifacts.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

# ---------------------------------------------------------------------------
# Paths – the repo root is one level up from this package's parent dir.
# The test runs via ``python3 -m unittest tests.test_selector_contract_inventory``
# from the repository root, so resolve relative to THIS file.
# ---------------------------------------------------------------------------
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_THIS_DIR, ".."))

INVENTORY_PATH = os.path.join(_ROOT, "tools", "selector_contract_inventory.json")
VALIDATOR_PATH = os.path.join(
    _ROOT, "tools", "check_selector_contract_inventory.py"
)

SOURCE_PATHS_RELATIVE = [
    "docs/spec/selector/index.md",
    ".opencode/agents/selector.md",
    ".agents/skills/selector/SKILL.md",
]

VALID_ENUM_VALUES = {"MACHINE ENFORCED", "PROSE POLICY", "LLM SELF-MONITORED"}

# Expected error_kind values for manifest failure gaps (SKILL.md / spec prose).
EXPECTED_ERROR_KINDS = {
    "not_found",
    "empty",
    "parse_error",
    "io_error",
    "unknown",
}


def _load_inventory_data(path=None):
    """Load and return parsed inventory JSON; raises if missing / invalid."""
    p = path or INVENTORY_PATH
    with open(p, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _item_keyword_matches(keyword, item):
    """Check if *keyword* appears in an item's statement or source section."""
    kw = keyword.lower()
    stmt = (item.get("statement", "") or "").lower()
    src_section = (item.get("source", {}).get("section", "") or "").lower()
    return kw in stmt or kw in src_section


def _ids_for_keyword(items, keyword):
    """Return list of IDs whose statement/source contains the keyword."""
    return [
        it["id"] for it in items if _item_keyword_matches(keyword, it)
    ]


# ===========================================================================
# Helper assertions shared across classes
# ===========================================================================

class _InventoryMixin:
    """Mixin that loads the inventory once per class setup."""
    @classmethod
    def _setup(cls, inv_path=None):
        cls._inv = _load_inventory_data(inv_path)
        cls._items = cls._inv.get("items", [])
        cls._id_map = {it["id"]: it for it in cls._items}


# ===========================================================================
# AC1 — Top-level structure checks
# ===========================================================================

class TestInventoryTopLevel(unittest.TestCase, _InventoryMixin):
    """Inventory file must exist, parse as JSON, have version == '1.0.0',
    generated_from contains exactly three source paths, and items[] non-empty."""

    def setUp(self):
        self._setup()

    def test_file_exists(self):
        """tools/selector_contract_inventory.json must be present."""
        self.assertTrue(os.path.isfile(INVENTORY_PATH))

    def test_valid_json(self):
        """Must be loadable as JSON (assured if setUp succeeds)."""
        self.assertIsInstance(self._inv, dict)

    def test_inventory_version(self):
        """inventory_version must equal '1.0.0'."""
        self.assertEqual(self._inv.get("inventory_version"), "1.0.0")

    def test_generated_from_three_sources(self):
        """generated_from must contain exactly three entries matching SOURCE_PATHS."""
        gf = self._inv.get("generated_from", [])
        self.assertIsInstance(gf, list)
        self.assertEqual(len(gf), 3)
        for rel in SOURCE_PATHS_RELATIVE:
            self.assertIn(rel, gf, f"generated_from missing source: {rel}")

    def test_items_non_empty(self):
        """items[] must be a non-empty list."""
        self.assertIsInstance(self._items, list)
        self.assertGreater(len(self._items), 0)


# ===========================================================================
# AC2 — Guarantees-matrix coverage (all 10 rows)
# ===========================================================================

class TestMatrixCoverage(unittest.TestCase, _InventoryMixin):
    """All 10 guarantees-matrix rows must appear in items[].

    Matrix row IDs: SEL-I-01 … SEL-I-10.
    Wrapper-contract row IDs start with SEL-I-W..
    """

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def assert_guarantee_enum(self, val, label):
        self.assertIn(val, VALID_ENUM_VALUES, f"{label}={val!r} not in {VALID_ENUM_VALUES}")

    def _check_item_common(self, item):
        gc = item.get("guarantee_class", {})
        self.assertIn("adapter", gc, f"{item['id']}: missing guarantee_class.adapter")
        self.assertIn("fallback", gc, f"{item['id']}: missing guarantee_class.fallback")
        self.assert_guarantee_enum(gc.get("adapter"), f"{item['id']}.guarantee_class.adapter")
        self.assert_guarantee_enum(gc.get("fallback"), f"{item['id']}.guarantee_class.fallback")

    def test_matrix_ids_present(self):
        """Every SEL-I-01 … SEL-I-10 must be present in the inventory."""
        for i in range(1, 11):
            nid = f"SEL-I-{i:02d}"
            self.assertIn(nid, self._id_map, f"Matrix row {nid} missing from inventory")

    def test_all_items_have_guarantee_class(self):
        """Every item must have a guarantee_class with adapter and fallback."""
        for item in self._items:
            self._check_item_common(item)

    def test_matrix_row_count(self):
        """There must be at least 10 items carrying matrix IDs SEL-I-0N."""
        count = sum(1 for iid in self._id_map if iid.startswith("SEL-I-0"))
        self.assertGreaterEqual(count, 10, f"Only {count} SEL-I-0N items; expected >= 10")

    def test_all_items_have_source(self):
        """Every item must carry a source dict with path and section."""
        for item in self._items:
            src = item.get("source", {})
            self.assertIn("path", src, f"{item['id']}: missing source.path")
            self.assertIn("section", src, f"{item['id']}: missing source.section")


# ===========================================================================
# AC3 — Subagent guard rules (SEL-I-08, SEL-I-09) details
# ===========================================================================

class TestSubagentGuardRules(unittest.TestCase, _InventoryMixin):
    """SEL-I-08 (hash-fabrication guard) and SEL-I-09 (citation-verification guard)
    must be present with non-empty observable_assertion."""

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def test_sel_i08_present(self):
        """SEL-I-08 must exist."""
        self.assertIn("SEL-I-08", self._id_map)

    def test_sel_i09_present(self):
        """SEL-I-09 must exist."""
        self.assertIn("SEL-I-09", self._id_map)

    def test_sel_i08_has_assertion(self):
        """SEL-I-08 must have a non-empty observable_assertion."""
        item = self._id_map["SEL-I-08"]
        oa = item.get("observable_assertion", "")
        self.assertTrue(oa.strip(), "SEL-I-08 observable_assertion is empty")

    def test_sel_i09_has_assertion(self):
        """SEL-I-09 must have a non-empty observable_assertion."""
        item = self._id_map["SEL-I-09"]
        oa = item.get("observable_assertion", "")
        self.assertTrue(oa.strip(), "SEL-I-09 observable_assertion is empty")


# ===========================================================================
# AC4 — Per-item structural integrity
# ===========================================================================

class TestItemStructure(unittest.TestCase, _InventoryMixin):
    """Every item must carry: non-empty statement, existing source.path on disk,
    non-empty observable_assertion, and status='specified'."""

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def test_statement_non_empty(self):
        """statement must be a non-empty string for every item."""
        for item in self._items:
            self.assertTrue(
                (item.get("statement") or "").strip(),
                f"{item['id']}: statement is empty",
            )

    def test_observable_assertion_non_empty(self):
        """observable_assertion must be a non-empty string for every item."""
        for item in self._items:
            self.assertTrue(
                (item.get("observable_assertion") or "").strip(),
                f"{item['id']}: observable_assertion is empty",
            )

    def test_source_path_exists(self):
        """source.path for every item must resolve to an existing file on disk."""
        for item in self._items:
            rel_path = item.get("source", {}).get("path", "")
            abs_path = os.path.join(_ROOT, rel_path) if rel_path else ""
            self.assertTrue(
                os.path.isfile(abs_path),
                f"{item['id']}: source.path does not exist: {abs_path}",
            )

    def test_status_field(self):
        """status must be 'specified' for every item (cycle 1 baseline)."""
        for item in self._items:
            self.assertEqual(
                item.get("status"), "specified",
                f"{item['id']}: status should be 'specified', got {item.get('status')!r}",
            )

    def test_enforcement_point_present(self):
        """enforcement_point must be a non-empty string for every item."""
        for item in self._items:
            ep = item.get("enforcement_point", "")
            self.assertTrue(ep.strip(), f"{item['id']}: enforcement_point is empty")


# ===========================================================================
# AC5 — Wrapper-contract surface coverage
# ===========================================================================

class TestWrapperContractCoverage(unittest.TestCase, _InventoryMixin):
    """Wrapper items must cover the full selector skill-contract surface:
    response-chain elements, gap_type enum (8 values), budget constants,
    ⚠ TRUNCATED banner, audit markers, fail-closed / error_kind (5 values),
    draft/archive labels, telemetry four counters."""

    @classmethod
    def setUpClass(cls):
        cls._setup()

    # -- 8 gap_type values --------------------------------------------------

    def test_gap_type_none(self):
        ids = _ids_for_keyword(self._items, "gap_type none")
        self.assertTrue(ids, "No item mentions gap_type 'none'")

    def test_gap_type_not_found(self):
        ids = _ids_for_keyword(self._items, "not_found")
        self.assertTrue(ids, "No item covers gap_type 'not_found'")

    def test_gap_type_partial(self):
        ids = _ids_for_keyword(self._items, "gap_type partial")
        self.assertTrue(ids, "No item mentions gap_type 'partial'")

    def test_gap_type_conflict(self):
        ids = _ids_for_keyword(self._items, "conflict")
        self.assertTrue(ids, "No item mentions gap_type 'conflict'")

    def test_gap_type_ambiguous(self):
        ids = _ids_for_keyword(self._items, "gap_type ambiguous")
        self.assertTrue(ids, "No item mentions gap_type 'ambiguous'")

    def test_gap_type_scope_limited(self):
        ids = _ids_for_keyword(self._items, "scope_limited")
        self.assertTrue(ids, "No item mentions gap_type 'scope_limited'")

    def test_gap_type_budget_stop(self):
        ids = _ids_for_keyword(self._items, "budget_stop")
        self.assertTrue(ids, "No item mentions gap_type 'budget_stop'")

    def test_gap_type_manifest_missing(self):
        ids = _ids_for_keyword(self._items, "manifest_missing")
        self.assertTrue(ids, "No item mentions gap_type 'manifest_missing'")

    # -- Budget constants ---------------------------------------------------

    def test_default_tokens_4000(self):
        ids = _ids_for_keyword(self._items, "DEFAULT_TOKENS") or \
              _ids_for_keyword(self._items, "4000 token")
        self.assertTrue(ids, "No item covers DEFAULT_TOKENS=4000")

    def test_ceiling_tokens_8000(self):
        ids = _ids_for_keyword(self._items, "CEILING_TOKENS") or \
              _ids_for_keyword(self._items, "ceiling 8000")
        self.assertTrue(ids, "No item covers CEILING_TOKENS=8000")

    def test_default_files_20(self):
        ids = _ids_for_keyword(self._items, "DEFAULT_FILES") or \
              _ids_for_keyword(self._items, "20 file")
        self.assertTrue(ids, "No item covers DEFAULT_FILES=20")

    def test_ceiling_files_40(self):
        ids = _ids_for_keyword(self._items, "CEILING_FILES") or \
              _ids_for_keyword(self._items, "ceiling 40")
        self.assertTrue(ids, "No item covers CEILING_FILES=40")

    # -- ⚠ TRUNCATED banner -------------------------------------------------

    def test_truncated_banner(self):
        ids = _ids_for_keyword(self._items, "TRUNCATED")
        self.assertTrue(ids, "No item covers the ⚠ TRUNCATED banner requirement")

    # -- Audit markers ------------------------------------------------------

    def test_audit_marker_selector_audit(self):
        ids = _ids_for_keyword(self._items, "# Selector audit")
        self.assertTrue(ids, "No item covers '# Selector audit' audit header")

    def test_audit_marker_call_id(self):
        ids = _ids_for_keyword(self._items, "call_id")
        self.assertTrue(ids, "No item covers call_id in audit record")

    def test_audit_marker_manifest_sha256(self):
        ids = _ids_for_keyword(self._items, "manifest_sha256")
        self.assertTrue(ids, "No item covers manifest_sha256 in audit record")

    # -- Fail-closed + error_kind enum --------------------------------------

    def test_fail_closed_manifest_missing(self):
        ids = _ids_for_keyword(self._items, "fail.closed")
        self.assertTrue(ids, "No item covers fail-closed behavior")

    def test_error_kind_not_found(self):
        ids = _ids_for_keyword(self._items, "error_kind.*not_found") or \
              _ids_for_keyword(self._items, "error_kind not_found")
        self.assertTrue(ids, "No item covers error_kind 'not_found'")

    def test_error_kind_parse_error(self):
        ids = _ids_for_keyword(self._items, "error_kind.*parse_error") or \
              _ids_for_keyword(self._items, "error_kind parse_error")
        self.assertTrue(ids, "No item covers error_kind 'parse_error'")

    def test_draft_label(self):
        ids = _ids_for_keyword(self._items, "draft.*label") or \
              _ids_for_keyword(self._items, "status.*draft")
        self.assertTrue(ids, "No item covers draft label requirement")

    def test_archive_warning(self):
        ids = _ids_for_keyword(self._items, "archive.*historical") or \
              _ids_for_keyword(self._items, "non-authoritative")
        self.assertTrue(ids, "No item covers archive warning / historical label")

    # -- Telemetry counters -------------------------------------------------

    def test_telemetry_tokens_used(self):
        ids = _ids_for_keyword(self._items, "tokens_used")
        self.assertTrue(ids, "No item covers telemetry counter 'tokens_used'")

    def test_telemetry_files_read(self):
        ids = _ids_for_keyword(self._items, "files_read")
        self.assertTrue(ids, "No item covers telemetry counter 'files_read'")

    def test_telemetry_audits_written(self):
        ids = _ids_for_keyword(self._items, "audits_written")
        self.assertTrue(ids, "No item covers telemetry counter 'audits_written'")

    def test_telemetry_sha_verified(self):
        ids = _ids_for_keyword(self._items, "manifest_sha256_verified")
        self.assertTrue(ids, "No item covers telemetry counter 'manifest_sha256_verified'")

    # -- Response chain AC9 elements ----------------------------------------

    def test_response_chain_task_summary(self):
        ids = _ids_for_keyword(self._items, "task summary")
        self.assertTrue(ids, "No item covers response chain step: task summary")

    def test_response_chain_ranked_ids(self):
        ids = _ids_for_keyword(self._items, "ranked_ids")
        self.assertTrue(ids, "No item covers response chain step: ranked IDs")

    def test_response_chain_disclaimer(self):
        ids = _ids_for_keyword(self._items, "recommended starting set, not a boundary")
        self.assertTrue(ids, "No item covers the exact disclaimer phrase")

    def test_response_chain_interim_form(self):
        ids = _ids_for_keyword(self._items, "interim_form")
        self.assertTrue(ids, "No item covers interim_form label")


# ===========================================================================
# AC6 — Validator on shipped inventory → exit 0
# ===========================================================================

class TestValidatorOnShippedInventory(unittest.TestCase):
    """Running the validator against the actual inventory must produce exit code 0."""

    @unittest.skipIf(not os.path.isfile(VALIDATOR_PATH),
                     "validator binary not yet created (baseline)")
    def test_exit_zero_on_valid(self):
        """check_selector_contract_inventory.py --inventory ... must exit 0."""
        result = subprocess.run(
            [sys.executable, VALIDATOR_PATH, "--inventory", INVENTORY_PATH],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0,
                         f"Expected exit 0 but got {result.returncode}; stderr: {result.stderr[:200]}")


# ===========================================================================
# AC7 — Validator on corrupt inventory → exit 1, prints violating id
# ===========================================================================

class TestValidatorOnCorruptInventory(unittest.TestCase):
    """Running the validator against a deliberately broken inventory must produce
    exit code 1 and print the offending item's id on stdout."""

    @unittest.skipIf(not os.path.isfile(VALIDATOR_PATH),
                     "validator binary not yet created (baseline)")
    def test_exit_one_on_corrupt(self):
        """A JSON with an item missing observable_assertion must cause exit 1
        and print the offending item id."""
        corrupt_data = {
            "inventory_version": "1.0.0",
            "generated_from": ["a"],
            "items": [
                {
                    "id": "SEL-I-CORRUPT",
                    "statement": "test",
                    "source": {"path": "docs/spec/selector/index.md", "section": "test"},
                    "guarantee_class": {"adapter": "MACHINE ENFORCED", "fallback": "PROSE POLICY"},
                    "enforcement_point": "test",
                    "observable_assertion": "",   # intentionally empty → violation
                    "status": "specified",
                }
            ],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as fh:
            json.dump(corrupt_data, fh)
            tmp_path = fh.name

        try:
            result = subprocess.run(
                [sys.executable, VALIDATOR_PATH, "--inventory", tmp_path],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.returncode, 1,
                             f"Expected exit 1 on corrupt data but got {result.returncode}; stderr: {result.stderr[:200]}")
            self.assertIn("SEL-I-CORRUPT", result.stdout,
                          "Stdout must contain the violating item id")
        finally:
            os.unlink(tmp_path)


# ===========================================================================
# AC7b — Validator usage/internal error → exit 2
# ===========================================================================

class TestValidatorUsageError(unittest.TestCase):
    """Running the validator with no arguments (or a bad flag) must produce exit 2."""

    @unittest.skipIf(not os.path.isfile(VALIDATOR_PATH),
                     "validator binary not yet created (baseline)")
    def test_exit_two_on_bad_flag(self):
        """An unknown flag must cause argparse to exit 2."""
        result = subprocess.run(
            [sys.executable, VALIDATOR_PATH, "--bad-flag"],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 2,
                         f"Expected exit 2 (usage error) but got {result.returncode}")


if __name__ == "__main__":
    unittest.main()
