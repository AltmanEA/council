#!/usr/bin/env python3
"""Tests for operator_dialog_core.classify_stop — the total outcome
classifier of the operator-dialog v2 secretary spec (С7).

Contract reference: sessions/sess-v3-opplugin-secretary/impl-run-…/target-task.md
§Canonical rule table, §Public contract, §Accepted facts keys,
§Validation, §signals echo, §Ordering guarantees, §Acceptance criteria.

Anti-reversed-TDD: before implementation these tests MUST fail
(AttributeError/ImportError — the new names do not exist yet).
After implementation they must turn green (PASS).

Pure unit tests: no mocks, no model, no I/O.
"""
import os
import sys
import unittest

# ── sys-path preparation (repository convention) ───────────────────
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import operator_dialog_core  # noqa: E402


# ===================================================================
# C1 — Branch and rule constants
# ===================================================================

class TestBranchConstants(unittest.TestCase):
    """Константы веток и номеров правил."""

    def test_branch_constants_exact_ru_values(self):
        """BRANCH_* константы равны точным RU строкам из контракта."""
        self.assertEqual(operator_dialog_core.BRANCH_DIALOG, "ДИАЛОГ")
        self.assertEqual(operator_dialog_core.BRANCH_AUTOCONTINUE, "АВТОПРОДОЛЖЕНИЕ")
        self.assertEqual(operator_dialog_core.BRANCH_COMPLETION, "ЗАВЕРШЕНИЕ")

    def test_rule_constants_values(self):
        """RULE_* константы — целые 1..6 в каноническом порядке."""
        from operator_dialog_core import (  # noqa: E402
            RULE_REQUEST_TO_OPERATOR,
            RULE_AWAITING_OR_STOPWORD,
            RULE_LIVE_WORK,
            RULE_CAP_EXHAUSTED,
            RULE_CONFIRMED_COMPLETION,
            RULE_FALLBACK,
        )
        self.assertEqual(RULE_REQUEST_TO_OPERATOR, 1)
        self.assertEqual(RULE_AWAITING_OR_STOPWORD, 2)
        self.assertEqual(RULE_LIVE_WORK, 3)
        self.assertEqual(RULE_CAP_EXHAUSTED, 4)
        self.assertEqual(RULE_CONFIRMED_COMPLETION, 5)
        self.assertEqual(RULE_FALLBACK, 6)
        for value in (RULE_REQUEST_TO_OPERATOR, RULE_AWAITING_OR_STOPWORD,
                      RULE_LIVE_WORK, RULE_CAP_EXHAUSTED,
                      RULE_CONFIRMED_COMPLETION, RULE_FALLBACK):
            self.assertIsInstance(value, int)


# ===================================================================
# C2 — Return shape of classify_stop
# ===================================================================

