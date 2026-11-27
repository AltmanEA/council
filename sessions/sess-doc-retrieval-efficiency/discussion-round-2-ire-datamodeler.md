# Round 2 — IRE × Data Modeler joint note

## 1. `content_hash`
**Joint disposition: Accepted.** Both roles agree on a mechanically-derived hash computed by `gen_manifest.py`, stored in manifest per entry, with **advisory-only** mismatch signaling (no gating). IRE contributed the defect B analysis (silent routing failure) and the verify-and-signal semantics; DM contributed the mechanization argument (zero-author-decay property distinguishing it from enrichment fields).

*Name:* deferred — the two rounds use `content_hash` (DM) and `source_sha256` (IRE); left to the fix plan (operator DISMISS of Q1).

## 2. `purpose:` (≤80) vs `summary:` (≤200)
**Joint disposition: Field name is `summary:`; cap is ≤200 chars.** (DM wins naming and cap.) Justification: both roles need semantic discrimination beyond a single-line purpose-for-existence statement. Layer 1's purpose-only filter (§1, IRE) is insufficient for guide-discovery and task-routing; the 200-char cap still constrains output within Layer-1 budget (≤44 docs × dual trees ≈ 88 entries × ~200 bytes ≈ 17 KB, well under any practical ceiling). The ≤80 purpose-subscope survives as an *interpretive constraint* inside the summary prose ("this doc exists to X"), not as a separate field. Redundancy between two fields outweighs its marginal precision gain at this corpus scale. *(Residual: IRE holds purpose≤80; escalated to operator Q1, DISMISSED — settle at implementation.)*

## 3. `task_types`
**Confirmed: deferred until evidence.** Both roles treat this as author-maintained, low-severity drift, optional — but neither has demonstrated that per-entry enumeration provides sufficient retrieval value at ≤44 docs to justify ongoing maintenance burden. Existing prose cross-references table (§1.7, AGENTS.md) handles routing today without decay risk. Either role may re-propose in a later session if Selector/Moderator operational data shows actionable demand.

## 4. Residual disagreements
| Issue | IRE | DM |
|-------|-----|----|
| Enrichment philosophy: only `summary` + mechanical fields (`guide_ref`, `content_hash`) belong now | **Holds** — more fields = more decay surface at this scale | **Shifted** from four equal fields to tiered acceptance; no longer defending `task_types` as current-wave |
| `manifest_schema_version` for schema evolution (OQ3) | Not opposed but considers it premature until Moderator/Selector adoption is confirmed | **Insists** — Selector already declares contract v2.0.0; schema-evolution 101 |
| Fragmentation of monolithic specs | Supports splitting specs only, not guides | Accepted split for specs via IRE's evidence; complementary to enrichment |
