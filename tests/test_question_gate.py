#!/usr/bin/env python3
"""Tests for the question-gate core: evaluate_question(contract).

Anti-reversed-TDD: tools/question_gate.py does NOT exist yet.
All tests expect RuntimeError/ModuleNotFoundError/failure on import.
After implementation they must turn green (PASS).

Contract reference: sessions/…/target-task.md §Contract ядра.
"""
import json
import os
import subprocess
import sys
import unittest

# ── sys.path‑preparation (same pattern as test_check_all_review_language.py) ──
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))


def _make_pass_fixture(label_1="Вариант первый", label_2="Вариант второй"):
    """Realistic Russian operator message with PASS expectations."""
    question = (
        f"# Вопрос по архитектуре\n\n"
        f"Какой подход выбрать для обработки входящих запросов?\n\n"
        f"**{label_1}**\n"
        f"pros: Простая реализация, быстро разворачивается.\n"
        f"cons: Не масштабируется при большой нагрузке.\n\n"
        f"**{label_2}**\n"
        f"pros: Отказоустойчивость, горизонтальное масштабирование.\n"
        f"cons: Сложнее в поддержке, требует больше ресурсов.\n\n"
        f"**Термины:**\n"
        f"API — application programming interface, программный интерфейс.\n"
        f"\nЧто требуется от оператора: выбрать вариант для реализации."
    )
    options = [
        {"label": label_1, "pros": "Простая реализация, быстро разворачивается.",
         "cons": "Не масштабируется при большой нагрузке."},
        {"label": label_2, "pros": "Отказоустойчивость, горизонтальное масштабирование.",
         "cons": "Сложнее в поддержке, требует больше ресурсов."},
    ]
    return question, options



# ===================================================================
# T1 — cyrillic-share (check «cyrillic-share»)
# ===================================================================

class TestCyrillicShareCheck(unittest.TestCase):

    def test_pass_russian_majority(self):
        """Русскоязычный текст с >30 % кириллицы → PASS."""
        q, opts = _make_pass_fixture()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertEqual(result["verdict"], "PASS")
        self.assertFalse(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_fail_low_cyrillic_share(self):
        """Преимущественно латиница → FAIL cyrillic-share."""
        q = "Which architecture pattern should we adopt? Options A/B/C?"
        opts = [{"label": "A", "pros": "fast", "cons": "complex"},
                {"label": "B", "pros": "simple", "cons": "slow"}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_boundary_share_exactly_zero_point_three(self):
        """Доля ровно 30/(30+70)=0.30 → PASS (share < 0.30 is FAIL, not ≤)."""
        q = "а" * 30 + "b" * 70
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, [])
        self.assertFalse(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_share_slightly_below_threshold(self):
        """Доля 299/(299+701)=0.299 < 0.30 → FAIL cyrillic-share."""
        q = "а" * 299 + "b" * 701
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, [])
        self.assertTrue(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_empty_non_alpha_letters_treated_as_zeros(self):
        """Только цифры и знаки → cyr+lat == 0 → FAIL cyrillic-share."""
        q = "12345 !!!"
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, [])
        self.assertTrue(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_url_removed_from_share_calculation(self):
        """URL не учитывается в доле кириллицы."""
        url = "https://example.com/path"
        rest = "Простая реализация, быстро разворачивается."
        q = url + " " + rest
        q += "\n\n**Термины:**\nterm definition\n\nЧто требуется от оператора: выбрать вариант."
        opts = [{"label": "A", "pros": "x", "cons": "y"}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "cyrillic-share" for r in result["reasons"]))


# ===================================================================
# T2 — gloss (check «gloss»)
# ===================================================================

class TestGlossCheck(unittest.TestCase):
    """Проверка глоссов через импорт констант из check_all."""

    def _get_constants(self):
        """Return imported const objects from check_all."""
        import check_all  # noqa: E402
        return check_all._REVIEW_T1_RE, check_all._REVIEW_T2_RE

    def test_gloss_greedy_pattern_t1(self):
        """_REVIEW_T1_RE захватывает sess-id и BLG-id."""
        t1, t2 = self._get_constants()
        self.assertIsNotNone(t1.search("sess-doc-redesign"))
        self.assertIsNotNone(t1.search("BLG-sess-doc-foo"))

    def test_gloss_greedy_pattern_t2(self):
        """_REVIEW_T2_RE захватывает акронимы >3 символов."""
        t1, t2 = self._get_constants()
        self.assertIsNotNone(t2.search("HTTP"))     # 4 caps
        self.assertIsNone(t2.search("WAL"))         # 3 caps, below threshold

    def test_gloss_delimiter_set(self):
        """Константа содержит ожидаемые символы разделителей."""
        import check_all  # noqa: E402
        d = check_all._GLOSS_DELIM_SET
        self.assertIn("(", d)                          # chr(40)
        self.assertIn("\uff08", d)                     # U+FF08 fullwidth paren
        self.assertIn("—", d)                          # U+2014 en-dash
        self.assertIn("–", d)                          # U+2013 em-dash
        self.assertIn("-", d)                          # ASCII hyphen
        self.assertIn(":", d)                          # colon
        self.assertIn("[", d)                          # square bracket

    def test_is_gloss_delim_function(self):
        """Функция _is_gloss_delim корректна для примеров."""
        import check_all  # noqa: E402
        self.assertTrue(check_all._is_gloss_delim("("))
        self.assertFalse(check_all._is_gloss_delim("."))

    def test_glossed_token_no_reason(self):
        """Токен с кириллическим пояснением на той же строке → нет причины gloss."""
        q, opts = _make_pass_fixture()
        # уже содержит кириллические пояснения рядом с токенами
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "gloss" for r in result["reasons"]))


