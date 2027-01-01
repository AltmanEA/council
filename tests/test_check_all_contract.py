"""Contract tests for the ``check-all`` module (facade ``tools/check_all.py``
+ private package ``tools/check_all_lib/``).

Written from the module contract (``## check-all`` in decomposition contracts,
delivered as quoted data in the cycle prompt) and target task T5. Unittest
only; deterministic; temp dirs only; no network; no real clock dependence.
Import layout: ``tools/`` on ``sys.path``, top-level ``import check_all`` —
works on the PRE-CHANGE monolith (collection never errors); the module-layout
invariants fail on the monolith and pass after the rewrite, while the
behaviour tests pin the preserved contract on both. Banned-token names are
built by concatenation so this file never carries a literal occurrence.
"""
import ast
import inspect
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import check_all

HERE = os.path.dirname(os.path.abspath(__file__))
FACADE = os.path.join(os.path.dirname(HERE), "tools", "check_all.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE), "check_all_lib")
CORPUS = os.path.join(HERE, "fixtures", "check_all", "corpus")

_BANNED_TOKENS = ["import" + "lib", "__" + "import" + "__", "exe" + "c"]

#: Exact contract mapping group token -> concrete rule ids (RULE_GROUPS),
#: written in the exact RULE_DISPATCH contract order (dict order is the
#: dispatch order; the first seven groups own a corpus rule callable).
EXPECTED_GROUPS = {
    "line-count": {"line-count"},
    "changelog": {"changelog-path-missing", "changelog-path-location"},
    "cross-ref": {"missing-reference", "broken-anchor", "unresolved-reference", "ambiguous-section-reference", "exempt-reference"},
    "manifest-parity": {"manifest-drift", "orphan", "parity-skipped"},
    "naming": {"naming"},
    "schema": {"frontmatter", "required-field", "version-format", "last-modified-deprecated", "unknown-key", "references-non-index"},
    "link-integrity": {"docs-manifest-link", "code-docs-link"},
    "backlog-schema": {"backlog-id-format", "backlog-id-duplicate", "backlog-missing-field", "backlog-hash-format", "backlog-status-enum", "backlog-severity-enum", "backlog-subjects", "backlog-field-length", "backlog-superseded-by", "backlog-annotation-date-format"},
    "guide-stale": {"guide-stale"},
    "manifest-source-drift": {"manifest-source-drift"},
    "engine-links": {"engine-link-forbidden-form"},
    "tools-inventory": {"tools-inventory-drift"},
    "ca3-skipguard": {"ca3-skipguard"},
    "wal-vs-guard": {"wal-vs-guard"},
    "guarantee-marker": {"guarantee-marker"},
    "brief-header": {"brief-header"},
    "controlled-file-deletion": {"controlled-file-deletion"},
    "audit-invariants": {"audit-invariants"},
    "review-language-compliance": {"review-language-compliance"},
    "knowledge-parity": {"knowledge-facet-orphan", "knowledge-manifest-dangling", "knowledge-facet-crossrole", "knowledge-web-trail-missing", "knowledge-webqueue-jam", "knowledge-webqueue-aged"},
    "host-boundary": {"host-boundary"},
    "backlog-evidence-exists": {"backlog-evidence-exists"},
}

#: Corpus-rule attribute per first-seven group (None elsewhere: the on-disk
#: advisories are special-cased in scan()).
_CORPUS_RULES = {"line-count": "check_rule1_line_count",
                 "changelog": "check_rule2_changelog",
                 "cross-ref": "check_rule4_cross_refs",
                 "manifest-parity": "check_rule6_manifest_parity",
                 "naming": "check_naming", "schema": "check_schema",
                 "link-integrity": "check_link_integrity"}
EXPECTED_DISPATCH = [(g, _CORPUS_RULES.get(g)) for g in EXPECTED_GROUPS]

#: Public surface the facade must expose (contract "Exported symbols").
PUBLIC_NAMES = [
    "scan", "main", "LINE_LIMIT", "LINK_INTEGRITY_CODE_DIRS", "RULE_DISPATCH",
    "RULE_GROUPS", "EPILOG", "check_rule1_line_count", "check_rule2_changelog",
    "check_rule4_cross_refs", "check_rule6_manifest_parity", "check_naming",
    "check_schema", "check_link_integrity", "check_backlog_schema",
    "check_guide_stale", "check_manifest_source_drift", "check_engine_links",
    "check_tools_inventory", "check_ca3_skipguard", "check_wal_vs_guard",
    "check_guarantee_marker", "check_brief_header",
    "check_controlled_file_deletion", "check_audit_invariants",
    "check_review_language_compliance", "check_knowledge_parity",
    "check_host_boundary", "check_backlog_evidence_exists", "parse_glossary",
    "is_archived", "DocMetaError",
]

#: Private names pinned for classify-bump and existing owned tests.
PINNED_PRIVATE = [
    "_Corpus", "_visible_lines", "_SECTION_REF_RE", "_BOLD_LEAD_RE",
    "_registered_doc_paths", "_RU_DATE_RE", "_ISO_DATE_RE", "_RU_MONTH_NAMES",
    "_ANNOTATION_DATE_FORMAT_ACTIVATED", "_bad_iso_date_tokens",
    "_bad_ru_date_tokens", "_REASON_MARKERS", "_PATH_REF_RE",
    "_LINK_DOC_PATH_RE",
]


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _clean_root():
    """Fresh temp copy of the clean fixture corpus (parity, no findings)."""
    root = os.path.join(tempfile.mkdtemp(), "repo")
    shutil.copytree(CORPUS, root)
    return root


def _write(root, rel, text):
    abs_path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    with open(abs_path, "w", encoding="utf-8") as fh:
        fh.write(text)


def _run(root, *argv):
    args = [] if root is None else ["--root", root]
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = check_all.main(args + list(argv))
    return rc, out.getvalue(), err.getvalue()


class ModuleLayout(unittest.TestCase):
    """Layout invariants — REQUIRED RED on the pre-change monolith."""

    def test_private_package_exists_beside_facade(self):
        self.assertTrue(os.path.isdir(LIB_DIR),
                        "private package tools/check_all_lib/ missing")
        self.assertTrue(os.path.isfile(os.path.join(LIB_DIR, "__init__.py")))

    def test_facade_has_no_inline_definitions(self):
        for node in ast.parse(_read(FACADE)).body:
            self.assertNotIsInstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                "facade must be a thin re-export module: line %s"
                % getattr(node, "lineno", "?"))

    def test_no_banned_dynamic_loading_tokens_in_facade_or_lib(self):
        pattern = re.compile(r"\b(?:" + "|".join(_BANNED_TOKENS) + r")\b")
        sources = {"facade": _read(FACADE)}
        if os.path.isdir(LIB_DIR):
            sources.update({"lib:" + n: _read(os.path.join(LIB_DIR, n))
                            for n in sorted(os.listdir(LIB_DIR))
                            if n.endswith(".py")})
        for label, src in sources.items():
            self.assertIsNone(pattern.search(src),
                              f"{label}: banned dynamic-loading token found")


