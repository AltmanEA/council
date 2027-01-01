"""Contract tests for the ``tests-helpers`` module (facade
``tools/tests_helpers.py`` + private package ``tools/tests_helpers_lib/``).

Written from the module contract (``## tests-helpers`` in decomposition
contracts, delivered as quoted data in the cycle prompt) and target task
T3. Unittest only; deterministic; no network; import layout: ``tools/``
on ``sys.path``, top-level ``import tests_helpers`` (as consumers do).

Coverage: ``__all__`` and every public symbol, ``SEVERITY_LEVELS`` /
``severity_rank``, ``ATX_RE`` matching, ``heading_texts`` fence handling,
``slugify`` step-by-step expectations, ``meta_block_span`` geometry incl.
the unified complete-comment rule (contract-change C9), the
``content_line_count`` formula on every declared case, error model
(caller errors propagate, nothing is silently swallowed), stdlib-only and
banned-token source audit (plain string search; dynamic loading is never
used), module layout invariant (private package exists beside the facade,
facade thin and re-exporting), and purity/no-side-effect checks.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import tests_helpers

FACADE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "tools", "tests_helpers.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE), "tests_helpers_lib")

EXPECTED_ALL = ["SEVERITY_LEVELS", "severity_rank", "ATX_RE",
                "heading_texts", "slugify", "meta_block_span",
                "content_line_count"]

#: Banned-token names built by concatenation so this file (and the owned
#: sources it audits) never carry a literal occurrence; the boundary
#: checker scans owned .py files for these patterns.
_BANNED_TOKENS = ["import" + "lib", "__" + "import" + "__", "exe" + "c"]

#: Project modules the owned code must never import (consumers and peers).
_FORBIDDEN_PROJECT_MODULES = {"docmeta", "gen_manifest", "check_all",
                              "classify_bump", "bump_version"}


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class PublicSurface(unittest.TestCase):
    def test_all_lists_exactly_the_seven_names_in_contract_order(self):
        self.assertEqual(tests_helpers.__all__, EXPECTED_ALL)

    def test_all_names_resolve_as_attributes(self):
        for name in tests_helpers.__all__:
            self.assertTrue(hasattr(tests_helpers, name), name)

    def test_docassist_regex_not_in_all_but_matchable_via_functions(self):
        # DOCASSIST_META_RE is a private implementation detail: observable
        # only through meta_block_span / content_line_count behaviour.
        self.assertNotIn("DOCASSIST_META_RE", tests_helpers.__all__)
        span = tests_helpers.meta_block_span(
            ["# T", "<!-- @id: D-1 -->", "key: v", "body"])
        # H1 at 0; the @id stamp is skipped; contiguous run "key: v"
        # starts at 2; "body" continues the run -> (2, 4).
        self.assertEqual(span, (2, 4))
        count = tests_helpers.content_line_count(
            "# T\n<!-- @id: D-1 -->\nbody\n")
        # total 3; the stamp is skipped before the run -> span (2, 3),
        # meta 1; the stamp sits OUTSIDE the span so it is subtracted as
        # stamp_meta: 3 - 1 - 0 - 1 = 1 (only "body" is content).
        self.assertEqual(count, 1)


class Severity(unittest.TestCase):
    def test_severity_levels_exact_values_and_ordering(self):
        self.assertEqual(tests_helpers.SEVERITY_LEVELS,
                         {"warning": 0, "low": 1, "medium": 2, "high": 3})
        levels = tests_helpers.SEVERITY_LEVELS
        self.assertLess(levels["warning"], levels["low"])
        self.assertLess(levels["low"], levels["medium"])
        self.assertLess(levels["medium"], levels["high"])

    def test_severity_rank_known_labels(self):
        for label, rank in (("warning", 0), ("low", 1), ("medium", 2),
                            ("high", 3)):
            self.assertEqual(tests_helpers.severity_rank(label), rank, label)

    def test_severity_rank_unknown_labels_fail_loud_as_high(self):
        for label in ("critical", "", "HIGH", "Warning", "  low", None):
            self.assertEqual(tests_helpers.severity_rank(label), 3, repr(label))


class AtxRe(unittest.TestCase):
    def test_atx_re_pattern_matches_contract(self):
        self.assertEqual(tests_helpers.ATX_RE.pattern,
                         r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")

    def test_atx_re_matches_and_groups(self):
        m = tests_helpers.ATX_RE.match("## Hello   World")
        self.assertEqual(m.group(1), "##")
        self.assertEqual(m.group(2), "Hello   World")
        for i in range(1, 7):
            m = tests_helpers.ATX_RE.match("#" * i + " T")
            self.assertIsNotNone(m, i)
            self.assertEqual(m.group(1), "#" * i)

    def test_atx_re_tab_separator_and_closing_hashes(self):
        m = tests_helpers.ATX_RE.match("###\tTabbed\t")
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), "###")
        self.assertEqual(m.group(2), "Tabbed")
        m = tests_helpers.ATX_RE.match("## Title ##")
        self.assertEqual(m.group(2), "Title")
        m = tests_helpers.ATX_RE.match("## Title ###  \t")
        self.assertEqual(m.group(2), "Title")

    def test_atx_re_rejections(self):
        for line in ("#hashtag", "####### Seven", " # Indented",
                     "\t# Tab-indented", "#NoSpace", "#", "# "):
            self.assertIsNone(tests_helpers.ATX_RE.match(line), repr(line))


class HeadingTexts(unittest.TestCase):
    def test_plain_headings_trimmed_in_order(self):
        lines = ["# One", "text", "###  Spaced   Title  ", "## Two ##",
                 "- not a heading"]
        self.assertEqual(
            tests_helpers.heading_texts(lines),
            ["One", "Spaced   Title", "Two"])

    def test_backtick_fence_skips_headings_inside(self):
        lines = ["# Real", "```", "# fake", "```", "# After"]
        self.assertEqual(tests_helpers.heading_texts(lines),
                         ["Real", "After"])

    def test_tilde_fence_skips_headings_inside(self):
        lines = ["~~~", "# fake", "~~~", "# Real"]
        self.assertEqual(tests_helpers.heading_texts(lines), ["Real"])

    def test_fence_state_toggled_on_stripped_line_independent_of_indent(self):
        lines = ["    ```", "# fake", "    ```", "# Real"]
        self.assertEqual(tests_helpers.heading_texts(lines), ["Real"])

    def test_indented_heading_lines_do_not_match_atx_re(self):
        lines = ["   # Indented", "# Real"]
        self.assertEqual(tests_helpers.heading_texts(lines), ["Real"])

    def test_accepts_any_iterable_generator(self):
        gen = ("# Gen One", "text", "## Gen Two")
        self.assertEqual(tests_helpers.heading_texts(gen),
                         ["Gen One", "Gen Two"])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(tests_helpers.heading_texts([]), [])
        self.assertEqual(tests_helpers.heading_texts(iter(())), [])


class Slugify(unittest.TestCase):
    def test_documented_steps_yield_expected_slugs(self):
        # Expected values derived from the contract steps: strip().lower(),
        # re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE), then " " -> "-".
        cases = [
            ("Hello, World!", "hello-world"),
            ("  Padded Heading  ", "padded-heading"),
            ("snake_case heading", "snake_case-heading"),
            ("Привет Мир", "привет-мир"),
            ("Ünïcode dashes", "ünïcode-dashes"),
            # em dash is not \w/\s/hyphen-minus -> removed; the two
            # surrounding spaces each become a hyphen.
            ("a — b", "a--b"),
            ("Multiple   spaces", "multiple---spaces"),
            # tab is \s: kept by the removal step, NOT a space, so it
            # survives replace(" ", "-") untouched.
            ("Tabs\tinside", "tabs\tinside"),
            ("", ""),
            ("!!!", ""),
        ]
        for heading, expected in cases:
            self.assertEqual(tests_helpers.slugify(heading), expected,
                             repr(heading))


class MetaBlockSpan(unittest.TestCase):
    def test_h1_then_contiguous_block_end_exclusive(self):
        self.assertEqual(
            tests_helpers.meta_block_span(["# T", "a", "b", "", "c"]),
            (1, 3))

    def test_no_h1_returns_zero_span(self):
        for lines in ([], ["## Two"], ["no h1 here", "text"]):
            self.assertEqual(tests_helpers.meta_block_span(lines), (0, 0),
                             repr(lines))

    def test_h1_at_eof_yields_empty_span_at_position(self):
        self.assertEqual(tests_helpers.meta_block_span(["# T"]), (1, 1))

    def test_blank_only_doc_after_h1_yields_empty_span_past_blanks(self):
        self.assertEqual(tests_helpers.meta_block_span(["# T", "", "  "]),
                         (3, 3))

    def test_blank_lines_after_h1_skipped(self):
        self.assertEqual(
            tests_helpers.meta_block_span(["# T", "", "  ", "a", "b"]),
            (3, 5))

    def test_docassist_comments_skipped_before_block(self):
        lines = ["# T", "<!-- @id: D-1 -->", "<!-- @annotation: x -->",
                 "key: v"]
        self.assertEqual(tests_helpers.meta_block_span(lines), (3, 4))

    def test_blank_and_docassist_comments_interleaved_skipped(self):
        lines = ["# T", "", "<!-- @version: 0 -->", "  ",
                 "<!-- @status: draft -->", "key: v"]
        self.assertEqual(tests_helpers.meta_block_span(lines), (5, 6))

    def test_generic_complete_comments_skipped_after_h1(self):
        # Unified docmeta comment rule (contract-change C9): any complete
        # single-line HTML comment after H1 is skipped like blanks.
        for comment in ("<!-- note -->", "<!-- @owner: x -->"):
            lines = ["# T", comment, "a"]
            self.assertEqual(tests_helpers.meta_block_span(lines), (2, 3),
                             comment)

    def test_complete_comment_inside_block_stays_in_span(self):
        # Skipped only before the contiguous run; inside the run a complete
        # single-line comment stays part of the physical span.
        lines = ["# T", "key: v", "<!-- @id: D-1 -->", ""]
        self.assertEqual(tests_helpers.meta_block_span(lines), (1, 3))

    def test_first_h1_prefix_detection_only_h1_space_counts(self):
        # "## Pre" does not start with "# " -> first H1 is at index 1.
        self.assertEqual(
            tests_helpers.meta_block_span(["## Pre", "# Real", "a"]),
            (2, 3))
        # "#Tabbed" does not start with "# " either -> no H1.
        self.assertEqual(tests_helpers.meta_block_span(["#Tabbed"]), (0, 0))

    def test_accepts_generator(self):
        gen = ("# T", "a", "b")
        self.assertEqual(tests_helpers.meta_block_span(gen), (1, 3))


class ContentLineCount(unittest.TestCase):
    def test_document_with_h1_frontmatter_blank_and_content(self):
        text = "# T\nkey: v\nstatus: a\n\nbody line\nanother line\n"
        # total 6; span (1, 3) -> meta 2; blanks outside 1; stamps 0
        # -> 6 - 2 - 1 - 0 = 3.
        self.assertEqual(tests_helpers.content_line_count(text), 3)

    def test_blank_subtracted_once_never_double_counted(self):
        text = "# T\na\n\nb\nc\n"
        # The contiguous-run geometry cannot contain blanks inside the
        # span: span is (1, 2), meta 1; the blank at index 2 is outside
        # and subtracted exactly once -> 5 - 1 - 1 - 0 = 3.
        self.assertEqual(tests_helpers.content_line_count(text), 3)

    def test_whitespace_only_lines_outside_span_subtracted(self):
        text = "# T\na\n\n   \n\t\nb\n"
        # total 6; span (1, 2); blanks outside: indices 2, 3, 4 -> 3
        # -> 6 - 1 - 3 - 0 = 2.
        self.assertEqual(tests_helpers.content_line_count(text), 2)

    def test_docassist_stamps_outside_span_subtracted(self):
        text = "# T\nbody\n\n<!-- @id: D-1 -->\nmore\n"
        # total 5; span (1, 2) (blank separates the stamp from the run);
        # blanks outside 1; stamps outside 1 -> 5 - 1 - 1 - 1 = 2.
        self.assertEqual(tests_helpers.content_line_count(text), 2)

    def test_docassist_stamp_adjacent_to_block_is_meta_not_stamp(self):
        text = "# T\nbody\n<!-- @id: D-1 -->\n"
        # The stamp line is non-blank and contiguous -> absorbed into the
        # run: span (1, 3), meta 2, stamps outside 0 -> 3 - 2 = 1.
        self.assertEqual(tests_helpers.content_line_count(text), 1)

    def test_no_h1_document_all_lines_minus_blanks_and_stamps(self):
        text = "id: t\n\n<!-- @id: D-1 -->\nVersion: 1\nbody\n"
        # total 5; span (0, 0); blanks 1; stamps 1 -> 5 - 0 - 1 - 1 = 3.
        self.assertEqual(tests_helpers.content_line_count(text), 3)

    def test_crlf_text_handled_via_splitlines(self):
        text = "# T\r\nkey: v\r\n\r\nbody\r\n"
        # splitlines() yields 4 lines either way: 4 - 1 (meta) - 1 (blank)
        # = 2.
        self.assertEqual(tests_helpers.content_line_count(text), 2)
        self.assertEqual(tests_helpers.content_line_count(text),
                         tests_helpers.content_line_count(
                             "# T\nkey: v\n\nbody\n"))

    def test_empty_string_is_zero(self):
        self.assertEqual(tests_helpers.content_line_count(""), 0)

    def test_h1_only_counts_as_one_content_line(self):
        self.assertEqual(tests_helpers.content_line_count("# T"), 1)

    def test_formula_matches_manual_computation(self):
        text = ("# T\n<!-- @id: D-1 -->\nk: v\n\nbody\n"
                "<!-- @version: 2 -->\n\nend\n")
        # 8 lines. Span: H1 at 0; skip the @id stamp; run starts at 2
        # ("k: v"), stops at the blank -> (2, 3), meta 1. Blanks outside:
        # indices 3, 6 -> 2. Stamps outside: indices 1, 5 -> 2.
        # 8 - 1 - 2 - 2 = 3.
        self.assertEqual(tests_helpers.content_line_count(text), 3)

    def test_generic_comment_geometry_split_not_reclassified_as_stamp(self):
        text = "# T\n<!-- note -->\nk: v\n\nbody\n"
        # 5 lines. The generic comment is skipped before the run ->
        # span (2, 3), meta 1; blank outside 1; NOT a narrow
        # DOCASSIST_META_RE stamp -> 5 - 1 - 1 - 0 = 3.
        self.assertEqual(tests_helpers.content_line_count(text), 3)


class ErrorModel(unittest.TestCase):
    def test_non_iterable_and_none_arguments_propagate(self):
        # Contract: exceptions from non-iterable/None arguments propagate
        # (caller error); nothing is silently swallowed.
        with self.assertRaises(TypeError):
            tests_helpers.meta_block_span(None)
        with self.assertRaises(TypeError):
            tests_helpers.meta_block_span(42)
        with self.assertRaises(TypeError):
            tests_helpers.heading_texts(None)
        with self.assertRaises(TypeError):
            tests_helpers.heading_texts(42)
        # content_line_count calls text.splitlines(): for None/int the
        # propagating kind is AttributeError (the declared contract is
        # only "propagates, caller error" — no custom type required).
        with self.assertRaises((TypeError, AttributeError)):
            tests_helpers.content_line_count(None)
        with self.assertRaises((TypeError, AttributeError)):
            tests_helpers.content_line_count(42)

    def test_ordinary_inputs_never_raise(self):
        # Contract: no declared error type for ordinary string/line input.
        self.assertEqual(tests_helpers.meta_block_span(["x"]), (0, 0))
        self.assertEqual(tests_helpers.heading_texts(["x"]), [])
        self.assertEqual(tests_helpers.content_line_count("x"), 1)
        self.assertEqual(tests_helpers.slugify(""), "")
        self.assertEqual(tests_helpers.severity_rank("nonsense"), 3)


class SourceAndLayout(unittest.TestCase):
    def _owned_sources(self):
        sources = {"facade": _read(FACADE)}
        if os.path.isdir(LIB_DIR):
            for name in sorted(os.listdir(LIB_DIR)):
                if name.endswith(".py"):
                    sources["lib:" + name] = _read(
                        os.path.join(LIB_DIR, name))
        return sources

    def test_private_package_dir_exists_beside_facade_with_py_modules(self):
        self.assertTrue(os.path.isdir(LIB_DIR),
                        "private package tools/tests_helpers_lib/ missing")
        names = [n for n in os.listdir(LIB_DIR) if n.endswith(".py")]
        self.assertTrue(names,
                        "no .py module in " + LIB_DIR)

    def test_facade_is_thin_and_reexports_public_surface(self):
        src = _read(FACADE)
        code_lines = [ln for ln in src.splitlines()
                      if ln.strip() and not ln.strip().startswith("#")]
        self.assertLessEqual(len(code_lines), 120)
        # The facade re-exports from its private package, not inline code.
        self.assertIn("tests_helpers_lib", src)
        for name in EXPECTED_ALL:
            self.assertTrue(hasattr(tests_helpers, name), name)

    def test_owned_sources_stdlib_imports_only(self):
        # Facade: stdlib + its private package. Lib modules: stdlib plus the
        # header-geometry facade (contract-change C9 delegation).
        allowed = {"re", "__future__"}
        import_nodes = 0
        for label, src in self._owned_sources().items():
            permitted = allowed | ({"tests_helpers_lib"} if label == "facade"
                                   else {"header_geometry"})
            for node in re.finditer(
                    r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)", src,
                    re.MULTILINE):
                import_nodes += 1
                root = node.group(1).split(".")[0]
                self.assertNotIn(root, _FORBIDDEN_PROJECT_MODULES, label)
                self.assertIn(root, permitted,
                              f"{label}: {node.group(0)}")
        self.assertGreater(import_nodes, 0)

    def test_linecount_delegates_geometry_via_header_geometry_facade(self):
        # Delegation pinned (contract-change C9): the lib module imports the
        # header_geometry facade — never header_geometry_lib — and calls
        # locate_header. Fails pre-change.
        path = os.path.join(LIB_DIR, "linecount.py")
        self.assertTrue(os.path.isfile(path), "linecount.py missing")
        src = _read(path)
        self.assertNotIn("header_geometry_lib", src)
        self.assertRegex(src, r"(?m)^\s*(?:from|import)\s+header_geometry\b")
        self.assertIn("locate_header", src)

    def test_no_banned_dynamic_loading_tokens_in_owned_code(self):
        pattern = re.compile(
            r"\b(?:" + "|".join(_BANNED_TOKENS) + r")\b")
        for label, src in self._owned_sources().items():
            self.assertIsNone(pattern.search(src),
                              f"{label}: banned dynamic-loading token found")

    def test_consumer_imports_facade_only_not_lib_internals(self):
        for name in ("check_all.py", "classify_bump.py"):
            src = _read(os.path.join(os.path.dirname(FACADE), name))
            self.assertIn("import tests_helpers", src, name)
            self.assertNotIn("tests_helpers_lib", src, name)


class Purity(unittest.TestCase):
    def test_pure_functions_repeatable_and_no_cwd_side_effects(self):
        before = sorted(os.listdir("."))
        lines = ["# T", "k: v", "", "body", "<!-- @id: D-1 -->"]
        text = "# T\nk: v\n\nbody\n<!-- @id: D-1 -->\n"
        first = (tests_helpers.heading_texts(lines),
                 tests_helpers.slugify("Hello, World!"),
                 tests_helpers.meta_block_span(lines),
                 tests_helpers.content_line_count(text))
        second = (tests_helpers.heading_texts(lines),
                  tests_helpers.slugify("Hello, World!"),
                  tests_helpers.meta_block_span(lines),
                  tests_helpers.content_line_count(text))
        self.assertEqual(first, second)
        self.assertEqual(first[0], ["T"])
        self.assertEqual(first[1], "hello-world")
        self.assertEqual(first[2], (1, 2))
        # total 5; span (1, 2); blanks outside 1; stamp outside 1
        # -> 5 - 1 - 1 - 1 = 2.
        self.assertEqual(first[3], 2)
        self.assertEqual(sorted(os.listdir(".")), before)

    def test_repeated_import_returns_same_module_with_globals_intact(self):
        import tests_helpers as again  # noqa: F401 — cached, no reload
        self.assertIs(again, tests_helpers)
        self.assertEqual(tests_helpers.__all__, EXPECTED_ALL)


if __name__ == "__main__":
    unittest.main()