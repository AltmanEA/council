"""Contract tests for ``check-documenter-audit-contract-inventory`` (facade
``tools/check_documenter_audit_contract_inventory.py`` + private package
``tools/check_documenter_audit_contract_inventory_lib/``).

Written from the module contract (``## check-documenter-audit-contract-inventory``
in decomposition contracts, delivered as quoted data) and target task T7.
Unittest only; deterministic; temp dirs only; no network. Layout: ``tools/`` on
``sys.path``, top-level ``import check_documenter_audit_contract_inventory`` —
works on the PRE-CHANGE monolith (collection never errors); module-layout
invariants are REQUIRED RED on the monolith and pass after the rewrite, while
behaviour tests pin the preserved contract on both. Banned dynamic-loading
token names are built by concatenation so this file never carries a literal
occurrence.
"""
import ast
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import check_documenter_audit_contract_inventory as mod

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FACADE = os.path.join(ROOT, "tools", "check_documenter_audit_contract_inventory.py")
LIB_DIR = os.path.join(ROOT, "tools", "check_documenter_audit_contract_inventory_lib")
INVENTORY = os.path.join(ROOT, "tools", "documenter_audit_contract_inventory.json")

SRC_A = "docs/spec/documenter-service/index.md"
SRC_B = "docs/spec/documenter-service/impl-guide.md"

#: Banned tokens, built by concatenation (never literal in this file).
_BANNED = ["import" + "lib", "__" + "import" + "__", "ex" + "ec"]

CLASSES = ("MACHINE ENFORCED", "PROSE POLICY", "LLM SELF-MONITORED")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _docstring_lines(tree):
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)):
            body = node.body
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                docs.update(range(body[0].lineno, body[0].end_lineno + 1))
    return docs


def _item(iid="DOC-A-01", enforceability="MACHINE ENFORCED", source_path=SRC_A,
          **over):
    it = {"id": iid, "statement": "stmt",
          "source": {"path": source_path, "section": "sec"},
          "enforceability": enforceability, "enforcement_point": "ep",
          "observable_assertion": "oa", "status": "specified"}
    it.update(over)
    return it


def _base_items():
    """Three valid items, one per enforceability class, real repo source paths."""
    return [_item("DOC-A-01"), _item("DOC-M-01", "PROSE POLICY"),
            _item("DOC-K-01", "LLM SELF-MONITORED", source_path=SRC_B)]


def _doc(version="1.0.0", source_pair=None, items=None):
    return {"inventory_version": version,
            "source_pair": [SRC_A, SRC_B] if source_pair is None else source_pair,
            "items": _base_items() if items is None else items}


def _cli(*argv):
    return subprocess.run([sys.executable, FACADE, *argv], capture_output=True,
                          text=True, encoding="utf-8", timeout=60)


