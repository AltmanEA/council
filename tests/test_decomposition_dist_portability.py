"""Dist portability of the decomposition layer (WIP item 8, D5).

Red baseline: the decomposition skill has no three-class dist classification
and still names `decomposition/` as a default artifact directory; the
implementation Pre-gate hardcodes council-dev default-whitelist paths.

Covers:
- three classes (as-is / brief parameter / council-dev-specific) documented;
- no hardcoded default path in the decomposition skill body or templates;
- boundary script and templates work from an installed `.council/skills/`
  layout with a brief-parameterized artifact directory;
- implementation whitelist area is a brief parameter, no default patterns;
- dist ships the decomposition skill as-is (no path remap needed).
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DIST_SKILL = REPO / ".agents" / "skills" / "decomposition"
DSKILL = DIST_SKILL / "SKILL.md"
DSKILL_SCRIPT = DIST_SKILL / "helpers" / "boundary_check.py"
DTEMPLATES = DIST_SKILL / "templates"
IMPL_SKILL = REPO / ".agents" / "skills" / "implementation" / "SKILL.md"
IMPL_HELPERS = REPO / ".agents" / "skills" / "implementation" / "helpers"

COUNCIL_DEV_PATHS = re.compile(
    r"(?<![\w./-])(?:archive/sessions|sessions|tools|documenter_service|tests)/")
DIST_SKILL_FILES = (
    "SKILL.md",
    "helpers/boundary_check.py",
    "templates/modules.template.yaml",
    "templates/contracts.template.md",
    "templates/task-graph.template.md",
)


def _flat(text):
    return " ".join(text.split())


def _section(text, heading):
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith(heading))
    rank = len(heading) - len(heading.lstrip("#"))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("#")
                and len(lines[i]) - len(lines[i].lstrip("#")) <= rank), len(lines))
    return "\n".join(lines[start:end])


def _without_dist_section(text):
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("## Dist portability"))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[:start] + lines[end:])


class TestDistClassification(unittest.TestCase):
    def setUp(self):
        self.text = DSKILL.read_text(encoding="utf-8")
        self.sec = _section(self.text, "## Dist portability (D5)")
        self.flat = _flat(self.sec)

    def test_versions_bumped(self):
        self.assertIn('version: "1.7.0"', self.text)
        self.assertIn('version: "1.12.0"', IMPL_SKILL.read_text(encoding="utf-8"))

    def test_three_classes_documented(self):
        self.assertIn("**как есть**", self.flat)
        self.assertIn("**параметр брифа**", self.flat)
        self.assertIn("**council-dev-специфично**", self.flat)

    def test_as_is_class_contents(self):
        self.assertIn("skill text", self.flat)
        self.assertIn("boundary script (paths from the manifest", self.flat)
        self.assertIn("manifest schema", self.flat)

    def test_brief_parameter_class_contents(self):
        for phrase in ("project root", "directory names", "test command",
                       "whitelist area", "artifact directory"):
            self.assertIn(phrase, self.flat, f"brief-parameter class missing {phrase!r}")

    def test_council_dev_specific_class_contents(self):
        self.assertIn(
            "`sessions/`, `archive/sessions/`, `tools/`, `documenter_service/`, "
            "`tests/` as default whitelist", self.flat)

    def test_no_default_path_statement(self):
        self.assertIn("No default path is hardcoded in this skill body", self.flat)
        self.assertIn("brief, the manifest, or CLI arguments", self.flat)


class TestNoHardcodedDefaultPathInSkillBody(unittest.TestCase):
    def setUp(self):
        self.text = DSKILL.read_text(encoding="utf-8")
        self.body_outside_dist = _without_dist_section(self.text)

    def test_no_literal_decomposition_dir_in_body(self):
        self.assertNotIn("decomposition/", self.body_outside_dist,
                         "default `decomposition/` path must not be baked into the body")

    def test_no_council_dev_paths_in_body(self):
        hits = COUNCIL_DEV_PATHS.findall(self.body_outside_dist)
        self.assertEqual(hits, [], f"council-dev paths in decomposition body: {hits}")

    def test_templates_use_placeholder_not_default(self):
        for p in sorted(DTEMPLATES.iterdir()):
            if not p.is_file():
                continue
            t = p.read_text(encoding="utf-8")
            self.assertNotIn("decomposition/", t, f"{p.name}: default dir literal")
            self.assertEqual(COUNCIL_DEV_PATHS.findall(t), [],
                             f"{p.name}: council-dev path literal")
        manifest_tmpl = (DTEMPLATES / "modules.template.yaml").read_text(encoding="utf-8")
        self.assertIn("<decomposition-dir>/modules.yaml", manifest_tmpl)

    def test_boundary_script_has_no_project_path_defaults(self):
        script = DSKILL_SCRIPT.read_text(encoding="utf-8")
        self.assertEqual(COUNCIL_DEV_PATHS.findall(script), [])
        self.assertNotIn("decomposition/", script)
        self.assertIn("Paths come from the manifest and CLI arguments", script)


class TestInstalledSkillWithBriefParameters(unittest.TestCase):
    """Skill installed under .council/skills/ with a custom artifact directory."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.host = Path(tmp.name) / "host"
        self.host.mkdir()
        self.skill = self.host / ".council" / "skills" / "decomposition"
        shutil.copytree(DIST_SKILL, self.skill)
        for rel in DIST_SKILL_FILES:
            self.assertTrue((self.skill / rel).is_file(),
                            f"installed skill missing {rel}")
        self.art = "design-map"  # brief parameter, not the historical default
        art_dir = self.host / self.art
        art_dir.mkdir()
        # Arbitrary project layout: no tools/, tests/, sessions/.
        for rel in ("src/alpha/api.py", "src/beta/api.py",
                    "specs/alpha/test_alpha.py", "specs/beta/test_beta.py"):
            p = self.host / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# placeholder\n", encoding="utf-8")
        self.manifest = art_dir / "modules.yaml"
        self.manifest.write_text(
            "shared_paths: []\n"
            "modules:\n"
            "  - id: alpha\n"
            "    responsibility: alpha service\n"
            "    facade: src/alpha/api.py\n"
            "    code_paths:\n"
            "      - src/alpha/\n"
            "    test_paths:\n"
            "      - specs/alpha/\n"
            "    depends_on: []\n"
            f"    contract: {self.art}/contracts.md#alpha\n"
            "  - id: beta\n"
            "    responsibility: beta service\n"
            "    facade: src/beta/api.py\n"
            "    code_paths:\n"
            "      - src/beta/\n"
            "    test_paths:\n"
            "      - specs/beta/\n"
            "    depends_on:\n"
            "      - alpha\n"
            f"    contract: {self.art}/contracts.md#beta\n",
            encoding="utf-8")
        (art_dir / "contracts.md").write_text(
            "# Module contracts\n\n## alpha\n\n- a\n\n## beta\n\n- b\n",
            encoding="utf-8")

    def _run(self, *args):
        return subprocess.run(
            [sys.executable, str(self.skill / "helpers" / "boundary_check.py"), *args],
            capture_output=True, text=True, cwd=str(self.host))

    def test_check_uses_brief_parameterized_paths(self):
        before = sorted(p.relative_to(self.host).as_posix()
                        for p in self.host.rglob("*"))
        res = self._run("check", "--root", str(self.host),
                        "--manifest", str(self.manifest))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout.strip())
        self.assertTrue(payload["ok"], payload)
        after = sorted(p.relative_to(self.host).as_posix()
                       for p in self.host.rglob("*"))
        self.assertEqual(before, after, "boundary check must be read-only")

    def test_contract_pin_with_brief_parameterized_path(self):
        digest = hashlib.sha256(
            (self.host / self.art / "contracts.md").read_bytes()).hexdigest()
        task = self.host / "task.md"
        task.write_text(
            f"# Task\n\nmodule: alpha\ncontract: {self.art}/contracts.md@{digest}\n",
            encoding="utf-8")
        res = self._run("contract", "--root", str(self.host), "--task", str(task))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue(json.loads(res.stdout.strip())["ok"])