class TestReturnShape(unittest.TestCase):
    """classify_stop(facts) → dict с ключами branch/rule/signals корректных типов."""

    def test_return_dict_with_required_keys_and_types(self):
        """Возврат — dict: branch str (одна из BRANCH_*), rule int 1..6, signals dict."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            BRANCH_AUTOCONTINUE, BRANCH_COMPLETION  # noqa: E402
        result = classify_stop({})
        self.assertIsInstance(result, dict)
        self.assertIn("branch", result)
        self.assertIn("rule", result)
        self.assertIn("signals", result)
        self.assertIsInstance(result["branch"], str)
        self.assertIn(result["branch"],
                      (BRANCH_DIALOG, BRANCH_AUTOCONTINUE, BRANCH_COMPLETION))
        self.assertIsInstance(result["rule"], int)
        self.assertNotIsInstance(result["rule"], bool)
        self.assertGreaterEqual(result["rule"], 1)
        self.assertLessEqual(result["rule"], 6)
        self.assertIsInstance(result["signals"], dict)

    def test_all_three_branches_reachable(self):
        """Все три ветки достижимы при подходящих facts (acceptance #1)."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            BRANCH_AUTOCONTINUE, BRANCH_COMPLETION  # noqa: E402
        branches = set()
        branches.add(classify_stop({"judge_verdict": "ДИАЛОГ"})["branch"])
        branches.add(classify_stop({"active_step": True})["branch"])
        branches.add(classify_stop({"autocontinue_cap": 0})["branch"])
        self.assertEqual(branches, {BRANCH_DIALOG, BRANCH_AUTOCONTINUE, BRANCH_COMPLETION})


# ===================================================================
# R1 — Rule 1: request-to-operator (judge ДИАЛОГ)
# ===================================================================

class TestRuleOneRequestToOperator(unittest.TestCase):
    """Правило 1: judge_verdict=="ДИАЛОГ" → ДИАЛОГ, rule 1."""

    def test_judge_dialog_returns_dialog_rule_1(self):
        """judge_verdict=='ДИАЛОГ' → ветка ДИАЛОГ, rule 1."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_REQUEST_TO_OPERATOR  # noqa: E402
        result = classify_stop({"judge_verdict": "ДИАЛОГ"})
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_REQUEST_TO_OPERATOR)

    def test_signals_echo_is_judge_verdict(self):
        """signals для правила 1 — {'judge_verdict': 'ДИАЛОГ'}."""
        from operator_dialog_core import classify_stop  # noqa: E402
        result = classify_stop({"judge_verdict": "ДИАЛОГ"})
        self.assertEqual(result["signals"], {"judge_verdict": "ДИАЛОГ"})

    def test_rule_1_beats_live_work_and_exhausted_cap(self):
        """Правило 1 побеждает live-work И исчерпанный кап → всё равно ДИАЛОГ rule 1."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_REQUEST_TO_OPERATOR  # noqa: E402
        result = classify_stop({
            "judge_verdict": "ДИАЛОГ",
            "pending_permissions": 3,
            "unfinished_tools": 2,
            "active_step": True,
            "autocontinue_count": 5,
            "autocontinue_cap": 5,
            "elapsed_ms": 999999,
            "budget_ms": 1000,
        })
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_REQUEST_TO_OPERATOR)

    def test_rule_1_wins_over_stop_word(self):
        """judge ДИАЛОГ + stop_word → по-прежнему rule 1 (первое совпадение выигрывает)."""
        from operator_dialog_core import classify_stop, \
            RULE_REQUEST_TO_OPERATOR  # noqa: E402
        result = classify_stop({"judge_verdict": "ДИАЛОГ", "stop_word": True})
        self.assertEqual(result["rule"], RULE_REQUEST_TO_OPERATOR)


# ===================================================================
# R2 — Rule 2: open waiting-window OR operator stop-word
# ===================================================================

