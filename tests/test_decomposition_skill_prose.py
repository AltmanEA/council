"""SKILL.md prose contract for the decomposition skill (WIP item 2, D1-D2).

Red baseline: `.agents/skills/decomposition/SKILL.md` absent (anti-reversed-TDD).
Stdlib-only, one check per test method; phrase checks run on whitespace-flattened
text so line wrapping cannot break them.
"""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / ".agents" / "skills" / "decomposition" / "SKILL.md"

TRIGGER_SIGNS = (
    "новая директория-модуль в манифесте",
    "задача меняет файлы ≥2 модулей",
    "задача меняет контракт",
    "Pre-gate не нашёл модуль файла",
)

MANIFEST_FIELDS = (
    "module `id`",
    "responsibility",
    "owned code and test paths",
    "dependencies",
    "facade",
    "contract reference",
)


class TestDecompositionSkillProse(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SKILL.is_file(), f"skill file missing: {SKILL}")
        self.text = SKILL.read_text(encoding="utf-8")
        self.flat = " ".join(self.text.split())

    def assert_flat(self, needle):
        self.assertIn(needle, self.flat, f"verbatim phrase missing: {needle!r}")

    def test_frontmatter_identity_and_version(self):  # (1)
        self.assertIn("name: decomposition", self.text)
        self.assertIn('version: "1.7.0"', self.text)

    def test_overview_position_and_form_a(self):  # (2)
        self.assert_flat("approved `consensus-doc` (the specification) and the `implementation` skill")
        self.assert_flat("Form A:")
        self.assert_flat("tree inventory")

    def test_zero_new_processes_invariant(self):  # (3)
        self.assert_flat("Zero-new-processes invariant:")
        self.assert_flat("no own gates")
        self.assert_flat("no new Approval Cards")
        self.assert_flat("closed 8-name registry")
        self.assert_flat("is not extended")

    def test_single_writer_primary_model(self):  # (4)
        self.assert_flat("Single writer:")
        self.assert_flat("orchestrator of this skill on the **primary model**")
        self.assert_flat("Subagents never write layer artifacts")

    def test_closed_trigger_checklist(self):  # (5)
        self.assert_flat("Trigger checklist (closed — single owner)")
        for sign in TRIGGER_SIGNS:
            self.assert_flat(sign)
        self.assert_flat("No sign ⇒ the layer is not called")

    def test_automatic_detection_signal_line_and_card(self):  # (6)
        self.assert_flat("Detection is automatic")
        self.assert_flat("at the `implementation` Pre-gate")
        self.assert_flat("signal: нужен слой, признак: <X>")
        self.assert_flat("СИГНАЛ СЛОЯ ДЕКОМПОЗАЦИИ · не запуск")
        self.assert_flat("нужен слой, признак: <X>")
        self.assert_flat("Что случилось:")
        self.assert_flat("Почему:")
        self.assert_flat("Что от вас:")
        self.assert_flat("Чего мы НЕ делаем:")

    def test_launch_only_explicit_named_order(self):  # (7)
        self.assert_flat("The layer runs **only** on an explicit named operator order")
        self.assert_flat("A detection signal, a bare \"да\", and silence are **not** a launch order")
        self.assert_flat("explicit named operator order is also a legal entry without a prior trigger")
        self.assert_flat("The operator may decline")

    def test_frequency_one_run_per_consensus_doc(self):  # (8)
        self.assert_flat("**1 run per `consensus-doc`** (+ inventory)")
        self.assert_flat("allowed only for a `contract-change` or a decomposition hole")
        self.assert_flat("Running the layer \"for every task\" is forbidden")
        self.assert_flat("Updating existing layer artifacts is an explicit changeset with a named approve")

    def test_module_model(self):  # (9)
        self.assert_flat("a directory (path subtree) + a public **facade**")
        self.assert_flat("the only import point from outside; internals are private")
        self.assert_flat("ownership** of its code paths and test paths")
        self.assert_flat("edge A→B means \"A depends on B\"; cycles are forbidden")
        self.assert_flat("one table inside the graph file")
        self.assert_flat("acceptance criterion of the `consensus-doc` → task → module → test")
        self.assert_flat("Each task is a future `target-task.md`")

    def test_manifest_fields(self):  # (10)
        for field in MANIFEST_FIELDS:
            self.assert_flat(field)

    def test_storage_rules(self):  # (11)
        self.assert_flat("artifact directory at the root of the target project")
        self.assert_flat("the directory name is a **brief parameter** (no default path is hardcoded)")
        self.assert_flat("outside `docs/` and outside the session workspace")
        self.assert_flat("git-tracked")
        self.assert_flat("archived with the project session archive (location is a parameter)")
        self.assert_flat("updates only by an explicit changeset with a named approve")

    def test_shared_modules_and_module_creation_rule(self):  # (12)
        self.assert_flat("shared code is an explicit module node")
        self.assert_flat("shared paths outside modules are readable by every module")
        self.assert_flat("**≥2 consumers or ≥1 external entry point**")

    def test_inventory_legacy_and_no_auto_backfill(self):  # (13)
        self.assert_flat("existing modules are reused")
        self.assert_flat("legitimately remain without the `module` field")
        self.assert_flat("backfill is only a separate task with a named approve")
        self.assert_flat("there is no automatic backfill")

    def test_mvp_artifacts_upper_bound(self):  # (14)
        self.assert_flat("**MVP artifacts:** ≤3 files per project (manifest, contracts, task graph)")
        self.assert_flat("an upper bound; no derived summaries are produced")

    def test_deny_list_and_norm_ownership_links(self):  # (15)
        self.assert_flat("unconditional deny list of ordinary `implementation` tasks")
        self.assert_flat("§Governance Gates")
        self.assert_flat("protection against whitelist self-intersection")
        self.assert_flat("Norm ownership (link, not restatement):")
        self.assert_flat("This skill links to those owners by name and never restates their norms")
        self.assert_flat("§Subagent Prompt Contract")
        self.assert_flat("§Escalation")
        self.assert_flat("documentation` skill (Write Rule, `AGENTS.md` §2)")

    def test_no_layer_owned_stop_or_delivery(self):  # (16)
        self.assert_flat("the layer declares no stop outside `cycle-state`")
        self.assert_flat("adds no delivery mechanism")

    def test_when_not_to_call(self):  # (17)
        self.assert_flat("## When NOT to call")
        self.assert_flat("A change inside one existing module with a complete contract → ordinary `implementation`")
        self.assert_flat("Any edit to `docs/`, `docs-manifest.yaml`, `CHANGELOGS/` → `documentation` skill")
        self.assert_flat("No explicit named operator order → the layer does not start")

    def test_references(self):  # (18)
        self.assert_flat("Consensus `sess-module-decomposition` v2 (named approve 2026-12-27)")
        self.assert_flat("`implementation` skill (`SKILL.md`)")


if __name__ == "__main__":
    unittest.main()
