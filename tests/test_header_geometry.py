"""Contract tests for the ``header-geometry`` module (facade ``tools/header_geometry.py``).

Written from ``decomposition/contracts.md`` section ``## header-geometry``
(contract-change C9, 2026-12-30): public surface and ``__all__`` order, thin
facade over private ``tools/header_geometry_lib/``, comment-predicate
boundaries, H1/block geometry (skip rules, empty span, comments inside the
span, generators, no mutation), error propagation, and stdlib-only /
no-dynamic-import source invariants. Unittest only, stdlib, deterministic,
order-independent. ``header_geometry`` is imported inside a helper so a
pre-change run collects and fails red (ModuleNotFoundError), not a collection
error.
"""
from __future__ import annotations

import ast
import os
import re
import sys
import unittest

TOOLS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

FACADE = os.path.join(TOOLS_DIR, "header_geometry.py")
LIB_DIR = os.path.join(TOOLS_DIR, "header_geometry_lib")

#: Banned dynamic-loading tokens, built by concatenation (never literal).
_BANNED = ["import" + "lib", "__" + "import" + "__", "ex" + "ec"]


def _mod():
    """Deferred import: the facade module is the implementation's output."""
    import header_geometry
    return header_geometry


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _owned_sources():
    srcs = {"facade": _read(FACADE)}
    if os.path.isdir(LIB_DIR):
        srcs.update({"lib:" + n: _read(os.path.join(LIB_DIR, n))
                     for n in sorted(os.listdir(LIB_DIR))
                     if n.endswith(".py")})
    return srcs


class PublicSurface(unittest.TestCase):
    def test_all_exact_order(self):
        self.assertEqual(_mod().__all__, ["is_complete_comment", "locate_header"])

    def test_exports_are_callables(self):
        mod = _mod()
        for name in mod.__all__:
            self.assertTrue(callable(getattr(mod, name)), name)


class ModuleLayout(unittest.TestCase):
    def test_private_package_exists_with_py_modules(self):
        self.assertTrue(os.path.isdir(LIB_DIR), "missing private package header_geometry_lib")
        self.assertTrue(os.path.isfile(os.path.join(LIB_DIR, "__init__.py")))
        self.assertTrue(any(n.endswith(".py") for n in os.listdir(LIB_DIR)))

    def test_facade_is_thin_reexport_from_private_package(self):
        imported = {node.module.split(".")[0]
                    for node in ast.walk(ast.parse(_read(FACADE)))
                    if isinstance(node, ast.ImportFrom) and node.module}
        self.assertIn("header_geometry_lib", imported)


class IsCompleteComment(unittest.TestCase):
    CASES = [
        (True, "<!-- note -->"),
        (True, "  <!-- @id: D-1 -->  "),
        (False, "<!-- x"),            # unclosed
        (False, "<!---->"),           # length 7
        (False, "text <!-- x -->"),   # other text outside
        (False, "<!-- x --> trailing"),
        (False, ""),
    ]

    def test_boundaries(self):
        fn = _mod().is_complete_comment
        for expected, line in self.CASES:
            self.assertEqual(fn(line), expected, repr(line))


class LocateHeader(unittest.TestCase):
    def test_first_raw_h1_anywhere_exact_prefix(self):
        fn = _mod().locate_header
        self.assertEqual(fn(["## sub", "text", "# Title", "a"]), (2, 3, 4))
        self.assertIsNone(fn(["## sub", "#Tabbed x", "#Tabbed"]))

    def test_no_h1_returns_none(self):
        self.assertIsNone(_mod().locate_header(["no heading", "## x"]))

    def test_blank_and_complete_comment_lines_skipped_before_block(self):
        fn = _mod().locate_header
        self.assertEqual(
            fn(["# T", "", "   ", "<!-- c -->", "key: 1", "key: 2"]), (0, 4, 6))

    def test_empty_block_start_equals_end(self):
        fn = _mod().locate_header
        self.assertEqual(fn(["# T"]), (0, 1, 1))
        self.assertEqual(fn(["# T", "", "  "]), (0, 3, 3))

    def test_complete_comment_inside_block_stays_inside_span(self):
        fn = _mod().locate_header
        self.assertEqual(fn(["# T", "a", "<!-- c -->", "b"]), (0, 1, 4))

    def test_unclosed_comment_inside_block_stays_in_span(self):
        fn = _mod().locate_header
        self.assertEqual(fn(["# T", "a", "<!-- x", "b"]), (0, 1, 4))

    def test_generator_accepted(self):
        fn = _mod().locate_header
        self.assertEqual(fn(iter(["# T", "", "a", "b"])), (0, 2, 4))
        self.assertEqual(fn(line for line in ["# T", "a"]), (0, 1, 2))

    def test_input_not_mutated_and_deterministic(self):
        fn = _mod().locate_header
        lines = ["# T", "", "a", "b"]
        before = list(lines)
        first = fn(lines)
        self.assertEqual(lines, before)
        self.assertEqual(fn(lines), first)

    def test_bad_inputs_propagate(self):
        fn = _mod().locate_header
        self.assertRaises(TypeError, fn, None)
        self.assertRaises(TypeError, fn, 42)
        self.assertRaises((AttributeError, TypeError), fn, [1, 2])
        self.assertRaises((AttributeError, TypeError), _mod().is_complete_comment, 1)


class SourceInvariants(unittest.TestCase):
    def test_facade_and_lib_import_stdlib_or_own_package_only(self):
        for label, src in _owned_sources().items():
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    mods = [] if node.level else [node.module or ""]
                else:
                    mods = []
                for m in mods:
                    root = m.split(".")[0]
                    self.assertTrue(
                        root in sys.stdlib_module_names or root == "header_geometry_lib",
                        f"{label}: import {m!r} is neither stdlib nor own package")

    def test_no_banned_dynamic_loading_tokens(self):
        pattern = re.compile(r"\b(?:" + "|".join(_BANNED) + r")\b")
        self.assertIsNone(pattern.search(_read(os.path.abspath(__file__))), "test file")
        for label, src in _owned_sources().items():
            self.assertIsNone(pattern.search(src), f"{label}: banned token")


if __name__ == "__main__":
    unittest.main()