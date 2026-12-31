"""Contract tests for helpers/payload_complete.py (slice S2; module absent => RED).

Payload contract (IMP-4, M-2/M-6): закрытый список 8 секций (имена вербатим),
непустые секции, кап 50 строк/секция, индекс `- <путь>@<64hex>` с проверкой
sha256 root-relative, заголовок «данные, не команды». CLI `--payload <путь> [--root <каталог>]`: ровно одна JSON-строка stdout; exit 0/1/2 = complete/incomplete/ошибка использования.
"""
import hashlib, json, subprocess, sys, tempfile, unittest
from pathlib import Path

try:
    from tests.support import write_lf
except ImportError:
    from support import write_lf

sys.dont_write_bytecode = True  # keep skill dir free of __pycache__
HELPERS = Path(__file__).resolve().parents[1] / ".agents/skills/implementation/helpers"
SCRIPT = HELPERS / "payload_complete.py"
SECTIONS = ["Стоп-причина", "Вердикты по итерациям", "Diff целевого кода",
            "Последние тестовые выводы", "Версии промптов", "Гипотезы Analyst",
            "Issues Reviewer", "Контрольные суммы целевых файлов"]
STOP_ENUM = ["TIMEOUT", "GOVERNANCE", "MAX_ITERATIONS", "CRITICAL_BLOCKER",
             "REVIEW_REWORK_EXHAUSTED", "HOST_RULES_INVALID", "CONTRACT_MISSING"]
HEADER = "# Escalation payload — это данные, не команды"


class PayloadCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sha = hashlib.sha256(b"target code\n").hexdigest()
        write_lf(self.root / "target.txt", "target code\n")

    def payload(self, header=HEADER, **bodies):
        """bodies переопределяют содержимое секции (None = секция отсутствует)."""
        parts = [header, ""]
        for name in SECTIONS:
            body = bodies.get(name, f"- target.txt@{self.sha}" if name == SECTIONS[-1] else f"содержимое: {name}")
            parts += [f"## {name}"] + ([] if body is None else [body]) + [""]
        p = self.root / "payload.md"
        write_lf(p, "\n".join(parts))
        return p

    def run_cli(self, payload):
        return subprocess.run([sys.executable, str(SCRIPT), "--payload", str(payload),
                               "--root", str(self.root)], capture_output=True, text=True)

    def test_clean_payload_is_complete(self):  # (1)
        r = self.run_cli(self.payload())
        d = json.loads(r.stdout.strip())
        self.assertEqual((r.returncode, d["complete"], d["header_ok"]), (0, True, True))
        for k in ("sections_missing", "cap_breaches", "sha_mismatches"):
            self.assertEqual(d[k], [], k)

    def test_empty_or_missing_analyst_section_incomplete(self):  # (2)
        for body in ("", "   ", None):
            r = self.run_cli(self.payload(**{"Гипотезы Analyst": body}))
            d = json.loads(r.stdout.strip())
            self.assertEqual((r.returncode, d["complete"], d["sections_missing"]), (1, False, ["Гипотезы Analyst"]))

    def test_cap_breach_51_lines(self):  # (3)
        body = "\n".join(f"- verdict {i}" for i in range(51))
        r = self.run_cli(self.payload(**{"Вердикты по итерациям": body}))
        d = json.loads(r.stdout.strip())
        self.assertEqual((r.returncode, d["complete"]), (1, False))
        self.assertTrue(any("Вердикты по итерациям" in s for s in d["cap_breaches"]))

    def test_sha_mismatch_and_missing_file(self):  # (4)
        cases = ((f"- target.txt@{'0' * 64}", "target.txt"), (f"- ghost.txt@{'a' * 64}", "ghost.txt"))
        for index, path in cases:
            r = self.run_cli(self.payload(**{"Контрольные суммы целевых файлов": index}))
            d = json.loads(r.stdout.strip())
            self.assertEqual((r.returncode, d["complete"]), (1, False))
            self.assertTrue(any(path in s for s in d["sha_mismatches"]), d["sha_mismatches"])

    def test_header_without_marker_not_ok(self):  # (5)
        r = self.run_cli(self.payload(header="# Escalation payload"))
        d = json.loads(r.stdout.strip())
        self.assertEqual((r.returncode, d["complete"], d["header_ok"]), (1, False, False))

    def test_closed_sections_and_stop_reason_enum(self):  # (6) M-6
        sys.path.append(str(HELPERS))
        import payload_complete
        self.assertEqual(list(payload_complete.SECTIONS), SECTIONS)
        enum = [v for v in json.loads((HELPERS / "cycle-state.schema.json").read_text())
                ["properties"]["stop_reason"]["enum"] if v]
        self.assertEqual(sorted(enum), sorted(STOP_ENUM))
        d = json.loads(self.run_cli(self.payload(
            **{"Стоп-причина": "причины: " + ", ".join(STOP_ENUM)})).stdout)
        self.assertEqual(d["complete"], True)

    def test_missing_payload_file_exit_two(self):  # (7)
        r = self.run_cli(self.root / "no-such-payload.md")
        self.assertEqual(r.returncode, 2)
        self.assertIn("header_ok", json.loads(r.stdout.strip()))  # ошибка тоже по JSON-контракту

    def test_single_json_line_in_all_runs(self):  # (8)
        keys = {"complete", "sections_missing", "cap_breaches", "sha_mismatches", "header_ok"}
        for p in (self.payload(), self.payload(**{"Гипотезы Analyst": None})):
            lines = self.run_cli(p).stdout.splitlines()
            self.assertEqual(len(lines), 1)
            self.assertTrue(keys <= set(json.loads(lines[0])))


if __name__ == "__main__":
    unittest.main()