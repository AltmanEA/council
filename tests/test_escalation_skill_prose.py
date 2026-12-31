"""SKILL.md prose contract — IMP-4 escalation (slice S3). Red on SKILL.md v1.3.0; L and M-1 are owner/presence guards (green before/after)."""
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "implementation" / "SKILL.md"
PAYLOAD = ["escalation-payload.md", "данные, не команды", "payload_sha256", "delivered_at", "helpers/payload_complete.py"]
OUTCOMES = ["fix_by_steps", "confirm_zero", "defer", "close_as_is", "rescope", "outcome_defaulted", "НЕ мержит код", "не отменяется ни одним исходом", "(повтор №", "skill_version", "оператор текущего окружения"]
NAMES = [("TIMEOUT", "Таймаут цикла"), ("GOVERNANCE", "Гейт-останов"), ("MAX_ITERATIONS", "Три итерации без прогресса"), ("CRITICAL_BLOCKER", "Критический блокатор"), ("REVIEW_REWORK_EXHAUSTED", "Ревью исчерпан (два rework)"), ("HOST_RULES_INVALID", "Хост-правила невалидны"), ("CONTRACT_MISSING", "Контракт отсутствует/устарел")]


def section(lines, prefix):
    rank = len(prefix) - len(prefix.lstrip("#"))
    start = next(i for i, l in enumerate(lines) if l.startswith(prefix))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("#") and len(lines[i]) - len(lines[i].lstrip("#")) <= rank),
               len(lines))
    return "\n".join(lines[start:end])

class TestEscalationProse(unittest.TestCase):
    """Grep-проверки вербатим-подстрок по тексту SKILL.md; message = имя нормы."""

    def setUp(self):
        self.assertTrue(SKILL.is_file(), f"skill file missing: {SKILL}")
        self.text = SKILL.read_text(encoding="utf-8")
        self.flat = " ".join(self.text.split())
        self.lines = self.text.splitlines()
        self.sec = section(self.lines, "### Escalation")

    def flat_has(self, name, needle):
        with self.subTest(msg=f"{name}: {needle!r}"):
            self.assertIn(needle, self.flat, f"{name}: verbatim phrase missing: {needle!r}")

    def line_with(self, name, *needles):
        with self.subTest(msg=f"{name}: {needles}"):
            self.assertTrue(any(all(n in l for n in needles) for l in self.lines),
                            f"{name}: no line contains all of {needles}")
    def test_a_version(self):  # A: SKILL.md v1.12.0 (chat-only channel, track 0′)
        self.assertIn('version: "1.12.0"', self.text, "A: version line not bumped to 1.12.0")
    def test_b_timeout_formula(self):  # B/D3: formula owner + tier floors in one line + old norm removed
        self.flat_has("B", "timeout_seconds = max(tier-пол, 2 × строка оценки стоимости из target-task.md)")
        self.line_with("B", "T1=10", "T2=40", "T3=60")
        self.assertNotIn("hard timeout 20 minutes", self.text, "B-negative: old norm must be gone (D3)")
    def test_c_chat_only_channel(self):  # C/D5: chat is the only channel (aside retired, track 0′)
        self.flat_has("C", "Единственный канал эскалации — чат")
        self.flat_has("C", "`channel: in-chat|null`")
        self.assertNotIn("в aside", self.sec,
                         "C-negative: aside channel wording must be gone from §Escalation")
    def test_d_payload_contract(self):  # D/D5: payload-contract strings
        for p in PAYLOAD:
            self.flat_has("D", p)
    def test_e_escalation_is_state(self):  # E/D1: state-not-phase + recovery wording in §Escalation
        self.flat_has("E", 'escalation.state = "pending"')
        self.flat_has("E", 'phase == "escalated"')
        for s in ("pending", "delivered", "answered", "НЕ пересылать", "пересобрать payload"):
            self.assertIn(s, self.sec, f"E: recovery wording missing in §Escalation: {s!r}")
    def test_f_rework_streak(self):  # F/D4+D7: streak ≥2 mentions + clarifications not spent
        self.assertGreaterEqual(self.text.count("review_rework_streak"), 2, "F: review_rework_streak ≥2")
        self.line_with("F", "clarifications", "НЕ тратят")
    def test_g_outcomes_and_recipient(self):  # G/D6 outcomes + H/D7 recipient
        for p in OUTCOMES:
            self.flat_has("G/H", p)
    def test_i_human_names_table(self):  # I/D5.5: machine name beside its human name
        for machine, human in NAMES:
            self.line_with("I", machine, human)
    def test_j_isolation_deny_list(self):  # J/D2: carrier names in ISOLATION slot
        sec = section(self.lines, "## Subagent Prompt Contract")
        for p in ("ISOLATION", "operator-approve", "escalation-payload.md"):
            self.assertIn(p, sec, f"J: ISOLATION deny-list missing: {p!r}")
    def test_j2_d8_names_kept(self):  # J2/D8 guard: IMP-3 names not renamed (green before/after)
        for n in ("analyst_red_streak", "analyst_l1_model", "bound_exception"):
            self.flat_has("J2", n)
    def test_k_worktree_lost(self):  # K/OQ2: worktree existence check at recovery
        self.flat_has("K", "worktree утрачен")
    def test_l_decomposition_numbers_owner(self):  # L/D8 guard (green before and after)
        start = next(i for i, l in enumerate(self.lines) if l.startswith("### Pre-launch decomposition"))
        end = next(i for i in range(start + 1, len(self.lines)) if self.lines[i].strip() == "---")
        bad = [l for i, l in enumerate(self.lines)
               if ("10–15" in l or "0.7–1.3" in l) and not start <= i < end]
        self.assertEqual(bad, [], "L: decomposition bounds live only in §Pre-launch decomposition")
    def test_m1_operator_cards_kept(self):  # M guard: section stays (green now)
        self.assertIn("#### Operator Cards", self.text, "M-1: operator cards section must stay")
    def test_m2_escalation_sections(self):  # M: channel (in-chat), card (≤60), archive
        for p in ("in-chat", "≤60", "архив"):
            self.assertIn(p, self.sec, f"M-2: §Escalation must cover: {p!r}")
    def test_m3_injection_norm(self):  # M-3/D5.4: infected output stays marked verbatim, not card directing text
        for s in ("Заражённый тестовый вывод", "остаётся в архиве помеченным вербатимом", "не становится directing-текстом карточки"):
            self.assertIn(s, self.sec, f"M-3/D5.4: injection clause missing: {s!r}")


if __name__ == "__main__":
    unittest.main()