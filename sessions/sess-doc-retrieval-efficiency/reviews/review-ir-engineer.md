# Information Retrieval Engineer Review

## Summary Position

The index (`docs-manifest.yaml`) is a **path resolver**, not a retrieval index: its five canonical fields (`id`/`path`/`title`/`version`/`status`/`abstraction`) enable correct-path resolution but provide zero semantic discriminability for content-aware selection. An agent cannot answer "is this the doc my task needs?" from index metadata alone — every realistic query forces ≥1 full document body read to confirm relevance. With ~44 tracked docs across dual trees, this produces systematic over-reads measured in tens of file opens per task. Selector Layer 1's "index-only" promise fails under precision scrutiny: `status`+`abstraction`+`title` cannot distinguish overlapping-spec content, making every Layer 1 recommendation speculative. Layer 2 remedies this by reading bodies by default — but that shifts the cost into the call budget rather than eliminating it.

---

## Key Findings

### [critical] SUBJ-003 Project-Wide: manifest metadata provides zero semantic content discrimination AND no drift-detection (dual defect class per CA-3 Q3)

**Defect A — No semantic anchor.** An agent querying "find docs about council session lifecycle" must open `protocol-core/index.md` (291 lines), `execution-runtime/index.md` (~200 lines), `scenario/index.md`, and possibly `operator-ingress/index.md` — none appear via searchable keyword, summary, or section map. `Title`+`abstraction` gives identical answers ("draft"/"protocol") for docs whose bodies are substantively different. Index-enrichment direction: recommend **against** adding full-text or summary fields because Spec+Guide dual-tree makes synchronization costly and error-prone, `gen_manifest.py` is a read-only-writer constrained tool, and `grep`/`fnmatch` costs negligible for ≤44 docs. A lighter alternative — one-line `purpose:` field (≤80 chars prose, manually maintained alongside frontmatter, passed through by `gen_manifest.py` rather than auto-computed) — gives Layer 1 a minimal semantic anchor without schema complexity.

**Defect B — Silent routing failure (CA-3 Q3).** If a document moves/deleted/created without regenerating the manifest, the index becomes stale with no `source_sha256` field to flag local-file mismatch. An agent acts on an outdated manifest entry unaware — exactly the specified critical failure mode. Mitigation: add `source_sha256` per entry computed by `gen_manifest.py`; reject reads when local file hash differs.

### [high] SUBJ-001 Task-type read-cost: manual path requires 3–5 mandatory opens before content access

Traced paths per CA-3 Q1 (count ALL opens including prerequisite hops):

