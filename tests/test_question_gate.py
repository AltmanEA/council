#!/usr/bin/env python3
"""Tests for the question-gate core: evaluate_question(contract).

Anti-reversed-TDD: tests encode the NEW canonical contract from the target-task.
Before implementation these tests MUST be red (FAIL). After implementation they
must turn green (PASS).

Contract reference: sessions/…/target-task.md §Contract ядра.
Checks per the canonical order (groups):
  1. Language: cyrillic-share
  2. Structure: operator-request → options-blank (option N → recommend → weight)
  3. Terms: inline-gloss-first-mention

Old checks (terms-block, gloss, options-pros-cons) are retired — REMOVED.
"""
import json
import os
import subprocess
import sys
import unittest

# ── sys.path‑preparation ────────────────────────────────────────────
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))


def _make_pass_etalon_1():
    """PASS-эталон 1: живой пример из постановки с глоссами при первом упоминании."""
    question = (
        "Что требуется от тебя:\n"
        "1.  **«proceed»** (запуск конвейера) — конвейер на реализацию ядра. "
        "*(Плюсы: гейт собирается целиком. Минусы: цикл кода.)*\n"
        "2.  **«gate»** (приёмка) — сначала приёмка v3. "
        "*(Плюсы: переключение ближе. Минусы: язык ждёт.)*\n"
        "Рекомендую: 1: пилот нужен до gate.\n"
        "Вес: решающий\n"
    )
    options = [
        {"label": "proceed", "description": "..."},
        {"label": "gate", "description": "..."},
    ]
    return question, options


def _make_pass_etalon_2():
    """PASS-эталон 2: прозаический компактный вид. Реальный канонический маркер [AWAITING OPERATOR ACTION]."""
    question = (
        "[AWAITING OPERATOR ACTION] — что требуется от тебя:\n"
        "1. «да» (подтверждение) — коммит. Плюсы: один атомарный шаг. Минусы: откат потом.\n"
        "2. «нет» (отказ) — доработка. Плюсы: качество выше. Минусы: ещё один цикл.\n"
        "Рекомендую: 1: шаг атомарен.\n"
        "Вес: рутинный\n"
    )
    options = [
        {"label": "да", "description": "..."},
        {"label": "нет", "description": "..."},
    ]
    return question, options


def _make_fail_f1():
    """F1: маркер есть (списочная форма «Выбери вариант»), но нет нумерованного блока,
    нет Рекомендую, нет Вес."""
    question = (
        "Выбери вариант: gate или отложи. Нужно approve оператора.\n"
        "1. proceed.\n"          # This is NOT labeled 'да' — it's just text, but we pass one option with label 'да'
    )
    options = [{"label": "да", "description": "..."}]
    return question, options


def _make_fail_f2():
    """F2: маркер только в цитате и в inline-коде → не должен считаться маркером."""
    question = (
        "> Что требуется от тебя:\n"
        "Какой путь выбрать?\n"
        "См. также `[AWAITING OPERATOR ACTION]` в описании.\n"
        "1. «пройдём». Плюсы: быстро. Минусы: риск.\n"
        "Рекомендую: 1: идём.\n"
        "Вес: рутинный\n"
    )
    options = [{"label": "пройдём", "description": "..."}]
    return question, options


def _make_fail_f2_quote_only():
    """Ф2-quote: только `> что требуется от тебя:` — изоляция исключения цитаты."""
    question = (
        "> Что требуется от тебя:\n"
        "Какой путь выбрать?\n"
        "1. «примем». Плюсы: надёжно. Минусы: рискованно.\n"
        "Рекомендую: 1: да.\n"
        "Вес: рутинный\n"
    )
    options = [{"label": "примем", "description": "..."}]
    return question, options


def _make_fail_f2_inline_code_only():
    """Ф2-inline: только `[AWAITING OPERATOR ACTION]` в обратных кавычках — изоляция исключения inline-code."""
    question = (
        "См. `[AWAITING OPERATOR ACTION]` в спецификации.\n"
        "Какой путь?\n"
        "1. «примем». Плюсы: надёжно. Минусы: рискованно.\n"
        "Рекомендую: 1: да.\n"
        "Вес: рутинный\n"
    )
    options = [{"label": "примем", "description": "..."}]
    return question, options


