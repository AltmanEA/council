#!/usr/bin/env python3
"""Slice A (P1/P2/cross-role) tests for advisory facet<->manifest parity.

Consensus sess-v5-role-knowledge-acquisition (T4, Advisory-parity rule).
Fixture style mirrors tests/test_check_all_wal_vs_guard.py: isolated tmpdir
tree, unittest. Slice B (W1/W2 web predicates) extends this module later.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_protocol  # noqa: E402


class _KnowledgeTmp(unittest.TestCase):
    """Isolated repo tree with a knowledge/<role>/ facet set + manifest."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)

    def facet(self, role, name, body="facet text\n"):
        d = os.path.join(self.root, "knowledge", role)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name), "w") as fh:
            fh.write(body)

    def manifest(self, role, files):
        """Write index.md as a markdown table (live ops/index.md shape)."""
        rows = "".join(f"| f | `{n}` | c | k | s |\n" for n in files)
        d = os.path.join(self.root, "knowledge", role)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.md"), "w") as fh:
            fh.write(f"# Manifest: {role}\n\n| G | File | Ch | Cl | L |\n"
                     f"|---|---|---|---|---|\n{rows}")

    def findings(self):
        return check_protocol.check_knowledge_parity(self.root)

    # ── slice B helpers (additive; W1/W2 fixtures) ──────────────────────

    def webqueue(self, text):
        """Write knowledge/web-queue.md (slice B)."""
        os.makedirs(os.path.join(self.root, "knowledge"), exist_ok=True)
        with open(os.path.join(self.root, "knowledge", "web-queue.md"), "w") as fh:
            fh.write(text)

    def row(self, role, facet, channel):
        """One manifest-table row; channel cell carries the W1 marker (slice B)."""
        self.manifest(role, [facet])
        p = os.path.join(self.root, "knowledge", role, "index.md")
        with open(p) as fh:
            body = fh.read()
        with open(p, "w") as fh:
            fh.write(body.replace("`%s` | c |" % facet, "`%s` | %s |" % (facet, channel)))


class TestFacetManifestParity(_KnowledgeTmp):

    def test_clean_no_findings(self):
        """Every facet listed in its own role's manifest -> silent."""
        self.facet("ops", "a.md"); self.facet("ops", "b.md")
        self.manifest("ops", ["a.md", "b.md"])
        self.assertEqual(self.findings(), [])

    def test_p1_orphan_facet(self):
        """Facet .md without a row in index.md -> exactly one P1 finding."""
        self.facet("ops", "orphan.md"); self.manifest("ops", [])
        fs = self.findings()
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["rule"], "knowledge-facet-orphan")
        self.assertEqual(fs[0]["severity"], "medium")
        self.assertEqual(fs[0]["file"].replace(os.sep, "/"),
                         "knowledge/ops/orphan.md")

    def test_p1_index_md_exempt(self):
        """index.md never references itself -> not an orphan (exempt)."""
        self.manifest("ops", [])
        self.assertEqual(self.findings(), [])

    def test_p2_dangling_manifest_row(self):
        """Manifest row pointing at a missing file -> dangling finding."""
        self.manifest("ops", ["ghost.md"])
        fs = self.findings()
        self.assertIn("knowledge-manifest-dangling", [f["rule"] for f in fs])

    def test_crossrole_reference(self):
        """Facet referenced by ANOTHER role's manifest only -> one crossrole
        finding; P1 orphan of the same file must NOT duplicate (suppressed)."""
        self.facet("arch", "x.md"); self.manifest("arch", [])
        self.manifest("ops", ["x.md"])
        rules = [f["rule"] for f in self.findings()]
        self.assertIn("knowledge-facet-crossrole", rules)
        self.assertNotIn("knowledge-facet-orphan", rules)
        self.assertEqual(rules.count("knowledge-facet-crossrole"), 1)

    def test_no_knowledge_dir_silent(self):
        """No knowledge/ directory at all -> 0 findings, never gating."""
        self.assertEqual(self.findings(), [])


