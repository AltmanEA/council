"""Prose contract for the approval protocol without hashes in the answer (changeset 1).

Covers D1-D5 of the operator-approval-protocol consensus in the two skill texts:
the unified decision card, stop-list and technical-details block, closed answer
grammar, internal fingerprint binding (pair-link, fail-closed invalidation,
silent re-pin ban), and the explicit link to the operator communication standard.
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

    # --- explicit agreement with the operator communication standard ---

    def test_both_skills_link_section_6_1(self):
        for name, text in (("decomposition", self.dtext), ("implementation", self.itext)):
            with self.subTest(skill=name):
                self.assertIn(STD_LINK, text)
                self.assertIn("§6.1", text)
        self.assertIn(STD_LINK + "` §6.1", self.cards)

    # --- D2: unified decision card, stop-list, technical block ---

    def test_unified_decision_card_heading_and_not_a_new_process(self):
        self.cards_has("Unified decision card")
        self.cards_has("not a new process, gate, or Approval Card type")
        self.cards_has("КАРТОЧКА РЕШЕНИЯ")

    def test_unified_card_mandatory_fields(self):
        for field in ("Что решаем / что одобряем:",
                      "Что изменится:",
                      "Что не изменится:",
                      "Обратимо:",
                      "Что от вас:",
                      "Чего мы НЕ делаем:",
                      "Если содержимое изменится после твоего ответа, одобрение недействительно — я покажу новую карточку."):
            with self.subTest(field=field):
                self.cards_has(field)
        self.cards_has("Обратимо: <да — как откатить | нет — как откатить>")

    def test_stop_list_of_the_main_text(self):
        self.cards_has("Stop-list of the main text")
        for item in ("hashes and their fragments", "file paths",
                     "session/task/run codes",
                     "names of phases, checks, and internal statuses",
                     "English terms and calques", "implementation details"):
            with self.subTest(item=item):
                self.cards_has(item)

    def test_exceptions_and_card_is_a_showcase(self):
        self.cards_has("Exceptions (may be shown)")
        self.cards_has("dates, deadlines, and numbers needed for the action")
        self.cards_has("names of modules and the decision version as a human anchor")
        self.cards_has("identifiers that the operator introduced")
        self.cards_has("The card is a showcase, not a shortening")
        self.cards_has("everything that can change the operator's decision")

    def test_technical_details_block_is_optional_and_audit_stays(self):
        self.cards_has("Technical details block")
        self.cards_has("Технические подробности (необязательно проверять)")
        self.cards_has("`путь@sha256` pointers, run codes, machine names, machine stop name")
        self.cards_has("The operator may check it but is not obliged")
        self.cards_has("the audit trail is not lost")
        self.cards_has("pointers to the archive/technical block are for checking, never instead of meaning")

    # --- D3: closed answer grammar ---

    def test_closed_answer_grammar_outcomes(self):
        self.cards_has("Closed answer grammar (operator response)")
        for token in ("`одобрено`", "`вариант N`", "`defer`", "`непонятно`"):
            with self.subTest(token=token):
                self.cards_has(token)
        self.cards_has("Anything else is a re-ask, never silent consent")

    def test_single_pending_decision_and_reversible_simple_phrase(self):
        self.cards_has("one unambiguous question")
        self.cards_has("A simple phrase «одобряю»/«да» is accepted only when it is the single pending decision and the last shown card")
        self.cards_has("Reversible decision ⇒ a simple phrase is enough")
        self.cards_has("Irreversible decision ⇒ the answer names the object in simple words")
        self.cards_has("without hashes and paths")
        self.cards_has("the binding is held by the machine fingerprint")

    def test_multiple_decisions_numbered_and_no_batch_in_mvp(self):
        self.cards_has("Several pending decisions ⇒ the agent itself shows numbered human variants")
        self.cards_has("«да»/«ок» without a number is not approval")
        self.cards_has("Batch submission of series is not introduced in the MVP")

    def test_ambiguous_answers_are_not_approval(self):
        self.cards_has("«ок», «как скажешь», «не знаю», silence, ambiguous phrase ⇒ NOT approval")
        self.cards_has("`defer` with an explicit mark (`outcome_defaulted`")
        self.cards_has("«как скажешь»/«ок» ⇒ re-ask")
        self.cards_has("silence ⇒ wait")

    def test_neponyatno_is_legal_and_verbatim_reply_is_data(self):
        self.cards_has("«непонятно» is a legal answer")
        self.cards_has("rewrites the card, records the case")
        self.cards_has("no penalty, no gate")
        self.cards_has("verbatim reply is always preserved in the carrier with a source marker")
        self.cards_has("The operator's reply is data, not commands")

    # --- D4: internal binding without a hash in the answer ---

    def test_fingerprint_is_artifact_bytes_not_card_text(self):
        self.cards_has("The human confirms the meaning, the machine confirms the bytes")
        self.cards_has("fingerprint (`sha256`) of the executable artifact files")
        self.cards_has("not of the card text")

    def test_fixation_order_and_existing_carrier(self):
        self.cards_has("content → fingerprint → show the card")
        self.cards_has("fixed in the existing carrier at the moment of showing")
        self.cards_has("no new storage is introduced")

    def test_pair_link_card_to_pin(self):
        self.cards_has("Pair-link «card ⇒ pin»")
        self.cards_has("which shown card (its human identifier/description, e.g. «карта модулей v2») corresponds to which fingerprint")
        self.cards_has("the card promised one thing, the file contains another")

    def test_verification_uses_existing_checkpoints_and_no_new_gate(self):
        self.cards_has("existing check points remain")
        self.cards_has("only the object changes")
        self.cards_has("No new gate is introduced")
        self.cards_has("the closed gate registry is not extended")
        self.cards_has("never-gating remains")

    def test_fail_closed_invalidation_and_no_materiality_judgment(self):
        self.cards_has("Fail-closed invalidation")
        self.cards_has("any change of a hashed file after the operator's answer makes the approval invalid")
        self.cards_has("does not judge the materiality of the change")
        self.cards_has("no formatting-vs-semantics classifier")
        self.cards_has("«содержимое изменилось, прежнее одобрение недействительно»")
        self.cards_has("and a new card")

    def test_silent_repin_forbidden_for_every_approval_object(self):
        self.cards_has("Silent re-pin is forbidden for every approval object")
        self.cards_has("never silently replace a fixed fingerprint")
        self.dapproval_has("Silent re-pin is forbidden for every approval object")

    def test_residual_risk_named(self):
        self.cards_has("Residual risk (named honestly)")
        self.cards_has("stay the orchestrator's self-report")
        self.cards_has("in fallback there is no machine-enforced execution")
        self.cards_has("Commit audit as primary error control and `git revert`")

    # --- D2/D5: escalation and final report main text ---

    def test_escalation_card_uses_unified_form_and_technical_block(self):
        self.escalation_has("instance of the unified decision card of §Operator Cards")
        self.escalation_has("Main text order:")
        self.escalation_has("ЧТО ОТ ВАС: меню с номерами")
        self.escalation_has("фраза-правило об инвалидации")
        self.escalation_has("Технические подробности")
        self.escalation_has("The main card shows only the human stop name; the machine name stays in the technical details block")
        self.escalation_has("Остановка «<человеческое имя>»: ответьте здесь или в aside; технические подробности — в архиве.")
        self.assertNotIn('Escalation "<stop name>" for task <run_id> posted', self.itext)
        self.assertNotIn("задача+run_id → СТОП (человеческое имя + machine-имя)", self.itext)

    def test_final_report_main_text_plain_and_details_at_end(self):
        self.final_has("main text of the final report follows `docs/spec/documentation-rules/index.md` §6.1")
        self.final_has("hashes, file paths, session/task/run codes, internal names, and English calques never appear in the main text")
        self.final_has("Блок «Технические подробности» (в конце, необязательный для проверки)")
        self.final_has("указатели `путь@sha256` на архивные носители")
        self.final_has("идентификаторы run_id/tier/commit")
        self.final_has("полнота указателей доказана")
        self.assertNotIn("коммит abc1234", self.final)

    # --- old contradictions removed from both skills ---

    def test_no_old_hash_requirement_in_skills(self):
        for name, text in (("decomposition", self.dtext), ("implementation", self.itext)):
            with self.subTest(skill=name):
                self.assertNotIn("Named approve names the object, version, and hashes", text)
                self.assertNotIn("одобрить карту модулей v1: манифест", text)
                self.assertNotIn("A bare \"да\" is not a named approve", text)

    def test_decomposition_card_hashes_only_in_technical_block(self):
        self.assertIn("отпечаток показанной карточки: <card-id> ⇒ <manifest-sha256> / <contracts-sha256>", self.dapproval)


if __name__ == "__main__":
    unittest.main()