def _make_fail_f3():
    """F3: маркер списочной строкой `- жду решения` → не маркер."""
    question = (
        "- жду решения\n"
        "Какой вариант?\n"
        "1. «ок». Плюсы: просто. Минусы: рискованно.\n"
        "Рекомендую: 1: делаем.\n"
        "Вес: рутинный\n"
    )
    options = [{"label": "ок", "description": "..."}]
    return question, options


def _make_fail_f4():
    """F4: заглушки в плюсах/минусах → две причины-заглушки."""
    question = (
        "Что требуется от тебя:\n"
        "1. «да» (подтверждение). Плюсы: ок. Минусы: —.\n"
        "Рекомендую: 1: шаг атомарен.\n"
        "Вес: рутинный\n"
    )
    options = [{"label": "да", "description": "..."}]
    return question, options


def _make_fail_f5():
    """F5: пустой Рекомендую / ссылка на несуществующий вариант 9."""
    question = (
        "Что требуется от тебя:\n"
        "1. «примем». Плюсы: лучше для системы. Минусы: требует времени.\n"
        "Рекомендую: 9: ок\n"
        "Вес: рутинный\n"
    )
    options = [{"label": "примем", "description": "..."}]
    return question, options


def _make_fail_f5_nosuchoption():
    """F5 variant: Recommended nonexistent option 9 with a long enough reason."""
    question = (
        "Что требуется от тебя:\n"
        "1. «примем» (решение). Плюсы: надёжное решение. Минусы: долгий процесс.\n"
        "Рекомендую: 9: этот вариант лучше всех остальных.\n"
        "Вес: рутинный\n"
    )
    options = [{"label": "примем", "description": "..."}]
    return question, options


def _make_fail_f6_routine():
    """F6 часть 1: нет «Вес:» → причина weight (рутинный вес — без проверки развёрнутости)."""
    question = (
        "Что требуется от тебя:\n"
        "1. «да». Плюсы: хорошо. Минусы: плохо.\n"
        "Рекомендую: 1: нужно.\n"
    )
    options = [{"label": "да", "description": "..."}]
    return question, options


def _make_fail_f6_resolving():
    """F6 часть 2: «Вес: решающий» с короткими плюсами (≥4 но <8 символов, не плейсхолдеры) → развёрнутая причина."""
    question = (
        "Что требуется от тебя:\n"
        "1. «да» (подтверждение). Плюсы: быстро. Минусы: дорого.\n"
        "Рекомендую: 1: шаг атомарен.\n"
        "Вес: решающий\n"
    )
    options = [{"label": "да", "description": "..."}]
    return question, options


def _make_fail_f7():
    """F7: 5-й токен BLG-abc-1 без глосса на первой встрече, оглоссирован на второй.
    Старый дедуп «anywhere wins» возвращён быть НЕ МОЖЕТ — обязан быть FAIL."""
    question = (
        "Что требуется от тебя:\n"
        "Проверяем BLG-abc-1 без глосса.\n"
        "1. «ок» (принято). Плюсы: всё готово. Минусы: мало данных.\n"
        "Теперь BLG-abc-1 — проверка повторная.\n"   # Second mention, glossed (with — кириллица)
        "BLG-abc-1 — это проверка.\n"               # Third mention, with dash (delim) — but already failed on 1st
        "Рекомендую: 1: давай.\n"
        "Вес: рутинный\n"
    )
    options = [{"label": "ок", "description": "..."}]
    return question, options


def _make_pass_etalon_f8():
    """F8: 5 вариантов → НЕ причина, PASS при остальном корректном тексте."""
    question = (
        "Что требуется от тебя:\n"
        "1. «a» (ва). Плюсы: хорошо для a. Минусы: медленно для a.\n"
        "2. «b» (вб). Плюсы: хорошо для b. Минусы: дорого для b.\n"
        "3. «c» (вц). Плюсы: хорошо для c. Минусы: сложно для c.\n"
        "4. «d» (гд). Плюсы: хорошо для d. Минусы: трудно для d.\n"
        "5. «e» (же). Плюсы: хорошо для e. Минусы: долго для e.\n"
        "Рекомендую: 1: первый.\n"
        "Вес: рутинный\n"
    )
    options = [
        {"label": "a", "description": "..."},
        {"label": "b", "description": "..."},
        {"label": "c", "description": "..."},
        {"label": "d", "description": "..."},
        {"label": "e", "description": "..."},
    ]
    return question, options


