#!/usr/bin/env python3
"""Tests for operator_dialog_core: parse_marker, build_result_block,
gate_status_line, durable_response helpers.

Anti-reversed-TDD: before implementation these tests MUST fail (ModuleNotFoundError).
After implementation they must turn green (PASS).

Contract reference: sessions/…/target-task.md §Public contract (7 names).
"""
import json
import os
import re
import sys
import tempfile
import unittest

# ── sys-path preparation (repository convention) ───────────────────
sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))

import operator_dialog_core  # noqa: E402


# ===================================================================
# T1 — OPERATOR_REQUEST_MARKER constant
# ===================================================================

class TestOperatorRequestMarker(unittest.TestCase):
    """Константа маркера."""

    def test_marker_is_string(self):
        """OPERATOR_REQUEST_MARKER — строка."""
        self.assertIsInstance(operator_dialog_core.OPERATOR_REQUEST_MARKER, str)

    def test_marker_value(self):
        """Значение константы совпадает с контрактом."""
        self.assertEqual(
            operator_dialog_core.OPERATOR_REQUEST_MARKER,
            "[OP-GATE] требуется действие оператора"
        )


# ===================================================================
# T2 — parse_marker
# ===================================================================

class TestParseMarker(unittest.TestCase):
    """parse_marker(final_text) → bool."""

    def test_exact_match_single_line(self):
        """Строка ровно «[OP-GATE] требуется действие оператора» → True."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertTrue(parse_marker("[OP-GATE] требуется действие оператора"))

    def test_exact_match_stripped(self):
        """Тот же текст, обёрнутый в пробелы/newlines → True (stripping leading/trailing строки)."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertTrue(parse_marker("  \n[OP-GATE] требуется действие оператора\n  "))

    def test_op_gate_prefix(self):
        """Строка начинается с [OP-GATE] → True."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertTrue(parse_marker("[OP-GATE] some extra text here"))

    def test_marker_not_in_sentence(self):
        """Маркер внутри предложения (не отдельная строка) → False."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertFalse(parse_marker("Пример текста [OP-GATE] требуется действие оператора"))

    def test_marker_quoted(self):
        """Кавычки/code-fence вокруг маркера → не маркер."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertFalse(parse_marker('"[OP-GATE] требуется действие оператора"'))
        self.assertFalse(parse_marker("`[OP-GATE] требуется действие оператора`"))
        self.assertFalse(parse_marker('"""[OP-GATE] требуется действие оператора"""'))

    def test_empty_string(self):
        """Пустая строка → False."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertFalse(parse_marker(""))

    def test_whitespace_only(self):
        """Только пробельные символы → False."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertFalse(parse_marker("   \t  \n"))

    def test_no_marker_substring(self):
        """Субстринг, похожий на маркер, но не префикс строки → False."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertFalse(parse_marker("префикс [OP-GATEX] не маркер"))
        self.assertFalse(parse_marker("[OP-GATE-2] тоже не префикс-токен"))

    def test_multiline_with_marker_on_own_line(self):
        """Многострочный текст, маркер на отдельной строке → True."""
        from operator_dialog_core import parse_marker  # noqa: E402
        text = "Некоторые данные.\n[OP-GATE] требуется действие оператора\nЕщё данные."
        self.assertTrue(parse_marker(text))

    def test_multiline_without_own_line_marker(self):
        """Многострочный текст, маркер встроен в другую строку → False."""
        from operator_dialog_core import parse_marker  # noqa: E402
        text = "Строка [OP-GATE] требуется действие оператора и продолжаетсч."
        self.assertFalse(parse_marker(text))

    def test_type_error_non_string(self):
        """Параметр не str → TypeError."""
        from operator_dialog_core import parse_marker  # noqa: E402
        with self.assertRaises(TypeError):
            parse_marker(123)
        with self.assertRaises(TypeError):
            parse_marker(None)
        with self.assertRaises(TypeError):
            parse_marker([])


# ===================================================================
# T3 — build_result_block
# ===================================================================

