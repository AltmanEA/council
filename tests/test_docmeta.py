"""Contract tests for the ``docmeta`` module (facade ``tools/docmeta.py``).

Written from the module contract (``## docmeta`` in decomposition
contracts, delivered as quoted data in the cycle prompt) plus the
behavioural spec and error model of the pilot consensus (Appendix A1/C).
unittest only; deterministic; no network; import layout: ``tools/`` on
``sys.path``, top-level ``import docmeta``.

Coverage: exported symbols and ``__all__`` (9 legacy names + ``VERSION_RE``),
exact constant values, ``DocMetaError`` attributes/``str()``, ``HeaderData``
defaults and fresh containers, ``is_archived``, ``parse_header`` rules and
every declared error path, all nine ``validate`` rules with exact
rule/severity, finding-dict shape, non-mutation, determinism, parked
(preserved-as-is) observations, and repository rules (no CLI ``main``,
dependency direction).
"""
import copy
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import docmeta
from docmeta import DocMetaError, HeaderData, parse_header, validate

#: The ten public names the contract pins in ``__all__``.
CONTRACT_ALL = {
    "REQUIRED_KEYS", "KNOWN_KEYS", "ARCHIVE_PREFIXES", "ARCHIVE_LEGACY_KEYS",
    "is_archived", "DocMetaError", "HeaderData", "parse_header", "validate",
    "VERSION_RE",
}

GOOD = """\
# My Document
id: my-doc
title: My Document Title
Version: 0.5.5
Status: draft
Abstraction: protocol
changelog-path: CHANGELOGS/my-doc.changes.md
references: [alpha, beta]
"""

MINIMAL = """\
# Minimal
id: minimal
Version: 1
Status: active
Abstraction: conceptual
changelog-path: CHANGELOGS/minimal.changes.md
"""

BASE_FIELDS = {"id": "t", "Version": "1.0.0", "Status": "draft",
               "Abstraction": "protocol",
               "changelog-path": "CHANGELOGS/t.changes.md"}


def _base_block():
    return {"id": "t", "Version": "1", "Status": "draft",
            "Abstraction": "reference",
            "changelog-path": "CHANGELOGS/t.changes.md"}


def _doc(block):
    """Render ``# T`` + a ``Key: value`` block from a dict."""
    return "# T\n" + "".join(f"{k}: {v}\n" for k, v in block.items())


class _ParseHelper(unittest.TestCase):
    def assert_parse_error(self, text, filename="bad.md"):
        """Assert DocMetaError with echoed filename and a non-empty reason."""
        with self.assertRaises(DocMetaError) as ctx:
            parse_header(text, filename)
        exc = ctx.exception
        self.assertEqual(exc.filename, filename)
        self.assertIsInstance(exc.reason, str)
        self.assertTrue(exc.reason)
        self.assertEqual(str(exc), f"{filename}: {exc.reason}")
        return exc


