"""Contract tests for the ``docmeta`` module (facade ``tools/docmeta.py``).

Written from the module contract (``## docmeta`` in the decomposition
contracts, delivered as quoted data in the cycle prompt). unittest only;
deterministic; temp dirs only; no network; no real clock; stdlib only in
this file (the tests never import ``yaml``). Import layout: ``tools/`` on
``sys.path``, top-level ``import docmeta``.

The file must collect and RUN on PRE-CHANGE code: the red baseline is the
source-level assertion that the facade and ``tools/docmeta_lib/`` contain
no ``yaml``/PyYAML import (true only after the stdlib-parser rewrite),
plus the contract tests for unsupported syntax that PyYAML does not fail
closed on (e.g. explicit ``?`` keys).

Coverage: exported symbols and ``__all__`` (9 legacy names + ``VERSION_RE``),
exact constant values, ``DocMetaError`` attributes/``str()``, ``HeaderData``
defaults and fresh containers, ``is_archived``, ``parse_header`` H1/comment/
block rules, every declared error path, the stdlib YAML-subset parser
contract (accepted constructs, scalar resolution, unsupported syntax,
non-mapping root, non-string key), all nine ``validate`` rules with exact
rule/severity, finding-dict shape, non-mutation, determinism, parked
(preserved-as-is) observations, and repository rules (no CLI ``main``,
dependency direction, no ``yaml`` import in owned sources).
"""
import ast
import copy
import dataclasses
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_TOOLS = os.path.join(_REPO, "tools")
sys.path.insert(0, _TOOLS)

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


def _doc_extra(*extra_lines):
    """``# T`` + the base required block + raw extra block lines."""
    return _doc(_base_block()) + "".join(l + "\n" for l in extra_lines)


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

    def test_version_re_pattern_and_no_alias(self):
        self.assertEqual(docmeta.VERSION_RE.pattern,
                         r"^\d+(\.\d+){0,2}(-draft)?$")
        self.assertTrue(callable(docmeta.VERSION_RE.match))
        self.assertFalse(hasattr(docmeta, "_VERSION_RE"))
        self.assertNotIn("_VERSION_RE", docmeta.__all__)

    def test_docmeta_sources_use_public_version_re_no_alias(self):
        # Contract-change C10: the transitional ``_VERSION_RE`` alias is
        # removed; facade and lib sources reference only the public name.
        paths = [os.path.join(_TOOLS, "docmeta.py"),
                 os.path.join(_TOOLS, "docmeta_lib", "model.py"),
                 os.path.join(_TOOLS, "docmeta_lib", "validator.py")]
        for path in paths:
            with open(path, encoding="utf-8") as fh:
                source = fh.read()
            self.assertNotIn("_VERSION_RE", source, path)
            self.assertIn("VERSION_RE", source, path)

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

    def test_docmeta_import_loads_header_geometry_facade(self):
        # Contract-change C9: the docmeta import loads the shared
        # header_geometry facade (single source of header geometry).
        code = ("import sys; sys.path.insert(0, %r); import docmeta; "
                "mod = sys.modules.get('header_geometry'); "
                "print(mod.__all__ if mod else 'ABSENT')" % _TOOLS)
        proc = subprocess.run([sys.executable, "-c", code],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(),
                         "['is_complete_comment', 'locate_header']")

    def test_facade_has_no_cli_main(self):
        self.assertFalse(hasattr(docmeta, "main"))

    def test_dependency_direction_no_consumer_or_manifest_imports(self):
        code = ("import sys; sys.path.insert(0, %r); import docmeta; "
                "bad = {'manifest', 'gen_manifest', 'check_all', "
                "'bump_version', 'classify_bump'}; "
                "print('LEAK' if bad.intersection(sys.modules) else 'OK')"
                % _TOOLS)
        proc = subprocess.run([sys.executable, "-c", code],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "OK")

    def test_no_yaml_import_in_owned_sources(self):
        # Contract: built-in stdlib YAML-subset parser; no yaml/PyYAML import
        # anywhere in the facade or under tools/docmeta_lib/. This is the
        # red-baseline assertion against pre-change code.
        paths = [os.path.join(_TOOLS, "docmeta.py")]
        lib = os.path.join(_TOOLS, "docmeta_lib")
        for name in sorted(os.listdir(lib)):
            if name.endswith(".py"):
                paths.append(os.path.join(lib, name))
        self.assertGreaterEqual(len(paths), 2)
        for path in paths:
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read(), filename=path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    modules = [node.module or ""]
                else:
                    continue
                for mod in modules:
                    self.assertNotEqual(
                        mod.split(".")[0], "yaml",
                        f"{path} must not import yaml (stdlib parser only)")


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
        h1.fields["k"] = "v"
        self.assertEqual(h2.fields, {})
        self.assertIsNot(h1.fields, h2.fields)
        self.assertFalse(hasattr(h1, "warnings"))

    def test_headerdata_requires_h1_title(self):
        with self.assertRaises(TypeError):
            HeaderData()

    def test_is_archived_plain_prefix_check(self):
        for prefix in docmeta.ARCHIVE_PREFIXES:
            self.assertTrue(docmeta.is_archived(prefix + "x/index.md"), prefix)
        for rel in ("docs/spec/x/index.md", "docs/archive-notes/x.md",
                    "docs/en/x.md", ""):
            self.assertFalse(docmeta.is_archived(rel), rel)


