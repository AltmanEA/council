"""SKILL.md prose contract (slice S2, impl-imp3 run 2026-12-25T13-37-14-01).

Verbatim lines must exist in SKILL.md v1.3.0 (target-task.md п.2–3;
consensus D1–D7). Anti-reversed-TDD: RED baseline on v1.2.0. Stdlib-only.
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / ".agents" / "skills" / "implementation" / "SKILL.md"


class TestSkillProse(unittest.TestCase):
    """One check per test method; phrase checks run on whitespace-flattened
    text so line wrapping inside verbatim blocks cannot break them."""

    def setUp(self):
        self.assertTrue(SKILL.is_file(), f"skill file missing: {SKILL}")
        self.text = SKILL.read_text(encoding="utf-8")
        self.flat = " ".join(self.text.split())

    def assert_flat(self, needle):
        self.assertIn(needle, self.flat, f"verbatim phrase missing: {needle!r}")

    def test_owner_section_heading(self):  # (1)
        self.assert_flat("### Pre-launch decomposition")

    def test_cycle_cost_line(self):  # (2)
        self.assert_flat("Оценка цикла: ~N вызовов (light ×K, primary ×M), ≈T мин.")

    def test_slice_plan_table_header(self):  # (3)
        self.assert_flat("| срез | единица поведения | файлы | оценка строк | модель |")

    def test_council_numbers(self):  # (4)
        for n in ("10–15", "0.7–1.3", "2×"):
            self.assertIn(n, self.text, f"number missing: {n}")

    def test_bound_exception_template(self):  # (5)
        self.assert_flat("bound-exception: <вызов> · <файлы> · "
                         "ожидаемый объём · оператор approved <дата>")

    def test_l1_attestation_line(self):  # (6)
        self.assert_flat("L1 ran on <model>; switch trigger: "
                         "<first-red|stalled|second-red>")

    def test_isolation_inline_canon(self):  # (7)
        for p in ("read ONLY the inputs explicitly enumerated",
                  "code of the current", "working environment",
                  "Reading or writing outside",
                  "Council paths must never appear in the role's working artifacts"):
            self.assert_flat(p)

    def test_config_names_light_model_source(self):  # (8)
        self.assert_flat("council.local.yaml")
        self.assert_flat("unconfirmed")
        sent = [s for s in self.flat.split(".") if "silent fallback" in s]
        self.assertTrue(sent and all("forbidden" in s for s in sent),
                        f"'silent fallback' must appear in a prohibition wording: {sent}")

    def test_red_run_definition(self):  # (9)
        self.assert_flat("Level 0 (the deterministic script checks) returned fail")

    def test_overview_hybrid_exception(self):  # (10)
        self.assert_flat("except Analyst Level 1")

    def test_pipeline_parallelism_wording(self):  # (11)
        self.assert_flat("sequential by data dependencies")
        self.assertNotIn("never parallel", self.text,
                         "v1.2.0's 'never parallel' must be replaced (D6)")

    def test_boundary_numbers_single_owner(self):  # (12)
        bad = [l for l in self.text.splitlines()
               if "100" in l and "Pre-launch decomposition" not in l]
        self.assertEqual(bad, [],
                         "line-bound '100' may live only in the owner section / "
                         f"its reference lines; offenders: {bad}")

    def test_hybrid_state_fields(self):  # (13)
        for f in ("analyst_red_streak", "analyst_l1_model"):
            self.assertIn(f, self.text, f"state field missing: {f}")

    def test_bound_exception_mirrored_in_state(self):  # (14)
        self.assertIn("bound_exception", self.text)


if __name__ == "__main__":
    unittest.main()