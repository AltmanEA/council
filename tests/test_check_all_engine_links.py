#!/usr/bin/env python3
"""Tests for the engine-links advisory rule (fix #3, dogfood findings).

Consensus sess-fix-engine-links (2026-11-28): forbidden engine-source link
forms (`../docs/…md`, `draft/…md` per council-workspace §Engine Artifact Link Conventions) surface in
draft/ sources and draft-pinned .engine/ trees as `warning` findings. Warning
ceiling held: the block-mode hook greps severity=high, so an advisory check
must never emit high (never-gating, CA-3 Q2/Q5). The frozen v1 engine tree
(origin/-pinned DIST-SOURCE) is exempt (operator Q3, AGENTS.md §1.5).
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import check_protocol  # noqa: E402

_RULE = "engine-link-forbidden-form"


class _EngineFixture:
    """Minimal repo with draft/ sources and materialized .engine trees."""

    def __init__(self):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        os.makedirs(self.root)

    def write(self, rel, text):
        path = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def dist_source(self, engine_rel, tag):
        self.write(f"{engine_rel}/DIST-SOURCE",
                   f"tag={tag}\ntree=deadbeef\ncommit=deadbeef\n"
                   "generated=2026-11-28T00:00:00Z\n")

    def findings(self):
        return check_protocol.check_engine_links(self.root)


GOOD = """\
# Engine Doc

See `docs/spec/protocol-core/index.md` for the protocol; the sibling helper is
`session-task-brief-template.md`. External anchor `../council/fallback/index.md`
is a cross-workspace pointer, exempt.
"""

BAD_DOTDOT = "Defined in `../docs/protocol-core/index.md`; glossary in `../docs/glossary/index.md`.\n"

BAD_DRAFT = "Cross-reference per `draft/index.md` §X.\n"


class TestCleanSources(unittest.TestCase):
    def test_canonical_forms_pass(self):
        f = _EngineFixture()
        f.write("draft/index.md", GOOD)
        self.assertEqual(f.findings(), [])

    def test_prose_mentions_untouched(self):
        """Non-backticked mentions and non-.md tokens are not link tokens."""
        f = _EngineFixture()
        f.write("draft/index.md",
                "The old form ../docs/protocol-core/index.md was replaced; "
                "draft/ holds the sources; see tools/README.md for details.\n")
        self.assertEqual(f.findings(), [])


class TestForbiddenForms(unittest.TestCase):
    def test_dotdot_docs_flagged(self):
        f = _EngineFixture()
        f.write("draft/index.md", BAD_DOTDOT)
        got = f.findings()
        self.assertEqual(len(got), 2)
        self.assertTrue(all(x["rule"] == _RULE for x in got))
        self.assertTrue(any("../docs/protocol-core/index.md" in x["description"]
                            for x in got))

    def test_draft_prefixed_flagged(self):
        f = _EngineFixture()
        f.write("draft/index.md", BAD_DRAFT)
        got = f.findings()
        self.assertEqual(len(got), 1)
        self.assertIn("draft/index.md", got[0]["description"])

    def test_warning_ceiling_never_high(self):
        """never-gating: no finding from this advisory check may reach high."""
        f = _EngineFixture()
        f.write("draft/index.md", BAD_DOTDOT + BAD_DRAFT)
        for x in f.findings():
            self.assertEqual(x["severity"], "warning")


class TestEngineTreeScoping(unittest.TestCase):
    def test_draft_pinned_engine_scanned(self):
        f = _EngineFixture()
        f.dist_source(".engine/draft-pin-1", "draft-pin-1")
        f.write(".engine/draft-pin-1/index.md", BAD_DRAFT)
        got = f.findings()
        self.assertEqual(len(got), 1)
        self.assertIn(".engine/draft-pin-1/index.md",
                      got[0]["file"].replace(os.sep, "/"))

    def test_v1_pinned_engine_exempt(self):
        """operator Q3: frozen v1 (origin/-pinned) is operational history."""
        f = _EngineFixture()
        f.dist_source(".engine/ab9ae1f", "origin/master")
        f.write(".engine/ab9ae1f/index.md", BAD_DOTDOT)
        self.assertEqual(f.findings(), [])

    def test_missing_spaces_never_crash(self):
        f = _EngineFixture()  # no draft/, no .engine/
        self.assertEqual(f.findings(), [])

    def test_isolated_via_rule_group(self):
        f = _EngineFixture()
        f.write("draft/index.md", BAD_DOTDOT)
        got = check_protocol.scan(f.root, rules=["engine-links"])
        self.assertTrue(all(x["rule"] == _RULE for x in got))
        self.assertEqual(len(got), 2)


class TestReadmeAnchor(unittest.TestCase):
    def test_tools_readme_documents_rule(self):
        """prose-contract sync (§1.7): the README documents the new group."""
        readme = os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "tools", "README.md")
        with open(readme, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("engine-links", text)
        self.assertIn("§7.9", text)


if __name__ == "__main__":
    unittest.main()
