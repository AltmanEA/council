"""Tests for advisory predicate ``backlog-evidence-exists`` (T6 Tools-track,
consensus sess-v5-d5-backlog-archaeology D5). unittest + tmpdir fixtures."""
import os
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import check_protocol  # noqa: E402

try:
    from tests.support import rmtree_force
except ImportError:
    from support import rmtree_force


class BacklogEvidenceTest(unittest.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(rmtree_force, self.root)
        os.makedirs(os.path.join(self.root, "backlog"), exist_ok=True)

    def write_backlog(self, text):
        open(os.path.join(self.root, "backlog", "project-backlog.md"), "w").write(text)

    def init_git(self):
        for cmd in (["git", "init", "-q"], ["git", "-c", "user.name=t",
                    "-c", "user.email=t@e", "commit", "--allow-empty", "-q", "-m", "init"]):
            subprocess.run(cmd, cwd=self.root, check=True)
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root,
                              capture_output=True, text=True).stdout.strip()

    def findings(self):
        return check_protocol.check_backlog_evidence_exists(self.root)

    def _bad_sha_case(self, prefix):  # T1 helper: annotation/closed citing sha 0000000
        self.init_git()
        body = "# Backlog\n\n%s - annotation: resolved via commit 0000000 (audit)\n" % prefix
        self.write_backlog(body)
        lineno = next(i for i, ln in enumerate(body.splitlines()) if "0000000" in ln)
        fs = self.findings()
        self.assertEqual(len(fs), 1)
        f = fs[0]
        self.assertEqual((f["rule"], f["severity"]), ("backlog-evidence-exists", "low"))
        self.assertIn("project-backlog.md", f["file"].replace(os.sep, "/"))
        self.assertIn("0000000", f["description"])
        self.assertRegex(f["description"], r"(?i)\bline\b[^\d]*%d\b" % lineno)

    def test_t1_annotation_missing_sha(self):
        self._bad_sha_case("- BLG-x")

    def test_t1_closed_missing_sha(self):
        self._bad_sha_case("- BLG-y")

    def test_t2_clean_backlog_silent(self):
        head = self.init_git()
        os.makedirs(os.path.join(self.root, "sessions", "sess-ok"))
        self.write_backlog("# Backlog\n\n- BLG-z - closed: %s · sessions/sess-ok · sess-ok\n" % head)
        self.assertEqual(self.findings(), [])

    def _one_low_finding(self):
        fs = self.findings()
        self.assertEqual([(f["rule"], f["severity"]) for f in fs],
                         [("backlog-evidence-exists", "low")])
        return fs

    def test_t3a_ghost_session_path(self):
        self.init_git()
        self.write_backlog("# Backlog\n\n- BLG-g - closed: see sessions/sess-ghost-1/selector-x.md\n")
        self.assertIn("sess-ghost-1", self._one_low_finding()[0]["description"])

    def test_t3b_ghost_bare_id(self):
        """Bare-id sess-ghost-1 without any sessions/<id> dir -> one low finding."""
        self.init_git()
        self.write_backlog("# Backlog\n\n- BLG-h - annotation: raised by sess-ghost-1\n")
        self._one_low_finding()

    def test_t4_sha256_prefixes_not_flagged(self):
        self.init_git()
        self.write_backlog("# Backlog\n\n- BLG-i - annotation: hashes 8a7c4d2b.. d5e30bbf..\n")
        self.assertEqual(self.findings(), [])

    def test_t4b_blg_session_prefix_not_bare_id(self):
        """BLG-sess-* identifiers are not bare session ids -> silent."""
        self.init_git()
        self.write_backlog(
            "# Backlog\n\n- BLG-x - annotation: resolved via BLG-sess-fix-1 and BLG-sess-sel-2\n")
        self.assertEqual(self.findings(), [])

    def test_t5a_no_backlog_file(self):
        rmtree_force(os.path.join(self.root, "backlog"))
        self.assertEqual(self.findings(), [])

    def test_t5b_no_repo_sha_part_silent(self):
        self.write_backlog("# Backlog\n\n- BLG-j - annotation: commit deadbeef\n")
        self.assertEqual(self.findings(), [])

    def test_t6_registered_in_groups_and_dispatch(self):
        self.assertIn("backlog-evidence-exists", check_protocol.RULE_GROUPS)
        self.assertIn("backlog-evidence-exists", [n for n, _ in check_protocol.RULE_DISPATCH])

    def test_t6_scan_runs_without_corpus(self):
        """scan(root, rules=[...]) works on tmp root without docs/ corpus."""
        self.init_git()
        self.write_backlog("# Backlog\n\n- BLG-k - annotation: bogus ref 0000000 here\n")
        fs = check_protocol.scan(self.root, rules=["backlog-evidence-exists"])
        self.assertTrue(any(f["rule"] == "backlog-evidence-exists" for f in fs))


if __name__ == "__main__":
    unittest.main()