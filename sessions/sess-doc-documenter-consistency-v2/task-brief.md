# Session Task Brief (v2) — Documenter Documentation Consistency & Completeness

> Supersedes invalid v1 (`sessions/sess-doc-documenter-consistency-invalid-v1/`).
> v1 invalidated: CA-3 + Role Analyzer skipped via wrong meta-classification (operator decision).

## Provenance (copied to consensus-doc header)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-dogfood
- **engine:** draft@808d5bb (`.engine/draft-rehearsal-1`, tag `draft-rehearsal-1`)
- **arbiter:** n/a (content council, not a gate window)

### Session Goal
Audit the *current* Documenter documentation set for internal consistency and
completeness after the 2026-11-19 concept revision and the 2026-11-27 Spec+Guide
migration — identify stale cross-references, retired-machinery residue presented as
live, contract/implementation drift, and gaps between concept spec, implementation
guide, audited rules, skill, tool registry, and operator guide — and produce an
ordered, operator-actionable defect list with fix owners and landing tracks.

### Task Complexity Assessment
- [ ] D1: Files ≤ 3 → **NO** (contour ≈ 7+ files)
- [ ] D2: Lines ≤ 50 → **NO**
- [ ] D3: Directories ≤ 2 → **NO**
- [ ] D4: Roles ≤ 3 → **NO**

Classification: **Complex** → NOT simple, NOT a procedure-analysis meta task →
**CA-3 Clarification Pass is MANDATORY** (`draft/index.md` §Clarification Pass
skip guards do not apply).

### Pre-Phase 0 fields
- **analyzer_enabled:** `true` (complex task; extended-role recommendation required)
- **enable_clarification_pass:** `true`

### Focus Areas
- [ ] Dangling references to retired machinery (translation engine, docs/en|ru trees,
      vendor lock chain) presented as live in the Documenter contour.
- [ ] Concept ↔ impl-guide ↔ rules ↔ skill agreement (principles, loop, audit
      contract, Approval Card, approve grammar).
- [ ] Archive convention consistency (dual-layer, guard file) and ru-legacy residue.
- [ ] Surviving-tooling inventory exactness across its four listing locations.
- [ ] Guide spec_refs freshness and v2-concept faithfulness.
- [ ] Restatement/authority violations ("references, never restates").

### Subject List
- `SUBJ-001`: concept spec ↔ impl-guide ↔ documentation-rules consistency (principles, loop, audit contract, approve grammar)
- `SUBJ-002`: dangling references to retired Spec+Guide/translation machinery
- `SUBJ-003`: surviving-tooling inventory completeness/exactness (4 locations)
- `SUBJ-004`: tool-contract anchor resolvability in tools/README.md
- `SUBJ-005`: operator guide spec_refs + v2 faithfulness
- `SUBJ-006`: archive dual-layer convention (guard file, changelog attribution)
- `SUBJ-007`: SKILL.md alignment with v2 concept + impl-guide (card, retirement residue)

### Additional Context / Constraints
- Conducted by the draft engine (dev-dogfood, Mode B). Fixes land post-approve via the
  Documentation Worker (docs) + ordinary commits (implementation files, §1.6); not in
  session.
- Distinguish legitimate historical references (marked history/archive) from dangling
  live references — only the latter are defects.
- v1 review outputs exist under `../sess-doc-documenter-consistency-invalid-v1/` for
  reference but roles must form independent positions; cross-contamination prohibited
  until Phase 3.

### Brief Amendments (CA-3, operator answers 2026-11-27 — authoritative)
- **Q1 (scope of contour): YES — includes implementation files** (`AGENTS.md`,
  `SKILL.md`, `tools/README.md`) alongside manifest-tracked `docs/` documents. Read-set:
  the full Documenter contour across both classes; landing split Documenter-scope vs
  ordinary commits is a *fix*-phase concern, not an audit-scope limit.
- **Q2 (historical-reference criterion): BOTH markers required** — lawful historical
  reference = (a) resides under an archive path prefix (`docs/spec/archive/…`,
  `tools/archive/`, `defaults/archive/`, etc.) AND (b) carries an explicit history
  annotation (date + producing consensus, e.g. "retired 2026-11-27, consensus
  `sess-…`"). Missing either → treated as dangling live residue.
- **Q3 (verification depth): prose-vs-prose consistency is sufficient**; runtime
  verification of tools only where a finding already alleges a runtime claim
  (spot-check allowed, no systematic CLI audit). Track T (code fixes) = follow-up.
- **Q4 (inventory rule): ALL currently-operational tools** must appear in every
  listing site (or defer by pointer, per the council's own Option-B candidate).
  Dogfood toolbox absence IS a defect.
- **Q5 (active operator workflows): first dogfood council — operator cannot answer.**
  Treated as unanswered: no friction/aspiration filtering; roles assess all documented
  workflows at face value; approve-grammar baseline remains contested → carried to the
  Phase 5 Post-Council questionnaire.
- `brief_version: 2` · `pre_phase_0: {state: complete, analyzer: accepted-both-extended,
  clari_pass: complete, answers_merged: 4, dismissed: 0}` → Phase 1.

