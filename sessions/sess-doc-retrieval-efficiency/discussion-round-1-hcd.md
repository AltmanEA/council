# Human-Centric Designer — Round 1

## Reaffirmed

- **R1 (router: AGENTS.md):** Task-type→minimal-readset routing remains superior to Arch's onboarding-artifact (consolidated ≤200-line doc). Merging the triad into one file still transmits ~816 lines of agent-context budget per task; conditional routing skips irrelevant reads entirely. Arch's approach solves discoverability but not cost. The router maps *which* files to open; the onboarding artifact just *compresses* them into one bigger read.
- **R3 (lazy glossary):** "Lookup term when first encountered" directly addresses the ~254-line eager-read burden regardless of task scope. The flat-index variant (~50 lines of bare term-lists) serves as a fast pre-scan, consistent with how search engines use inverted indexes before loading full results.
- **EN-agent guide-skip:** High severity stands. An English-task agent receiving no programmatic signal to skip `docs/guide/` wastes context budget and risks encountering untranslated terminology. Selector Layer 1 alone cannot enforce language policy.

## Adjusted

- **Manifest-stale severity:** Downgrading `documenter-service-mvp-contract` from **critical** to **medium**. Verified against manifest YAML and filesystem: the path `docs/spec/archive/documenter-service/mvp-contract.md` genuinely exists; the shared `changelog-path` among archive entries reflects logical grouping (v0.x Documenter was one feature set) — it is ambiguous but not stale. I stand firm on the structural problem (no checksum/freshness hook = silent failure class), but this specific citation does not demonstrate manifest-filename drift. Generalized recommendation remains: add integrity signals (§2 below).
- **R4 (fragmentation):** Acknowledging IRE/SA counter-point — fragmentation *can* add navigation hops for multi-topic tasks that span several sub-documents. Holding this recommendation pending quantitative evidence on whether net-read savings outweigh hop overhead for the most common task types.

## Counters

- **Manifest enrichment (my R2 / DM proposal):** Retreating. IRE is correct under Maximum simplicity — adding `abstract:` + `consumers[]` fields increases schema complexity, creates synchronization liability with the dual-tree, and the `purpose:` field (≤80 chars) proposed by IRE is strictly simpler and sufficient for Layer 1 discrimination. Revised: advocate for `purpose:` only, rejecting any further enrichment.
- **Fragmentation (R4):** Not dead — deferred pending measurement, as above.

## Position Delta

| Item | Before | After | Driver |
|------|--------|-------|--------|
| Obligation triad fix | Consolidated onboarding doc | Router in AGENTS.md | Cost > convenience; conditional skip beats compression |
| Manifest-stale severity | Critical (specific entry claim) | Medium (structural pattern only) | Verification against manifest YAML confirmed path validity |
| Manifest enrichment | abstract + consumers[] | purpose: only | IRE correctness under Maximum simplicity principle |
| Glossary lazy-load | Maintain | Maintain | No counter-argument challenged efficiency gain |
| Fragmentation | Recommend now | Defer pending measurement | IRE/SA valid concern about hop-compounding |

**Net shift:** Convergence toward IRE's `purpose:`-only enrichment model; router solution aligns best with cost minimization; archival-integrity claim retracted pending stronger evidence.