# ===================================================================
# T0 — TypeError edges (НЕ меняются)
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
# T1 — cyrillic-share (порог не меняется, MIN_CYRILLIC_SHARE = 0.30)
# ===================================================================

class TestCyrillicShareCheck(unittest.TestCase):

    def test_pass_russian_majority(self):
        """Русскоязычный текст с >30 % кириллицы → PASS."""
        q, opts = _make_pass_etalon_1()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_fail_low_cyrillic_share(self):
        """Преимущественно латиница → FAIL cyrillic-share."""
        q = "Which architecture pattern should we adopt? Options A/B/C?"
        opts = [{"label": "A", "pros": "fast", "cons": "complex"},
                {"label": "B", "pros": "simple", "cons": "slow"}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_boundary_share_exactly_threshold(self):
        """Доля ровно 30/(30+70)=0.30 → PASS (< порога = FAIL)."""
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

    def test_url_removed_from_share_calculation(self):
        """URL не учитывается в доле кириллицы."""
        url = "https://example.com/path"
        rest = "Простая реализация."
        q = url + " " + rest + "\n\nЧто требуется от тебя:\n" \
            "1. «а» (вар). Плюсы: быстро. Минусы: рискованно.\n" \
            "Рекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "cyrillic-share" for r in result["reasons"]))


# ===================================================================
# T2 — operator-request (семейство маркеров, исключения)
# ===================================================================

class TestOperatorRequestCheck(unittest.TestCase):
    """Строка-маркер финального блока: семейство форм + исключения."""

    def test_marker_what_requires_you(self):
        """«что требуется от тебя» → маркер найден."""
        q = "Что требуется от тебя:\n1. «a». Плюсы: ок. Минусы: нет.\nРекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_what_requires_operator(self):
        """«что требуется от оператора» → тоже маркер."""
        q = "Что требуется от оператора:\n1. «a». Плюсы: ок. Минусы: нет.\nРекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_awaiting_decision(self):
        """«жду решения» → маркер."""
        q = "Жду решения:\n1. «a». Плюсы: ок. Минусы: нет.\nРекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_awaiting_answer(self):
        """«жду ответа» → маркер."""
        q = "Жду ответа:\n1. «a». Плюсы: ок. Минусы: нет.\nРекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_choose_variant(self):
        """«выбери вариант» → маркер."""
        q = "Выбери вариант:\n1. «a». Плюсы: ок. Минусы: нет.\nРекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_awaiting_operator_action(self):
        """«[awaiting operator action]» → маркер."""
        q = "[AWAITING OPERATOR ACTION] — что требуется от тебя:\n" \
            "1. «a» (вар). Плюсы: быстро. Минусы: медленно.\n" \
            "Рекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_case_insensitive(self):
        """Разный регистр маркера → распознаётся."""
        q = "ЧТО ТРЕБУЕТСЯ ОТ ТЕБЯ:\n1. «a». Плюсы: ок. Минусы: нет.\nРекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_no_marker_at_all(self):
        """Нет ни одного маркера → reason operator-request."""
        q = "Просто вопрос без всяких маркеров.\n1. «a». Плюсы: ок. Минусы: нет.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        reason = next(r for r in result["reasons"] if r["check"] == "operator-request")
        self.assertIn("отсутствует маркер финального блока", reason["detail"])

    def test_marker_in_quote_excluded(self):
        """Маркер внутри цитаты (начинается с `>`) → исключение, не маркер."""
        question, _ = _make_fail_f2()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "пройдём", "description": "..."}])
        self.assertTrue(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_inline_code_excluded(self):
        """Маркер в обратных кавычках `` `...` `` → исключение."""
        q = "Некоторый текст. `[AWAITING OPERATOR ACTION]`.\n1. «a». Плюсы: ок. Минусы: нет.\n" \
            "Рекомендую: 1: да.\nВес: рутинный\n"
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_in_fenced_code_excluded(self):
        """Маркер внутри fenced-блока (```) → исключение."""
        q = "Обычный прозаический текст.\n```\nЧто требуется от тебя:\n```\n1. «да» (подтверждение). Плюсы: атомарный шаг. Минусы: нужен откат.\nРекомендую: 1: шаг атомарен.\nВес: рутинный\n"
        opts = [{"label": "да", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "operator-request" for r in result["reasons"]))

    def test_marker_list_start_excluded(self):
        """Строка начинается с `-` или `|` → исключение."""
        question, _ = _make_fail_f3()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "ок", "description": "..."}])
        self.assertTrue(any(r["check"] == "operator-request" for r in result["reasons"]))