class TestRuleTwoAwaitingOrStopWord(unittest.TestCase):
    """Правило 2: awaiting/stop_word true → ДИАЛОГ, rule 2."""

    def test_awaiting_true_returns_dialog_rule_2(self):
        """awaiting=True (без judge-verdict) → ДИАЛОГ rule 2."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_AWAITING_OR_STOPWORD  # noqa: E402
        result = classify_stop({"awaiting": True})
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_AWAITING_OR_STOPWORD)

    def test_stop_word_true_returns_dialog_rule_2(self):
        """stop_word=True → ДИАЛОГ rule 2."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_AWAITING_OR_STOPWORD  # noqa: E402
        result = classify_stop({"stop_word": True})
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_AWAITING_OR_STOPWORD)

    def test_signals_echo_both_facts(self):
        """signals для правила 2 содержат оба факта awaiting и stop_word."""
        from operator_dialog_core import classify_stop  # noqa: E402
        result = classify_stop({"awaiting": False, "stop_word": True})
        self.assertEqual(result["signals"], {"awaiting": False, "stop_word": True})

    def test_rule_2_beats_live_work_and_cap(self):
        """Правило 2 побеждает live-work и истёкший бюджет → ДИАЛОГ rule 2."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_AWAITING_OR_STOPWORD  # noqa: E402
        result = classify_stop({
            "awaiting": True,
            "pending_permissions": 2,
            "active_step": True,
            "autocontinue_count": 7,
            "autocontinue_cap": 7,
        })
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_AWAITING_OR_STOPWORD)

    def test_false_booleans_do_not_trigger_rule_2(self):
        """awaiting=False, stop_word=False — правило 2 НЕ срабатывает."""
        from operator_dialog_core import classify_stop, \
            RULE_AWAITING_OR_STOPWORD  # noqa: E402
        result = classify_stop({"awaiting": False, "stop_word": False})
        self.assertNotEqual(result["rule"], RULE_AWAITING_OR_STOPWORD)


# ===================================================================
# R3 — Rule 3: observable live-work signals
# ===================================================================

class TestRuleThreeLiveWork(unittest.TestCase):
    """Правило 3: любой наблюдаемый live-work сигнал → АВТОПРОДОЛЖЕНИЕ rule 3."""

    def test_pending_permissions_triggers_autocontinue(self):
        """pending_permissions > 0 → АВТОПРОДОЛЖЕНИЕ rule 3."""
        from operator_dialog_core import classify_stop, BRANCH_AUTOCONTINUE, \
            RULE_LIVE_WORK  # noqa: E402
        result = classify_stop({"pending_permissions": 2})
        self.assertEqual(result["branch"], BRANCH_AUTOCONTINUE)
        self.assertEqual(result["rule"], RULE_LIVE_WORK)

    def test_unfinished_tools_triggers_autocontinue(self):
        """unfinished_tools > 0 → АВТОПРОДОЛЖЕНИЕ rule 3."""
        from operator_dialog_core import classify_stop, BRANCH_AUTOCONTINUE, \
            RULE_LIVE_WORK  # noqa: E402
        result = classify_stop({"unfinished_tools": 1})
        self.assertEqual(result["branch"], BRANCH_AUTOCONTINUE)
        self.assertEqual(result["rule"], RULE_LIVE_WORK)

    def test_active_step_triggers_autocontinue(self):
        """active_step=True → АВТОПРОДОЛЖЕНИЕ rule 3."""
        from operator_dialog_core import classify_stop, BRANCH_AUTOCONTINUE, \
            RULE_LIVE_WORK  # noqa: E402
        result = classify_stop({"active_step": True})
        self.assertEqual(result["branch"], BRANCH_AUTOCONTINUE)
        self.assertEqual(result["rule"], RULE_LIVE_WORK)

    def test_signals_echo_only_truthy_live_work_facts(self):
        """signals правила 3 — только truthy live-work факты (subset)."""
        from operator_dialog_core import classify_stop  # noqa: E402
        result = classify_stop({
            "pending_permissions": 2,
            "unfinished_tools": 0,
            "active_step": True,
        })
        self.assertEqual(
            result["signals"],
            {"pending_permissions": 2, "active_step": True},
        )

    def test_zero_int_signals_alone_do_not_trigger_rule_3(self):
        """Нулевые int-сигналы сами по себе не запускают правило 3."""
        from operator_dialog_core import classify_stop, RULE_LIVE_WORK, \
            BRANCH_AUTOCONTINUE  # noqa: E402
        # autocontinue_cap=1 чтобы исключить срабатывание правила 4 (count>=cap).
        result = classify_stop({
            "pending_permissions": 0,
            "unfinished_tools": 0,
            "active_step": False,
            "autocontinue_cap": 1,
        })
        self.assertNotEqual(result["rule"], RULE_LIVE_WORK)
        self.assertNotEqual(result["branch"], BRANCH_AUTOCONTINUE)


# ===================================================================
# R4 — Rule 4: autocontinue cap / budget exhausted
# ===================================================================

class TestRuleFourCapExhausted(unittest.TestCase):
    """Правило 4: кап или бюджет исчерпан → ЗАВЕРШЕНИЕ rule 4."""

    def test_count_gte_cap_returns_completion_rule_4(self):
        """autocontinue_count >= autocontinue_cap → ЗАВЕРШЕНИЕ rule 4."""
        from operator_dialog_core import classify_stop, BRANCH_COMPLETION, \
            RULE_CAP_EXHAUSTED  # noqa: E402
        result = classify_stop({"autocontinue_count": 3, "autocontinue_cap": 3})
        self.assertEqual(result["branch"], BRANCH_COMPLETION)
        self.assertEqual(result["rule"], RULE_CAP_EXHAUSTED)

    def test_count_clause_signals_echo(self):
        """signals count-клаузы — {'autocontinue_count': c, 'autocontinue_cap': k}."""
        from operator_dialog_core import classify_stop  # noqa: E402
        result = classify_stop({"autocontinue_count": 2, "autocontinue_cap": 2})
        self.assertEqual(
            result["signals"],
            {"autocontinue_count": 2, "autocontinue_cap": 2},
        )

    def test_elapsed_gte_budget_returns_completion_rule_4(self):
        """elapsed_ms >= budget_ms (при budget_ms>0) → ЗАВЕРШЕНИЕ rule 4."""
        from operator_dialog_core import classify_stop, BRANCH_COMPLETION, \
            RULE_CAP_EXHAUSTED  # noqa: E402
        result = classify_stop({
            "elapsed_ms": 5000, "budget_ms": 5000, "autocontinue_cap": 9,
        })
        self.assertEqual(result["branch"], BRANCH_COMPLETION)
        self.assertEqual(result["rule"], RULE_CAP_EXHAUSTED)

    def test_time_clause_signals_echo(self):
        """signals time-клаузы — {'elapsed_ms': e, 'budget_ms': b}."""
        from operator_dialog_core import classify_stop  # noqa: E402
        result = classify_stop({
            "elapsed_ms": 6000, "budget_ms": 4000, "autocontinue_cap": 9,
        })
        self.assertEqual(
            result["signals"],
            {"elapsed_ms": 6000, "budget_ms": 4000},
        )

    def test_both_clauses_include_all_four_keys(self):
        """Если сработали обе клаузы — signals содержат все четыре ключа."""
        from operator_dialog_core import classify_stop  # noqa: E402
        result = classify_stop({
            "autocontinue_count": 4,
            "autocontinue_cap": 4,
            "elapsed_ms": 10000,
            "budget_ms": 10000,
        })
        self.assertEqual(result["rule"], 4)
        self.assertEqual(
            result["signals"],
            {
                "autocontinue_count": 4,
                "autocontinue_cap": 4,
                "elapsed_ms": 10000,
                "budget_ms": 10000,
            },
        )

    def test_zero_cap_disables_autocontinue_on_default_count(self):
        """cap==0 → автопродолжение отключено: rule 4 срабатывает на дефолтном count=0."""
        from operator_dialog_core import classify_stop, BRANCH_COMPLETION, \
            RULE_CAP_EXHAUSTED  # noqa: E402
        result = classify_stop({})
        # При cap=0 условие 0>=0 истинно → terminal loop state, ЗАВЕРШЕНИЕ.
        self.assertEqual(result["rule"], RULE_CAP_EXHAUSTED)
        self.assertEqual(result["branch"], BRANCH_COMPLETION)

    def test_budget_ms_zero_never_triggers_time_clause(self):
        """budget_ms==0 → time-клауза НИКОГДА не срабатывает, даже при огромном elapsed.
        Кап cap:9 (count дефолт 0) держит count-клаузу инертной — под тестом остаётся
        только time-клауза. Нет других сигналов → падение в rule 6 (ДИАЛОГ)."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_FALLBACK, RULE_CAP_EXHAUSTED  # noqa: E402
        result = classify_stop({"elapsed_ms": 10 ** 9, "budget_ms": 0, "autocontinue_cap": 9})
        self.assertNotEqual(result["rule"], RULE_CAP_EXHAUSTED)
        self.assertEqual(result["rule"], RULE_FALLBACK)
        self.assertEqual(result["branch"], BRANCH_DIALOG)

    def test_budget_ms_zero_does_not_suppress_count_clause(self):
        """budget_ms==0 подавляет только time-клаузу, НЕ count-клаузу капа:
        cap==0 с count==0 (автопродолжение выключено) → rule 4 ЗАВЕРШЕНИЕ.
        Регрессия против хэка «budget==0 глушит всё правило 4»."""
        from operator_dialog_core import classify_stop, BRANCH_COMPLETION, \
            RULE_CAP_EXHAUSTED  # noqa: E402
        result = classify_stop({
            "autocontinue_count": 0,
            "autocontinue_cap": 0,
            "budget_ms": 0,
        })
        self.assertEqual(result["branch"], BRANCH_COMPLETION)
        self.assertEqual(result["rule"], RULE_CAP_EXHAUSTED)


