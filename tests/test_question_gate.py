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
import re
import subprocess
import sys
import unittest

# ── sys.path‑preparation ────────────────────────────────────────────
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import question_gate  # noqa: E402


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
        "1. «да» (подтверждение) — фиксация изменений. Плюсы: один атомарный шаг. Минусы: откат потом.\n"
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
# T1 — cyrillic-share (единый канон MIN_CYRILLIC_SHARE = 0.55)
# ===================================================================

class TestCyrillicShareCheck(unittest.TestCase):

    def test_pass_russian_majority(self):
        """Русскоязычный текст с >55 % кириллицы → PASS."""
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
        """Доля ровно 55/(55+45)=0.55 → PASS (не строго меньше порога)."""
        q = "а" * 55 + "b" * 45
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, [])
        self.assertFalse(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_share_slightly_below_threshold(self):
        """Доля ~0.40 < 0.55 → FAIL cyrillic-share."""
        q = "а" * 40 + "b" * 60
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

    def test_share_029_below_threshold(self):
        """Доля 299/(299+701)=0.299 < 0.55 → FAIL."""
        q = "а" * 299 + "b" * 701
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, [])
        self.assertTrue(any(r["check"] == "cyrillic-share" for r in result["reasons"]))

    def test_share_060_above_threshold(self):
        """Доля 60/(60+40)=0.60 >= 0.55 → PASS."""
        q = "а" * 60 + "b" * 40
        from question_gate import evaluate_question  # noqa: E402
        result = evaluate_question(q, [])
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


# ===================================================================
# T8 — latin-words (Л1): латинские слова без кириллического глосса
# ===================================================================

class TestLatinWordsBase(unittest.TestCase):
    """Живая фикстура D1: «Выбери вариант: gate или отложи. Нужно approve оператора.»"""

    def test_d1_latin_words_gate_and_approve(self):
        """D1: gate и approve без глоссов → reasons latin-words на оба токена."""
        from question_gate import evaluate_question  # noqa: E402
        q, opts = _make_fail_f1()
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        tokens_found = {r.get("token") for r in latin_reasons}
        self.assertIn("gate", tokens_found)
        self.assertIn("approve", tokens_found)

    def test_d1_hint_present(self):
        """Причина latin-words содержит hint."""
        from question_gate import evaluate_question  # noqa: E402
        q, opts = _make_fail_f1()
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertIn("hint", r)

    def test_d1_line_number(self):
        """Причина latin-words содержит line ≥ 1."""
        from question_gate import evaluate_question  # noqa: E402
        q, opts = _make_fail_f1()
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertIsInstance(r.get("line"), int)
            self.assertGreaterEqual(r["line"], 1)

    def test_d1_detail_format(self):
        """Detail содержит токен и строку."""
        from question_gate import evaluate_question  # noqa: E402
        q, opts = _make_fail_f1()
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        details = [r.get("detail", "") for r in latin_reasons]
        combined_details = " ".join(details)
        self.assertIn("gate", combined_details.lower())
        self.assertIn("approve", combined_details.lower())


