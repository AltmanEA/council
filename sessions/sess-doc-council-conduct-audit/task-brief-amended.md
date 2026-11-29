# Session Task Brief — Council-Conduct Documentation Audit (no service modules)

> Test run — collection mode, no fixes (operator decision 2026-11-27, multi-run series
> on one engine draft@808d5bb). Findings are collected only; fix plan deferred until
> after the series.

## Provenance (copied to consensus-doc header)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-dogfood
- **engine:** draft@808d5bb (`.engine/draft-rehearsal-1`, tag `draft-rehearsal-1`)
- **arbiter:** n/a (content council, not a gate window)

### Session Goal
Audit the *council-conduct* documentation set — the fallback engine (draft@808d5bb:
`index.md`, `session-task-brief-template.md`, `session-consolidation-prompt.md`,
`session-complexity-threshold.md`, `koda-execution-mode.md`) together with the specs
that define how a council is run (`docs/spec/protocol-core/index.md`,
`docs/spec/scenario/index.md`, `docs/spec/service-contract/index.md`,
`docs/spec/execution-runtime/index.md`) — for internal consistency, cross-reference
resolvability, phase/artifact contract agreement, and role-semantics drift between
engine prose and specs. **Explicitly out of scope: service-module documentation**
(Documenter contour: `docs/spec/documenter-service/`, `documentation-rules`, SKILL.md,
tools/README — audited in the previous run `sess-doc-documenter-consistency-v2`).

### Task Complexity Assessment
- [ ] D1: Files ≤ 3 → **NO** (≈9–10 files in audit set)
- [ ] D2: Lines ≤ 50 → **NO** (engine ≈936 lines + specs ≈830 lines)
- [ ] D3: Directories ≤ 2 → **NO** (`.engine/draft-rehearsal-1/`, `docs/spec/protocol-core/`,
      `docs/spec/scenario/`, `docs/spec/service-contract/`, `docs/spec/execution-runtime/`)
- [ ] D4: Roles ≤ 3 → **NO** (Core 3 + expected extended)

Classification: **Complex** → analyzer mandatory; NOT a procedure-analysis meta task
(audit targets documents as artifacts, not the analysis framework itself) →
**CA-3 Clarification Pass is MANDATORY** (`draft/index.md` §Clarification Pass
skip guards do not apply).

### Pre-Phase 0 fields
- **analyzer_enabled:** `true` (complex task; extended-role recommendation required)
- **enable_clarification_pass:** `true`

### Focus Areas
- [ ] Cross-reference resolvability inside the engine: `../docs/…` paths in
      `.engine/draft-rehearsal-1/*.md` vs actual `docs/spec/` layout after the
      Spec+Guide migration (path-sync misses of the 808d5bb kind).
- [ ] Engine ↔ `protocol-core` agreement: phase semantics, role tiers, status
      vocabulary, escalation rules, critical-finding justification rule.
- [ ] Phase 5 extensions (Promotion Gate, Clarification Round) — engine fallback
      prose vs `protocol-core`/`service-contract` contracts: field names, caps,
      verbs, artifact names (`ca3-clarify.jsonl` vs `ca-run.jsonl`, etc.).
- [ ] Template coherence: task-brief template vs analyzer contract vs
      complexity-threshold checklist (field names, defaults, skip guards).
- [ ] Consolidation prompt vs actual engine flow: «exactly three roles» constraint
      vs Core+Extended roster model; 300-line cap; zone requirements.
- [ ] `koda-execution-mode.md` vs `index.md`: artifact layout, retry/failure rules.
- [ ] Session workspace convention: exemption list completeness, retained/dedup
      file inventory vs what fallback sessions actually produce.
- [ ] Dangling references to retired service modules *inside* council-conduct docs
      (report as residue; do not audit the service docs themselves).

### Subject List
- `SUBJ-001`: cross-reference resolvability in engine files (`../docs/…`, `draft/…` refs) after Spec+Guide migration
- `SUBJ-002`: engine ↔ `protocol-core` phase/role/status semantics agreement
- `SUBJ-003`: Phase 5 Promotion Gate — engine fallback prose ↔ `protocol-core`/`service-contract` contracts
- `SUBJ-004`: Phase 5 Clarification Round ↔ `protocol-core`/`service-contract` contracts (incl. CA-3 artifact naming)
- `SUBJ-005`: task-brief template ↔ analyzer contract ↔ complexity-threshold coherence
- `SUBJ-006`: consolidation prompt ↔ engine roster model («three roles» vs Core+Extended)
- `SUBJ-007`: `koda-execution-mode.md` ↔ `index.md` artifact/retry agreement
- `SUBJ-008`: session workspace convention ↔ actual fallback-session artifact practice

### Additional Context / Constraints
- Conducted by the draft engine (dev-dogfood, Mode B). **Collection-only mode:**
  no documentation/tools edits in this session; findings land in consensus-doc +
  backlog via `tools/extract_project_findings.py` only.
- Distinguish legitimate historical references (marked history/archive) from dangling
  live references — only the latter are defects.
- Service-module documentation (Documenter contour) is OUT of scope — audited in
  `sess-doc-documenter-consistency-v2`; overlap there is recorded as delta, not
  re-audited.
- Roles must form independent positions; reviews of previous runs are NOT shared
  until Phase 3 (no cross-contamination).

### Brief Amendments (CA-3, operator answers 2026-11-27 — authoritative)
- **Q1 (three-roles conflict): C — leave to the council.** The «exactly three roles»
  vs Core+Extended conflict is NOT pre-decided: roles assess it on merits; the
  authority question (consolidation prompt vs engine index/protocol-core) is itself
  an audit subject, not an operator premise.
- **Q2 (conformance strictness): B — materiality gate.** A prose-vs-schema divergence
  counts as a defect only when it changes behavior/parsing (field names consumed,
  enum values routed, artifact names read by tools). Restatement-level drift is an
  advisory finding, not a defect.
- **Q3 (template authority field): C — leave to the council.** Whether the brief
  template or `protocol-core` §Service Agents is authoritative for
  `analyzer_enabled`/`enable_clarification_pass` (auto-computed from D1–D4 vs manual)
  is an open audit question; roles debate it, no operator premise.
- **Q4 (scenario spec in read-set): B — link-resolvability only.**
  `docs/spec/scenario/index.md` is in the audit set only as a cross-reference target
  (engine links into it); roles do not audit its internal consistency.
- **Q5 (critical-defect escalation in collection mode): A — strict collect.**
  No live escalation during the run; critical findings go to consensus-doc + backlog
  like all others; operator reaction happens after the series.
- `brief_version: 2` · `pre_phase_0: {state: complete, analyzer: accepted-3-extended,
  clari_pass: complete, answers_merged: 5, dismissed: 0}` → Phase 1.

## Supplement v3 (Post-Council Clarification Round, operator answers 2026-11-27 — authoritative)
- **Q1 (D2 criterion): operator overrides the criterion itself.** Complexity
  classification must not be derived from line count; `session-complexity-threshold.md`
  D1–D4 numeric thresholds are to be redesigned (fix-plan directive). Session's own
  Complex classification stands (audit content justified it independently).
- **Q2 (path policy): A.** Rewrite `../docs/<id>/…` → `docs/spec/…`; fixate base-URI
  convention for `draft/…` refs; coordinate with backlog F1 pre-flight validation.
- **Q3 (Ops Engineer base role): A.** Presentation slip; Base Roles table → Core
  tier only.
- Gate: F1, F2 APPROVED → backlog (BLG-…, see consensus footer).
- `brief_version: 3`
