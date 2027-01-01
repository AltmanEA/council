#!/usr/bin/env python3
"""Tests for the review-language-compliance advisory rule.

Consensus sess-v3-moddogfood-oplang (D4): flag role-review files carrying
unexplained technical tokens (session/backlog identifiers and long all-caps
acronyms) with no Russian plain-language gloss on the same line. Advisory,
ceiling low, NEVER gating.

Fixture style mirrors tests/test_check_all_ca3_skipguard.py and
test_check_all_wal_vs_guard.py: build an isolated tree with a minimal
sessions/<id>/ layout, then vary reality.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_protocol  # noqa: E402

_RULE = "review-language-compliance"


# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_review_root(reviews=None, *, session="sess-test"):
    """Build a temp repo root with sessions/<session>/ directory.

    Parameters
    ----------
    reviews : dict mapping review-filename → content string, optional.
        If None, creates an empty sessions dir.
    session : str, default "sess-test". Session id used for the directory name.
    """
    root = os.path.join(tempfile.mkdtemp(), "repo")
    sess_dir = os.path.join(root, "sessions", session)
    os.makedirs(sess_dir)
    if reviews:
        for fname, content in reviews.items():
            with open(os.path.join(sess_dir, fname), "w", encoding="utf-8") as fh:
                fh.write(content)
    return root


class TestReviewLanguageComplianceAdvisory(unittest.TestCase):

    # ── 1. Absence of sessions/ directory ───────────────────────────────

    def test_no_sessions_dir_returns_empty(self):
        """sessions/ absent → [] (never crash)."""
        root = os.path.join(tempfile.mkdtemp(), "repo")
        os.makedirs(root, exist_ok=True)
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    # ── 2. Empty review file / no tokens → no finding ──────────────────

    def test_empty_review_file_no_finding(self):
        """Review file present but completely empty → 0 findings."""
        root = _make_review_root({"review-architect.md": ""})
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    def test_review_no_tokens_in_content(self):
        """Review file with prose but no tokens → no finding."""
        root = _make_review_root({
            "review-dev.md": "# Review\n\nПросто текст без технических терминов.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    # ── 3. Unexplained sess-id → flagged (one finding per file) ────────

    def test_unexplained_sess_id_flagged(self):
        """Unexplained sess-xxx in review → 1 finding, severity low."""
        root = _make_review_root({
            "review-lead.md": "- Обсуждать задачу по **sess-abc123**.\n"
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "low")
        self.assertIn("sess-abc123", fs[0]["description"])

    # ── 4. Unexplained BLG-id → flagged ────────────────────────────────

    def test_unexplained_blg_id_flagged(self):
        """Unexplained BLG-sess-doc-1 in review → 1 finding."""
        root = _make_review_root({
            "review-arch.md": "- См. **BLG-sess-doc-redesign-spec-guide**.\n"
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertIn("BLG-sess-doc-redesign-spec-guide", fs[0]["description"])

    # ── 5. Unexplained acronym >3 caps → flagged ──────────────────────

    def test_http_acronym_flagged(self):
        """HTTP (4 chars, all caps) → flagged."""
        root = _make_review_root({
            "review-backend.md": "- Использовать HTTP протокол.\n"
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertIn("HTTP", fs[0]["description"])

    # ── 6. Three-letter acronym WAL → NOT flagged (threshold >3) ─────

    def test_three_letter_acronym_not_flagged(self):
        """WAL (3 chars) alone → NOT flagged (below >3 threshold)."""
        root = _make_review_root({
            "review-db.md": "- WAL журнал записей.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    def test_mvp_three_letters_not_flagged(self):
        """MVP (3 chars) → not flagged."""
        root = _make_review_root({
            "review-prod.md": "- MVP релиз готов.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    # ── 7. Token glossed with Russian parenthetical → suppressed ──────

    def test_russian_gloss_parenthesis_suppresses(self):
        """WALG — журнал записи → suppressed."""
        root = _make_review_root({
            "review-infra.md": "Использовать WALG — журнал записи для бэкапов.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    def test_russian_gloss_cyrillic_in_bracket_suppresses(self):
        """sess-foo (фича авторизации) → suppressed."""
        root = _make_review_root({
            "review-auth.md": "Рассмотреть sess-auth-fix (фича авторизации).\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    # ── 8. Token glossed with English-only explanation → FLAGGED ──────

    def test_english_gloss_line_has_no_cyrillic_flagged(self):
        """WALG (Write-Ahead Logging) на строке с только латиницей → flagged."""
        root = _make_review_root({
            "review-storage.md": "Configure WALG (Write-Ahead Logging) for backup.\n"
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertIn("WALG", fs[0]["description"])

    # ── 9. Different gloss delimiters with Russian → suppressed ───────

    def test_gloss_dash_delimiter_with_russian(self):
        """WALG - журнал записи → suppressed (dash delimiter + Cyrillic)."""
        root = _make_review_root({
            "review-db.md": "WALG - журнал записи в S3.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    def test_gloss_en_deli_with_russian(self):
        """WALG – журнал записи (en-dash) → suppressed."""
        root = _make_review_root({
            "review-db.md": "WALG – журнал записи в S3.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    def test_gloss_colon_delimiter_with_russian(self):
        """HTTP: гипертекстовый протокол → suppressed."""
        root = _make_review_root({
            "review-net.md": "Используем HTTP: гипертекстовый протокол.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    def test_gloss_bracket_delimiter_with_russian(self):
        """WALG [журнал записи] → suppressed (square bracket delimiter)."""
        root = _make_review_root({
            "review-db.md": "Настроить WALG [журнал записи] для бэкапов.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    # ── 10. CJK full-width parenthesis with Russian → suppressed ─────

    def test_cjk_paren_gloss_suppresses(self):
        """HTTP（гипертекст）→ suppressed (fullwidth paren + Cyrillic)."""
        root = _make_review_root({
            "review-net.md": "Использовать HTTP（гипертекстовый протокол）.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    # ── 11. Non-review files under sessions/ are NOT scanned ─────────

    def test_consensus_doc_not_scanned(self):
        """consensus-doc.md under sessions/ → never scanned."""
        root = _make_review_root({
            "consensus-doc.md": "- Решить проблему с **sess-bug123**.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    def test_task_brief_not_scanned(self):
        """task-brief.md under sessions/ → never scanned."""
        root = _make_review_root({
            "task-brief.md": "- Задача через **sess-newtask**.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    # ── 12. Multiple flagged tokens in one file → ONE finding with count ─

    def test_multiple_flagged_tokens_single_finding(self):
        """Multiple unexplained tokens in one file → exactly 1 finding; description has count."""
        root = _make_review_root({
            "review-multi.md": (
                "- Обсудить sess-abc и HTTP.\n"
                "- Также нужен GRPC.\n"
            )
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        self.assertEqual(fs[0]["severity"], "low")
        desc = fs[0]["description"]
        self.assertIn("unexplained_token(", desc)
        self.assertIn("sess-abc", desc)  # first flagged token
        self.assertIn("(3 flagged)", desc)  # total distinct flagged tokens

    # ── 13. Mixed: some glossed, some not in same file ────────────────

    def test_mixed_glossed_and_unexplained(self):
        """One glossed, one not: only unexplained counted in the single finding."""
        root = _make_review_root({
            "review-mix.md": (
                "WALG — журнал записи. Нужно настроить GRPC.\n"
            )
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], _RULE)
        # WALG is glossed (delimiter —, Cyrillic "журнал"), GRPC is NOT
        self.assertIn("GRPC", fs[0]["description"])
        self.assertNotIn("WALG", fs[0]["description"])

    # ── 14. ## Session Terms heading line without raw tokens → no finding ─

    def test_heading_only_no_false_positive(self):
        """Heading line alone (prose, no tokens) → no finding even if it mentions 'terms' etc."""
        root = _make_review_root({
            "review-heading.md": "## Session Terms\n\nТолько обычный текст.\n"
        })
        self.assertEqual(
            check_protocol.check_review_language_compliance(root), [])

    # ── 15. Registration checks ───────────────────────────────────────

    def test_registered_in_rule_groups(self):
        """_RULES_BY_GROUP['review-language-compliance'] == {'review-language-compliance'}."""
        self.assertIn(_RULE, check_protocol.RULE_GROUPS)
        self.assertEqual(check_protocol.RULE_GROUPS[_RULE], {_RULE})

    def test_scan_dispatches_review_language_compliance(self):
        """scan(root, rules=['review-language-compliance']) returns only this rule's findings."""
        root = _make_review_root({
            "review-lead.md": "- Обсудить sess-flag-test.\n"
        })
        findings = check_protocol.scan(root, rules=[_RULE])
        self.assertTrue(all(f["rule"] == _RULE for f in findings))

    def test_scan_with_rule_token_normalized(self):
        """scan with 'review_language_compliance' (underscore variant) also works."""
        root = _make_review_root({
            "review-lead.md": "- Обсудить sess-flag-test.\n"
        })
        findings = check_protocol.scan(root, rules=["review_language_compliance"])
        self.assertTrue(any(f["rule"] == _RULE for f in findings))

    # ── 16. Severity ceiling low ──────────────────────────────────────

    def test_severity_ceiling_low(self):
        """No finding may have severity != low."""
        root = _make_review_root({
            "review-a.md": "- Discuss HTTP.\n",
            "review-b.md": "- Discuss sess-zz.\n",
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertTrue(all(f["severity"] == "low" for f in fs))

    # ── 17. Rule name in findings is exact ───────────────────────────

    def test_finding_rule_name_exact(self):
        """Every finding's rule field is exactly 'review-language-compliance'."""
        root = _make_review_root({
            "review-q.md": "HTTP is used.\n"
        })
        fs = check_protocol.check_review_language_compliance(root)
        for f in fs:
            self.assertEqual(f["rule"], _RULE)

    # ── 18. Blank review lines between tokens ─────────────────────────

    def test_blank_lines_between_tokens(self):
        """Blank lines between token-bearing lines don't affect scanning."""
        root = _make_review_root({
            "review-blank.md": (
                "Нужен HTTP.\n"
                "\n"
                "Также обсуждаем sess-blank-test.\n"
            )
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["severity"], "low")

    # ── 19. Multiple session dirs, only reviewed files scanned ───────

    def test_multiple_session_dirs(self):
        """Two sessions: only review-*.md files contribute findings."""
        root2 = os.path.join(tempfile.mkdtemp(), "repo2")
        s1 = os.path.join(root2, "sessions", "sess-x")
        s2 = os.path.join(root2, "sessions", "sess-y")
        os.makedirs(s1)
        os.makedirs(s2)
        with open(os.path.join(s1, "review-x.md"), "w") as fh:
            fh.write("- Обсудить HTTP.\n")
        with open(os.path.join(s2, "review-y.md"), "w") as fh:
            fh.write("Всё хорошо.\n")
        fs = check_protocol.check_review_language_compliance(root2)
        self.assertEqual(len(fs), 1)
        self.assertIn("review-x.md", fs[0]["file"])

    # ── 20. HTTP four chars flagged beyond doubt ─────────────────────

    def test_http_four_chars_flagged(self):
        """HTTP (4 chars) → flagged beyond doubt."""
        root = _make_review_root({
            "review-http.md": "- Нужен HTTP сервер.\n"
        })
        fs = check_protocol.check_review_language_compliance(root)
        self.assertEqual(len(fs), 1)
        self.assertIn("HTTP", fs[0]["description"])


if __name__ == "__main__":
    unittest.main()