# ===================================================================
# T3 — options-pros-cons (check «options-pros-cons»)
# ===================================================================

class TestOptionsProsConsCheck(unittest.TestCase):

    def test_empty_options_list(self):
        """Пустой options → причина options-pros-cons."""
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question("", [])
        self.assertTrue(any(r["check"] == "options-pros-cons" for r in result["reasons"]))

    def test_non_dict_variant(self):
        """Элемент options не dict → причина options-pros-cons."""
        q = "Вопрос"
        opts = ["not a dict"]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "options-pros-cons" for r in result["reasons"]))

    def test_missing_pros_field(self):
        """Ключ 'pros' отсутствует → причина options-pros-cons."""
        q, _ = _make_pass_fixture()
        opts_bad = [{"label": "A"}, {"label": "B", "pros": "ok", "cons": "no"}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts_bad)
        self.assertTrue(any(r["check"] == "options-pros-cons" for r in result["reasons"]))

    def test_pros_whitespace_only(self):
        """pros='   ' → незаполнено → причина."""
        q, _ = _make_pass_fixture()
        opts = [{"label": "A", "pros": "   ", "cons": "nothing"}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "options-pros-cons" for r in result["reasons"]))

    def test_cons_empty_list(self):
        """cons=[] → незаполнено → причина."""
        q, _ = _make_pass_fixture()
        opts = [{"label": "A", "pros": "yes", "cons": []}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "options-pros-cons" for r in result["reasons"]))

    def test_cons_whitespace_string(self):
        """cons=['  '] → пустая строка в списке → незаполнено → причина."""
        q, _ = _make_pass_fixture()
        opts = [{"label": "A", "pros": "yes", "cons": ["  "]}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "options-pros-cons" for r in result["reasons"]))

    def test_none_pros_value(self):
        """pros=None → незаполнено."""
        q, _ = _make_pass_fixture()
        opts = [{"label": "A", "pros": None, "cons": "x"}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "options-pros-cons" for r in result["reasons"]))

    def test_valid_list_cons_filled(self):
        """cons=["a","b"] заполнено → без причины."""
        q, opts = _make_pass_fixture()
        opts[0]["cons"] = ["сложнее в поддержке", "больше ресурсов"]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "options-pros-cons" for r in result["reasons"]))


# ===================================================================
# T4 — terms-block (check «terms-block»)
# ===================================================================

