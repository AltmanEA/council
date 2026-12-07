#!/usr/bin/env python3
"""Tests for question_gate_judge: builder, interpreter, and merger layers.

Anti-reversed-TDD: tools/question_gate_judge.py does NOT exist yet.
All tests expect ImportError/ModuleNotFoundError on import.
After implementation they must turn green (PASS).

Contract reference: sessions/../impl-run-2026-12-07T14-30-1/target-task.md S1-S3.
"""
import copy
import os
import sys
import unittest

# -- sys.path-preparation (same pattern as test_question_gate.py) ---------------
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

# Top-level import — FAILS when module is absent (anti-reversed-TDD guarantee).
# When question_gate_judge.py exists this line succeeds; before that,
# the test runner exits with ImportError and exit code != 0.
from question_gate_judge import (       # noqa: E402
    build_decision_request,
    interpret_answers,
    merge_verdict,
    DEFAULT_JUDGE_MODEL,
    JUDGE_CHECK_NAMES,
    PROBABILITY_FAIL_BELOW,
    UNAVAILABLE_CHECK,
)


# ===================================================================
# T1 -- build_decision_request
# ===================================================================

class TestBuildDecisionRequest(unittest.TestCase):
    """Построение запроса к модели-судье."""

    def test_payload_has_exactly_three_keys(self):
        result = build_decision_request(
            "Какой подход выбрать?", [{"label": "A", "pros": "ok", "cons": "no"}])
        self.assertEqual(sorted(result.keys()), ["input", "model", "questions"])

    def test_input_is_list_of_one_text_entry(self):
        result = build_decision_request(
            "Что делать?", [{"label": "A", "pros": "p", "cons": "c"}])
        input_data = result["input"]
        self.assertIsInstance(input_data, list)
        self.assertEqual(len(input_data), 1)
        self.assertEqual(input_data[0].get("type"), "text")
        self.assertIn("text", input_data[0])

    def test_composite_equals_imported_builder(self):
        q = ("Как выбрать технологию?\n\n**Термины:**\nterm.\n\n"
             "Что требуется от оператора: выбрать.")
        opts = [
            {"label": "A", "pros": "Просто", "cons": "Не масштабируется"},
            {"label": "B", "pros": "Надёжно", "cons": "Дорого"},
        ]
        result = build_decision_request(q, opts)
        from question_gate import _build_composite_lines
        expected = "\n".join(_build_composite_lines(q, opts))
        actual = result["input"][0]["text"]
        self.assertEqual(actual, expected)

    def test_three_questions_in_judge_check_names_order(self):
        result = build_decision_request(
            "Тест", [{"label": "X", "pros": "y", "cons": "z"}])
        qs = result["questions"]
        self.assertEqual(len(qs), 3)
        expected_names = list(JUDGE_CHECK_NAMES)
        actual_names = [q_obj["name"] for q_obj in qs]
        self.assertEqual(actual_names, expected_names)

    def test_each_question_has_exactly_four_keys(self):
        result = build_decision_request(
            "Вопрос", [{"label": "L", "pros": "p", "cons": "c"}])
        for q_obj in result["questions"]:
            self.assertEqual(sorted(q_obj.keys()),
                             ["criteria", "instructions", "name", "type"])

    def test_question_type_predicate(self):
        result = build_decision_request(
            "Вопрос", [{"label": "L", "pros": "p", "cons": "c"}])
        for q_obj in result["questions"]:
            self.assertEqual(q_obj["type"], "predicate")

    def test_criteria_structure_true_false_only(self):
        result = build_decision_request(
            "Вопрос", [{"label": "L", "pros": "p", "cons": "c"}])
        for q_obj in result["questions"]:
            self.assertEqual(sorted(q_obj["criteria"].keys()),
                             ["false", "true"])
            self.assertIsInstance(q_obj["criteria"]["true"], str)
            self.assertIsInstance(q_obj["criteria"]["false"], str)

    def test_full_first_question_matches_canonical_texts(self):
        """judge-clarity full match against canonical texts."""
        result = build_decision_request(
            "Какую архитектуру выбрать?",
            [{"label": "A", "pros": "Быстро", "cons": "Хрупко"}])
        questions = result["questions"]
        self.assertEqual(questions[0]["name"], JUDGE_CHECK_NAMES[0])
        self.assertEqual(questions[0]["type"], "predicate")
        exp_true = "Смысл обращения ясен без дополнительного контекста."
        exp_false = "Для понимания нужны расшифровки жаргона или контекст сессии."
        self.assertEqual(questions[0]["criteria"]["true"], exp_true)
        self.assertEqual(questions[0]["criteria"]["false"], exp_false)

    def test_model_default_equals_constant(self):
        result = build_decision_request(
            "Тест", [{"label": "A", "pros": "p", "cons": "c"}])
        self.assertEqual(result["model"], DEFAULT_JUDGE_MODEL)

    def test_model_parameter_override(self):
        result = build_decision_request(
            "Тест", [{"label": "A", "pros": "p", "cons": "c"}], model="custom/x")
        self.assertEqual(result["model"], "custom/x")

    def test_model_none_uses_default(self):
        result = build_decision_request(
            "Тест", [{"label": "A", "pros": "p", "cons": "c"}], model=None)
        self.assertEqual(result["model"], DEFAULT_JUDGE_MODEL)

    def test_names_are_unique(self):
        result = build_decision_request(
            "Тест", [{"label": "A", "pros": "p", "cons": "c"}])
        names = [q_obj["name"] for q_obj in result["questions"]]
        self.assertEqual(len(names), len(set(names)))

    def test_question_text_not_str_raises_typeerror(self):
        with self.assertRaises(TypeError):
            build_decision_request(123, [{"label": "A", "pros": "p", "cons": "c"}])

    def test_options_not_list_raises_typeerror(self):
        with self.assertRaises(TypeError):
            build_decision_request("Вопрос", "not a list")

    def test_model_int_raises_typeerror(self):
        with self.assertRaises(TypeError):
            build_decision_request("Вопрос",
                [{"label": "A", "pros": "p", "cons": "c"}], model=42)

    def test_model_empty_string_allowed(self):
        result = build_decision_request(
            "Вопрос", [{"label": "A", "pros": "p", "cons": "c"}], model="")
        self.assertEqual(result["model"], "")


