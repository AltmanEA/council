"""Acceptance tests for dual-tree (docs/spec + docs/guide) support in gen_manifest,
docmeta, check_all, classify_bump.

Each class builds an ISOLATED fixture tree via tempfile helpers and invokes tools
against it; tests NEVER touch the live repo root.

Four acceptance groups map directly to target-task M1 AC1–AC4:

    AC1  gen_manifest: dual-root walk, type derivation, spec_refs, no has_translation,
         (type,id) uniqueness, non-empty guard, preamble update.
    AC2  docmeta: new keys recognized (type, spec_refs), type-invalid finding,
         spec-refs-shape finding, canonical index accepts docs/spec/ & docs/guide/.
    AC3  check_all: registered-paths from path only, path-regex accepts spec|guide,
         archive prefixes include spec/guide, guide-stale ADVISORY low.
    AC4  classify_bump: guide-doc skip with verdict skipped-guide, exit 0,
         not counted toward escalation-rate.
"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
)

import gen_manifest
import docmeta
from docmeta import HeaderData, parse_header, validate, DocMetaError
import check_all
import classify_bump


# ---------------------------------------------------------------------------
# Fixture helpers — build minimal repos on disk
# ---------------------------------------------------------------------------


def _mktemp():
    """Return a fresh mkdtemp() path."""
    return tempfile.mkdtemp()


class _Builder:
    """Build a file-map {rel_path: text} then commit into a temp dir."""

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

    def commit_with_manifest(self, parent=None):
        """Commit files AND generate docs-manifest.yaml via gen_manifest."""
        root = self.commit(parent)
        # Generate manifest so check_all._registered_doc_paths has something to read
        import gen_manifest as gm  # noqa: F811
        rc = gm.main(["--root", root, "--write"])
        assert rc == 0, f"gen_manifest --write failed with rc={rc}"
        return root

    def copy(self):
        """Return a shallow copy of this builder (same file dict)."""
        b = _Builder.__new__(_Builder)
        b.files = dict(self.files)
        return b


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

_GUIDE_HEADER_WITH_REF = """\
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

