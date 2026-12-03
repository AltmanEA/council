"""Unit tests for tools/check_all.py backlog-schema rule group.

Pattern follows test_check_all.py: temp root with backlog/project-backlog.md;
calls check_all.main(["--root", tmp, "--rule", "backlog-schema"]) and/or
check_all.scan(root, rules=["backlog-schema"]).

All findings are severity=medium (informational/advisory).
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import check_all  # noqa: E402


def _make_backlog_text(tmpdir, entries=None):
    """Create backlog directory and optionally write content."""
    bp = os.path.join(tmpdir, "backlog", "project-backlog.md")
    os.makedirs(os.path.dirname(bp), exist_ok=True)
    if entries is not None:
        with open(bp, "w", encoding="utf-8") as fh:
            fh.write(entries)
    else:
        with open(bp, "w", encoding="utf-8") as fh:
            fh.write("")
    return bp


def _run(root, *argv):
    """Run the CLI; returns (exit_code, stdout_text, stderr_text)."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = check_all.main(["--root", root] + list(argv))
    return rc, out.getvalue(), err.getvalue()


def _jsonl(root, *argv):
    rc, out, _ = _run(root, "--json", *argv)
    records = [json.loads(l) for l in out.splitlines() if l.strip()]
    return rc, records


def _find(records, rule=None, severity=None):
    return [r for r in records
            if (rule is None or r["rule"] == rule)
            and (severity is None or r["severity"] == severity)]


def _entry_block(**fields):
    """Build a single backlog entry block dict → string."""
    sid = fields.get("_sid", "abcd1234")
    n = fields.get("_n", 1)
    heading = f"## BLG-{sid}-{n}"
    lines = [heading]
    for k, v in sorted(fields.items()):
        if not k.startswith("_"):
            lines.append(f"- {k}: {v}")
    return "\n".join(lines) + "\n"


class TestBacklogSchemaClean(unittest.TestCase):
    """A well-formed backlog → zero backlog-* findings."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_clean_file_zero_findings(self):
        """One valid entry → 0 backlog-* findings."""
        bp = _make_backlog_text(self.tmpdir, _entry_block(
            summary="Valid item", origin="sess-abcd1234/ops",
            related_subjects="SUBJ-001,SUBJ-002", severity="high",
            impact="Test impact", status="open",
            justification_hash="sha256:" + "a" * 64))
        rc, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertEqual(rc, 0)
        findings = [r for r in records if r["rule"].startswith("backlog-")]
        self.assertEqual(findings, [])

    def test_with_link_optional(self):
        """link_to_task_brief present or absent is fine."""
        bp = _make_backlog_text(self.tmpdir, _entry_block(
            summary="With link", origin="sess-abcd1234/ops",
            related_subjects="SUBJ-001", severity="low",
            impact="Impact", status="resolved",
            justification_hash="sha256:" + "b" * 64,
            link_to_task_brief="sessions/sess-x/consensus-doc.md"))
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertEqual(_find(records), [])


class TestBacklogSchemaMissingFile(unittest.TestCase):
    """Absent backlog file → no findings (channel unused)."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_missing_file_no_findings(self):
        _make_backlog_text(self.tmpdir)  # empty file still counts as existing
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        findings = [r for r in records if r["rule"].startswith("backlog-")]
        self.assertEqual(findings, [])


class TestBacklogSchemaIdFormat(unittest.TestCase):
    """Invalid heading ID → backlog-id-format."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_invalid_id_format(self):
        """## BLG-X-1 fails regex → backlog-id-format finding."""
        text = (_entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                             severity="high", impact="I", status="open",
                             justification_hash="sha256:" + "c" * 64)
                .replace("BLG-abcd1234-1", "BLG-X-1"))
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        hits = _find(records, rule="backlog-id-format")
        self.assertTrue(hits)
        self.assertTrue(all(r["severity"] == "medium" for r in hits))

    def test_valid_id_passes(self):
        """Correct format passes."""
        bp = _make_backlog_text(self.tmpdir, _entry_block(
            summary="OK", origin="s/ops", related_subjects="SUBJ-001",
            severity="low", impact="I", status="open",
            justification_hash="sha256:" + "d" * 64))
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertEqual(_find(records, rule="backlog-id-format"), [])