class PublicSurface(unittest.TestCase):
    def test_all_lists_exactly_the_contract_names(self):
        self.assertEqual(set(docmeta.__all__), CONTRACT_ALL)
        self.assertEqual(len(docmeta.__all__), len(CONTRACT_ALL))
        self.assertIn("VERSION_RE", docmeta.__all__)
        self.assertNotIn("_VERSION_RE", docmeta.__all__)

    def test_version_re_pattern_and_alias(self):
        self.assertEqual(docmeta.VERSION_RE.pattern,
                         r"^\d+(\.\d+){0,2}(-draft)?$")
        self.assertIs(docmeta._VERSION_RE, docmeta.VERSION_RE)
        self.assertTrue(callable(docmeta._VERSION_RE.match))

    def test_version_re_matches_contract_values(self):
        for v in ("1", "0.5", "0.5.5", "0.19.0-draft", "2.0-draft"):
            self.assertIsNotNone(docmeta.VERSION_RE.match(v), v)
        for v in ("1.2.3.4", "abc", "", "v1", "1.0-rc", "1..2"):
            self.assertIsNone(docmeta.VERSION_RE.match(v), v)

    def test_constants_exact_values(self):
        self.assertEqual(docmeta.REQUIRED_KEYS,
                         ("id", "Version", "Status", "Abstraction",
                          "changelog-path"))
        self.assertEqual(docmeta.KNOWN_KEYS, docmeta.REQUIRED_KEYS + (
            "title", "references", "allow_non_index_paths",
            "Last Modified", "type", "spec_refs"))
        self.assertEqual(docmeta.ARCHIVE_PREFIXES, (
            "docs/en/archive/", "docs/ru/archive/", "docs/spec/archive/",
            "docs/guide/archive/", "docs/archive/"))
        self.assertEqual(docmeta.ARCHIVE_LEGACY_KEYS, ("has_translation",))

    def test_facade_has_no_cli_main(self):
        self.assertFalse(hasattr(docmeta, "main"))

    def test_dependency_direction_no_consumer_or_manifest_imports(self):
        tools_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        tools_dir = os.path.join(tools_dir, "tools")
        code = ("import sys; sys.path.insert(0, %r); import docmeta; "
                "bad = {'manifest', 'gen_manifest', 'check_all', "
                "'bump_version', 'classify_bump'}; "
                "print('LEAK' if bad.intersection(sys.modules) else 'OK')"
                % tools_dir)
        proc = subprocess.run([sys.executable, "-c", code],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "OK")


class ErrorTypeAndDataTypes(unittest.TestCase):
    def test_docmeta_error_attributes_and_str(self):
        exc = DocMetaError("a.md", "because")
        self.assertIsInstance(exc, Exception)
        self.assertEqual(exc.filename, "a.md")
        self.assertEqual(exc.reason, "because")
        self.assertEqual(str(exc), "a.md: because")

    def test_headerdata_defaults_are_fresh_containers(self):
        h1 = HeaderData(h1_title="T")
        h2 = HeaderData(h1_title="T")
        self.assertEqual(h1.fields, {})
        self.assertEqual(h1.warnings, [])
        h1.fields["k"] = "v"
        h1.warnings.append("w")
        self.assertEqual(h2.fields, {})
        self.assertEqual(h2.warnings, [])

    def test_headerdata_requires_h1_title(self):
        with self.assertRaises(TypeError):
            HeaderData()

    def test_is_archived_plain_prefix_check(self):
        for prefix in docmeta.ARCHIVE_PREFIXES:
            self.assertTrue(docmeta.is_archived(prefix + "x/index.md"), prefix)
        for rel in ("docs/spec/x/index.md", "docs/archive-notes/x.md",
                    "docs/en/x.md", ""):
            self.assertFalse(docmeta.is_archived(rel), rel)