class HeaderDataC4Contract(unittest.TestCase):
    """Contract-change C4: ``HeaderData`` has exactly ``h1_title`` + ``fields``;
    the dead ``warnings`` field/keyword no longer exists."""

    def test_dataclass_fields_are_exactly_h1_title_and_fields(self):
        names = [f.name for f in dataclasses.fields(HeaderData)]
        self.assertEqual(names, ["h1_title", "fields"])

    def test_warnings_keyword_alone_raises_type_error(self):
        with self.assertRaises(TypeError):
            HeaderData(h1_title="T", warnings=[])

    def test_warnings_keyword_with_fields_raises_type_error(self):
        with self.assertRaises(TypeError):
            HeaderData(h1_title="T", fields={}, warnings=[])

    def test_parse_header_result_has_no_warnings_attribute(self):
        h = parse_header(GOOD, "docs/en/my-doc/index.md")
        self.assertEqual(h.h1_title, "My Document")
        self.assertIsInstance(h.fields, dict)
        self.assertFalse(hasattr(h, "warnings"))

    def test_supplied_fields_mapping_preserved(self):
        h = HeaderData(h1_title="T", fields={"x": "y"})
        self.assertEqual(h.fields, {"x": "y"})
        self.assertEqual(h.h1_title, "T")


class ParseHeaderSuccess(_ParseHelper):
    def test_full_fields(self):
        h = parse_header(GOOD, "docs/en/my-doc/index.md")
        self.assertEqual(h.h1_title, "My Document")
        self.assertEqual(h.fields["id"], "my-doc")
        self.assertEqual(h.fields["title"], "My Document Title")
        self.assertEqual(h.fields["Version"], "0.5.5")
        self.assertEqual(h.fields["references"], ["alpha", "beta"])
        self.assertFalse(hasattr(h, "warnings"))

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
        # Contract-change C3: unquoted 1 is a numeric YAML scalar and is
        # normalized to the string "1" in fields["Version"]. The comment
        # line is excluded so the block stays a valid mapping.
        self.assertEqual(h.fields["Version"], "1")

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

    def test_pure_deterministic(self):
        a = parse_header(GOOD)
        b = parse_header(GOOD)
        self.assertEqual(a, b)


