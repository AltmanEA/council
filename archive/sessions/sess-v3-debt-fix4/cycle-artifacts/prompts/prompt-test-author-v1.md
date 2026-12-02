# prompt-test-author-v1

Phase 1, iteration 1, run impl-run-2026-12-02T08-10-1, model freetoken/Qwen3.6-35B-A3B-NVFP4.

Full prompt as launched (role identity from roles/test-author.md + task-specific inputs/outputs/constraints):

- worktree root: /home/pn/.local/share/opencode/worktree/2c62c7/impl-run-2026-12-02T08-10-1
- inputs: target-task.md, cycle-state.json, tests/test_check_all_ca3_skipguard.py (fixture style), tools/check_all.py (helpers + planned API)
- outputs: tests/test_check_all_brief_header.py, artifacts/test-files.json
- planned API: check_brief_header(root)->list of {"rule","severity","file","message"}, rule ids brief-header-*
- 10 behavior tests T1–T10 (alias, placeholder, malformed, clean, dogfood-clean,
  headerless exempt, header-only prose, unknown-mode low, analyzer complex/moderate, amended)
- framework unittest; anti-reversed-TDD baseline recorded (red before implementation)
- constraints: behavior not impl details; write only own outputs; no tools/ edits; no commit
