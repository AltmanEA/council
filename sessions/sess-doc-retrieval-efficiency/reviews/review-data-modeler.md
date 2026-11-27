# Data Modeler Review

## Summary Position

The retrieval data models (manifest v0.4 schema + frontmatter v1.x + Selector Layer 1/2 output contract + `spec_refs`) form a functionally correct but **coarsely-grained index**. Every agent must open every doc body to extract selection-relevant knowledge (scope, content summary, required prerequisites, topical labels). The index supplies identity, location, lifecycle state, and dual-tree relationship — but not *retrieval intent*. This produces mandatory full-read overhead for any non-trivial routing decision, which is precisely the efficiency problem CA-3 targets. Critical risk: `guides` are discoverable via the same flat list as specs, forcing either blind reads of all N+M items or implicit type-guessing; the index carries enough signal (`type`, `abstraction`, `spec_refs`) to build a filter but none of the per-doc content scope fields that would make filtering deterministic.

---

## Key Findings

### [CRITICAL] Manifest entries lack any content-scope field — agents cannot select "which doc" from the index alone.

**SUBJ-003**, **SUBJ-001**: The manifest schema v0.4 stores `id/path/title/version/status/abstraction/type/spec_refs/changelog-path/references/allow_non_index_paths`. Of these, `title` is the only semi-retrieval-relevant field, and it carries only the document's heading text — not its scope, purpose, or task-coverage. There is no summary, keywords, domain-tags, or even a structured `covers:` list. An agent asked "how do I add a new Council role?" must scan the title list, infer relevance, then open every candidate. Evidence: 47 document entries exist; `title` values like "Council", "Documentation Rules", "Protocol Core" require body-open to distinguish a role-model section from a governance-overview section. The manifest's `type` and `abstraction` reduce the candidate set but do not eliminate reads. Project-Wide: All 47 documents share this gap; every task routing requires ≥2 file opens (manifest + candidate body) as a minimum floor.

### [HIGH] Guide-index-to-spec lookup via `spec_refs` solves cross-tree navigation but does not work in reverse — spec consumers cannot find their guide derivative from the index.

**SUBJ-005**: `spec_refs` exists on *guide* entries only, mapping `{id, version}` back to their spec anchors. A guide→spec resolver works perfectly. The inverse — "what guide(s) exist for spec X?" — requires scanning every guide's `spec_refs` list or loading all guide bodies. No manifest field points *from* spec *to* guide. This is additive-safe (adding a `has_guide_ref` on spec entries would be backward-compatible) but currently creates silent gaps for English-task agents who want to check if a Russian guide exists before skipping `docs/guide/` entirely. Project-Wide: 6 guides carry `spec_refs`; 0 specs carry reverse pointers.

### [HIGH] `abstraction` vocabulary is documented in prose (§7.4) but absent from the machine-facing schema contract.

**SUBJ-001**, **SUBJ-008**: Four values (`conceptual`, `protocol`, `format`, `reference`) appear in AGENTS.md §1.7 and documentation-rules §7.4, but the manifest generator (`gen_manifest.py`) performs no enum validation on `abstraction` — `docmeta.py`'s `KNOWN_KEYS` lists it as a recognized key but `validate()` imposes no value constraints beyond presence. A consumer receiving `abstraction: xyz` has no schema-enforced guarantee of value semantics. Routing an agent by abstraction (e.g., "show me all protocol specs") is possible only via trusted-consumer convention, not enforced contract. Project-Wide: 47 manifest entries; any could carry an unexpected `Abstraction` value without parse-level rejection. Additive migration path: `docmeta.py` could introduce `VALID_ABSTRACTIONS = ("conceptual","protocol","format","reference")` — existing values remain valid, unknown values become high-severity findings.

### [HIGH] Selector Layer 2 output contract omits per-document scope/metadata that would let callers avoid re-reading fact sources.

**SUBJ-004**: Layer 2 returns `facts[]`, `sources[]` (SHA-256), `integrity{}`, and nine legacy Layer 1 fields. Each fact carries provenance (manifest id, path, title/version/status, optional anchor/excerpt), but there is no aggregate "document scope" block that tells a caller *"this source covers X, Y topics"* before opening it. For repeated queries on related tasks, the contract does not cache or expose document-level fingerprints (beyond SHA-256 for integrity). A caller answering "is this covered in the glossary?" still must fetch the glossary body because the index-only path returns no term-index either. Project-Wide: No manifest entry carries a term-list, keyword-set, or section-map — so every fact-source lookup eventually resolves to a full read unless the caller happens to know the exact heading.