class FixtureCase(unittest.TestCase):
    def write(self, data):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        path = os.path.join(d, "inv.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return path


# ---------------------------------------------------------------------------
# 1. Module layout (REQUIRED RED on the pre-change monolith)
# ---------------------------------------------------------------------------


class ModuleLayout(unittest.TestCase):
    def test_private_package_exists_beside_facade(self):
        self.assertTrue(os.path.isdir(LIB_DIR), "private package missing")
        self.assertTrue(os.path.isfile(os.path.join(LIB_DIR, "__init__.py")))

    def test_facade_is_thin_reexport_module(self):
        for node in ast.parse(_read(FACADE)).body:
            self.assertNotIsInstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                "facade must be a thin re-export module: line %s"
                % getattr(node, "lineno", "?"))

    def test_facade_importable_as_top_level_module(self):
        self.assertEqual(os.path.normcase(os.path.abspath(mod.__file__)),
                         os.path.normcase(FACADE))

    def test_lib_modules_import_only_stdlib_and_own_package(self):
        if not os.path.isdir(LIB_DIR):
            self.skipTest("pre-change monolith")
        own = "check_documenter_audit_contract_inventory_lib"
        for name in sorted(os.listdir(LIB_DIR)):
            if not name.endswith(".py"):
                continue
            for node in ast.walk(ast.parse(_read(os.path.join(LIB_DIR, name)))):
                mods = ([node.module or ""] if isinstance(node, ast.ImportFrom)
                        else [a.name for a in node.names]
                        if isinstance(node, ast.Import) else [])
                for m in mods:
                    root_name = m.split(".")[0]
                    if root_name:
                        self.assertIn(root_name, sys.stdlib_module_names | {own},
                                      f"{name}: forbidden import {m!r}")

    def test_no_banned_dynamic_loading_tokens_in_owned_py(self):
        if not os.path.isdir(LIB_DIR):
            self.skipTest("owned facade/lib scan applies post-change")
        pattern = re.compile(r"\b(?:" + "|".join(_BANNED) + r")\b")
        sources = {"test": _read(os.path.abspath(__file__)), "facade": _read(FACADE)}
        for name in sorted(os.listdir(LIB_DIR)):
            if name.endswith(".py"):
                sources["lib:" + name] = _read(os.path.join(LIB_DIR, name))
        for label, src in sources.items():
            self.assertIsNone(pattern.search(src), f"{label}: banned token found")

    def test_functions_and_files_within_size_limits(self):
        paths = [FACADE]
        if os.path.isdir(LIB_DIR):
            paths += [os.path.join(LIB_DIR, n) for n in sorted(os.listdir(LIB_DIR))
                      if n.endswith(".py")]
        for path in paths:
            src = _read(path)
            lines = src.splitlines()
            docs = _docstring_lines(ast.parse(src))

            def counted(i):
                s = lines[i - 1].strip()
                return i not in docs and bool(s) and not s.startswith("#")

            self.assertLessEqual(
                sum(map(counted, range(1, len(lines) + 1))), 300, path)
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    n = sum(map(counted,
                                range(node.lineno, node.end_lineno + 1)))
                    self.assertLessEqual(n, 30, f"{os.path.basename(path)}:{node.name}")


# ---------------------------------------------------------------------------
# 2. Public surface and signatures
# ---------------------------------------------------------------------------


class PublicSurface(unittest.TestCase):
    def test_constants_exact(self):
        self.assertEqual(mod.REQUIRED_ITEM_FIELDS,
                         ["id", "statement", "source", "enforceability",
                          "enforcement_point", "observable_assertion", "status"])
        self.assertEqual(mod.VALID_ENFORCEABILITY_VALUES, set(CLASSES))
        self.assertEqual(mod.KNOWN_SOURCE_PATHS_RELATIVE, [SRC_A, SRC_B])

    def test_id_pattern(self):
        self.assertIsInstance(mod.ID_PATTERN, re.Pattern)
        for good in ("DOC-A-01", "DOC-M-07", "DOC-K-00", "DOC-C-99"):
            self.assertIsNotNone(mod.ID_PATTERN.match(good), good)
        for bad in ("DOC-X-01", "DOC-A-1", "DOC-A-001", "doc-a-01"):
            self.assertIsNone(mod.ID_PATTERN.match(bad), bad)

    def test_callables_and_no_dunder_all_and_no_custom_exception(self):
        self.assertTrue(callable(mod.validate_inventory))
        self.assertTrue(callable(mod.main))
        self.assertFalse(hasattr(mod, "__all__"))
        for name in dir(mod):
            if not name.startswith("_"):
                obj = getattr(mod, name)
                self.assertFalse(
                    isinstance(obj, type) and issubclass(obj, BaseException),
                    f"custom exception exported: {name}")


class Signatures(unittest.TestCase):
    def test_validate_inventory_params(self):
        self.assertEqual(
            [p.name for p in inspect.signature(mod.validate_inventory).parameters.values()],
            ["inventory_path"])

    def test_main_has_no_required_params(self):
        req = [p.name for p in inspect.signature(mod.main).parameters.values()
               if p.default is inspect.Parameter.empty]
        self.assertEqual(req, [])


