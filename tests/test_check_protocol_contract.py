"""Contract tests for the ``check-protocol`` module (facade
``tools/check_protocol.py`` + private package ``tools/check_protocol_lib/``).

Protocol-domain audit engine of Council. Unittest only; deterministic; temp
dirs only; no network. Import layout: ``tools/`` on ``sys.path``, top-level
``import check_protocol``. Banned-token names are built by concatenation so
this file never carries a literal occurrence.
"""
import ast
import inspect
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import check_protocol

HERE = os.path.dirname(os.path.abspath(__file__))
FACADE = os.path.join(os.path.dirname(HERE), "tools", "check_protocol.py")
LIB_DIR = os.path.join(os.path.dirname(FACADE), "check_protocol_lib")

_BANNED_TOKENS = ["import" + "lib", "__" + "import" + "__", "exe" + "c"]

#: Exact contract mapping group token -> concrete rule ids (RULE_GROUPS),
#: written in the exact RULE_DISPATCH contract order.
EXPECTED_GROUPS = {
    "backlog-schema": {"backlog-id-format", "backlog-id-duplicate",
                       "backlog-missing-field", "backlog-hash-format",
                       "backlog-status-enum", "backlog-severity-enum",
                       "backlog-subjects", "backlog-field-length",
                       "backlog-superseded-by", "backlog-annotation-date-format"},
    "engine-links": {"engine-link-forbidden-form"},
    "tools-inventory": {"tools-inventory-drift"},
    "ca3-skipguard": {"ca3-skipguard"},
    "wal-vs-guard": {"wal-vs-guard"},
    "guarantee-marker": {"guarantee-marker"},
    "brief-header": {"brief-header"},
    "review-language-compliance": {"review-language-compliance"},
    "knowledge-parity": {"knowledge-facet-orphan", "knowledge-manifest-dangling",
                         "knowledge-facet-crossrole", "knowledge-web-trail-missing",
                         "knowledge-webqueue-jam", "knowledge-webqueue-aged"},
    "host-boundary": {"host-boundary"},
    "backlog-evidence-exists": {"backlog-evidence-exists"},
}

PUBLIC_NAMES = [
    "scan", "main", "RULE_DISPATCH", "RULE_GROUPS", "EPILOG",
    "check_backlog_schema", "check_engine_links", "check_tools_inventory",
    "check_ca3_skipguard", "check_wal_vs_guard", "check_guarantee_marker",
    "check_brief_header", "check_review_language_compliance",
    "check_knowledge_parity", "check_host_boundary",
    "check_backlog_evidence_exists",
]

PINNED_PRIVATE = [
    "_KNOWN_PIN_ALIASES", "_ANNOTATION_DATE_FORMAT_ACTIVATED",
    "_RU_DATE_RE", "_ISO_DATE_RE", "_RU_MONTH_NAMES",
    "_bad_iso_date_tokens", "_bad_ru_date_tokens", "_REASON_MARKERS",
]


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _run(root, *argv):
    args = [] if root is None else ["--root", root]
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = check_protocol.main(args + list(argv))
    return rc, out.getvalue(), err.getvalue()


class ModuleLayout(unittest.TestCase):
    def test_private_package_exists_beside_facade(self):
        self.assertTrue(os.path.isdir(LIB_DIR),
                        "private package tools/check_protocol_lib/ missing")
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
    def test_all_exact(self):
        self.assertEqual(check_protocol.__all__, ["scan", "main"])

    def test_public_names_exist_on_facade(self):
        for name in PUBLIC_NAMES:
            self.assertTrue(hasattr(check_protocol, name), name)
        self.assertTrue(callable(check_protocol.main))
        self.assertTrue(callable(check_protocol.scan))

    def test_pinned_private_names_exist_on_facade(self):
        for name in PINNED_PRIVATE:
            self.assertTrue(hasattr(check_protocol, name), name)

    def test_signatures(self):
        sig = inspect.signature(check_protocol.scan)
        self.assertEqual(list(sig.parameters), ["root", "rules"])
        self.assertIs(sig.parameters["rules"].default, None)
        sig = inspect.signature(check_protocol.main)
        self.assertEqual(list(sig.parameters), ["argv"])
        self.assertIs(sig.parameters["argv"].default, None)

    def test_epilog_names_exit_codes_and_json(self):
        self.assertIsInstance(check_protocol.EPILOG, str)
        self.assertTrue(check_protocol.EPILOG.strip())
        low = check_protocol.EPILOG.lower()
        for token in ("exit code", "--json", "rule", "severity", "file",
                      "description"):
            self.assertIn(token, low)