# ===================================================================
# T3 — options-blank (блок варианта, не pros/cons поля)
# ===================================================================

class TestOptionsBlank(unittest.TestCase):
    """Проверка бланка варианта: нумерованный сегмент → Плюсы/Минусы → recommend → weight."""

    def test_label_empty_string(self):
        """label="" → причина options-blank."""
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question("", [{"label": "", "description": "..."}])
        self.assertTrue(any(r["check"] == "options-blank" for r in result["reasons"]))

    def test_label_non_string(self):
        """label=123 → причина options-blank."""
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question("", [{"label": 123, "description": "..."}])
        self.assertTrue(any(r["check"] == "options-blank" for r in result["reasons"]))

    def test_options_not_list(self):
        """options не list → TypeError (не options-blank)."""
        from question_gate import evaluate_question  # noqa: E402
        with self.assertRaises(TypeError):
            evaluate_question("", "not a list")

    def test_option_element_not_dict(self):
        """Элемент options не dict → причина options-blank."""
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question("", ["not a dict"])
        self.assertTrue(any(r["check"] == "options-blank" for r in result["reasons"]))

    def test_numbered_block_absent_for_variant(self):
        """Нет пронумерованного блока для варианта → причина options-blank option=N."""
        question, _ = _make_fail_f1()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "да", "description": "..."}])
        reasons_blank = [r for r in result["reasons"] if r["check"] == "options-blank"]
        self.assertTrue(any("нет пронумерованного блока" in r.get("detail", "") for r in reasons_blank))

    def test_plus_missing(self):
        """Нет метки «Плюсы:» → причина options-blank."""
        q = (
            "Что требуется от тебя:\n"
            "1. «да» (подтверждение). Минусы: откат будет потом.\n"
            "Рекомендую: 1: шаг атомарен.\n"
            "Вес: рутинный\n"
        )
        opts = [{"label": "да", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        reasons_blank = [r for r in result["reasons"] if r["check"] == "options-blank"]
        self.assertTrue(any("нет строки" in r.get("detail", "") and "Плюсы" in r.get("detail", "") for r in reasons_blank))

    def test_recommend_absent(self):
        """Нет строки «Рекомендую» → причина options-blank option=recommend."""
        q = (
            "Что требуется от тебя:\n"
            "1. «a» (вар). Плюсы: хорошо для a. Минусы: медленно для a.\n"
            "Вес: рутинный\n"
        )
        opts = [{"label": "a", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        reasons_blank = [r for r in result["reasons"] if r["check"] == "options-blank"]
        self.assertTrue(any(r.get("option") == "recommend" for r in reasons_blank))

    def test_weight_missing(self):
        """Нет «Вес:» → причина options-blank option=weight."""
        question, _ = _make_fail_f6_routine()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "да", "description": "..."}])
        reasons_blank = [r for r in result["reasons"] if r["check"] == "options-blank"]
        self.assertTrue(any(r.get("option") == "weight" for r in reasons_blank))

    def test_weight_resolving_short_content(self):
        """«Вес: решающий» с коротким плюсом → развёрнутая причина."""
        question, _ = _make_fail_f6_resolving()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "да", "description": "..."}])
        reasons_blank = [r for r in result["reasons"] if r["check"] == "options-blank"]
        # Должна быть причина о недостатке развёрнутости плюсов
        self.assertTrue(any("нужна развёрнутая форма" in r.get("detail", "") or "недостаточно" in r.get("detail", "") for r in reasons_blank))

    def test_recommends_nonexistent_option(self):
        """«Рекомендую: 9» при наличии только варианта 1 → причина."""
        question, _ = _make_fail_f5_nosuchoption()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "примем", "description": "..."}])
        reasons_blank = [r for r in result["reasons"] if r["check"] == "options-blank"]
        self.assertTrue(any("несуществующий вариант 9" in r.get("detail", "") for r in reasons_blank))

    def test_placehold_pros(self):
        """Плейсхолдер в плюсах (ок, —, etc.) → причина заглушка."""
        question, _ = _make_fail_f4()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "да", "description": "..."}])
        reasons_blank = [r for r in result["reasons"] if r["check"] == "options-blank"]
        self.assertTrue(any("заглушка" in r.get("detail", "") for r in reasons_blank))