class TestLatinWhitelistPatterns(unittest.TestCase):
    """Белый список паттернов: sess-/BLG-/SEL-I-/evt-/impl-run-, пути с расширением,
    sha256:, 40-hex, версии x.y.z, NAME=value, flock(2), URL, origin/master."""

    def test_sess_token_whitelisted(self):
        """sess-v3-x → в белом списке паттернов, 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Проверяем sess-v3-x.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        # Должна быть причина options-blank, но не latin-words на sess-v3-x
        for r in latin_reasons:
            self.assertNotIn("sess-v3", r.get("token", ""))

    def test_blg_token_whitelisted(self):
        """BLG-a-1 → белый список, 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Проверяем BLG-a-1.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("BLG-a-", r.get("token", ""))

    def test_sha256_hash_whitelisted(self):
        """sha256:f70b…40hex → белый список."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "SHA: sha256:f70b3c8d2e1a9f4b5c6d7e8f9a0b1c2d3e4f5a6b.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("sha256:", r.get("token", ""))

    def test_version_whitelisted(self):
        """Версия 0.30.0 → белый список."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Версия 0.30.0.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("0.30.0", r.get("token", ""))

    def test_tools_path_whitelisted(self):
        """tools/check_all.py → путь с расширением, 0 латин-слов."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Путь tools/check_all.py.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn(".py", r.get("token", ""))

    def test_json_acronym_whitelisted(self):
        """JSON из белого перечня → 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Вывод JSON для анализа.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotEqual(r.get("token", "").upper(), "JSON")

    def test_readme_acronym_whitelisted(self):
        """README из белого перечня → 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "См. README.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotEqual(r.get("token", "").upper(), "README")

    def test_pass_acronym_whitelisted(self):
        """PASS из белого перечня → 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Результат PASS.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotEqual(r.get("token", "").upper(), "PASS")

    def test_flock2_whitelisted(self):
        """flock(2) → whitelist pattern word(2)."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Вызов flock(2).\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("flock", r.get("token", ""))

    def test_url_in_text_whitelisted(self):
        """URL → маскируется, 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "https://example.com/path/file.py.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("http", r.get("token", ""))

    def test_origin_slash_whitelisted(self):
        """origin/master → git form whitelisted."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Ветка origin/master.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("origin/", r.get("token", ""))

    def test_hex_40_chars_whitelisted(self):
        """40-значный hex-хеш → белый список."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Хеш f70b3c8d2e1a9f4b5c6d7e8f9a0b1c2d3e4f5a6b.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("f70b3c8d", r.get("token", ""))


class TestLatinCompositTokens(unittest.TestCase):
    """Композитные слова: ^[A-Za-z][A-Za-z0-9+#._-]*"""

    def test_composite_latin_word_without_gloss_flagged(self):
        """Композитное слово из латиницы без глосса → причина."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Используем flaskweb для фронтенда.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        tokens = [r.get("token", "") for r in latin_reasons]
        self.assertIn("flaskweb", tokens)

    def test_t1_t2_tokens_not_flagged_by_latin_words(self):
        """Токены T1/T2 (sess-/BLG-/≥4 caps) НЕ дают latin-words; только inline-gloss."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Проверяем BLG-check-latin и PASS status.\n"
             "Что требуется от тебя:\n"
             "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
             "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да", "description": "..."}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("BLG-check-latin", r.get("token", ""))
            self.assertNotEqual(r.get("token", ""), "PASS")


class TestLatinCalqueValues(unittest.TestCase):
    """Значения контрактных enum (agree, consensus, disagree) требуют глосс как проза;
    PASS/FAIL свободны."""

    def test_agree_as_free_word_needs_gloss(self):
        """«agree» свободным текстом → требует глосс, иначе latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Все роли agreed.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        # agree — НЕ в белом перечне → должен ловиться
        tokens_found = [r.get("token", "") for r in latin_reasons]
        self.assertIn("agreed", tokens_found)

    def test_consensus_as_free_word_needs_gloss(self):
        """«consensus» (строчными) как прозаическое слово → требует глосс."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Достигли consensus.\n"
             "Что требуется от тебя:\n"
             "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
             "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да", "description": "..."}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        glos_reasons = [r for r in result["reasons"] if r["check"] == "glossary-terms"]
        # consenus строчными — латин-слово без глосса; Т2-аббревиатура CAPS ловится inline-gloss, не latin-words
        self.assertTrue(any(r.get("token").lower() == "consensus" for r in latin_reasons))
        self.assertTrue(any(r.get("token").lower() == "consensus" for r in glos_reasons))

    def test_pass_okay_as_prose(self):
        """PASS в прозе свободен (в белом перечне)."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Статус PASS.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotEqual(r.get("token", "").upper(), "PASS")


class TestLatinFirstMentionVsAnywhere(unittest.TestCase):
    """Глосс на втором вхождении НЕ спасает: проверяется только первое."""

    def test_gloss_on_second_mention_doesnt_save(self):
        """Латинское слово оглоссировано на втором вхождении → FAIL на первом."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Пакет flask нужен сразу.\n"
             "flask (веб-фреймворк) — повтор.\n"
             "Что требуется от тебя:\n"
             "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
             "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да", "description": "..."}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        self.assertEqual(len(latin_reasons), 1)
        self.assertEqual(latin_reasons[0]["token"], "flask")
        self.assertEqual(latin_reasons[0]["line"], 1)


