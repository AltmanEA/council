"""Prose contract for the approval protocol after the norm landed in docs/ (changeset 2).

Covers D2-D5 of sess-v5-operator-approval-protocol after the normative text moved
to docs/spec/documentation-rules/index.md §6.1: the skills keep only message
instances (templates, escalation card order, final report details block) and
one-line links to §6.1, without restating the norm (link-not-restatement).
Stdlib-only; phrase checks run on whitespace-flattened text.
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DECOMP = REPO / ".agents" / "skills" / "decomposition" / "SKILL.md"
IMPL = REPO / ".agents" / "skills" / "implementation" / "SKILL.md"
STD_LINK = "docs/spec/documentation-rules/index.md"


def section(lines, prefix):
    rank = len(prefix) - len(prefix.lstrip("#"))
    start = next(i for i, l in enumerate(lines) if l.startswith(prefix))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("#") and len(lines[i]) - len(lines[i].lstrip("#")) <= rank),
               len(lines))
    return "\n".join(lines[start:end])


class TestApprovalProtocolProse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dtext = DECOMP.read_text(encoding="utf-8")
        cls.itext = IMPL.read_text(encoding="utf-8")
        cls.dlines = cls.dtext.splitlines()
        cls.ilines = cls.itext.splitlines()
        cls.dapproval = " ".join(section(cls.dlines, "## Approval and versions").split())
        cls.cards = " ".join(section(cls.ilines, "#### Operator Cards").split())
        cls.escalation = " ".join(section(cls.ilines, "### Escalation").split())
        cls.final = " ".join(section(cls.ilines, "## Финальный отчёт").split())

    def cards_has(self, needle):
        self.assertIn(needle, self.cards, f"Operator Cards phrase missing: {needle!r}")

    def escalation_has(self, needle):
        self.assertIn(needle, self.escalation, f"§Escalation phrase missing: {needle!r}")

    def final_has(self, needle):
        self.assertIn(needle, self.final, f"final report phrase missing: {needle!r}")

    def dapproval_has(self, needle):
        self.assertIn(needle, self.dapproval, f"decomposition approval phrase missing: {needle!r}")

    def dapproval_lacks(self, needle):
        self.assertNotIn(needle, self.dapproval, f"decomposition restates norm: {needle!r}")

    def cards_lacks(self, needle):
        self.assertNotIn(needle, self.cards, f"Operator Cards restates norm: {needle!r}")

    # --- one-line links to the norm owner (§6.1) ---

    def test_both_skills_link_section_6_1(self):
        for name, text in (("decomposition", self.dtext), ("implementation", self.itext)):
            with self.subTest(skill=name):
                self.assertIn(STD_LINK, text)
                self.assertIn("§6.1", text)
        self.dapproval_has(STD_LINK + "` §6.1")
        self.cards_has(STD_LINK + "` §6.1")
        self.escalation_has(STD_LINK + "` §6.1")
        self.final_has(STD_LINK + "` §6.1")

    def test_skills_declare_link_not_restatement(self):
        self.dapproval_has("(link, not restatement")
        self.cards_has("(link, not restatement)")
        self.escalation_has("(link, not restatement)")
        self.final_has("(link, not restatement)")

    def test_ownership_delegated_to_section_6_1(self):
        self.dapproval_has("instance of the unified decision card owned by")
        self.cards_has("the decision card form and mandatory fields, the main-text stop-list and exceptions, the technical-details block, the closed answer grammar, and the internal fingerprint binding")
        self.cards_has("are owned there")
        self.cards_has("This section owns only the message template instance and the five stop message types")

    # --- the norm itself is not restated in the skills ---

    def test_norm_blocks_removed_from_implementation(self):
        for needle in ("Mandatory fields, in this order",
                       "Stop-list of the main text",
                       "Closed answer grammar (operator response)",
                       "Internal binding of approval without a hash in the answer",
                       "The human confirms the meaning, the machine confirms the bytes",
                       "Fail-closed invalidation",
                       "Silent re-pin is forbidden for every approval object",
                       "Residual risk (named honestly)",
                       "the binding is held by the machine fingerprint",
                       "the machine-confirms-the-bytes"):
            with self.subTest(needle=needle):
                self.cards_lacks(needle)

    def test_norm_blocks_removed_from_decomposition(self):
        for needle in ("ЧТО случилось → ПОЧЕМУ → ЧТО ОТ ВАС → чего мы НЕ делаем",
                       "The card carries the mandatory decision fields",
                       "main text obeys the stop-list of `implementation` §Operator Cards",
                       "Closed answer grammar",
                       "Fail-closed invalidation",
                       "Silent re-pin is forbidden for every approval object",
                       "does not judge the materiality of the change"):
            with self.subTest(needle=needle):
                self.dapproval_lacks(needle)

    # --- instances kept: templates and local mechanics ---

    def test_implementation_keeps_decision_card_template_instance(self):
        self.cards_has("Unified decision card")
        self.cards_has("not a new process, gate, or Approval Card type")
        self.cards_has("КАРТОЧКА РЕШЕНИЯ")
        for field in ("Что решаем / что одобряем:",
                      "Что изменится:",
                      "Что не изменится:",
                      "Обратимо: <да — как откатить | нет — как откатить>",
                      "Что от вас:",
                      "Чего мы НЕ делаем:",
                      "Если содержимое изменится после твоего ответа, одобрение недействительно — я покажу новую карточку.",
                      "Технические подробности (необязательно проверять):"):
            with self.subTest(field=field):
                self.cards_has(field)

    def test_implementation_keeps_carrier_and_five_stop_types(self):
        self.cards_has("Carrier for stop cards: escalation-payload per §Escalation + one line in `clarifications.md`")
        self.cards_has("for decision cards: the existing state carrier")
        self.cards_has("no new storage")
        for stop in ("Stop «битый заголовок»", "Stop «превышение капа»",
                     "Stop «конфликт слоёв»", "Stop «сломанная ссылка»",
                     "Карточка Q5(а) (setup)"):
            with self.subTest(stop=stop):
                self.cards_has(stop)

    def test_implementation_escalation_card_stays_an_instance(self):
        self.escalation_has("instance of the decision card owned by `docs/spec/documentation-rules/index.md` §6.1")
        self.escalation_has("Main text order:")
        self.escalation_has("ЧТО ОТ ВАС: меню с номерами")
        self.escalation_has("фраза-правило об инвалидации")
        self.escalation_has("Технические подробности")
        self.escalation_has("The main card shows only the human stop name; the machine name stays in the technical details block")
        self.escalation_has("Единственный канал эскалации — чат")
        self.assertNotIn("в aside", self.escalation)
        self.assertNotIn('Escalation "<stop name>" for task <run_id> posted', self.itext)
        self.assertNotIn("задача+run_id → СТОП (человеческое имя + machine-имя)", self.itext)

    def test_final_report_links_norm_and_keeps_details_block(self):
        self.final_has("main text of the final report follows `docs/spec/documentation-rules/index.md` §6.1 (link, not restatement)")
        self.final_has("Блок «Технические подробности» (в конце, необязательный для проверки)")
        self.final_has("указатели `путь@sha256` на архивные носители")
        self.final_has("идентификаторы run_id/tier/commit")
        self.final_has("полнота указателей доказана")
        self.assertNotIn("коммит abc1234", self.final)
        self.assertNotIn("and the stop-list of §Operator Cards", self.itext)

    def test_decomposition_keeps_digest_card_template_instance(self):
        self.dapproval_has("**digest approval card** (дайджест-карточка одобрения) of **≤60 lines**")
        self.dapproval_has("КАРТОЧКА ОДОБРЕНИЯ · карта модулей v<N>")
        self.dapproval_has("Что решаем: одобрить карту модулей и контракты")
        self.dapproval_has("Обратимо: да — до старта реализации")
        self.dapproval_has("Технические подробности (необязательно проверять):")
        self.dapproval_has("отпечаток показанной карточки: <card-id> ⇒ <manifest-sha256> / <contracts-sha256>")
        tmpl = self.dapproval.split("```")[1]
        main, _tech = tmpl.split("Технические подробности")
        self.assertNotIn("sha256", main)
        self.assertNotIn("@<", main)

    def test_decomposition_keeps_local_instances_and_links(self):
        self.dapproval_has("**The map approval is reversible until implementation starts**")
        self.dapproval_has("a simple phrase is enough")
        self.dapproval_has("**One changeset — one approve:**")
        self.dapproval_has("**Fingerprint, pair-link, and invalidation follow §6.1:**")
        self.dapproval_has("pair-link «card ⇒ pin»")
        self.dapproval_has("the ban on silent re-pin covers the map, contracts, and each contract-change package")
        self.dapproval_has("**Budget (recommendation, revised by M5):**")
        self.dapproval_has("«Не знаю» on map approval")
        self.dapproval_has("`defer` with `outcome_defaulted`")

    # --- old contradictions removed from both skills ---

    def test_no_old_hash_requirement_in_skills(self):
        for name, text in (("decomposition", self.dtext), ("implementation", self.itext)):
            with self.subTest(skill=name):
                self.assertNotIn("Named approve names the object, version, and hashes", text)
                self.assertNotIn("одобрить карту модулей v1: манифест", text)
                self.assertNotIn("A bare \"да\" is not a named approve", text)


DOC_SKILL = REPO / ".agents" / "skills" / "documentation" / "SKILL.md"


class TestDocumentationSkillClosedGrammar(unittest.TestCase):
    """VA3: the documentation skill speaks the single closed answer grammar.

    The grammar itself is owned by docs/spec/documentation-rules/index.md §6.1;
    the documentation skill carries the documentation-path instance and links
    the owner. The legacy approve wording may appear only as the documented
    dual-lexicon transition note (it is removed from skill prose after the
    pilot).
    """

    @classmethod
    def setUpClass(cls):
        full = DOC_SKILL.read_text(encoding="utf-8")
        start = full.find("### Step-(5) Approve")
        assert start >= 0, "documentation SKILL.md must keep Step-(5) Approve"
        after = full[start:]
        nxt = after.find("\n### ", 1)
        cls.section = " ".join((after[:nxt] if nxt >= 0 else after).split())

    def test_links_closed_answer_grammar_owner(self):
        self.assertIn(STD_LINK + "` §6.1", self.section)

    def test_names_all_closed_grammar_tokens(self):
        for token in ("`одобрено`", "`одобрено: <noun phrase>`", "`вариант N`",
                      "`defer`", "`непонятно`"):
            with self.subTest(token=token):
                self.assertIn(token, self.section)

    def test_no_hashes_or_paths_in_operator_answer(self):
        self.assertIn("no hashes or paths in the operator", self.section)

    def test_legacy_approve_wording_removed_after_pilot(self):
        """VA3 post-pilot: the legacy approve wording is removed from skill prose."""
        low = self.section.lower()
        self.assertNotIn("dual-lexicon transition", low)
        self.assertNotIn("legacy `approve`", self.section)
        self.assertNotIn("`approve: <object>`", self.section)

    def test_old_normative_wording_removed(self):
        self.assertNotIn("A bare `approve` approves", self.section)
        self.assertNotIn("requires `approve: <noun phrase>`", self.section)
        self.assertNotIn("without an `approve` reply", self.section)


if __name__ == "__main__":
    unittest.main()
