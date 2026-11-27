# Pre-Phase 0 — Role Analyzer Justification

Session: `sess-doc-retrieval-efficiency` · engine draft@808d5bb · 2026-11-27
Self-assessed complexity: **complex** · Core locked: Architect, Reliability & Security Specialist, Human-Centric Designer

## Information Retrieval Engineer
Task is fundamentally about measuring and optimizing agent information discovery
paths — hop counts, file opens required to answer a question, metadata sufficiency
for index-based selection without body reads. No standard Council role has IR
training: relevance ranking, query-to-doc matching precision, index completeness,
retrieval-cost modeling are the native lens for SUBJ-001/002/003. Maps concrete
agent reading sequences to measurable IR metrics.

## Systems Analyst
Structural coupling between documentation trees (spec EN / guide RU),
cross-reference graphs (glossary → spec → guide → archive), and the Selector
contour as connecting mechanism. Duplication detection and coupling density
(SUBJ-005, SUBJ-007) are systemic properties: dependency-graph tracing,
transitive closure, redundant-edge removal; detects cycles/dead-ends that
inflate hop count.

## Data Modeler
Focus areas converge on schema adequacy: manifest fields (SUBJ-003), `spec_refs`
as cheap dependency map (SUBJ-005), machine-checkable retrieval obligations as
structured fields vs prose (SUBJ-007). Assesses impact on sole-manifest-writer
invariant and `gen_manifest.py` determinism.

## Accessibility & Usability Designer
Constraint compatibility (SUBJ-008): structural changes must stay usable for
English- and Russian-dominant agents, respect Spec+Guide separation, avoid
cognitive overhead. Multi-language navigation, skip-rules for non-authoritative
trees, §-reference resolvability without opening targets (SUBJ-006).

## Operator Decision (2026-11-27, in-chat)
- Recommendation was 4 extended roles (roster total 7); operator decision:
  **CUT to 6** — Accessibility & Usability Designer removed (overlaps HCD).
- Final roster (6): Architect, Reliability & Security Specialist,
  Human-Centric Designer, Information Retrieval Engineer, Systems Analyst,
  Data Modeler.
- CA-3 Clarification Pass: MANDATORY (Complex, non-meta) → runs after this approval.
