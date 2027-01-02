#!/usr/bin/env python3
"""Tests for the ca3-skipguard advisory rule (fix-list L28, BLG-sess-doc-1).

Consensus sess-fix-ca3-skipguard (2026-11-29): the fallback orchestrator may
silently skip the mandatory CA-3 (Hybrid Grill) clarification pass, leaving
neither a trace artifact nor a documented reason. The advisory flags a task
brief that DECLARES intent (`enable_clarification_pass: true`) yet carries
neither a `ca3-clarify.jsonl` trace in its session dir nor a
`ca3_skipped`/`ca3_skip_reason` line. Verify-and-signal: it certifies the
EXistence of documentation, not classification correctness (the latter would
recreate circular self-validation). Medium ceiling — never-gating; the
blocking pre-flight stays BLG-sess-doc-4.

Fixture style mirrors tests/test_check_all_tools_inventory.py: build an
isolated tree with a minimal sessions/<id>/ layout, then vary reality.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_protocol  # noqa: E402

_RULE = "ca3-skipguard"

_INTENT = """\
# Session Task Brief

- **enable_clarification_pass:** `true`
- Session Goal: do the thing.
"""

_INTENT_FALSE = """\
# Session Task Brief

- **enable_clarification_pass:** `false`
- Session Goal: do the thing.
"""

_SKIP_LINE = """\
- **ca3_skipped:** true  <!-- reason: meta-task-exemption -->
- **ca3_skip_reason:** meta
"""


class _Fixture:
    """Isolated repo with a single session dir holding a task brief."""

    def __init__(self, brief=_INTENT, *, trace=False, extra_briefs=None,
                 session="sess-demo"):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        self.sess = os.path.join(self.root, "sessions", session)
        os.makedirs(self.sess)
        if brief is not None:
            with open(os.path.join(self.sess, "task-brief.md"), "w") as fh:
                fh.write(brief)
        if extra_briefs:
            for name, text in extra_briefs.items():
                with open(os.path.join(self.sess, name), "w") as fh:
                    fh.write(text)
        if trace:
            sa = os.path.join(self.sess, "service-agents")
            os.makedirs(sa)
            with open(os.path.join(sa, "ca3-clarify.jsonl"), "w") as fh:
                fh.write('{"type":"signal_input"}\n')

    def findings(self):
        return check_protocol.check_ca3_skipguard(self.root)


def _first(findings):
    return findings[0]["rule"], findings[0]["severity"], findings[0]["file"]


class TestCa3SkipguardAdvisory(unittest.TestCase):
    def test_no_intent_no_findings(self):
        # default-false briefs opt out of the pass → nothing to guarantee
        fx = _Fixture(brief=_INTENT_FALSE)
        self.assertEqual(fx.findings(), [])

    def test_intent_with_trace_clean(self):
        # pass ran and left its trace → silent
        fx = _Fixture(brief=_INTENT, trace=True)
        self.assertEqual(fx.findings(), [])

    def test_intent_with_skip_line_clean(self):
        # skip documented via ca3_skipped / ca3_skip_reason → silent
        fx = _Fixture(brief=_INTENT + "\n" + _SKIP_LINE)
        self.assertEqual(fx.findings(), [])

    def test_silent_skip_reported(self):
        # intent declared, no trace, no skip line → the defect class
        fx = _Fixture(brief=_INTENT)
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        rule, sev, file = _first(fs)
        self.assertEqual(rule, _RULE)
        self.assertEqual(sev, "medium")
        self.assertIn("sessions/sess-demo/task-brief.md", file.replace("\\", "/"))

    def test_trace_in_session_root_counts(self):
        # ca3-clarify.jsonl may sit at sessions/<id>/ (not only service-agents/)
        fx = _Fixture(brief=_INTENT, trace=False)
        with open(os.path.join(fx.sess, "ca3-clarify.jsonl"), "w") as fh:
            fh.write("{}\n")
        self.assertEqual(fx.findings(), [])

    def test_skip_reason_only_line_counts(self):
        # a bare ca3_skip_reason line (no ca3_skipped) is sufficient
        fx = _Fixture(brief=_INTENT + "\n- **ca3_skip_reason:** simple\n")
        self.assertEqual(fx.findings(), [])

    def test_amended_brief_also_scanned(self):
        # task-brief-amended.md declaring intent without trace/skip → flagged
        fx = _Fixture(brief=_INTENT_FALSE,
                      extra_briefs={"task-brief-amended.md": _INTENT})
        fs = fx.findings()
        self.assertEqual(len(fs), 1)
        self.assertIn("task-brief-amended.md", fs[0]["file"].replace("\\", "/"))

    def test_intent_inline_colon_equals_variants(self):
        # tolerant parsing: enable_clarification_pass: true / = true / backticks
        for body in (
                "- enable_clarification_pass: true\n",
                "enable_clarification_pass = true\n",
                "- `enable_clarification_pass`: true\n"):
            fx = _Fixture(brief="# Brief\n" + body)
            self.assertEqual(len(fx.findings()), 1, body)

    def test_intent_false_variants_not_flagged(self):
        for body in (
                "- enable_clarification_pass: false\n",
                "- **enable_clarification_pass:** `false`\n"):
            fx = _Fixture(brief="# Brief\n" + body)
            self.assertEqual(fx.findings(), [], body)

    def test_severity_ceiling_medium(self):
        # two offending briefs across sessions stay ≤ medium (never-gating)
        root = os.path.join(tempfile.mkdtemp(), "repo")
        for sid in ("sess-a", "sess-b"):
            d = os.path.join(root, "sessions", sid)
            os.makedirs(d)
            with open(os.path.join(d, "task-brief.md"), "w") as fh:
                fh.write(_INTENT)
        fs = check_protocol.check_ca3_skipguard(root)
        self.assertEqual(len(fs), 2)
        self.assertTrue(all(f["severity"] == "medium" for f in fs))

    def test_no_sessions_dir_no_findings(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        os.makedirs(root, exist_ok=True)
        self.assertEqual(check_protocol.check_ca3_skipguard(root), [])

    def test_unreadable_brief_skipped(self):
        # missing file mid-listing must not crash the scan (never-crash contract)
        fx = _Fixture(brief=_INTENT)
        fs = fx.findings()
        self.assertEqual(len(fs), 1)  # sanity
        # now corrupt: remove the file the finder just listed
        os.remove(os.path.join(fx.sess, "task-brief.md"))
        self.assertEqual(fx.findings(), [])

    def test_skip_reason_only_with_annotation_counts(self):
        # a ca3_skip_reason line whose value carries a trailing annotation
        # (dash or parenthetical) still documents the skip
        for line in (
                "- **ca3_skip_reason:** `meta` — исследовательский консилиум\n",
                "- ca3_skip_reason: simple - note\n",
                "- **ca3_skip_reason:** operator (облегчённый протокол)\n"):
            fx = _Fixture(brief=_INTENT + "\n" + line)
            self.assertEqual(fx.findings(), [], line)

    def test_skip_skipped_with_annotation_counts(self):
        fx = _Fixture(brief=_INTENT + "\n- **ca3_skipped:** true — meta\n")
        self.assertEqual(fx.findings(), [])

    def test_skip_reason_prose_like_value_not_declaration(self):
        # `ca3_skip_reason: meta is documented` is prose, not a declaration:
        # the trailing text is neither a parenthetical nor a dash annotation
        fx = _Fixture(
            brief=_INTENT + "\nca3_skip_reason: meta is documented\n")
        self.assertEqual(len(fx.findings()), 1)

    def test_prose_mention_not_flagged(self):
        # a PROSE mention of `enable_clarification_pass: true` inside a bullet
        # (followed by more words) is a declaration site reference, NOT a
        # field declaration — must not fire (historical false-positive guard).
        prose = (
            "# Brief\n\n"
            "- CA-3 is toggled by scenario\n"
            "  `enable_clarification_pass: true`; scenarios never spawn agents\n")
        fx = _Fixture(brief=prose)
        self.assertEqual(fx.findings(), [])

    def test_declaration_with_note_still_flagged(self):
        # field followed by a parenthetical note is still a declaration
        fx = _Fixture(brief="# Brief\n- **enable_clarification_pass:** `true` "
                            "(full protocol)\n")
        self.assertEqual(len(fx.findings()), 1)

    def test_registered_in_rule_groups(self):
        self.assertIn("ca3-skipguard", check_protocol.RULE_GROUPS)
        self.assertEqual(check_protocol.RULE_GROUPS["ca3-skipguard"], {_RULE})

    def test_scan_dispatches_group(self):
        fx = _Fixture(brief=_INTENT)
        findings = check_protocol.scan(fx.root, rules=["ca3-skipguard"])
        self.assertTrue(any(f["rule"] == _RULE for f in findings))

    def test_scan_group_token_normalized(self):
        # underscores / case are normalized to the kebab token (scan contract)
        fx = _Fixture(brief=_INTENT)
        findings = check_protocol.scan(fx.root, rules=["ca3_skipguard"])
        self.assertTrue(any(f["rule"] == _RULE for f in findings))


if __name__ == "__main__":
    unittest.main()
