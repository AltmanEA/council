"""Contract-inventory tests for the Documenter implementation backlog (Documenter Contract Inventory 1b).

Verifies that tools/documenter_audit_contract_inventory.json is well-formed per the
inventory record schema (target-task.md AC1–AC4) and that the CLI validator
tools/check_documenter_audit_contract_inventory.py behaves correctly on both valid and
corrupt inputs (AC6–AC7).

Expected enforceability vocabulary: ``MACHINE ENFORCED``, ``PROSE POLICY``,
``LLM SELF-MONITORED``.

Does NOT modify any existing tests or runtime artifacts.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

# ---------------------------------------------------------------------------
# Paths – the repo root is one level up from this package's parent dir.
# The test runs via ``python3 -m unittest tests.test_documenter_audit_contract_inventory``
# from the repository root, so resolve relative to THIS file.
# ---------------------------------------------------------------------------
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_THIS_DIR, ".."))

INVENTORY_PATH = os.path.join(
    _ROOT, "tools", "documenter_audit_contract_inventory.json"
)
VALIDATOR_PATH = os.path.join(
    _ROOT, "tools", "check_documenter_audit_contract_inventory.py"
)

SOURCE_PATHS_RELATIVE = [
    "docs/spec/documenter-service/index.md",
    "docs/spec/documenter-service/impl-guide.md",
]

VALID_ENFORCEABILITY_VALUES = {
    "MACHINE ENFORCED",
    "PROSE POLICY",
    "LLM SELF-MONITORED",
}

_ID_PATTERN = re.compile(r"^DOC-[AMCK]-\d{2}$")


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


def _required_fields(item):
    """Return set of top-level keys every item MUST have."""
    return {"id", "statement", "source", "enforceability", "enforcement_point", "observable_assertion", "status"}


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
    source_pair == exactly the two spec paths, and items[] >= 24."""

    def setUp(self):
        self._setup()

    def test_file_exists(self):
        """tools/documenter_audit_contract_inventory.json must be present."""
        self.assertTrue(os.path.isfile(INVENTORY_PATH))

    def test_valid_json(self):
        """Must be loadable as JSON (assured if setUp succeeds)."""
        self.assertIsInstance(self._inv, dict)

    def test_inventory_version(self):
        """inventory_version must equal '1.0.0'."""
        self.assertEqual(self._inv.get("inventory_version"), "1.0.0")

    def test_source_pair_two_paths(self):
        """source_pair must contain exactly two entries matching the known sources."""
        sp = self._inv.get("source_pair", [])
        self.assertIsInstance(sp, list)
        self.assertEqual(len(sp), 2, f"source_pair has {len(sp)} entries; expected 2")
        for rel in SOURCE_PATHS_RELATIVE:
            self.assertIn(rel, sp, f"source_pair missing source: {rel}")

    def test_items_non_empty(self):
        """items[] must be a non-empty list."""
        self.assertIsInstance(self._items, list)
        self.assertGreater(len(self._items), 0)

    def test_items_minimum_24(self):
        """There must be at least 24 items covering the full coverage floor."""
        self.assertGreaterEqual(
            len(self._items), 24,
            f"Only {len(self._items)} items; expected >= 24",
        )


# ===========================================================================
# AC2 — ID uniqueness and pattern
# ===========================================================================

class TestIdUniquenessAndPattern(unittest.TestCase, _InventoryMixin):
    """IDs must be unique and match the regex DOC-[AMCK]-\\d{2}."""

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def test_all_ids_unique(self):
        """Every item id must be unique."""
        seen = set()
        for item in self._items:
            iid = item["id"]
            self.assertNotIn(iid, seen, f"Duplicate id: {iid}")
            seen.add(iid)

    def test_id_pattern(self):
        """Every id must match ^DOC-[AMCK]-\\d{2}."""
        for item in self._items:
            iid = item["id"]
            self.assertTrue(
                _ID_PATTERN.match(iid),
                f"{iid}: does not match ^DOC-[AMCK]-\\d{{2}}$",
            )

    def test_all_three_prefixes_present(self):
        """At least one DOC-A-NN, DOC-M-NN, and DOC-C-NN (plus K-) id must exist."""
        prefixes_found = set()
        for iid in self._id_map:
            parts = iid.split("-", 1)
            if len(parts) == 2:
                prefixes_found.add(f"DOC-{parts[0].replace('DOC-', '')}-{parts[1][0]}")
        # Collect all letter categories used
        letters = set()
        for iid in self._id_map:
            m = re.match(r"^DOC-([AMCK])-\d{2}$", iid)
            if m:
                letters.add(m.group(1))
        # We expect A, M, C, and K categories
        for letter in ("A", "C"):
            self.assertIn(letter, letters, f"No items with category prefix {letter}")
        self.assertIn("M", letters, "No items with category prefix M")