# ---------------------------------------------------------------------------
# 3. validate_inventory rules on temp fixtures
# ---------------------------------------------------------------------------


class ValidatorRules(FixtureCase):
    def test_valid_fixture_returns_empty(self):
        self.assertEqual(mod.validate_inventory(self.write(_doc())), [])

    def test_shipped_inventory_valid(self):
        self.assertEqual(mod.validate_inventory(INVENTORY), [])

    def test_missing_file(self):
        missing = os.path.join(tempfile.mkdtemp(), "none.json")
        self.assertEqual(
            mod.validate_inventory(missing),
            [f"VIOLATION FILE_NOT_FOUND: inventory file not found: {missing}"])

    def test_malformed_json_single_load_error(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        path = os.path.join(d, "bad.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{not json")
        vs = mod.validate_inventory(path)
        self.assertEqual(len(vs), 1)
        self.assertTrue(vs[0].startswith("VIOLATION LOAD_ERROR: "))

    def test_non_object_top_level(self):
        self.assertEqual(
            mod.validate_inventory(self.write([])),
            ["VIOLATION TOP_LEVEL: inventory must be a JSON object"])

    def test_wrong_version(self):
        vs = mod.validate_inventory(self.write(_doc(version="2.0.0")))
        self.assertEqual(len(vs), 1)
        self.assertTrue(vs[0].startswith("VIOLATION INV_VERSION: "))

    def test_source_pair_not_list(self):
        self.assertEqual(
            mod.validate_inventory(self.write(_doc(source_pair=SRC_A))),
            ["VIOLATION SOURCE_PAIR: source_pair must be a list"])

    def test_source_pair_wrong_count(self):
        self.assertEqual(
            mod.validate_inventory(self.write(_doc(source_pair=[SRC_A]))),
            ["VIOLATION SOURCE_PAIR_COUNT: expected 2 entries, got 1"])

    def test_source_pair_wrong_set(self):
        vs = mod.validate_inventory(
            self.write(_doc(source_pair=[SRC_A, "docs/other.md"])))
        self.assertEqual(len(vs), 1)
        self.assertTrue(vs[0].startswith("VIOLATION SOURCE_PAIR_SET: "))
        self.assertIn("missing", vs[0])
        self.assertIn("unexpected", vs[0])

    def test_items_not_list_returns_early_without_class_absence(self):
        self.assertEqual(
            mod.validate_inventory(self.write(_doc(items={"a": 1}))),
            ["VIOLATION ITEMS_TYPE: items must be a list"])

    def test_items_empty_yields_empty_and_class_absence(self):
        vs = mod.validate_inventory(self.write(_doc(items=[])))
        self.assertEqual(vs[0], "VIOLATION ITEMS_EMPTY: items[] is empty")
        self.assertEqual(
            {v for v in vs if v.startswith("VIOLATION CLASS_ABSENT: ")},
            {f"VIOLATION CLASS_ABSENT: no items with enforceability '{c}'"
             for c in CLASSES})

    def test_missing_key_skips_further_checks_for_item(self):
        bad = _item("DOC-A-09", enforceability="BOGUS", status="draft")
        del bad["observable_assertion"]
        vs = mod.validate_inventory(
            self.write(_doc(items=_base_items() + [bad])))
        self.assertEqual(vs, ["VIOLATION DOC-A-09: missing {'observable_assertion'}"])

    def test_extra_key(self):
        bad = _item("DOC-A-09")
        bad["extra_key"] = 1
        vs = mod.validate_inventory(self.write(_doc(items=_base_items() + [bad])))
        self.assertEqual(vs, ["VIOLATION DOC-A-09: extra {'extra_key'}"])

    def test_duplicate_id(self):
        vs = mod.validate_inventory(
            self.write(_doc(items=_base_items() + [_item("DOC-A-01")])))
        self.assertEqual(vs, ["VIOLATION DOC-A-01: duplicate id"])

    def test_bad_id_pattern(self):
        vs = mod.validate_inventory(
            self.write(_doc(items=_base_items() + [_item("DOC-A-1")])))
        self.assertEqual(
            vs, ["VIOLATION DOC-A-1: does not match ^DOC-[AMCK]-\\d{2}$"])

    def test_empty_string_fields(self):
        for field in ("statement", "enforcement_point", "observable_assertion"):
            for blank in ("", "   "):
                items = _base_items()
                items[0][field] = blank
                vs = mod.validate_inventory(self.write(_doc(items=items)))
                self.assertIn(f"VIOLATION DOC-A-01: {field} is empty", vs)

    def test_source_not_object(self):
        items = _base_items()
        items[0]["source"] = "nope"
        vs = mod.validate_inventory(self.write(_doc(items=items)))
        self.assertIn("VIOLATION DOC-A-01: source must be an object", vs)

    def test_source_section_empty(self):
        items = _base_items()
        items[0]["source"] = {"path": SRC_A, "section": "  "}
        vs = mod.validate_inventory(self.write(_doc(items=items)))
        self.assertIn("VIOLATION DOC-A-01: source.section is empty", vs)

    def test_source_path_empty(self):
        items = _base_items()
        items[0]["source"] = {"path": "", "section": "s"}
        vs = mod.validate_inventory(self.write(_doc(items=items)))
        self.assertIn("VIOLATION DOC-A-01: source.path is empty", vs)

    def test_source_path_not_in_known_sources(self):
        items = _base_items()
        items[0]["source"] = {"path": "docs/other.md", "section": "s"}
        vs = mod.validate_inventory(self.write(_doc(items=items)))
        expected = ("VIOLATION DOC-A-01: source.path not in known sources: "
                    + os.path.join(ROOT, "docs/other.md"))
        self.assertIn(expected, vs)

    def test_source_path_does_not_exist_branch(self):
        # Both known source paths exist in the repo; the branch cannot be
        # produced without touching read-only repo docs, so it stays uncovered.
        self.skipTest("unreachable with the two existing known source paths")

    def test_bad_enforceability_and_resulting_class_absence(self):
        items = _base_items()
        items[0]["enforceability"] = "BOGUS"
        vs = mod.validate_inventory(self.write(_doc(items=items)))
        self.assertTrue(any(
            v.startswith("VIOLATION DOC-A-01: enforceability='BOGUS' not in ")
            for v in vs))
        self.assertIn("VIOLATION CLASS_ABSENT: no items with enforceability "
                      "'MACHINE ENFORCED'", vs)

    def test_bad_status(self):
        items = _base_items()
        items[0]["status"] = "draft"
        vs = mod.validate_inventory(self.write(_doc(items=items)))
        self.assertIn("VIOLATION DOC-A-01: status should be 'specified', "
                      "got 'draft'", vs)

    def test_class_absence_per_missing_class(self):
        items = [_item("DOC-A-01"), _item("DOC-A-02"), _item("DOC-A-03")]
        vs = mod.validate_inventory(self.write(_doc(items=items)))
        self.assertEqual(
            {v for v in vs if v.startswith("VIOLATION CLASS_ABSENT: ")},
            {f"VIOLATION CLASS_ABSENT: no items with enforceability '{c}'"
             for c in ("PROSE POLICY", "LLM SELF-MONITORED")})


# ---------------------------------------------------------------------------
# 4. Error model and read-only behaviour
# ---------------------------------------------------------------------------


class ErrorModelAndReadOnly(FixtureCase):
    def test_load_failures_return_violations_never_raise(self):
        missing = os.path.join(tempfile.mkdtemp(), "none.json")
        self.assertIsInstance(mod.validate_inventory(missing), list)
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        path = os.path.join(d, "bad.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("[broken")
        self.assertIsInstance(mod.validate_inventory(path), list)

    def test_read_only_file_bytes_mtime_and_no_new_files(self):
        path = self.write(_doc())
        before = (os.path.getmtime(path), open(path, "rb").read())
        listing = sorted(os.listdir(os.path.dirname(path)))
        mod.validate_inventory(path)
        mod.validate_inventory(path)
        self.assertEqual((os.path.getmtime(path), open(path, "rb").read()),
                         before)
        self.assertEqual(sorted(os.listdir(os.path.dirname(path))), listing)
        repo_before = sorted(os.listdir(ROOT))
        mod.validate_inventory(INVENTORY)
        self.assertEqual(sorted(os.listdir(ROOT)), repo_before)


# ---------------------------------------------------------------------------
# 5. CLI as a real subprocess
# ---------------------------------------------------------------------------


class CliSubprocess(FixtureCase):
    def test_help_exits_zero(self):
        self.assertEqual(_cli("--help").returncode, 0)

    def test_missing_required_flag_exits_two_with_argparse_error(self):
        proc = _cli()
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--inventory", proc.stderr)

    def test_unknown_flag_exits_two(self):
        proc = _cli("--bogus")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("usage", proc.stderr.lower())

    def test_valid_shipped_inventory_exit_zero_ok_line(self):
        proc = _cli("--inventory", INVENTORY)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), "OK: all checks passed")

    def test_corrupt_exit_one_violation_lines_and_offending_id_quirk(self):
        items = _base_items()
        items[0]["statement"] = ""  # uppercase valid-pattern id: not in id loop
        items += [_item("doc-z", source_path="docs/other.md"),
                  _item("doc-a", source_path="docs/other.md")]
        proc = _cli("--inventory", self.write(_doc(items=items)))
        self.assertEqual(proc.returncode, 1, proc.stderr)
        lines = proc.stdout.splitlines()
        id_lines = [ln for ln in lines if not ln.startswith("VIOLATION")]
        self.assertEqual(id_lines, ["doc-a", "doc-z"])
        self.assertTrue(any(ln.startswith("VIOLATION doc-z:") for ln in lines))
        self.assertTrue(any(ln.startswith("VIOLATION DOC-A-01:") for ln in lines))


# ---------------------------------------------------------------------------
# 6. Invariants
# ---------------------------------------------------------------------------


class Invariants(FixtureCase):
    def test_repeated_calls_deterministic(self):
        items = _base_items()
        items[0]["statement"] = ""
        path = self.write(_doc(items=items))
        self.assertEqual(mod.validate_inventory(path),
                         mod.validate_inventory(path))

    def test_violation_rule_order(self):
        bad = _item("DOC-M-01", enforceability="BOGUS",
                    status="draft", statement="")
        vs = mod.validate_inventory(self.write(
            _doc(version="9.9.9", source_pair=[SRC_A], items=[bad])))
        self.assertEqual(len(vs), 8)

        def idx(pred):
            for i, v in enumerate(vs):
                if pred(v):
                    return i
            self.fail(f"missing violation matching {pred}")

        i_ver = idx(lambda v: v.startswith("VIOLATION INV_VERSION"))
        i_sp = idx(lambda v: v.startswith("VIOLATION SOURCE_PAIR_COUNT"))
        i_stmt = idx(lambda v: "statement is empty" in v)
        i_enf = idx(lambda v: "enforceability='BOGUS'" in v)
        i_status = idx(lambda v: "status should be 'specified'" in v)
        i_absent = idx(lambda v: v.startswith("VIOLATION CLASS_ABSENT"))
        self.assertLess(i_ver, i_sp)
        self.assertLess(i_sp, i_stmt)
        self.assertLess(i_stmt, i_enf)
        self.assertLess(i_enf, i_status)
        self.assertLess(i_status, i_absent)
        self.assertEqual(sum(1 for v in vs if v.startswith("VIOLATION CLASS_ABSENT")), 3)

    def test_repo_root_resolution_real_paths_validate_clean(self):
        self.assertEqual(mod.validate_inventory(self.write(_doc())), [])


# ---------------------------------------------------------------------------
# 7. Shipped inventory data coverage (owned data expectations)
# ---------------------------------------------------------------------------


class ShippedInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(INVENTORY, encoding="utf-8") as fh:
            cls.data = json.load(fh)
        cls.items = cls.data["items"]

    def test_top_level_shape(self):
        self.assertIsInstance(self.data, dict)
        self.assertEqual(self.data["inventory_version"], "1.0.0")
        self.assertEqual(sorted(self.data["source_pair"]), sorted([SRC_A, SRC_B]))
        self.assertGreaterEqual(len(self.items), 24)

    def test_ids_unique_and_match_pattern(self):
        seen = set()
        for item in self.items:
            self.assertNotIn(item["id"], seen, item["id"])
            seen.add(item["id"])
            self.assertIsNotNone(mod.ID_PATTERN.match(item["id"]), item["id"])

    def test_item_fields_exact(self):
        required = {"id", "statement", "source", "enforceability",
                    "enforcement_point", "observable_assertion", "status"}
        for item in self.items:
            iid = item["id"]
            self.assertEqual(set(item), required, iid)
            for field in ("statement", "enforcement_point", "observable_assertion"):
                self.assertTrue(item[field].strip(), f"{iid}: {field}")
            src = item["source"]
            self.assertIn(src["path"], (SRC_A, SRC_B), iid)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, src["path"])), iid)
            self.assertTrue(src["section"].strip(), iid)
            self.assertIn(item["enforceability"], CLASSES, iid)
            self.assertEqual(item["status"], "specified", iid)

    def test_all_three_classes_present(self):
        found = {item["enforceability"] for item in self.items}
        self.assertEqual(found, set(CLASSES))