class ParserAcceptedConstructs(_ParseHelper):
    """The supported stdlib YAML-subset constructs (contract, parsing rules)."""

    def test_top_level_block_mapping_and_nested_block_mapping(self):
        h = parse_header(_doc_extra("nested:", "  a: 1", "  b: two"))
        self.assertEqual(h.fields["nested"], {"a": 1, "b": "two"})
        self.assertEqual(h.fields["id"], "t")

    def test_block_sequence_of_scalars(self):
        h = parse_header(_doc_extra("items:", "  - alpha", "  - beta"))
        self.assertEqual(h.fields["items"], ["alpha", "beta"])

    def test_block_sequence_of_flow_mappings(self):
        h = parse_header(_doc_extra('spec_refs:',
                                    '  - {id: "x", version: "1.0.0"}'))
        self.assertEqual(h.fields["spec_refs"],
                         [{"id": "x", "version": "1.0.0"}])

    def test_block_sequence_mapping_items_with_continuation_keys(self):
        h = parse_header(_doc_extra("spec_refs:", '  - id: x',
                                    '    version: "1.0.0"'))
        self.assertEqual(h.fields["spec_refs"],
                         [{"id": "x", "version": "1.0.0"}])

    def test_flow_sequence_and_flow_mapping(self):
        h = parse_header(_doc_extra("lst: [a, b, c]",
                                    "map: {a: 1, b: two}"))
        self.assertEqual(h.fields["lst"], ["a", "b", "c"])
        self.assertEqual(h.fields["map"], {"a": 1, "b": "two"})

    def test_single_and_double_quoted_scalars_with_escapes(self):
        h = parse_header(_doc_extra('dq: "hello world"',
                                    "sq: 'plain single'",
                                    'dq2: "tab\\there"',
                                    "sq2: 'it''s doubled'",
                                    'dq3: "say \\"hi\\" now"'))
        self.assertEqual(h.fields["dq"], "hello world")
        self.assertEqual(h.fields["sq"], "plain single")
        self.assertEqual(h.fields["dq2"], "tab\there")
        self.assertEqual(h.fields["sq2"], "it's doubled")
        self.assertEqual(h.fields["dq3"], 'say "hi" now')

    def test_hash_comments_outside_quotes(self):
        h = parse_header(_doc_extra("# whole-line comment inside block",
                                    "note: value # trailing comment"))
        self.assertEqual(h.fields["note"], "value")

    def test_hash_inside_quotes_preserved(self):
        h = parse_header(_doc_extra('dq: "a # b"', "sq: 'x # y'",
                                    "plain: v"))
        self.assertEqual(h.fields["dq"], "a # b")
        self.assertEqual(h.fields["sq"], "x # y")
        self.assertEqual(h.fields["plain"], "v")


class ScalarResolution(_ParseHelper):
    """Scalar resolution for preserved frontmatter behaviour (contract)."""

    def test_null_forms_resolve_to_none(self):
        h = parse_header(_doc_extra("a:", "b: null", "c: ~", "d: NULL"))
        for key in ("a", "b", "c", "d"):
            self.assertIsNone(h.fields[key], key)

    def test_yaml11_booleans_case_insensitive(self):
        pairs = [("true", True), ("True", True), ("TRUE", True),
                 ("yes", True), ("Yes", True), ("YES", True),
                 ("on", True), ("On", True), ("ON", True),
                 ("false", False), ("False", False), ("FALSE", False),
                 ("no", False), ("No", False), ("NO", False),
                 ("off", False), ("Off", False), ("OFF", False)]
        lines, expect = [], {}
        for idx, (word, val) in enumerate(pairs):
            key = f"b{idx}"
            lines.append(f"{key}: {word}")
            expect[key] = val
        h = parse_header(_doc_extra(*lines))
        for key, val in expect.items():
            self.assertIs(h.fields[key], val, key)

    def test_decimal_ints_and_floats(self):
        h = parse_header(_doc_extra("n: 42", "neg: -7", "f: 3.14",
                                    "negf: -0.5"))
        self.assertEqual(h.fields["n"], 42)
        self.assertIsInstance(h.fields["n"], int)
        self.assertEqual(h.fields["neg"], -7)
        self.assertEqual(h.fields["f"], 3.14)
        self.assertIsInstance(h.fields["f"], float)
        self.assertEqual(h.fields["negf"], -0.5)

    def test_iso_date_and_timestamp_normalized_to_iso_date_string(self):
        h = parse_header(_doc_extra("d: 2026-01-02",
                                    "t: 2026-01-02 10:30:00",
                                    "ts: 2026-01-02T10:30:00"))
        for key in ("d", "t", "ts"):
            self.assertEqual(h.fields[key], "2026-01-02", key)

    def test_other_scalars_stay_strings(self):
        h = parse_header(_doc_extra("s: hello world", "dot: 1.2.3",
                                    "v: 1.0-rc"))
        self.assertEqual(h.fields["s"], "hello world")
        self.assertEqual(h.fields["dot"], "1.2.3")
        self.assertEqual(h.fields["v"], "1.0-rc")


