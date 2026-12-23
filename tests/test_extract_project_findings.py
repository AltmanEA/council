"""Unit tests for tools/extract_project_findings.py — out-of-scope findings channel.

Every case builds a minimal temp tree with a session dir (containing
consensus-doc.md) and a backlog file under the CWD root, imports the
module via sys.path, calls main(argv), inspects exit code, stdout/stderr,
and the resulting files.
"""
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import extract_project_findings  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)


def _seed_hash(text):
    """sha256 hex of *text* — produces a deterministic valid hash."""
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _TempRoot:
    """Manage a temporary repo-root tree for one test."""

    def __init__(self):
        self.root = tempfile.mkdtemp()

    @property
    def sessions(self):
        p = os.path.join(self.root, "sessions")
        os.makedirs(p, exist_ok=True)
        return p

    @property
    def backlog_path(self):
        bp = os.path.join(self.root, "backlog", "project-backlog.md")
        os.makedirs(os.path.dirname(bp), exist_ok=True)
        return bp

    def session_dir(self, sid):
        d = os.path.join(self.sessions, sid)
        os.makedirs(d, exist_ok=True)
        return d

    def cleanup(self):
        try:
            shutil.rmtree(self.root)
        except OSError:
            pass

    def tearDown(self):
        self.cleanup()

    def write_consensus(self, sid, text):
        with open(os.path.join(self.session_dir(sid), "consensus-doc.md"),
                  "w", encoding="utf-8") as fh:
            fh.write(text)

    def write_backlog(self, text):
        with open(self.backlog_path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def read_backlog(self):
        with open(self.backlog_path, encoding="utf-8") as fh:
            return fh.read()

    def has_dedup_candidates(self, sid):
        return os.path.isfile(
            os.path.join(self.session_dir(sid), "dedup-candidates.md"))

    def read_dedup_candidates(self, sid):
        with open(os.path.join(self.session_dir(sid), "dedup-candidates.md"),
                  encoding="utf-8") as fh:
            return fh.read()


def _run_session(tmp, sid, extra_args=None):
    """Invoke CLI; returns (exit_code, stdout_text, stderr_text)."""
    out, err = io.StringIO(), io.StringIO()
    argv = ["--session-dir", tmp.session_dir(sid),
            "--backlog-file", os.path.relpath(tmp.backlog_path, tmp.root)]
    if extra_args:
        argv += list(extra_args)
    with redirect_stdout(out), redirect_stderr(err):
        result = extract_project_findings.main(argv)
    return result[0], result[1] or out.getvalue(), result[2] or err.getvalue()


# ---------------------------------------------------------------------------
# Test fixtures: consensus-doc samples
# ---------------------------------------------------------------------------

_SESSION_ID = "sess-abcd1234"
_SESS8 = _SESSION_ID[:8]       # sess-abc (literal first 8 chars, includes the "sess-" prefix)

SUMMARY_OK = "Update the retry policy for CA-5 connections"
IMPACT_OK = "Prevents cascade failures during maintenance windows"
_HASH_OK = _seed_hash((SUMMARY_OK + " " + IMPACT_OK).lower())

_GOOD_ITEM = (
    f"1. {SUMMARY_OK} `scope: project"
    f" \xb7 origin: {_SESSION_ID}/operations"
    f" \xb7 review: review-operations"
    f" \xb7 subjects: SUBJ-001,SUBJ-002"
    f" \xb7 severity: high"
    f" \xb7 profile: universal"
    f" \xb7 summary: {SUMMARY_OK}"
    f" \xb7 impact: {IMPACT_OK}"
    f" \xb7 hash: {_HASH_OK}`\n"
)

_CONSENSUS_ONE = (
    f"# Consensus\n\n## Action Items\n\n{_GOOD_ITEM}\n"
)

_CONSENSUS_MULTIPLE = (
    "# Consensus\n\n## Action Items\n\n"
    f"{_GOOD_ITEM}"
    f"{SUMMARY_OK}_second `scope: project"
    f" \xb7 origin: {_SESSION_ID}/review"
    f" \xb7 review: review-meta"
    f" \xb7 subjects: SUBJ-003"
    f" \xb7 severity: medium"
    f" \xb7 profile: universal"
    f" \xb7 summary: {SUMMARY_OK}_second"
    f" \xb7 impact: Meta update"
    f" \xb7 hash: {_seed_hash((SUMMARY_OK + '_second' + ' Meta update').lower())}`\n"
)

_NON_PROJECT = "2. Fix typo in docs/en/glossary/index.md\n"

_DEFERRED_ITEM = (
    f"3. Defer migration `scope: project"
    f" \xb7 origin: {_SESSION_ID}/ops"
    f" \xb7 review: review-migrate"
    f" \xb7 subjects: SUBJ-010"
    f" \xb7 severity: low"
    f" \xb7 profile: universal"
    f" \xb7 summary: Defer DB migration"
    f" \xb7 impact: No risk this sprint"
    f" \xb7 defer: true"
    f" \xb7 hash: {_seed_hash(('Defer DB migration' + ' No risk this sprint').lower())}`\n"
)

# Pipe-separator variant of _GOOD_ITEM (using " | " instead of " · ")
_GOOD_ITEM_PIPE = _GOOD_ITEM.replace("\xb7", "|")
_CONSENSUS_ONE_PIPE = (
    f"# Consensus\n\n## Action Items\n\n{_GOOD_ITEM_PIPE}\n"
)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestHappyPath(unittest.TestCase):
    """Basic happy-path: valid project item → appended."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_exit_zero_and_output_line(self):
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        self.assertIn(f"appended BLG-{_SESS8}-1:", out)

    def test_backlog_contains_correct_entry(self):
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        _run_session(self.tmp, _SESSION_ID)
        body = self.tmp.read_backlog()
        self.assertIn(f"## BLG-{_SESS8}-1", body)
        self.assertIn(f"- summary: {SUMMARY_OK}", body)
        self.assertIn(f"- origin: {_SESSION_ID}/operations", body)
        self.assertIn("- related_subjects: SUBJ-001, SUBJ-002", body)
        self.assertIn("- severity: high", body)
        self.assertIn(f"- impact: {IMPACT_OK}", body)
        self.assertIn("- status: open", body)
        self.assertIn(f"- justification_hash: {_HASH_OK}", body)
        self.assertNotIn("link_to_task_brief", body)

    def test_atomic_write_result(self):
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        _run_session(self.tmp, _SESSION_ID)
        self.assertTrue(os.path.getsize(self.tmp.backlog_path) > 0)


class TestIdSequence(unittest.TestCase):
    """ID assignment: sequence continues per-prefix."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_two_items_same_session(self):
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_MULTIPLE)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        self.assertIn(f"appended BLG-{_SESS8}-1:", out)
        self.assertIn(f"appended BLG-{_SESS8}-2:", out)

    def test_existing_backlog_continues_sequence(self):
        existing = (
            f"## BLG-{_SESS8}-1\n"
            f"- summary: Old item\n"
            f"- origin: {_SESSION_ID}/old\n"
            f"- related_subjects: SUBJ-099\n"
            f"- severity: low\n"
            f"- impact: Old impact\n"
            f"- status: resolved\n"
            f"- justification_hash: {_seed_hash('old')}\n"
            f"\n"
            f"## BLG-{_SESS8}-2\n"
            f"- summary: Previous second\n"
            f"- origin: {_SESSION_ID}/old2\n"
            f"- related_subjects: SUBJ-098\n"
            f"- severity: low\n"
            f"- impact: Old impact 2\n"
            f"- status: open\n"
            f"- justification_hash: {_seed_hash('old2')}\n"
        )
        self.tmp.write_backlog(existing)
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        self.assertIn(f"appended BLG-{_SESS8}-3:", out)

    def test_new_prefix_for_different_session(self):
        other_sid = "sess-ffff9999"
        self.tmp.write_consensus(
            other_sid, f"# C\n\n## Action Items\n\n{_GOOD_ITEM.replace(_SESSION_ID, other_sid)}\n")
        rc, out, _ = _run_session(self.tmp, other_sid)
        self.assertEqual(rc, 0)
        self.assertIn(f"BLG-{other_sid[:8]}-1", out)


