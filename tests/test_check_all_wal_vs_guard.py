#!/usr/bin/env python3
"""Tests for the wal-vs-guard advisory rule.

Consensus sess-v3-r3-guard-rails (REC-4): wal.jsonl without a complete
pre/post pair of ``starter-ritual`` transitions when a task brief declares
Provenance intent → project-wide advisory ``medium``.

Fixture style mirrors tests/test_check_all_ca3_skipguard.py: build an
isolated tree with a minimal sessions/<id>/ layout, then vary reality.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_all  # noqa: E402

_RULE = "wal-vs-guard"

# ── Brief templates ──────────────────────────────────────────────────────────

_SESSION_ACTIVE_PROVENANCE_HEADING = """\
# Session Task Brief

## Session Provenance

- worktree-path: /home/pn/projects/council-dev
- mode: dev-dogfood
- engine: draft@abc1234
"""

_SESSION_ACTIVE_INLINE = """\
# Session Task Brief

- session: sess-x
- mode: dev-engine
- engine: v2.0.0@0229e50
"""

_TEMPLATE_BRIEF_EMPTY_PROVENANCE = """\
# Session Task Brief

## Session Provenance

- worktree-path:
- mode:
- engine:
"""

_NO_PROVENANCE = """\
# Session Task Brief

Just a plain brief, no provenance at all.
"""


def _wal_lines(records):
    """Join list of dicts as JSONL lines."""
    return "\n".join(json.dumps(r) for r in records) + "\n"


class _Fixture:
    """Isolated repo with a single session dir holding a task brief and optionally wal.jsonl."""

    def __init__(self, brief="", *, wal=None, session="sess-demo"):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        self.sess = os.path.join(self.root, "sessions", session)
        os.makedirs(self.sess)
        if brief:
            with open(os.path.join(self.sess, "task-brief.md"), "w") as fh:
                fh.write(brief)
        if wal is not None:
            with open(os.path.join(self.sess, "wal.jsonl"), "w") as fh:
                fh.write(wal)

    def findings(self):
        return check_all.check_wal_vs_guard(self.root)


class TestWalVsGuardAdvisory(unittest.TestCase):

    # ── 1. Active brief + complete pre/post pair → 0 findings ───────────

    def test_active_brief_complete_pair_zero_findings(self):
        """Test case 1: session-active brief with full starter-ritual pre/post pair → silent."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "pre"},
                {"transition": "starter-ritual", "status": "post"},
            ])
        )
        self.assertEqual(fx.findings(), [])

    # ── 2. Active brief, missing starter-ritual entirely → 1 finding ───

    def test_active_brief_no_starter_ritual_at_all(self):
        """Test case 2: session-active brief, wal.jsonl has NO record for starter-ritual → exactly 1 finding."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "other-transition", "status": "done"},
            ])
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")
        self.assertIn("task-brief.md", fs[0]["file"])

    # ── 3. Pre without post → finding ──────────────────────────────────

    def test_pre_without_post(self):
        """Test case 3: wal.jsonl has pre but no post → finding."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "pre"},
            ])
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")

    # ── 4. Post without pre → finding ──────────────────────────────────

    def test_post_without_pre(self):
        """Test case 4: wal.jsonl has post but no pre → finding."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "starter-ritual", "status": "post"},
            ])
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")

    # ── 5. wal.jsonl missing at all → finding ──────────────────────────

    def test_wal_jsonl_missing(self):
        """Test case 5: active brief present but no wal.jsonl → finding."""
        fx = _Fixture(brief=_SESSION_ACTIVE_PROVENANCE_HEADING, wal=None)
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "medium")

    # ── 6. Template (empty provenance) → ignored ──────────────────────

    def test_template_brief_ignored(self):
        """Test case 6: brief with empty/missing provenance → 0 findings, even without wal.jsonl."""
        fx = _Fixture(brief=_TEMPLATE_BRIEF_EMPTY_PROVENANCE, wal=None)
        self.assertEqual(fx.findings(), [])

    # ── 7a. Garbage in wal.jsonl does NOT crash ───────────────────────

    def test_garbage_in_wal_does_not_crash(self):
        """Test case 7a: invalid lines in wal.jsonl do not crash scan."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal="this is not json\n{broken}\ngarbage\n"
        )
        self.assertIsInstance(fx.findings(), list)

    # ── 7b. Garbage + valid complete pair → 0 findings ────────────────

    def test_garbage_with_valid_pair_zero_findings(self):
        """Test case 7b: garbage mixed with a valid complete pair → 0 findings."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal="garbage\n"
                + _wal_lines([
                    {"transition": "starter-ritual", "status": "pre"},
                    {"transition": "starter-ritual", "status": "post"},
                ])
        )
        self.assertEqual(fx.findings(), [])

    # ── 8. Registration ───────────────────────────────────────────────

    def test_registered_in_rule_groups(self):
        """Test case 8: check_all.RULE_GROUPS['wal-vs-guard'] == {'wal-vs-guard'}."""
        self.assertIn(_RULE, check_all.RULE_GROUPS)
        self.assertEqual(check_all.RULE_GROUPS[_RULE], {_RULE})

    # ── 9. Filtered scan returns only wal-vs-guard findings ───────────

    def test_scan_dispatches_group(self):
        """Test case 9: scan(root, rules=['wal-vs-guard']) returns only wal-vs-guard findings."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([{"transition": "foo", "status": "bar"}])
        )
        findings = check_all.scan(fx.root, rules=[_RULE])
        # We should get exactly 1 finding from this fixture
        self.assertTrue(len(findings) >= 1)
        # All returned findings must be our rule
        self.assertTrue(all(f["rule"] == _RULE for f in findings))

    # ── 10. Other transition types don't count as starter-ritual pair ─

    def test_other_transition_no_false_positive(self):
        """Test case 10: other transition labels do not satisfy the pair predicate."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([
                {"transition": "ATOMICITY-SLOT", "status": "pre"},
                {"transition": "ATOMICITY-SLOT", "status": "post"},
            ])
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)

    # ── Inline identity-style provenance also works ───────────────────

    def test_inline_provenance_identity(self):
        """Also check that inline `- session: <val>` style makes brief active."""
        fx = _Fixture(
            brief=_SESSION_ACTIVE_INLINE,
            wal=None  # no wal → should find
        )
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)

    # ── No sessions dir ──────────────────────────────────────────────

    def test_no_sessions_dir(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        os.makedirs(root, exist_ok=True)
        self.assertEqual(check_all.check_wal_vs_guard(root), [])

    # ── Unreadable brief skipped ─────────────────────────────────────

    def test_unreadable_brief_skipped(self):
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=_wal_lines([])
        )
        self.assertEqual(len(fx.findings()), 1)  # sanity
        os.remove(os.path.join(fx.sess, "task-brief.md"))
        self.assertEqual(fx.findings(), [])

    # ── Severity ceiling medium ──────────────────────────────────────

    def test_severity_ceiling_medium(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        for sid in ("sess-a", "sess-b"):
            d = os.path.join(root, "sessions", sid)
            os.makedirs(d)
            with open(os.path.join(d, "task-brief.md"), "w") as fh:
                fh.write(_SESSION_ACTIVE_PROVENANCE_HEADING)
        fs = check_all.check_wal_vs_guard(root)
        self.assertEqual(len(fs), 2)
        self.assertTrue(all(f["severity"] == "medium" for f in fs))

    # ── Scan group token normalisation ───────────────────────────────

    def test_scan_group_token_normalized(self):
        fx = _Fixture(
            brief=_SESSION_ACTIVE_PROVENANCE_HEADING,
            wal=None
        )
        findings = check_all.scan(fx.root, rules=["wal_vs_guard"])
        self.assertTrue(any(f["rule"] == _RULE for f in findings))


if __name__ == "__main__":
    unittest.main()