1. **Write/modify a spec section:** `AGENTS.md` (routing → 1) → manifest (lookup path → 2) → spec body (confirm scope → 3) → `documentation-rules` (format rules → 4) → glossary (terms → 5). Documenter skill reference at `/.agents/skills/documentation/SKILL.md` (#6). Total: **5–6 opens**. Glossary is hard-cost per mandate "read before using terms verbatim" (AGENTS.md §1 Context line 14).

2. **Conduct a fallback council session:** `AGENTS.md` (routing → 1) → `fallback/index.md` (NOT in manifest! filesystem-scan bypass → 2) → `service-contract/index.md` (artifact definitions → 3) → `protocol-core/index.md` (phases → 4) → `execution-runtime/index.md` (state machine → 5). Total: **5 opens**. Fallback is implementation-file-exempt from manifest; agent either knows the path by convention OR scans the filesystem — both non-indexable hops.

3. **Change a tool under `tools/`:** `AGENTS.md` (tooling separation → 1) → tool body (2) → `documentation-rules` audit target definition (3) → `documenter-service` spec (conformance → 4). Prose-contract sync check → `tools/README.md` (5). Total: **5 opens**.

All three tasks share mandatory `AGENTS.md` → manifest preamble. No sub-task decomposition lets an agent short-circuit prerequisites.

### [high] SUBJ-004 Project-Wide: Selector Layer 1 claims index-only relevance but has no precision mechanism — every ranked result is speculation

With only `id`/`path`/`title`/`version`/`status`/`abstraction` available, Layer 1's ranking algorithm has no input-correlation dimension. Titles like "Protocol Core", "Execution Runtime & Session Lifecycle", "Operator Ingress & Escalation" are structurally similar and overlap semantically. For a query like "how do roles activate in a session?", Layer 1 returns `protocol-core` — rationale: "Role Activation Rules section exists." But citing that rationale requires knowing body content, violating the index-only constraint. Result: `ranked_ids` is often empty or false-positive heavy for nuanced queries, producing `gap_type: partial` or `not_found` with no actionable direction. Layer 2 solves this by reading bodies by default, but at ≤4K tokens / ≤20 files per call, the budget caps throughput and wastes calls on partial results.

### [high] SUBJ-006 Glossary mandatory-prefix creates hard-cost bottleneck for term-usage queries

AGENTS.md §1 mandates: "Read the glossary before using domain terms verbatim." The glossary (254 lines, dense definition blocks) is unconditional — not lazy-load-on-first-use. Any terminology verification forces opening the glossary first (hop 1 before anything else). On the positive side, cross-referencing two related entries (e.g., "Primary agent vs Role Agent") resolves within the same file — good precision-for-hops. Negative: cross-referencing one entry to another (e.g., "Escalation → Irresolvable Conflict") requires opening BOTH files because §-anchors don't resolve programmatically — linear compounding of hop cost.

### [medium] SUBJ-002 Large monolithic specs force full-body waste for targeted section access

`protocol-core/index.md` (291 lines) covers six distinct topics: role model, capability lifecycle, four role descriptions, service agents, interaction protocol (5 phases + 2 extensions), escalation. An agent needing only Phase 4 consensus-check rules must scan all 291 lines. The §numbering anchors exist in prose but are not machine-parsable as a section index — sequential scan required. Same pattern in `documentation-rules` (~200+ lines), `glossary` (254 lines), and `planned-architecture` (multi-section). Per-topic fragments would reduce per-query read cost from O(N lines) to O(1 document) at the cost of more manifest entries and navigation overhead.

### [medium] SUBJ-005 Dual-tree routing: unidirectional spec_refs create reverse-traversal blind spot

Guides carry `spec_refs` linking forward to source specs (e.g., `session-scenarios` refs `protocol-core`, `scenario`, `project-concept`). This gives Layer 2 a clean forward path: guide → spec → deeper spec. But an agent starting from a spec concept has no way to discover its corresponding guide — `spec_refs` is one-directional. The manifest stores guides and specs as separate entries with different paths, so searching "operator workflow" finds an unrelated entry unless the agent knows the language distinction (English→spec, Russian→guide). Manual routing via AGENTS.md depends on agent compliance, not enforcement.

### [low] SUBJ-007 No per-task read-set mapping; retrieval obligations are prose-only

Three representative tasks require different read-sets, but the obligations exist only as prose rules in AGENTS.md and documentation-rules — no structured "task profile" that `check_all.py` could validate against. Retrieval completeness is judged by agent diligence, not machine-checkable invariants. Future enhancement: machine-readable profiles listing required doc IDs per task type.

---

## Recommendations

1. Add one-line `purpose:` field to manifest entries (≤80 chars human prose) — lightweight semantic anchor enabling Layer 1 partial discrimination without full-content enrichment overhead.
2. Include `source_sha256` per entry in manifest to detect drift-from-reality silently (addresses silent-routing failures, CA-3 Q3).
3. Fragment monolithic specs (>200 lines covering >3 distinct topics) into per-topic subdocuments with cross-links — reduces per-query read cost from full-body to targeted access.
4. Implement `check_all.py` guard for new spec sections referencing draft/archive docs without noting version-mismatch risk.
5. Add reverse `spec_refs` on spec entries pointing to corresponding guides — bidirectional cross-tree navigation.

---

## Open Questions

1. What is the exact token-budget impact of adding `purpose:` to Layer 1 responses — does the extra metadata per entry exceed the ≤4K output ceiling for high-cardinality queries?
2. Can `gen_manifest.py` compute `source_sha256` without introducing a measurable pre-commit latency penalty in CI?
3. Does fragmenting large specs introduce navigation hops (open A, discover B referenced inside A, open B) that negate the per-query read savings for multi-topic tasks?

---

## Status
concerns