class TestExactDuplicate(unittest.TestCase):
    """Re-running the same consensus doc skips duplicates."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_exact_duplicate_skipped(self):
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        rc1, out1, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc1, 0)
        self.assertIn(f"appended BLG-{_SESS8}-1:", out1)

        rc2, out2, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc2, 0)
        self.assertIn("skip (exact duplicate", out2)
        body = self.tmp.read_backlog()
        self.assertEqual(body.count(f"## BLG-{_SESS8}-"), 1)


class TestNearDuplicate(unittest.TestCase):
    """Near-duplicate detection via Jaccard token-set similarity ≥ 0.7."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_near_dup_emits_candidate_not_appended(self):
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        _run_session(self.tmp, _SESSION_ID)

        near_summary = "Update the retry policy for CA-5 connections now"
        near_impact = "Prevent cascade failures during maintenance windows"
        near_hash = _seed_hash((near_summary + " " + near_impact).lower())
        near_item = (
            f"1. {near_summary} `scope: project"
            f" \xb7 origin: {_SESSION_ID}/ops"
            f" \xb7 review: review-near"
            f" \xb7 subjects: SUBJ-005"
            f" \xb7 severity: medium"
            f" \xb7 profile: universal"
            f" \xb7 summary: {near_summary}"
            f" \xb7 impact: {near_impact}"
            f" \xb7 hash: {near_hash}`\n"
        )
        near_consensus = f"# Consensus\n\n## Action Items\n\n{near_item}\n"
        self.tmp.write_consensus(_SESSION_ID, near_consensus)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 1)
        self.assertIn("DEDUP-CANDIDATE vs BLG-", out)
        body = self.tmp.read_backlog()
        self.assertEqual(body.count("## BLG-"), 1)

    def test_dedup_candidates_file_created(self):
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        _run_session(self.tmp, _SESSION_ID)

        near_summary = "Update the retry policy for CA-5 connections now"
        near_impact = "Prevent cascade failures during maintenance windows"
        near_hash = _seed_hash((near_summary + " " + near_impact).lower())
        near_item = (
            f"2. {near_summary} `scope: project"
            f" \xb7 origin: {_SESSION_ID}/ops"
            f" \xb7 review: review-cand"
            f" \xb7 subjects: SUBJ-005"
            f" \xb7 severity: medium"
            f" \xb7 profile: universal"
            f" \xb7 summary: {near_summary}"
            f" \xb7 impact: {near_impact}"
            f" \xb7 hash: {near_hash}`\n"
        )
        near_consensus = f"# Consensus\n\n## Action Items\n\n{near_item}\n"
        self.tmp.write_consensus(_SESSION_ID, near_consensus)
        _run_session(self.tmp, _SESSION_ID)
        self.assertTrue(self.tmp.has_dedup_candidates(_SESSION_ID))
        cand_body = self.tmp.read_dedup_candidates(_SESSION_ID)
        self.assertIn("## DEDUP-CANDIDATE", cand_body)