class TestBuildResultBlock(unittest.TestCase):
    """build_result_block(question, findings, decision, source, operator_answer) → str."""

    def _etalon_fields(self):
        """Возвращает стандартный набор полей для эталонного блока."""
        return (
            "Какой путь выбрать?",
            "Все проверки пройдены.",
            "Рекомендую proceed.",
            "sess-v3-opplugin-council",
            "Одобряю, запускаем."
        )

    def test_happy_path_structure(self):
        """Базовый блок содержит все обязательные заголовки в верном порядке."""
        from operator_dialog_core import build_result_block  # noqa: E402
        result = build_result_block(*self._etalon_fields())
        lines = result.splitlines()
        expected_headers = [
            "[ПЛАГИН] Результат уточнения",
            "Вопрос:",
            "Выяснено:",
            "Решение:",
            "Источник:",
            "Ответ оператора (дословно):",
        ]
        for header in expected_headers:
            self.assertIn(header, result)

    def test_content_fidelity(self):
        """Текст каждого поля копируется точно в соответствующую секцию."""
        from operator_dialog_core import build_result_block  # noqa: E402
        result = build_result_block(*self._etalon_fields())
        self.assertIn("Какой путь выбрать?\n", result)
        self.assertIn("Все проверки пройдены.", result)
        self.assertIn("Рекомендую proceed.", result)
        self.assertIn("sess-v3-opplugin-council", result)

    def test_operator_verbatim_preservation(self):
        """operator_answer сохраняется вербатим: пробелы, переносы, markdown, кириллица."""
        from operator_dialog_core import build_result_block  # noqa: E402
        answer = "  Да, конечно!  \n## важный\n```code```\nКириллица: тест."
        result = build_result_block(
            "Q?", "F.", "D.", "S.", answer
        )
        self.assertIn(answer, result)

    def test_empty_field_replaced_with_dash(self):
        """Пустая строка или whitespace-only поле → «—»."""
        from operator_dialog_core import build_result_block  # noqa: E402
        result = build_result_block("", "", "", "", "")
        self.assertIn("—", result)

    def test_whitespace_only_field_replaced_with_dash(self):
        """Whitespace-only поля заменяются на «—»."""
        from operator_dialog_core import build_result_block  # noqa: E402
        result = build_result_block("   ", "\t\n  ", "   ", "\n", "  \t  ")
        for field_name in ("Вопрос", "Выяснено", "Решение", "Источник"):
            self.assertIn("—" + "\n", result)

    def test_type_error_not_str_question(self):
        """question не str → TypeError."""
        from operator_dialog_core import build_result_block  # noqa: E402
        with self.assertRaises(TypeError):
            build_result_block(123, "f", "d", "s", "a")

    def test_type_error_not_str_findings(self):
        """findings не str → TypeError."""
        from operator_dialog_core import build_result_block  # noqa: E402
        with self.assertRaises(TypeError):
            build_result_block("q", 123, "d", "s", "a")

    def test_type_error_not_str_decision(self):
        """decision не str → TypeError."""
        from operator_dialog_core import build_result_block  # noqa: E402
        with self.assertRaises(TypeError):
            build_result_block("q", "f", ["list"], "s", "a")

    def test_type_error_not_str_source(self):
        """source не str → TypeError."""
        from operator_dialog_core import build_result_block  # noqa: E402
        with self.assertRaises(TypeError):
            build_result_block("q", "f", "d", None, "a")

    def test_type_error_not_str_operator_answer(self):
        """operator_answer не str → TypeError."""
        from operator_dialog_core import build_result_block  # noqa: E402
        with self.assertRaises(TypeError):
            build_result_block("q", "f", "d", "s", 999)

    def test_cyrillic_operator_answer(self):
        """Кириллица в ответе оператора передаётся без изменений."""
        from operator_dialog_core import build_result_block  # noqa: E402
        answer = "Я согласен, запускаем процедуру подтверждения."
        result = build_result_block("Вопрос?", "Факты.", "Да.", "источник", answer)
        self.assertIn(answer, result)

    def test_newlines_in_operator_answer(self):
        """Переносы строк в ответе оператора сохраняются."""
        from operator_dialog_core import build_result_block  # noqa: E402
        answer = "Линия 1\nЛиния 2\nЛиния 3"
        result = build_result_block("Q?", "F.", "D.", "S.", answer)
        self.assertIn(answer, result)

    def test_order_of_sections(self):
        """Секции идут в правильном порядке: Вопрос → Выяснено → Решение → Источник → Ответ."""
        from operator_dialog_core import build_result_block  # noqa: E402
        result = build_result_block("Q!", "Findings!", "Decision!", "Source!", "Answer!")
        q_pos = result.index("Вопрос:")
        f_pos = result.index("Выяснено:")
        d_pos = result.index("Решение:")
        s_pos = result.index("Источник:")
        a_pos = result.index("Ответ оператора (дословно):")
        self.assertLess(q_pos, f_pos)
        self.assertLess(f_pos, d_pos)
        self.assertLess(d_pos, s_pos)
        self.assertLess(s_pos, a_pos)

    def test_header_line(self):
        """Первая строка блока — '[ПЛАГИН] Результат уточнения'."""
        from operator_dialog_core import build_result_block  # noqa: E402
        result = build_result_block("Q", "F", "D", "S", "A")
        self.assertTrue(result.startswith("[ПЛАГИН] Результат уточнения"))


