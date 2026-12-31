"""Integration of the decomposition layer with implementation SKILL.md (WIP item 5, D5-D6).

Red baseline: implementation SKILL.md v1.5.0 has no `module`/`contract` fields,
no Pre-gate whitelist-from-ownership / contract pin check, no post-merge boundary
check, no manifest/contracts deny entry, no CONTRACT_MISSING row, no checklist line.
Stdlib-only; phrase checks run on whitespace-flattened text.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / ".agents" / "skills" / "implementation" / "SKILL.md"
SCHEMA = REPO / ".agents" / "skills" / "implementation" / "helpers" / "cycle-state.schema.json"
PATH_GATE = REPO / ".agents" / "skills" / "implementation" / "helpers" / "path-gate.sh"

TRIGGER_SIGNS_NOT_RESTATED = (
    "новая директория-модуль в манифесте",
    "задача меняет файлы ≥2 модулей",
    "Pre-gate не нашёл модуль файла",
)
STOP_ENUM_PREVIOUS = (
    "TIMEOUT", "GOVERNANCE", "MAX_ITERATIONS", "CRITICAL_BLOCKER",
    "REVIEW_REWORK_EXHAUSTED", "HOST_RULES_INVALID",
)


def section(lines, prefix):
    rank = len(prefix) - len(prefix.lstrip("#"))
    start = next(i for i, l in enumerate(lines) if l.startswith(prefix))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("#") and len(lines[i]) - len(lines[i].lstrip("#")) <= rank),
               len(lines))
    return "\n".join(lines[start:end])


class TestDecompositionIntegrationProse(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SKILL.is_file(), f"skill file missing: {SKILL}")
        self.text = SKILL.read_text(encoding="utf-8")
        self.flat = " ".join(self.text.split())
        self.lines = self.text.splitlines()
        self.pre_gate = section(self.lines, "### Pre-gate")
        self.outer_loop = section(self.lines, "## Outer Loop")
        self.governance = section(self.lines, "## Governance Gates")
        self.escalation = section(self.lines, "### Escalation")
        self.checklist = section(self.lines, "## Compliance Checklist")

    def assert_flat(self, needle):
        self.assertIn(needle, self.flat, f"verbatim phrase missing: {needle!r}")

    def line_with(self, *needles):
        self.assertTrue(any(all(n in l for n in needles) for l in self.lines),
                        f"no line contains all of {needles}")

    def sec_flat(self, sec, needle):
        flat = " ".join(sec.split())
        self.assertIn(needle, flat, f"section phrase missing: {needle!r}")

    def test_implementation_skill_version_bumped(self):  # (1)
        self.assertIn('version: "1.11.0"', self.text)

    def test_target_task_additive_fields_and_signal_line(self):  # (2) D5.1
        self.sec_flat(self.pre_gate, "`module: <id>`")
        self.sec_flat(self.pre_gate, "`contract: <path>@<sha256>`")
        self.sec_flat(self.pre_gate, "`signal: нужен слой, признак: <X>`")
        self.sec_flat(self.pre_gate,
                      "legacy task without a manifest entry legitimately stays without `module`")

    def test_trigger_checklist_linked_not_restated(self):  # (3) D1/D5 link-only
        self.sec_flat(self.pre_gate, "`decomposition` §Activation")
        for sign in TRIGGER_SIGNS_NOT_RESTATED:
            self.assertNotIn(sign, self.text,
                             f"trigger sign restated in implementation skill: {sign!r}")

    def test_pre_gate_whitelist_from_module_ownership(self):  # (4) D4/D5.2
        self.sec_flat(self.pre_gate, "owned code and test paths in the decomposition manifest")
        self.sec_flat(self.pre_gate, "**sole** file-rights mechanism")
        self.sec_flat(self.pre_gate, "no second gate")

    def test_pre_gate_contract_pin_check_and_stop(self):  # (5) D3/D5.2
        self.sec_flat(
            self.pre_gate,
            "`python3 helpers/boundary_check.py contract --root <project-root> --task <target-task.md>`")
        self.sec_flat(self.pre_gate, "`decomposition` §Boundary script")
        self.sec_flat(self.pre_gate, "`stop_reason: CONTRACT_MISSING`")
        self.sec_flat(self.pre_gate, "never a silent re-pin")

    def test_no_new_gate_layer_and_no_new_approval_card(self):  # (6) D5 zero-new-processes
        self.assert_flat("Gate-layer registry (closed set, 5+3=8 names")
        self.sec_flat(self.pre_gate, "no ninth gate layer")
        self.sec_flat(self.pre_gate, "no new Approval Card")
        self.assertNotIn("BOUNDARY_VIOLATION", self.text,
                         "R&S proposed BOUNDARY_VIOLATION was rejected; use GOVERNANCE")

    def test_outer_loop_premerge_pin_recheck(self):  # (7) D3
        self.sec_flat(self.outer_loop, "repeat the contract-pin verification before merge")
        self.sec_flat(self.outer_loop, "mismatch or missing ⇒ stop with `CONTRACT_MISSING`")

    def test_outer_loop_postmerge_script_and_consumers(self):  # (8) D5.3/D3
        self.sec_flat(self.outer_loop, "`check --root <project-root> --manifest <manifest-path>`")
        self.sec_flat(self.outer_loop,
                      "contract tests of the merged module's **direct consumers**")
        self.sec_flat(self.outer_loop, "not a new phase")
        self.sec_flat(self.outer_loop, "roll back the merged files")
        self.sec_flat(self.outer_loop, "`BLOCKED_GOVERNANCE`")

    def test_governance_unconditional_deny_manifest_and_contracts(self):  # (9) D4
        self.sec_flat(self.governance,
                      "`<decomposition-dir>/modules.yaml`, `<decomposition-dir>/contracts.md`")
        self.sec_flat(self.governance, "unconditional deny list")
        self.sec_flat(self.governance, "whitelist self-intersection")
        self.sec_flat(self.governance, "single edit point")

    def test_escalation_contract_missing_row_and_menu(self):  # (10) D6
        self.line_with("CONTRACT_MISSING", "Контракт отсутствует/устарел")
        for phrase in ("вернуться в слой", "именованный `contract-change`", "пересмотр scope"):
            self.sec_flat(self.escalation, phrase)
        self.sec_flat(self.escalation, "защитный останов, не сбой")
        self.sec_flat(self.escalation, "CONTRACT_MISSING")

    def test_stop_reason_enum_additive_extension(self):  # (11) D6
        data = json.loads(SCHEMA.read_text(encoding="utf-8"))
        enum = data["properties"]["stop_reason"]["enum"]
        for v in STOP_ENUM_PREVIOUS:
            self.assertIn(v, enum, f"previous stop_reason lost: {v}")
        self.assertIn("CONTRACT_MISSING", enum, "enum must grow by CONTRACT_MISSING")
        self.assertIn(None, enum, "enum must keep null")
        self.sec_flat(
            self.escalation,
            "TIMEOUT | GOVERNANCE | MAX_ITERATIONS | CRITICAL_BLOCKER | "
            "REVIEW_REWORK_EXHAUSTED | HOST_RULES_INVALID | CONTRACT_MISSING")

    def test_checklist_plus_one_line(self):  # (12) D5 checklist
        self.sec_flat(self.checklist, "задача ссылается на модуль/контракт; скрипт границ exit 0")

    def test_path_gate_script_denies_manifest_and_contracts(self):  # (13) D4 sync
        script = PATH_GATE.read_text(encoding="utf-8")
        self.assertIn("DECOMPOSITION_DIR", script)
        self.assertIn("deny-decomposition", script)
        self.assertIn('"$DECOMP_DIR/modules.yaml"', script)
        self.assertIn('"$DECOMP_DIR/contracts.md"', script)
        self.assertIn('DECOMP_DIR="${DECOMPOSITION_DIR:-decomposition}"', script)


def _find_gate_bash():
    candidates = ["bash"]
    if os.name == "nt":
        candidates += [
            r"C:\Scoop\apps\git\current\bin\bash.exe",
            r"C:\Program Files\Git\bin\bash.exe",
            r"C:\Program Files\Git\usr\bin\bash.exe",
        ]
    for cand in candidates:
        try:
            res = subprocess.run([cand, str(PATH_GATE)], capture_output=True, text=True,
                                 timeout=15)
        except Exception:
            continue
        if "usage:" in (res.stdout + res.stderr) and res.returncode == 2:
            return cand
    return None


class TestPathGateDecompositionDeny(unittest.TestCase):
    """Behavioral check of the path-gate deny (skipped when no bash can read the script)."""

    def setUp(self):
        self.bash = _find_gate_bash()
        if not self.bash:
            self.skipTest("no bash can execute path-gate.sh in this environment")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.wt = tmp.name
        self.wl = Path(tmp.name).parent / (Path(tmp.name).name + "-whitelist.txt")
        self.addCleanup(lambda: self.wl.unlink(missing_ok=True))
        self.wl.write_bytes(b"*\n")  # LF only: no CRLF translation on Windows
        for argv in (["init", "-q"], ["config", "user.email", "gate@test.invalid"],
                     ["config", "user.name", "Gate Test"]):
            subprocess.run(["git", "-C", self.wt, *argv], check=True,
                           capture_output=True, text=True)
        Path(self.wt, "baseline.txt").write_text("baseline\n", encoding="utf-8")
        subprocess.run(["git", "-C", self.wt, "add", "-A"], check=True, capture_output=True)
        subprocess.run(["git", "-C", self.wt, "commit", "-qm", "baseline"], check=True,
                       capture_output=True)

    def _run(self, env=None):
        run_env = dict(os.environ)
        if env:
            run_env.update(env)
        return subprocess.run([self.bash, str(PATH_GATE), self.wt, str(self.wl)],
                              capture_output=True, text=True, env=run_env)

    def test_manifest_and_contracts_blocked_even_with_wildcard(self):
        for rel in ("decomposition/modules.yaml", "decomposition/contracts.md"):
            target = Path(self.wt, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("x\n", encoding="utf-8")
            res = self._run()
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("deny-decomposition", res.stdout)
            target.unlink()

    def test_task_graph_not_denied(self):
        target = Path(self.wt, "decomposition/task-graph.md")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x\n", encoding="utf-8")
        res = self._run()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_custom_decomposition_dir_via_env(self):
        target = Path(self.wt, "design/modules.yaml")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x\n", encoding="utf-8")
        res = self._run({"DECOMPOSITION_DIR": "design"})
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("deny-decomposition", res.stdout)


if __name__ == "__main__":
    unittest.main()