class TestTermsBlockCheck(unittest.TestCase):

    def test_terms_block_present_and_complete(self):
        """Заголовок «Термины» с содержимым → PASS."""
        q, opts = _make_pass_fixture()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "terms-block" for r in result["reasons"]))

    def test_terms_heading_missing(self):
        """Нет заголовка «Термины» → причина terms-block."""
        q, opts = _make_pass_fixture()
        idx = q.find("**Термины:**")
        self.assertGreater(idx, 0)  # verify term heading exists before removal
        q = q[:idx].rstrip() + "\n\nЧто требуется от оператора: выбрать вариант для реализации."
        self.assertNotIn("Термины", q)  # verify removal succeeded
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "terms-block" for r in result["reasons"]))

    def test_terms_block_empty(self):
        """Есть заголовок, но после него нет ни одной непустой строки → причина terms-block."""
        base_q, opts = _make_pass_fixture()
        idx = base_q.find("**Термины:**")
        q = base_q[:idx] + "**Термины:**\n\n   \n  "
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "terms-block" for r in result["reasons"]))

    def test_terms_block_not_final_with_another_heading(self):
        """После «Термины» встречается другой Markdown-заголовок → причина."""
        base_q, opts = _make_pass_fixture()
        q = (base_q + "\n\n## Другой раздел\n\nТекст другого раздела.")
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "terms-block" for r in result["reasons"]))

    def test_bold_terms_heading_works(self):
        """Жирная метка **Термины:** распознаётся как заголовок."""
        q, opts = _make_pass_fixture()
        # заменить ## Термины на **Термины**
        q2 = q.replace("**Термины:**\ndefault", "**Термины**\nterms content")
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q2, opts)
        self.assertFalse(any(r["check"] == "terms-block" for r in result["reasons"]))


# ===================================================================
# T5 — operator-request (check «operator-request»)
# ===================================================================

class TestOperatorRequestCheck(unittest.TestCase):

    def test_operator_request_present(self):
        """Строка «Что требуется от оператора» найдена → PASS."""
        q, opts = _make_pass_fixture()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_operator_request_case_insensitive(self):
        """Разный регистр: «что требуется от оператора» → PASS."""
        q, opts = _make_pass_fixture()
        q = q.replace("Что требуется от оператора", "что требуется от оператора")
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_operator_request_missing(self):
        """Строка отсутствует → причина operator-request."""
        q, opts = _make_pass_fixture()
        q = q.replace("Что требуется от оператора: выбрать вариант для реализации.", "")
        self.assertNotIn("требуется от оператора", q)  # verify replace succeeded
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "operator-request" for r in result["reasons"]))


# ===================================================================
# T6 — TypeError edges
# ===================================================================

class TestTypeErrorEdges(unittest.TestCase):

    def test_question_text_not_str_raises_typeerror(self):
        """question_text=123 → TypeError."""
        from question_gate import evaluate_question  # noqa: E402
        with self.assertRaises(TypeError):
            evaluate_question(123, [])

    def test_options_not_list_raises_typeerror(self):
        """options="string" → TypeError."""
        from question_gate import evaluate_question  # noqa: E402
        with self.assertRaises(TypeError):
            evaluate_question("hello", "not a list")


# ===================================================================
# T7 — Composite-text integration: token in pros
# ===================================================================

class TestCompositeTextIntegration(unittest.TestCase):

    def test_token_in_pros_line_flagged_for_gloss(self):
        """Токен sess-… внутри pros варианта должен флаговаться (композитный текст)."""
        q = "Какую технологию выбрать для системы?"
        opts = [
            {"label": "Вариант A",
             "pros": "Используем sess-auth-fix для авторизации пользователей.",
             "cons": "Нужна дополнительная настройка."},
            {"label": "Вариант B",
             "pros": "Простая архитектура.",
             "cons": "Медленнее работает."},
        ]
        q += "\n\n**Термины:**\ndefault term\n\nЧто требуется от оператора: выбрать."
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "gloss" for r in result["reasons"]))

    def test_token_in_list_pros_flagged_for_gloss(self):
        """Токен в pros-СПИСКЕ варианта → флаговится (композит включает строки pros списка)."""
        q = "Как быть?\n\n**Термины:**\nтермин.\n\nЧто требуется от оператора: ок."
        opts = [{"label": "А", "pros": ["Опора на sess-alpha-gate"], "cons": "дорого"}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "gloss" and "sess-alpha-gate" in r["detail"]
                            for r in result["reasons"]))


