"""Contract tests for helpers/final_report.py (slice T-s2; module absent => RED). CLI `python3 final_report.py <subcmd>` — pure check, stdlib-only; одна JSON-строка stdout;
exit 0 ok / 1 нарушение / 2 usage. index <raw-dir> → {"entries": ["путь@hex"]}; verify
--root D --report F → {"ok", "sha_mismatches", "missing"} по `- путь@hex64`; zones
--cycle-state F → {"ok", "zones"} (raw/ рядом: нет/пуст ⇒ "no-raw-archive"; эскалация открыта /
outcome_defaulted без ответа / операторский вопрос — зоны); claim → {"ok", "violations"}
(ритуал: «сокращени» запрещено, вербатим D4 обязателен; mechanical: «Оригиналы:» + путь@hex)."""
import hashlib, json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).resolve().parents[1] / ".agents/skills/implementation/helpers/final_report.py"
AUTH = ("Отчёт финальный. История чата и контекст не изменялись. Единственный авторитетный "
        "носитель состояния цикла — этот отчёт и архив raw/; выводы субагентов и промежуточные "
        "сообщения считаются устаревшими. Оригиналы: путь@sha256")


def sha(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


class FinalReportCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def run_cli(self, *args):
        r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
        self.assertEqual(len(r.stdout.strip().splitlines()), 1, "ровно одна JSON-строка stdout")
        return r, json.loads(r.stdout.strip())

    def report(self, *lines):
        p = self.root / "report.md"
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return p

    def zones_cli(self, raw_empty=False, **over):
        raw = self.root / "raw"
        shutil.rmtree(raw, ignore_errors=True)
        raw.mkdir()
        if not raw_empty:
            (raw / "s1.txt").write_text("s1\n", encoding="utf-8")
        p = self.root / "state.json"
        p.write_text(json.dumps({"escalation": None, "open_operator_question": False, **over}), encoding="utf-8")
        return self.run_cli("zones", "--cycle-state", p)

    def test_index_two_files(self):  # (1) base пути не закреплён: сверяем basename+sha, детерминизм
        raw = self.root / "raw"
        raw.mkdir()
        (raw / "a.txt").write_text("a\n", encoding="utf-8")
        (raw / "sub").mkdir()
        (raw / "sub" / "b.txt").write_text("b\n", encoding="utf-8")
        r1, d1 = self.run_cli("index", raw)
        r2, d2 = self.run_cli("index", raw)
        self.assertEqual((r1.returncode, d1["entries"]), (0, d2["entries"]))
        self.assertEqual(sorted((Path(e.split("@")[0]).name, e.split("@")[1]) for e in d1["entries"]),
                         sorted([("a.txt", sha("a\n")), ("b.txt", sha("b\n"))]))

    def test_index_missing_dir_exit_1(self):  # (2)
        r, d = self.run_cli("index", self.root / "no-such")
        self.assertEqual((r.returncode, d["entries"], "error" in d), (1, [], True))

    def test_verify_ok_and_violations(self):  # (3) M-2, (4), (5), (6)
        (self.root / "t.txt").write_text("data\n", encoding="utf-8")
        cases = (("ok", f"- t.txt@{sha('data\n')}", 0, True, "", ""),
                 ("sha-mismatch", f"- t.txt@{'0' * 64}", 1, False, "t.txt", ""),
                 ("missing", f"- ghost.txt@{'a' * 64}", 1, False, "", "ghost.txt"),
                 ("escape", f"- ../escape@{'a' * 64}", 1, False, "", "escape"))
        for name, line, code, ok, mism, miss in cases:
            with self.subTest(name):
                r, d = self.run_cli("verify", "--root", self.root, "--report", self.report(line))
                self.assertEqual((r.returncode, d["ok"]), (code, ok), d)
                self.assertTrue((any(mism in s for s in d["sha_mismatches"]) if mism else not d["sha_mismatches"]) and (any(miss in s for s in d["missing"]) if miss else not d["missing"]), d)

    def test_zones_states(self):  # (7)-(11) + M-3: clean/answered-ok ⇒ 0+пустые зоны; нарушение ⇒ 1
        cases = (({}, 0, True, []), ({"escalation": {"state": "answered", "outcome_defaulted": False}}, 0, True, []),
                 ({"escalation": {"state": "pending", "outcome_defaulted": False}}, 1, False, None),
                 ({"escalation": {"state": "answered", "outcome_defaulted": True}}, 1, False, None),
                 ({"open_operator_question": True}, 1, False, None), ({"raw_empty": True}, 1, False, ["no-raw-archive"]))
        for over, code, ok, zones in cases:
            raw_empty = over.pop("raw_empty", False)
            r, d = self.zones_cli(raw_empty=raw_empty, **over)
            self.assertEqual((r.returncode, d["ok"]), (code, ok), over)
            self.assertTrue(d["zones"], over) if zones is None else self.assertEqual(d["zones"], zones, over)

    def test_claim_branches(self):  # (12), (13) M-5 grep, (14)
        r, d = self.run_cli("claim", "--report", self.report(AUTH))
        self.assertEqual((r.returncode, d["ok"], d["violations"]), (0, True, []))
        r, d = self.run_cli("claim", "--report", self.report(AUTH, "было сокращение истории"))
        self.assertEqual((r.returncode, d["ok"]), (1, False))
        self.assertTrue(any("сокращени" in v for v in d["violations"]), d["violations"])
        r, d = self.run_cli("claim", "--mechanical", "--report", self.report(
            "было сокращение истории", AUTH + f" Оригиналы: t.txt@{sha('data\n')}"))
        self.assertEqual((r.returncode, d["ok"], d["violations"]), (0, True, []))

    def test_no_subcmd_exit_2(self):  # (15)
        self.assertEqual(subprocess.run([sys.executable, str(SCRIPT)], capture_output=True).returncode, 2)

    def test_verify_relative_root_ok(self):  # repro: pointer inside a RELATIVE --root ⇒ "path outside root"
        (self.root / "sub").mkdir()
        (self.root / "sub" / "t.txt").write_text("data\n", encoding="utf-8")
        rep = self.report("Отчёт финальный. История чата и контекст не изменялись. Единственный авторитетный носитель состояния цикла — x. Оригиналы: y",
                          f"- t.txt@{sha('data\n')}")
        r = subprocess.run([sys.executable, str(SCRIPT), "verify", "--root", "sub", "--report", str(rep)],
                           capture_output=True, text=True, cwd=str(self.root))
        d = json.loads(r.stdout.strip())
        self.assertEqual((r.returncode, d["ok"]), (0, True), d)

if __name__ == "__main__":
    unittest.main()