# ===================================================================
# T2 -- interpret_answers predicate answers
# ===================================================================

class TestInterpretAnswersPredicate(unittest.TestCase):
    """Predicate answer interpretation."""

    def test_probability_below_threshold_causes_flag(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.2}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-clarity")
        self.assertIn("0.20", r[0]["detail"])
        self.assertIn("ниже порога", r[0]["detail"])

    def test_probability_at_threshold_not_flagged(self):
        """p=0.5 -> NOT flagged (strict <)."""
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.5}])
        self.assertEqual(len(r), 0)

    def test_probability_slightly_below_flagged(self):
        """p=0.49 -> flagged (0.49 < 0.5)."""
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.49}])
        self.assertEqual(len(r), 1)
        self.assertIn("0.49", r[0]["detail"])
        self.assertIn("ниже порога", r[0]["detail"])

    def test_probability_one_no_flag(self):
        """p=1.0 -> no reason."""
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 1.0}])
        self.assertEqual(len(r), 0)

    def test_probability_zero_flagged(self):
        """p=0.0 -> flagged (0.0 < 0.5)."""
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.0}])
        self.assertEqual(len(r), 1)
        self.assertIn("0.00", r[0]["detail"])

    def test_probability_format_two_decimals(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-justification", "probability": 0.3}])
        self.assertIn("0.30", r[0]["detail"])

    def test_all_three_checks_triggered(self):
        """All three checks below threshold -> 3 reasons."""
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.1},
            {"type": "predicate", "name": "judge-justification", "probability": 0.2},
            {"type": "predicate", "name": "judge-terms", "probability": 0.3},
        ])
        self.assertEqual(len(r), 3)

    def test_bool_probability_judge_unavailable(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": True}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-unavailable")
        self.assertIn("judge-clarity", r[0]["detail"])
        self.assertIn("недопустимый probability", r[0]["detail"])

    def test_bool_false_probability_judge_unavailable(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-terms", "probability": False}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-unavailable")
        self.assertIn("judge-terms", r[0]["detail"])

    def test_missing_probability_key(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity"}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-unavailable")
        self.assertIn("judge-clarity", r[0]["detail"])

    def test_probability_as_string(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": "0.5"}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-unavailable")

    def test_probability_outside_range_high(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 1.5}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-unavailable")

    def test_negative_probability_outside_range(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": -0.1}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-unavailable")

    def test_unknown_name_ignored(self):
        r = interpret_answers([
            {"type": "predicate", "name": "unknown-check", "probability": 0.1}])
        self.assertEqual(len(r), 0)

    def test_unknown_error_ignored(self):
        r = interpret_answers([
            {"type": "error", "name": "unknown-check", "reason": "some err"}])
        self.assertEqual(len(r), 0)