class RuleGroupsAndDispatch(unittest.TestCase):
    def test_rule_groups_exact_11_tokens_and_mapping(self):
        groups = check_protocol.RULE_GROUPS
        self.assertIsInstance(groups, dict)
        self.assertEqual(len(groups), 11)
        self.assertEqual(set(groups), set(EXPECTED_GROUPS))
        for token, rules in EXPECTED_GROUPS.items():
            self.assertEqual(set(groups[token]), rules, token)

    def test_rule_dispatch_exact_order_and_mapping(self):
        dispatch = check_protocol.RULE_DISPATCH
        self.assertIsInstance(dispatch, list)
        self.assertEqual(len(dispatch), 11)
        for (name, fn), exp_name in zip(dispatch, EXPECTED_GROUPS):
            self.assertEqual(name, exp_name)
            self.assertTrue(callable(fn), name)


class ErrorModel(unittest.TestCase):
    def test_scan_unknown_rule_raises_value_error(self):
        with self.assertRaises(ValueError):
            check_protocol.scan(tempfile.mkdtemp(), rules=["no-such-group"])

    def test_main_bad_rule_stderr_error_prefix_rc2(self):
        rc, out, err = _run(tempfile.mkdtemp(), "--rule", "no-such-group")
        self.assertEqual(rc, 2)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("ERROR: "), err)


class JsonAndHumanOutput(unittest.TestCase):
    def _root_with_tools_ghost(self):
        root = tempfile.mkdtemp()
        tools = os.path.join(root, "tools")
        os.makedirs(tools)
        with open(os.path.join(tools, "README.md"), "w", encoding="utf-8") as fh:
            fh.write("| Tool | Purpose | Status | Contract |\n| --- | --- | --- | --- |\n"
                     "| `ghost.py` | x | operational | x |\n")
        return root

    def test_json_shape_and_exit_code(self):
        rc, out, err = _run(self._root_with_tools_ghost(),
                            "--rule", "tools-inventory", "--json")
        self.assertEqual(rc, 1)
        self.assertEqual(err, "")
        lines = [ln for ln in out.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 1)
        rec = json.loads(lines[0])
        self.assertEqual(set(rec), {"rule", "severity", "file",
                                    "description"})
        self.assertEqual(rec["severity"], "medium")
        self.assertEqual(rec["rule"], "tools-inventory-drift")

    def test_human_rendering_headers_and_token_contract(self):
        rc, out, err = _run(self._root_with_tools_ghost(),
                            "--rule", "tools-inventory")
        self.assertEqual(rc, 1)
        self.assertEqual(err, "")
        self.assertIn("\u26a0 findings: 1", out)
        self.assertIn("rule=tools-inventory-drift severity=medium "
                      "file=tools/README.md", out)


class DateHelpers(unittest.TestCase):
    def test_bad_iso_date_tokens(self):
        self.assertEqual([t for t, _ in
                          check_protocol._bad_iso_date_tokens("2026-02-30")],
                         ["2026-02-30"])
        self.assertEqual(check_protocol._bad_iso_date_tokens("2026-02-28"), [])
        self.assertEqual([t for t, _ in
                          check_protocol._bad_iso_date_tokens("2026-13-01")],
                         ["2026-13-01"])

    def test_bad_ru_date_tokens(self):
        self.assertEqual(
            [t for t, _ in
             check_protocol._bad_ru_date_tokens("31 февраля 2026 г.")],
            ["31 февраля 2026 г."])
        self.assertEqual(
            check_protocol._bad_ru_date_tokens("28 февраля 2026 г."), [])


if __name__ == "__main__":
    unittest.main()