class ParseHeaderSuccess(_ParseHelper):
    def test_full_fields(self):
        h = parse_header(GOOD, "docs/en/my-doc/index.md")
        self.assertEqual(h.h1_title, "My Document")
        self.assertEqual(h.fields["id"], "my-doc")
        self.assertEqual(h.fields["title"], "My Document Title")
        self.assertEqual(h.fields["Version"], "0.5.5")
        self.assertEqual(h.fields["references"], ["alpha", "beta"])
        self.assertEqual(h.warnings, [])

    def test_minimal_required_only(self):
        h = parse_header(MINIMAL, "docs/en/minimal/index.md")
        self.assertEqual(h.h1_title, "Minimal")
        self.assertEqual(set(h.fields), set(docmeta.REQUIRED_KEYS))

    def test_h1_anywhere_in_text_and_title_stripped(self):
        h = parse_header("preamble text\n\n#   Spaced Title  \n"
                         + _doc(_base_block()))
        self.assertEqual(h.h1_title, "Spaced Title")

    def test_blank_lines_between_h1_and_block_tolerated(self):
        h = parse_header("# T\n\n\n" + _doc(_base_block()))
        self.assertEqual(h.fields["id"], "t")

    def test_comment_line_under_h1_tolerated(self):
        text = ("# T\n<!-- @id: D-ABC123 | @version: 0 -->\n"
                + _doc(_base_block()))
        h = parse_header(text)
        self.assertEqual(h.fields["id"], "t")
        self.assertEqual(set(h.fields), set(docmeta.REQUIRED_KEYS))

    def test_comment_lines_between_h1_and_block_with_blanks(self):
        text = ("# T\n\n<!-- one -->\n\n<!-- two -->\n"
                + _doc(_base_block()))
        self.assertEqual(parse_header(text).fields["id"], "t")

    def test_complete_comment_inside_block_excluded_from_yaml(self):
        text = _doc(_base_block()) + "<!-- @id: D-ABC123 -->\n"
        h = parse_header(text)
        # YAML unquoted 1 parses as int; the comment line is excluded so
        # the block stays a valid mapping.
        self.assertEqual(h.fields["Version"], 1)

    def test_value_normalization(self):
        text = _doc(_base_block()) + (
            "Last Modified: 2026-11-12 10:30:00\n"
            "note:\ncount: 5\nflag: true\nmeta: {a: 1}\n"
            "dates: [2026-01-02, x]\n")
        h = parse_header(text)
        self.assertEqual(h.fields["Last Modified"], "2026-11-12")
        self.assertIsNone(h.fields["note"])
        self.assertEqual(h.fields["count"], 5)
        self.assertIs(h.fields["flag"], True)
        self.assertEqual(h.fields["meta"], {"a": 1})
        self.assertEqual(h.fields["dates"], ["2026-01-02", "x"])

    def test_unknown_keys_kept_in_fields(self):
        h = parse_header(_doc(dict(_base_block(), Custom="x", Other=1)))
        self.assertEqual(h.fields["Custom"], "x")
        self.assertEqual(h.fields["Other"], 1)

    def test_pure_deterministic_and_warnings_empty(self):
        a = parse_header(GOOD)
        b = parse_header(GOOD)
        self.assertEqual(a, b)
        self.assertEqual(a.warnings, [])


class ParseHeaderErrors(_ParseHelper):
    def test_no_h1(self):
        exc = self.assert_parse_error("id: x\nVersion: 1\n")
        self.assertIn("H1", exc.reason)

    def test_default_filename_placeholder(self):
        with self.assertRaises(DocMetaError) as ctx:
            parse_header("no heading here")
        self.assertEqual(ctx.exception.filename, "<string>")

    def test_each_missing_required_key(self):
        for key in docmeta.REQUIRED_KEYS:
            block = _base_block()
            del block[key]
            exc = self.assert_parse_error(_doc(block))
            self.assertIn(key, exc.reason)

    def test_each_empty_required_value_none_or_empty_string(self):
        for key in docmeta.REQUIRED_KEYS:
            for value in ("", "''"):
                block = _base_block()
                block[key] = value
                exc = self.assert_parse_error(_doc(block))
                self.assertIn(key, exc.reason)

    def test_empty_block_reports_all_missing(self):
        exc = self.assert_parse_error("# T\n")
        for key in docmeta.REQUIRED_KEYS:
            self.assertIn(key, exc.reason)

    def test_comment_only_block_reports_all_missing(self):
        exc = self.assert_parse_error("# T\n<!-- @id: D-ABC123 -->\n")
        for key in docmeta.REQUIRED_KEYS:
            self.assertIn(key, exc.reason)

    def test_unclosed_comment_fails_closed_as_unparsable_yaml(self):
        # An unclosed comment between keys stays in the block and fails
        # closed as unparsable YAML.
        exc = self.assert_parse_error(
            "# T\nid: t\n<!-- unclosed\nVersion: 1\nStatus: draft\n"
            "Abstraction: reference\nchangelog-path: CHANGELOGS/t.changes.md\n")
        self.assertIn("unparsable", exc.reason.lower())

    def test_unparsable_yaml(self):
        exc = self.assert_parse_error("# T\nid: t\nVersion: [unclosed\n")
        self.assertIn("unparsable", exc.reason.lower())

    def test_non_mapping_blocks(self):
        for text in ("# T\n- just\n- a\n- list\n",
                     "# T\nsome body text, no block",
                     "# T\nnull\n"):
            exc = self.assert_parse_error(text)
            self.assertIn("mapping", exc.reason.lower())

    def test_non_string_metadata_key(self):
        exc = self.assert_parse_error("# T\n? [1]\n: v\n")
        self.assertIn("key", exc.reason.lower())

    def test_parked_bom_yields_no_h1_error(self):
        # Parked observation preserved as-is: a BOM before the H1 defeats
        # H1 detection (do NOT fix in this cycle).
        block = "id: t\nVersion: 1\nStatus: draft\nAbstraction: reference\n" \
                "changelog-path: CHANGELOGS/t.changes.md\n"
        exc = self.assert_parse_error("\ufeff# T\n" + block)
        self.assertIn("H1", exc.reason)