class TestValidationFailure(unittest.TestCase):
    """Invalid metadata → exit 2, nothing written."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_missing_hash_field(self):
        bad = ("1. Some fix `scope: project"
               f" \xb7 origin: {_SESSION_ID}/ops"
               f" \xb7 review: review-x"
               f" \xb7 subjects: SUBJ-001"
               f" \xb7 severity: low"
               f" \xb7 profile: universal"
               f" \xb7 summary: Short summary"
               f" \xb7 impact: Low impact`\n")
        self.tmp.write_consensus(_SESSION_ID, f"# C\n\n## Action Items\n\n{bad}")
        rc, _, err = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)

    def test_invalid_severity(self):
        bad = (f"1. Item `scope: project"
               f" \xb7 origin: {_SESSION_ID}/ops"
               f" \xb7 review: r"
               f" \xb7 subjects: SUBJ-001"
               f" \xb7 severity: extreme"
               f" \xb7 profile: universal"
               f" \xb7 summary: S"
               f" \xb7 impact: I"
               f" \xb7 hash: {_seed_hash('S I')}`\n")
        self.tmp.write_consensus(_SESSION_ID, f"# C\n\n## Action Items\n\n{bad}")
        rc, _, err = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)

    def test_summary_too_long(self):
        long_summary = "a" * 81
        bad = (f"1. x `scope: project"
               f" \xb7 origin: {_SESSION_ID}/ops"
               f" \xb7 review: r"
               f" \xb7 subjects: SUBJ-001"
               f" \xb7 severity: low"
               f" \xb7 profile: universal"
               f" \xb7 summary: {long_summary}"
               f" \xb7 impact: i"
               f" \xb7 hash: {_seed_hash(long_summary + ' i')}`\n")
        self.tmp.write_consensus(_SESSION_ID, f"# C\n\n## Action Items\n\n{bad}")
        rc, _, err = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)

    def test_empty_subjects(self):
        bad = (f"1. Item `scope: project"
               f" \xb7 origin: {_SESSION_ID}/ops"
               f" \xb7 review: r"
               f" \xb7 subjects: "
               f" \xb7 severity: low"
               f" \xb7 profile: universal"
               f" \xb7 summary: S"
               f" \xb7 impact: I"
               f" \xb7 hash: {_seed_hash('S I')}`\n")
        self.tmp.write_consensus(_SESSION_ID, f"# C\n\n## Action Items\n\n{bad}")
        rc, _, err = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)

    def test_four_subjects(self):
        bad = (f"1. Item `scope: project"
               f" \xb7 origin: {_SESSION_ID}/ops"
               f" \xb7 review: r"
               f" \xb7 subjects: SUBJ-001,SUBJ-002,SUBJ-003,SUBJ-004"
               f" \xb7 severity: low"
               f" \xb7 profile: universal"
               f" \xb7 summary: S"
               f" \xb7 impact: I"
               f" \xb7 hash: {_seed_hash('S I')}`\n")
        self.tmp.write_consensus(_SESSION_ID, f"# C\n\n## Action Items\n\n{bad}")
        rc, _, err = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)

    def test_invalid_hash_format(self):
        bad = (f"1. Item `scope: project"
               f" \xb7 origin: {_SESSION_ID}/ops"
               f" \xb7 review: r"
               f" \xb7 subjects: SUBJ-001"
               f" \xb7 severity: low"
               f" \xb7 summary: S"
               f" \xb7 impact: I"
               f" \xb7 profile: universal"
               f" \xb7 hash: sha256:zzzz`\n")
        self.tmp.write_consensus(_SESSION_ID, f"# C\n\n## Action Items\n\n{bad}")
        rc, _, err = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)

    def test_origin_session_mismatch(self):
        bad = (f"1. Item `scope: project"
               f" \xb7 origin: sess-other1234/ops"
               f" \xb7 review: r"
               f" \xb7 subjects: SUBJ-001"
               f" \xb7 severity: low"
               f" \xb7 profile: universal"
               f" \xb7 summary: S"
               f" \xb7 impact: I"
               f" \xb7 hash: {_seed_hash('S I')}`\n")
        self.tmp.write_consensus(_SESSION_ID, f"# C\n\n## Action Items\n\n{bad}")
        rc, _, err = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)


class TestDeferMarker(unittest.TestCase):
    """defer: true → status: deferred."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_deferred_status_in_backlog(self):
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        _run_session(self.tmp, _SESSION_ID)

        self.tmp.write_consensus(_SESSION_ID, _DEFERRED_ITEM)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        body = self.tmp.read_backlog()
        self.assertIn("- status: deferred", body)


