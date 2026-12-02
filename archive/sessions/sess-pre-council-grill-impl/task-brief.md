# Session Task Brief — Pre-Council Grill (Hybrid A+): Implementation Design

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-26
session-id: sess-pre-council-grill-impl
analyzer_enabled: false  # meta-task: protocol/process design; Core roster + Operations Engineer

## Session Goal

Design the remaining implementation details of the **Pre-Council Grill (Hybrid A+)** per
the decided consensus `sess-pre-council-grill-v2` (see
`sessions/sess-pre-council-grill-v2/consensus-doc.md`). The variant is DECIDED and the
CA-3 contract row already landed in `protocol-core` v0.9.0 (commit 7411e6c); this session
decides HOW the four open WIP sub-items are specified:

1. CA-3 Task Clarifier prompt-contract shape (prompt sections, trace schema) in
   `protocol-core` §Service Agents.
2. v2 Moderator orchestration flow `CA-2 → Role Signal → CA-3 → Human` in the
   execution-runtime state machine / artifact assembly.
3. Brief versioning mechanism for the manifest (`brief_v1 → brief_v2`): artifact layout
   and manifest recording.
4. Hybrid Grill procedure for fallback mode (`draft/index.md` — the dev-workspace
   fallback carrier per AGENTS.md §1.8; `fallback/` is intentionally absent here).

## Mandatory Premises (not up for debate)

- Hybrid A+ flow of `sess-pre-council-grill-v2`: single-pass role concerns (≤2 each,
  no cross-role deliberation), CA-3 synthesis ≤5 questions tagged `origin_role`,
  operator answers merged as new brief version before Phase 1; answers trusted at the
  same level as the original brief.
- CA-3 is a protocol-provided pre-phase agent toggled (never spawned) by scenario
  `enable_clarification_pass: true`; scenarios never spawn service agents
  (`scenario` §Overview).
- Session economy: Simple/meta tasks skip CA-1/CA-2/CA-3.
- Moderator is deterministic: no LLM in control flow; CA-3 itself is LLM-backed
  (`[draft]` prompt-contract per §Capability Lifecycle), watermarked
  `generated_by: advisory-clarifier`.
- Symmetry precedent: the Clarification Round (post-council, `protocol-core`
  §Phase 5 Extension) already uses `brief_version++` and `task-brief-amended.md` in
  fallback layout; pre-council brief versioning must not create a competing truth
  lineage.
- Fallback is frozen in the OPERATIONAL workspace; here the object is `draft/`
  (v2 draft), which is editable between sessions.

## Design Questions

- [SUBJ-001]: **CA-3 prompt-contract & trace schema.** What does the `ca-task-clarifier`
  contract need in `protocol-core` §Service Agents beyond the existing row: input set
  (brief + role concerns), output schema of `ca3-clarify.jsonl` (question records:
  `question_id`, `text`, `priority`, `origin_role`), trace records in `ca-run.jsonl`,
  failure/fallback behavior (CA-3 failure → proceed with role concerns verbatim? skip
  pass?), and how the role-signal single-pass solicitation itself is specified (who
  prompts roles, with what output cap, where stored).
- [SUBJ-002]: **Orchestration flow (Moderator mode).** Where does
  `CA-2 → Role Signal → CA-3 → Human answers → Phase 1` live in
  `execution-runtime` §Phase State Machine and §Artifact Assembly Order: a pre-phase
  boundary row (`0 → 1`) with guards; escalation vs. `awaiting-operator` while waiting
  for answers; interaction with the CA-2 locked-core pre-check and `precheck` overrides;
  manifest `brief_version` write points; crash/resume semantics for an interrupted
  clarification pass.
- [SUBJ-003]: **Brief versioning mechanism.** Artifact layout for brief versions
  (`task-brief-v<N>.md` vs. overwrite + archived v1; naming symmetry/asymmetry with
  post-council `task-brief-amended.md`), manifest recording (`brief_version`,
  `artifacts` paths, hash chain), write order and atomicity, and the Phase 1 rule that
  roles MUST see the current version and MAY flag contradictions against prior versions.
- [SUBJ-004]: **Fallback Grill procedure (`draft/index.md`).** Fallback-mode procedure
  for the orchestrating agent: when the pass runs (after scenario preview approval),
  how role signals are collected (one single-pass subagent invocation per role? file
  layout e.g. `ca3-signals-<role>.md`), who synthesizes (orchestrator acting as CA-3
  under `[draft]` contract), presentation format (≤5 numbered questions with
  `[origin_role]` tags), answers file and brief amendment file, and trace/provenance
  lines. What must it NOT become (no role-to-role discussion, no second round).
- [SUBJ-005]: **Propagation hygiene.** Which stale cross-references must be updated in
  the same changeset: `execution-runtime` (no CA-3 in state machine text),
  `planned-architecture/layer-1.md` §Auxiliary Agents note lists only CA-1/CA-2;
  session-task-brief template fields (`enable_clarification_pass` declaration site).

## Questionnaire per Role

**Architect:**
- SUBJ-001/002: cleanest contract shape; does the clarification pass need its own state
  or is it a guarded pre-1 transition; single truth lineage for brief versions shared
  with the Clarification Round.
- SUBJ-003: versioned artifact layout that keeps `task-brief.md` meaning unambiguous.

**Reliability & Security Specialist:**
- SUBJ-001/002: failure modes — CA-3 synthesis failure, operator non-response, answers
  contradicting brief; loop-stall bounds (is one pass always exactly one pass?);
  provenance/audit sufficiency of `ca3-clarify.jsonl` + `ca-run.jsonl`.
- SUBJ-003: hash-chain integrity across brief versions; which version the consensus doc
  is bound to.

**Human-Centric Designer:**
- SUBJ-004: operator-facing presentation of the ≤5 questions (batched once, numbered,
  origin-tagged); effort budget for answering; what the operator sees after answering.
- SUBJ-001: role-signal solicitation must not feel like a second review round.

**Operations Engineer:**
- SUBJ-002/004: token/latency cost of the extra single-pass role invocations; fallback
  file count growth; skip rules for simple sessions; worst-case audit trail size.

## Output Limits

Same as standard: 5–7 findings, 3–5 recommendations, 2–3 open questions, ~150 lines.

## References

- `sessions/sess-pre-council-grill-v2/consensus-doc.md` — decided Hybrid A+ flow + constraints
- `.engine/ab9ae1f/index.md` — operational fallback procedure (this session's engine)
- `docs/en/protocol-core/index.md` §Service Agents, §Pre-Phase 0
- `docs/en/execution-runtime/index.md` §Phase State Machine, §Artifact Assembly Order
- `docs/en/service-contract/index.md` §SessionManifest (`brief_version`, `artifacts`)
- `docs/en/scenario/index.md` §Schema (`enable_clarification_pass`, caps)
- `draft/index.md` — fallback carrier for v2 (Pre-Phase 0 analyzer section, Phase 5 Extension precedent)
- `sessions/sess-post-council-questionnaire-v2/` — layout precedent
