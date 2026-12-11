#!/usr/bin/env python3
"""Tests for parse_glossary in tools/check_all.py.

Anti-reversed-TDD: these tests specify the contract from target-task.md §Л3
before the function exists. Expected baseline: ImportError.
"""
import os
import sys
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))


def _glossary_path():
    """Absolute path to docs/spec/glossary/index.md from repo root."""
    repo_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    return os.path.join(repo_root, "docs", "spec", "glossary", "index.md")


class TestParseGlossaryImport(unittest.TestCase):
    """Проверка доступности функции в модуле check_all."""

    def test_parse_glossary_attribute_exists(self):
        """check_all.parse_glossary импортируется."""
        import check_all  # noqa: E402
        self.assertTrue(hasattr(check_all, "parse_glossary"))

    def test_parse_glossary_callable(self):
        """parse_glossary вызывается как функция."""
        import check_all  # noqa: E402
        self.assertTrue(callable(check_all.parse_glossary))


class TestParseGlossaryEmptyDict(unittest.TestCase):
    """Отсутствующий файл → пустой dict без падения."""

    def test_missing_file_returns_empty_dict(self):
        """Путь к несуществующему файлу → {}."""
        import check_all  # noqa: E402
        result = check_all.parse_glossary("/nonexistent/path/glossary.md")
        self.assertEqual(result, {})

    def test_no_exception_on_bad_path(self):
        """Невалидный путь не вызывает исключения."""
        import check_all  # noqa: E402
        try:
            check_all.parse_glossary("")
        except Exception:
            self.fail("parse_glossary() raised unexpectedly on empty path")


class TestParseGlossaryRealFile(unittest.TestCase):
    """Парсит реальный файл глоссария через относительный путь от repo root."""

    def setUp(self):
        self.glossary_path = _glossary_path()

    def test_real_glossary_loads_without_error(self):
        """Файл glosary существует и парсится без исключения."""
        import check_all  # noqa: E402
        self.assertTrue(os.path.exists(self.glossary_path))
        result = check_all.parse_glossary(self.glossary_path)
        self.assertIsInstance(result, dict)

    def test_subagent_mapping(self):
        """Subagent → «Подагент» из файла глоссария."""
        import check_all  # noqa: E402
        glossary = check_all.parse_glossary(self.glossary_path)
        self.assertIn("subagent", glossary)
        self.assertEqual(glossary["subagent"], "Подагент")

    def test_scenario_mapping(self):
        """Scenario → «Сценарий» из файла глоссария."""
        import check_all  # noqa: E402
        glossary = check_all.parse_glossary(self.glossary_path)
        self.assertIn("scenario", glossary)
        self.assertEqual(glossary["scenario"], "Сценарий")

    def test_role_mapping(self):
        """Role → «Роль» из файла глоссария."""
        import check_all  # noqa: E402
        glossary = check_all.parse_glossary(self.glossary_path)
        self.assertIn("role", glossary)
        self.assertEqual(glossary["role"], "Роль")

    def test_consensus_mapping(self):
        """Consensus → «Консенсус» из файла глоссария."""
        import check_all  # noqa: E402
        glossary = check_all.parse_glossary(self.glossary_path)
        self.assertIn("consensus", glossary)
        self.assertEqual(glossary["consensus"], "Консенсус")

    def test_case_insensitive_keys(self):
        """Ключи возвращаются в нижнем регистре."""
        import check_all  # noqa: E402
        glossary = check_all.parse_glossary(self.glossary_path)
        # Все ключи — строчные
        for key in glossary:
            self.assertEqual(key, key.lower(), f"key '{key}' is not lowercase")

    def test_multilingual_word_term(self):
        """Многословный термин Multi-perspective evaluation → МНОГОПЕРСПЕКТИВНАЯ ОЦЕНКА."""
        import check_all  # noqa: E402
        glossary = check_all.parse_glossary(self.glossary_path)
        self.assertIn("multi-perspective evaluation", glossary)

    def test_at_least_ten_terms(self):
        """Файл содержит хотя бы 10 записей."""
        import check_all  # noqa: E402
        glossary = check_all.parse_glossary(self.glossary_path)
        self.assertGreaterEqual(len(glossary), 10)

    def test_values_are_nonempty_strings(self):
        """Все значения — непустые строки."""
        import check_all  # noqa: E402
        glossary = check_all.parse_glossary(self.glossary_path)
        for k, v in glossary.items():
            self.assertIsInstance(v, str)
            self.assertTrue(len(v.strip()) > 0, f"value for '{k}' is empty")


if __name__ == "__main__":
    unittest.main()
