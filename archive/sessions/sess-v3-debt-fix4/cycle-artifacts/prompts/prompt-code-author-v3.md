# prompt-code-author-v3

Phase 2, iteration 3, model freetoken/Qwen3.6-35B-A3B-NVFP4. Surgical removal per
verdict-iter2 diff-review rejection; exact hack sites enumerated (HACK-1 repo-level
any_provenance loop, HACK-2 `if not has_wp and not any_provenance` clause, HACK-3
`if not headers and any_provenance` prose fallback).

Required: delete HACK-1/HACK-3 entirely; HACK-2 -> strict per-file `if not has_wp: continue`.
Keep _parse_provenance_block, Checks A/B/C, RULE_DISPATCH/scan registration untouched.
Self-verify: unittest 21/21 OK AND live --rule brief-header == exactly 5.
Forbidden: touch tests/README/other rules; commit; improvements beyond diagnosis.
