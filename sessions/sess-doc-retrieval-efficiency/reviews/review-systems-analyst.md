# Systems Analyst Review

## Summary Position

The documentation corpus functions as a highly centralized hub-and-spoke graph where discovery success depends almost entirely on correct navigation through a small set of mandatory-prerequisite hubs. Retrieval efficiency is compromised by three structural defects: (1) dense duplication of core doctrine across 4+ files forcing redundant reads, (2) cyclic dependencies in the manifest graph that block deterministic read-order inference, and (3) silent routing failures where 18+ live files reference a path (`fallback/index.md`) that does not exist in this workspace—creating unreliable cross-document navigation for agents that follow prose-only Cross-References rather than manifest-tracked paths. Guide documents compound the cost under SUBJ-005 by carrying multi-hub `spec_refs` chains: reading one guide forces ≥3 spec opens as a prerequisite cascade.

## Key Findings

- **[HIGH] Cycle in manifest reference graph — `operator-ingress ↔ execution-runtime`** (SUBJ-006): Both entries declare each other in their `references:` field, creating a bidirectional cycle (confirmed: `operator-ingress → execution-runtime → operator-ingress`). A second cycle exists in archived docs (`mvp-interfaces ↔ mvp-data-models`). Cycles break hop-count computation and render topological ordering impossible for any traversal starting from these nodes. Agent following Cross-References will loop until manual termination. *Project-Wide: manifest-level cycles enable infinite read loops during cross-ref traversal.*

- **[HIGH] Four-way duplication of Documenter/write-rule doctrine** (SUBJ-005): The core rules—*sole writer*, *single-commit*, *Instant operator approval*, *Maximum simplicity*, *Commit audit as error control*—appear in near-verbatim form across AGENTS.md (§2/§1.5), `documenter-service/index.md` (Principles), `documentation-rules/index.md` (Content Authority §2.7 / Workflow §5.2), and `.agents/skills/documentation/SKILL.md` (Overview/Change Classification/Compliance Checklist). Grep counts: 10, 9, 10, 13 occurrences respectively. An agent performing any doc edit must read ALL FOUR to resolve conflicts; the agent cannot determine which source governs when they diverge. *Project-Wide: ~1,200 total line-copies of identical doctrine across 4 live files force quadruple-read overhead on every write operation.*

- **[HIGH] Manifest drift — `fallback/index.md` ghost dependency** (SUBJ-003, per CA-3/Q3 B): 18 live files (including 6 in Cross-References prose sections of active specs and 4 skill files) reference `fallback/index.md`. This file does not exist in the dev workspace by design (`draft/` replaces it; see AGENTS.md §1.8). Agents following these prose refs get silent routing failures—they search, don't find, proceed blind. Unlike archive references which are labeled historical, these are presented as operational facts. *Project-Wide: every prose Cross-Reference to frozen/absent files silently fails routing without signaling failure to the agent.*

- **[MEDIUM] Hub concentration — 5 bottleneck nodes absorb >60% of incoming edges** (SUBJ-001, SUBJ-006): `AGENTS.md` (entry router, ~10+ incoming docs), `docs/spec/glossary/index.md` (~15+ incoming via both prose refs and Skill mandates), `docs-manifest.yaml` (~20+ including code-side selectors), `docs/spec/documenter-service/index.md` (~30+), and `docs/spec/documentation-rules/index.md` (~15+) serve as near-universal prerequisites. Every retrieval path intersects ≥3 of these 5 nodes regardless of task scope, even when only 1 section within them is relevant. The glossary mandate ("read before using terms") is a pre-read tax paid by agents who already know their domain. *Project-Wide: flat hub structure prevents task-scoped pruning—the same 3–5 files load regardless of actual information need.*

- **[MEDIUM] Guide `spec_refs` chain inflation — single-guide reads require ≥3–5 spec hops** (SUBJ-005, per CA-3/Q4): Per-subagent reading a guide must also read the pinned specs referenced in `spec_refs`. Highest-density case: `architecture-principles/index.md` carries 5 `spec_refs` (planned-architecture × 4 layers + project-concept); `getting-started` carries 2 but protocol-core is itself a 291-line monolith. Since guides are pure downstream consumers with no reverse edges, the agent bears all read-cost unilaterally. *Project-Wide: guide→spec dependency chains inflate read-set size linearly—reading 1 guide adds 3–5 mandatory spec opens on average.*

- **[MEDIUM] Selector contour has two independent hand-maintained contracts** (SUBJ-004): Layer 2 contract lives in `docs/spec/selector/index.md` (§Activation, §Read-only role description), while a separate behavior contract exists in `.opencode/agents/selector.md` (prompt instructions). They overlap in content (read-only permission, manifest-first discovery, fallback/index.md reference) but differ in detail level. Divergence risk: prose contract breach detected previously (sess-translate-automation root cause). *Project-Wide: dual-contract pattern repeats—whenever an artifact has both a spec document and an agent prompt, divergence between the two is a latent defect vector.*

- **[LOW] Manifest schema lacks consumer/usage metadata** (SUBJ-003): The manifest provides id/path/title/version/status/type/abstraction/changelog-path—enough to locate a file, but insufficient to select without opening it. No fields for: summary, topic tags, section index, or "consumers" list. An agent selecting documentation purely from manifest index must open every candidate to verify relevance. *Project-Wide: manifest-as-index forces O(n) file opens instead of O(1) filtering for relevance selection.*

## Recommendations

1. **Break `operator-ingress ↔ execution-runtime` cycle**: pick one direction as authoritative owner of cross-cutting concepts (e.g., keep `operator-ingress` referencing `execution-runtime` but remove `execution-runtime`'s reverse ref to `operator-ingress`, moving that prose into service-contract where both already anchor).
2. **Consolidate write-rule doctrine into one home**: relocate all principle definitions to one document (either `documentation-rules` §5.x or `documenter-service/index.md` §Principles) and replace duplicates in the other 3 files with cross-references only—reducing duplicate reads from 4 to 1.
3. **Replace `fallback/index.md` prose refs with conditional annotations**: mark references to absent-but-frozen files with `[archival-mode-only]` or `[dev-mode-skipped]` so agents detect routing failure explicitly rather than silently proceeding.
4. **Add machine-enforceable glossary prerequisite gate**: integrate glossary-check as part of check_all.py rule suite rather than relying on prose "read-before-use" directives in AGENTS.md and Skill files.
5. **Unify Selector contract**: either fold `.opencode/agents/selector.md` content back into the spec's §Activation paragraph, or maintain a formal mapping table between prompt-permissions and spec-claims to catch divergence automatically.

## Open Questions

1. Should the manifest's `references:` field be enforced as a strict DAG (cycle detection blocking commits), given that the existing cycles are in draft-level files?
2. Can the glossary-read-precedence problem be solved by making glossary term lookup a tool-level capability (e.g., grep-index over the glossary file) rather than a mandatory full-file read?
3. Does the Selector dual-contract (spec + prompt) represent a generalizable anti-pattern in this codebase, or is Selector an isolated case?

## Status
concerns

Main concern: the 4-way doctrine duplication (Findings #2) compounds with hub concentration (#4) to create systemic read-cost bloat—every write path pays 4× the redundancy tax plus hub-intersection overhead. This is a project-wide structural issue, not task-specific.
