# Role Analyzer — Human-Readable Justification

Session: sess-doc-documenter-consistency-v2 · engine draft@808d5bb · mode dev-dogfood
Contract: `.engine/draft-rehearsal-1/index.md` §Pre-Phase 0 (advisory; Core locked).

**Self-assessed complexity:** complex (D1–D4 all NO: ≈7+ files, hundreds of lines,
multiple directories, 4+ roles).

**Core (locked, always active):** Architect · Reliability & Security Specialist ·
Human-Centric Designer · Operations Engineer.

## Recommended Extended roles (advisory — operator decides)

### 1. Terminology & Documentation Governance Lead
Post-Spec+Guide contour pairs EN specs with RU guides via `spec_refs`. Terminology
drift, stale pins, and restatement-vs-reference authority violations (§2.7) are
domain-specific failure modes not inherently covered by any Core perspective.
Angle: glossary-consistent terms across spec/guide pairs; "references, never
restates" enforcement; migration residue in RU-language guidance.

### 2. Compliance & Audit Analyst
The audit hinges on distinguishing dangling *live* references to retired machinery
from properly marked history/archive — systematic checklist traversal of every
claimed inventory location against ground truth, plus dual-layer archive-marker
correctness (frontmatter `Status: archive` + path prefix).
Angle: claim-vs-reality gap detection across the four tooling-listing locations.

## Operator decision
Pending (2026-11-27). Recorded below after scenario preview approval.

- decision: **accepted — both extended roles activated** (operator, 2026-11-27, scenario
  preview approval; roster = Core 4 + Terminology & Documentation Governance Lead +
  Compliance & Audit Analyst). Proceeding to CA-3 Clarification Pass.