class ParserUnsupportedSyntax(_ParseHelper):
    """Unsupported YAML syntax fails closed: DocMetaError, 'unparsable'."""

    def _assert_unparsable(self, extra_lines):
        exc = self.assert_parse_error(_doc_extra(*extra_lines))
        self.assertIn("unparsable", exc.reason.lower())

    def test_anchors_and_aliases(self):
        self._assert_unparsable(["a: &anchor value", "b: *anchor"])

    def test_tags(self):
        self._assert_unparsable(["a: !!str text"])

    def test_block_scalars(self):
        self._assert_unparsable(["b: |", "  first line", "  second line"])
        self._assert_unparsable(["c: >", "  folded text"])

    def test_multi_document_markers(self):
        self._assert_unparsable(["---"])
        self._assert_unparsable(["..."])

    def test_directives(self):
        self._assert_unparsable(["%YAML 1.2"])

    def test_explicit_key(self):
        # `? key` is unsupported syntax now (not a non-string-key case).
        self._assert_unparsable(["? explicit", ": value"])

    def test_tab_indentation(self):
        self._assert_unparsable(["\tindented: 1"])

    def test_malformed_brackets(self):
        self._assert_unparsable(["bad: [unclosed"])

    def test_unclosed_quotes(self):
        self._assert_unparsable(['q1: "unclosed'])
        self._assert_unparsable(["q2: 'unclosed"])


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
        # Contract: a top-level key resolved to int/bool/null raises the
        # non-string-key error (`? [1]` is unsupported syntax now and is
        # covered by ParserUnsupportedSyntax instead).
        for text in ("# T\n1: v\n", "# T\ntrue: v\n", "# T\nnull: v\n"):
            exc = self.assert_parse_error(text)
            self.assertIn("key", exc.reason.lower())

    def test_parked_bom_yields_no_h1_error(self):
        # Parked observation preserved as-is: a BOM before the H1 defeats
        # H1 detection (do NOT fix in this cycle).
        block = "id: t\nVersion: 1\nStatus: draft\nAbstraction: reference\n" \
                "changelog-path: CHANGELOGS/t.changes.md\n"
        exc = self.assert_parse_error("\ufeff# T\n" + block)
        self.assertIn("H1", exc.reason)


class ParseHeaderParkedBehaviour(unittest.TestCase):
    def test_duplicate_top_level_key_rejected_c6(self):
        # Contract-change C6: a duplicate top-level key raises DocMetaError
        # (unparsable YAML metadata block); last-wins is no longer behaviour.
        text = _doc(_base_block()) + "id: second\n"
        with self.assertRaises(DocMetaError) as ctx:
            parse_header(text)
        self.assertEqual(ctx.exception.filename, "<string>")
        self.assertIsInstance(ctx.exception.reason, str)
        self.assertTrue(ctx.exception.reason)

    def test_deep_flow_input_raises_docmeta_error(self):
        # Contract-change C1: deeply nested flow input (~2000 '[') is caught
        # and reported as DocMetaError (unparsable YAML), not propagated as
        # RecursionError. DocMetaError is not a RecursionError subclass, so
        # this pins the no-escape contract too.
        text = "# T\n" + "deep: " + "[" * 2000 + "\n"
        with self.assertRaises(DocMetaError) as ctx:
            parse_header(text)
        self.assertEqual(ctx.exception.filename, "<string>")
        self.assertIsInstance(ctx.exception.reason, str)
        self.assertTrue(ctx.exception.reason)

    def test_deep_flow_input_error_keeps_explicit_filename(self):
        text = "# T\n" + "deep: " + "[" * 2000 + "\n"
        with self.assertRaises(DocMetaError) as ctx:
            parse_header(text, filename="docs/x.md")
        self.assertEqual(ctx.exception.filename, "docs/x.md")
        self.assertTrue(ctx.exception.reason)


