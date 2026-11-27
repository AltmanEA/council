# Data Modeler — Round 1

## Reaffirmed
- **`summary` survives.** A one-line scope statement is necessary but not sufficient; `purpose:` alone (IRE) gives Layer 1 one axis of semantic discrimination but leaves guide-discovery, task-routing, and drift-detection unsolved. My four-field package (`summary`, `guide_ref`, `task_types`, `content_hash`) remains justified.
- **`guide_ref` on specs survives.** Zero reverse pointers (DM HIGH) is a real gap for EN-task agents. IRE's C-5 agrees (medium severity). Additive: optional field on spec entries only.
- **`content_hash` survives IR critique.** IRE calls per-entry SHA reject-on-mismatch critical — agree. My `content_hash` is mechanically derived by `gen_manifest.py` from the source file's SHA-256, so it *doesn't decay* like author-maintained fields. It detects silent routing failure (CA-3 Q3), which IRE independently flags as Defect B.

## Adjusted
- **`task_types` is author-maintained prose, prone to drift.** Revised: make it an *optional* free-text string array rather than a required enum. Authors maintain it at write-time alongside frontmatter; if it decays, the worst case is a missed read-set optimization, not a routing failure. Mechanically-derived (`content_hash`) ≠ author-maintained (`summary`, `task_types`); treat them differently in audit.
- **`summary` capped at ≤200 chars** (not unbounded). Keeps Layer 1 output-bounds intact while allowing disambiguation beyond a single line. `purpose:` ≤80 (IRE) is effectively a subfield — I fold that constraint into the same field rather than adding redundancy.
- Field survival matrix under IRE critique:
  - ✅ `summary` (author-maintained, ≤200, low-severity decay)
  - ✅ `guide_ref` (author-maintained but sparse: only on specs that have guides; decay = missed guide, not broken routing)
  - ⚠️ `task_types` (author-maintained, stripped to optional strings)
  - ✅ `content_hash` (mechanically-derived, zero decay, IRE-aligned with its Defect B fix)

## Counters
- **Abstraction enum (DM HIGH)** is *additive-safe validation*. Adding `VALID_ABSTRACTIONS` to `docmeta.validate()` does not gate reads — unknown values produce advisory findings (exit code 1), consistent with never-gating principle. Existing valid values remain accepted; new violations surface advisoryly. No conflict with exit-code semantics.
- **Versioned index-schema contract (OQ2/OQ3):** IRE dismisses Layer-1-speculation about Moderator querying manifest as premature. Counter: Selector already declares `contract_version="2.0.0"` (§6.1 of Selector spec). Manifest needs an equivalent `manifest_schema_version` so Selector/Moderator can evolve their query contracts without breaking consumers. This isn't Layer-1 speculation — it's *Schema Evolution 101*: the contract lives between manifest producer (`gen_manifest.py`) and consumers (Selector, future Moderator), separate from agent skill-layer decisions.

## Compromises
- **No `source_sha256` redundancy:** IRE wants per-entry hash stored in manifest *and* reject-on-mismatch. I accept the hash-in-manifest part but decline "reject reads" as a gating action — manifest freshness check becomes advisory pre-call hook (consistent with documenter-service principles). The operator runs post-commit checks; bad commits revert per existing audit/revert flow.
- **Unified dependencies schema deferred.** SA's `references` vs `spec_refs` inconsistency is valid (my own LOW finding), but a unified `dependencies` with role/type would be a schema-breaking migration across all 47 entries. Fold into round 2.

## Position Delta
DM moved from "four equal fields" to a **tiered package**: `content_hash` (mechanical, non-decay) + `summary`/`guide_ref`/`task_types` (author-maintained, decay-tolerant optional). Added `manifest_schema_version` to answer OQ3. Abstraction enum clarified as advisory-only validation, no gating conflict.
