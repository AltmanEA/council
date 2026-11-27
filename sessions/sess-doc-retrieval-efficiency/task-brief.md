# Session Task Brief — Documentation Structure Optimization for Agent Retrieval

> Test run — collection mode, no fixes (operator decision 2026-11-27, multi-run series
> on one engine draft@808d5bb). Findings are collected only; fix plan deferred until
> after the series.

## Provenance (copied to consensus-doc header)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-dogfood
- **engine:** draft@808d5bb (`.engine/draft-rehearsal-1`, tag `draft-rehearsal-1`)
- **arbiter:** n/a (content council, not a gate window)

### Session Goal
Audit the current documentation structure (manifest + spec/guide trees + router
documents + Selector retrieval contour) against one goal: an agent executing a
concrete task should obtain the necessary-and-sufficient information for that task
in the **minimum number of document reads**. Identify structural inefficiencies
(routing hops, granularity mismatches, index metadata that forces file opens,
duplication across trees) and produce prioritized, evidence-based improvement
options. **Collection-only: no fixes in this session.**

### Task Complexity Assessment
- [ ] D1: Files ≤ 3 → **NO** (read-set ≈10–12 files: manifest, AGENTS.md, router
      specs, selector spec, documentation-rules, glossary, sample specs/guides)
- [ ] D2: Lines ≤ 50 → **NO** (read-set ≈2 600+ lines)
- [ ] D3: Directories ≤ 2 → **NO** (`docs/`, `docs/spec/…`, `docs/guide/…`, root)
- [ ] D4: Roles ≤ 3 → **NO** (Core 3 + expected extended)

Classification: **Complex** → analyzer mandatory; NOT a procedure-analysis meta task
(audit targets documentation artifacts and the retrieval contour as objects, not the
council analysis framework itself) → **CA-3 Clarification Pass is MANDATORY**
(`draft/index.md` §Clarification Pass skip guards do not apply).

### Pre-Phase 0 fields
- **analyzer_enabled:** `true` (complex task; extended-role recommendation required)
- **enable_clarification_pass:** `true`

### Focus Areas
- [ ] Discovery path cost: from a task (or AGENTS.md entry) to the minimal correct
      read-set — how many hops/reads does an agent need today? Router (AGENTS.md)
      and manifest (`docs-manifest.yaml`) metadata sufficiency: can a document be
      selected *without opening it* (title/version/status/abstraction/type only —
      no summary, no keywords, no section map)?
- [ ] Document granularity: monolithic `index.md` specs (protocol-core 291 lines,
      service-contract 262, glossary 254) vs task-scoped fragments — does the
      one-file-per-document convention force agents to read whole specs for one
      section? What read-cost does §numbering / anchors / frontmatter actually save?
- [ ] Selector contour as the retrieval mechanism (`docs/spec/selector/index.md`,
      `.opencode/agents/selector.md`, `skill("selector")`): does Layer 1/Layer 2
      contract actually deliver "necessary and only necessary" facts+references?
      Where does it still force full-file reads or miss (archive, guides, code)?
- [ ] Dual-tree (spec EN / guide RU) routing cost: does an English-task agent know
      to skip guides; is `spec_refs` usable as a cheap dependency map; is anything
      duplicated such that both trees must be read?
- [ ] Glossary and cross-reference graph: mandatory-prefix reading (glossary "read
      before using terms") vs lazy retrieval; hop count through "See also" /
      dangling refs; whether §-references resolve without opening targets.
- [ ] Task-type → read-set mapping: absence/presence of per-task "read maps"
      (e.g. writing a spec vs running a council vs tooling change); whether the
      documentation-rules / documenter-service specs encode retrieval obligations
      that could be machine-checked (e.g. via check_all.py) instead of read.
- [ ] Cross-cutting: any structure change must remain compatible with the
      Spec+Guide model, sole-manifest-writer invariant, and Documenter write rule.

### Subject List
- `SUBJ-001`: discovery/routing cost — AGENTS.md router + manifest metadata sufficiency for file-open-free selection
- `SUBJ-002`: document granularity — monolithic specs vs task-scoped retrieval units (read cost of current §/anchor conventions)
- `SUBJ-003`: manifest schema as retrieval index — missing selection metadata (summary/keywords/sections/consumers) and who pays for it
- `SUBJ-004`: Selector contour — Layer 1/Layer 2 contract coverage, gaps forcing full reads or missing sources (guides, archive, code, non-docs)
- `SUBJ-005`: dual-tree routing — spec/guide skip rules, `spec_refs` as dependency map, duplication read twice
- `SUBJ-006`: glossary & cross-reference graph — eager vs lazy reading, hop count, ref resolvability without opening
- `SUBJ-007`: task-type → read-set mapping — per-task read maps, machine-checkable retrieval obligations vs prose obligations
- `SUBJ-008`: constraint compatibility — candidate improvements vs Spec+Guide model, sole-writer invariants, Maximum simplicity principle

### Additional Context / Constraints
- Conducted by the draft engine (dev-dogfood, Mode B). **Collection-only mode:**
  no documentation/tools edits in this session; findings land in consensus-doc +
  backlog via `tools/extract_project_findings.py` only.
- Measurement is empirical where possible: count actual reads an agent needs for
  2–3 representative task types using current structure (roles may trace concrete
  retrieval paths as evidence).
- Improvement proposals must respect existing invariants: sole manifest writer
  (`gen_manifest.py`), sole documentation writer (Documentation Worker skill),
  Spec+Guide separation, **Maximum simplicity** (no new services/queues/gates).
- Roles must form independent positions; reviews of previous runs of this series
  are NOT shared until Phase 3 (no cross-contamination).

### Brief Amendments (CA-3, operator answers 2026-11-27 — authoritative)
- **Q1 (read-cost metric): A — count ALL file opens**, including mandatory
  prerequisite hops (AGENTS.md router, manifest lookup, glossary required-before-use).
  Path-length itself is a cost to be minimized. Trace tasks (orchestrator proposal,
  accepted by omission of alternative): 1) write/modify a spec section;
  2) conduct a fallback council session; 3) change a tool under `tools/`.
- **Q2 (proposal depth): A — pure collection.** Roles record defects/gaps only;
  no candidate solution designs (no manifest field shapes, no fragmentation schemes)
  beyond naming the direction of a fix in one line. SUBJ-003 stays open: a role MAY
  reject the index-enrichment direction outright (overhead without proven precision
  gain) — the subject wording pre-bakes nothing binding.
- **Q3 (reliability scope): B — silent routing failures in scope.** Manifest
  drift-from-reality and an agent acting on a wrong document unaware count as a
  critical finding class; untrusted-agent threat model (tampering vectors) is OUT
  of scope (C rejected).
- **Q4 (dependency-graph granularity): A — file-level nodes/edges.** Section-level
  and conceptual layers are out of scope for measurements. Guides modeled as pure
  downstream consumers via `spec_refs` (no reverse coupling edge); guide drift is
  assessed under SUBJ-005 as read-both-trees pressure, not as a graph edge.
- **Q5 (manual path vs Selector contour): A — assess each contour independently**
  (procedural routing vs programmatic retrieval have different architectures);
  trace priority: both agent programmatic lookups and operator human paths.
- `brief_version: 2` · `pre_phase_0: {state: complete, analyzer: accepted-extended-3
  (operator cut 4→1: Accessibility & Usability Designer removed), clari_pass: complete,
  answers_merged: 5, dismissed: 0}` → Phase 1.

