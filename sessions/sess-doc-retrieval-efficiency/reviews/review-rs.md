# Reliability & Security Specialist Review

## Summary Position
Documentation retrieval infrastructure lacks continuous verification between manifest metadata and file-level reality, creating a class of silent-routing failures where agents follow stale or incorrect manifest data without detection — no automated guardrail exists between manual `check_all.py` execution and real-time agent decision-making.

## Key Findings

- **[HIGH] SUBJ-001 / SUBJ-003 — Silent manifest-stale routing:** Agents are instructed by AGENTS.md to "read documentation only via manifest paths" and "NOT scan the filesystem blindly." If manifest version/path/status is stale, agents act on wrong information unaware. No continuous parity enforcement exists: `gen_manifest.py --check` exits 0 clean *today*, but there is no pre-call hook binding agent reads to manifest freshness — parity is manual and post-hoc. Agent discovery depends on a single mutable YAML file with no schema validation at read time (§manifest-parity rule-6 is advisory pre-commit only, exit codes 0/1/2 are informational, never gating). **Failure mode:** manifest says `version: 0.3.1`, file frontmatter says `0.4.0`; agent assumes backward-compatible minor version, misses new constraints introduced in the bump.

- **[HIGH] Project-Wide — Silent §Name cross-reference decay:** `check_all.py` reports 58 findings (all LOW/MEDIUM) including ~20 `ambiguous-section-reference` and ~30 `unresolved-reference`. When a spec section is renamed/moved, cross-references elsewhere become stale but resolution fails silently (LOW for numeric refs, MEDIUM for unbound §Name matching no heading corpus-wide, LOW for ambiguous multi-candidate). Agents resolving cross-references see "unresolved" or get a false-positive match against an unrelated file — and the protocol provides no notification mechanism. **Failure mode:** §'ConsensusVerdict' resolves against glossary instead of service-contract/index.md (both show ambiguous); agent reasons about a different schema structure without awareness.

- **[MEDIUM] SUBJ-004 — Selector manifest-integrity enforcement gap between spec and deployment:** The Selector spec (`docs/spec/selector/index.md`) mandates `sha256` checksum verification of the manifest before each read, with structured gap reporting on manifest failure (`error_kind: not_found | empty | parse_error | io_error | unknown`). But the fallback subagent config (`.opencode/agents/selector.md` line 6: "budgets, SHA-256 checks and validators are policy-level guarantees for this form — never claim they were machine-enforced") explicitly states SHA-256 cannot be enforced in the subagent context. LLM-as-selector operates on trust, not cryptographic verification. **Failure mode:** corrupted/stale manifest in session workspace goes undetected; Selector returns facts from wrong version; cascading decisions built on corrupted index.

- **[MEDIUM] SUBJ-001 — AGENTS.md router fragility:** AGENTS.md (§1.7 Cross-References table) hardcodes paths (`/.agents/skills/documentation/SKILL.md`, `tools/check_all.py`, `fallback/index.md`) that are outside manifest scope (per §1.6, implementation files are excluded). These paths are referenced by every agent as routing anchors but have zero drift detection. A path change (e.g., skill relocation, tool rename) breaks all agents simultaneously with no error signal — the agent attempts to follow the path, encounters FileNotFoundError, and falls back to heuristic guesswork (or silently succeeds using cached/old context). **Affected subjects:** all routing-dependent tasks (SUBJ-001, SUBJ-005).

- **[MEDIUM] SUBJ-007 — Tool behavior contracts have no automated verification:** Prose-contract synchronization (§1.7 in AGENTS.md) requires that whenever a tool's behavior changes, its prose documentation must be updated in the same changeset. However, `check_all.py` does NOT verify prose-contract alignment — it checks documentation-rules compliance, cross-ref integrity, and manifest parity, but nothing validates that `tools/README.md` or the Documentation Worker skill description matches actual tool behavior. **Failure mode:** tool interface changes (new args, different exit codes, changed semantics) while prose remains stale → agents invoke tools incorrectly.

- **[LOW-MEDIUM] Project-Wide — Archive content discoverability creates ambiguity pressure:** Archived documents (11+ entries under `docs/spec/archive/`) remain in the manifest with proper `type: spec` status but are semantically "history only, never authority." Selector Layer 2 defaults to surfacing docs from manifest; archive filtering is opt-in (`layer2_selector.py` excludes by default, but the subagent form delegates to LLM policy). An agent querying general Council architecture may surface archived v0.x Documenter contracts alongside current v2.0.0 specs, creating conflicting guidance. The `Status: archive` field in manifest frontmatter is present but its enforcement relies on LLM interpretation, not machine logic.

- **[LOW] SUBJ-005 — Dual-tree version correlation has no automated enforcement:** Guides carry `spec_refs: [{id, version}]` pinning the spec versions they reference, but `check_all.py`'s `guide-stale` rule produces no output (no stale guides detected currently). This is advisory — it compares guide `spec_refs` versions against spec frontmatter versions but does not block anything. **Failure mode:** a spec moves from 0.12.0 → 0.13.0 with semantic changes; guide still claims `version: 0.12.0` in spec_refs; human readers of the guide follow outdated instructions.

## Recommendations

1. SUBJ-001: Instrument manifest freshness into agent startup — agent harness should hash manifest on session start and compare against last-known-hash, aborting with explicit signal if drifted.
2. Project-Wide: Make `check_all.py` exit codes gating (rc=2 blocks execution, rc=1 alerts) rather than advisory-only.
3. SUBJ-004: Enforce manifest sha256 at the subagent config level via OpenCode permissions or a wrapper constraint so policy becomes structural.
4. SUBJ-007: Add a deterministic prose-contract assertion tool (or extend check_all) that verifies documented tool CLI signatures against actual argparse schemas.
5. Project-Wide: Add manifest entry `discovery_weight` or `must_read_first` flag for prerequisite documents (glossary, AGENTS.md) so Selector Layer 1/Layer 2 can automatically include them without forcing full-body reads.

## Open Questions

1. Should the manifest generator (`gen_manifest.py`) also produce a machine-readable dependency graph (file-to-file edges from `spec_refs`, `references:` frontmatter, and `§` cross-references) that could power automated routing-path validation?
2. Is there a feasible path to make the subagent Selector's SHA-256 check structurally enforceable within OpenCode's permission model, or must we accept it as a trust boundary?
3. What constitutes acceptable SLA for manifest-parity between document edits and regeneration — should it be immediate (commit hook) or bounded-tolerated (within session window)?

## Status

**concerns**
