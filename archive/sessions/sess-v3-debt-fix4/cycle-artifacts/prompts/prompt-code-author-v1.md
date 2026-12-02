# prompt-code-author-v1

Phase 2, iteration 1, run impl-run-2026-12-02T08-10-1, model freetoken/Qwen3.6-35B-A3B-NVFP4.

Role from roles/code-author.md + task-specific.

- inputs: target-task.md, cycle-state.json, tests/test_check_all_brief_header.py (source of truth),
  tools/check_all.py (helpers _field_declaration/_brief_files_under_sessions/_finding/_has_session_provenance, _RULES_BY_GROUP, RULE_DISPATCH, scan()).
- whitelist: tools/check_all.py (operator-listed) + artifacts/code-files.json. NOT tests/, NOT tools/README.md (orchestrator authors prose contract).
- spec (from tests): register brief-header in RULE_GROUPS; check_brief_header(root)->list via _finding;
  worktree-path presence anchor (exempt-before-parse); header-only extraction block;
  Check A pin-form at presence (engine/arbiter/pin), _KNOWN_PIN_ALIASES module const w/ origin comments,
  alias/placeholder/pin-form/canonical/n-a branches; Check B mode warn-low (3 known prefixes);
  Check C analyzer↔Classification (complex+false→medium, moderate+false→low, reason-marker suppress);
  RULE_DISPATCH ("brief-header",None) + scan() elif branch + docs_needing_corps exclusion.
- self-verify: unittest -v target all 18 green (fix impl not tests).
- forbidden: edit tests/README; commit; Tier2+ markers.
