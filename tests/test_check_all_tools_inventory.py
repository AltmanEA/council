#!/usr/bin/env python3
"""Tests for the tools-inventory advisory rule (fix-list L26, run 1 SUBJ-003).

Consensus sess-fix-tool-inventories (2026-11-28): canonical tool inventory is
the `tools/README.md` tool table; the advisory verifies its rows against the
actual on-disk listing of `tools/` (verify-and-signal, never-gating). Medium
severity ceiling — same class as manifest-source-drift; the block-mode hook
greps `severity=high` and never gates on this group.

Fixture style mirrors tests/test_check_all_manifest_source_drift.py: build an
isolated tree with a minimal tools/ dir + README table, then drift reality.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_protocol  # noqa: E402

_RULE = "tools-inventory-drift"

_README = """\
# tools/ — deterministic documentation tooling

## Tools

| Tool | Purpose | Status | Contract |
| --- | --- | --- | --- |
| `alpha.py` | Does alpha. | operational | `tools/alpha.py` (CLI contract) |
| `beta.sh` | Does beta. | operational | `tools/beta.sh` |
| `hooks/pre-commit` | Hook. | operational | `tools/hooks/pre-commit` |

## Other sections

Text.
"""


class _Fixture:
    """Isolated repo with tools/ dir and a README table."""

    def __init__(self, files=("alpha.py", "beta.sh"), readme=_README):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        os.makedirs(os.path.join(self.root, "tools", "hooks"))
        for name in files:
            with open(os.path.join(self.root, "tools", name), "w") as fh:
                fh.write("#!/usr/bin/env python3\n")
        with open(os.path.join(self.root, "tools", "hooks", "pre-commit"),
                  "w") as fh:
            fh.write("#!/bin/sh\n")
        if readme is not None:
            with open(os.path.join(self.root, "tools", "README.md"), "w") as fh:
                fh.write(readme)

    def findings(self):
        return check_protocol.check_tools_inventory(self.root)


def _rules(findings):
    return [(f["rule"], f["severity"], f["file"], f["description"])
            for f in findings]


class TestToolsInventoryAdvisory(unittest.TestCase):
    def test_clean_table_no_findings(self):
        fx = _Fixture()
        self.assertEqual(fx.findings(), [])

    def test_ghost_row_reported(self):
        # README lists gamma.py that does not exist on disk
        readme = _README.replace(
            "| `hooks/pre-commit` | Hook. | operational | `tools/hooks/pre-commit` |",
            "| `hooks/pre-commit` | Hook. | operational | `tools/hooks/pre-commit` |\n"
            "| `gamma.py` | Ghost. | operational | `tools/gamma.py` |")
        fx = _Fixture(readme=readme)
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")
        self.assertIn("gamma.py", fs[0]["description"])
        self.assertIn("README", fs[0]["file"])

    def test_unlisted_disk_file_reported(self):
        # disk has delta.py the table never mentions
        fx = _Fixture(files=("alpha.py", "beta.sh", "delta.py"))
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["severity"], "medium")
        self.assertIn("delta.py", fs[0]["description"])

    def test_archived_rows_not_required_on_disk(self):
        # archived rows point into tools/archive/ — existence is not required
        # at tools/ top level (they are history rows, not inventory)
        readme = _README.replace(
            "| `hooks/pre-commit` | Hook. | operational | `tools/hooks/pre-commit` |",
            "| `hooks/pre-commit` | Hook. | operational | `tools/hooks/pre-commit` |\n"
            "| `old_tool.py` | **RETIRED** | archived | `tools/archive/old_tool.py` |")
        fx = _Fixture(readme=readme)
        # old_tool.py is on neither top-level disk nor archive — still silent:
        # archived-status rows are exempt from the disk-listing parity
        self.assertEqual(fx.findings(), [])

    def test_non_code_entries_exempt(self):
        # README.md, tests/, archive/, state/ live under tools/ but are not
        # inventory rows and must not be flagged as unlisted tools
        fx = _Fixture()
        os.makedirs(os.path.join(fx.root, "tools", "tests", "fixtures"))
        os.makedirs(os.path.join(fx.root, "tools", "archive"))
        os.makedirs(os.path.join(fx.root, "tools", "state"))
        with open(os.path.join(fx.root, "tools", "state", "classify_log.jsonl"),
                  "w") as fh:
            fh.write("{}\n")
        self.assertEqual(fx.findings(), [])

    def test_hooks_dir_not_required_as_row(self):
        # hooks/ entries are rows by convention but the dir itself is exempt
        fx = _Fixture()
        self.assertEqual(fx.findings(), [])

    def test_missing_readme_no_findings(self):
        # no README, nothing to check (other rules own README existence)
        fx = _Fixture(readme=None)
        self.assertEqual(fx.findings(), [])

    def test_severity_ceiling_medium(self):
        # combined drift stays ≤ medium (never-gating contract)
        readme = _README.replace(
            "| `beta.sh` | Does beta. | operational | `tools/beta.sh` |",
            "| `beta.sh` | Does beta. | operational | `tools/beta.sh` |\n"
            "| `ghost.py` | Ghost | operational | `tools/ghost.py` |")
        fx = _Fixture(files=("alpha.py", "beta.sh", "extra.py"), readme=readme)
        fs = fx.findings()
        self.assertEqual(len(fs), 2)
        self.assertTrue(all(f["severity"] == "medium" for f in fs))

    def test_registered_in_rule_groups(self):
        self.assertIn("tools-inventory", check_protocol.RULE_GROUPS)
        self.assertEqual(
            check_protocol.RULE_GROUPS["tools-inventory"], {_RULE})

    def test_scan_dispatches_group(self):
        # group token is accepted by scan() and reaches the check
        fx = _Fixture(files=("alpha.py", "beta.sh", "orphan.py"))
        findings = check_protocol.scan(fx.root, rules=["tools-inventory"])
        self.assertTrue(any(f["rule"] == _RULE for f in findings))


if __name__ == "__main__":
    unittest.main()
