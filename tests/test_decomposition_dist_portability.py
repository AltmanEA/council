"""Dist portability of the implementation-home skills — Council-side part.

The skill-owned portability checks (three-class dist classification, no
hardcoded default path in the skill body or templates, boundary script and
templates work from an installed `.council/skills/` layout, implementation
whitelist is a brief parameter) live in the implementation home
(`council-impl`, `tests/test_decomposition_portability.py`): the text of a
skill and its prose tests live in one home (VB, 2026-12-31).

Covers (Council distribution side):
- the distribution ships the decomposition and implementation skills
  as-is from `vendor/council-impl/` (section `16-implhome`, VB) — never
  from core, never path-remapped;
- the dist prose contract names the as-is / brief-parameter rules.
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _flat(text):
    return " ".join(text.split())


class TestDistShipsSkillAsIs(unittest.TestCase):
    def test_decomposition_is_not_rewritten_by_remap(self):
        build = (REPO / "dist" / "build.sh").read_text(encoding="utf-8")
        # The documentation skill is remapped at document-home staging time
        # (stage_docs_home); the template remap call carries only the AGENTS
        # template.  Decomposition and implementation are never remapped.
        self.assertIn('"$dest/.agents/skills/documentation/SKILL.md"', build)
        self.assertIn("stage_impl_home", build)
        self.assertNotIn(
            'python3 "$SCRIPT_DIR/remap_host_paths.py" \\\n'
            '    "$dest/.agents/skills/implementation', build)
        self.assertNotIn(
            'python3 "$SCRIPT_DIR/remap_host_paths.py" \\\n'
            '    "$dest/.agents/skills/decomposition', build)
        call_start = build.index(
            'python3 "$SCRIPT_DIR/remap_host_paths.py" \\\n'
            '  "$OUT_DIR/$DIST_NAME/templates/AGENTS.md.template"')
        call = build[call_start:call_start + 300]
        self.assertIn("--host-note", call)
        self.assertNotIn("decomposition", call,
                         "decomposition skill ships as-is, never path-remapped")
        self.assertNotIn("implementation", call,
                         "implementation skill ships as-is, never path-remapped")
        self.assertNotIn(".agents/skills/documentation", call)

    def test_skills_ship_via_implhome_section_not_core(self):
        build = (REPO / "dist" / "build.sh").read_text(encoding="utf-8")
        lines = [ln.strip() for ln in build.splitlines()]
        # VB: all three skills are pin-delivered; core ships none of them.
        self.assertNotIn('copy_core ".agents/skills/implementation"', lines)
        self.assertNotIn('copy_core ".agents/skills/decomposition"', lines)
        self.assertNotIn('copy_core ".agents/skills"', lines)
        self.assertNotIn('copy_core ".agents"', lines)
        self.assertIn('"$VENDOR_DIR/council-impl"', build)
        implhome = (REPO / "dist" / "components" / "install.d"
                    / "16-implhome.sh").read_text(encoding="utf-8")
        self.assertIn(".agents/skills/implementation", implhome)
        self.assertIn(".agents/skills/decomposition", implhome)
        self.assertIn('"$TARGET_ABS/.council/skills/$s"', implhome)
        self.assertIn("council_impl_skill_implementation", implhome)
        self.assertIn("council_impl_skill_decomposition", implhome)

    def test_dist_prose_contract_synced(self):
        readme = (REPO / "dist" / "README.md").read_text(encoding="utf-8")
        flat = _flat(readme)
        self.assertIn("decomposition skill", flat)
        self.assertIn("ships **as-is**", flat)
        self.assertIn("brief parameters", flat)
        self.assertIn("no default path is baked into the skill body", flat)


if __name__ == "__main__":
    unittest.main()
