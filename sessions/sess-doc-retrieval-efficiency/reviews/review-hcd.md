# Human-Centric Designer Review

## Summary Position

The current documentation structure imposes an unreasonably high mandatory-read tax on every discovery operation (AGENTS.md + manifest + glossary as an obligate prefix chain), conflates two audiences without routing clarity, and offers no task-type→read-set mapping—creating silent-routing risk especially when agents lack manifest access or encounter structural drift.

## Key Findings

### Critical / High severity

- **[critical] Project-Wide: obligatory triad prefix — every single document read must pass through three mandatory hops.** An agent arriving at this repo *must* open AGENTS.md (~117 lines), then docs-manifest.yaml (~445 lines of YAML entries with zero summaries/keywords/consumer metadata), then — by glossary rule — docs/spec/glossary/index.md (254 lines). This is ~816 lines of eager-read tax per task, regardless of whether the agent needs one page or all of them. No task-type filter exists; even a simple "bump the version field on one changelog entry" forces full-glossary consumption. `<SUBJ-001>`, `<SUBJ-006>`

- **[critical] Silent routing failure via stale or missing manifest entries.** Manifest entries like `documenter-service-mvp-contract` point to `docs/spec/archive/documenter-service/mvp-contract.md` while the same `mvp-contract` content also appears under other archive IDs; similarly, multiple archive entries share identical `changelog-path` values (e.g., `CHANGELOGS/documenter-service.changes.md` repeated across `documenter-service`, `documenter-service-legacy`, `documenter-service-tier2-workflow`). If `gen_manifest.py` falls out of sync with filesystem reality, an agent following manifest guidance silently operates on a wrong or missing document — exactly the critical class specified by CA-3 Q3. The manifest has no integrity checksums and no "last regenerated" timestamp visible to callers. `<SUBJ-003>`, `<SUBJ-001>`

- **[high] Dual-tree language ambiguity creates false-positive discovery for English-task agents.** An English-speaking agent receiving a task brief in English has no programmatic signal from the manifest or from its own instruction set telling it to skip `docs/guide/`. The manifest carries `type: guide` per entry — but an LLM must *infer* that English agents should not open guides. Without explicit type-based routing in AGENTS.md's text (it says so only implicitly in prose), a naive agent may open guides unnecessarily, wasting context budget and potentially encountering untranslated or inconsistent terminology. The Selector spec correctly restricts guides to "on explicit request," but the raw manifest has no such restriction. `<SUBJ-005>`, `<SUBJ-004>`

- **[high] Monolithic index documents force full-file reads for section-scoped tasks.** Per the specification limit of 200 lines (§7.3), yet `docs/spec/protocol-core/index.md` is 291 lines, `docs/spec/service-contract/index.md` is 262 lines, and the glossary itself is 254 lines — all already over-budget. These are single-file-per-document conventions where an agent needing only the Phase 2 review protocol must scan ~291 lines or parse heading anchors. Section numbering (`§`) helps navigation if the reader can anchor directly, but without a section map or TOC in the manifest, the agent cannot *select which file to open* without reading its body. `<SUBJ-002>`, `<SUBJ-003>`

- **[high] Manual-path contour (AGENTS.md router) has higher cognitive load than the programmatic contour (Selector).** An operator asking "where do I run a council session?" navigates: guide index → getting-started → operator-workflow (126 lines Russian) → then cross-refers to protocol-core (291 lines English) → glossary. Meanwhile, the Selector spec defines a Layer 2 contract but in fallback mode it lives inside `.opencode/agents/selector.md` (34 lines config) which defers to `skill("selector")` — a tool integration that most operators don't invoke directly. The highest-cognitive-tax decision point is: "do I read the guide or the spec?" with no meta-instruction beyond "spec is authoritative, guide is derivative." An operator with partial English comprehension may open both trees and waste time reconciling them. `<SUBJ-005>`, `<SUBJ-001>`

### Medium severity

- **[medium] Glossary "read before use" is an unbounded eager-read obligation.** The glossary contains 60+ terms spanning roles, sessions, escalation, artifacts, principles, historical Documenter v0.x internals. The rule in AGENTS.md §1 says "Read the glossary before using domain terms verbatim" — this is absolute, not scoped. For a focused task ("audit changelog format"), reading 254 lines of terms about Council roles, phases, and legacy architecture is wasteful. A lazy-loading approach (fetch-term-by-term on first encounter) would reduce cost dramatically. `<SUBJ-006>`, `<SUBJ-001>`

- **[medium] Archive bloat in manifest inflates scanning cost and routing confusion.** At least 13 manifest entries are `status: archive` (Documenter v0.x legacy, translation project legacy). These take up space in manifest scans, may mislead agents into treating them as current, and consume memory/bandwidth when the full manifest is loaded. The archive index does guard them, but the manifest itself provides no filtering by status — every query loads all 40+ entries. `<SUBJ-003>`, `<SUBJ-005>`

## Recommendations

1. **Add a `router:` section to AGENTS.md with task-type → minimal-readset mappings** (≤5 lines each): e.g., "changing a changelog → read AGENTS.md §2, open CHANGELOGS/<id>.changes.md, write." This turns the current universal prefix into conditional routing. `<SUBJ-001>`
2. **Enrich manifest with machine-readable selection fields**: add optional `consumers[]` (role types / audience) and a short `abstract:` field per entry, enabling pre-open relevance judgement without file opens. `<SUBJ-003>`
3. **Lazy-load glossary: replace "read before use" with "lookup term when first encountered", caching in-context after first hit.** Provide a flat-index version (term-only line list, ~50 lines) extractable from the full glossary for initial scanning. `<SUBJ-006>`
4. **Fragment monolithic specs exceeding 200 lines into logical sub-documents with stable cross-refs**; start with protocol-core (291 lines) splitting sections like Role Model, Phases, and Capability Lifecycle into separate IDs. `<SUBJ-002>`
5. **Add manifest integrity signals**: include a `manifest_sha256:` header generated by gen_manifest.py and a `generated_at:` timestamp, enabling callers to verify freshness before acting on manifest data. `<SUBJ-003>`

## Open Questions

1. How much of the manifest-eager-read tax could be absorbed by caching strategies (agent framework-level doc caching vs fresh-attempt per call), and at what cost to correctness?
2. Should the dual-tree model eventually produce a lightweight EN-language guide layer (or a translated guide index) so English-task agents don't face a completely foreign-language first-hit?
3. What is the realistic break-even between adding summary/keyword fields to the manifest schema versus building a dedicated fast-query endpoint (e.g., a tiny HTTP API or embedded SQLite index) — and does either violate Maximum simplicity?

## Status

**concerns**

The fundamental design tension — a single universal router document that every agent must absorb, combined with an unbounded glossary prefix and manifest-only discovery offering no pre-read relevance signal — is a well-documented structural problem. My concerns center on the fact that CA-3 Q3 explicitly flags silent routing failures as critical, and the evidence shows exactly that failure mode: stale manifest entries pointing to archived/deleted content, no integrity checksum, and no way for a caller to validate freshness before committing to a retrieval path.
