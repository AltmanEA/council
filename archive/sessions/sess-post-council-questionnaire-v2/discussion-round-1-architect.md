# Architect — Discussion Round 1

## Position Update
Refined based on cross-review synthesis: the core tension is schema minimalism vs. signal fidelity, and round bounds must cost-account before asserting adequacy. Adopting Ops' cost data shifts my position toward tighter bounds.

## Responses
- To R&S: Hash-chained verdict linkage and `scope_diverged → full-core re-review` are correct safeguards — agree both. But loop safety needs cost grounding: 3 full supplement rounds at 24–72K tokens each may exceed half a council run. The `resolved_with_supplement` doc status is useful; the additional `phase_state` is not.
- To Ops: One-pass cost ceiling is compelling. However, a single pass that finds a contradiction and stops is worse than two passes that resolve it — one unresolvable contradiction invalidates the whole v2. Need room for one targeted retry. Also: dropping C-7 entirely removes necessary audit signal; flag-only is insufficient without consequence mapping.
- To HCD: Materiality filter is essential — prevents questionnaire bloat and preserves trust. Delta-delta view is the right UX primitive. Batching ≤3 questions is consistent with our design. Agree on brief_version++; dismissal semantics are correct.

## Fork Resolutions
1. **FSM:** No new `phase_state` values. Keep `phase_state = resolved` after Phase 5; add three manifest-level fields: `learning_rounds_max: int`, `learning_rounds_used: int`, `learning_complete: bool`. These capture lifecycle honestly without touching frozen enumeration. The R&S doc-status idea (`resolved_with_supplement`) applies to the *ConsensusVerdict* object (not phase_state), set on exhaustion — this is correct: it distinguishes an exhausted-supplement consensus from a clean one. Minimal schema: three counters on manifest, one status on verdict. No `clarifying` phase_state needed.
2. **Rounds:** Max 2. Round 1 = general pass (all answered subjects, all originating roles re-reviewed). Round 2 = targeted retry only, triggered when a role flags `"answer contradicts decision on SUBJ-X"` in Round 1 output, scoped to that subject and that role. Default limit: 1; configurable up to 2 via task-brief parameter for complex subjects. Exhaustion at 2 emits `learning_complete: true` + `supplement_exhaustion_note` in-consensus (per R&S). Cost ceiling: 2 × 4 roles × ~6K in = ~48K worst-case.
3. **Affected roles:** Default narrow — only roles whose open-questions appear in the operator's answers receive re-review. Escalation on divergence: if `scope_diverged: true` (R&S SUBJ-005), upgrade to all core roles. This gives correct defaults while ensuring scope-wide changes get broad scrutiny. Per-role materiality flag (HCD) further prunes: a role skips re-review if their own `material_questions` index set has zero intersection with answered subjects.
4. **Versioning:** Both bump together. Operator answer amends the brief → `brief_version++` (CA-3 precedent, HCD). The questionnaire cycle itself gets `questionnaire_version++` on first-round launch (Ops counter). Learning-phase completion bumps `consensus_version++` (R&S cross-check) because the ConsensusDocument output is genuinely a new version. Manifest carries all three: `brief_version`, `questionnaire_version`, `consensus_version` — consumers verify alignment as R&S prescribed.

## Remaining Disagreement (if any)
None — converged on schema minimalism (no new phase_states), bounded rounds (2, not 3), narrow-first role scoping, and triple-version tracking. Open: whether `scope_diverged` triggers notification events (R&S Open Q3) — defer to ops detail.

## Status
agree