class MetadataLimitsC8C(_ParseHelper):
    """Contract-change C8-C: metadata-block limits — a block line longer than
    10000 characters and container nesting deeper than 50 (top-level mapping
    = 1, nested mapping/sequence +1, scalars +0) each raise DocMetaError;
    H1 and body lines are not subject to the line limit."""

    def test_line_length_boundary(self):
        line = "note: " + "a" * 9994  # exactly 10000 chars
        self.assertEqual(len(line), 10000)
        h = parse_header(_doc_extra(line))
        self.assertEqual(h.fields["id"], "t")
        self.assertTrue(all(k in h.fields for k in docmeta.REQUIRED_KEYS))
        self.assert_parse_error(_doc_extra("note: " + "a" * 9995))

    def test_h1_and_body_exempt_line_limit(self):
        h = parse_header("# " + "L" * 10001 + "\n" + _doc(_base_block()))
        self.assertEqual(h.h1_title, "L" * 10001)
        text = (_doc(_base_block()) + "\nbody text\n"
                + "b" * 10001 + "\nmore body\n")
        self.assertEqual(parse_header(text).fields["id"], "t")

    def test_long_comment_in_block_region_excluded(self):
        text = "# T\n<!-- " + "x" * 10000 + " -->\n" + _doc(_base_block())
        self.assertEqual(parse_header(text).fields["id"], "t")

    def test_flow_depth_boundary(self):
        def flow_doc(n):
            return _doc_extra("deep: " + "[" * n + "]" * n)
        h = parse_header(flow_doc(49))
        self.assertEqual(h.fields["id"], "t")
        self.assert_parse_error(flow_doc(50))

    def test_block_depth_boundary(self):
        def nested_lines(depth):
            lines = ["n0:"]
            lines += [" " * (2 * i) + "n%d:" % i
                      for i in range(1, depth - 1)]
            lines.append(" " * (2 * (depth - 1)) + "n%d: x" % (depth - 1))
            return lines
        self.assertEqual(
            parse_header(_doc_extra(*nested_lines(50))).fields["id"], "t")
        self.assert_parse_error(_doc_extra(*nested_lines(51)))


class DuplicateYamlKeysC6(_ParseHelper):
    """Contract-change C6: a repeated resolved key in ANY mapping (top-level
    frontmatter, nested block mapping, flow mapping, list-item mapping) fails
    closed with DocMetaError. Keys in different mappings are not duplicates."""

    def test_duplicate_top_level_required_key(self):
        text = _doc(_base_block()) + "id: second\n"
        self.assert_parse_error(text)
        self.assert_parse_error(text, filename="docs/x.md")

    def test_duplicate_top_level_unknown_key(self):
        text = _doc_extra("foo: 1", "foo: 2")
        self.assert_parse_error(text)
        self.assert_parse_error(text, filename="docs/x.md")

    def test_duplicate_key_in_nested_block_mapping(self):
        self.assert_parse_error(_doc_extra("nested:", "  a: 1", "  a: 2"))
        h = parse_header(_doc_extra("nested:", "  a: 1", "  b: 2"))
        self.assertEqual(h.fields["nested"], {"a": 1, "b": 2})

    def test_duplicate_key_in_flow_mapping(self):
        self.assert_parse_error(_doc_extra("nested: {a: 1, a: 2}"))
        h = parse_header(_doc_extra("nested: {a: 1, b: 2}"))
        self.assertEqual(h.fields["nested"], {"a": 1, "b": 2})

    def test_duplicate_key_in_list_item_mapping(self):
        self.assert_parse_error(
            _doc_extra("items:", "  - k: 1", "    k: 2"))
        h = parse_header(_doc_extra("items:", "  - k: 1", "  - k: 2"))
        self.assertEqual(h.fields["items"], [{"k": 1}, {"k": 2}])

    def test_duplicate_key_in_flow_mapping_nested_in_list(self):
        self.assert_parse_error(_doc_extra("items: [{a: 1, a: 2}]"))
        h = parse_header(_doc_extra("items: [{a: 1}, {a: 2}]"))
        self.assertEqual(h.fields["items"], [{"a": 1}, {"a": 2}])

    def test_same_key_in_sibling_nested_mappings_is_not_duplicate(self):
        h = parse_header(_doc_extra("a:", "  x: 1", "b:", "  x: 2"))
        self.assertEqual(h.fields["a"], {"x": 1})
        self.assertEqual(h.fields["b"], {"x": 2})

    def test_duplicate_in_nested_block_under_list_item(self):
        self.assert_parse_error(
            _doc_extra("items:", "  - k: 1", "    nested:", "      x: 1",
                       "      x: 2"))

    def test_duplicate_error_preserves_explicit_filename(self):
        self.assert_parse_error(_doc_extra("foo: 1", "foo: 2"),
                                filename="docs/x.md")