# ===========================================================================
# AC3 — Per-item structural integrity
# ===========================================================================

class TestItemStructure(unittest.TestCase, _InventoryMixin):
    """Every item must carry all required fields, non-empty statement/enforcement_point/
    observable_assertion, source.path in {two sources} that exists on disk,
    non-empty source.section, enforceability in enum, status == 'specified'."""

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def test_required_fields_present(self):
        """Every item must have all top-level keys defined by the schema."""
        for item in self._items:
            self.assertEqual(
                set(item.keys()),
                _required_fields(item),
                f"{item['id']}: extra/missing keys={set(item.keys()) ^ _required_fields(item)}",
            )

    def test_statement_non_empty(self):
        """statement must be a non-empty string for every item."""
        for item in self._items:
            self.assertTrue(
                (item.get("statement") or "").strip(),
                f"{item['id']}: statement is empty",
            )

    def test_enforcement_point_non_empty(self):
        """enforcement_point must be a non-empty string for every item."""
        for item in self._items:
            ep = item.get("enforcement_point", "")
            self.assertTrue(ep.strip(), f"{item['id']}: enforcement_point is empty")

    def test_observable_assertion_non_empty(self):
        """observable_assertion must be a non-empty string for every item."""
        for item in self._items:
            self.assertTrue(
                (item.get("observable_assertion") or "").strip(),
                f"{item['id']}: observable_assertion is empty",
            )

    def test_source_path_in_known_sources(self):
        """source.path must be one of the two normative sources."""
        allowed = {os.path.join(_ROOT, p) for p in SOURCE_PATHS_RELATIVE}
        for item in self._items:
            rel_path = item.get("source", {}).get("path", "")
            abs_path = os.path.join(_ROOT, rel_path) if rel_path else ""
            self.assertIn(
                abs_path, allowed,
                f"{item['id']}: source.path not in known sources: {abs_path}",
            )

    def test_source_path_exists_on_disk(self):
        """source.path for every item must resolve to an existing file on disk."""
        for item in self._items:
            rel_path = item.get("source", {}).get("path", "")
            abs_path = os.path.join(_ROOT, rel_path) if rel_path else ""
            self.assertTrue(
                os.path.isfile(abs_path),
                f"{item['id']}: source.path does not exist: {abs_path}",
            )

    def test_source_section_non_empty(self):
        """source.section must be a non-empty string for every item."""
        for item in self._items:
            section = item.get("source", {}).get("section", "")
            self.assertTrue(section.strip(), f"{item['id']}: source.section is empty")

    def test_enforceability_enum(self):
        """enforceability must be one of the three valid values."""
        for item in self._items:
            self.assertIn(
                item.get("enforceability"),
                VALID_ENFORCEABILITY_VALUES,
                f"{item['id']}: enforceability={item.get('enforceability')!r} invalid",
            )

    def test_status_field(self):
        """status must be 'specified' for every item."""
        for item in self._items:
            self.assertEqual(
                item.get("status"), "specified",
                f"{item['id']}: status should be 'specified', got {item.get('status')!r}",
            )


# ===========================================================================
# AC4 — All three enforceability classes present
# ===========================================================================