class TestImplementationWhitelistIsBriefParameter(unittest.TestCase):
    def setUp(self):
        self.text = IMPL_SKILL.read_text(encoding="utf-8")
        lines = self.text.splitlines()
        self.step3 = next(l for l in lines
                          if l.startswith("3. Confirm the target areas"))

    def test_pre_gate_whitelist_area_is_brief_parameter(self):
        flat = _flat(self.step3)
        self.assertIn("whitelist patterns are a **brief parameter**", flat)
        self.assertIn("never hardcoded default paths in this skill", flat)
        self.assertIn("**sole** file-rights mechanism", flat)
        self.assertIn("no second gate", flat)

    def test_pre_gate_step3_has_no_council_dev_default_whitelist(self):
        self.assertNotIn("new files** under `tools/`", self.step3)
        self.assertNotIn("`documenter_service/`", self.step3)
        self.assertNotIn("`tests/`", self.step3)

    def test_whitelist_default_file_has_no_pattern_defaults(self):
        text = (IMPL_HELPERS / "whitelist.default").read_text(encoding="utf-8")
        patterns = [l.strip() for l in text.splitlines()
                    if l.strip() and not l.strip().startswith("#")]
        self.assertEqual(patterns, [], f"default whitelist patterns baked: {patterns}")
        for banned in ("tools/*", "documenter_service/*", "tests/test_*.py",
                       ".agents/skills/selector/*"):
            self.assertNotIn(banned, text)


