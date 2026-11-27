# Architect Review

## Summary Position

The retrieval architecture is structurally sound in its two-tier separation but suffers from non-trivial routing cost due to procedural chaining and manifests with insufficient selection metadata, creating both latency and reliability risks.

## Key Findings

- **[HIGH] SUBJ-001 — Procedural routing requires sequential mandatory hops with no parallelization.** The agent path for any spec-edit task chains AGENTS.md → manifest → glossary → documentation-rules → target spec + changelog as *sequential* prerequisites. AGENTS.md §1 explicitly mandates reading all three before any work begins, and the glossary is "read before using terms verbatim." A spec-write task forces ≥5 file opens just to reach the first content decision point. This is a structural bottleneck: there is no single entry point or composite jump-start artifact; every role must independently execute the same router-hop chain. **Project-Wide: affects all agent roles and human operators starting new sessions.**

- **[HIGH] SUBJ-003 — Manifest metadata schema lacks selection-enabling fields.** Reading `docs-manifest.yaml` entries reveals only `{id, path, title, version, status, abstraction, type, spec_refs?, references?, changelog-path}`. No summary, keywords, section map, or consumers field exists. This means an agent cannot select a document without opening it — even identifying which sections cover a query requires a body read. The manifest can confirm existence and authority but not relevance. An enrichment proposal (SUBJ-003 direction) is plausible; the current index is effectively a directory listing masquerading as an index. **Project-Wide: the manifest serves all retrievals regardless of selector contour.**

- **[MEDIUM] SUBJ-004 — Selector contour has a gap between Layer 2 capability and Layer 1 availability, and archive/guide coverage is policy-limited rather than architecturally constrained.** From `.opencode/agents/selector.md`, Selector has no shell access and no ability to invoke deterministic adapters — budgets, SHA-256, and validators are "policy-level guarantees," never machine-enforced. Layer 2 reads codebase content opt-in (`reveal_code=True`) but defaults to doc-only; archive content requires explicit opt-in and is always labeled historical. The gap is that neither layer surfaces a section-level map (compounded by SUBJ-003 manifest limitation), so "facts+references" still forces whole-file reads when the user needs one section. Guides are excluded by default (English authoritative); they're surfaced only on explicit request. Selector correctly enforces the Spec+Guide model but does not reduce read-count below what manual routing already requires. **Project-Wide: Selector applies to all tool calls today.**

- **[MEDIUM] SUBJ-002 — One-file-per-document convention creates unnecessary read cost for section-scope tasks.** Observed: `protocol-core/index.md` is ~291 lines covering roles, capability lifecycle, scenario protocol, service agents, and more; `service-contract/index.md` is ~262 lines covering schemas, enums, session manifest, event envelope, artifacts, error codes, and more; `glossary/index.md` is ~254 lines. While §-numbering and frontmatter provide anchors, an agent editing a single section (§Role Model) must process the entire file contextually. The 200-line limit rule (§7.3) exists but many specs exceed it (protocol-core at 291, service-contract at 262). Section-level fragments would allow targeted reads; current structure forces either full-file context or fragile line-number reliance. **Project-Wide: all monolithic index.md documents suffer this.**

- **[MEDIUM] SUBJ-005 — Dual-tree routing is procedurally clear but structurally coupled through `spec_refs`.** AGENTS.md §1 clearly states English specs are authoritative and Russian guides are derivative — an English-task agent skips guides outright. However, `spec_refs` is a pin-list (not a dependency graph): guides reference spec IDs but specs do not reference their guides. There's no reverse coupling edge, meaning the audit tool (`check_all.py`) can detect stale guides but agents cannot discover which guides cover a topic from a spec alone. For a human operator reading Russian, this works fine; for an agent needing the guide-equivalent of a spec change, there's no upward traversal path from spec → guide. **Project-Wide: every guide-spec pair is affected.**

- **[LOW] SUBJ-008 — Constraint compatibility is well-articulated but unenforced.** The brief and existing specs cite constraints (Spec+Guide model, sole-manifest-writer, Maximum simplicity) as boundaries for candidate improvements, but none are programmatically verifiable. They are governance text, not structural guards. The risk is low because **Instant operator approval** serves as the safety net, but during collection mode where proposals accumulate, this lack of enforcement could allow an impractical design to gain traction in discussion. **Project-Wide: affects future improvement evaluation.**

## Recommendations

1. Create a single-entry jump-start artifact (e.g. `docs/spec/agent-onboarding/index.md`) that consolidates the router-hop chain (AGENTS.md directives, manifest lookup instructions, glossary access, documentation-rules essentials) into one file readable in ≤200 lines, eliminating the mandatory sequential chain.
2. Enrich manifest schema with at least a freeform `summary:` or structured `sections:` field on spec entries to enable relevance-based selection without opening the document body.
3. Design a section-level fragment scheme for monolithic specs (stable sub-document identifiers with cross-references) while respecting the one-commit invariant and Migration Protocol.
4. Add reverse spec→guide resolution in the manifest generator (`gen_manifest.py` builds a guide-index indexed by `spec_refs.id` so agents can look up guide mirrors).
5. Define a test harness for the constraint-compatibility checks (Spec+Guide adherence, sole-writer invariants, Maximum simplicity gate) that runs deterministically alongside `check_all.py` to surface violations during the proposal phase, not just post-commit.

## Open Questions

1. What is the measured token cost delta between reading AGENTS.md (117 lines of dense procedural instructions) versus reading a consolidated onboarding artifact (~200 lines), given that the latter duplicates content already elsewhere? Is the compression ratio worth the maintenance burden?
2. Does Selector's policy-level guarantee model (no machine-enforced budgets/SHA-256 in the subagent form) create a real reliability risk, or is the adversarial scenario limited to misreporting rather than incorrect retrieval?
3. How should `allow_non_index_paths: true` entries (documenter-service impl-guide, planned-architecture layers, service-contract/error-management) interact with manifest enrichment — do they appear separately or as children of their parent spec?

## Status
concerns
