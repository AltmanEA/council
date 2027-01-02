#!/usr/bin/env python3
"""Tests for the brief-header advisory rule group (fix-list L29).

Consensus sess-v3-debt-fix4 / SUBJ-004-SUBJ-005 (2026-12-02): the Provenance
header of session task briefs is mechanically sanity-checked.  Advisory,
ceiling medium, NEVER gating.  Three mandatory invariants:

1. exempt-before-parse — briefs without a Provenance header emit zero findings.
2. header-only extraction — fields parsed only from the Provenance header block;
   prose mentions do NOT match.
3. distinct finding namespaces — every finding id prefixed "brief-header*".

Fixture style mirrors tests/test_check_all_ca3_skipguard.py: isolated tree with
a minimal sessions/<id>/ layout, varying reality per test.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_protocol  # noqa: E402

_RULE_BASE = "brief-header"

# ---------------------------------------------------------------------------
# Provenance header fragments used across fixtures
# ---------------------------------------------------------------------------

_PROVENANCE_HEADER = """\
## Session Provenance

- **worktree-path:** /tmp/sessions/{session_id}
"""

# Canonical clean engine value
_CANONICAL_ENGINE = "- **engine:** `v2.0.0@0229e50`\n"

# Alias engine values (forbidden prefixes)
_ALIAS_ENGINES = [
    "- **engine:** `v2-latest@0229e50`\n",
    "- **engine:** `v1-latest@abc1234`\n",
    "- **engine:** `latest-sha`\n",           # no @ → pin-form, not alias
    "- **engine:** `master@deadbeef`\n",
]

_PLACEHOLDER_ENGINE = "- **engine:** `draft@9662fb7`\n"

# Dogfood-clean trio
_DOGFOOD_CLEAN = """\
- **mode:** `dev-dogfood`
- **engine:** `draft@23a8186`
- **arbiter:** `v0.6.1@3d29792`
"""

# Unknown mode
_UNKNOWN_MODE = "- **mode:** `dev-hotfix`\n"

# Analyzer mismatch (Complex + false without reason)
_ANALYZER_MEDIUM = """\
- **Classification:** Complex
- **analyzer_enabled:** false
"""

# Analyzer mismatch with reason
_ANALYZER_MEDIUM_REASON = """\
- **Classification:** Complex
- **analyzer_enabled:** false (meta-task exemption)
"""

# Moderate + false → medium too
_ANALYZER_MODERATE = """\
- **Classification:** Moderate
- **analyzer_enabled:** false
"""


class _Fixture:
    """Isolated repo with a single session dir holding a task brief."""

    def __init__(self, *, body="", extra_briefs=None,
                 session="sess-demo", provenance=True):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        self.sess = os.path.join(self.root, "sessions", session)
        os.makedirs(self.sess)
        header = ""
        if provenance:
            header = _PROVENANCE_HEADER.format(session_id=session)
        content = header + body if header else body
        if content:
            with open(os.path.join(self.sess, "task-brief.md"), "w") as fh:
                fh.write(content)
        if extra_briefs:
            for name, text in extra_briefs.items():
                with open(os.path.join(self.sess, name), "w") as fh:
                    fh.write(text)

    def findings(self):
        return check_protocol.check_brief_header(self.root)


def _first(findings):
    return findings[0]["rule"], findings[0]["severity"], findings[0]["file"]


def _filter_for_file(findings, expected_filename):
    """Return findings whose 'file' key contains *expected_filename*."""
    needle = expected_filename.replace("\\", "/").replace("//", "/")
    result = []
    for f in findings:
        fp = f["file"].replace("\\", "/").replace("//", "/")
        if needle in fp:
            result.append(f)
    return result


class TestBriefHeaderAdvisory(unittest.TestCase):
    # ---- T1: alias rejection --------------------------------------------

    def test_t1_alias_v2_latest(self):
        """engine value v2-latest@… triggers brief-header-alias, medium."""
        fx = _Fixture(body=_CANONICAL_ENGINE.replace("v2.0.0", "v2-latest"))
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1, f"Expected 1 finding, got {fs}")
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-alias")
        self.assertEqual(sev, "medium")

    def test_t1_alias_v1_latest(self):
        fx = _Fixture(body="- **engine:** `v1-latest@abc1234`\n")
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-alias")
        self.assertEqual(sev, "medium")

    def test_t1_alias_master(self):
        fx = _Fixture(body="- **engine:** `master@deadbeef`\n")
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-alias")
        self.assertEqual(sev, "medium")

    # ---- T2: placeholder rejection ---------------------------------------

    def test_t2_placeholder(self):
        """draft@9662fb7 (COPY-ME stub) triggers brief-header-placeholder."""
        fx = _Fixture(body=_CANONICAL_ENGINE.replace("v2.0.0@0229e50",
                                                      "draft@9662fb7"))
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-placeholder")
        self.assertEqual(sev, "medium")

    # ---- T3: malformed pin form ------------------------------------------

    def test_t3_malformed_no_at_sign(self):
        """engine `latest-sha` (no @) triggers brief-header-pin-form."""
        fx = _Fixture(body="- **engine:** `latest-sha`\n")
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-pin-form")
        self.assertEqual(sev, "medium")

    # ---- T4: clean canonical pair ----------------------------------------

    def test_t4_clean_canonical(self):
        """Canonical semver@sha + arbiter n/a → 0 findings."""
        body = ("-" + _CANONICAL_ENGINE
                + "- **arbiter:** `n/a (не gate)`\n")
        fx = _Fixture(body=body)
        self.assertEqual(fx.findings(), [])

    # ---- T5: dogfood clean trio ------------------------------------------

    def test_t5_dogfood_clean(self):
        """mode dev-dogfood, draft@… engine, arbiter valid → 0 findings."""
        fx = _Fixture(body=_DOGFOOD_CLEAN)
        self.assertEqual(fx.findings(), [])

    # ---- T6: headerless brief (exempt-before-parse) ----------------------

    def test_t6_headerless_exempt(self):
        """No worktree-path line → 0 findings regardless of body content."""
        body = "- **Session Goal:** fix something\nSome body text\n" \
               "The window pin was draft@9662fb7 here\n"
        fx = _Fixture(body=body, provenance=False)
        self.assertEqual(fx.findings(), [])

    # ---- T7: header-only extraction (prose ignored) ----------------------

    def test_t7_prose_in_body_not_scanned(self):
        """Valid header, but body mentions draft@9662fb7 → 0 findings."""
        body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                + "\nThe window pin was draft@9662fb7\n")
        fx = _Fixture(body=body)
        self.assertEqual(fx.findings(), [])

    # ---- T8: unknown mode ------------------------------------------------

    def test_t8_unknown_mode(self):
        """mode dev-hotfix → brief-header-mode, low severity."""
        body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                + _UNKNOWN_MODE
                + _CANONICAL_ENGINE)
        fx = _Fixture(body=body)
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-mode")
        self.assertEqual(sev, "low")

    def test_t8_mode_boundary_legal_forms(self):
        """Known mode exactly or followed by `/` is legal."""
        for token in ("operational", "operational/v5.0.0",
                      "operational/v5.0.0@9205a99",
                      "dev-engine", "dev-engine/v3.0.0@3b7ea06",
                      "dev-dogfood", "dev-dogfood/v3@9662fb7",
                      "fallback"):
            body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                    + f"- **mode:** `{token}`\n"
                    + _CANONICAL_ENGINE)
            fs = _filter_for_file(_Fixture(body=body).findings(),
                                  "task-brief.md")
            mode_fs = [f for f in fs
                       if f["rule"] == f"{_RULE_BASE}-mode"]
            self.assertEqual(mode_fs, [], token)

    def test_t8_mode_lookalike_prefix_rejected(self):
        """A known mode name as a bare prefix of another token is unknown."""
        for token in ("operationalXYZ", "operational_extra",
                      "dev-dogfoodish", "dev-engineer", "fallback2"):
            body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                    + f"- **mode:** `{token}`\n"
                    + _CANONICAL_ENGINE)
            fs = _filter_for_file(_Fixture(body=body).findings(),
                                  "task-brief.md")
            mode_fs = [f for f in fs
                       if f["rule"] == f"{_RULE_BASE}-mode"]
            self.assertEqual(len(mode_fs), 1, token)
            self.assertEqual(mode_fs[0]["severity"], "low", token)

    def test_t8_rollback_anchor_does_not_break_header_parse(self):
        """Optional rollback-anchor field is skipped, not treated as prose
        end-of-block, so fields after it still parse."""
        body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                + "- **mode:** `operational/v5.0.0`\n"
                + _CANONICAL_ENGINE
                + "- **rollback-anchor:** v5.0.0 = "
                  "9205a99e13a6f7a7f32a4003129b7776537770fe\n"
                + _ANALYZER_MEDIUM)
        fs = _filter_for_file(_Fixture(body=body).findings(), "task-brief.md")
        self.assertEqual([f for f in fs if f["rule"] == f"{_RULE_BASE}-mode"],
                         [])
        self.assertEqual(len([f for f in fs
                              if f["rule"] == f"{_RULE_BASE}-analyzer"]), 1)

    # ---- T9: analyzer_enabled ↔ Classification consistency ---------------

    def test_t9_complex_false_no_reason(self):
        """Classification Complex + analyzer_enabled false (no reason) → 1."""
        body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                + _ANALYZER_MEDIUM)
        fx = _Fixture(body=body)
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-analyzer")
        self.assertEqual(sev, "medium")

    def test_t9_complex_false_with_reason(self):
        """Reason suffix on analyzer_enabled → 0 findings."""
        body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                + _ANALYZER_MEDIUM_REASON)
        fx = _Fixture(body=body)
        self.assertEqual(fx.findings(), [])

    def test_t9_moderate_false_no_reason(self):
        """Classification Moderate + analyzer_enabled false (no reason) → 1."""
        body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                + _ANALYZER_MODERATE)
        fx = _Fixture(body=body)
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-analyzer")
        self.assertEqual(sev, "low")

    # ---- T10: amended brief ----------------------------------------------

    def test_t10_amended_brief_checked(self):
        """task-brief-amended.md carries the same alias → flagged."""
        alias_body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                      + _CANONICAL_ENGINE.replace("v2.0.0", "v2-latest"))
        fx = _Fixture(body="",  # main brief clean
                      extra_briefs={"task-brief-amended.md": alias_body})
        fs = _filter_for_file(fx.findings(), "task-brief-amended.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-alias")
        self.assertEqual(sev, "medium")

    # ---- Registration checks ---------------------------------------------

    def test_registered_in_rule_groups(self):
        self.assertIn(_RULE_BASE, check_protocol.RULE_GROUPS)

    def test_scan_dispatches_group(self):
        fx = _Fixture(body=_CANONICAL_ENGINE.replace("v2.0.0", "v2-latest"))
        findings = check_protocol.scan(fx.root, rules=["brief-header"])
        self.assertTrue(any(
            f["rule"] == f"{_RULE_BASE}-alias" for f in findings))

    def test_scan_group_token_normalized(self):
        """underscores/case normalized to kebab token."""
        fx = _Fixture(body=_CANONICAL_ENGINE.replace("v2.0.0", "v2-latest"))
        findings = check_protocol.scan(fx.root, rules=["brief_header"])
        self.assertTrue(any(
            f["rule"] == f"{_RULE_BASE}-alias" for f in findings))

    def test_no_sessions_dir_no_findings(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        self.assertEqual(check_protocol.check_brief_header(root), [])

    # ---- T11: pin: freeze-tag exempt --------------------------------------

    def test_t11_pin_freeze_tag_exempt(self):
        """pin: draft-freeze-1 is a legimate freeze-tag (not sha-bearing);
        pin field must NOT be checked by pin-form logic → 0 findings."""
        body = (
            _PROVENANCE_HEADER.format(session_id="sess-demo")
            + "- **mode:** `dev-dogfood`\n"
            + _PLACEHOLDER_ENGINE.replace("9662fb7", "23a8186")
            + "- **arbiter:** `v0.6.1@3d29792`\n"
            + "- **pin:** `draft-freeze-1`\n"
        )
        fx = _Fixture(body=body)
        self.assertEqual(fx.findings(), [])

    # ---- T12: fallback mode exempt ----------------------------------------

    def test_t12_fallback_mode_exempt(self):
        """mode fallback is a legitimate v1 regime ('Subagent Fallback Mode')
        and must NOT be flagged as unknown → 0 findings."""
        body = (
            _PROVENANCE_HEADER.format(session_id="sess-demo")
            + "- **mode:** `fallback`\n"
            + _CANONICAL_ENGINE
        )
        fx = _Fixture(body=body)
        self.assertEqual(fx.findings(), [])

    # ---- T14: exact-token reason markers (T1(2), sess-v4-gate-arbiter rec. 3)

    def test_t14_substring_spoof_metamorphosis(self):
        """Latent-open spoofing: reason_part 'metamorphosis study' contains
        'meta' as SUBSTRING but no exact reason token → must still be flagged."""
        body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                + "- **Classification:** Complex\n"
                + "- **analyzer_enabled:** false (metamorphosis study)\n")
        fx = _Fixture(body=body)
        fs = _filter_for_file(fx.findings(), "task-brief.md")
        self.assertEqual(len(fs), 1)
        rule, sev, _ = _first(fs)
        self.assertEqual(rule, f"{_RULE_BASE}-analyzer")
        self.assertEqual(sev, "medium")

    def test_t14_exact_token_still_passes(self):
        """Exact marker token (hyphen/paren forms) → 0 findings (no regression)."""
        for reason in ("false (meta-task exemption)",
                       "false because operator decision",
                       "false (economy)"):
            with self.subTest(reason=reason):
                body = (_PROVENANCE_HEADER.format(session_id="sess-demo")
                        + "- **Classification:** Complex\n"
                        + f"- **analyzer_enabled:** {reason}\n")
                fx = _Fixture(body=body)
                self.assertEqual(fx.findings(), [])

    def test_t14_marker_constant_exact_tokens(self):
        """_REASON_MARKERS is single source of truth, exact-token semantics:
        no whitespace/paren substrings live in the marker word set."""
        self.assertTrue(check_protocol._REASON_MARKERS)
        for m in check_protocol._REASON_MARKERS:
            self.assertTrue(m.isalnum(), f"marker {m!r} is not a word token")

    # ---- T13: prose fallback hack regression ------------------------------

    def test_t13_headerless_brief_ignored_when_sibling_has_provenance(self):
        """A headerless brief with a body line resembling an alias field must
        NOT be scanned when any sibling in the repo has provenance.

        This is a regression against the prohibited prose-fallback hack: the
        current implementation sets `any_provenance=True` from *all* files in
        the repo, then prose-parses headerless briefs via _field_declaration.
        Under strict per-file exempt, B emits zero findings.
        """
        root = os.path.join(tempfile.mkdtemp(), "repo")

        # Session A: headed + canonical → establishes any_provenance=True
        sess_a = os.path.join(root, "sessions", "sess-A")
        os.makedirs(sess_a)
        with open(os.path.join(sess_a, "task-brief.md"), "w") as fh:
            fh.write(
                _PROVENANCE_HEADER.format(session_id="sess-A")
                + _CANONICAL_ENGINE  # v2.0.0@0229e50, clean
            )

        # Session B: HEADERLESS — no worktree-path line anywhere
        sess_b = os.path.join(root, "sessions", "sess-B")
        os.makedirs(sess_b)
        with open(os.path.join(sess_b, "task-brief.md"), "w") as fh:
            fh.write(
                "Session Goal: legacy\n"
                "- **engine:** `v2-latest@deadbeef`\n"
                "prose tail\n"
            )

        self.assertEqual(check_protocol.check_brief_header(root), [])


if __name__ == "__main__":
    unittest.main()