# ===================================================================
# T3 -- interpret_answers error answers
# ===================================================================

class TestInterpretAnswersError(unittest.TestCase):
    """Error answer interpretation."""

    def test_error_with_reason(self):
        r = interpret_answers([
            {"type": "error", "name": "judge-clarity", "reason": "API timeout"}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-unavailable")
        self.assertIn("API timeout", r[0]["detail"])

    def test_error_without_reason_but_with_message(self):
        r = interpret_answers([
            {"type": "error", "name": "judge-justification",
             "message": "Model not found"}])
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["detail"], "judge-justification: Model not found")

    def test_error_without_reason_or_message(self):
        r = interpret_answers([
            {"type": "error", "name": "judge-terms"}])
        self.assertEqual(len(r), 1)
        self.assertIn("нет причины", r[0]["detail"])

    def test_error_unknown_name_ignored(self):
        r = interpret_answers([
            {"type": "error", "name": "fake-check", "reason": "err"}])
        self.assertEqual(len(r), 0)

    def test_error_reason_preferred_over_message(self):
        r = interpret_answers([
            {"type": "error", "name": "judge-clarity",
             "reason": "API timeout", "message": "fallback msg"}])
        self.assertIn("API timeout", r[0]["detail"])
        self.assertNotIn("fallback msg", r[0]["detail"])


# ===================================================================
# T4 -- interpret_answers type filtering, absent names
# ===================================================================

class TestInterpretAnswersFilters(unittest.TestCase):
    """Type filtering: choice/score/json, unknown names, absent names."""

    def test_choice_type_ignored(self):
        r = interpret_answers([
            {"type": "choice", "name": "judge-clarity", "value": "A"}])
        self.assertEqual(len(r), 0)

    def test_score_type_ignored(self):
        r = interpret_answers([
            {"type": "score", "name": "judge-clarity", "score": 80}])
        self.assertEqual(len(r), 0)

    def test_json_type_ignored(self):
        r = interpret_answers([
            {"type": "json", "name": "judge-clarity", "value": {"a": 1}}])
        self.assertEqual(len(r), 0)

    def test_absent_name_no_reason(self):
        """Absent expected name -> NO reason (does not block)."""
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.9},
            {"type": "predicate", "name": "judge-terms", "probability": 0.9},
        ])
        self.assertEqual(len(r), 0)

    def test_absent_name_does_not_block_others(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.9},
            {"type": "predicate", "name": "judge-terms", "probability": 0.1},
        ])
        self.assertEqual(len(r), 1)
        self.assertIn("judge-terms", r[0]["detail"])

    def test_nonpredicate_type_does_not_consume_name_slot(self):
        """non-predicate answer (choice/score/json) не должен «забирать» имя у
        последующего predicate — первое в judge-clarity решает."""
        r = interpret_answers([
            {"type": "choice", "name": "judge-clarity", "value": "A"},
            {"type": "predicate", "name": "judge-clarity", "probability": 0.1},
        ])
        # choice проигнорирован; predicate p=0.1 → причина с check=judge-clarity
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["check"], "judge-clarity")


# ===================================================================
# T5 -- interpret_answers duplicates and ordering
# ===================================================================

