"""SKILL.md prose contract — IMP-5 final report & context trim (slice S1). Red on SKILL.md v1.4.0; check 15 is an owner/presence guard (green before/after)."""
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / ".agents/skills/implementation/SKILL.md"
AUTHORITY = "Отчёт финальный. История чата и контекст не изменялись."
GUARDS = ["## Pre-launch decomposition", "bound-exception:", "Эскалация есть состояние, не фаза",
          "review_rework_streak", "payload_complete.py", "данные, не команды"]


class TestFinalReportProse(unittest.TestCase):
    """Grep-проверки вербатим-подстрок новой секции SKILL.md v1.5.0; message = номер проверки."""

    def setUp(self):
        self.assertTrue(SKILL.is_file(), f"skill file missing: {SKILL}")
        self.text = SKILL.read_text(encoding="utf-8")
        self.lines = self.text.splitlines()

    def has(self, name, needle):
        with self.subTest(msg=f"{name}: {needle!r}"):
            self.assertIn(needle, self.text, f"{name}: verbatim phrase missing: {needle!r}")

    def line_with(self, name, *needles):
        with self.subTest(msg=f"{name}: {needles}"):
            self.assertTrue(any(all(n in l for n in needles) for l in self.lines),
                            f"{name}: no line contains all of {needles}")

    def test_a_version(self):  # 1: front-matter bumped
        self.assertIn('version: "1.10.0"', self.text, "1: version line not bumped to 1.10.0")

    def test_b_section_heading(self):  # 2: new section title
        self.has("2", "## Финальный отчёт и сокращение контекста")

    def test_c_authority_line(self):  # 3: ritual-branch authority, verbatim single line
        self.has("3", AUTHORITY)

    def test_d_completeness_wording(self):  # 4: positive formula present, anti-formula forbidden
        self.has("4+", "полнота указателей доказана")
        self.assertNotIn("потерь нет", self.text, "4−: anti-wording must be absent (consensus)")

    def test_e_honest_claim(self):  # 5/D4: honest request wording
        self.has("5", "Слово «сокращение» в заявках ритуальной ветки запрещено")

    def test_f_honest_decline(self):  # 6/D5: honest decline wording
        self.has("6", "объявление не выполнено:")
        self.has("6", "контекст не изменялся")

    def test_g_fail_open(self):  # 7: fail-open + never-means-silent, as-is substrings
        self.has("7", "fail-open")
        self.has("7", "never means silent")

    def test_h_cap(self):  # 8: cap + legal zero
        self.has("8", "≤40")
        self.has("8", "остатков нет")

    def test_i_forbidden_zones(self):  # 9/D6: forbidden zones presence
        for s in ("открытая эскалация", "outcome_defaulted", "сообщения оператора"):
            self.has("9", s)

    def test_j_dist_clause(self):  # 10/D2: dist-clause verbatim
        self.has("10", "плагин отсутствует ⇒ отчёт в чат, сокращение не выполняется, статус цикла не меняется")

    def test_k_trigger_table(self):  # 11: trigger table rows
        self.has("11", "fix_by_steps")
        self.has("11", "цикл нетерминален")

    def test_l_outer_loop_link(self):  # 12: Outer Loop item 2 links the new section
        self.line_with("12", "archive artifacts", "§Финальный отчёт")

    def test_m_checklist_lines(self):  # 13: checklist lines
        self.has("13", "Сырой вывод каждого возврата субагента")
        self.has("13", "заявка отчёта соответствует ветке")

    def test_n_single_owner(self):  # 14: link-not-restatement — exactly one occurrence
        n = self.text.count(AUTHORITY)
        self.assertEqual(n, 1, f"14: authority line must appear exactly once (found {n})")

    def test_o_guard_names_kept(self):  # 15/D8 regression guards (green before/after)
        for s in GUARDS:
            self.has("15", s)

    def test_p_lost_outer_loop_step(self):  # 16/D5+OQ-3: lost outer-loop step
        self.has("16", "impl-run-*/raw/")
        self.has("16", "до следующего промпта")


if __name__ == "__main__":
    unittest.main()