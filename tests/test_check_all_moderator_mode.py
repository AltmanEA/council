#!/usr/bin/env python3
"""Tests for the brief-header mode advisory rule — dev-moderator mode accepted.

Mirrors test_check_all_brief_header.py fixture style: creates an isolated tree
with a minimal session directory holding a task brief whose Provenance header
declares ``mode: dev-moderator``.  Advisory, ceiling low, NEVER gating.

Consensus sess-v3-modcli-cycle5 (2026-12-05): ``_KNOWN_MODES`` gains
``"dev-moderator"`` so this mode is not flagged as unknown.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_all  # noqa: E402

_RULE_BASE = "brief-header"


class TestModeratorModeAdvisory(unittest.TestCase):
    """Brief-header rules accept mode: dev-moderator."""

    def _make_fixture(self, body):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        sess = os.path.join(root, "sessions", "sess-devmod")
        os.makedirs(sess)
        with open(os.path.join(sess, "task-brief.md"), "w") as fh:
            fh.write(body)
        return root

    def test_dev_moderate_mode_no_unknown_finding(self):
        """mode: dev-moderator → 0 brief-header findings."""
        body = "\n".join([
            "## Session Provenance",
            "",
            "- **worktree-path:** /tmp/sessions/sess-devmod",
            "- **mode:** `dev-moderator`",
            "- **engine:** `v2.0.0@0229e50`",
        ])
        root = self._make_fixture(body)
        findings = check_all.check_brief_header(root)
        self.assertEqual(findings, [])

    def test_dev_moderator_not_in_findings_for_any_file(self):
        """Every finding id must NOT contain 'brief-header-mode' for dev-moderator."""
        body = "\n".join([
            "## Session Provenance",
            "",
            "- **worktree-path:** /tmp/sessions/sess-devmod",
            "- **mode:** `dev-moderator`",
            "- **engine:** `v2.0.0@0229e50`",
        ])
        root = self._make_fixture(body)
        findings = check_all.check_brief_header(root)
        for f in findings:
            self.assertNotIn("mode", f.get("rule", ""))

    def test_scan_dispatches_moderator_mode(self):
        """scan(mode=…) still works; no mode-related findings for dev-moderator."""
        body = "\n".join([
            "## Session Provenance",
            "",
            "- **worktree-path:** /tmp/sessions/sess-devmod",
            "- **mode:** `dev-moderator`",
            "- **engine:** `v2.0.0@0229e50`",
        ])
        root = self._make_fixture(body)
        findings = check_all.scan(root, rules=["brief-header"])
        for f in findings:
            self.assertNotIn("mode", f.get("rule", ""))

    def test_known_modes_tuple_includes_dev_moderator(self):
        """Directly verify that _KNOWN_MODES contains dev-moderator."""
        from tools import check_all as _ca  # noqa: E402
        self.assertIn("dev-moderator", _ca._KNOWN_MODES)


if __name__ == "__main__":
    unittest.main()
