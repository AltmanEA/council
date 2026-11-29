# Reliability & Security Specialist — Discussion Round 1

## Position Update
Consolidated around Ops' cost-aware single-pass as the base, with my correction-chain rationale preserved as a second targeted round only on explicit contradictions. Accept Ops' FSM constraint (no new phase_state); status ambiguity resolved via manifest counters + consensus_version rather than an extra enum value. Dismissal semantics are acceptable in my audit model — dismissed items log into the supplement hash chain and appear in the final footer as a transparent log (per HCD's SUBJ-002 note on audit completeness).

## Responses
- To Architect: Your `amendment_hash` vs `verdict_hash` tension resolves to two fields on ConsensusVerdict: `consensus_hash` (hash of the full ConsensusDocument body) and `brief_version` (integer bump). One field suffices — if brief_version > 1, any downstream consumer knows to diff against the previous version's consensus_hash. Drop `amendment_hash` as redundant; scope-widening flag replaces C-7 per our shared agreement.
- To Ops: Agree — no new phase_state, counters suffice. Accept your 1-pass default but defend round 2 as a targeted contradiction-retry, not a full replay. This aligns with your own recommendation 5 ("two failures → escalate"). Total bound = 2, but round 2 touches only contradictory subjects/roles, not the full council. Exhaustion artifact: `supplement_exhaustion_note: "2/2 rounds exhausted; unresolved contradictions archived"` appended to the learning-round file.
- To HCD: Dismissal = authoritative "proceed as decided" fits my audit model: dismissed questions are hashed into the supplement record, excluded from the learning phase, and listed in the final Consensus Document footer as `(dismissed)` entries. Delta-deltas are UX, not reliability, but the one-page format supports audit readability. Materiality filtering via role-marked `material_questions` union is sound.

## Must-Hold Guards (final)
- [x] Supplement round cap ≤ 2 (enforced at tool/fallback level); exhaustion artifacts mandatory.
- [x] Hash-chained QuestionnaireRecord/Supplement: every round appends to hash chain rooted in v1 questionnaire.
- [x] Manifest-level `consensus_hash` + `brief_version` monotonicity check.
- [x] Scope-widening detection → `VAL.supplement_scope_widened` audit event (flag, never block).
- [x] Contradiction rule: role flags contradiction → targeted retry once → if still contradictory, `notice.contradiction_unresolved` archived in final document.
- [x] Open questions in final Consensus Document footer: answered / dismissed / unresolved-archived categories.

## Fork Resolutions
1. FSM/status: No new phase_state enum. `phase_state` stays `resolved` throughout post-council processing. Manifest carries `supplement_rounds_used` (int, ≥0), `brief_version` (int, monotonically increasing), and `consensus_hash` (sha256 of current ConsensusDocument body). Terminal state implied by `supplement_rounds_used` equaling the bound or `contradiction_unresolved` flags being empty. Operator sees "Resolved" always; audit trail is fully recoverable from manifest counters + hash chain.
2. Round bound: 2 rounds max. Round 1 = full pass (all non-dismissed answers → affected roles re-review). Round 2 = targeted only on subjects where contradiction was flagged in round 1. Exhaustion emits `supplement_exhaustion_note` in learning-round files. This is honest: most correction chains resolve in 1 iteration; the second round handles genuine cross-subject conflicts without token bloat.
3. Hash/version fields: Two fields minimum on ConsensusVerdict: `consensus_hash: string` (sha256 of full ConsensusDocument text) and `brief_version: integer` (≥1, bumped on amendment). That's all that's needed for lineage tracing — a consumer reads `brief_version=N`, fetches the last N documents, verifies hash chain, and diffs decisions. `amendment_hash` is eliminated as redundant.

## Remaining Disagreement (if any)
— None —

## Status
agree