class TestInterpretAnswersDuplicatesAndOrdering(unittest.TestCase):
    """Duplicate names, sorting, result ordering."""

    def test_duplicate_first_wins_pass(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.9},
            {"type": "predicate", "name": "judge-clarity", "probability": 0.1},
        ])
        self.assertEqual(len(r), 0)

    def test_duplicate_first_wins_fail(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-clarity", "probability": 0.1},
            {"type": "predicate", "name": "judge-clarity", "probability": 0.9},
        ])
        self.assertEqual(len(r), 1)
        self.assertIn("judge-clarity", r[0]["detail"])

    def test_sort_order_by_check_alpha(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-terms", "probability": 0.1},
            {"type": "predicate", "name": "judge-clarity", "probability": 0.1},
            {"type": "predicate", "name": "judge-justification", "probability": 0.1},
        ])
        checks = [item["check"] for item in r]
        self.assertEqual(checks, sorted(checks))

    def test_stable_sort_same_check(self):
        r = interpret_answers([
            {"type": "error", "name": "judge-clarity", "reason": "first"},
            {"type": "error", "name": "judge-clarity", "reason": "second"},
        ])
        self.assertEqual(len(r), 1)

    def test_mixed_types_sorted(self):
        r = interpret_answers([
            {"type": "predicate", "name": "judge-terms", "probability": 0.1},
            {"type": "error", "name": "judge-clarity", "reason": "err"},
            {"type": "predicate", "name": "judge-clarity", "probability": 0.1},
        ])
        checks = [item["check"] for item in r]
        self.assertEqual(checks, sorted(checks))


# ===================================================================
# T6 -- interpret_answers TypeError edges
# ===================================================================

class TestInterpretAnswersTypeErrors(unittest.TestCase):
    """Argument type validation for interpret_answers."""

    def test_answers_not_list_raises_typeerror(self):
        with self.assertRaises(TypeError):
            interpret_answers("not a list")

    def test_answers_dict_raises_typeerror(self):
        with self.assertRaises(TypeError):
            interpret_answers({"key": "val"})

    def test_element_not_dict_raises_typeerror(self):
        with self.assertRaises(TypeError):
            interpret_answers([{"type": "predicate"}, 42])

    def test_multiple_bad_elements_raises_once(self):
        with self.assertRaises(TypeError):
            interpret_answers(["bad", {"type": "x"}, None, 123])


# ===================================================================
# T7 -- merge_verdict
# ===================================================================