# ===================================================================
# R5 — Rule 5: confirmed completion
# ===================================================================

class TestRuleFiveConfirmedCompletion(unittest.TestCase):
    """Правило 5: judge ЗАВЕРШЕНИЕ И finish_reason=='stop' → ЗАВЕРШЕНИЕ rule 5."""

    def test_judge_completion_with_stop_finish_returns_rule_5(self):
        """judge_verdict=='ЗАВЕРШЕНИЕ' + finish_reason=='stop' → rule 5."""
        from operator_dialog_core import classify_stop, BRANCH_COMPLETION, \
            RULE_CONFIRMED_COMPLETION  # noqa: E402
        result = classify_stop({
            "judge_verdict": "ЗАВЕРШЕНИЕ",
            "finish_reason": "stop",
            "autocontinue_cap": 9,
        })
        self.assertEqual(result["branch"], BRANCH_COMPLETION)
        self.assertEqual(result["rule"], RULE_CONFIRMED_COMPLETION)

    def test_signals_echo_rule_5(self):
        """signals правила 5 — {'judge_verdict': 'ЗАВЕРШЕНИЕ', 'finish_reason': 'stop'}."""
        from operator_dialog_core import classify_stop  # noqa: E402
        result = classify_stop({
            "judge_verdict": "ЗАВЕРШЕНИЕ",
            "finish_reason": "stop",
            "autocontinue_cap": 9,
        })
        self.assertEqual(result["signals"],
                         {"judge_verdict": "ЗАВЕРШЕНИЕ", "finish_reason": "stop"})