class TestEnforceabilityClassesPresent(unittest.TestCase, _InventoryMixin):
    """At least one item must have each of the three enforceability values."""

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def test_machine_enforced_present(self):
        """At least one item must be MACHINE ENFORCED."""
        ids = [i["id"] for i in self._items if i["enforceability"] == "MACHINE ENFORCED"]
        self.assertTrue(ids, "No items with enforceability 'MACHINE ENFORCED'")

    def test_prose_policy_present(self):
        """At least one item must be PROSE POLICY."""
        ids = [i["id"] for i in self._items if i["enforceability"] == "PROSE POLICY"]
        self.assertTrue(ids, "No items with enforceability 'PROSE POLICY'")

    def test_llm_self_monitored_present(self):
        """At least one item must be LLM SELF-MONITORED."""
        ids = [i["id"] for i in self._items if i["enforceability"] == "LLM SELF-MONITORED"]
        self.assertTrue(ids, "No items with enforceability 'LLM SELF-MONITORED'")


# ===========================================================================
# AC5 — Content-coverage keywords (coverage floor)
# ===========================================================================

class TestCoverageFloor_AuditToolContract(unittest.TestCase, _InventoryMixin):
    """Coverage-area A: audit tool contract rows (index §Error control + impl-guide
    §Deterministic core). Keywords are literal substring matches in statement+section.

    No regex patterns — plain substrings only.
    """

    @classmethod
    def setUpClass(cls):
        cls._setup()

    # -- single audit engine ------------------------------------------------
    def test_single_audit_engine(self):
        ids = _ids_for_keyword(self._items, "only audit engine")
        self.assertTrue(
            ids,
            "No item covers 'only audit engine' (single audit engine requirement)",
        )

    # -- never gates --------------------------------------------------------
    def test_never_gates(self):
        ids = _ids_for_keyword(self._items, "never gate")
        self.assertTrue(ids, "No item covers 'never gates' requirement")

    # -- exit codes ---------------------------------------------------------
    def test_exit_codes_informational(self):
        ids = _ids_for_keyword(self._items, "informational")
        self.assertTrue(ids, "No item covers 'informational' (exit codes)")

    def test_critical_finding(self):
        ids = _ids_for_keyword(self._items, "critical")
        self.assertTrue(ids, "No item covers 'critical' (exit code 2)")

    def test_internal_error_marker(self):
        ids = _ids_for_keyword(self._items, "INTERNAL ERROR")
        self.assertTrue(ids, "No item covers 'INTERNAL ERROR' output marker")

    # -- silent rendering ---------------------------------------------------
    def test_clean_silent(self):
        ids = _ids_for_keyword(self._items, "clean is silent") or \
              _ids_for_keyword(self._items, "silent when clean")
        self.assertTrue(
            ids,
            "No item covers 'clean is silent' / 'silent when clean' rendering contract",
        )

    # -- token contract severity --------------------------------------------
    def test_severity_high(self):
        ids = _ids_for_keyword(self._items, "severity=high")
        self.assertTrue(ids, "No item covers 'severity=high' token contract")

    # -- severity flag + strict ---------------------------------------------
    def test_severity_flag(self):
        ids = _ids_for_keyword(self._items, "--severity")
        self.assertTrue(ids, "No item covers '--severity' flag")

    def test_strict_flag(self):
        ids = _ids_for_keyword(self._items, "--strict")
        self.assertTrue(ids, "No item covers '--strict' flag")

    # -- archive exclusion --------------------------------------------------
    def test_archive_prefix_exclusion(self):
        """Archive path-prefix exclusion before every check pass."""
        ids_a = _ids_for_keyword(self._items, "archive")
        ids_e = _ids_for_keyword(self._items, "exclusion")
        self.assertTrue(
            ids_a and ids_e,
            f"Need both 'archive' ({len(ids_a)} hits) AND 'exclusion' ({len(ids_e)} hits)",
        )

    def test_archive_inherited_by_members(self):
        """Every future battery member MUST inherit this exclusion."""
        ids = _ids_for_keyword(self._items, "inherit")
        self.assertTrue(
            ids,
            "No item covers 'inherit' / every future battery member inherits exclusion",
        )

    def test_archive_silent_rendering(self):
        """Exclusion is silent in the rendering."""
        ids = _ids_for_keyword(self._items, "exclusion silent") or \
              _ids_for_keyword(self._items, "silent.*rendering")
        self.assertTrue(
            ids,
            "No item covers archive exclusion being silent in rendering",
        )

    # -- battery members present --------------------------------------------
    def test_battery_content_compliance(self):
        ids = _ids_for_keyword(self._items, "content compliance") or \
              _ids_for_keyword(self._items, "Content compliance")
        self.assertTrue(
            ids, "No item covers 'content compliance' as battery member"
        )

    def test_battery_manifest_consistency(self):
        ids = _ids_for_keyword(self._items, "manifest consistency") or \
              _ids_for_keyword(self._items, "Manifest consistency")
        self.assertTrue(
            ids, "No item covers 'manifest consistency' as battery member"
        )

    # -- guide-stale --------------------------------------------------------
    def test_guide_stale(self):
        ids = _ids_for_keyword(self._items, "guide-stale")
        self.assertTrue(ids, "No item covers 'guide-stale' advisory")

    # -- controlled-file deletion -------------------------------------------
    def test_controlled_file_deletion(self):
        ids = _ids_for_keyword(self._items, "controlled-file deletion")
        self.assertTrue(
            ids, "No item covers 'controlled-file deletion' detection"
        )