class ParseHeaderStrictTypes(_ParseHelper):
    """Contract-change C3: strict schema types; no ``str()`` coercion.

    Required string fields must be strings; numeric Version scalars are
    normalized to their decimal string form; other types raise DocMetaError.
    """

    def test_required_string_fields_must_be_strings(self):
        for key in ("id", "Status", "Abstraction", "changelog-path"):
            for value in ("[a, b]", "{a: 1}", "true", "5"):
                block = dict(_base_block())
                block[key] = value
                exc = self.assert_parse_error(_doc(block), filename=f"{key}.md")
                self.assertIn(key, exc.reason)

    def test_version_numeric_scalars_normalized_to_strings(self):
        for raw, expected in (("1", "1"), ("0.1", "0.1"), ("1.0", "1.0")):
            block = dict(_base_block())
            block["Version"] = raw
            h = parse_header(_doc(block), "v.md")
            self.assertEqual(h.fields["Version"], expected, raw)
            self.assertIsInstance(h.fields["Version"], str)

    def test_version_container_or_bool_raises(self):
        for raw in ("[1, 2]", "{a: 1}", "true", "false"):
            block = dict(_base_block())
            block["Version"] = raw
            exc = self.assert_parse_error(_doc(block), filename="version.md")
            self.assertIn("Version", exc.reason)

    def test_title_non_string_raises(self):
        for raw in ("123", "[a]", "{a: 1}", "true"):
            exc = self.assert_parse_error(
                _doc_extra(f"title: {raw}"), filename="title.md")
            self.assertIn("title", exc.reason)

    def test_title_empty_absent_or_none_still_parses(self):
        h = parse_header(_doc(_base_block()))
        self.assertNotIn("title", h.fields)
        block = dict(_base_block())
        block["title"] = '""'
        h = parse_header(_doc(block))
        self.assertEqual(h.fields["title"], "")
        block["title"] = "null"
        h = parse_header(_doc(block))
        self.assertIsNone(h.fields["title"])

    def test_unknown_keys_keep_arbitrary_types_and_required_stay_str(self):
        h = parse_header(_doc(dict(_base_block(), Other=123, Custom=["a"])))
        self.assertEqual(h.fields["Other"], 123)
        self.assertEqual(h.fields["Custom"], ["a"])
        for key in docmeta.REQUIRED_KEYS:
            self.assertIsInstance(h.fields[key], str, key)
        if "title" in h.fields:
            self.assertIsInstance(h.fields["title"], str)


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

    def test_version_none_defensive_and_strict_non_string_version(self):
        # Contract-change C3: Version is checked strictly without str().
        # None still triggers the defensive required-field check (parse_header
        # would reject it, but validate is a defensive layer); a non-string
        # Version is a version-format finding (no str() coercion).
        root = self._root(["CHANGELOGS/t.changes.md"])
        findings = validate(self._header(Version=None),
                            "docs/en/t/index.md", root)
        self.assertEqual([f["rule"] for f in findings], ["required-field"])
        self.assertEqual(findings[0]["severity"], "high")
        for value in (2, [1], {"a": 1}):
            findings = validate(self._header(Version=value),
                                "docs/en/t/index.md", root)
            self.assertEqual([f["rule"] for f in findings],
                             ["version-format"], f"Version={value!r}")
            self.assertEqual(findings[0]["severity"], "high")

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

    def test_non_string_type_yields_type_invalid(self):
        # Contract-change C3: a non-string type is reported as type-invalid
        # (no silent skip); None stays skipped (no finding).
        root = self._root(["CHANGELOGS/t.changes.md"])
        for value in (42, [1], True):
            findings = validate(self._header(type=value),
                                "docs/en/t/index.md", root)
            self.assertEqual([f["rule"] for f in findings],
                             ["type-invalid"], f"type={value!r}")
            self.assertEqual(findings[0]["severity"], "high")
        findings = validate(self._header(type=None),
                            "docs/en/t/index.md", root)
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