# ===================================================================
# R6 — Rule 6: guaranteed fallback
# ===================================================================

class TestRuleSixFallback(unittest.TestCase):
    """Правило 6: всё остальное → гарантированный fallback ДИАЛОГ rule 6."""

    def test_empty_facts_returns_dialog_rule_6(self):
        """Пустые facts {} — но при cap=0 срабатывает rule 4; проверяем fallback
        явным включённым автопродолжением (cap>0): {} сам по себе → rule 4,
        поэтому fallback тестируется с фактами без сигналов и без cap-истощения."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_FALLBACK  # noqa: E402
        # Все нейтральные defaults; cap=1, count=0 → 0>=False... 0>=1 False;
        # budget_ms=0 → time-клауза выключена → единственно возможный исход — rule 6.
        result = classify_stop({
            "autocontinue_count": 0,
            "autocontinue_cap": 1,
            "budget_ms": 0,
        })
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_FALLBACK)
        self.assertIsInstance(result["signals"], dict)

    def test_unknown_judge_verdict_returns_dialog_rule_6(self):
        """Неизвестное значение judge_verdict → не матчит правила 1/5 → rule 6 ДИАЛОГ."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_FALLBACK  # noqa: E402
        result = classify_stop({
            "judge_verdict": "ЧТО-ТО НЕИЗВЕСТНОЕ",
            "autocontinue_cap": 1,
            "budget_ms": 0,
        })
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_FALLBACK)

    def test_bare_empty_dict_falls_to_rule_4_not_raise(self):
        """Совсем пустой dict не поднимает исключений; результат корректной формы."""
        from operator_dialog_core import classify_stop  # noqa: E402
        result = classify_stop({})
        self.assertIn("branch", result)
        self.assertIn("rule", result)
        self.assertIn("signals", result)