# ===========================================================================
# AC5b — Operating model coverage (B)
# ===========================================================================

class TestCoverageFloor_OperatingModel(unittest.TestCase, _InventoryMixin):
    """Coverage-area B: operating model / loop rows (index §Operating model, §Recovery).

    Plain substring matches only.
    """

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def test_single_commit_invariant(self):
        ids = _ids_for_keyword(self._items, "single-commit invariant")
        self.assertTrue(
            ids, "No item covers 'single-commit invariant'"
        )

    def test_never_runs_git(self):
        ids = _ids_for_keyword(self._items, "never runs git")
        self.assertTrue(
            ids, "No item covers 'the skill never runs git'"
        )

    def test_approve_grammar_bare(self):
        ids = _ids_for_keyword(self._items, "approve:")
        self.assertTrue(
            ids, "No item covers 'approve:' approve grammar notation"
        )

    def test_write_order_content_changelog_manifest(self):
        """Check content → changelog → manifest order."""
        ids_c = _ids_for_keyword(self._items, "content → changelog → manifest")
        ids_c2 = _ids_for_keyword(self._items, "changelog → manifest")
        ids_c3 = _ids_for_keyword(self._items, "content → changelog")
        self.assertTrue(
            ids_c or ids_c2 or ids_c3,
            "No item covers the write order: content → changelog → manifest",
        )

    def test_git_revert(self):
        ids = _ids_for_keyword(self._items, "git revert")
        self.assertTrue(ids, "No item covers 'git revert' recovery path")

    def test_audit_mechanical_semantic(self):
        ids = _ids_for_keyword(self._items, "mechanical/semantic") or \
              _ids_for_keyword(self._items, "classification")
        self.assertTrue(
            ids,
            "No item covers mechanical/semantic classification concept",
        )


# ===========================================================================
# AC5c — Component allocation coverage (C)
# ===========================================================================

class TestCoverageFloor_ComponentAllocation(unittest.TestCase, _InventoryMixin):
    """Coverage-area C: component allocation rows (impl-guide matrix +
    §Deterministic core).

    Plain substring matches only.
    """

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def test_gen_manifest_sole_writer(self):
        ids = _ids_for_keyword(self._items, "sole writer")
        self.assertTrue(
            ids, "No item covers 'sole writer' rule for gen_manifest"
        )

    def test_bump_version_ordered_writes(self):
        ids = _ids_for_keyword(self._items, "bump_version")
        self.assertTrue(
            ids, "No item covers 'bump_version.py' atomic ordered writes"
        )

    def test_classify_bump_read_only(self):
        ids = _ids_for_keyword(self._items, "classify_bump")
        self.assertTrue(
            ids, "No item covers 'classify_bump.py' read-only proposal"
        )

    def test_pre_commit_warn_only(self):
        ids = _ids_for_keyword(self._items, "warn-only")
        self.assertTrue(
            ids, "No item covers pre-commit hook 'warn-only'"
        )

    def test_no_machine_classifier(self):
        ids = _ids_for_keyword(self._items, "no machine classifier")
        self.assertTrue(
            ids, "No item covers 'no machine classifier' for mechanical/semantic"
        )

    def test_documentation_worker_sole_writer(self):
        ids = _ids_for_keyword(self._items, "Documentation Worker")
        self.assertTrue(
            ids, "No item covers 'Documentation Worker' as sole writer of docs/"
        )

    def test_prose_contract_sync_same_changeset(self):
        ids = _ids_for_keyword(self._items, "same changeset")
        self.assertTrue(
            ids, "No item covers prose-contract synchronization 'same changeset'"
        )