class PublicSurface(unittest.TestCase):
    def test_all_exact_and_finding_quirk_preserved(self):
        self.assertEqual(check_all.__all__, ["Finding", "scan", "main"])
        # Parked legacy quirk: Finding is listed in __all__ with NO module
        # attribute; the rewrite must NOT "fix" it.
        self.assertFalse(hasattr(check_all, "Finding"))

    def test_public_constants_exact_values(self):
        self.assertEqual(check_all.LINE_LIMIT, 200)
        self.assertEqual(check_all.LINK_INTEGRITY_CODE_DIRS, ())

    def test_public_names_exist_on_facade(self):
        for name in PUBLIC_NAMES:
            self.assertTrue(hasattr(check_all, name), name)
        self.assertTrue(callable(check_all.main))
        self.assertTrue(callable(check_all.scan))

    def test_pinned_private_names_exist_on_facade(self):
        for name in PINNED_PRIVATE:
            self.assertTrue(hasattr(check_all, name), name)

    def test_signatures(self):
        sig = inspect.signature(check_all.scan)
        self.assertEqual(list(sig.parameters), ["root", "rules",
                                                "strict_links", "core_root"])
        self.assertIs(sig.parameters["rules"].default, None)
        self.assertIs(sig.parameters["strict_links"].default, False)
        self.assertIs(sig.parameters["core_root"].default, None)
        sig = inspect.signature(check_all.main)
        self.assertEqual(list(sig.parameters), ["argv"])
        self.assertIs(sig.parameters["argv"].default, None)
        self.assertEqual(
            list(inspect.signature(check_all.parse_glossary).parameters),
            ["path"])

    def test_epilog_names_exit_codes_and_json(self):
        self.assertIsInstance(check_all.EPILOG, str)
        self.assertTrue(check_all.EPILOG.strip())
        low = check_all.EPILOG.lower()
        self.assertIn("exit code", low)
        for token in ("0", "1", "2", "--json", "rule", "severity", "file",
                      "description"):
            self.assertIn(token, low)