class TestDistShipsSkillAsIs(unittest.TestCase):
    def test_decomposition_is_not_rewritten_by_remap(self):
        build = (REPO / "dist" / "build.sh").read_text(encoding="utf-8")
        # The documentation skill is remapped at document-home staging time
        # (stage_docs_home); the template remap call carries only the AGENTS
        # template.  Decomposition is never remapped.
        self.assertIn('"$dest/.agents/skills/documentation/SKILL.md"', build)
        call_start = build.index(
            'python3 "$SCRIPT_DIR/remap_host_paths.py" \\\n'
            '  "$OUT_DIR/$DIST_NAME/templates/AGENTS.md.template"')
        call = build[call_start:call_start + 300]
        self.assertIn("--host-note", call)
        self.assertNotIn("decomposition", call,
                         "decomposition skill ships as-is, never path-remapped")
        self.assertNotIn(".agents/skills/documentation", call)

    def test_skill_relative_references_exist(self):
        text = DSKILL.read_text(encoding="utf-8")
        refs = set(re.findall(
            r"`((?:helpers|templates)/[A-Za-z0-9_.-]+)`", text))
        self.assertTrue(refs, "expected skill-relative helper/template references")
        for ref in refs:
            self.assertTrue((DIST_SKILL / ref).is_file(),
                            f"skill-relative reference missing: {ref}")

    def test_build_and_install_ship_council_skills_from_core(self):
        build = (REPO / "dist" / "build.sh").read_text(encoding="utf-8")
        lines = [ln.strip() for ln in build.splitlines()]
        # Council core ships implementation + decomposition only; the
        # documentation skill moved to the document home (VA1) and arrives via
        # the 15-docshome section from vendor/council-docs/.
        self.assertIn('copy_core ".agents/skills/implementation"', lines)
        self.assertIn('copy_core ".agents/skills/decomposition"', lines)
        self.assertNotIn('copy_core ".agents"', lines)
        section = (REPO / "dist" / "components" / "install.d"
                   / "10-council.sh").read_text(encoding="utf-8")
        self.assertIn('"$TARGET_ABS/.council/.agents/skills"', section)
        self.assertIn('"$TARGET_ABS/.council/skills"', section)
        docshome = (REPO / "dist" / "components" / "install.d"
                    / "15-docshome.sh").read_text(encoding="utf-8")
        self.assertIn(".agents/skills/documentation", docshome)
        self.assertIn('"$TARGET_ABS/.council/skills/documentation"', docshome)

    def test_dist_prose_contract_synced(self):
        readme = (REPO / "dist" / "README.md").read_text(encoding="utf-8")
        flat = _flat(readme)
        self.assertIn("decomposition skill", flat)
        self.assertIn("ships **as-is**", flat)
        self.assertIn("brief parameters", flat)
        self.assertIn("no default path is baked into the skill body", flat)


if __name__ == "__main__":
    unittest.main()