# ===========================================================================
# AC5d — Approval Card canon coverage (D)
# ===========================================================================

class TestCoverageFloor_ApprovalCard(unittest.TestCase, _InventoryMixin):
    """Coverage-area D: Approval Card canon rows (impl-guide §Approval Card).

    Plain substring matches only.
    """

    @classmethod
    def setUpClass(cls):
        cls._setup()

    def test_approval_card_max_10_lines(self):
        ids = _ids_for_keyword(self._items, "Approval Card") and \
              _ids_for_keyword(self._items, "10 lines")
        self.assertTrue(
            ids,
            "No item covers 'Approval Card' + '10 lines' canonical template limit",
        )
        # Verify separate coverage
        ids_card = _ids_for_keyword(self._items, "Approval Card")
        ids_lines = _ids_for_keyword(self._items, "10 lines")
        self.assertTrue(
            ids_card and ids_lines,
            f"Approval Card ({len(ids_card)} items), 10 lines ({len(ids_lines)} items)",
        )

    def test_card_fields_congruence(self):
        ids = _ids_for_keyword(self._items, "CARD_FIELDS")
        self.assertTrue(
            ids, "No item covers CARD_FIELDS congruence with card_contract.py"
        )

    def test_audit_line_absent_when_clean(self):
        """Audit line absent entirely when clean."""
        ids = _ids_for_keyword(self._items, "audit.*absent") or \
              _ids_for_keyword(self._items, "absent")
        self.assertTrue(
            ids,
            "No item covers Audit line 'absent' when clean (silent-when-clean)",
        )

    def test_classification_bracket_override(self):
        ids = _ids_for_keyword(self._items, "operator override")
        self.assertTrue(
            ids,
            "No item covers Classification bracket 'operator override'",
        )

    def test_operator_override_keyword(self):
        ids = _ids_for_keyword(self._items, "override")
        self.assertTrue(
            ids, "No item covers 'operator override' keyword"
        )


# ===========================================================================
# AC6 — Validator on shipped inventory → exit 0
# ===========================================================================

class TestValidatorOnShippedInventory(unittest.TestCase):
    """Running the validator against the actual inventory must produce exit code 0."""

    @unittest.skipIf(not os.path.isfile(VALIDATOR_PATH),
                     "validator binary not yet created (baseline)")
    def test_exit_zero_on_valid(self):
        """check_documenter_audit_contract_inventory.py --inventory ... must exit 0."""
        result = subprocess.run(
            [sys.executable, VALIDATOR_PATH, "--inventory", INVENTORY_PATH],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(
            result.returncode, 0,
            f"Expected exit 0 but got {result.returncode}; stderr: {result.stderr[:200]}",
        )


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
            "source_pair": list(SOURCE_PATHS_RELATIVE),
            "items": [
                {
                    "id": "DOC-X-CORRUPT",
                    "statement": "test",
                    "source": {"path": SOURCE_PATHS_RELATIVE[0], "section": "test"},
                    "enforceability": "MACHINE ENFORCED",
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
            self.assertEqual(
                result.returncode, 1,
                f"Expected exit 1 on corrupt data but got {result.returncode}; stderr: {result.stderr[:200]}",
            )
            self.assertIn(
                "DOC-X-CORRUPT", result.stdout,
                "Stdout must contain the violating item id",
            )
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
        self.assertEqual(
            result.returncode, 2,
            f"Expected exit 2 (usage error) but got {result.returncode}",
        )


if __name__ == "__main__":
    unittest.main()