class CoverageFloor(unittest.TestCase):
    """AC5 keyword coverage of the shipped inventory (areas A–D), compact
    table-driven form; keywords are lowercased substrings of statement+section."""

    AREAS = {
        "A_audit_tool": [
            "only audit engine", "never gate", "informational", "critical",
            "internal error", "clean is silent", "severity=high",
            "--severity", "--strict", "archive", "exclusion", "inherit",
            "exclusion silent", "content compliance", "manifest consistency",
            "guide-stale", "controlled-file deletion"],
        "B_operating_model": [
            "single-commit invariant", "never runs git", "approve:",
            "content → changelog", "git revert", "classification"],
        "C_component_allocation": [
            "sole writer", "bump_version", "classify_bump", "warn-only",
            "no machine classifier", "documentation worker", "same changeset"],
        "D_approval_card": ["approval card", "10 lines", "card_fields",
                           "absent", "operator override"],
    }

    @classmethod
    def setUpClass(cls):
        with open(INVENTORY, encoding="utf-8") as fh:
            items = json.load(fh)["items"]
        cls.blob = "\n".join(
            (it.get("statement", "") + "\n"
             + it.get("source", {}).get("section", "")).lower() for it in items)

    def test_area_a(self):
        for kw in self.AREAS["A_audit_tool"]:
            self.assertIn(kw, self.blob, f"no item covers {kw!r}")

    def test_area_b(self):
        for kw in self.AREAS["B_operating_model"]:
            self.assertIn(kw, self.blob, f"no item covers {kw!r}")

    def test_area_c(self):
        for kw in self.AREAS["C_component_allocation"]:
            self.assertIn(kw, self.blob, f"no item covers {kw!r}")

    def test_area_d(self):
        for kw in self.AREAS["D_approval_card"]:
            self.assertIn(kw, self.blob, f"no item covers {kw!r}")


if __name__ == "__main__":
    unittest.main()