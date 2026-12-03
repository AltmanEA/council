# Session Task Brief — Gate Window G, Session #1 (sess-gate-1)

---

## Provenance (mandatory, copied to consensus-doc header)

- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood
- **engine:** draft@9662fb7d
- **pin:** draft-freeze-1
- **arbiter:** v0.6.1@3d29792
- **backlog_id:** omit

### Session Goal

Audit the internal consistency, cross-references, and semantic alignment of v2 protocol extensions (Pre-Council Grill CA-3, Clarification Round, Out-of-Scope Findings channel) against the protocol-core base and the session-consolidation procedure, using the frozen v2 engine (`draft-freeze-1`).

### Focus Areas

1. **CA-3 consistency** — Does the Pre-Council Grill specification in `protocol-core` align with its fallback implementation in `draft/index.md`? Are `ca3-clarify.jsonl` schema, `brief_snapshot_hash`, and the ACCEPT/ABORT gate unambiguous?
2. **Clarification Round bridging** — Does the Post-Council Clarification Round (`protocol-core` §Phase 5 Extension) correctly bridge to `service-contract` structures (`material_questions`, `supplement_rounds_used/max`, `post_consensus_questions`)? Are the ≤2 supplement cap and contradiction rule enforceable?
3. **Out-of-Scope channel coherence** — Does the project-wide findings promotion gate (`protocol-core` Phase 5) correctly interface with `service-contract` Action Item schema (`scope: task|project`, provenance fields) and the `extract_project_findings.py` tool contract?
4. **Engine self-consistency** — Does the frozen engine (`draft@9662fb7`) materialize cleanly, execute the full protocol without contradictions, and produce valid artifacts?
5. **Fallback-mode viability** — Is `draft/index.md` (fallback mode) executable as a standalone regulation by a human operator with no code-Moderator present?

### Questionnaire per Role

**Architect:**
- Q1: Do the three v2 extensions (CA-3, Clarification Round, Out-of-Scope) introduce any structural conflict with the protocol-core phase sequence (0–5)?
- Q2: Are the fallback-mode prose contracts in `draft/index.md` sufficient to execute the extensions without referring back to specs?

**Reliability & Security Specialist:**
- Q1: Is the crash-resume path for CA-3 (`ca3-clarify.jsonl` corruption, `index.md` §Crash-Resume) robust enough for a fallback-mode operator?
- Q2: Does the project-wide findings cap (≤3/session, severity-first) protect against scope-creep escalation?

**Human-Centric Designer:**
- Q1: Does the Clarification Round questionnaire format place undue cognitive load on the operator (≤3 questions, strict format)?
- Q2: Is the Out-of-Scope "two-zone" layout in the consensus-doc (`service-contract` §Cons Document Structure) discoverable by a first-time orchestrator?

### Output Limits

- Maximum findings per role: **7**
- Maximum recommendations per role: **5**
- Maximum open questions per role: **3**
- Total output: **~200 lines** — brevity encouraged.

### Expected Discussion Rounds

- **up to 2 rounds** + targeted resolution if needed (Complex classification).

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `true`
  - Classification: Complex (C1 = cross-spec protocol audit; C2 = advisory/reversible; C3 = multiple divergent perspectives expected).

- **enable_clarification_pass:** `true`
  - Mandatory for Complex classification.

- **ca3_skipped:** `false`
  - The clarification pass is intended and will run.

### Task Complexity Assessment

**Classification:** Complex

Rationale: cross-spec protocol audit spanning 4+ specifications/protocol-artifacts; branching perspectives on extension co-design; advisory-only (no irreversible decisions).

### Analyzer Artifacts

To be produced by the Pre-Phase 0 analyzer:

- **review-analyzer.json** — `core_locked`, `self_assessed_complexity`, `extended_roles[]`, `timestamp`, `session_id`
- **review-analyzer.md** — justification per recommended Extended role (max 7 lines/role)

### Extended Role List (from analyzer or manual)

_To be filled after Pre-Phase 0 analyzer output._

---

## Subject List

- **SUBJ-001** `docs/spec/protocol-core/index.md` — Pre-Council Grill, Clarification Round, Phase 5 Extension
- **SUBJ-002** `docs/spec/service-contract/index.md` — Action Item schema, SessionManifest fields, ConsensusVerdict structures
- **SUBJ-003** `draft/index.md` — Fallback-mode execution, CA-3 fallback, consolidation steps, Stance heuristic
- **SUBJ-004** `draft/session-consolidation-prompt.md` — Consolidation sub-steps, checkpoint markers, output structure
- **SUBJ-005** `docs/spec/execution-runtime/index.md` — Crash-resume rules, artifact assembly order

## Additional Context / Constraints

- **No edits to `draft/` or `docs/` during this session.** Gate window G operates on a frozen engine; any defect found is recorded as a finding for a future fix session.
- **No doc/tools/backlog-manual edits** — collection mode only.
- **Pin immutability:** The engine pin `draft@9662fb7` / `draft-freeze-1` must not change between Phase 1 and consensus-doc.
- **Expected verdict:** The consensus-doc should contain a `Consensus Verdict` section with stance and severity per finding; no `purpose: rehearsal` marker (this is a real gate session).

---

## CA-3 Operator Clarifications (brief v2 — authoritative amendments)

Pre-Phase 0 role decision: operator **ACCEPTED** the analyzer's Extended role recommendation (Operations Engineer). Roster: Architect, Reliability & Security Specialist, Human-Centric Designer (locked Core) + Operations Engineer (Extended).

`pre_phase_0: {state: complete, brief_version: 2}`

| Q | Question (abridged) | Operator answer (authoritative) |
|---|---------------------|---------------------------------|
| Q1 | Engine copy vs draft source — authority for findings | **The engine is authoritative** — what is actually executed (`.engine/draft-freeze-1/*`). Findings anchor to the engine copy. |
| Q2 | Double brief-amendment mechanism (CA-3 overwrite vs `task-brief-amended.md`) severity | **Acceptable backlog finding** — not a gate blocker. |
| Q3 | Cap ≤3 severity-first tie-break determinism | **Operator discretion is sufficient** — spec need not fully determine tie-break order. |
| Q4 | Missing-field findings in consolidation skeleton (e.g. pin section) | **Orchestrator operational convention (CONTEXT)** — not a protocol FIX. |
| Q5 | Combined operator question budget (CA-3 ≤5 + Post-Council ≤3) | **Limits are independent per specification** — no combined session cap. |

Merge confirmation: `Brief v2: 5 answers merged, 0 dismissed → Phase 1`.
