# Human-Centric Designer Review

## Summary Position
The questionnaire must surface as a **single post-resolution "clarifications" pass** that frames operator answers as brief amendments — never as an afterthought add-on or a new council round — so the operator feels *consulted-as-truth-source* by presenting once, answering once, and seeing immediate role-level deltas.

## Key Findings
- [high] `<SUBJ-004>` Qualification must use a **materiality filter**: only questions whose answer could have CHANGED the decision qualify. Derive from the correction event itself — the prior council's core gap was "what authority do operator answers carry?" A simple rule: at Phase 5 consolidation, each role marks surviving open questions with a structured `materiality` flag based on whether their review outcome depends on that answer. The operator (not the moderator) makes the final call by dismissing irrelevant ones. Without this filter, the questionnaire becomes a dump of trivia open-questions accumulated during deliberation, eroding trust.
- [high] `<SUBJ-002> UX` After answering, the operator must see **delta-deltas**: one-line per-affected-role response showing position change (e.g., `"Architect: position on SUBJ-001 unchanged"` / `"R&S: now recommends X due to amendment"`). This is the minimum signal proving the answer was understood, analogous to how CA-3 presents consolidated questions as a clean single screen.
- [high] `<SUBJ-002>` State labeling: when the session reaches "resolved", it should display **"Resolved (clarifications pending)"** instead of just "Resolved". The questionnaire is delivered within that same state context — the operator never sees a hard "closed" before questions appear. This eliminates the psychological whiplash of "done → wait, more questions?".
- [medium] `<SUBJ-002>` Batch delivery & single-reply: present all ≤3 operational questions in a single markdown block with `[ ] Q1`, `[ ] Q2`, `[ ] Q3` checkboxes. Operator answers once in a single reply, using numbered references matching the question order. Dismissal uses explicit `DISMISS: <number>` syntax — still counts as an authoritative answer ("not relevant, proceed as decided"). No multi-round ping-pong per-question.
- [medium] `<SUBJ-006>` The learning phase output to the operator must be a **one-page delta view**, not a transcript. Show: (a) amended brief version diff (3–5 changed lines), (b) each affected role's one-line position delta, (c) a single confirmation prompt: "Consensus Document updated to v(n+1) — confirmed." This keeps cognitive load comparable to answering a CA-3 grill.
- [low] `<SUBJ-002>` Avoid role-pressure by showing `origin_role` labels in the questionnaire but rendering them neutrally in the learning-phase deltas (e.g., "The Architect reviewed" rather than "The Architect says you were wrong") — provenance without pressure.

## Recommendations
1. **Materiality marking at Phase 5**: Each role's review includes a structured `material_questions: [<q-index>]` field listing indices whose answer would change that role's position. During consolidation, build the questionnaire array from union of all roles' `material_questions`, deduped, capped at 3 operational (schema max 5). The operator reviews the generated list and can dismiss; dismissed items drop out entirely. This concretely prevents trivia bloat while giving roles ownership over their own information-gaps.
2. **Delta-ack format**: After learning-phase re-review, the system produces a table:

   | Role | Subject | Pre-amendment stance | Post-amendment stance | Delta |
   |------|---------|---------------------|----------------------|-------|
   | Architect | SUBJ-001 | Y | Y | unchanged |
   | R&S | SUBJ-002 | N | X | changed → now recommends ... |

   Displayed as plain Markdown. One page. No scroll.
3. **Framing & delivery**: Session status renders as `Status: Resolved (clarifications pending)` in fallback mode. The questionnaire appears immediately after the consensus doc with heading `### Clarifications for Operator`. Instructions: "These ≤3 questions emerged from your council because our understanding may have gaps. Your answers amend the task brief. Reply with numbered answers or DISMISS." Single batch, single response.
4. **Amendment chain**: Operator answer → brief_version bumps (n→n+1, same pattern as CA-3). Consensus Document gets a `brief_version_v[n]: ...` anchor reference. Learning phase produces `ConsensusDocument v(n+1)` marked as superseding v(n) with inline diffs per-subject. Trust semantics propagate: answered subjects inherit "operator-verified" tag through the chain.
5. **Dismissal semantics**: `DISMISS: <n>` = authoritative "irrelevant, proceed as decided." Counted in supplement hash. Does not trigger learning-phase re-review for that subject. Only non-dismissed answers route to the affected roles' learning phase.

## Open Questions
1. Should unanswered/dismissed questions appear in the final Consensus Document footer as a transparent log (for audit completeness), or kept separate in the Supplement artifact? Trade-off: visibility vs. noise.
2. How many rounds of learning-phase re-review are sufficient? Propose exactly 1 (bounded); if a role finds contradiction, it escalates via `VAL.supplement_contradiction` rather than looping back — does the protocol allow a second targeted round, or is one + escalation sufficient?
3. In fallback mode without the deterministic consolidation engine, how do we ensure the "materiality" marking survives manual extraction from role reviews? Is there a template fix needed in `session-consolidation-prompt.md`?

## Status
agree