### [MEDIUM] `spec_refs` cardinality is unbounded but semantically a soft pin — version drift between guide pin and actual spec content is undetectable from the index alone.

**SUBJ-005**: `spec_refs` holds `{id, version}` pairs as *freshness anchors*, not strict compatibility gates (documentation-rules §7.8: "never a parity machinery"). A guide pinned to `protocol-core 0.12.0` may reference sections that were rewritten in 0.12.1 → the pin is a stale hint, not a correctness guarantee. The audit tool surfaces this advisorily via `guide-stale`, but consumers (agents, future Moderator) cannot determine from the index alone whether a guide is trustworthy at its pin version without opening both the guide and the spec body to compare. The one-line fix direction: consider adding a `pin_compatible_until: <version>` or a hash digest of the spec content at pin time. Additive: the field is optional. Breaking: interpreting `spec_refs[].version` as a strict compatibility boundary would break all existing guides that rely on fuzzy pinning. Project-Wide: 6 guide entries carry `spec_refs` totaling 12 pins; 0 enforce cross-version consistency.

### [MEDIUM] No manifest field records expected reader count / task-type association — routing decisions remain manual inference.

**SUBJ-007**: Zero manifest entries carry a concept equivalent to "who should read this" or "what task does this serve." An orchestrator building a read-set for "conduct a fallback council session" must manually correlate: glossary (terms), protocol-core (role model, interaction protocol), scenario (scenario parameterization), session-scenarios guide (walkthrough), operator-workflow guide (operator actions), fallback/index.md (fallback procedure). No single field aggregates this. The one-line fix direction: an optional `task_types: [...]` or `consumers: [...]` string array on manifest entries. Additive: optional field on individual entries. Project-Wide: No evidence of any cross-cutting "read-map" construct in the current corpus or tools.

### [LOW] `references` (on non-index paths) and `spec_refs` (on guides) coexist with overlapping semantics but different schemas and different enforcement.

**SUBJ-003**: `references` appears on multi-doc spec indexes (e.g., `planned-architecture` listing layers as child IDs); `spec_refs` appears on guides mapping back to parent specs. Both express dependencies but differ: `references` is a flat list of strings (no version pinning), `spec_refs` is a list of `{id, version}` mappings. The audit tool validates `spec_refs` shape rigidly (`docmeta.validate` lines 214–233) but places no structural constraint on `references` beyond existence. If a project later seeks uniform dependency modeling, the two structures will need reconciliation. Additive: introducing a unified `dependencies` array schema with optional version. Breaking: retiring `references` or `spec_refs` retroactively would invalidate existing entries.

---

## Recommendations

1. Add optional `summary` field (one-line purpose statement) to manifest schema — enables pre-filter without body open.
2. Document abstraction vocabulary as an enum in `docmeta.py` with `KNOWN_VALID_ABSTRACTIONS` constant — makes value trustworthiness machine-enforceable.
3. Add reverse-guide-pointer: optional `guide_ref` on spec entries pointing to corresponding guide id — eliminates blind guide scans.
4. Extend Selector Layer 2 output contract to include a per-source `scope_summary` derived from doc metadata (title + abstraction + first-section headings) — reduces re-fetch for repeated queries.
5. Consider `spec_refs` version-to-hash: add `spec_refs[].content_hash` (or derive it mechanically) so consumers can detect pin-drift without opening bodies.

---

## Open Questions

1. Should `abstraction` be promoted from "recognized key" to enumerated schema constraint in `docmeta.validate()`? (Additive change to validator, no breaking change to existing data.)
2. Is the absence of a "minimum viable index" specification (i.e., the formal contract describing what fields every manifest consumer *must* expect) intentional, or should the `selector` spec declare a baseline index schema it depends on?
3. Does the planned future Moderator runtime intend to query the manifest programmatically, or only the skill/skill-chain layer? If the former, the manifest needs a versioned schema contract (similar to Selector's `contract_version="2.0.0"` pattern).

---

## Status

**concerns**

The models work correctly for their narrow purpose (layout index + lineage tracking) but are insufficient for retrieval-efficiency optimization. The core gap is systematic: the manifest was designed as a layout printer, not a retrieval index. Remediation is additive (new optional fields), never breaking — but the work must be scoped post-collection since this session is pure collection mode per CA-3 Q2.
