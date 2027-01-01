"""Dual-tree (docs/spec + docs/guide) acceptance for classify_bump.

Moved out of the shared test_dual_tree.py at the step 2 boundary split:
the document-engine side (gen_manifest, docmeta, check_docs) tests live in
council-docs; the Council-side classify_bump guide-skip behaviour stays here.
"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import classify_bump


def _mktemp():
    return tempfile.mkdtemp()


_HEADER_SPEC = """\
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

_GUIDE_HEADER = """\
# {title}
id: {doc_id}
title: {title}
Version: {version}
Status: draft
Abstraction: reference
changelog-path: CHANGELOGS/{doc_id}.changes.md
spec_refs:
  - id: {spec_id}
    version: "{spec_version}"

## Purpose
Guide referencing spec.
"""

_LEGACY_EN = """\
# {title}
id: {doc_id}
title: {title}
Version: {version}
Status: draft
Abstraction: protocol
changelog-path: CHANGELOGS/{doc_id}.changes.md

## Purpose
Legacy en doc.
"""


class _Builder:
    def __init__(self):
        self.files = {}

    def write(self, rel, text):
        self.files[rel] = text
        return self

    def commit(self, parent=None):
        if parent is None:
            parent = _mktemp()
        root = os.path.join(parent, "repo")
        os.makedirs(root)
        for rel, text in self.files.items():
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        return root


def _cl(b, doc_id):
    b.write(f"CHANGELOGS/{doc_id}.changes.md", "# Changelog\n\n")


def _spec_doc(b, doc_id, title, ver):
    b.write(f"docs/spec/{doc_id}/index.md",
            _HEADER_SPEC.format(title=title, doc_id=doc_id, version=ver))
    _cl(b, doc_id)


def _guide_doc(b, doc_id, title, ver, spec_id=None, spec_version=None):
    b.write(f"docs/guide/{doc_id}/index.md",
            _GUIDE_HEADER.format(title=title, doc_id=doc_id, version=ver,
                                 spec_id=spec_id, spec_version=spec_version))
    _cl(b, doc_id)


def _legacy_en(b, doc_id, title, ver):
    b.write(f"docs/en/{doc_id}/index.md",
            _LEGACY_EN.format(title=title, doc_id=doc_id, version=ver))
    _cl(b, doc_id)


class ClassifyBumpGuideSkip(unittest.TestCase):
    """A guide document returns skipped-guide, kind=None, exit 0."""

    def _make_guide_root(self):
        b = _Builder()
        _guide_doc(b, "my-guide", "My Guide", "1.0.0",
                   spec_id="alpha", spec_version="1.0.0")
        _spec_doc(b, "alpha", "Alpha Spec", "1.0.0")
        _legacy_en(b, "placeholder", "Placeholder", "0.1.0")
        return b.commit()

    def _candidate(self):
        return (
            "# My Guide\n"
            "id: my-guide\n"
            "title: My Guide\n"
            "Version: 1.0.0\n"
            "Status: draft\n"
            "Abstraction: reference\n"
            "changelog-path: CHANGELOGS/my-guide.changes.md\n"
            "spec_refs:\n"
            "  - id: alpha\n"
            "    version: \"1.0.0\"\n"
            "\n"
            "## Purpose\n"
            "\n"
            "Guide content.\n"
        )

    def test_guide_skip_verdict(self):
        root = self._make_guide_root()
        candidate = self._candidate().replace("## Purpose",
                                              "## Purpose and Scope")
        result = classify_bump.classify(root, "my-guide", candidate)
        self.assertEqual(result["verdict"], "skipped-guide",
                         f"Expected skipped-guide, got {result.get('verdict')}")
        self.assertIsNone(result.get("kind"))
        self.assertFalse(result.get("escalated"))

    def test_guide_exit_0(self):
        root = self._make_guide_root()
        candidate = self._candidate().replace("## Purpose",
                                              "## Purpose and Scope")
        fd, cand_path = tempfile.mkstemp(suffix=".md")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(candidate)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = classify_bump.main(["--root", root, "--id", "my-guide",
                                     "--candidate", cand_path, "--json"])
        data = json.loads(out.getvalue().strip())
        self.assertEqual(rc, 0)
        self.assertEqual(data["verdict"], "skipped-guide")

    def test_guide_not_in_esc_rate(self):
        log_dir = _mktemp()
        log_path = os.path.join(log_dir, "log.jsonl")
        root = self._make_guide_root()
        candidate = self._candidate().replace("## Purpose",
                                              "## Purpose and Scope")
        fd, cand_path = tempfile.mkstemp(suffix=".md")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(candidate)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = classify_bump.main(["--root", root, "--id", "my-guide",
                                     "--candidate", cand_path, "--json",
                                     "--log", log_path])
        self.assertEqual(rc, 0)
        self.assertEqual(err.getvalue(), "")
        self.assertFalse(os.path.exists(log_path))


class ClassifyBumpSpecUnaffected(unittest.TestCase):
    def test_spec_classifies_normally(self):
        b = _Builder()
        _spec_doc(b, "alpha", "Alpha Spec", "0.2.0-draft")
        _legacy_en(b, "placeholder", "Placeholder", "0.1.0")
        root = b.commit()
        old = (
            "# Alpha Spec\n"
            "id: alpha\n"
            "title: Alpha Spec\n"
            "Version: 0.2.0-draft\n"
            "Status: draft\n"
            "Abstraction: protocol\n"
            "changelog-path: CHANGELOGS/alpha.changes.md\n"
            "\n"
            "## Purpose\n"
            "\n"
            "Core specification paragraph.\n"
        )
        candidate = old.replace("Core specification",
                                 "Core specifications expanded")
        result = classify_bump.classify(root, "alpha", candidate)
        self.assertNotEqual(result["verdict"], "skipped-guide")


if __name__ == "__main__":
    unittest.main()
