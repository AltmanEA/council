# prompt-test-author-v3

Phase 1, iteration 3, model freetoken/Qwen3.6-35B-A3B-NVFP4.

Refined per Analyst iter-2 diff-review rejection (verdict-iter2.json):
check_brief_header has forbidden repo-level `any_provenance` + prose-fallback hack
violating invariants #1 (exempt-before-parse, per-file) and #2 (header-only).

Changes to tests/test_check_all_brief_header.py:
- FIX T10 (test_t10_amended_brief_checked): amended brief now carries its OWN
  `- **worktree-path:**` header via _PROVENANCE_HEADER.format(...) — aligns with reality
  (all real amended briefs are headed); still expects 1 brief-header-alias.
- ADD T13 (test_t13_headerless_brief_ignored_when_sibling_has_provenance): multi-session
  repo — session A headed+canonical (sets any_provenance under the hack), session B
  headerless with a bold field-shaped `**engine:** v2-latest@deadbeef` line in body.
  Expect [] findings. RED under current hack (prose fallback fires alias on B), GREEN
  under strict per-file fix. Anti-hack regression.
- anti-reversed-TDD: expect Ran 21, FAILED failues=1 (T13 red), T10 green, 19 prior green.
- forbidden: edit impl; touch tests other than T10/new T13; commit; README.