class ParseHeaderParkedBehaviour(unittest.TestCase):
    def test_parked_duplicate_yaml_keys_last_wins(self):
        text = _doc(_base_block()) + "id: second\n"
        # Duplicate key: YAML last-wins is the preserved (parked) behaviour.
        self.assertEqual(parse_header(text).fields["id"], "second")


class _ValidateHelper(unittest.TestCase):
    def _root(self, files=()):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        for rel in files:
            full = os.path.join(d, *rel.split("/"))
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write("<!-- CHANGES: test. -->\n")
        return d

    def _header(self, **over):
        fields = dict(BASE_FIELDS)
        fields.update(over)
        return HeaderData(h1_title="T", fields=fields)


class ValidateRules(_ValidateHelper):
    def test_clean_header_no_findings(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        self.assertEqual(validate(self._header(), "docs/en/t/index.md", root),
                         [])

    def test_all_nine_rules_with_exact_severities(self):
        root = self._root()
        h = self._header(**{
            "Version": "1.2.3.4",
            "changelog-path": "notes/t.md",
            "references": ["x"],
            "Last Modified": "2026-11-12",
            "Custom": "x",
            "type": "blog",
            "spec_refs": "not-a-list",
        })
        findings = validate(h, "docs/en/t/extra.md", root)
        severities = {}
        for f in findings:
            severities.setdefault(f["rule"], set()).add(f["severity"])
        self.assertEqual(set(severities), {
            "version-format", "changelog-path-location",
            "changelog-path-missing", "references-non-index",
            "last-modified-deprecated", "unknown-key", "type-invalid",
            "spec-refs-shape"})
        expected = {"version-format": "high",
                    "changelog-path-location": "medium",
                    "changelog-path-missing": "high",
                    "references-non-index": "high",
                    "last-modified-deprecated": "warning",
                    "unknown-key": "low",
                    "type-invalid": "high",
                    "spec-refs-shape": "high"}
        for rule, sev in expected.items():
            self.assertEqual(severities[rule], {sev}, rule)

    def test_required_field_defensive_checks(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        h = HeaderData(h1_title="T", fields={})
        findings = validate(h, "docs/en/t/index.md", root)
        self.assertEqual(len(findings), len(docmeta.REQUIRED_KEYS))
        for f in findings:
            self.assertEqual(f["rule"], "required-field")
            self.assertEqual(f["severity"], "high")

    def test_version_format_valid_and_invalid(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        for v in ("1", "0.5", "0.5.5", "0.19.0-draft", "2.0-draft"):
            self.assertEqual(
                validate(self._header(Version=v), "docs/en/t/index.md", root),
                [], f"version {v} should be valid")
        findings = validate(self._header(Version="1.2.3.4"),
                            "docs/en/t/index.md", root)
        self.assertEqual([f["rule"] for f in findings], ["version-format"])
        self.assertEqual(findings[0]["severity"], "high")

    def test_version_none_defensive_and_int_coerced_via_str(self):
        # Parked: Version is checked via str(); None triggers the defensive
        # required-field check (parse_header would reject it, but validate
        # is a defensive layer).
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(Version=None),
                            "docs/en/t/index.md", root)
        self.assertEqual([f["rule"] for f in findings], ["required-field"])
        self.assertEqual(findings[0]["severity"], "high")
        # int Version coerced via str() and checked
        self.assertEqual(
            validate(self._header(Version=2), "docs/en/t/index.md", root), [])

    def test_changelog_path_missing_high(self):
        root = self._root()  # changelog intentionally absent
        findings = validate(self._header(), "docs/en/t/index.md", root)
        self.assertEqual([f["rule"] for f in findings],
                         ["changelog-path-missing"])
        self.assertEqual(findings[0]["severity"], "high")
        self.assertEqual(findings[0]["file"], "docs/en/t/index.md")

    def test_changelog_path_outside_changelogs_medium(self):
        root = self._root(["notes/t.md"])
        findings = validate(self._header(**{"changelog-path": "notes/t.md"}),
                            "docs/en/t/index.md", root)
        rules = {f["rule"]: f["severity"] for f in findings}
        self.assertEqual(rules["changelog-path-location"], "medium")

    def test_changelog_path_backslashes_normalized(self):
        root = self._root(["CHANGELOGS/sub/t.md"])
        findings = validate(
            self._header(**{"changelog-path": "CHANGELOGS\\sub\\t.md"}),
            "docs/en/t/index.md", root)
        self.assertEqual([f["rule"] for f in findings], [])
        root2 = self._root()
        findings = validate(
            self._header(**{"changelog-path": "CHANGELOGS\\t.md"}),
            "docs/en/t/index.md", root2)
        self.assertEqual(sorted(f["rule"] for f in findings),
                         ["changelog-path-missing"])

    def test_parked_non_string_changelog_path_skipped(self):
        # Parked: a non-string changelog-path silently skips both checks.
        root = self._root()
        findings = validate(self._header(**{"changelog-path": 123}),
                            "docs/en/t/index.md", root)
        self.assertEqual(findings, [])

    def test_references_non_index_high(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(references=["x"]),
                            "docs/en/t/extra.md", root)
        rules = {f["rule"]: f["severity"] for f in findings}
        self.assertEqual(rules["references-non-index"], "high")

    def test_references_allowed_on_canonical_index(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        h = self._header(references=["x"])
        for tree in ("en", "spec", "guide"):
            rel = f"docs/{tree}/t/index.md"
            self.assertEqual(validate(h, rel, root), [], rel)
        # backslash form of the canonical index is normalized too
        self.assertEqual(validate(h, "docs\\en\\t\\index.md", root), [])

    def test_references_allowed_with_flag(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        h = self._header(references=["x"], allow_non_index_paths=True)
        self.assertEqual(validate(h, "docs/en/t/extra.md", root), [])

    def test_references_flag_must_be_true_not_truthy(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        h = self._header(references=["x"], allow_non_index_paths="true")
        self.assertIn("references-non-index", {f["rule"] for f in
                                               validate(h, "docs/en/t/x.md",
                                                        root)})

    def test_references_canonical_index_requires_string_id(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        h = self._header(references=["x"], id=5)
        findings = validate(h, "docs/en/5/index.md", root)
        self.assertIn("references-non-index", {f["rule"] for f in findings})

    def test_last_modified_deprecated_without_unknown_key(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(**{"Last Modified": "2026-11-12"}),
                            "docs/en/t/index.md", root)
        lm = [f for f in findings
              if f["rule"] == "last-modified-deprecated"]
        self.assertEqual(len(lm), 1)
        self.assertEqual(lm[0]["severity"], "warning")
        self.assertNotIn("unknown-key", {f["rule"] for f in findings})

    def test_unknown_key_low(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(Custom="x"),
                            "docs/en/t/index.md", root)
        rules = {f["rule"]: f["severity"] for f in findings}
        self.assertEqual(rules["unknown-key"], "low")

    def test_legacy_key_unknown_in_live_docs(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(has_translation="x"),
                            "docs/spec/t/index.md", root)
        self.assertIn("unknown-key", {f["rule"] for f in findings})

    def test_legacy_key_tolerated_in_archive(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        for rel in ("docs/spec/archive/t/index.md",
                    "docs/archive/ru-legacy/t/index-RU.md"):
            findings = validate(self._header(has_translation="x"), rel, root)
            self.assertNotIn("unknown-key", {f["rule"] for f in findings}, rel)

    def test_archive_backslash_path_still_recognized(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(has_translation="x"),
                            "docs\\spec\\archive\\t\\index.md", root)
        self.assertNotIn("unknown-key", {f["rule"] for f in findings})

    def test_other_unknown_keys_still_report_in_archive(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(Garbage="x"),
                            "docs/spec/archive/t/index.md", root)
        self.assertIn("unknown-key", {f["rule"] for f in findings})

    def test_type_invalid_and_valid(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        for good in ("spec", "guide"):
            self.assertEqual(
                validate(self._header(type=good), "docs/en/t/index.md", root),
                [], good)
        findings = validate(self._header(type="blog"),
                            "docs/en/t/index.md", root)
        self.assertEqual([f["rule"] for f in findings], ["type-invalid"])
        self.assertEqual(findings[0]["severity"], "high")

    def test_parked_non_string_type_skipped(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(type=42), "docs/en/t/index.md", root)
        self.assertNotIn("type-invalid", {f["rule"] for f in findings})

    def test_spec_refs_none_and_empty_skipped(self):
        # Parked: None/empty spec_refs skip the shape check.
        root = self._root(["CHANGELOGS/t.changes.md"])
        for value in (None, []):
            findings = validate(self._header(spec_refs=value),
                                "docs/en/t/index.md", root)
            self.assertNotIn("spec-refs-shape", {f["rule"] for f in findings})

    def test_spec_refs_shape_findings(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        cases = [
            ("not-a-list", 1),
            (["x"], 1),
            (["x", "y"], 2),
            ([{"id": "a"}], 1),
            ([{"version": "1.0"}], 1),
            ([{"id": 1, "version": "2"}], 1),
            ([{"id": "a", "version": 2}], 1),
            ([{"id": "a", "version": "1.0"}], 0),
            ([{"id": "a", "version": "1"}, "bad", {"id": "b"}], 2),
        ]
        for value, count in cases:
            findings = validate(self._header(spec_refs=value),
                                "docs/en/t/index.md", root)
            shape = [f for f in findings if f["rule"] == "spec-refs-shape"]
            self.assertEqual(len(shape), count, f"spec_refs={value!r}")
            for f in shape:
                self.assertEqual(f["severity"], "high")

    def test_file_argument_echoed_verbatim(self):
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(Custom="x"), "weird\\path.md", root)
        self.assertTrue(findings)
        for f in findings:
            self.assertEqual(f["file"], "weird\\path.md")


class ValidateContractShape(_ValidateHelper):
    def _dirty_header(self):
        return self._header(Version="bad", references=["x"],
                            **{"Last Modified": "2026-01-01",
                               "Custom": 1, "type": "blog",
                               "spec_refs": "x"})

    def test_finding_dicts_have_exact_keys_and_severities(self):
        root = self._root()
        findings = validate(self._dirty_header(), "docs/en/t/extra.md", root)
        self.assertTrue(findings)
        for f in findings:
            self.assertEqual(set(f), {"rule", "severity", "file",
                                      "description"})
            self.assertIn(f["severity"],
                          ("high", "medium", "low", "warning"))
            self.assertIsInstance(f["description"], str)

    def test_never_raises_on_content_problems(self):
        root = self._root()
        h = HeaderData(h1_title="T", fields={"id": ["not", "a", "string"],
                                             "Version": {"weird": 1},
                                             "spec_refs": [{"id": None}]})
        result = validate(h, "docs/en/t/index.md", root)
        self.assertIsInstance(result, list)

    def test_does_not_mutate_header(self):
        root = self._root()
        h = self._dirty_header()
        before = copy.deepcopy(h)
        validate(h, "docs/en/t/extra.md", root)
        self.assertEqual(h, before)

    def test_findings_deterministic_and_fresh(self):
        root = self._root()
        h = self._dirty_header()
        first = validate(h, "docs/en/t/extra.md", root)
        second = validate(h, "docs/en/t/extra.md", root)
        self.assertEqual(first, second)
        self.assertIsNot(first, second)


if __name__ == "__main__":
    unittest.main()