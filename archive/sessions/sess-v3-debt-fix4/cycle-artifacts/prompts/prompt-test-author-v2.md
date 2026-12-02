# prompt-test-author-v2

Phase 1, iteration 2, model freetoken/Qwen3.6-35B-A3B-NVFP4. Append-only test extension.

Refined per Analyst iter-1 hypotheses (verdict-iter1.json): live acceptance 30!=5 caused by
(a) 6 spurious pin-form on `pin:` freeze-tag draft-freeze-1 and (b) 19 spurious mode-low on
`mode: fallback` (v1-era mode).

Added 2 behavior tests to tests/test_check_all_brief_header.py (existing 18 untouched):
- T11 pin-tag exempt: pin: draft-freeze-1 + canonical engine/arbiter => [] (catches over-check A)
- T12 fallback mode exempt: mode: fallback + canonical engine => [] (catches over-check B)
- anti-reversed-TDD: T11/T12 MUST be red vs current impl; baseline exit_code expected 1 (2 FAIL).
- forbidden: edit impl / alter 18 existing tests / commit / README.