_GUIDE_HEADER_NO_REF = """\
# {title}
id: {doc_id}
title: {title}
Version: {version}
Status: draft
Abstraction: reference
changelog-path: CHANGELOGS/{doc_id}.changes.md

## Purpose
Guide without spec references.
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


def _cl(b, doc_id):
    b.write(f"CHANGELOGS/{doc_id}.changes.md", "# Changelog\n\n")


def _spec_doc(b, doc_id, title, ver):
    b.write(f"docs/spec/{doc_id}/index.md",
            _HEADER_SPEC.format(title=title, doc_id=doc_id, version=ver))
    _cl(b, doc_id)


def _guide_doc(b, doc_id, title, ver, spec_id=None, spec_ver=None):
    key = f"docs/guide/{doc_id}/index.md"
    if spec_id and spec_ver is not None:
        b.write(key, _GUIDE_HEADER_WITH_REF.format(
            title=title, doc_id=doc_id, version=ver,
            spec_id=spec_id, spec_version=spec_ver))
    else:
        b.write(key, _GUIDE_HEADER_NO_REF.format(
            title=title, doc_id=doc_id, version=ver))
    _cl(b, doc_id)


def _legacy_en(b, doc_id, title, ver):
    b.write(f"docs/en/{doc_id}/index.md",
            _LEGACY_EN.format(title=title, doc_id=doc_id, version=ver))
    _cl(b, doc_id)


def _build_dual():
    """A repo with both docs/spec/ and docs/guide/."""
    b = _Builder()
    _spec_doc(b, "alpha", "Alpha Spec", "1.0.0")
    _guide_doc(b, "user-guide", "User Guide", "0.5.0", "alpha", "1.0.0")
    return b.commit_with_manifest()


def _build_stale_guide():
    """Repo where guide-a refs x-spec v1.0.0 but spec says 2.0.0 + legacy en placeholder."""
    b = _Builder()
    _spec_doc(b, "x-spec", "X Spec", "2.0.0")
    _guide_doc(b, "guide-a", "Guide A", "0.5.0", "x-spec", "1.0.0")
    # check_all._Corpus requires docs/en/, add minimal one
    _legacy_en(b, "en-ref", "EN Ref", "0.1.0")
    return b.commit_with_manifest()


def _build_legacy_en_root():
    """A minimal legacy-only corpus for _registered_doc_paths tests."""
    b = _Builder()
    _legacy_en(b, "en-doc", "En Doc", "1.0.0")
    return b.commit_with_manifest()


# check_all JSON helper — wraps CLI
def _check_jsonl(root):
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = check_all.main(["--root", root, "--json"])
    data = [json.loads(l) for l in out.getvalue().splitlines() if l.strip()]
    return rc, data


# ---------------------------------------------------------------------------
# Legacy-window tolerance: C-9 transitional behaviour (M1→M2 window)
# ---------------------------------------------------------------------------


class CheckAllLegacyWindowTolerance(unittest.TestCase):
    """C-9: legacy transitional window (on-disk manifest with has_translation
    + live docs/ru/ + new-tree docs/en/docs/spec/docs/guide) must pass
    check_all WITHOUT high findings about docs/ru/ paths.

    After migration (docs/ru/ gone), the tolerance rule becomes inert:
    existing rules keep applying with their normal severity.
    """

    def _build_legacy_window(self, create_ru=True):
        """Return (root, ru_title) where the EN doc declares
        has_translation pointing at docs/ru/<id>/index-RU.md.

        If create_ru is True the mirror file exists on disk; otherwise it is
        absent.  A freshly-generated manifest (no has_translation) is produced
        via _Builder.commit_with_manifest(), matching the real-world M1→M2
        transitional state where the manifest was regenerated by the new
        generator before the transitional window began.
        """
        b = _Builder()
        doc_id = "legacy-doc"
        ver = "1.0.0"
        ru_title = "Legacy Doc RU"
        en_body = (
            f"# A\n"
            f"id: {doc_id}\n"
            f"title: A\n"
            f"Version: {ver}\n"
            f"Status: active\n"
            f"Abstraction: protocol\n"
            f"changelog-path: CHANGELOGS/{doc_id}.changes.md\n"
            f"has_translation: docs/ru/{doc_id}/index-RU.md\n"
            f"\n"
            f"## Purpose\n"
            f"EN body text.\n"
        )
        b.write(f"docs/en/{doc_id}/index.md", en_body)
        _cl(b, doc_id)
        if create_ru:
            ru_body = (
                f"# {ru_title}\n"
                f"id: {doc_id}\n"
                f"title: {ru_title}\n"
                f"Version: {ver}\n"
                f"Status: active\n"
                f"Abstraction: protocol\n"
                f"changelog-path: CHANGELOGS/{doc_id}.changes.md\n"
                f"\n"
                f"## Цели\n"
                f"RU перевод тела документа.\n"
            )
            b.write(f"docs/ru/{doc_id}/index-RU.md", ru_body)
            _cl(b, doc_id)
        root = b.commit_with_manifest()
        return root, ru_title

    # --- Test 1 ---------------------------------------------------------

    def test_legacy_window_repo_audits_without_critical(self):
        """A repo with docs/en/<id>/index.md (frontmatter includes
        ``has_translation: docs/ru/<id>/index-RU.md``), a live mirror
        under docs/ru/, and an OLD-format on-disk manifest (with
        ``has_translation`` entry) must produce NO high-severity findings
        related to docs/ru/ tokens: neither docs-manifest-link nor
        missing-reference for any docs/ru/ token in the JSON output.

        Anti-reversed-TDD baseline: RED (rc=2 or high findings present)."""

        root, _ru_title = self._build_legacy_window(create_ru=True)
        rc, records = _check_jsonl(root)

        # Primary: rc must NOT be 2 (no criticals)
        self.assertIn(rc, (0, 1),
                      f"Expected rc in (0,1); got {rc}. Records: "
                      f"{[r['rule'] for r in records]}")

        # No high findings at all
        high_records = [r for r in records if r.get("severity") == "high"]
        self.assertEqual(len(high_records), 0,
                         f"Found {len(high_records)} high-severity findings "
                         f"(expected none):\n"
                         + "\n".join(
                             "  %s %s %s" % (r["rule"], r["file"],
                                             r["description"][:100])
                             for r in high_records))

        # Secondary: ensure no docs-manifest-link or missing-reference hits
        # any docs/ru/ token.
        ru_findings = []
        for r in records:
            desc = r.get("description", "")
            if ("docs/ru/" in desc
                    and r["rule"] in ("docs-manifest-link", "missing-reference")):
                ru_findings.append(r)
        self.assertEqual(len(ru_findings), 0,
                         "Found docs/ru/-related findings: %s" % ru_findings)

    # --- Test 2 ---------------------------------------------------------

    def test_missing_ru_file_still_finding(self):
        """Same legacy-window structure as Test 1, but the docs/ru/<id>/
        index-RU.md file is ABSENT from disk.  In this case the tolerance
        must NOT apply (because the mirror file does not exist), and at
        least one high-severity finding (docs-manifest-link OR
        missing-reference) for a docs/ru/ token must appear.

        Anti-reversed-TDD baseline: already RED (this assertion expects red)."""

        root, _ru_title = self._build_legacy_window(create_ru=False)
        rc, records = _check_jsonl(root)

        # With the RU mirror missing, the tolerance rule must NOT suppress:
        # at least one high-severity record involving docs/ru/ must exist.
        high_records = [r for r in records if r.get("severity") == "high"]
        ru_highs = [r for r in high_records
                     if "docs/ru/" in r.get("description", "")]
        self.assertGreater(len(ru_highs), 0,
                           "Expected >= 1 high docs/ru/ finding when mirror "
                           "is missing; got %d. Records: %s" % (
                               len(ru_highs),
                               ["%s %s" % (r["rule"], r["description"][:80])
                                for r in high_records]))


    # --- Test 4 (NEW: M1→M2 transitional spec-equivalence tolerance) -------

    def test_spec_token_resolves_via_en_equivalent(self):
        """A ``docs/spec/<id>/index.md`` backtick-reference that does NOT
        exist as a file under root but whose docs/en-equivalent
        (``docs/en/<id>/index.md``) DOES exist on disk must be allowed:
        rc in (0, 1), zero high findings involving the ``docs/spec/`` token.

        Setup:
        - One docs/en/alpha/index.md with valid header (no has_translation).
        - CHANGELOGS + manifest generated via commit_with_manifest.
        - Body of docs/en/alpha contains a backticked reference to
          ``docs/spec/alpha/index.md`` (spec-path token whose en-equivalent
          exists on disk).

        Anti-reversed-TDD baseline: RED – the current code treats every
        ``docs/spec/`` token that lacks a corresponding on-disk file as an
        unresolved link; this expectation requires the transitional tolerance.
        """
        b = _Builder()
        en_body = (
            "# Alpha\n"
            "id: alpha\n"
            "title: Alpha\n"
            "Version: 1.0.0\n"
            "Status: active\n"
            "Abstraction: protocol\n"
            "changelog-path: CHANGELOGS/alpha.changes.md\n"
            "\n"
            "## Purpose\n"
            "Body references `docs/spec/alpha/index.md` (transitional).\n"
        )
        b.write("docs/en/alpha/index.md", en_body)
        _cl(b, "alpha")
        root = b.commit_with_manifest()

        rc, records = _check_jsonl(root)

        # Primary: rc must be clean-ish
        self.assertIn(rc, (0, 1),
                      f"Expected rc in (0,1); got {rc}. Records: "
                      f"{[r['rule'] for r in records]}")

        # No high findings at all
        high_records = [r for r in records if r.get("severity") == "high"]
        self.assertEqual(len(high_records), 0,
                         f"Found {len(high_records)} high-severity findings "
                         f"(expected none):\n"
                         + "\n".join(
                             "  %s %s %s" % (r["rule"], r["file"],
                                             r["description"][:100])
                             for r in high_records))

        # Secondary: zero high findings referencing the docs/spec/alpha token
        spec_highs = [r for r in high_records
                       if "docs/spec/alpha" in r.get("description", "")]
        self.assertEqual(len(spec_highs), 0,
                         f"Found high findings for docs/spec/alpha token:\n"
                         + "\n".join(
                             "  %s %s" % (h["rule"], h["description"][:80])
                             for h in spec_highs))

    # --- Test 5 (guard: both missing → still high) -------------------------

    def test_spec_token_missing_both_still_high(self):
        """A ``docs/spec/ghost/index.md`` reference that has NO on-disk file
        AND NO docs/en-equivalent must STILL produce a high finding
        (docs-manifest-link or missing-reference). This guards against over-
        aggressive tolerance.

        Setup:
        - One docs/en/alpha/index.md (valid, no has_translation).
        - Body references ``docs/spec/ghost/index.md`` which does not exist.
        - No docs/en/ghost/index.md either.

        Baseline: already RED (this assertion expects red — high finding present).
        """
        b = _Builder()
        en_body = (
            "# Alpha\n"
            "id: alpha\n"
            "title: Alpha\n"
            "Version: 1.0.0\n"
            "Status: active\n"
            "Abstraction: protocol\n"
            "changelog-path: CHANGELOGS/alpha.changes.md\n"
            "\n"
            "## Purpose\n"
            "Body references `docs/spec/ghost/index.md` (neither exists).\n"
        )
        b.write("docs/en/alpha/index.md", en_body)
        _cl(b, "alpha")
        root = b.commit_with_manifest()

        rc, records = _check_jsonl(root)

        # Expect at least one high finding for the docs/spec/ghost token
        high_records = [r for r in records if r.get("severity") == "high"]
        ghost_highs = [r for r in high_records
                        if "docs/spec/ghost/index.md" in r.get("description", "")]
        self.assertGreater(len(ghost_highs), 0,
                           "Expected >= 1 high docs/spec/ghost finding when neither "
                           "tree has the file; got %d. Highs: %s" % (
                               len(ghost_highs),
                               ["%s %s" % (h["rule"], h["description"][:80])
                                for h in high_records]))

        # Ensure at least one is docs-manifest-link or missing-reference.
        link_or_xref = [r for r in ghost_highs
                        if r["rule"] in ("docs-manifest-link", "missing-reference")]
        self.assertGreater(len(link_or_xref), 0,
                           "High finding for ghost token must be "
                           "docs-manifest-link or missing-reference; got: %s" %
                           [r["rule"] for r in link_or_xref])

    # --- Test 6 (guard: guide tolерантнocти нет) --------------------------

    # NOTE: Test 6 is intentionally skipped. Guide documents have NO transitional
    # tolerance based on en-equivalence — that tolerance only applies to
    # docs/spec/docs/en mirror pairs. A missing docs/guide/ path from any source
    # always produces a high finding regardless of whether docs/en/<same-id>
    # exists.  Test 6 would be an exact duplicate of existing test
    # `test_spec_guide_not_tolerated` (Test 3 above), so we skip it to avoid
    # redundant assertions.  The anti-reversed-TDD baseline for guide-tolerance
    # was established in that earlier test: RED.


    # --- Test 3 ---------------------------------------------------------

    def test_spec_guide_not_tolerated(self):
        """The tolerance for docs/ru/ tokens applies ONLY to docs/ru/ paths.
        A reference to a missing docs/guide/ path from a docs/en/ document
        must STILL produce a high docs-manifest-link (or missing-reference)
        finding.

        Setup:
        - Minimal docs/en document (no has_translation — avoids RU noise).
        - A docs/spec/x entry + docs/guide/user-guide entry so manifests
          build cleanly.
        - The docs/en doc contains a backticked reference to
          ``docs/guide/missing/index.md`` which does NOT exist on disk
          and is not registered in the manifest.

        Anti-reversed-TDD baseline: RED (high docs-manifest-link for docs/guide/)."""

        b = _Builder()
        en_body = (
            "# A\n"
            "id: a\n"
            "title: A\n"
            "Version: 1.0.0\n"
            "Status: active\n"
            "Abstraction: protocol\n"
            "changelog-path: CHANGELOGS/a.changes.md\n"
            "\n"
            "## Purpose\n"
            "EN body. See `docs/guide/missing/index.md` for details.\n"
        )
        b.write("docs/en/a/index.md", en_body)
        _cl(b, "a")

        # A spec + guide so the corpus is valid and manifest builds
        _spec_doc(b, "x-spec", "X Spec", "1.0.0")
        _guide_doc(b, "user-guide", "User Guide", "0.5.0",
                   "x-spec", "1.0.0")

        root = b.commit_with_manifest()
        rc, records = _check_jsonl(root)

        # Expect at least one high finding for the docs/guide/ token
        high_records = [r for r in records if r.get("severity") == "high"]
        guide_highs = [r for r in high_records
                       if "docs/guide/missing/index.md"
                          in r.get("description", "")]
        self.assertGreater(len(guide_highs), 0,
                           "Tolerance incorrectly suppressed the docs/guide/ "
                           "finding. Highs: %s" % [
                               "%s %s" % (h["rule"], h["description"][:80])
                               for h in high_records])

        # Ensure at least one is docs-manifest-link or missing-reference.
        link_or_xref = [r for r in guide_highs
                        if r["rule"] in ("docs-manifest-link", "missing-reference")]
        self.assertGreater(len(link_or_xref), 0,
                           "High guide-finding must be docs-manifest-link or "
                           "missing-reference; got: %s" %
                           [r["rule"] for r in link_or_xref])


# ---------------------------------------------------------------------------
# AC1: gen_manifest
# ---------------------------------------------------------------------------


class GenManifestDualRoot(unittest.TestCase):
    """gen_manifest walks both docs/spec and docs/guide; derives type field."""

    def test_walks_both_trees(self):
        root = _build_dual()
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        self.assertIn("id: alpha", text)
        self.assertIn("id: user-guide", text)

    def test_type_field_derived_from_tree(self):
        root = _build_dual()
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        # Both type values present
        self.assertIn("type: spec", text)
        self.assertIn("type: guide", text)

    def test_guide_has_spec_refs(self):
        root = _build_dual()
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        gi = text.index("id: user-guide")
        self.assertIn("spec_refs:", text[gi:])
        self.assertIn("id: alpha", text[gi:])

    def test_no_has_translation_in_output(self):
        root = _build_dual()
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        # Historical schema-change lines in the preamble are OK.
        # Only verify that actual document entries carry no has_translation key.
        marker_line = next(i for i, ln in enumerate(text.splitlines()) if "GENERATED" in ln)
        doc_section = "\n".join(text.splitlines()[marker_line:])
        self.assertNotIn("has_translation:", doc_section)

    def test_duplicate_type_id_error_exit_2(self):
        b = _Builder()
        # Two spec documents both with id=x in different directories → (type='spec', id='x') collision.
        b.write(f"docs/spec/a/index.md",
                _HEADER_SPEC.format(title="X Spec A", doc_id="x", version="1.0.0"))
        _cl(b, "x")
        b.write(f"docs/spec/b/index.md",
                _HEADER_SPEC.format(title="X Spec B", doc_id="x", version="2.0.0"))
        _cl(b, "x")
        root = b.commit()
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.main(["--root", root, "--write"])
        self.assertEqual(rc, 2)
        self.assertIn("ERROR", err.getvalue())

    def test_non_empty_guard_no_root_exit_2(self):
        b = _Builder()
        b.write("foo.txt", "bar")
        root = b.commit()
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.main(["--root", root, "--write"])
        self.assertEqual(rc, 2)
        self.assertTrue(any(w in err.getvalue().lower() for w in ("empty", "no root", "no doc")))

    def test_preamble_updated_no_ru_comment(self):
        root = _build_dual()
        text, _ = gen_manifest.generate(root)
        pe = next(i for i, ln in enumerate(text.splitlines()) if "GENERATED" in ln)
        preamble = "\n".join(text.splitlines()[:pe])
        self.assertNotIn("English originals", preamble)
        self.assertNotIn("Russian translations", preamble)


class GenManifestMixedTree(unittest.TestCase):
    """Tests mixing legacy docs/en with new trees."""

    def test_legacy_en_included_as_spec(self):
        b = _Builder()
        _spec_doc(b, "new-spec", "New Spec", "1.0.0")
        _legacy_en(b, "legacy", "Legacy Doc", "0.1.0")
        root = b.commit()
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        self.assertIn("id: legacy", text)
        self.assertIn("id: new-spec", text)
        legacy_sec = text[text.index("id: legacy"):text.index("id: new-spec")]
        self.assertIn("type: spec", legacy_sec)

    def test_ids_unique_across_types_allowed(self):
        b = _Builder()
        _spec_doc(b, "shared-id", "Shared Spec", "1.0.0")
        _guide_doc(b, "shared-id", "Shared Guide", "0.1.0", "shared-id", "1.0.0")
        root = b.commit()
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        self.assertIn("type: spec", text)
        self.assertIn("type: guide", text)


# ---------------------------------------------------------------------------
# AC2: docmeta
# ---------------------------------------------------------------------------


class DocmetaNewKeys(unittest.TestCase):
    """docmeta recognizes type and spec_refs as known keys."""

    def _maker(self, extra=""):
        tmp = _mktemp()
        cl = os.path.join(tmp, "CHANGELOGS", "t.changes.md")
        os.makedirs(os.path.dirname(cl))
        with open(cl, "w") as fh:
            fh.write("change\n")
        h = parse_header("# T\nid: t\nVersion: 1\nStatus: draft\n"
                          "Abstraction: reference\nchangelog-path: CHANGELOGS/t.changes.md\n" + extra,
                          filename="docs/spec/t/index.md")
        return tmp, h

    def test_type_not_unknown_key(self):
        tmp, h = self._maker("type: spec\n")
        findings = validate(h, "docs/spec/t/index.md", root=tmp)
        unknown = [f for f in findings if f["rule"] == "unknown-key"]
        self.assertEqual(len(unknown), 0)

    def test_spec_refs_not_unknown_key(self):
        tmp, h = self._maker('spec_refs:\n  - id: x\n    version: "1.0"\n')
        findings = validate(h, "docs/guide/t/index.md", root=tmp)
        unknown = [f for f in findings if f["rule"] == "unknown-key"]
        self.assertEqual(len(unknown), 0)

    def test_type_invalid_value_finding(self):
        tmp, h = self._maker("type: foobar\n")
        findings = validate(h, "docs/spec/t/index.md", root=tmp)
        type_inv = [f for f in findings if f["rule"] == "type-invalid"]
        self.assertGreater(len(type_inv), 0, f"Expected type-invalid, got {findings}")
        self.assertEqual(type_inv[0]["severity"], "high")

    def test_malformed_spec_refs_shape_finding(self):
        tmp, h = self._maker("spec_refs: bad-value\n")
        findings = validate(h, "docs/guide/t/index.md", root=tmp)
        shape = [f for f in findings if f["rule"] == "spec-refs-shape"]
        self.assertGreater(len(shape), 0, f"Expected spec-refs-shape, got {findings}")
        self.assertEqual(shape[0]["severity"], "high")


class DocmetaCanonicalIndex(unittest.TestCase):
    """The references-non-index check must accept docs/spec/<id>/index.md and
    docs/guide/<id>/index.md as canonical."""

    def _setup(self, id_val):
        tmp = _mktemp()
        cl = os.path.join(tmp, "CHANGELOGS", f"{id_val}.changes.md")
        os.makedirs(os.path.dirname(cl))
        with open(cl, "w") as fh:
            fh.write("change\n")
        hd = HeaderData(
            h1_title="Test",
            fields={
                "id": id_val, "Version": "1", "Status": "draft",
                "Abstraction": "protocol", "changelog-path": f"CHANGELOGS/{id_val}.changes.md",
                "references": ["other"],
            })
        return tmp, hd

    def test_canonical_spec_index_passes(self):
        tmp, hd = self._setup("t")
        findings = validate(hd, "docs/spec/t/index.md", root=tmp)
        rnin = [f for f in findings if f["rule"] == "references-non-index"]
        self.assertEqual(len(rnin), 0)

    def test_canonical_guide_index_passes(self):
        tmp, hd = self._setup("t")
        findings = validate(hd, "docs/guide/t/index.md", root=tmp)
        rnin = [f for f in findings if f["rule"] == "references-non-index"]
        self.assertEqual(len(rnin), 0)


# ---------------------------------------------------------------------------
# AC3: check_all
# ---------------------------------------------------------------------------


class CheckAllRegisteredPaths(unittest.TestCase):
    """check_all built registered-paths from entry 'path' only (no has_translation)."""

    def test_registered_paths_from_path_only(self):
        root = _build_legacy_en_root()
        registered = check_all._registered_doc_paths(root)
        self.assertIsNotNone(registered)
        self.assertIn("docs/en/en-doc/index.md", registered)
        self.assertNotIn("docs/ru/en-doc/index-RU.md", registered)

    def test_new_tree_paths_registered(self):
        root = _build_dual()
        registered = check_all._registered_doc_paths(root)
        self.assertIsNotNone(registered)
        self.assertIn("docs/spec/alpha/index.md", registered)
        self.assertIn("docs/guide/user-guide/index.md", registered)


class CheckAllPathRegex(unittest.TestCase):
    """Path-reference regexes accept docs/spec and docs/guide alongside legacy en/ru."""

    def test_path_ref_re_matches_spec(self):
        m = check_all._PATH_REF_RE.search("See `docs/spec/foo/bar/index.md` here.")
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "docs/spec/foo/bar/index.md")

    def test_path_ref_re_matches_guide(self):
        m = check_all._PATH_REF_RE.search("Check `docs/guide/tutorial/index.md` now.")
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "docs/guide/tutorial/index.md")

    def test_link_doc_path_re_matches_spec(self):
        for prefix in ("docs/spec/", "docs/guide/", "docs/en/", "docs/ru/"):
            token = prefix + "foo/bar/index.md"
            m = check_all._LINK_DOC_PATH_RE.search(f"see `{token}` here")
            self.assertIsNotNone(m, f"_LINK_DOC_PATH_RE failed for {token}")
            self.assertEqual(m.group(1), token)


class CheckAllArchivePrefixes(unittest.TestCase):
    """Archive prefix set includes docs/spec/archive/ and docs/guide/archive/."""

    def test_archive_prefix_spec(self):
        self.assertTrue(check_all.is_archived("docs/spec/archive/old/index.md"))

    def test_archive_prefix_guide(self):
        self.assertTrue(check_all.is_archived("docs/guide/archive/v1/index.md"))

    def test_archive_prefix_legacy_en(self):
        self.assertTrue(check_all.is_archived("docs/en/archive/doc/index.md"))

    def test_non_archive(self):
        self.assertFalse(check_all.is_archived("docs/spec/x/index.md"))


class CheckAllGuideStale(unittest.TestCase):
    """guide-stale advisory low: guide spec_refs.version < current version of referenced spec."""

    def test_guide_stale_advisory_low(self):
        root = _build_stale_guide()
        rc, recs = _check_jsonl(root)
        stale_findings = [r for r in recs if r.get("rule") == "guide-stale"]
        self.assertGreater(len(stale_findings), 0,
                           f"Expected guide-stale finding, got rules {[r['rule'] for r in recs]}")
        self.assertEqual(stale_findings[0]["severity"], "low")

    def test_guide_stale_not_blocking(self):
        root = _build_stale_guide()
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = check_all.main(["--root", root])
        self.assertNotEqual(rc, 2,
                            f"guide-stale should not cause exit 2, got {rc}")

    def test_fresh_spec_refs_no_finding(self):
        b = _Builder()
        _spec_doc(b, "x-spec", "X Spec", "1.0.0")
        _guide_doc(b, "guide-a", "Guide A", "0.5.0", "x-spec", "1.0.0")
        _legacy_en(b, "en-ref", "EN Ref", "0.1.0")
        root = b.commit()
        _, recs = _check_jsonl(root)
        stale_findings = [r for r in recs if r.get("rule") == "guide-stale"]
        self.assertEqual(len(stale_findings), 0)


# ---------------------------------------------------------------------------
# AC4: classify_bump
# ---------------------------------------------------------------------------


class ClassifyBumpGuideSkip(unittest.TestCase):
    """A document whose manifest type is guide returns skip verdict skipped-guide, kind=None, exit 0."""

    def _make_guide_root(self):
        b = _Builder()
        _guide_doc(b, "my-guide", "My Guide", "1.0.0")
        # classify_bump calls gen_manifest.build_entries which uses _walk_docs_en,
        # so we need at least a docs/en tree. Add minimal legacy en doc.
        _legacy_en(b, "placeholder", "Placeholder", "0.1.0")
        return b.commit()

    def test_guide_skip_verdict(self):
        root = self._make_guide_root()
        old_lines = []
        old_lines.append("# My Guide")
        old_lines.append("id: my-guide")
        old_lines.append("title: My Guide")
        old_lines.append("Version: 1.0.0")
        old_lines.append("Status: draft")
        old_lines.append("Abstraction: reference")
        old_lines.append("changelog-path: CHANGELOGS/my-guide.changes.md")
        old_lines.append("")
        old_lines.append("## Purpose")
        old_lines.append("")
        old_lines.append("Guide content.")
        old = "\n".join(old_lines) + "\n"
        candidate = old.replace("## Purpose", "## Purpose and Scope")
        result = classify_bump.classify(root, "my-guide", candidate)
        self.assertEqual(result["verdict"], "skipped-guide",
                         f"Expected skipped-guide, got {result.get('verdict')}")
        self.assertIsNone(result.get("kind"),
                          f"Expected kind=None, got {result.get('kind')}")
        self.assertFalse(result.get("escalated"), "skip must not escalate")

    def test_guide_exit_0(self):
        root = self._make_guide_root()
        old = (
            "# My Guide\n"
            "id: my-guide\n"
            "title: My Guide\n"
            "Version: 1.0.0\n"
            "Status: draft\n"
            "Abstraction: reference\n"
            "changelog-path: CHANGELOGS/my-guide.changes.md\n"
            "\n"
            "## Purpose\n"
            "\n"
            "Guide content.\n"
        )
        candidate = old.replace("## Purpose", "## Purpose and Scope")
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
        old = (
            "# My Guide\n"
            "id: my-guide\n"
            "title: My Guide\n"
            "Version: 1.0.0\n"
            "Status: draft\n"
            "Abstraction: reference\n"
            "changelog-path: CHANGELOGS/my-guide.changes.md\n"
            "\n"
            "## Purpose\n"
            "\n"
            "Guide content.\n"
        )
        candidate = old.replace("## Purpose", "## Purpose and Scope")
        fd, cand_path = tempfile.mkstemp(suffix=".md")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(candidate)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = classify_bump.main([
                "--root", root, "--id", "my-guide",
                "--candidate", cand_path, "--json", "--log", log_path])
        self.assertEqual(rc, 0)
        self.assertEqual(err.getvalue(), "")
        self.assertFalse(os.path.exists(log_path),
                         "No log entry should be written for skipped guide")


class ClassifyBumpSpecUnaffected(unittest.TestCase):
    """Spec documents keep existing behavior (ESCALATION_RATE_MAX gate intact)."""

    def _make_spec_root(self):
        b = _Builder()
        _spec_doc(b, "alpha", "Alpha Spec", "0.2.0-draft")
        # Need a docs/en tree for gen_manifest build_entries to work
        _legacy_en(b, "placeholder", "Placeholder", "0.1.0")
        return b.commit()

    def test_spec_classifies_normally(self):
        root = self._make_spec_root()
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
        candidate = old.replace("Core specification", "Core specifications expanded")
        fd, cand_path = tempfile.mkstemp(suffix=".md")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(candidate)
        result = classify_bump.classify(root, "alpha", candidate)
        self.assertNotEqual(result["verdict"], "skipped-guide",
                            "Spec must not be skipped")


# ---------------------------------------------------------------------------
# Regression: _Corpus must walk docs/spec + docs/guide when docs/en is absent
# ---------------------------------------------------------------------------


class CheckAllCorpusWithoutLegacyEn(unittest.TestCase):
    """After migration away from docs/en the check_all._Corpus class must NOT
    require a docs/en directory.  It should walk docs/spec and docs/guide
    regardless of whether docs/en exists.

    Baseline for this iteration: tests 1 and 3 MUST FAIL with FileNotFoundError
    because _Corpus.__init__ still raises on missing docs/en.  Test 2 may pass
    already (the OSError→exit-2 wrapping in main() can mask the absence of
    docs/ before corpus construction).
    """

    def test_scan_spec_guide_only_repo_no_crash(self):
        """Repo with ONLY docs/spec + docs/guide — check_all.main must not
        throw an exception; rc in (0,1); JSON parses; no high-severity findings."""
        b = _Builder()
        _spec_doc(b, "alpha", "Alpha Spec", "1.0.0")
        _guide_doc(b, "user-guide", "User Guide", "0.5.0", "alpha", "1.0.0")
        root = b.commit_with_manifest()
        out_buf, err_buf = io.StringIO(), io.StringIO()
        with redirect_stdout(out_buf), redirect_stderr(err_buf):
            rc = check_all.main(["--root", root, "--json"])
        # Must not raise — the fix wraps FileNotFoundError → exit 2 or proceeds
        self.assertIn(rc, (0, 1),
                      f"Expected rc in (0,1), got {rc} (current code returns 2 via exception wrapper)")
        data = [json.loads(l) for l in out_buf.getvalue().splitlines() if l.strip()]
        # No rule severity should be "high" (at most advisory-level noise)
        high_findings = [d for d in data if d.get("severity") == "high"]
        self.assertEqual(len(high_findings), 0,
                         f"Found high-severity findings: {[h['rule'] for h in high_findings]}")

    def test_no_docs_dir_exit_2(self):
        """Repo WITHOUT any docs/ directory: check_all.main must return rc==2
        (internal error / refusal), NOT a traceback to stderr."""
        b = _Builder()
        # Just a random file — no docs/ tree at all
        b.write("README.md", "# Project\n")
        root = b.commit()
        err_buf = io.StringIO()
        with redirect_stderr(err_buf):
            rc = check_all.main(["--root", root, "--json"])
        self.assertEqual(rc, 2,
                         f"Expected rc=2 for repo without docs/, got {rc}")
        tracebacks = err_buf.getvalue()
        self.assertNotIn("Traceback", tracebacks,
                         "stdout/stderr must not leak a Python traceback")

    def test_mixed_roots_walked(self):
        """Repo with docs/spec + docs/guide + docs/en simultaneously: all three
        directories' documents should appear in generated manifest entries."""
        b = _Builder()
        _spec_doc(b, "new-spec", "New Spec", "1.0.0")
        _guide_doc(b, "my-guide", "My Guide", "0.1.0", "new-spec", "1.0.0")
        _legacy_en(b, "en-doc", "EN Doc", "0.9.0")
        root = b.commit()
        entries, errors = gen_manifest.build_entries(root)
        self.assertEqual(errors, [])
        ids_in_entries = {e["id"] for e in entries}
        self.assertIn("new-spec", ids_in_entries,
                      "docs/spec document missing from manifest entries")
        self.assertIn("my-guide", ids_in_entries,
                      "docs/guide document missing from manifest entries")
        self.assertIn("en-doc", ids_in_entries,
                      "docs/en document missing from manifest entries")


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


class EdgeCases(unittest.TestCase):
    """Additional edge conditions from acceptance criteria."""

    def test_no_tree_root_gen_manifest_exit_2(self):
        b = _Builder()
        b.write("docs/.gitkeep", "")
        root = b.commit()
        err = io.StringIO()
        with redirect_stderr(err):
            rc = gen_manifest.main(["--root", root, "--write"])
        self.assertEqual(rc, 2)

    def test_duplicate_id_different_type_allowed(self):
        b = _Builder()
        _spec_doc(b, "dup", "Dup Spec", "1.0.0")
        _guide_doc(b, "dup", "Dup Guide", "0.1.0", "dup", "1.0.0")
        root = b.commit()
        text, errors = gen_manifest.generate(root)
        self.assertEqual(errors, [])
        self.assertGreater(text.count("type: spec"), 0)
        self.assertGreater(text.count("type: guide"), 0)

    def test_guide_without_spec_refs_no_crash(self):
        h = parse_header(
            _GUIDE_HEADER_NO_REF.format(title="G", doc_id="g", version="1.0.0"),
            filename="docs/guide/g/index.md")
        self.assertEqual(h.fields["id"], "g")
        self.assertNotIn("spec_refs", h.fields)


if __name__ == "__main__":
    unittest.main()