class RuleGroupsAndDispatch(unittest.TestCase):
    def test_rule_groups_exact_22_tokens_and_mapping(self):
        groups = check_all.RULE_GROUPS
        self.assertIsInstance(groups, dict)
        self.assertEqual(len(groups), 22)
        self.assertEqual(set(groups), set(EXPECTED_GROUPS))
        for token, rules in EXPECTED_GROUPS.items():
            self.assertEqual(set(groups[token]), rules, token)

    def test_rule_dispatch_exact_order_and_mapping(self):
        dispatch = check_all.RULE_DISPATCH
        self.assertIsInstance(dispatch, list)
        self.assertEqual(len(dispatch), 22)
        for (name, fn), (exp_name, exp_attr) in zip(
                dispatch, EXPECTED_DISPATCH):
            self.assertEqual(name, exp_name)
            if exp_attr is None:
                self.assertIsNone(fn, name)
            else:
                self.assertIs(fn, getattr(check_all, exp_attr), name)


class ErrorModel(unittest.TestCase):
    def test_scan_unknown_rule_raises_value_error(self):
        root = _clean_root()
        with self.assertRaises(ValueError):
            check_all.scan(root, rules=["no-such-group"])

    def test_scan_missing_tree_raises_private_no_tree_error(self):
        empty = os.path.join(tempfile.mkdtemp(), "empty")
        os.makedirs(empty)
        with self.assertRaises(Exception) as ctx:
            check_all.scan(empty)
        self.assertEqual(type(ctx.exception).__name__,
                         "_NoDocumentationTreeError")

    def test_main_bad_rule_stderr_error_prefix_rc2(self):
        rc, out, err = _run(None, "--rule", "no-such-group")
        self.assertEqual(rc, 2)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("ERROR: "), err)

    def test_main_empty_root_internal_error_rc2(self):
        empty = os.path.join(tempfile.mkdtemp(), "empty")
        os.makedirs(empty)
        rc, out, err = _run(empty)
        self.assertEqual(rc, 2)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith(
            "check_all: INTERNAL ERROR:"), err)

    def test_main_clean_fixture_corpus_rc0_silent(self):
        root = _clean_root()
        rc, out, err = _run(root, "--rule", "line-count")
        self.assertEqual(rc, 0)
        self.assertEqual(out, "")
        self.assertEqual(err, "")