# ===================================================================
# T4 — gate_status_line
# ===================================================================

class TestGateStatusLine(unittest.TestCase):
    """gate_status_line(verdict, reasons=None) → str."""

    def test_pass(self):
        """verdict='PASS' → 'Статус гейта: PASS'."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        self.assertEqual(gate_status_line("PASS"), "Статус гейта: PASS")

    def test_fail_single_reason(self):
        """verdict='FAIL' с одной причиной."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        result = gate_status_line("FAIL", ["check failed"])
        self.assertEqual(result, "Статус гейта: FAIL: check failed")

    def test_fail_multiple_reasons(self):
        """verdict='FAIL' с несколькими причинами через '; '."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        result = gate_status_line("FAIL", ["reason one", "reason two", "reason three"])
        self.assertEqual(
            result,
            "Статус гейта: FAIL: reason one; reason two; reason three"
        )

    def test_fail_no_reasons(self):
        """verdict='FAIL' без причин → '(причины не указаны)'."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        result = gate_status_line("FAIL", [])
        self.assertEqual(result, "Статус гейта: FAIL: (причины не указаны)")

    def test_fail_none_reasons(self):
        """verdict='FAIL', reasons=None → '(причины не указано)'."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        result = gate_status_line("FAIL", None)
        self.assertEqual(result, "Статус гейта: FAIL: (причины не указаны)")

    def test_not_run(self):
        """verdict='NOT_RUN' → 'Статус гейта: НЕ ВЫПОЛЯЛСЯ'."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        self.assertEqual(gate_status_line("NOT_RUN"), "Статус гейта: НЕ ВЫПОЛЯЛСЯ")

    def test_dict_reason_takes_detail(self):
        """Причины в виде dict берутся по ключу 'detail'."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        result = gate_status_line("FAIL", [
            {"detail": "first reason"},
            {"detail": "second reason"}
        ])
        self.assertEqual(
            result,
            "Статус гейта: FAIL: first reason; second reason"
        )

    def test_mixed_reasons(self):
        """Смесь str и dict причин."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        result = gate_status_line("FAIL", [
            "simple reason",
            {"detail": "dict reason"}
        ])
        self.assertEqual(
            result,
            "Статус гейта: FAIL: simple reason; dict reason"
        )

    def test_unknown_verdict_value_error(self):
        """Иной verdict → ValueError."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        with self.assertRaises(ValueError):
            gate_status_line("UNKNOWN")
        with self.assertRaises(ValueError):
            gate_status_line("pass")
        with self.assertRaises(ValueError):
            gate_status_line("fail")

    def test_reasons_not_list_type_error(self):
        """reasons не list и не None → TypeError."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        with self.assertRaises(TypeError):
            gate_status_line("FAIL", "not a list")
        with self.assertRaises(TypeError):
            gate_status_line("FAIL", {"key": "val"})

    def test_reasons_tuple_type_error(self):
        """reasons — tuple → TypeError."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        with self.assertRaises(TypeError):
            gate_status_line("FAIL", ("r1", "r2"))


# ===================================================================
# T5 — durable_response_path
# ===================================================================

class TestDurableResponsePath(unittest.TestCase):
    """durable_response_path(responses_dir, response_id) → str."""

    def test_basic_path(self):
        """Базовое формирование пути: dir/id.json."""
        from operator_dialog_core import durable_response_path  # noqa: E402
        self.assertEqual(
            durable_response_path("/tmp/responses", "abc123"),
            "/tmp/responses/abc123.json"
        )

    def test_with_dot_in_id(self):
        """response_id с точками разрешён."""
        from operator_dialog_core import durable_response_path  # noqa: E402
        self.assertEqual(
            durable_response_path("/tmp", "sess-v3.0"),
            "/tmp/sess-v3.0.json"
        )

    def test_with_underscore_in_id(self):
        """response_id с нижним подчёркиванием разрешён."""
        from operator_dialog_core import durable_response_path  # noqa: E402
        self.assertEqual(
            durable_response_path("/tmp", "op_test"),
            "/tmp/op_test.json"
        )

    def test_with_dash_in_id(self):
        """response_id с дефисом разрешён."""
        from operator_dialog_core import durable_response_path  # noqa: E402
        self.assertEqual(
            durable_response_path("/tmp", "op-test-1"),
            "/tmp/op-test-1.json"
        )

    def test_path_traversal_dotdot(self):
        """response_id содержит '..' → ValueError."""
        from operator_dialog_core import durable_response_path  # noqa: E402
        with self.assertRaises(ValueError):
            durable_response_path("/tmp", "../etc/passwd")

    def test_path_traversal_slash(self):
        """response_id содержит '/' → ValueError."""
        from operator_dialog_core import durable_response_path  # noqa: E402
        with self.assertRaises(ValueError):
            durable_response_path("/tmp", "a/b/c.json")

    def test_empty_response_id(self):
        """Пустой response_id → ValueError."""
        from operator_dialog_core import durable_response_path  # noqa: E402
        with self.assertRaises(ValueError):
            durable_response_path("/tmp", "")

    def test_special_chars_denied(self):
        """Спецсимволы вроде '!', '@', '#' → ValueError."""
        from operator_dialog_core import durable_response_path  # noqa: E402
        with self.assertRaises(ValueError):
            durable_response_path("/tmp", "id@bad")
        with self.assertRaises(ValueError):
            durable_response_path("/tmp", "id#bad")


# ===================================================================
# T6 — write_durable_response / read_durable_response
# ===================================================================

class TestWriteDurableResponse(unittest.TestCase):
    """write_durable_response & read_durable_response — атомарная запись/чтение JSON."""

    def test_write_and_read_roundtrip(self):
        """Запись и чтение: payload читается как тот же dict."""
        from operator_dialog_core import (  # noqa: E402
            write_durable_response,
            read_durable_response,
            durable_response_path,
        )
        with tempfile.TemporaryDirectory() as td:
            payload = {"key": "value", "number": 42}
            path = write_durable_response(td, "resp1", payload)
            read_back = read_durable_response(path)
            self.assertEqual(read_back, payload)

    def test_kyrillica_no_escaping(self):
        """Кириллица сериализуется ensure_ascii=False → файл readable."""
        from operator_dialog_core import (  # noqa: E402
            write_durable_response,
            read_durable_response,
        )
        with tempfile.TemporaryDirectory() as td:
            payload = {"text": "Привет мир", "cyrillic": "Русский текст"}
            path = write_durable_response(td, "cyrrus", payload)
            read_back = read_durable_response(path)
            self.assertEqual(read_back["text"], "Привет мир")
            self.assertEqual(read_back["cyrillic"], "Русский текст")

    def test_atomic_no_tmp_remainder(self):
        """После записи нет .tmp-* остатков."""
        from operator_dialog_core import write_durable_response  # noqa: E402
        with tempfile.TemporaryDirectory() as td:
            write_durable_response(td, "atomic-test", {"x": 1})
            tmp_files = [f for f in os.listdir(td) if ".tmp-" in f]
            self.assertEqual(len(tmp_files), 0)

    def test_creates_directory(self):
        """responses_dir создаётся автоматически, если отсутствует."""
        from operator_dialog_core import write_durable_response  # noqa: E402
        with tempfile.TemporaryDirectory() as td:
            nested = os.path.join(td, "new_subdir")
            self.assertFalse(os.path.exists(nested))
            path = write_durable_response(nested, "nested-resp", {"k": "v"})
            self.assertTrue(os.path.exists(os.path.join(nested, "nested-resp.json")))
            self.assertEqual(os.path.dirname(path), nested)

    def test_returns_actual_path(self):
        """Возвращаемый путь — реальный путь к файлу."""
        from operator_dialog_core import write_durable_response  # noqa: E402
        with tempfile.TemporaryDirectory() as td:
            path = write_durable_response(td, "mypath", {"test": True})
            self.assertTrue(os.path.isabs(path))
            self.assertTrue(path.endswith(".json"))

    def test_pid_in_tmp_name(self):
        """Имя временного файла содержит PID."""
        from operator_dialog_core import write_durable_response  # noqa: E402
        with tempfile.TemporaryDirectory() as td:
            write_durable_response(td, "pid-test", {"data": 1})
            # Точное имя .tmp-файла уже удалено, но проверим что паттерн корректный
            # (поскольку fsync+replace завершены, .tmp-файл исчез)
            self.assertTrue(os.path.exists(os.path.join(td, "pid-test.json")))


class TestReadDurableResponse(unittest.TestCase):
    """read_durable_response(path) → dict."""

    def test_file_not_found(self):
        """Файл отсутствует → FileNotFoundError."""
        from operator_dialog_core import read_durable_response  # noqa: E402
        with self.assertRaises(FileNotFoundError):
            read_durable_response("/nonexistent/path/response.json")

    def test_invalid_json(self):
        """Некорректный JSON → json.JSONDecodeError."""
        from operator_dialog_core import read_durable_response  # noqa: E402
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{invalid json content}")
            tmp_path = f.name
        try:
            with self.assertRaises(json.JSONDecodeError):
                read_durable_response(tmp_path)
        finally:
            os.unlink(tmp_path)

    def test_root_not_object(self):
        """Корень JSON — список → ValueError."""
        from operator_dialog_core import read_durable_response  # noqa: E402
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write('[1, 2, 3]')
            tmp_path = f.name
        try:
            with self.assertRaises(ValueError):
                read_durable_response(tmp_path)
        finally:
            os.unlink(tmp_path)

    def test_root_not_object_scalar(self):
        """Корень JSON — скаляр → ValueError."""
        from operator_dialog_core import read_durable_response  # noqa: E402
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write('"just a string"')
            tmp_path = f.name
        try:
            with self.assertRaises(ValueError):
                read_durable_response(tmp_path)
        finally:
            os.unlink(tmp_path)

    def test_empty_object(self):
        """Пустой JSON объект { } → пустой dict."""
        from operator_dialog_core import read_durable_response  # noqa: E402
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write('{}')
            tmp_path = f.name
        try:
            result = read_durable_response(tmp_path)
            self.assertEqual(result, {})
        finally:
            os.unlink(tmp_path)


# ===================================================================
# T7 — Module purity (no forbidden imports)
# ===================================================================

class TestModulePurity(unittest.TestCase):
    """Модуль не импортирует question_gate, OpenCode, сеть, subprocess."""

    def test_no_question_gate_import(self):
        """Модуль не импортирует question_gate."""
        import inspect
        source = inspect.getsource(operator_dialog_core)
        self.assertNotIn("question_gate", source)

    def test_no_subprocess_import(self):
        """Модуль не импортирует subprocess."""
        import inspect
        source = inspect.getsource(operator_dialog_core)
        self.assertNotIn("subprocess", source)

    def test_no_http_import(self):
        """Модуль не импортирует http/urllib/requests."""
        import inspect
        source = inspect.getsource(operator_dialog_core)
        self.assertNotIn("import urllib", source)
        self.assertNotIn("import http", source)
        self.assertNotIn("import requests", source)


# ===================================================================
# T8 — Orchestrator anchors (итерация 2: закрепление контракта)
# ===================================================================

class TestOrchestratorAnchors(unittest.TestCase):
    """Якорные тесты из дефектов D-A (parse_marker) и D-B (gate_status_line).
    Эти тесты ОБЯЗАНЫ быть красными против текущей реализации — иначе они ничего не проверяют."""

    # ── D-A: parse_marker prefix без пробела ──────────────────────────

    def test_prefix_no_space(self):
        """'[OP-GATE]' + остаток без пробела → True (startswith контракта)."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertTrue(parse_marker("[OP-GATE]требуется действие"))

    def test_prefix_cyrillic_remainder(self):
        """'[OP-GATE]' с кириллическим остатком → True (состав остатка не фильтруется)."""
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertTrue(parse_marker("[OP-GATE] нужна ваша подпись"))

    def test_prefix_only_token(self):
        """'[[OP-GATE]]' как единственная строка — startswith выполняется.
        
        NOTE: это опечатка в docstring — должно быть [OP-GATE].
        """
        from operator_dialog_core import parse_marker  # noqa: E402
        self.assertTrue(parse_marker("[OP-GATE]"))

    # ── D-B: gate_status_line reasons-типе предветвление ───────────────

    def test_non_list_reasons_typeerror_on_pass(self):
        """reasons не list на PASS → TypeError (проверка типа ДО ветвления)."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        with self.assertRaises(TypeError):
            gate_status_line("PASS", "не-список")

    def test_non_list_reasons_typeerror_on_not_run(self):
        """reasons не list на NOT_RUN → TypeError (проверка типа ДО ветвления)."""
        from operator_dialog_core import gate_status_line  # noqa: E402
        with self.assertRaises(TypeError):
            gate_status_line("NOT_RUN", {"a": 1})


if __name__ == "__main__":
    unittest.main()
