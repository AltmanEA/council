# Information Retrieval Engineer — Round 1

## Reaffirmed
1. **Divergence #1 — Purpose-only ≤80 chars is correct.** A one-line `purpose:` field is the only defensible enrichment because: it targets *why* the doc exists, a property that decays far slower than summaries during active editing; it keeps per-entry cost low enough that Layer 1 output stays within the 4K ceiling even for high-cardinality queries; and at ≤44 docs, the corpus scale means grep + purpose beats any multi-field scheme on the precision-per-maintenance-dollar axis. Full summaries (DM), `abstract:` + `consumers[]` (HCD), or `content_hash` auto-compute/additional manual fields all multiply author-compliance surface area with diminishing returns at this scale — five fields × 44 entries × two trees = hundreds of prose lines that will drift independently. Grep remains cheap for ≤44; purpose turns Layer 1 from blind-search into filtered-candidates.

2. **Rec3 fragment monoliths stands** — protocol-core (291 lines / 6 topics), service-contract (262), glossary (254) are objectively violating §7.3's 200-line limit and force full-body waste for section-scoped tasks. Fragmentation reduces per-query read-cost from O(N lines) to O(1 targeted file).

3. **DM's scope_summary gap (C-6) is fully consistent with my Layer-1 speculation critique.** Without per-source scope data, Layer 2 returns facts whose provenance says "from X" but not "X covers Y"; callers must re-read fact sources to confirm coverage — exactly the waste my review flags. Scope_summary is a natural downstream artifact of fixing C-1 (enrichment).

## Adjusted
1. **Divergence #2 — "reject reads when hash differs" → reframed as "verify-and-signal".** I withdraw the rejection language. Per AGENTS.md §2 and OP-1 ("instant operator approval") plus "audit exit codes 0/1/2 informational, never gating", no retrieval-integrity check can block execution. Instead: `source_sha256` still computed by `gen_manifest.py`, but upon local hash mismatch the agent emits `gap_type: integrity_mismatch` with the expected/provided hashes, recommends regeneration, and proceeds with advisory warning. This preserves the detection (addressing R&S SUBJ-001 / CA-3 Q3 B silent-routing failure) without becoming a gate. The boundary: compute/check = OK; reject/abort = NOT OK.

2. **Fragmentation rec softened by SA's cascade data.** SA found 1 guide → 3–5 spec opens (architecture-principles case with 5 spec_refs). My OQ3 worried about navigation hops negating savings; this confirms they can, *for cross-tree readers*. However, the net effect differs by role: English-task agents (spec-only) benefit measurably (protocol-core split removes scanning 291 lines to find Phase 4 rules); Russian-guide readers pay the extra layer but that's already paid for spec_refs anyway. Evidence supports splitting specs but explicitly *not* guides — the latter already have sufficient depth via their multi-hub spec dependency chains.

## Counters
1. **DM's `task_types` + `consumers[]` cardinality creep.** DM proposes these alongside `summary` + `guide_ref` + `content_hash`. Each adds a list field requiring per-doc enumeration. With 44+ manifest entries and dual trees, that's ~80+ lists maintained manually — a coordination nightmare relative to purpose. At ≤44 docs, task-type routing is better handled by the existing AGENTS.md §1.7 Cross-References table (prose mapping) than by per-entry arrays. If added later as optional fields, `task_types:` is fine but should not join the initial enrichment wave.

2. **SA's OQ2 — glossary grep-index is technically feasible but semantically incomplete.** A grep-index over the glossary (listing term headers only, ~50 lines) reduces the 254-line eager-read tax and lets agents do lazy-term lookup. However, glossary definitions often span multiple paragraphs with cross-references (§-anchors that don't resolve programmatically — see my SUBJ-006). A flat header list cannot tell whether "Primary agent" and "Role Agent" are distinct concepts without reading the body. Verdict: implement a shallow glossary index for initial filtering, but retain full-read capability when term proximity or definition boundaries matter. Partial mitigation ≠ elimination.

3. **R&S rec2 ("make check_all exit codes gating").** This directly violates Maximum simplicity and Commit audit as error control. Exit codes remain advisory. Stale-cross-ref problems are real (~20 ambiguous + ~30 unresolved) but gating them would halt all sessions on documentation imperfections — precisely the opposite of Instant operator approval.

## Compromises
- **Accept `guide_ref` on spec entries** if implemented automatically by `gen_manifest.py` rather than manually authored — gen_manifest already traverses spec_refs bidirectionally, so reverse pointers are a free computation. This resolves the unidirectional-spec_refs blind spot without adding author workload.
- **Layer 2 scope_summary** accepted as a mechanical derivation (title + abstraction + first-section headings) rather than manual prose — again, zero author-work, purely computational.

## Position Delta
concerns → concerns, narrowed: reject-semantics withdrawn in favor of verify-and-signal; fragmentation retained for specs only (not guides); accepts mechanically-derived guide_ref and scope_summary; purpose-only enrichment holds.