# ===================================================================
# T8 — Gloss dedup across call scope
# ===================================================================

class TestGlossDedup(unittest.TestCase):

    def test_gloss_dedup_same_token_different_lines(self):
        """Токен оглоссирован на одной строке → не флаговится повторно в другой."""
        q = ("Как выбрать решение?\n\n**Термины:**\nWALG — журнал записи.\n"
             "Что требуется от оператора: выберите.")
        opts = [
            {"label": "A", "pros": "Использовать WALG.", "cons": "Занимает место."},
        ]
        from question_gate import evaluate_question  # noqa: E402
        # если WALG встретится дважды — один раз оглоссирован → причин быть не должно
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "gloss" for r in result["reasons"]))

    def test_glossed_anywhere_wins_regardless_of_line_order(self):
        """Канон: токен считается оглоссированным, если хотя бы на одной строке прошёл предикат.
        Порядок: НЕоглоссированное ВХОДИТ ПЕРВЫМ, оглоссированное — позже → не флаговится."""
        q = ("Сравниваем WALG с дедупом.\n\n**Термины:**\nWALG — журнал записи изменений.\n\n"
             "Что требуется от оператора: выбрать.")
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, [])
        self.assertFalse(any(r["check"] == "gloss" for r in result["reasons"]))


# ===================================================================
# T9 — CLI slice: stdin JSON → stdout JSON, exit codes
# ===================================================================

class TestCliSlice(unittest.TestCase):

    def setUp(self):
        self.bin_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "tools", "question_gate.py")

    def test_cli_exit_0_success(self):
        """JSON input → exit 0, JSON output на stdout."""
        payload = json.dumps({
            "question_text": "test",
            "options": []
        })
        proc = subprocess.run(
            [sys.executable, self.bin_path, "--json"],
            input=payload, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        out = json.loads(proc.stdout)
        self.assertIn("verdict", out)
        self.assertIn("reasons", out)

    def test_cli_invalid_json_exit_2(self):
        """Битый JSON на stdin → exit 2, verdict FAIL reason 'input'."""
        proc = subprocess.run(
            [sys.executable, self.bin_path, "--json"],
            input="NOT VALID JSON {{{", capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        out = json.loads(proc.stdout)
        self.assertEqual(out["verdict"], "FAIL")
        self.assertTrue(any(r["check"] == "input" for r in out["reasons"]))

    def test_cli_ascii_false_encoder(self):
        """Результат сериализуется с ensure_ascii=False → кириллица сохранена."""
        payload = json.dumps({
            "question_text": "Что делать?",
            "options": []
        }, ensure_ascii=False)
        proc = subprocess.run(
            [sys.executable, self.bin_path, "--json"],
            input=payload, capture_output=True, text=True)
        self.assertNotIn("\\u", proc.stdout)


# ===================================================================
# T10 — Full PASS fixture: realistic russian operator message
# ===================================================================

class TestFullPassFixture(unittest.TestCase):

    def test_full_pass_realistic_message(self):
        """Реалистичное русскоязычное обращение со всеми проверками → PASS."""
        q, opts = _make_pass_fixture()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["reasons"], [])

    def test_full_pass_returns_correct_keys(self):
        """Результат содержит ровно вершины verdict и reasons."""
        q, opts = _make_pass_fixture()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertEqual(sorted(result.keys()), ["reasons", "verdict"])


# ===================================================================
# T11 — Empty-ish inputs with partial failures
# ===================================================================

class TestEmptyInputs(unittest.TestCase):

    def test_empty_question_empty_options_partial_failures(self):
        """Пустой вопрос + пустые options → FAIL с cyrillic-share, options-pros-cons,
        terms-block, operator-request (gloss без причин)."""
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question("", [])
        self.assertEqual(result["verdict"], "FAIL")
        checks_found = {r["check"] for r in result["reasons"]}
        self.assertIn("cyrillic-share", checks_found)
        self.assertIn("options-pros-cons", checks_found)
        self.assertIn("terms-block", checks_found)
        self.assertIn("operator-request", checks_found)
        self.assertFalse(any(r["check"] == "gloss" for r in result["reasons"]))


if __name__ == "__main__":
    unittest.main()
