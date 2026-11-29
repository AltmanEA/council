#!/usr/bin/env python3
"""Tests for the manifest-source-drift advisory rule (BLG-sess-doc-6).

Consensus sess-fix-silent-routing (2026-11-28): on-the-fly verification that
each on-disk docs-manifest.yaml entry matches its source document's current
frontmatter/file reality. Verify-and-signal: the rule never emits high
findings (block-mode hook greps `severity=high`), never gates, and stores
nothing (manifest schema unchanged, operator CA-3 Q1/Q2/Q3).

Fixture style mirrors tests/test_dual_tree.py: build an isolated tree, write
the manifest with gen_manifest (sole writer), then mutate the SOURCE or the
file to simulate the silent-failure class.
"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import gen_manifest  # noqa: E402
import check_all  # noqa: E402

_RULE = "manifest-source-drift"

_HEADER = """\
# {title}
id: {doc_id}
title: {title}
Version: {version}
Status: active
Abstraction: protocol
changelog-path: CHANGELOGS/{doc_id}.changes.md

## Purpose
Specification body.
"""


def _spec_text(doc_id="alpha", title="Alpha", version="1.0.0",
               status="active", abstraction="protocol"):
    return (_HEADER
            .replace("Version: 1.0.0", f"Version: {version}")
            .replace("Status: active", f"Status: {status}")
            .replace("Abstraction: protocol", f"Abstraction: {abstraction}")
            .format(doc_id=doc_id, title=title, version=version))


class _Fixture:
    """One-doc repo with a generated manifest; helpers mutate reality."""

    def __init__(self, **doc_kwargs):
        self.root = os.path.join(tempfile.mkdtemp(), "repo")
        os.makedirs(self.root)
        self.doc_rel = "docs/spec/alpha/index.md"
        self._write_doc(**doc_kwargs)
        rc = gen_manifest.main(["--root", self.root, "--write"])
        assert rc == 0

    def _write_doc(self, **kwargs):
        path = os.path.join(self.root, *self.doc_rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(_spec_text(**kwargs))

    def edit_source(self, old, new):
        path = os.path.join(self.root, *self.doc_rel.split("/"))
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        assert old in text, f"fixture edit anchor {old!r} not found"
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text.replace(old, new))

    def delete_source(self):
        os.remove(os.path.join(self.root, *self.doc_rel.split("/")))

    def corrupt_source(self):
        path = os.path.join(self.root, *self.doc_rel.split("/"))
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("no h1, no frontmatter at all\n")

    def edit_manifest(self, old, new):
        path = os.path.join(self.root, "docs-manifest.yaml")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        assert old in text, f"manifest edit anchor {old!r} not found"
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text.replace(old, new))


def _scan(root):
    return [f for f in check_all.scan(root, rules=[_RULE]) if f["rule"] == _RULE]


def _check_jsonl(root, rules=None):
    out, err = io.StringIO(), io.StringIO()
    argv = ["--root", root, "--json"]
    for r in (rules or []):
        argv += ["--rule", r]
    with redirect_stdout(out), redirect_stderr(err):
        rc = check_all.main(argv)
    recs = [json.loads(l) for l in out.getvalue().splitlines() if l.strip()]
    return rc, [r for r in recs if r["rule"] == _RULE]


class FreshManifest(unittest.TestCase):
    def test_no_drift_on_fresh_manifest(self):
        self.assertEqual(_scan(_Fixture().root), [])

    def test_type_field_not_compared(self):
        # manifest carries `type: spec` derived from the tree; the source has
        # no type frontmatter key — must not produce drift findings.
        self.assertEqual(_scan(_Fixture().root), [])

    def test_missing_manifest_skipped(self):
        fx = _Fixture()
        os.remove(os.path.join(fx.root, "docs-manifest.yaml"))
        self.assertEqual(_scan(fx.root), [])


class FieldDrift(unittest.TestCase):
    def test_version_drift_medium(self):
        fx = _Fixture()
        fx.edit_source("Version: 1.0.0", "Version: 1.1.0")  # forgot regen
        found = _scan(fx.root)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["severity"], "medium")
        self.assertIn("version: manifest='1.0.0' vs source='1.1.0'",
                      found[0]["description"])
        self.assertIn("gen_manifest.py --write", found[0]["description"])

    def test_status_drift_medium(self):
        fx = _Fixture()
        fx.edit_source("Status: active", "Status: archive")
        found = _scan(fx.root)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["severity"], "medium")
        self.assertIn("status:", found[0]["description"])

    def test_title_drift_low(self):
        fx = _Fixture()
        fx.edit_source("title: Alpha\n", "title: Alpha Renamed\n")
        found = _scan(fx.root)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["severity"], "low")
        self.assertIn("title:", found[0]["description"])

    def test_abstraction_drift_low(self):
        fx = _Fixture()
        fx.edit_source("Abstraction: protocol", "Abstraction: reference")
        found = _scan(fx.root)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["severity"], "low")
        self.assertIn("abstraction:", found[0]["description"])

    def test_multi_field_aggregated_one_finding(self):
        fx = _Fixture()
        fx.edit_source("Version: 1.0.0", "Version: 2.0.0")
        fx.edit_source("Status: active", "Status: draft")
        found = _scan(fx.root)
        self.assertEqual(len(found), 1, "expected one aggregated finding")
        self.assertEqual(found[0]["severity"], "medium")  # max over fields
        self.assertIn("2 field(s) differ", found[0]["description"])

    def test_reverse_drift_detected(self):
        # manifest newer than source (manual downgrade of a doc) — symmetric.
        fx = _Fixture(version="2.0.0")
        fx.edit_source("Version: 2.0.0", "Version: 1.0.0")
        found = _scan(fx.root)
        self.assertEqual(len(found), 1)
        self.assertIn("manifest='2.0.0' vs source='1.0.0'",
                      found[0]["description"])


class GhostPath(unittest.TestCase):
    def test_ghost_path_medium(self):
        fx = _Fixture()
        fx.delete_source()
        found = _scan(fx.root)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["severity"], "medium")
        self.assertIn("ghost path", found[0]["description"])
        self.assertIn('"alpha"', found[0]["description"])

    def test_unreadable_source_medium(self):
        fx = _Fixture()
        fx.corrupt_source()
        found = _scan(fx.root)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["severity"], "medium")
        self.assertIn("unverifiable", found[0]["description"])

    def test_ghost_path_reported_even_when_pinned_manifest_holds(self):
        # ghost path is entry-level reality check; it fires regardless of how
        # the (stale) manifest was produced.
        fx = _Fixture()
        fx.edit_source("Version: 1.0.0", "Version: 1.1.0")
        fx.delete_source()
        found = _scan(fx.root)
        self.assertEqual(len(found), 1)  # ghost wins; fields unverifiable
        self.assertIn("ghost path", found[0]["description"])


class NeverGating(unittest.TestCase):
    def test_no_high_severity_ever(self):
        # severity ceiling: ghost + version drift simultaneously still < high.
        # (block-mode hook greps severity=high; this rule must never match it)
        fx = _Fixture()
        fx.edit_manifest("status: active", "status: draft")  # drift in record
        found = _scan(fx.root)
        self.assertTrue(found)
        self.assertTrue(all(f["severity"] != "high" for f in found))

    def test_isolated_rule_run_exit_codes(self):
        fx = _Fixture()
        fx.edit_source("Version: 1.0.0", "Version: 1.1.0")
        # Run ONLY this rule: an un-isolated full run would legitimately exit
        # 2 via the pre-existing generation-drift (manifest-parity) high —
        # here we assert THIS rule's findings alone never produce exit 2.
        rc, found = _check_jsonl(fx.root, rules=[_RULE])
        self.assertEqual(len(found), 1)
        self.assertNotEqual(rc, 2, "drift findings must never exit 2")

    def test_rule_token_registered(self):
        self.assertIn(_RULE, check_all.RULE_GROUPS)
        self.assertIn(_RULE, [name for name, _ in check_all.RULE_DISPATCH])


class ProseAnchor(unittest.TestCase):
    """The §2.2 capability sentence names the rule; guard against rot:
    tools/README must list the rule group (claim-vs-truth anchor)."""

    def test_readme_mentions_rule(self):
        readme = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "..", "tools", "README.md")
        with open(readme, encoding="utf-8") as fh:
            self.assertIn(_RULE, fh.read())


if __name__ == "__main__":
    unittest.main()