class TestMergeVerdict(unittest.TestCase):
    """Merging deterministic verdict with judge reasons."""

    def test_pass_with_empty_judge_reasons(self):
        det_result = {"verdict": "PASS", "reasons": []}
        r = merge_verdict(det_result, [])
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(r["reasons"], [])

    def test_pass_with_judge_reasons_appended(self):
        det_result = {"verdict": "PASS",
                      "reasons": [{"check": "gloss", "detail": "t1: unglossed"}]}
        judge_reasons = [{"check": "judge-unavailable",
                          "detail": "judge-clarity: ..."}]
        r = merge_verdict(det_result, judge_reasons)
        self.assertEqual(r["verdict"], "PASS")
        self.assertEqual(len(r["reasons"]), 2)
        self.assertEqual(r["reasons"][0]["check"], "gloss")
        self.assertEqual(r["reasons"][1]["check"], "judge-unavailable")

    def test_fail_with_empty_judge_reasons(self):
        det_result = {"verdict": "FAIL",
                      "reasons": [{"check": "terms-block", "detail": "empty"}]}
        r = merge_verdict(det_result, [])
        self.assertEqual(r["verdict"], "FAIL")
        self.assertEqual(len(r["reasons"]), 1)
        self.assertEqual(r["reasons"][0]["check"], "terms-block")

    def test_fail_with_judge_reasons_appended(self):
        det_result = {"verdict": "FAIL",
                      "reasons": [{"check": "cyrillic-share", "detail": "low"}]}
        judge_reasons = [{"check": "judge-terms",
                          "detail": "0.20 ниже порога"}]
        r = merge_verdict(det_result, judge_reasons)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertEqual(len(r["reasons"]), 2)

    def test_deterministic_reasons_come_first(self):
        det_result = {"verdict": "PASS", "reasons": [
            {"check": "operator-request", "detail": "missing"},
            {"check": "cyrillic-share", "detail": "low"},
        ]}
        judge_reasons = [
            {"check": "judge-unavailable", "detail": "judge-terms: err"},
            {"check": "judge-clarity", "detail": "0.30 ниже порога"},
        ]
        r = merge_verdict(det_result, judge_reasons)
        self.assertEqual(r["reasons"][0]["check"], "operator-request")
        self.assertEqual(r["reasons"][1]["check"], "cyrillic-share")
        self.assertEqual(r["reasons"][2]["check"], "judge-unavailable")
        self.assertEqual(r["reasons"][3]["check"], "judge-clarity")

    def test_merge_does_not_mutate_det_result(self):
        det_result = {"verdict": "PASS", "reasons": [{"check": "g", "detail": "d"}]}
        judge_reasons = [{"check": "j", "detail": "j"}]
        det_copy = copy.deepcopy(det_result)
        judge_copy = copy.deepcopy(judge_reasons)
        merge_verdict(det_result, judge_reasons)
        self.assertEqual(det_result, det_copy)
        self.assertEqual(judge_reasons, judge_copy)

    def test_new_dict_returned(self):
        det_result = {"verdict": "PASS", "reasons": []}
        r = merge_verdict(det_result, [])
        self.assertIsNot(r, det_result)
        self.assertIsNot(r["reasons"], det_result["reasons"])

    def test_verdict_never_changes_due_to_judge(self):
        det_result = {"verdict": "PASS", "reasons": []}
        judge_reasons = [
            {"check": "judge-unavailable", "detail": "unavailable"},
            {"check": "judge-clarity", "detail": "0.10 ниже порога"},
        ]
        r = merge_verdict(det_result, judge_reasons)
        self.assertEqual(r["verdict"], "PASS")

    def test_keyerror_missing_verdict(self):
        with self.assertRaises(KeyError):
            merge_verdict({"reasons": []}, [])

    def test_keyerror_missing_reasons(self):
        with self.assertRaises(KeyError):
            merge_verdict({"verdict": "PASS"}, [])

    def test_typeerror_det_not_dict(self):
        with self.assertRaises(TypeError):
            merge_verdict("not a dict", [])

    def test_typeerror_det_list(self):
        with self.assertRaises(TypeError):
            merge_verdict([], [])

    def test_typeerror_judge_not_list(self):
        det_result = {"verdict": "PASS", "reasons": []}
        with self.assertRaises(TypeError):
            merge_verdict(det_result, "not a list")

    def test_typeerror_judge_dict(self):
        det_result = {"verdict": "PASS", "reasons": []}
        with self.assertRaises(TypeError):
            merge_verdict(det_result, {})


# ===================================================================
# T8 -- Composite integration with real question_gate calls
# ===================================================================

class TestCompositeIntegration(unittest.TestCase):
    """Integration with question_gate._build_composite_lines."""

    def test_composite_includes_label_lines(self):
        composite = build_decision_request(
            "Выбери вариант:",
            [{"label": "Первый", "pros": "быстро", "cons": "хрупко"},
             {"label": "Второй", "pros": "надёжно", "cons": "дорого"}]
        )["input"][0]["text"]
        self.assertIn("Первый", composite)
        self.assertIn("Второй", composite)

    def test_composite_includes_pros_cons_from_options(self):
        composite = build_decision_request(
            "Текст",
            [{"label": "A", "pros": "хорошо", "cons": "плохо"}]
        )["input"][0]["text"]
        self.assertIn("хорошо", composite)
        self.assertIn("плохо", composite)

    def test_composite_for_empty_options(self):
        q = "Строка первый\nСтрока вторая\n"
        opts = []
        result = build_decision_request(q, opts)
        from question_gate import _build_composite_lines
        expected = "\n".join(_build_composite_lines(q, opts))
        self.assertEqual(result["input"][0]["text"], expected)

    def test_labels_extracted_from_multiline_question(self):
        composite = build_decision_request(
            "**Термины:**\nterm definition.\n\n"
            "Что требуется от оператора: выбрать.",
            [{"label": "Var", "pros": "yes", "cons": "no"}]
        )["input"][0]["text"]
        self.assertIn("Var", composite)


if __name__ == "__main__":
    unittest.main()