class TestWebTrail(_KnowledgeTmp):
    """W1: facet listed in a manifest whose channel cell says веб/web must carry a source trail."""

    def _web(self, name="f.md", body="источник: http://x.dev «quoted text»\n"):
        self.facet("ops", name, body); self.row("ops", name, "веб (B2)")

    def test_web_facet_ok(self):
        """Complete trail (источник + http URL + quoted citation) -> silent."""
        self._web()
        fs = [f for f in self.findings() if f["rule"] == "knowledge-web-trail-missing"]
        self.assertEqual(fs, [])

    def test_web_facet_missing_source(self):
        """No 'источник:' line at all -> trail finding."""
        self._web(body="plain note without any source\n")
        fs = [f for f in self.findings() if f["rule"] == "knowledge-web-trail-missing"]
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["severity"], "medium")
        self.assertIn("knowledge/ops/f.md", fs[0]["file"].replace(os.sep, "/"))

    def test_web_facet_no_url(self):
        "'источник:' present but no http URL -> trail finding."""
        self._web(body="источник: локальная заметка без ссылки\n")
        self.assertIn("knowledge-web-trail-missing", [f["rule"] for f in self.findings()])

    def test_web_facet_no_quote(self):
        """URL present but no «цитата» -> trail finding."""
        self._web(body="источник: http://x.dev page fetched, no quotation\n")
        self.assertIn("knowledge-web-trail-missing", [f["rule"] for f in self.findings()])

    def test_nonweb_facet_ignored(self):
        """Non-web channel cell without source -> 0 W1 findings."""
        self.facet("ops", "p.md"); self.row("ops", "p.md", "directed")
        self.assertNotIn("knowledge-web-trail-missing", [f["rule"] for f in self.findings()])


class TestWebQueue(_KnowledgeTmp):
    """W2: knowledge/web-queue.md live-row jam (>10) and age (>30 days)."""

    @staticmethod
    def _line(d, status=""):
        return "- %s · задача %s%s\n" % (d.isoformat(), d.strftime("%Y%m%d"), status)

    def test_queue_absent_silent(self):
        """No web-queue.md -> 0 findings."""
        self.assertEqual(self.findings(), [])

    def test_queue_clean(self):
        """5 fresh live rows + 1 consumed old row -> silent (consumed does not count)."""
        import datetime
        t = datetime.date(2026, 12, 22)
        self.webqueue("".join(self._line(t - datetime.timedelta(days=i)) for i in range(5))
                      + self._line(t - datetime.timedelta(days=90), " потреблено"))
        rules = [f["rule"] for f in self.findings()]
        self.assertNotIn("knowledge-webqueue-jam", rules)
        self.assertNotIn("knowledge-webqueue-aged", rules)

    def test_queue_jam(self):
        """11 fresh live rows -> exactly one jam finding (low, web-queue.md)."""
        import datetime
        t = datetime.date(2026, 12, 22)
        self.webqueue("".join(self._line(t - datetime.timedelta(days=i)) for i in range(11)))
        fs = [f for f in self.findings() if f["rule"] == "knowledge-webqueue-jam"]
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["severity"], "low")
        self.assertEqual(fs[0]["file"].replace(os.sep, "/"), "knowledge/web-queue.md")

    def test_queue_aged(self):
        """Live row 40 days old at fixed today -> aged finding carrying the row date."""
        import datetime
        t = datetime.date(2026, 12, 22)
        old = t - datetime.timedelta(days=40)
        self.webqueue(self._line(old))
        fs = check_protocol.check_knowledge_parity(self.root, today=t)
        fs = [f for f in fs if f["rule"] == "knowledge-webqueue-aged"]
        self.assertEqual(len(fs), 1)
        self.assertEqual(fs[0]["severity"], "low")
        self.assertIn(old.isoformat(), fs[0]["description"])


if __name__ == "__main__":
    unittest.main()