# ===================================================================
# T4 — inline-gloss-first-mention (вместо terms-block / gloss)
# ===================================================================

class TestInlineGlossFirstMention(unittest.TestCase):
    """Токены T1/T2 должны быть оглоссированы при ПЕРВОМ вхождении."""

    def test_token_glossed_on_first_mention_pass(self):
        """Токен с правильным глоссом на первой встрече → PASS."""
        q, opts = _make_pass_etalon_1()  # proceed/gate — не токены T1/T2
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "inline-gloss-first-mention" for r in result["reasons"]))

    def test_tok_without_gloss_flagged(self):
        """Токен без глосса на первой встрече → reason inline-gloss-first-mention."""
        q = ("Что требуется от тебя:\n"
             "Проверяем BLG-test-token без глосса.\n"       # tok BLG-test-token, no gloss
             "1. «ok» (вариант). Плюсы: всё готово. Минусы: мало данных.\n"
             "2. «no» (отмена). Плюсы: безопасно. Минусы: потеря.\n"
             "Рекомендую: 1: давай.\n"
             "Вес: рутинный\n")
        opts = [{"label": "ok", "description": "..."}, {"label": "no", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertTrue(any(r["check"] == "inline-gloss-first-mention" for r in result["reasons"]))

    def test_second_mention_dedup_new_behavior(self):
        """Новое правило: проверяется только первое вхождение. Второй раз — нет.
        Но если первый раз без глосса → уже FAIL. В отличие от старого «glossed anywhere wins» —
        теперь редирект второго появления не спасает."""
        question, _ = _make_fail_f7()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "ок", "description": "..."}])
        reasons_gloss = [r for r in result["reasons"] if r["check"] == "inline-gloss-first-mention"]
        self.assertTrue(len(reasons_gloss) > 0)  # красный тест: старая логика «anywhere wins» вернула бы PASS

    def test_glossed_t2_acronym(self):
        """T2 токен (все заглавные >3) с глоссом на первой встрече → PASS."""
        q = (
            "Что требуется от тебя:\n"
            "Используем WALG — журнал записи.\n"   # WALG оглоссирован: - затем кириллица
            "1. «yes» (да). Плюсы: надёжно для yes. Минусы: медленно для yes.\n"
            "2. «no» (нет). Плюсы: быстро для no. Минусы: рисковано для no.\n"
            "Рекомендую: 1: да.\n"
            "Вес: рутинный\n"
        )
        opts = [{"label": "yes", "description": "..."}, {"label": "no", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertFalse(any(r["check"] == "inline-gloss-first-mention" for r in result["reasons"]))

    def test_reason_has_line_number(self):
        """Причина inline-gloss-first-mention содержит line ≥ 1."""
        q = ("BLG-test-line номер два.\n"         # line 1, tok без глосса
             "Что требуется от тебя:\n"              # line 2
             "1. «ok». Плюсы: всё готово. Минусы: мало.\n"
             "2. «no». Плюсы: безопасно. Минусы: потеря.\n"
             "Рекомендую: 1: да.\n"
             "Вес: рутинный\n")
        opts = [{"label": "ok", "description": "..."}, {"label": "no", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        reasons_gloss = [r for r in result["reasons"] if r["check"] == "inline-gloss-first-mention"]
        self.assertTrue(any(isinstance(r.get("line"), int) and r["line"] >= 1 for r in reasons_gloss))

    def test_reason_has_token_in_detail(self):
        """Detail причины содержит токен."""
        q = ("BLG-check-detail token.\n"
             "Что требуется от тебя:\n"
             "1. «x» (вар). Плюсы: всё готово. Минусы: мало.\n"
             "2. «y» (отм). Плюсы: безопасно. Минусы: потеря.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "x", "description": "..."}, {"label": "y", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        reasons_gloss = [r for r in result["reasons"] if r["check"] == "inline-gloss-first-mention"]
        self.assertTrue(any("BLG-check-detail" in r.get("detail", "") for r in reasons_gloss))


# ===================================================================
# T5 — Причина reason-order: порядок групп (Language → Structure → Terms)
# ===================================================================

class TestReasonOrder(unittest.TestCase):
    """Причины в фиксированном порядке: языковые → структурные → термины."""

    def test_language_before_structure(self):
        """Причина cyrillic-share идёт перед structural (operator-request, options-blank)."""
        q = "What about this? No marker.\n"
        opts = [{"label": "x", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        checks = [r["check"] for r in result["reasons"]]
        lang_idx = checks.index("cyrillic-share")
        struct_idx = next(i for i, c in enumerate(checks) if c in ("operator-request", "options-blank"))
        self.assertLess(lang_idx, struct_idx)

    def test_structure_before_terms(self):
        """Структурные причины идут перед inline-gloss-first-mention."""
        q = (
            "This is mostly latin text aaa bbb ccc ddd eee fff ggg hhh iii jjj kkk lll mmm "
            "nnn ooo ppp qqq rrr sss ttt uuu vvv www xxx yyy zzz AAA BBB CCC DDD EEE FFF.\n"
            "BLG-order-token here no gloss.\n"
            "No marker at all here.\n"
            "1. «ok» (в). Плюсы: все готовы. Минусы: мало данных.\n"
        )
        opts = [{"label": "ok", "description": "..."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        checks = [r["check"] for r in result["reasons"]]
        lang_pos = checks.index("cyrillic-share")
        struct_pos = next(i for i, c in enumerate(checks) if c in ("operator-request", "options-blank"))
        terms_pos = checks.index("inline-gloss-first-mention")
        self.assertLess(lang_pos, struct_pos)
        self.assertLess(struct_pos, terms_pos)

    def test_combined_failure_order_cyrillic_then_struct_then_terms(self):
        """Фикстура, ломающая и язык, и структуру, и термины → первым cyrillic-share, последним inline-gloss-first-mention."""
        q = (
            "This is mostly latin text aaa bbb ccc ddd eee fff ggg hhh iii jjj kkk lll mmm "
            "nnn ooo ppp qqq rrr sss ttt uuu vvv www xxx yyy zzz AAA BBB CCC DDD EEE FFF.\n"
            "BLG-mixed-order token here no gloss.\n"
        )
        opts = [{"label": "x", "description": "."}]
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        checks = [r["check"] for r in result["reasons"]]
        self.assertEqual(checks[0], "cyrillic-share")
        self.assertEqual(checks[-1], "inline-gloss-first-mention")


# ===================================================================
# T6 — Composite-text (_build_composite_lines unchanged)
# ===================================================================

class TestBuildCompositeLines(unittest.TestCase):

    def test_build_composite_lines_returns_question_labels(self):
        """Композит включает question + labels."""
        from question_gate import _build_composite_lines  # noqa: E402
        lines = _build_composite_lines("Hello\nworld", [{"label": "opt1"}])
        self.assertIn("Hello", lines)
        self.assertIn("world", lines)
        self.assertIn("opt1", lines)

    def test_build_composite_lines_includes_options_fields(self):
        """Композит включает pros/cons из options."""
        from question_gate import _build_composite_lines  # noqa: E402
        opt = {"label": "l", "pros": "good", "cons": "bad"}
        lines = _build_composite_lines("Text", [opt])
        self.assertIn("good", lines)
        self.assertIn("bad", lines)


# ===================================================================
# T7 — CLI slice (без изменений)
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
        """Результат сериализуется с ensure_ascii=False."""
        payload = json.dumps({
            "question_text": "Что делать?",
            "options": []
        }, ensure_ascii=False)
        proc = subprocess.run(
            [sys.executable, self.bin_path, "--json"],
            input=payload, capture_output=True, text=True)
        self.assertNotIn("\\u", proc.stdout)

    def test_cli_missing_keys_exit_2(self):
        """Отсутствие required keys → exit 2, reason 'input'."""
        payload = json.dumps({"wrong_key": "value"})
        proc = subprocess.run(
            [sys.executable, self.bin_path, "--json"],
            input=payload, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        out = json.loads(proc.stdout)
        self.assertEqual(out["verdict"], "FAIL")
        self.assertTrue(any(r["check"] == "input" for r in out["reasons"]))


# ===================================================================
# PASS-эталон интеграционные тесты
# ===================================================================

class TestPassEtalon1(unittest.TestCase):
    """Интеграционный тест PASS-эталоном 1."""

    def test_full_etalon_1_pass(self):
        """PASS-эталон 1 → VERDICT PASS, 0 причин."""
        q, opts = _make_pass_etalon_1()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["reasons"], [])

    def test_etalon_1_returns_correct_keys(self):
        """Ключи результата: verdict, reasons."""
        q, opts = _make_pass_etalon_1()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertEqual(sorted(result.keys()), ["reasons", "verdict"])


class TestPassEtalon2(unittest.TestCase):
    """Интеграционный тест PASS-эталоном 2."""

    def test_full_etalon_2_pass(self):
        """PASS-эталон 2 → VERDICT PASS, 0 причин."""
        q, opts = _make_pass_etalon_2()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["reasons"], [])


# ===================================================================
# Anti-reversed-TDD: F7-якорь против возврата старого дедупа
# ===================================================================

class TestAntiReversedTdd(unittest.TestCase):
    """Особые тесты, гарантирующие отсутствие возврата старой логики."""

    def test_f7_regression_anchor_unglossed_first_mentions_fail(self):
        """F7: BLG-abc-1 оглоссирован на втором вхождении, но не на первом → FAIL.
        Старый дедуп «glossed anywhere wins» был бы ошибкой."""
        question, _ = _make_fail_f7()
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(question, [{"label": "ок", "description": "..."}])
        reasons_gloss = [r for r in result["reasons"] if r["check"] == "inline-gloss-first-mention"]
        self.assertTrue(len(reasons_gloss) > 0)
        self.assertTrue(any("BLG-abc-1" in r.get("detail", "") for r in reasons_gloss))

    def test_old_terms_block_check_removed(self):
        """Старая проверка terms-block УДАЛЕНА — не должна появляться в причинах."""
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question("", [])
        self.assertFalse(any(r["check"] == "terms-block" for r in result["reasons"]))

    def test_old_gloss_check_removed(self):
        """Старая проверка gloss УДАЛЕНА (заменена inline-gloss-first-mention)."""
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question("", [])
        self.assertFalse(any(r["check"] == "gloss" for r in result["reasons"]))

    def test_old_options_pros_cons_check_removed(self):
        """Старая проверка options-pros-cons УДАЛЕНА (заменена options-blank)."""
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question("", [])
        self.assertFalse(any(r["check"] == "options-pros-cons" for r in result["reasons"]))


# ===================================================================
# Reason dict structure: обязательное поле detail (non-empty string)
# ===================================================================

class TestReasonStructure(unittest.TestCase):

    def test_reason_detail_is_nonempty_string(self):
        """Все причины содержат непустой detail."""
        q = "text\n"
        opts = []
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, opts)
        for r in result["reasons"]:
            self.assertIsInstance(r["detail"], str)
            self.assertTrue(len(r["detail"]) > 0, f"detail is empty for check={r['check']}")


if __name__ == "__main__":
    unittest.main()