class TestBacklogSchemaIdDuplicate(unittest.TestCase):
    """Duplicate ID → backlog-id-duplicate."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_duplicate_id(self):
        """Same ID twice → backlog-id-duplicate."""
        common = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                              severity="high", impact="I", status="open",
                              justification_hash="sha256:" + "e" * 64)
        text = common + common  # identical headings
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        hits = _find(records, rule="backlog-id-duplicate")
        self.assertTrue(hits)


class TestBacklogSchemaMissingField(unittest.TestCase):
    """Any required field absent → backlog-missing-field."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_missing_summary(self):
        text = ("## BLG-abcd1234-1\n"
                "- origin: sess-abcd1234/ops\n"
                "- related_subjects: SUBJ-001\n"
                "- severity: high\n"
                "- impact: I\n"
                "- status: open\n"
                "- justification_hash: sha256:" + "f" * 64 + "\n")
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-missing-field"))

    def test_missing_all_required_fields(self):
        """Multiple fields absent still produces findings."""
        text = ("## BLG-abcd1234-1\n"
                "# only heading\n")
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        hits = _find(records, rule="backlog-missing-field")
        self.assertTrue(hits)


class TestBacklogSchemaHashFormat(unittest.TestCase):
    """Invalid hash → backlog-hash-format."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_invalid_hash_short(self):
        """hash too short → backlog-hash-format."""
        text = (_entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                             severity="high", impact="I", status="open",
                             justification_hash="sha256:abc")
                .replace("- justification_hash: sha256:abc",
                         "- justification_hash: sha256:abc"))
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-hash-format"))

    def test_non_hex_hash(self):
        """Non-hex chars in hash → backlog-hash-format."""
        text = (_entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                             severity="high", impact="I", status="open",
                             justification_hash="sha256:g" * 64))
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-hash-format"))


class TestBacklogSchemaStatusEnum(unittest.TestCase):
    """Invalid status → backlog-status-enum."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_invalid_status(self):
        """status=active not allowed → backlog-status-enum."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                            severity="high", impact="I", status="active",
                            justification_hash="sha256:" + "h" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-status-enum"))


class TestBacklogSchemaSeverityEnum(unittest.TestCase):
    """Invalid severity → backlog-severity-enum."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_invalid_severity(self):
        """severity=extreme not allowed → backlog-severity-enum."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                            severity="extreme", impact="I", status="open",
                            justification_hash="sha256:" + "i" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-severity-enum"))


class TestBacklogSchemaSubjects(unittest.TestCase):
    """related_subjects validation: 1-3 ids matching SUBJ-[0-9]{3}, comma-separated."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_four_subjects(self):
        """Four subjects → backlog-subjects."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001,SUBJ-002,SUBJ-003,SUBJ-004",
                            severity="high", impact="I", status="open",
                            justification_hash="sha256:" + "j" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-subjects"))

    def test_zero_subjects(self):
        """Empty subjects → backlog-subjects."""
        text = _entry_block(summary="S", origin="o", related_subjects="",
                            severity="high", impact="I", status="open",
                            justification_hash="sha256:" + "k" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-subjects"))

    def test_bad_subject_format(self):
        """SUBJ-1 (only 1 digit) → backlog-subjects."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-1",
                            severity="high", impact="I", status="open",
                            justification_hash="sha256:" + "l" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-subjects"))

    def test_SUBJ_1_rejected(self):
        """SUBJ-1 (non-three-digit suffix) → backlog-subjects."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-1",
                            severity="high", impact="I", status="open",
                            justification_hash="sha256:" + "m" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-subjects"))


class TestBacklogSchemaFieldLength(unittest.TestCase):
    """summary > 80 or impact > 60 chars → backlog-field-length."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_summary_too_long(self):
        """summary 81+ chars → backlog-field-length."""
        long_s = "x" * 81
        text = _entry_block(summary=long_s, origin="o", related_subjects="SUBJ-001",
                            severity="high", impact="I", status="open",
                            justification_hash="sha256:" + "n" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-field-length"))

    def test_impact_too_long(self):
        """impact 61+ chars → backlog-field-length."""
        long_i = "y" * 61
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                            severity="high", impact=long_i, status="open",
                            justification_hash="sha256:" + "o" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-field-length"))

    def test_boundary_passes(self):
        """summary=80 and impact=60 exactly → no field-length finding."""
        s80 = "x" * 80
        i60 = "y" * 60
        text = _entry_block(summary=s80, origin="o", related_subjects="SUBJ-001",
                            severity="high", impact=i60, status="open",
                            justification_hash="sha256:" + "p" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertEqual(_find(records, rule="backlog-field-length"), [])


class TestBacklogSchemaSeverityMedium(unittest.TestCase):
    """All backlog-schema findings are severity=medium."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_all_medium(self):
        """Every finding rule=backlog-* carries severity=medium."""
        bad_entries = []
        items = [
            _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                         severity="high", impact="I", status="open",
                         justification_hash="sha256:" + "q" * 64, _n=1),
            _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                         severity="high", impact="I", status="open",
                         justification_hash="sha256:" + "r" * 64, _n=2),
        ]
        # Inject an invalid entry (bad status) between two valid ones
        bad = _entry_block(summary="Bad status", origin="o", related_subjects="SUBJ-001",
                           severity="high", impact="I", status="active",
                           justification_hash="sha256:" + "s" * 64)
        text = "\n".join(items[:1]) + "\n\n" + bad + "\n\n" + "".join(items[1:])
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        backlog_hits = [r for r in records if r["rule"].startswith("backlog-")]
        self.assertTrue(backlog_hits)
        self.assertTrue(all(r["severity"] == "medium" for r in backlog_hits))


class TestHumanStringObeyRule(unittest.TestCase):
    """Human rendering: each hint line obeys the token contract."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_human_lines_obey_token_contract(self):
        """In human mode, each hint line starts with rule= severity= file="""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                            severity="high", impact="I", status="active",
                            justification_hash="sha256:" + "t" * 64)
        _make_backlog_text(self.tmpdir, text)
        rc, out, _ = _run(self.tmpdir, "--rule", "backlog-schema")
        self.assertEqual(rc, 1)
        finding_lines = [l for l in out.splitlines() if "rule=" in l]
        self.assertTrue(finding_lines)
        for ln in finding_lines:
            parts = ln.split()
            fields = {}
            for part in parts:
                if "=" in part:
                    k, v = part.split("=", 1)
                    fields[k] = v
            self.assertIn("rule", fields)
            self.assertIn("severity", fields)
            self.assertIn("file", fields)
            self.assertEqual(fields["severity"], "medium")
            self.assertIn("backlog/", fields["file"])


class TestCliRuleToken(unittest.TestCase):
    """--rule backlog-schema accepts the token; unknown → exit 2."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_backlog_schema_accepted(self):
        """--rule backlog-schema must not exit 2 due to unknown token."""
        _make_backlog_text(self.tmpdir)
        rc, _, err = _run(self.tmpdir, "--rule", "backlog-schema")
        # Should NOT be exit 2 for unknown --rule (once implemented)
        # If module lacks it yet, exit 2 here is expected pre-implementation
        # This test documents the *expected* post-implementation behavior
        self.assertNotEqual(rc, 2, f"--rule backlog-schema exited 2: {err}")

    def test_unknown_token_exits_2_regression(self):
        """Unknown --rule token still exits 2 (existing regression guard)."""
        _make_backlog_text(self.tmpdir)
        rc, _, err = _run(self.tmpdir, "--rule", "glossary")
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)


class TestBacklogSupersededBy(unittest.TestCase):
    """check-9 (active, consensus sess-v3-debt-t7): status=superseded requires a
    non-empty superseded_by bullet → backlog-superseded-by (medium)."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_superseded_without_by_flags(self):
        """superseded with no superseded_by → backlog-superseded-by medium."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                            severity="high", impact="I", status="superseded",
                            justification_hash="sha256:" + "u" * 64)
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        hits = _find(records, rule="backlog-superseded-by")
        self.assertTrue(hits)
        self.assertTrue(all(r["severity"] == "medium" for r in hits))

    def test_superseded_with_by_passes(self):
        """superseded carrying superseded_by → zero findings (live corpus shape)."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                            severity="high", impact="I", status="superseded",
                            justification_hash="sha256:" + "v" * 64,
                            superseded_by="sess-abcd1234 R1 windows (2026-12-01)")
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertEqual(_find(records, rule="backlog-superseded-by"), [])

    def test_superseded_blank_by_flags(self):
        """superseded_by present but blank → still flagged (empty-value guard,
        mirrors required-field blank check style)."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                            severity="high", impact="I", status="superseded",
                            justification_hash="sha256:" + "w" * 64,
                            superseded_by=" ")
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertTrue(_find(records, rule="backlog-superseded-by"))

    def test_non_superseded_unaffected(self):
        """resolved/open statuses never trigger the predicate."""
        for st in ("open", "resolved", "deferred"):
            with self.subTest(status=st):
                text = _entry_block(summary="S", origin="o",
                                    related_subjects="SUBJ-001",
                                    severity="low", impact="I", status=st,
                                    justification_hash="sha256:" + "x" * 64)
                _make_backlog_text(self.tmpdir, text)
                _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
                self.assertEqual(
                    _find(records, rule="backlog-superseded-by"), [])


class TestBacklogAnnotationDateFormatStub(unittest.TestCase):
    """check-10 is a REGISTERED STUB (consensus sess-v3-debt-t7): the finding
    name exists in the rule group but the predicate is inert — it emits zero
    findings even on Russian long-form dates (never monolingual ISO enforcement
    before the bilingual shape-validator lands)."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        try:
            shutil.rmtree(self.tmpdir)
        except OSError:
            pass

    def test_stub_registered(self):
        """backlog-annotation-date-format is registered in RULE_GROUPS."""
        self.assertIn("backlog-annotation-date-format",
                      check_all.RULE_GROUPS["backlog-schema"])

    def test_stub_inert_on_russian_dates(self):
        """Inert stub: annotation with RU long-form date → zero
        backlog-annotation-date-format findings (would false-positive if ISO-only
        were shipped — the agreed hard precondition)."""
        text = _entry_block(summary="S", origin="o", related_subjects="SUBJ-001",
                            severity="low", impact="I", status="resolved",
                            justification_hash="sha256:" + "y" * 64,
                            annotation="sess-abcd1234 (2 декабря 2026 г.) — note")
        _make_backlog_text(self.tmpdir, text)
        _, records = _jsonl(self.tmpdir, "--rule", "backlog-schema")
        self.assertEqual(
            _find(records, rule="backlog-annotation-date-format"), [])

    def test_activation_gate_off(self):
        """Module-level gate confirms the stub posture."""
        self.assertFalse(check_all._ANNOTATION_DATE_FORMAT_ACTIVATED)

    def test_ru_month_frozenset_shape(self):
        """Pre-positioned validator building blocks exist and accept the two
        live corpus date forms (guards the follow-up activation)."""
        self.assertEqual(len(check_all._RU_MONTH_NAMES), 12)
        self.assertTrue(check_all._ISO_DATE_RE.match("2026-12-02"))
        self.assertTrue(check_all._RU_DATE_RE.match("2 декабря 2026 г."))
        self.assertFalse(check_all._RU_DATE_RE.match("2 лютого 2026 г."))


if __name__ == "__main__":
    unittest.main()