class TestUsageError(unittest.TestCase):
    """Missing arguments or missing files → exit 2."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_missing_session_dir_arg(self):
        rc, _, _ = extract_project_findings.main(["--backlog-file", "b"])
        self.assertEqual(rc, 2)

    def test_missing_backlog_file_arg(self):
        rc, _, _ = extract_project_findings.main(["--session-dir", "/tmp/x"])
        self.assertEqual(rc, 2)

    def test_missing_consensus_doc(self):
        sdir = self.tmp.session_dir("sess-xxxx0000")
        rc, _, err = _run_session(self.tmp, "sess-xxxx0000")
        self.assertEqual(rc, 2)
        self.assertIn("ERROR:", err)


class TestNoProjectScopeItems(unittest.TestCase):
    """Consensus doc with no project-scope items → no-op, exit 0."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_non_project_only(self):
        self.tmp.write_consensus(_SESSION_ID, _NON_PROJECT)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        self.assertIn("no project-scope items", out)


class TestMixed(unittest.TestCase):
    """One valid item + one near-duplicate."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_clean_appended_near_dup_candidate(self):
        # Seed backlog with an existing entry that will be near-dup'd
        old_hash = _seed_hash(("Update the CA-5 retry policy" + " Prevention").lower())
        existing = (
            f"## BLG-{_SESS8}-1\n"
            f"- summary: Update the CA-5 retry policy"
            f"\n- origin: {_SESSION_ID}/old\n"
            f"- related_subjects: SUBJ-001\n"
            f"- severity: high\n"
            f"- impact: Prevention\n"
            f"- status: open\n"
            f"- justification_hash: {old_hash}\n"
        )
        self.tmp.write_backlog(existing)

        close_summary = "Update the CA-5 retry policies for connections now"
        close_impact = "Preventing cascade failures during maintenance windows"
        close_hash = _seed_hash((close_summary + " " + close_impact).lower())
        near_item = (
            f"1. Near-duplicate attempt `scope: project"
            f" \xb7 origin: {_SESSION_ID}/n"
            f" \xb7 review: review-n"
            f" \xb7 subjects: SUBJ-002"
            f" \xb7 severity: high"
            f" \xb7 profile: universal"
            f" \xb7 summary: {close_summary}"
            f" \xb7 impact: {close_impact}"
            f" \xb7 hash: {close_hash}`\n"
        )
        clean_summary = "Run smoke tests nightly"
        clean_impact = "Catch regressions early"
        clean_hash = _seed_hash((clean_summary + " " + clean_impact).lower())
        clean_item = (
            f"2. Clean item here `scope: project"
            f" \xb7 origin: {_SESSION_ID}/t"
            f" \xb7 review: review-t"
            f" \xb7 subjects: SUBJ-003"
            f" \xb7 severity: low"
            f" \xb7 profile: universal"
            f" \xb7 summary: {clean_summary}"
            f" \xb7 impact: {clean_impact}"
            f" \xb7 hash: {clean_hash}`\n"
        )
        self.tmp.write_consensus(_SESSION_ID,
                                 f"# C\n\n## Action Items\n\n{near_item}{clean_item}")
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 1)
        self.assertIn("appended", out)
        self.assertIn("DEDUP-CANDIDATE vs BLG-", out)
        self.assertEqual(self.tmp.read_backlog().count("## BLG-"), 2)
        self.assertTrue(self.tmp.has_dedup_candidates(_SESSION_ID))


class TestPipeSeparator(unittest.TestCase):
    """The pipe separator ` | ` works identically to ` · `."""

    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    def test_pipe_separator_parsed(self):
        """Using ` | ` as metadata delimiter → same result as ` · `."""
        # First run with bullet (·) separators
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE)
        rc1, out1, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc1, 0)
        self.assertIn(f"appended BLG-{_SESS8}-1:", out1)

        # Second run with pipe (|) separators — exact duplicate by content
        self.tmp.write_consensus(_SESSION_ID, _CONSENSUS_ONE_PIPE)
        rc2, out2, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc2, 0)
        self.assertIn("skip (exact duplicate", out2)


class TestProfileMandate(unittest.TestCase):
    """A3/B1 fail-by-construction: project-scope item needs a valid
    `profile:` tail; otherwise exit 2 and nothing is written."""
    def setUp(self):
        self.tmp = _TempRoot()

    def tearDown(self):
        self.tmp.tearDown()

    @staticmethod
    def _item(n, summary, impact, profile=None):
        h = _seed_hash((summary + " " + impact).lower())
        tail = f" \xb7 profile: {profile}" if profile is not None else ""
        return (f"{n}. {summary} `scope: project"
                f" \xb7 origin: {_SESSION_ID}/ops"
                f" \xb7 review: review-pm"
                f" \xb7 subjects: SUBJ-020"
                f" \xb7 severity: medium{tail}"
                f" \xb7 summary: {summary}"
                f" \xb7 impact: {impact}"
                f" \xb7 hash: {h}`\n")

    def test_item_without_profile_rejected(self):
        s, i = "Missing profile tail", "Contamination risk"
        self.tmp.write_consensus(_SESSION_ID, f"# C\n\n## Action Items\n\n{self._item(1, s, i)}")
        rc, _, err = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 2)
        self.assertIn("profile", err.lower())
        self.assertFalse(os.path.exists(self.tmp.backlog_path))

    def test_profile_invalid_forms_rejected(self):
        for bad in ("My Host", "a/b", "x", "UNIVERSAL"):
            with self.subTest(profile=bad):
                root = _TempRoot()
                try:
                    s, i = f"S for {bad!r}", f"I for {bad!r}"
                    root.write_consensus(_SESSION_ID,
                                         f"# C\n\n## Action Items\n\n{self._item(1, s, i, profile=bad)}")
                    rc, _, _ = _run_session(root, _SESSION_ID)
                    self.assertEqual(rc, 2, f"profile {bad!r} must be rejected")
                    self.assertFalse(os.path.exists(root.backlog_path))
                finally:
                    root.cleanup()

    def test_profile_universal_accepted(self):
        s, i = "Universal profile item", "Safe promotion path"
        text = f"# C\n\n## Action Items\n\n{self._item(1, s, i, profile='universal')}"
        self.tmp.write_consensus(_SESSION_ID, text)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        self.assertIn("- profile: universal", self.tmp.read_backlog())
        self.assertIn(f"appended BLG-{_SESS8}-1:", out)

    def test_profile_host_accepted(self):
        s, i = "Host profile item", "Docassist origin"
        text = f"# C\n\n## Action Items\n\n{self._item(1, s, i, profile='docassist')}"
        self.tmp.write_consensus(_SESSION_ID, text)
        rc, _, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        self.assertIn("- profile: docassist", self.tmp.read_backlog())

    def test_history_backlog_without_profile_ok(self):
        hs, hi = "Historical entry old style", "Pre-mandation record"
        self.tmp.write_backlog(
            f"## BLG-{_SESS8}-1\n"
            f"- summary: {hs}\n"
            f"- origin: {_SESSION_ID}/old\n"
            f"- related_subjects: SUBJ-090\n"
            f"- severity: low\n"
            f"- impact: {hi}\n"
            f"- status: open\n"
            f"- justification_hash: {_seed_hash((hs + ' ' + hi).lower())}\n")
        # exact duplicate of the historical entry → skip, exit 0
        dup = f"# C\n\n## Action Items\n\n{self._item(1, hs, hi, profile='universal')}"
        self.tmp.write_consensus(_SESSION_ID, dup)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        self.assertIn("skip (exact duplicate", out)
        # new promotion with profile tail passes alongside history
        new = f"# C\n\n## Action Items\n\n{self._item(2, 'Fresh profiled entry', 'Post-history promotion', profile='universal')}"
        self.tmp.write_consensus(_SESSION_ID, new)
        rc, out, _ = _run_session(self.tmp, _SESSION_ID)
        self.assertEqual(rc, 0)
        self.assertIn(f"appended BLG-{_SESS8}-2:", out)


if __name__ == "__main__":
    unittest.main()
