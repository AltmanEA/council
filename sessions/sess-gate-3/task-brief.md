# Session Task Brief — Gate Window G, Session #3 (sess-gate-3)

---

## Provenance (mandatory, copied to consensus-doc header)

- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood
- **engine:** draft@9662fb7d
- **pin:** draft-freeze-1
- **arbiter:** v0.6.1@3d29792
- **backlog_id:** omit
- **brief_version:** 2 (CA-3 amendment 2026-11-29; v1 archived `service-agents/brief-archive/v1.md`)

### CA-3 Operator Answers (authoritative)

- **Q1 (Architect):** Аудит ведётся **на уровне draft** — исполнимость оценивается по тексту движка `draft-freeze-1`; расхождения со `docs/spec/` регистрируются как находки, но не разрешаются ссылкой на приоритет spec.
- **Q2 (Architect):** Prose-only provenance (hash по summary+justification) **достаточен** для gate-приёмки; canonical-JSON промежуточный слой — не обязательное условие вердикта (кандидат в post-window план при необходимости).
- **Q3 (Reliability):** Footer-лог `N marks received, M retained` **признаётся достаточным** observability-механизмом promotion gate; неразличимость exit 0 (appended vs no-items) — не gate-блокирующая находка.
- **Q4 (Reliability, Operations):** Текущее состояние dedup threshold (hardcoded 0.7, gate #1 находка #8) **принимается** gate-окном; параметризация — в post-window fix plan.
- **Q5 (Operations, Human-Centric):** Канон механической проверки rule 2 — **сам текст `arbiter-gate-rules.md` правило 2**, читаемый арбитром; отдельный tool-чеклист до вердикта окна не требуется.

### Session Goal

Audit the session-artifact lifecycle of the v2 draft engine — the consolidation contract (Steps 0–5, checkpoints, 300-line cap), the two-zone Consensus Document structure with its Out-of-Scope promotion path, and the `extract_project_findings.py` / `backlog-schema` tooling contract — for executability in fallback mode and gate-window compliance (arbiter-gate-rules rule 2 requires every window session to carry `task-brief.md` + `consensus-doc.md` with two pins), using the frozen v2 engine (`draft-freeze-1`).

### Focus Areas

1. **Consolidation contract executability** — Are Steps 0–5 (Inventory, Normalize, Dedup, Consensus, 4a/4b/4c) executable by a fallback orchestrator without ambiguity? Are checkpoint lines mechanically checkable? Does the real evidence from gate #1/#2 sessions (two completed consolidations at this pin) confirm the contract matches practice?
2. **300-line cap scope** — Is the main-body cap vs appendix exemption criterion ("must-stay / can-move") decidable in practice, given a real Post-Council section growing across supplement rounds?
3. **Two-zone Consensus Document + promotion gate** — Is the Task/Project-Wide two-zone layout with the ≤3/session severity-first promotion cap coherent between `draft/session-consolidation-prompt.md`, `service-contract` §Consensus Document Structure, and actual practice in gate #1/#2 (0 marks retained each)?
4. **Out-of-Scope tooling contract** — Does `tools/extract_project_findings.py` (parse → validate → dedup → patch) correctly consume the prose marking convention, and do its exit codes (0 clean patch / 1 awaiting operator) match the documented workflow? Is the dedup threshold behavior (hardcoded 0.7, raised in gate #1 finding #8) acceptable for gate acceptance?
5. **Gate-compliance of artifacts** — Do the two completed gate-window sessions' artifacts (`sessions/sess-gate-1/`, `sessions/sess-gate-2/`) satisfy arbiter-gate-rules rule 2 (both artifacts, two pins, canonical MODE line) — i.e., would they count in the window tally?

### Questionnaire per Role

**Architect:**
- Q1: Does the consolidation contract's decomposition (4a/4b/4c) keep a single source of truth for the Consensus Document structure across `draft/session-consolidation-prompt.md`, `draft/index.md`, and `service-contract`?
- Q2: Is the prose-marking → `scope: project` provenance run (gate #1 finding: prose-only, hash over regex-extracted metadata) structurally sound for an audit trail, or does it need a canonical-JSON intermediate?

**Reliability & Security Specialist:**
- Q1: Which artifact-lifecycle failure (torn checkpoint line, partial Step 4c write, lost review file before consolidation) could produce a consensus-doc that *looks* valid but is silently incomplete?
- Q2: Is the `backlog-schema` advisory rule group sufficient to keep promoted entries auditable, given the gate #1/#2 evidence of 0-retention?

**Human-Centric Designer:**
- Q1: Reading only the engine consolidation prompt, can a first-time orchestrator decide what belongs in main body vs appendix without trial-and-error?
- Q2: Do the checkpoint lines give a crashed-and-resumed orchestrator enough state to continue at the right step?

**Operations Engineer (if activated):**
- Q1: What is the total manual artifact overhead per gate session (brief, analyzer ×2, CA-3 trace, reviews, rounds, consensus)? Is it sustainable for 3–5 sessions in one window?
- Q2: Would the two completed sessions' artifacts pass a mechanical rule-2 check today? What would the arbiter flag?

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
  - Classification: Complex (C1 = cross-artifact audit spanning draft engine, spec, tools, and live session evidence; C2 = advisory/reversible; C3 = divergent perspectives on cap decidability and prose-provenance soundness expected).

- **enable_clarification_pass:** `true`
  - Mandatory for Complex classification.

- **ca3_skipped:** `false`
  - The clarification pass is intended and will run.

### Task Complexity Assessment

**Classification:** Complex

Rationale: cross-artifact audit of the consolidation contract, two-zone structure, tooling contract, and live gate evidence; branching perspectives expected; advisory-only (collection mode, no irreversible decisions).

### Analyzer Artifacts

To be produced by the Pre-Phase 0 analyzer:

- **review-analyzer.json** — `core_locked`, `self_assessed_complexity`, `extended_roles[]`, `timestamp`, `session_id`
- **review-analyzer.md** — justification per recommended Extended role (max 7 lines/role)

### Extended Role List (from analyzer or manual)

_To be filled after Pre-Phase 0 analyzer output._

---

## Subject List

- **SUBJ-001** `draft/session-consolidation-prompt.md` — Steps 0–5, checkpoint markers, 300-line cap scope, output structure
- **SUBJ-002** `docs/spec/service-contract/index.md` §Consensus Document Structure — two-zone layout, footer backlog-mention line, Action Item `scope`/provenance fields
- **SUBJ-003** `tools/extract_project_findings.py` + `tools/check_all.py` `backlog-schema` group — parse/validate/dedup/patch contract, exit codes, dedup threshold
- **SUBJ-004** Live gate-window evidence: `sessions/sess-gate-1/`, `sessions/sess-gate-2/` — rule-2 compliance, consolidation checkpoints in produced consensus docs, promotion-gate practice (0 marks retained)
- **SUBJ-005** `arbiter-gate-rules.md` rules 2–4 — artifact/pin/MODE acceptance requirements this window must satisfy

## Additional Context / Constraints

- **No edits to `draft/` or `docs/` during this session.** Gate window G operates on a frozen engine; any defect found is recorded as a finding for a future fix session.
- **No doc/tools/backlog-manual edits** — collection mode only. `extract_project_findings.py` may be *run* (read-only on session artifacts) but not modified.
- **Pin immutability:** The engine pin `draft@9662fb7` / `draft-freeze-1` must not change between Phase 1 and consensus-doc. If `draft/` is edited, the session becomes `invalid` (arbiter-gate-rules rule 4).
- **Prior gate context:** gate #1 audited CA-3/Clarification/Out-of-Scope vs protocol-core; gate #2 audited role selection. This session audits the artifact lifecycle; re-reference gate #1 findings #7/#8 (two-pin header snippet, dedup threshold) rather than re-discovering them.
- **Expected verdict:** regular Consensus Verdict (no `purpose: rehearsal` marker); findings feed the post-series fix plan.