# ===================================================================
# AI — Anti-injection invariants (critical)
# ===================================================================

class TestAntiInjection(unittest.TestCase):
    """Кросс-инварианты анти-инъекции: свободный текст судьи никогда не выбирает
    АВТОПРОДОЛЖЕНИЕ или ЗАВЕРШЕНИЕ без подтверждений."""

    def test_judge_autocontinue_without_live_work_is_dialog_rule_6(self):
        """judge_verdict=='АВТОПРОДОЛЖЕНИЕ' без live-work сигналов → ДИАЛОГ rule 6,
        НИКОГДА АВТОПРОДОЛЖЕНИЕ (АВТОПРОДОЛЖЕНИЕ только из правила 3)."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            BRANCH_AUTOCONTINUE, RULE_FALLBACK  # noqa: E402
        result = classify_stop({
            "judge_verdict": "АВТОПРОДОЛЖЕНИЕ",
            "autocontinue_cap": 9,
            "budget_ms": 0,
        })
        self.assertNotEqual(result["branch"], BRANCH_AUTOCONTINUE)
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_FALLBACK)

    def test_judge_completion_error_finish_reason_is_dialog_rule_6(self):
        """judge_verdict=='ЗАВЕРШЕНИЕ', finish_reason='error', кап не исчерпан →
        ДИАЛОГ rule 6, НИКОГДА ЗАВЕРШЕНИЕ."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            BRANCH_COMPLETION, RULE_FALLBACK  # noqa: E402
        result = classify_stop({
            "judge_verdict": "ЗАВЕРШЕНИЕ",
            "finish_reason": "error",
            "autocontinue_cap": 9,
            "budget_ms": 0,
        })
        self.assertNotEqual(result["branch"], BRANCH_COMPLETION)
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_FALLBACK)

    def test_judge_completion_none_finish_reason_is_dialog_rule_6(self):
        """judge_verdict=='ЗАВЕРШЕНИЕ' без finish_reason (None) → ДИАЛОГ rule 6."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            BRANCH_COMPLETION, RULE_FALLBACK  # noqa: E402
        result = classify_stop({
            "judge_verdict": "ЗАВЕРШЕНИЕ",
            "finish_reason": None,
            "autocontinue_cap": 9,
            "budget_ms": 0,
        })
        self.assertNotEqual(result["branch"], BRANCH_COMPLETION)
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_FALLBACK)

    def test_non_string_judge_verdict_never_raises_and_never_matches(self):
        """judge_verdict любого типа (не RU-строка) не бросает исключений и не матчит правила."""
        from operator_dialog_core import classify_stop, BRANCH_DIALOG, \
            RULE_FALLBACK  # noqa: E402
        result = classify_stop({
            "judge_verdict": 12345,
            "autocontinue_cap": 1,
            "budget_ms": 0,
        })
        self.assertEqual(result["branch"], BRANCH_DIALOG)
        self.assertEqual(result["rule"], RULE_FALLBACK)


# ===================================================================
# V — Validation of facts and field types
# ===================================================================

class TestValidation(unittest.TestCase):
    """Валидация входных данных: TypeError/ValueError по контракту."""

    def test_facts_not_dict_raises_type_error(self):
        """facts не dict (list, str, None, int) → TypeError."""
        from operator_dialog_core import classify_stop  # noqa: E402
        for bad in ([], "строка", None, 42, ("a",)):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(TypeError):
                    classify_stop(bad)

    def test_negative_int_fields_raise_value_error(self):
        """Отрицательные значения int-полей → ValueError."""
        from operator_dialog_core import classify_stop  # noqa: E402
        int_fields = ["pending_permissions", "unfinished_tools",
                      "autocontinue_count", "autocontinue_cap",
                      "elapsed_ms", "budget_ms"]
        for field in int_fields:
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    classify_stop({field: -1})

    def test_bool_passed_where_int_expected_raises_value_error(self):
        """bool там, где ожидается int → ValueError (bool НЕ принимается как int)."""
        from operator_dialog_core import classify_stop  # noqa: E402
        int_fields = ["pending_permissions", "unfinished_tools",
                      "autocontinue_count", "autocontinue_cap",
                      "elapsed_ms", "budget_ms"]
        for field in int_fields:
            for bad in (True, False):
                with self.subTest(field=field, bad=bad):
                    with self.assertRaises(ValueError):
                        classify_stop({field: bad})

    def test_non_integral_float_int_field_raises_value_error(self):
        """Float с дробной частью (2.5) в int-поле → ValueError."""
        from operator_dialog_core import classify_stop  # noqa: E402
        int_fields = ["pending_permissions", "unfinished_tools",
                      "autocontinue_count", "autocontinue_cap",
                      "elapsed_ms", "budget_ms"]
        for field in int_fields:
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    classify_stop({field: 2.5})

    def test_non_bool_in_bool_fields_raises_value_error(self):
        """Не-bool в bool-полях (awaiting=1, 'yes', None) → ValueError (строгая проверка)."""
        from operator_dialog_core import classify_stop  # noqa: E402
        bool_fields = ["awaiting", "stop_word", "active_step"]
        for field in bool_fields:
            for bad in (1, "yes", None, 0.0):
                with self.subTest(field=field, bad=repr(bad)):
                    with self.assertRaises(ValueError):
                        classify_stop({field: bad})

    def test_missing_keys_use_defaults_and_never_raise(self):
        """Пропуск любых ключей использует defaults и никогда не бросает исключений."""
        from operator_dialog_core import classify_stop  # noqa: E402
        try:
            classify_stop({})
            classify_stop({"judge_verdict": None})
        except Exception as exc:  # noqa: BLE001
            self.fail(f"classify_stop поднял исключение на defaults: {exc!r}")

    def test_str_value_in_int_field_raises_value_error(self):
        """Строковое значение в int-поле → ValueError."""
        from operator_dialog_core import classify_stop  # noqa: E402
        with self.assertRaises(ValueError):
            classify_stop({"autocontinue_cap": "три"})


# ===================================================================
# O — Ordering guarantees (literal order 1→2→3→4→5→6)
# ===================================================================

class TestOrderingGuarantees(unittest.TestCase):
    """Порядковые гарантии: правила вычисляются в буквальном порядке 1→…→6."""

    def test_live_work_plus_exhausted_cap_rule_3_wins(self):
        """Live-work И одновременно кап исчерпан → rule 3 выигрывает (буквальный
        порядок 3 до 4): АВТОПРОДОЛЖЕНИЕ. Классификатор — чистый signal-to-branch
        map; перепроверку капа делает TS-вызывающий слой (С9), не он."""
        from operator_dialog_core import classify_stop, BRANCH_AUTOCONTINUE, \
            RULE_LIVE_WORK  # noqa: E402
        result = classify_stop({
            "active_step": True,
            "autocontinue_count": 5,
            "autocontinue_cap": 5,
            "elapsed_ms": 10000,
            "budget_ms": 1000,
        })
        self.assertEqual(result["branch"], BRANCH_AUTOCONTINUE)
        self.assertEqual(result["rule"], RULE_LIVE_WORK)

    def test_rule_3_beats_rule_5_confirmation_claim(self):
        """Live-work + заявка о завершении (без finish_reason='stop') → rule 3
        (буквальный порядок 3 до 5)."""
        from operator_dialog_core import classify_stop, RULE_LIVE_WORK, \
            RULE_CONFIRMED_COMPLETION  # noqa: E402
        result = classify_stop({
            "pending_permissions": 1,
            "judge_verdict": "ЗАВЕРШЕНИЕ",
            "finish_reason": "stop",
            "autocontinue_cap": 9,
        })
        # Правило 3 стоит раньше правила 5 → АВТОПРОДОЛЖЕНИЕ.
        self.assertEqual(result["rule"], RULE_LIVE_WORK)
        self.assertNotEqual(result["rule"], RULE_CONFIRMED_COMPLETION)


if __name__ == "__main__":
    unittest.main()