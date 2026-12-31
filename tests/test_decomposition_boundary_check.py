"""Boundary script contract for the decomposition layer (WIP item 4, D3-D4).

Red baseline: `.agents/skills/decomposition/helpers/boundary_check.py` absent.
Covers: AST import checks (facade-only cross-module imports, declared DAG edges),
DAG cycles/self/unknown edges, manifest path/ownership rules, contract section
references, dynamic-import grep ban, changed-path ownership (explicit + git
worktree), and `contract: <path>@<sha256>` pin verification. Stdlib-only test
harness; fixtures are throwaway projects in TemporaryDirectory.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO / ".agents" / "skills" / "decomposition"
SCRIPT = SKILL_DIR / "helpers" / "boundary_check.py"
SKILL = SKILL_DIR / "SKILL.md"


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def module_yaml(mid, facade, code, tests, deps=(), contract=None, extra=""):
    dep_list = ", ".join(f'"{d}"' for d in deps)
    lines = [
        f'  - id: {json.dumps(mid)}',
        f'    responsibility: {json.dumps("test module " + mid)}',
        f'    facade: {json.dumps(facade)}',
        "    code_paths:",
        *[f'      - {json.dumps(p)}' for p in code],
        "    test_paths:",
        *[f'      - {json.dumps(p)}' for p in tests],
        f"    depends_on: [{dep_list}]",
        f'    contract: {json.dumps(contract or ("decomposition/contracts.md#" + mid))}',
    ]
    if extra:
        lines.append(extra)
    return "\n".join(lines)


def valid_manifest(extra_modules="", shared="shared/"):
    mods = "\n".join([
        module_yaml("alpha", "pkg/alpha/facade.py", ["pkg/alpha/"], ["tests/alpha/"], ["beta"]),
        module_yaml("beta", "pkg/beta/facade.py", ["pkg/beta/"], ["tests/beta/"]),
    ])
    return f"shared_paths: [{json.dumps(shared)}]\n\nmodules:\n{mods}{extra_modules}\n"


class BoundaryFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.write("decomposition/modules.yaml", valid_manifest())
        self.write("decomposition/contracts.md",
                   "# Contracts\n\n## alpha\n\n### Signatures\n- f() -> int\n\n## beta\n\n### Signatures\n- g() -> int\n")
        self.write("pkg/alpha/facade.py", "def f():\n    return 1\n")
        self.write("pkg/alpha/internal.py", "X = 1\n")
        self.write("pkg/alpha/use_beta.py", "from pkg.beta.facade import g\n\ndef h():\n    return g()\n")
        self.write("pkg/beta/facade.py", "def g():\n    return 2\n")
        self.write("pkg/beta/internal.py", "Y = 2\n")
        self.write("tests/alpha/test_a.py", "from pkg.alpha.facade import f\n")
        self.write("tests/beta/test_b.py", "from pkg.beta.facade import g\n")
        self.write("shared/util.py", "VALUE = 0\n")

    def write(self, rel, content):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        return path

    def run_cli(self, *args, expect_json=True):
        res = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                             capture_output=True, text=True, cwd=str(self.root))
        if not expect_json:
            return res, None
        lines = res.stdout.strip().splitlines()
        self.assertEqual(len(lines), 1, f"expected one JSON line, got stdout={res.stdout!r} stderr={res.stderr!r}")
        return res, json.loads(lines[0])

    def check(self):
        return self.run_cli("check", "--root", self.root,
                            "--manifest", self.root / "decomposition" / "modules.yaml")

    def ownership(self, module="alpha", *changed):
        args = ["ownership", "--root", self.root,
                "--manifest", self.root / "decomposition" / "modules.yaml",
                "--module", module]
        for item in changed:
            args += ["--changed", item]
        return self.run_cli(*args)

    def contract(self, task_text):
        task = self.write("target-task.md", task_text)
        return self.run_cli("contract", "--root", self.root, "--task", task)


class TestBoundaryCheck(BoundaryFixture):
    def test_script_exists_and_usage_is_json_exit_2(self):
        self.assertTrue(SCRIPT.is_file(), f"script missing: {SCRIPT}")
        res, data = self.run_cli()
        self.assertEqual(res.returncode, 2)
        self.assertIn("error", data)
        self.assertFalse(data["ok"])

    def test_valid_project_passes(self):
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"], data["violations"]), (0, True, []), res.stdout)

    def test_check_is_deterministic(self):
        r1, d1 = self.check()
        r2, d2 = self.check()
        self.assertEqual((r1.returncode, d1), (r2.returncode, d2))

    def test_non_facade_import_plain_blocked(self):
        self.write("pkg/alpha/bad.py", "import pkg.beta.internal\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("import-non-facade" in v and "pkg/alpha/bad.py" in v for v in data["violations"]), data)

    def test_non_facade_from_import_submodule_blocked(self):
        self.write("pkg/alpha/bad.py", "from pkg.beta import internal\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("import-non-facade" in v for v in data["violations"]), data)

    def test_non_facade_import_package_init_blocked(self):
        self.write("pkg/beta/__init__.py", "Z = 3\n")
        self.write("pkg/alpha/bad.py", "import pkg.beta\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("import-non-facade" in v for v in data["violations"]), data)

    def test_facade_import_without_declared_edge_blocked(self):
        self.write("pkg/alpha/bad.py", "from pkg.beta.facade import g\n")
        manifest = self.root / "decomposition" / "modules.yaml"
        manifest.write_text(valid_manifest().replace("depends_on: [\"beta\"]", "depends_on: []"),
                            encoding="utf-8")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("import-forbidden-edge" in v for v in data["violations"]), data)

    def test_relative_import_rules(self):
        self.write("pkg/alpha/rel_ok.py", "from ..beta.facade import g\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (0, True), data)
        self.write("pkg/alpha/rel_bad.py", "from ..beta import internal\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("import-non-facade" in v and "rel_bad.py" in v for v in data["violations"]), data)

    def test_own_internal_and_shared_imports_allowed(self):
        self.write("pkg/alpha/own.py", "from pkg.alpha import internal\nfrom shared import util\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (0, True), data)

    def test_ast_ignores_import_text_in_strings_and_comments(self):
        self.write("pkg/alpha/text.py",
                   'TEXT = "import pkg.beta.internal"\n# from pkg.beta import internal\n')
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (0, True), data)

    def test_import_in_owned_test_file_checked(self):
        self.write("tests/alpha/test_bad.py", "from pkg.beta import internal\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("import-non-facade" in v and "tests/alpha/test_bad.py" in v
                            for v in data["violations"]), data)

    def test_ast_parse_error_is_violation(self):
        self.write("pkg/alpha/broken.py", "def broken(:\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("ast-parse-error" in v and "broken.py" in v for v in data["violations"]), data)

    def test_dag_cycle_detected(self):
        manifest = self.root / "decomposition" / "modules.yaml"
        manifest.write_text(valid_manifest().replace("depends_on: []", "depends_on: [\"alpha\"]"),
                            encoding="utf-8")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("dag-cycle" in v for v in data["violations"]), data)

    def test_dag_self_and_unknown_dependency_detected(self):
        manifest = self.root / "decomposition" / "modules.yaml"
        manifest.write_text(valid_manifest().replace("depends_on: [\"beta\"]",
                                                     "depends_on: [\"alpha\", \"ghost\"]"),
                            encoding="utf-8")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        joined = "\n".join(data["violations"])
        self.assertIn("dag-self-dependency", joined)
        self.assertIn("dag-unknown-dependency", joined)

    def test_manifest_duplicate_id_and_overlap_and_facade_rules(self):
        bad = "\n".join([
            "shared_paths: []",
            "modules:",
            module_yaml("alpha", "pkg/alpha/facade.py", ["pkg/alpha/"], ["tests/alpha/"], []),
            module_yaml("beta", "pkg/beta/facade.py", ["pkg/beta/"], ["tests/beta/"], []),
            module_yaml("beta", "pkg/alpha/other/facade.py", ["pkg/alpha/other/"], ["tests/alpha/other/"], []),
        ])
        manifest = self.root / "decomposition" / "modules.yaml"
        manifest.write_text(bad + "\n", encoding="utf-8")
        res, data = self.check()
        joined = "\n".join(data["violations"])
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertIn("manifest-duplicate-id", joined)
        self.assertIn("path-overlap", joined)

        bad_facade = "\n".join([
            "shared_paths: []",
            "modules:",
            module_yaml("alpha", "outside/facade.py", ["pkg/alpha/"], ["tests/alpha/"], []),
        ])
        manifest.write_text(bad_facade + "\n", encoding="utf-8")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("facade-outside-code-paths" in v for v in data["violations"]), data)

    def test_invalid_manifest_paths_rejected(self):
        for bad_path in ("/abs/a.py", "C:/abs/a.py", "pkg\\alpha\\", "../escape/", "pkg//alpha/"):
            with self.subTest(path=bad_path):
                manifest = self.root / "decomposition" / "modules.yaml"
                manifest.write_text(
                    "shared_paths: []\nmodules:\n"
                    + module_yaml("alpha", "pkg/alpha/facade.py", [bad_path], ["tests/alpha/"], [])
                    + "\n", encoding="utf-8")
                res, data = self.check()
                self.assertEqual((res.returncode, data["ok"]), (1, False), data)
                self.assertTrue(any("invalid-path" in v for v in data["violations"]), data)

    def test_empty_code_or_test_paths_rejected(self):
        manifest = self.root / "decomposition" / "modules.yaml"
        manifest.write_text(
            "shared_paths: []\nmodules:\n"
            "  - id: \"alpha\"\n"
            "    responsibility: \"x\"\n"
            "    facade: \"pkg/alpha/facade.py\"\n"
            "    code_paths: []\n"
            "    test_paths: []\n"
            "    depends_on: []\n"
            "    contract: \"decomposition/contracts.md#alpha\"\n",
            encoding="utf-8")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        joined = "\n".join(data["violations"])
        self.assertIn("manifest-field", joined)

    def test_contract_file_or_section_missing(self):
        manifest = self.root / "decomposition" / "modules.yaml"
        manifest.write_text(valid_manifest().replace("decomposition/contracts.md#beta",
                                                     "decomposition/contracts.md#missing"),
                            encoding="utf-8")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("contract-section-missing" in v for v in data["violations"]), data)
        self.write("decomposition/contracts.md", "# Contracts\n\n## beta\n")
        res, data = self.check()
        self.assertTrue(any("contract-section-missing" in v for v in data["violations"]))
        (self.root / "decomposition" / "contracts.md").unlink()
        res, data = self.check()
        self.assertTrue(any("contract-file-missing" in v for v in data["violations"]), data)

    def test_dynamic_import_grep_bans(self):
        cases = {
            "importlib": "import importlib\ndef f():\n    return importlib.import_module('x')\n",
            "__import__": "def f():\n    return __import__('x')\n",
            "exec": "def f():\n    exec('x = 1')\n",
        }
        for token, code in cases.items():
            with self.subTest(token=token):
                path = self.root / "pkg" / "alpha" / ("dyn_" + token.strip("_") + ".py")
                path.write_text(code, encoding="utf-8")
                res, data = self.check()
                self.assertEqual((res.returncode, data["ok"]), (1, False), data)
                self.assertTrue(any("dynamic-import" in v and token in v for v in data["violations"]), data)
                path.unlink()

    def test_dynamic_import_grep_not_fooled_by_identifiers(self):
        self.write("pkg/alpha/names.py", "def execute():\n    return 1\n")
        res, data = self.check()
        self.assertEqual((res.returncode, data["ok"]), (0, True), data)


class TestOwnershipCheck(BoundaryFixture):
    def test_owned_code_and_test_changes_pass(self):
        res, data = self.ownership("alpha", "pkg/alpha/facade.py", "tests/alpha/test_a.py")
        self.assertEqual((res.returncode, data["ok"], data["violations"]), (0, True, []), data)

    def test_outside_ownership_blocked(self):
        cases = ("pkg/beta/facade.py", "shared/util.py", "decomposition/modules.yaml",
                 "decomposition/contracts.md", "README.md", "../escape.py")
        for path in cases:
            with self.subTest(path=path):
                res, data = self.ownership("alpha", path)
                self.assertEqual((res.returncode, data["ok"]), (1, False), data)
                self.assertTrue(any("ownership-outside" in v for v in data["violations"]), data)

    def test_unknown_module_is_finding(self):
        res, data = self.ownership("ghost", "pkg/alpha/facade.py")
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("unknown-module" in v for v in data["violations"]), data)

    def test_no_changed_paths_is_usage_error(self):
        res, data = self.run_cli("ownership", "--root", self.root,
                                 "--manifest", self.root / "decomposition" / "modules.yaml",
                                 "--module", "alpha")
        self.assertEqual(res.returncode, 2)
        self.assertIn("error", data)

    def test_worktree_mode_git_diff_and_untracked(self):
        git = ["git", "-C", str(self.root)]
        for argv in (["init", "-q"], ["config", "user.email", "t@test.invalid"],
                     ["config", "user.name", "Test"], ["add", "-A"],
                     ["commit", "-qm", "baseline"]):
            subprocess.run(git + argv, check=True, capture_output=True, text=True)
        self.write("pkg/alpha/new.py", "OK = 1\n")
        res, data = self.run_cli("ownership", "--root", self.root,
                                 "--manifest", self.root / "decomposition" / "modules.yaml",
                                 "--module", "alpha", "--worktree", self.root)
        self.assertEqual((res.returncode, data["ok"]), (0, True), data)
        self.write("pkg/beta/leak.py", "LEAK = 1\n")
        res, data = self.run_cli("ownership", "--root", self.root,
                                 "--manifest", self.root / "decomposition" / "modules.yaml",
                                 "--module", "alpha", "--worktree", self.root)
        self.assertEqual((res.returncode, data["ok"]), (1, False), data)
        self.assertTrue(any("ownership-outside" in v and "pkg/beta/leak.py" in v
                            for v in data["violations"]), data)


class TestContractPinCheck(BoundaryFixture):
    def setUp(self):
        super().setUp()
        self.contracts = self.root / "decomposition" / "contracts.md"
        self.digest = sha_bytes(self.contracts.read_bytes())

    def test_valid_pin_passes(self):
        res, data = self.contract(
            f"# Task\n\nmodule: alpha\ncontract: decomposition/contracts.md@{self.digest}\n")
        self.assertEqual((res.returncode, data["ok"], data["violations"]), (0, True, []), data)

    def test_bullet_prefixed_pin_passes(self):
        res, data = self.contract(
            f"- contract: decomposition/contracts.md@{self.digest}\n")
        self.assertEqual((res.returncode, data["ok"]), (0, True), data)

    def test_mismatch_is_stop_finding(self):
        res, data = self.contract("contract: decomposition/contracts.md@" + "0" * 64 + "\n")
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("contract-pin-mismatch" in v for v in data["violations"]), data)

    def test_missing_file_and_missing_field_and_malformed(self):
        res, data = self.contract("contract: decomposition/ghost.md@" + "a" * 64 + "\n")
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("contract-pin-missing" in v for v in data["violations"]), data)

        res, data = self.contract("# Task without pin\n")
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("contract-pin-field-missing" in v for v in data["violations"]), data)

        res, data = self.contract("contract: decomposition/contracts.md\n")
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("contract-pin-field-malformed" in v for v in data["violations"]), data)

    def test_path_escape_rejected(self):
        res, data = self.contract("contract: ../outside.md@" + "a" * 64 + "\n")
        self.assertEqual((res.returncode, data["ok"]), (1, False))
        self.assertTrue(any("contract-pin-invalid-path" in v for v in data["violations"]), data)


class TestBoundaryScriptProse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SKILL.read_text(encoding="utf-8")
        cls.flat = " ".join(cls.text.split())

    def assert_flat(self, needle):
        self.assertIn(needle, self.flat, f"verbatim phrase missing: {needle!r}")

    def test_skill_version_bumped(self):  # (1)
        self.assertIn('version: "1.6.0"', self.text)

    def test_boundary_section_documents_script_and_subcommands(self):  # (2)
        self.assert_flat("## Boundary script (D3–D4)")
        self.assert_flat("`helpers/boundary_check.py`")
        self.assert_flat("`check --root <project-root> --manifest <path/to/modules.yaml>`")
        self.assert_flat("`ownership --root <project-root> --manifest <path/to/modules.yaml> --module <id> (--worktree <dir> | --changed <path>...)`")
        self.assert_flat("`contract --root <project-root> --task <target-task.md>`")

    def test_boundary_section_checks_and_exit_codes(self):  # (3)
        self.assert_flat("AST import check")
        self.assert_flat("only the facade of another module may be imported")
        self.assert_flat("declared `depends_on` edge")
        self.assert_flat("DAG check")
        self.assert_flat("ownership check")
        self.assert_flat("dynamic-import grep ban")
        self.assert_flat("`importlib`, `__import__`, `exec`")
        self.assert_flat("`contract: <path>@<sha256>`")
        self.assert_flat("same command runs at the Pre-gate and before merge")
        self.assert_flat("mismatch is a stop, never a silent re-pin")
        self.assert_flat("exit 0 pass, 1 boundary violation, 2 usage or I/O error")
        self.assert_flat("one JSON line")

    def test_boundary_section_no_hardcoded_paths_and_link_not_restatement(self):  # (4)
        self.assert_flat("paths come from the manifest and CLI arguments; no project path is hardcoded")
        self.assert_flat("Running the script at the Pre-gate and before merge is owned by `implementation`")
        self.assert_flat("copy-paste, subprocess bypass, and monkey-patching remain named residual risks (D4)")


if __name__ == "__main__":
    unittest.main()
