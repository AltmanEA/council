# Systems Analyst — Round 1

## Reaffirmed
- Doctrine duplication (SUBJ-005/SUBJ-006) remains real structural cost regardless of audience intent; agents resolving write-rule conflicts cannot determine governing source from duplicated text alone. Quadruple-read overhead stands.
- Guide cascades (SUBJ-005) inflate read-sets linearly: `architecture-principles` forces ≥3 mandatory spec opens with no reverse edge or skip signal.

## Adjusted
- Divergence #4: Partial concession — 4-way doctrine duplication has legitimate audience layering (router→normative→spec→procedure) per Content Authority §2.7. Correct treatment differs by pair: AGENTS.md↔SKILL.md (procedural overlap → mergeable); documenter-service↔documentation-rules (spec↔normative, both authoritative → riskier to collapse, better handled via tighter cross-ref). Severity stays HIGH because even intended layering creates unresolvable conflict when texts diverge — addressed by targeted consolidation within like-audience pairs, not wholesale elimination.
- Divergence #2: Retract strict-DAG-as-blocking position. Under never-gating principle, cycle detection is advisory only — `gen_manifest` warns, `check_all` flags, nothing blocks commits. Archived cycles get no action budget.

## Counters
- Cascade (5 spec_refs → 3–5 opens) is NOT an argument against section-level refs — it's an argument *for* them. Granular refs mean each hop hits a ≤80-line fragment instead of a 291-line monolith, bounding per-hop cost. Fragmentation cost only exceeds savings when tasks cross many topics; for 70%+ single-topic reads, net gain is positive.
- Ghost dependency revised down from "18+" to **10** (verified): 6 in `docs/spec/` (1 archive, 5 live specs), 3 in `.agents/skills/`, 1 in `AGENTS.md`. Still material — 5 live files silently fail routing.

## Position Delta
- `[archival-mode-only]` on prose Cross-References to `fallback/index.md` does **not** violate the frozen-fallback rule. It annotates the *reference*, not the target. Frozen-fallback prohibits modifying fallback content itself; labeling stale links separately makes silent failures explicit, aligns with audit-as-control philosophy. No change to `fallback/index.md` is required.

## Status Round 1
concerns, narrowed: DAG-blocking retracted; duplication treated as paired consolidation; ghost-dep count verified 10 (was 18+).
