"""Mechanism tests for helpers/host_rules.py (cycle B, module not yet written).

Refs: sess-imp2 D1 (pointer branches: Q5(а) setup, zero, broken link), D2 (closed
enum HOST_RULES_INVALID), D5 (cap 50; one sha256 of the full file); sess-imp6
D2.1/D4.1 (role slice; Test Runner/Analyst never). Anti-reversed-TDD: module
absent today => all mechanism tests RED.
"""
import hashlib, importlib.util, io, json, shutil, sys, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

try:
    from tests.support import write_lf
except ImportError:
    from support import write_lf

sys.dont_write_bytecode = True  # keep skill dir free of __pycache__ (purity grep reads every file as text)

REPO = Path(__file__).resolve().parents[1]
HELPERS = REPO / ".agents" / "skills" / "implementation" / "helpers"
MOD_PATH = HELPERS / "host_rules.py"
SCHEMA_PATH = HELPERS / "cycle-state.schema.json"
CLOSED = ["## For all", "## Code Author", "## Test Author", "## Reviewer"]


def valid_rules(n=1):
    return "\n".join(l for h in CLOSED for l in [h] + [f"- {h} rule {i}" for i in range(n)] + [""])


class MechanismCase(unittest.TestCase):
    """setUp loads the module per test; absent module => ERROR (red baseline)."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("host_rules", MOD_PATH)
        self.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.mod)
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def host(self, yaml=None, rules_text=None, rules_path="HOST-CODING-RULES.md"):
        if yaml is not None:
            write_lf(self.root / "council.local.yaml", yaml)
        if rules_text is not None:
            write_lf(self.root / rules_path, rules_text)


class TestPointerBranches(MechanismCase):
    def test_no_yaml_or_keyless_yaml_is_setup_question(self):  # (1), (2)
        for y in (None, "project: foo\n"):
            self.host(yaml=y)
            r = self.mod.parse_host_rules(self.root)
            self.assertEqual((r["status"], r["host_rules"]), ("setup_question", None))
            self.assertTrue(r["reasons"])  # Q5(а): setup question, NOT invalid

    def test_pointer_none_is_zero(self):  # (3)
        self.host(yaml="host_rules: none\n")
        r = self.mod.parse_host_rules(self.root)
        self.assertEqual((r["status"], r["host_rules"]), ("zero", "none"))

    def test_valid_pointer_ok_with_path_at_sha256(self):  # (4)
        text = valid_rules(1)
        self.host(yaml="host_rules: HOST-CODING-RULES.md\n", rules_text=text)
        r = self.mod.parse_host_rules(self.root)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["host_rules"], f"HOST-CODING-RULES.md@{hashlib.sha256(text.encode()).hexdigest()}")
        self.assertIsNone(r["role_slice"])

    def test_broken_link_branches(self):  # (5), (6), (7)
        cases = [("missing file", None, "missing file"), ("empty", "", "broken link"),
                 ("whitespace", " \n\t\n", "broken link"), ("zero headers", "prose only\n", "broken link")]
        for _label, txt, token in cases:
            self.host(yaml="host_rules: R.md\n", rules_text=txt, rules_path="R.md")
            r = self.mod.parse_host_rules(self.root)
            self.assertEqual(r["status"], "invalid")
            self.assertTrue(any(token in s for s in r["reasons"]), r["reasons"])

    def test_hash_is_full_file_sha256_unicode_no_trailing_newline(self):  # (8)
        text = "## For all\nпривет\n\n## Code Author\nx\n\n## Test Author\ny\n\n## Reviewer\nz"
        self.host(yaml="host_rules: R.md\n", rules_text=text, rules_path="R.md")
        r = self.mod.parse_host_rules(self.root)
        self.assertEqual(r["host_rules"], f"R.md@{hashlib.sha256(text.encode()).hexdigest()}")

    def test_flat_key_strictness_and_traversal(self):  # (10)
        for label, y in (("indented", "  host_rules: R.md\n"), ("commented", "# host_rules: R.md\n")):
            self.host(yaml=y)
            self.assertEqual(self.mod.parse_host_rules(self.root)["status"], "setup_question", label)
        write_lf(self.root / "X.md", valid_rules(1))
        self.host(yaml="host_rules: sub/../X.md\n")
        self.assertEqual(self.mod.parse_host_rules(self.root)["status"], "ok")


class TestCli(MechanismCase):
    def test_status_to_exit_code_map(self):  # (9)
        cases = [("host_rules: R.md\n", valid_rules(1), 0, "ok"),
                 ("host_rules: none\n", None, 0, "zero"),
                 ("host_rules: R.md\n", "no headers\n", 1, "invalid"),
                 ("project: foo\n", None, 2, "setup_question")]
        for y, txt, code_w, status_w in cases:
            self.host(yaml=y, rules_text=txt, rules_path="R.md")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = self.mod.main(["--host-root", str(self.root)])
            self.assertEqual((code, json.loads(buf.getvalue())["status"]), (code_w, status_w))
            self.assertEqual(len(buf.getvalue().strip().splitlines()), 1)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = self.mod.main(["--bogus"])
        self.assertEqual((code, json.loads(buf.getvalue())["status"]), (2, "usage"))

    def test_cli_unknown_role_returns_two(self):  # R3 (review.json)
        # Unknown --role must degrade per the one-JSON-line CLI contract:
        # status "usage", exit 2, no traceback. API-level ValueError stays
        # contracted (test_role_slice_composition); pre-fix it propagates.
        self.host(yaml="host_rules: none\n")
        buf, err = io.StringIO(), io.StringIO()
        with redirect_stdout(buf), redirect_stderr(err):
            code = self.mod.main(["--host-root", str(self.root), "--role", "bogus"])
        self.assertEqual(code, 2)
        lines = buf.getvalue().strip().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["status"], "usage")
        self.assertNotIn("Traceback", err.getvalue())


class TestHeadersCapExtraction(MechanismCase):
    def bad(self, txt, *tokens, cap=50):
        self.host(yaml="host_rules: R.md\n", rules_text=txt, rules_path="R.md")
        r = self.mod.parse_host_rules(self.root, cap=cap)
        self.assertEqual(r["status"], "invalid")
        joined = " ".join(r["reasons"])
        for t in tokens:
            self.assertIn(t, joined)

    def test_ok_and_header_violations(self):  # (11)-(14)
        self.host(yaml="host_rules: R.md\n", rules_text=valid_rules(1), rules_path="R.md")
        r = self.mod.parse_host_rules(self.root)
        self.assertEqual(list(r["sections"]), ["For all", "Code Author", "Test Author", "Reviewer"])
        for txt, toks in [
                (valid_rules(1) + "\n## Other\nx\n", ("bad header", "## Other")),
                (valid_rules(1).replace("## For all", "## Reviewer", 1),
                 ("bad header", "## For all", "## Code Author", "## Test Author", "## Reviewer")),
                (valid_rules(1).replace("## Reviewer", "## Removed"), ("bad header", "## Removed"))]:
            self.bad(txt, *toks)
        # bad-header reason must carry the 1-based offending line number
        text = "## For all\n\n## Code Author\n\n## Test Author\n\n## Other\n"
        self.bad(text, "bad header", "## Other", str(8))

    def test_cap_boundaries_and_override(self):  # (15)
        def rules_at(n):  # "For all" body of exactly n lines, rest minimal
            tail = ["## Code Author", "- x", "", "## Test Author", "- x", "", "## Reviewer", "- x"]
            return "## For all\n" + "\n".join(["- rule"] * n + [""] + tail)
        self.host(yaml="host_rules: R.md\n", rules_text=rules_at(50), rules_path="R.md")
        self.assertEqual(self.mod.parse_host_rules(self.root)["status"], "ok")
        self.bad(rules_at(51), "cap breach", "For all", "51")
        # boundary at a custom cap: 3 lines ok, 4 breaches
        self.host(yaml="host_rules: R.md\n", rules_text=rules_at(3), rules_path="R.md")
        self.assertEqual(self.mod.parse_host_rules(self.root, cap=3)["status"], "ok")
        self.host(yaml="host_rules: R.md\n", rules_text=rules_at(4), rules_path="R.md")
        self.bad(rules_at(4), "cap breach", "4", cap=3)

    def test_marker_before_first_header_not_counted(self):  # (16)
        text = ("<!-- marker -->\n## For all\n" + "\n".join(["- r"] * 50) +
                "\n## Code Author\n- x\n\n## Test Author\n- x\n\n## Reviewer\n- x")
        self.host(yaml="host_rules: R.md\n", rules_text=text, rules_path="R.md")
        r = self.mod.parse_host_rules(self.root)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(len(r["sections"]["For all"]), 50)  # marker belongs to no section

    def test_blank_lines_preserved_in_sections(self):  # (17)
        self.host(yaml="host_rules: R.md\n", rules_path="R.md",
                  rules_text="## For all\n\na\n\n\nb\n\n## Code Author\nx\n\n## Test Author\nx\n\n## Reviewer\nx\n")
        self.assertEqual(self.mod.parse_host_rules(self.root)["sections"]["For all"], ["", "a", "", "", "b"])

    def test_role_slice_composition(self):  # (18)
        self.host(yaml="host_rules: R.md\n", rules_path="R.md",
                  rules_text="## For all\na\n\n## Code Author\nb\n\n## Test Author\nc\n\n## Reviewer\nd\n")
        r = self.mod.parse_host_rules(self.root, role="code-author")
        self.assertEqual(r["role_slice"], "\n".join(r["sections"]["For all"] + r["sections"]["Code Author"]))
        self.assertEqual(self.mod.parse_host_rules(self.root, role="test-author")["role_slice"],
                         "\n".join(r["sections"]["For all"] + r["sections"]["Test Author"]))
        self.assertEqual(self.mod.parse_host_rules(self.root, role="reviewer")["role_slice"],
                         "\n".join(r["sections"]["For all"] + r["sections"]["Reviewer"]))
        for role in ("test-runner", "analyst", None):
            self.assertIsNone(self.mod.parse_host_rules(self.root, role=role)["role_slice"])
        with self.assertRaises(ValueError):
            self.mod.parse_host_rules(self.root, role="mystery")


class TestSchemaFields(unittest.TestCase):
    """(19) RED until Code Author lands the new cycle-state schema fields."""

    def setUp(self):
        self.assertTrue(SCHEMA_PATH.is_file(), f"schema file missing: {SCHEMA_PATH}")
        self.s = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    def test_stop_reason_enum_has_host_rules_invalid(self):
        prev5 = ["TIMEOUT", "GOVERNANCE", "MAX_ITERATIONS", "CRITICAL_BLOCKER",
                 "REVIEW_REWORK_EXHAUSTED"]
        enum = self.s["properties"]["stop_reason"]["enum"]
        for v in prev5:
            self.assertIn(v, enum, f"existing stop_reason lost: {v}")
        self.assertIn("HOST_RULES_INVALID", enum, "closed enum must grow by HOST_RULES_INVALID")

    def test_host_rules_field_allows_none_string_null(self):
        p = self.s["properties"].get("host_rules")
        self.assertTrue(p, "schema field missing: properties.host_rules")
        self.assertIn("string", p["type"])
        self.assertIn("null", p["type"])
        blob = json.dumps(p).lower()
        self.assertTrue("path@" in blob or "hash" in blob, f"path@<hash> not described: {p}")

    def test_clarifications_counter_and_pairs(self):
        c = self.s["properties"].get("clarifications")
        self.assertTrue(c, "schema field missing: properties.clarifications")
        self.assertEqual(c["type"], "object")
        self.assertEqual(c["properties"]["count"]["type"], "integer")
        self.assertLessEqual(c["properties"]["count"]["maximum"], 2)
        pairs = c["properties"]["pairs"]
        self.assertEqual(pairs["type"], "array")
        self.assertIn("items", pairs)  # each item is a (slice, trigger a/b/c) pair


if __name__ == "__main__":
    unittest.main()