# Round 2 — Architect × Systems Analyst × HCD joint note

## 1. Doctrine consolidation: verdict

**Paired treatment (SA's position adopted), not wholesale collapse.** Evidence from the four files:

- `documenter-service/index.md` §Principles defines the canonical wording of the three operator principles. It is the authoritative *source* (§2.7 tier 1). This must be the single canonical home.
- `AGENTS.md` §2 / §3 duplicates principle text for accessibility (new-comers land here first). `AGENTS.md` is an **implementation file**, not a project document subject to Documenter — thus it can carry summary pointers without violating authority, provided they don't become independently maintainable copies.
- `.agents/skills/documentation/SKILL.md` embeds principles throughout the approval workflow. Its duty is *operationalising* principles, not redefining them.
- `documentation-rules/index.md` carries principle mentions within procedural context (§5, §6), legitimate domain coupling.

**Verdict:** `documenter-service/index.md` §Principles remains the unique canonical source. Where other files repeat verbatim (AGENTS.md §2, SKILL.md), replace repetition with short pointer prose: "as defined in `documenter-service/index.md` §Principles." Tighter cross-refs handle the remaining overlap (documenter-service ↔ documentation-rules). Avoids Duplication #5 while respecting audience layering.

## 2. Router/onboarding

**The task-type→read-set router lives inside AGENTS.md.** HCD wins on cost: a conditional routing block (≤40 lines) added at top of AGENTS.md replaces the proposed separate artifact. Rationale:

- A separate file would duplicate the router's existence claim + path-list (Duplication #5 risk); AGENTS.md is already *the* context router — one line to route is cheaper than one new file to discover, maintain, and keep consistent.
- No doctrine content goes in the router block, eliminating Duplication #5 entirely.
- Implementation files are exempt from Documenter's write-rule (§1.6/§1.9), so adding routing logic is safe.

Residual: the router needs periodic sync with manifest — handled by `python3 tools/gen_manifest.py --check` pre-commit call, not manual editing.

## 3. Residual disagreements

None substantive. Converged on: minimal enrichment + detection-only integrity, router-in-AGENTS.md over separate artifact, paired consolidation strategy. Open item: empirical fragmentation measurement (deferred, operator Q3 DISMISSED — direction stands, owner TBD in fix plan).