# ===================================================================
# T9 — calques (Л2): кальки из чёрного списка
# ===================================================================

class TestCalquesBasic(unittest.TestCase):
    """Кальки: основы из чёрного списка (регистр не важен, префиксное совпадение)."""

    def test_committing_calque(self):
        """«коммит» → причина calques token=коммит."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Нужно сделать коммит.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)
        self.assertEqual(calq_reasons[0]["token"], "коммит")

    def test_push_form_calque(self):
        """«запушить» (словоформа пуш) → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Нужно запушить изменения.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_skip_form_calque(self):
        """«отскипнуть» (словоформа скип) → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Можно отскипнуть этот шаг.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_fallback_calque(self):
        """«фолбэк» → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Используем фолбэк при ошибке.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_merge_calque(self):
        """«мердж» → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Нужен мердж ветки.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_bug_calque(self):
        """«баг» → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Найдено два бага.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_feature_calque(self):
        """«фича» → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Добавили новую фичу.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_cache_calque(self):
        """«кэш» → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Очистить кэш.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_pull_calque(self):
        """«пул» → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Открыть пул запросов.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_thread_calque(self):
        """«тред» → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Читай тред обсуждений.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)

    def test_debug_calque(self):
        """«дебаг» → calques."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Запустить дебаг режим.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertTrue(len(calq_reasons) > 0)


class TestCalquesNotFalse(unittest.TestCase):
    """Слова, НЕ попадающие в список кальк (файл, сессия, документ, код)."""

    def test_file_not_calque(self):
        """«файл» — НЕ ловится (мертвое заимствование)."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Прочитай файл.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertFalse(any("файл" in r.get("token", "").lower() for r in calq_reasons))

    def test_session_not_calque(self):
        """«сессия» — НЕ ловится."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Анализ сессии завершён.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertFalse(any("сессия" in r.get("token", "").lower() for r in calq_reasons))

    def test_document_not_calque(self):
        """«документ» — НЕ ловится."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Обнови документ.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertFalse(any("документ" in r.get("token", "").lower() for r in calq_reasons))

    def test_code_not_calque(self):
        """«код» — НЕ ловится."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Напиши код.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertFalse(any("код" in r.get("token", "").lower() for r in calq_reasons))


class TestCalquesHint(unittest.TestCase):
    """Причина calques содержит hint с русской заменой."""

    def test_calque_hint_present(self):
        """Причина calques содержит hint."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Нужно сделать коммит.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        for r in calq_reasons:
            self.assertIn("hint", r)

    def test_calque_detail_contains_replacement(self):
        """Detail причины calques содержит русскую замену."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Нужно сделать коммит.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        detail_lower = calq_reasons[0].get("detail", "").lower()
        self.assertTrue("калька" in detail_lower or "по-русски" in detail_lower or "замена" in detail_lower or "заменя" in detail_lower)

    def test_calque_line_number(self):
        """Причина calques содержит line ≥ 1."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Нужно сделать коммит.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        for r in calq_reasons:
            self.assertIsInstance(r.get("line"), int)
            self.assertGreaterEqual(r["line"], 1)


# ===================================================================
# T10 — glossary-terms (Л3): термин глоссария без русского эквивалента
# ===================================================================