class JsonAndHumanOutput(unittest.TestCase):
    """CLI output contract on a tiny temp corpus with one high finding.

    Fixture: docs/spec/a/index.md whose body references a missing
    docs/spec/nope/missing.md path token. With --rule cross-ref only the
    missing-reference group runs (no manifest needed), producing exactly
    one high finding.
    """

    def _root(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        _write(root, "docs/spec/a/index.md",
               "# A Document\nid: a\nVersion: 1.0.0\nStatus: active\n"
               "Abstraction: protocol\n\n"
               "See docs/spec/nope/missing.md for details.\n")
        return root

    def test_json_shape_and_exit_code(self):
        rc, out, err = _run(self._root(), "--rule", "cross-ref", "--json")
        self.assertEqual(rc, 2)
        self.assertEqual(err, "")
        lines = [ln for ln in out.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 1)
        rec = json.loads(lines[0])
        self.assertEqual(set(rec), {"rule", "severity", "file",
                                    "description"})
        self.assertEqual(rec["severity"], "high")
        self.assertEqual(rec["rule"], "missing-reference")
        self.assertEqual(rec["file"], "docs/spec/a/index.md")

    def test_human_rendering_headers_and_token_contract(self):
        rc, out, err = _run(self._root(), "--rule", "cross-ref")
        self.assertEqual(rc, 2)
        self.assertEqual(err, "")
        self.assertIn("\U0001f6a8 critical: 1", out)
        self.assertIn("\u26a0 findings: 1", out)
        self.assertIn("rule=missing-reference severity=high "
                      "file=docs/spec/a/index.md", out)


class CorpusInternals(unittest.TestCase):
    """_Corpus and private-helper contract on temp roots."""

    def test_corpus_docs_sorted_and_archive_excluded(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        _write(root, "docs/spec/b/index.md", "# B\n")
        _write(root, "docs/spec/archive/x.md", "# X\n")
        _write(root, "docs/en/a/index.md", "# A\n")
        corpus = check_all._Corpus(root)
        self.assertEqual(corpus.docs,
                         ["docs/en/a/index.md", "docs/spec/b/index.md"])
        self.assertNotIn("docs/spec/archive/x.md", corpus.docs)

    def test_corpus_texts_lines_headers(self):
        corpus = check_all._Corpus(_clean_root())
        rel = "docs/en/alpha/index.md"
        self.assertIn(rel, corpus.texts)
        self.assertEqual(corpus.lines[rel], corpus.texts[rel].splitlines())
        self.assertIn(rel, corpus.headers)

    def test_visible_lines_hides_fences_and_html_comments(self):
        lines = ["a", "```", "hidden", "```", "<!-- c --> tail", "b"]
        pairs = check_all._visible_lines(lines)
        self.assertEqual([text for _, text in pairs], ["a", " tail", "b"])
        self.assertEqual([idx for idx, _ in pairs], [0, 4, 5])

    def test_registered_doc_paths_missing_manifest_none(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        os.makedirs(os.path.join(root, "docs", "spec"))
        self.assertIsNone(check_all._registered_doc_paths(root))

    def test_registered_doc_paths_minimal_manifest(self):
        root = os.path.join(tempfile.mkdtemp(), "repo")
        _write(root, "docs-manifest.yaml",
               "documents:\n  - id: a\n    path: docs/spec/a/index.md\n")
        self.assertEqual(check_all._registered_doc_paths(root),
                         {"docs/spec/a/index.md"})

    def test_bad_iso_date_tokens(self):
        self.assertEqual([t for t, _ in
                          check_all._bad_iso_date_tokens("2026-02-30")],
                         ["2026-02-30"])
        self.assertEqual(check_all._bad_iso_date_tokens("2026-02-28"), [])
        self.assertEqual([t for t, _ in
                          check_all._bad_iso_date_tokens("2026-13-01")],
                         ["2026-13-01"])

    def test_bad_ru_date_tokens(self):
        self.assertEqual([t for t, _ in
                          check_all._bad_ru_date_tokens("31 февраля 2026 г.")],
                         ["31 февраля 2026 г."])
        self.assertEqual(
            check_all._bad_ru_date_tokens("28 февраля 2026 г."), [])


class GlossaryParser(unittest.TestCase):
    def test_missing_file_returns_empty_dict(self):
        missing = os.path.join(tempfile.mkdtemp(), "nope.md")
        self.assertEqual(check_all.parse_glossary(missing), {})

    def test_parses_bold_term_lines_lowercased_keys(self):
        path = os.path.join(tempfile.mkdtemp(), "glossary.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("**English term** (Кириллица) — definition\n")
        self.assertEqual(check_all.parse_glossary(path),
                         {"english term": "Кириллица"})


if __name__ == "__main__":
    unittest.main()