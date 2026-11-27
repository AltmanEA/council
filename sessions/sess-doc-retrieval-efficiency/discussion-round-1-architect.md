# Architect — Round 1

## Reaffirmed
- **C-2 mandatory prefix tax is real.** AGENTS.md → manifest → glossary is a structural bottleneck (≥5 sequential opens). An onboarding/jump-start artifact remains necessary.
- **C-5 dual-tree unidirectionality is structural.** Reverse spec→guide pointers in the manifest generator (`gen_manifest.py` builds guide-index by `spec_refs.id`) remain architecturally sound and low-cost.
- **Gating conflicts with operator principle.** Agent reads must never be hard-blocked by audit results. Commit-audit-as-error-control means detection + revert, not preconditions.

## Adjusted
- **Onboarding artifact scope:** I now agree with SA that if doctrine duplication is real (~1,200 line-copies across 4 files), a *consolidated* onboarding file risks becoming Duplication #5. Revised: the jump-start artifact should reference the consolidated home rather than re-state principles. **Recommendation 1 becomes conditional on Recommendation 4 landing first** (doctrine consolidation → then onboarding artifact copies cross-ref pattern, not content).
- **Manifest enrichment granularity:** Concede from `summary` + `sections` down to **`purpose:` only** (§1 divergence #1). Under Maximum simplicity, auto-maintaining a section-map on ~44 documents imposes disproportionate sync cost versus value. A freeform one-line `purpose:` (≤80 chars) gives Layer 1 enough signal for partial discrimination without schema bloat or drift risk. This aligns with IRE's recommendation and DM's lighter variant, while avoiding HCD's `consumers[]` over-specification (no data proves we know who consumes what yet).

## Counters
- **Against gating on C-3 hash mismatch / check_all exit codes (IRE/R&S):** The project explicitly defined advisory-pre-commit (agent-run) + post-commit-revert (operator-run) as the error-control model. Making `check_all.py` rc=2 blocking or rejecting reads on SHA-256 mismatch transforms audit into gate, violating **Maximum simplicity** and shifting trust model from human-in-the-loop back to rigid precondition chains. Alternative: add `source_sha256` for *detection only* (IRE's Defect B is technically correct) — agents log warnings on drift but proceed. The operator's post-commit run remains the enforcement surface.
- **Doctrine duplication is real, not intentional layering.** SA's grep counts (10/9/10/13 across 4 files) confirm verbatim repetition. Content Authority §2.7 does not resolve this because no single file has precedence over another for the write-rule principles themselves — they're duplicated for accessibility, not authority. Consolidation to one canonical home (either `documentation-rules` §5.x or `documenter-service/index.md` §Principles) with cross-refs is the correct direction.

## Compromises
- **Divergence #1 (enrichment):** Moving from my original `summary`+`sections` to IRE's `purpose:` ≤80 chars. DM's `summary` was close but unsized — `purpose:` constrains length and intent. No `consumers[]` or `task_types[]` for now; add only if evidence shows routing decisions require them.
- **Divergence #3 (onboarding artifact sequencing):** Rather than proposing the onboarding artifact independently (creating Duplication #5 risk), I fold it into the doctrine consolidation wave: consolidate doctrine → write onboarding artifact as cross-ref bundle only → safe to maintain.
- **Fragmentation net gain (IRE OQ3):** Monolithic specs (>200 lines, >3 topics) benefit from fragmentation when ≥50% of edits target individual sections. For multi-topic read tasks, opening N fragments costs N opens vs 1 for the monolith — but the *first relevant section* is found faster in both cases since context window budget isn't consumed by irrelevant prose. Net neutral-to-positive for writes (dominant edit case); monitor multi-read tasks empirically after fragmenting the top offenders (protocol-core, service-contract).

## Position Delta
concerns → still concerns, but narrowed: dropped `sections:` field from manifest enrichment rec, made onboarding artifact conditional on doctrine consolidation, conceded gating → detection-only for integrity.