class TestGlossaryTermsMissing(unittest.TestCase):
    """Латинская форма термина глоссария без кириллического глосса → причина."""

    def _load_glossary(self):
        try:
            import check_all  # noqa: E402
            return check_all.parse_glossary(
                os.path.join(os.path.dirname(__file__), "..", "docs", "spec", "glossary", "index.md"))
        except (ImportError, AttributeError):
            return {}

    def test_subagent_without_gloss_flagged(self):
        """Subagent без глосса → reason glossary-terms."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Subagent выполнил задачу.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        glos_reasons = [r for r in result["reasons"] if r["check"] == "glossary-terms"]
        self.assertTrue(any(r.get("token", "").lower() == "subagent" for r in glos_reasons))

    def test_scenario_without_gloss_flagged(self):
        """Scenario без глосса — reasons glossary-terms И latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Используем Scenario для настройки.\n"
             "Что требуется от тебя:\n"
             "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
             "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да", "description": "..."}]
        result = evaluate_question(q, opts)
        glos_reasons = [r for r in result["reasons"] if r["check"] == "glossary-terms"]
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        self.assertTrue(any(r.get("token", "").lower() == "scenario" for r in glos_reasons))
        self.assertTrue(any(r.get("token", "").lower() == "scenario" for r in latin_reasons))
        # Пара: с глоссом «Сценарий» → НЕТ причин на Scenario
        q2 = ("Используем Scenario (сценарий) для настройки.\n"
              "Что требуется от тебя:\n"
              "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
              "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        result2 = evaluate_question(q2, opts)
        glos_reasons2 = [r for r in result2["reasons"] if r["check"] == "glossary-terms"]
        latin_reasons2 = [r for r in result2["reasons"] if r["check"] == "latin-words"]
        self.assertFalse(any(r.get("token", "").lower() == "scenario" for r in glos_reasons2))
        self.assertFalse(any(r.get("token", "").lower() == "scenario" for r in latin_reasons2))

    def test_glossed_term_no_reason(self):
        """Term с кириллическим глоссом при первом упоминании → нет причины."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Subagent (Подагент) выполнил задачу.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        glos_reasons = [r for r in result["reasons"] if r["check"] == "glossary-terms"]
        for r in glos_reasons:
            self.assertNotEqual(r.get("token", "").lower(), "subagent")

    def test_glossary_terms_hint_equals_russian_equiv(self):
        """Hint причины = русский эквивалент из глоссария."""
        glossary = self._load_glossary()
        if not glossary:
            self.skipTest("parse_glossary не реализован — ожидаемо до цикла A3")
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "Subagent выполнил задачу.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        glos_reasons = [r for r in result["reasons"] if r["check"] == "glossary-terms"]
        subagent_r = next((r for r in glos_reasons if r.get("token", "").lower() == "subagent"), None)
        if subagent_r:
            expected_hint = glossary.get("subagent", "Подагент")
            self.assertEqual(subagent_r["hint"], expected_hint)


class TestGlossaryTermsSecondMentionFree(unittest.TestCase):
    """Повторные вхождения термина свободны; проверяется только первое."""

    def test_second_mention_free(self):
        """Второе вхождение Subagent без глосса свободно — первая оглоссирована → 0 причин."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Используем Subagent (подагент) один раз.\n"
             "Subagent ещё раз.\n"
             "Что требуется от тебя:\n"
             "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
             "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да", "description": "..."}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        glos_reasons = [r for r in result["reasons"] if r["check"] == "glossary-terms"]
        self.assertFalse(any(r.get("token", "").lower() == "subagent" for r in latin_reasons))
        self.assertFalse(any(r.get("token", "").lower() == "subagent" for r in glos_reasons))
        self.assertEqual(len(result["reasons"]), 0)


