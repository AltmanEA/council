# prompt-code-author-v2

Phase 2, iteration 2, model freetoken/Qwen3.6-35B-A3B-NVFP4. Context-reworked (surgical)
per stalled-refinement policy: fed Analyst hypotheses + exact failing test names (T11/T12)
+ precise line targets.

Three exact edits to tools/check_all.py (no other changes):
1. check_brief_header ~L2136: `for pin_field in ("engine","arbiter","pin")` -> ("engine","arbiter")
   (pin: is freeze-tag draft-freeze-<N>, not sha-bearing; consensus SUBJ-001 two-pin contract).
2. ~L2003: _KNOWN_MODES += "fallback" (v1-era operational mode; SUBJ-005 anti-alarm-fatigue).
3. ~L142 comment: drop /pin/ from "engine/arbiter/pin fields".
Self-verify: unittest 20/20 AND live `--rule brief-header` == exactly 5.
forbidden: edit tests/README; new speculative checks; commit; touch other rules.
