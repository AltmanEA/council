# Session Task Brief — Documenter Documentation Consistency & Completeness

## Provenance (copied to consensus-doc header)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-dogfood
- **engine:** draft@808d5bb (`.engine/draft-rehearsal-1`, tag `draft-rehearsal-1`)
- **arbiter:** n/a (content council, not a gate window)
- **purpose:** content review of the Documenter documentation contour (not a rehearsal/gate session)

### Session Goal
Audit the *current* Documenter documentation set for **internal consistency and
completeness** after the 2026-11-19 concept revision and the 2026-11-27
Spec+Guide migration — identify stale cross-references, retired-machinery residue
left dangling, contract/implementation drift, and gaps between the concept spec,
implementation guide, the audited rules, the skill, the tool registry, and the
operator guide — and produce an ordered, operator-actionable list of defects with
recommended fix owners.

### Scope (the Documenter documentation contour)
Normative / authoritative:
- `docs/spec/documenter-service/index.md` (concept spec, v2.0.0)
- `docs/spec/documenter-service/impl-guide.md` (implementation guide, v0.6.1)
- `docs/spec/documentation-rules/index.md` (audited rules, v0.10.0)

Derivative / operational (implementation files per AGENTS.md §1.6, but bound by
prose-contract sync §1.7):
- `.agents/skills/documentation/SKILL.md` (sole writer, v3.0.0)
- `tools/README.md` (tool inventory + prose-contract registry)
- `docs/guide/operator-workflow/index.md` and `docs/guide/index.md` (Russian guides)
- `AGENTS.md` §2, §1.5, §1.7 (router clauses about the Documenter)

### Focus Areas
- [ ] **Dangling references to retired machinery.** The Spec+Guide migration
      retired the EN↔RU translation engine (`check_drift.py`,
      `translation_status.py`, `sync_translator.sh`, `defaults/translation.lock`,
      `documenter/artifacts/translation/`, `techdoc-translator`, ADR-014). Where do
      *live* documents still point at these as if they were active (not clearly
      marked history/archive)? Note especially tool-contract anchors.
- [ ] **Concept ↔ impl-guide ↔ rules ↔ skill consistency.** Do the three operator
      principles, the operating-loop steps, the audit-tool exit-code/rendering
      contract, the Approval-Card template, and the approve grammar agree across
      `index.md`, `impl-guide.md`, `documentation-rules`, and `SKILL.md`?
- [ ] **Manifest / archive dual-layer consistency.** Are the archive conventions
      (`docs/spec/archive/…`, `Status: archive`) described consistently, and does
      anything in the live contour depend on the retired `docs/ru` / `docs/en` tree
      layout?
- [ ] **Completeness of the surviving-tooling inventory.** Does the set named in
      `index.md` §Surviving tooling and `impl-guide.md` §Component inventory match
      what `tools/README.md` and `AGENTS.md` §1.7 actually list (e.g.
      `gen_engine.sh`, `check_engine_sync.py`, `check_forward_port.py`,
      `extract_project_findings.py`, `record_vendor_patch.py`)?
- [ ] **Guide staleness / spec_refs correctness.** Do the operator guide's
      `spec_refs` pins match current spec versions, and is the guide faithful to
      the v2 concept (no retired translation/approval-surface residue)?
- [ ] **Ambiguity / restatement violations.** `impl-guide.md` claims it "references,
      never restates" rules and "does not redefine behavior." Any place it drifts
      into restating or contradicting the concept spec?

### Questionnaire per Role

**Architect:**
- Q1: After the two redesigns, is the Documenter's *document topology* (which doc
  owns which truth) coherent — or are there ownership overlaps / orphans between
  the concept spec, impl-guide, rules, skill, and guide?
- Q2: Which cross-references now point across the live↔archive boundary in a way
  that makes an *archive* document load-bearing for a live tool contract
  (discoverability vs. "never authority")?

**Reliability & Security Specialist:**
- Q1: Which dangling references to retired machinery could cause an agent to
  invoke a retired tool / path / gate that no longer exists (silent failure or
  wrong behavior)?
- Q2: Does the "archive blind spot" / "semantic blindness" risk set in the concept
  spec still match what `check_all.py` actually enforces, or is there an
  over-claimed defense?

**Human-Centric Designer:**
- Q1: Can a fresh operator follow the approval loop end-to-end using only
  `index.md` + `SKILL.md` + the operator guide, without hitting a term or step that
  was retired but still appears?
- Q2: Is the Approval Card contract described identically everywhere, or does the
  retired `Translations:` line / `translation` category still surface in ways that
  would confuse?

**Operations Engineer:**
- Q1: Is the surviving-tooling inventory *complete and exact* across the four
  places it is listed, or does it under/over-count tools (drift risk for onboarding
  and for the audit engine)?
- Q2: Are the tool *contract anchors* in `tools/README.md` resolvable to live
  documents, or are some anchored to retired/archived artifacts?

### Output Limits
- Maximum findings per role: **7**
- Maximum recommendations per role: **5**
- Maximum open questions per role: **3**
- Total output per role: **~150 lines** — brevity encouraged.

### Expected Discussion Rounds
Complex review task: **up to 2 rounds** + targeted resolution if a role blocks.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

- **analyzer_enabled:** `false` — meta/process review (documentation consistency),
  not a concrete protocol change. Per `draft/index.md` §Meta-task Exemption.
- **enable_clarification_pass:** `false` — meta task, skipped unconditionally.
- **Roster:** Core only — Architect, Reliability & Security Specialist,
  Human-Centric Designer, Operations Engineer.

### Task Complexity Assessment
- [ ] D1: Files ≤ 3 → NO (contour ≈ 7 files)
- [ ] D2: Lines ≤ 50 → NO
- [ ] D3: Directories ≤ 2 → NO
- [ ] D4: Roles ≤ 3 → NO

Classification: **Complex** (breadth of the audit, not size of a change).

### Subject List
- `SUBJ-001`: `documenter-service/index.md` ↔ `impl-guide.md` ↔ `documentation-rules` consistency (principles, loop, audit contract, approve grammar)
- `SUBJ-002`: Dangling references to retired Spec+Guide/translation machinery (check_drift, translation_status, defaults/translation.lock, documenter/artifacts/translation, techdoc-translator, docs/en / docs/ru layout)
- `SUBJ-003`: Surviving-tooling inventory completeness/exactness across index.md, impl-guide.md, tools/README.md, AGENTS.md §1.7
- `SUBJ-004`: Tool-contract anchors in tools/README.md resolvable to live documents (archive-anchored contracts)
- `SUBJ-005`: Operator guide (`docs/guide/operator-workflow`) spec_refs freshness + faithfulness to v2 concept
- `SUBJ-006`: Archive dual-layer convention (`Status: archive` + path prefix) consistency and its stated non-binding
- `SUBJ-007`: SKILL.md alignment with v2 concept + impl-guide (sole-writer, approval loop, retirement residue)

### Additional Context / Constraints
- Conducted *by the draft engine* (dev-dogfood, Mode B). `draft/` is the object of
  review for protocol; the Documenter contour above is the subject of review here.
- Findings are advisory until operator acts; per **Commit audit as primary error
  control**, fixes land as normal changesets via the Documentation Worker, not in
  this session.
- Distinguish *legitimate historical references* (marked history/archive) from
  *dangling live references* (presented as active) — only the latter are defects.