class TestGlossaryTermsCaseInsensitive(unittest.TestCase):
    """Совпадение регистра не важно."""

    def test_subagent_uppercase_same(self):
        """SUBAGENT, SubAgent, subagent → одно и то же."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "SUBAGENT выполнил.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        glos_reasons = [r for r in result["reasons"] if r["check"] == "glossary-terms"]
        self.assertTrue(any(r.get("token", "").lower() == "subagent" for r in glos_reasons))

    def test_subagent_mixed_case(self):
        """SubAgent также совпадает."""
        from question_gate import evaluate_question  # noqa: E402
        q = ("Что требуется:\n"
             "SubAgent выполнил.\n"
             "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
             "Рекомендую: 1: да.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        glos_reasons = [r for r in result["reasons"] if r["check"] == "glossary-terms"]
        self.assertTrue(any(r.get("token", "").lower() == "subagent" for r in glos_reasons))


# ===================================================================
# T11 — reason-order со всеми новыми языковыми группами
# ===================================================================

class TestFullReasonOrder(unittest.TestCase):
    """Порядок: cyrillic-share → latin-words → calques → glossary-terms → структура → термины."""

    def test_full_order_all_groups(self):
        """Тяжёлый англоязычный абзац → порядок первых вхождений групп: cs < lw < cq < gt."""
        from question_gate import evaluate_question  # noqa: E402
        # ~90 латинских слов → доля кириллицы <0.30 + Subagent(глоссарий) + коммит+фолбэк(кальки)
        q = (" ".join(["the"] * 10 + ["quick"] * 10 + ["brown"] * 10 +
                      ["fox"] * 5 + ["jumps"] * 5 + ["over"] * 5 +
                      ["lazy"] * 3 + ["dog"] * 3 + ["and"] * 5 +
                      ["very"] * 3 + ["long"] * 3 + ["text"] * 3 +
                      ["here"] * 3 + ["is"] * 5 + ["some"] * 3 +
                      ["random"] * 3 + ["english"] * 3 + ["words"] * 3)
             + "\nИспользуем Subagent, нужен коммит и фолбэк.\n"
             "Что требуется от тебя:\n"
             "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
             "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да", "description": "..."}]
        result = evaluate_question(q, opts)
        checks = [r["check"] for r in result["reasons"]]
        self.assertIn("cyrillic-share", checks)
        self.assertIn("latin-words", checks)
        self.assertIn("calques", checks)
        self.assertIn("glossary-terms", checks)
        # Извлекаем УНИКАЛЬНЫЕ группы в порядке их первого появления
        lang_group_names = ["cyrillic-share","latin-words","calques","glossary-terms"]
        seen_set = set()
        unique_lang = []
        for c in checks:
            if c in lang_group_names and c not in seen_set:
                seen_set.add(c)
                unique_lang.append(c)
        self.assertEqual(unique_lang, ["cyrillic-share","latin-words","calques","glossary-terms"])


# ===================================================================
# T12 — PASS-эталон с новыми правилами (проверка чистоты фикстур)
# ===================================================================

class TestEtalonCleanliness(unittest.TestCase):
    """Эталоны 1/2/F8 — PASS на верном коде. Новая PASS-фикстура:
    ни одного свободного слова из calque-списка и латинских токенов вне белого списка."""

    def test_etalon_1_has_glosses_for_gate_and_proceed(self):
        """Etalon 1: proceed/gate имеют глоссы → PASS, не latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q, opts = _make_pass_etalon_1()
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        # Ни один токен latin-words — не proceed, не gate
        tokens = [r.get("token", "") for r in latin_reasons]
        self.assertNotIn("proceed", tokens)
        self.assertNotIn("gate", tokens)

    def test_etalon_1_no_calques(self):
        """Etalon 1: нет кальк-слов в фиксации."""
        from question_gate import evaluate_question  # noqa: E402
        q, opts = _make_pass_etalon_1()
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertEqual(len(calq_reasons), 0, "Etalon 1 не содержит кальк")

    def test_etalon_2_no_calques(self):
        """Etalon 2: нет кальк-слов."""
        from question_gate import evaluate_question  # noqa: E402
        q, opts = _make_pass_etalon_2()
        result = evaluate_question(q, opts)
        calq_reasons = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertEqual(len(calq_reasons), 0, "Etalon 2 не содержит кальк")


# ===================================================================
# T9 — calques guards (Л2): защитный список + longest-root wins
# ===================================================================

class TestCalquesGuards(unittest.TestCase):
    """Защитный список _CALQUE_GUARDS: guard-слова не флажатся; длинное основание побеждает."""

    def test_guards_not_flagged(self):
        """Guard-слова из _CALQUE_GUARDS → 0 причин calques."""
        from question_gate import evaluate_question  # noqa: E402
        base = ("Что требуется от тебя:\n"
                "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
                "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        for w in ["багаж", "пушка", "популярный", "пуловер", "пулемёт", "скипидар", "пуля"]:
            q = f"{w} тут.\n" + base
            result = evaluate_question(q, opts)
            calq = [r for r in result["reasons"] if r["check"] == "calques"]
            self.assertEqual(len(calq), 0, f"{w} должен быть в guard-списке, но сработал")

    def test_real_calques_flagged(self):
        """Real calque prefixes → ровно одна calques-причина, token непустой."""
        from question_gate import evaluate_question  # noqa: E402
        base = ("Что требуется от тебя:\n"
                "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
                "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        for w in ["баг", "коммит", "коммитить", "запушить", "скипнуть", "фолбэк", "фичу", "кэш", "тред"]:
            q = f"{w} тут.\n" + base
            result = evaluate_question(q, opts)
            calq = [r for r in result["reasons"] if r["check"] == "calques"]
            self.assertEqual(len(calq), 1, f"{w}: ожидалась ровно одна calques-причина, получено {len(calq)}")
            self.assertTrue(bool(calq[0].get("token")), f"{w}: токен пуст")

    def test_longest_root_wins(self):
        """"дебаг" → ровно одна calques-причина, token == "дебаг"."""
        from question_gate import evaluate_question  # noqa: E402
        base = ("Что требуется от тебя:\n"
                "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
                "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        q = "дебаг тут.\n" + base
        result = evaluate_question(q, opts)
        calq = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertEqual(len(calq), 1)
        self.assertEqual(calq[0]["token"], "дебаг")

    def test_hint_present(self):
        """У calques-причины ключ hint непустая строка."""
        from question_gate import evaluate_question  # noqa: E402
        base = ("Что требуется от тебя:\n"
                "1. «да» (подтверждение). Плюсы: надёжный результат. Минусы: лишняя проверка.\n"
                "Рекомендую: 1: шаг атомарен.\nВес: рутинный\n")
        opts = [{"label": "да"}]
        q = "фолбэк тут.\n" + base
        result = evaluate_question(q, opts)
        calq = [r for r in result["reasons"] if r["check"] == "calques"]
        self.assertEqual(len(calq), 1)
        self.assertIsInstance(calq[0].get("hint"), str)
        self.assertTrue(len(calq[0]["hint"]) > 0)


if __name__ == "__main__":
    unittest.main()


# ===================================================================
# README ≡ constants parity contract (orchestrator-written, consensus
# sess-v3-qgate-lang D1 README-контракт; prose-contract sync §1.7 AGENTS.md)
# ===================================================================

class TestReadmeParity(unittest.TestCase):
    """tools/README.md «Question-gate language tables» must list every constant."""

    @classmethod
    def setUpClass(cls):
        import os
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        readme = os.path.join(root, "tools", "README.md")
        if not os.path.exists(readme):
            raise unittest.SkipTest("tools/README.md not found")
        text = open(readme, encoding="utf-8").read()
        try:
            start = text.index("## Question-gate language tables")
            end = text.index("## Scope and boundaries", start)
        except ValueError:
            raise AssertionError("README missing 'Question-gate language tables' section")
        cls.section = text[start:end]

    def test_all_whitelist_patterns_in_readme(self):
        for pat in question_gate._WHITELIST_PATTERNS:
            self.assertIn(pat, self.section, f"pattern not in README: {pat}")

    def test_all_whitelist_tokens_in_readme(self):
        for tok in question_gate._LATIN_WHITELIST_TOKENS:
            self.assertIsNotNone(
                re.search(r"\b" + tok + r"\b", self.section, re.I),
                f"token not in README: {tok}")

    def test_all_calque_roots_in_readme(self):
        for root in {r for (r, rx, h) in question_gate._CALQUE_ROOTS_COMP}:
            self.assertIn(root, self.section, f"calque root not in README: {root}")

    def test_all_calque_guards_in_readme(self):
        for g in question_gate._CALQUE_GUARDS:
            self.assertIn(g, self.section, f"guard not in README: {g}")


# ===================================================================
# A3 — _WHITELIST_PATTERNS: белые списки идентификаторов кода (В1)
# ===================================================================

class TestWhitelistCodeIdentifiers(unittest.TestCase):
    """Цикл A3 барьера активации: проверка маскирующих и защитных паттернов.

    Анти-перевёрнутый TDD: маскирующие тесты КРАСНЫЕ до реализации (новые паттерны
    ещё не в _WHITELIST_PATTERNS, поэтому токены будут ложно flag'иться latin-words);
    защитные тесты зелёные до и после реализации.
    """

    # ── а) Маскировка: snake_case / dotted / kebab / hex-hesh не latin-слова ──

    def test_mask_snake_case_evaluate_question(self):
        """evaluate_question (snake_case) -> белый список, 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Вызови evaluate_question для проверки.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("evaluate_question", r.get("token", ""))

    def test_mask_dotted_tool_execute_before(self):
        """tool.execute.before (dotted, 3 сегмента) -> белый список, 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "После вызова tool.execute.before продолжай.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("tool.execute.before", r.get("token", ""))

    def test_mask_kebab_terms_block(self):
        """terms-block (kebab) -> белый список, 0 причин latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Обработай terms-block перед записью.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("terms-block", r.get("token", ""))

    def test_mask_kebab_inline_gloss(self):
        """inline-gloss (kebab) -> белый список."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Используй inline-gloss при первом упоминании.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("inline-gloss", r.get("token", ""))

    def test_mask_kebab_operator_gate(self):
        """operator_gate (kebab) -> белый список."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Пройди operator_gate перед фиксацией.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("operator_gate", r.get("token", ""))

    def test_mask_short_hash_1923adf(self):
        """1923adf в «коммит 1923adf»: до починки флагился ФРАГМЕНТ «adf» (триаж барьера).
        После маски короткий хеш целиком — ни latin-words на 'adf', ни на '1923adf'."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Коммит 1923adf содержит исправление.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn(r.get("token", ""), ("1923adf", "adf"))

    def test_mask_check_all(self):
        """check_all (snake_case) -> белый список."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Запусти check_all для аудита.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("check_all", r.get("token", ""))

    def test_mask_inline_gloss_first_mention(self):
        """inline-gloss-first-mention (kebab, длинный) -> белый список."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Проверь inline-gloss-first-mention правило.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("inline-gloss-first-mention", r.get("token", ""))

    def test_mask_dir_path_tools(self):
        """D8: одиночный путь каталога tools/ -> белый список, не latin-слово."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Обнови файлы в tools/ каталоге.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("tools", r.get("token", ""))

    def test_mask_dir_path_tests(self):
        """D8: одиночный путь каталога tests/ -> белый список, не latin-слово."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Тесты лежат в tests/ каталоге.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        for r in latin_reasons:
            self.assertNotIn("tests", r.get("token", ""))

    def test_mask_uppercase_pass_fail(self):
        """D8: регистронезависимость — PASS/FAIL заглавными не дают latin-слов."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Гейт вернул PASS, но проверка может дать FAIL.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        toks = {r.get("token", "").lower() for r in latin_reasons}
        self.assertNotIn("pass", toks)
        self.assertNotIn("fail", toks)

    # ── b) Защита: свободные слова ДОЛЖНЫ давать latin-words ──

    def test_protect_edits_flagged(self):
        """«edits» свободное слово -> латин-слово без глосса."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Все edits должны быть согласованы.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        self.assertTrue(any(r.get("token") == "edits" for r in latin_reasons))

    def test_protect_consensus_flagged(self):
        """«consensus» строчными -> латин-слово без глосса."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Достигли consensus по тексту.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        self.assertTrue(any(r.get("token").lower() == "consensus" for r in latin_reasons))

    def test_protect_gate_flagged(self):
        """«gate» как свободное слово -> латин-слово без глосса."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Пройди приёмный gate до фиксации.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        self.assertTrue(any(r.get("token") == "gate" for r in latin_reasons))

    def test_protect_proceed_flagged(self):
        """«proceed» свободное слово -> латин-слово без глосса."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Решено proceed к реализации.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        self.assertTrue(any(r.get("token") == "proceed" for r in latin_reasons))

    def test_protect_approve_flagged(self):
        """«approve» свободное слово -> латин-слово без глосса."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Нужно approve оператора.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        self.assertTrue(any(r.get("token") == "approve" for r in latin_reasons))

    def test_protect_eg_dot_flagged(self):
        """«e.g.» каждая часть >=2 -> латин-слово e.g без глосса."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Например, e.g. это сокращение.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        tokens_found = [r.get("token", "") for r in latin_reasons]
        self.assertIn("e.g", tokens_found)

    def test_protect_defaced_hex_only_letters(self):
        """defaced — hex-буквы без цифр -> помечается latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Текст defaced содержит только hex-буквы.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        tokens_found = [r.get("token", "") for r in latin_reasons]
        self.assertIn("defaced", tokens_found)

    # ── c) Смешанная строка: terms-block замаскирован, edits нет ──

    def test_mixed_line_terms_block_hidden_edits_flagged(self):
        """"Проверь terms-block перед edits." — terms-block замаскирован, edits is latin-words."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Проверь terms-block перед edits.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        latin_reasons = [r for r in result["reasons"] if r["check"] == "latin-words"]
        tokens_found = {r.get("token", "") for r in latin_reasons}
        # terms-block НЕ должен быть среди латин-слов (замаскирован шаблонами)
        self.assertNotIn("terms-block", tokens_found)
        # edits ДОЛЖЕН быть среди латин-слов (не замаскирован)
        self.assertIn("edits", tokens_found)

    # ── d) T1 без глосса: inline-gloss-first-mention сохраняется ──

    def test_t1_without_bracket_gloss_inline_gloss_fail(self):
        """sess-v3-qgate-lang без скобочного пояснения -> inline-gloss-first-mention FAIL."""
        from question_gate import evaluate_question  # noqa: E402
        q = (
            "Что требуется от тебя:\n"
            "Консенсус sess-v3-qgate-lang определён выше.\n"
            "1. «да» (ок). Плюсы: всё готово. Минусы: мало.\n"
            "Рекомендую: 1: да.\nВес: рутинный\n"
        )
        opts = [{"label": "да"}]
        result = evaluate_question(q, opts)
        tg_reasons = [r for r in result["reasons"] if r["check"] == "inline-gloss-first-mention"]
        self.assertTrue(len(tg_reasons) > 0)
        self.assertTrue(any("sess-v3-qgate-lang" in r.get("detail", "") for r in tg_reasons))

    # ── e) Паритет README: каждый новый шаблон есть в таблице ──

    def test_readme_has_snake_case_pattern(self):
        """Новый snake_case шаблон присутствует в README секции таблицы."""
        import os
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        readme = os.path.join(root, "tools", "README.md")
        if not os.path.exists(readme):
            self.skipTest("tools/README.md not found")
        text = open(readme, encoding="utf-8").read()
        try:
            start = text.index("## Question-gate language tables")
            end = text.index("## Scope and boundaries", start)
        except ValueError:
            self.skipTest("README missing 'Question-gate language tables' section")
        section = text[start:end]
        pat = r"[a-z][a-z0-9]*(?:_[a-z0-9]+)+"
        self.assertIn(pat, section, f"pattern not in README: {pat}")

    def test_readme_has_dotted_pattern(self):
        """Новый dotted шаблон присутствует в README секции таблицы."""
        import os
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        readme = os.path.join(root, "tools", "README.md")
        if not os.path.exists(readme):
            self.skipTest("tools/README.md not found")
        text = open(readme, encoding="utf-8").read()
        try:
            start = text.index("## Question-gate language tables")
            end = text.index("## Scope and boundaries", start)
        except ValueError:
            self.skipTest("README missing 'Question-gate language tables' section")
        section = text[start:end]
        pat = r"[a-z][a-z0-9]+(?:\.[a-z][a-z0-9]+)+"
        self.assertIn(pat, section, f"pattern not in README: {pat}")

    def test_readme_has_kebab_pattern(self):
        """Новый kebab шаблон присутствует в README секции таблицы."""
        import os
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        readme = os.path.join(root, "tools", "README.md")
        if not os.path.exists(readme):
            self.skipTest("tools/README.md not found")
        text = open(readme, encoding="utf-8").read()
        try:
            start = text.index("## Question-gate language tables")
            end = text.index("## Scope and boundaries", start)
        except ValueError:
            self.skipTest("README missing 'Question-gate language tables' section")
        section = text[start:end]
        pat = r"[a-z]+(?:-[a-z0-9]+)+"
        self.assertIn(pat, section, f"pattern not in README: {pat}")

    def test_readme_has_short_hash_pattern(self):
        """Новый short-hex-hesh шаблон присутствует в README секции таблицы."""
        import os
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        readme = os.path.join(root, "tools", "README.md")
        if not os.path.exists(readme):
            self.skipTest("tools/README.md not found")
        text = open(readme, encoding="utf-8").read()
        try:
            start = text.index("## Question-gate language tables")
            end = text.index("## Scope and boundaries", start)
        except ValueError:
            self.skipTest("README missing 'Question-gate language tables' section")
        section = text[start:end]
        pat = r"\b(?=[0-9a-f]{7,40}\b)(?=[0-9a-f]*[0-9])(?=[0-9a-f]*[a-f])[0-9a-f]+\b"
        self.assertIn(pat, section, f"short-hash pattern not in README: {pat}")
