# Phase 3 Consolidated Digest — Round 1 input (all 6 role reviews)

Session: sess-doc-retrieval-efficiency · collection mode · engine draft@808d5bb
Statuses: Architect=concerns · R&S=concerns · HCD=concerns · IRE=concerns · SA=concerns · DM=concerns

## Cross-role convergence map (initial)

**C-1 Manifest is path-resolver, not retrieval index — no semantic selection field** [ALL 6]
- DM critical (no content-scope field; ≥2 opens floor); IRE critical (zero semantic discrimination; recommends ONLY one-line `purpose:` ≤80, AGAINST full enrichment: sync cost, ≤44 docs grep-cheap); HCD critical-adjacent (445-line YAML zero summaries); Arch high (directory listing masquerading as index); SA low (O(n) opens); IRE rec1, DM rec1 (`summary`), HCD rec2 (`abstract:`+`consumers[]`) — DIVERGENCE on enrichment depth.

**C-2 Mandatory prefix chain / hub pre-read tax** [Arch, HCD, IRE, SA]
- IRE traced: 5–6 opens (spec edit), 5 (council session), 5 (tooling) — all share AGENTS.md→manifest→glossary preamble; HCD critical: ~816 lines eager-read tax (AGENTS.md 117 + manifest 445 + glossary 254), 'even changelog bump forces full glossary'; Arch high: sequential hops no parallelization, ≥5 opens before first content decision; SA medium: 5 hub nodes >60% incoming edges, every path intersects ≥3.

**C-3 Silent routing failure class (CA-3 Q3=B)** [R&S, HCD, IRE, SA]
- R&S high: manifest-stale with no pre-call freshness hook (failure mode version 0.3.1 vs 0.4.0); + §Name cross-ref decay (58 check_all findings, ~20 ambiguous + ~30 unresolved section refs); IRE critical defect B: no source_sha256 → stale entry undetected, recommends per-entry hash + REJECT-on-mismatch; HCD critical: no checksum/regen-timestamp visible; SA high: `fallback/index.md` ghost dependency — 18 live files reference absent path, silent prose-ref failure.
- **CONFLICT:** IRE 'reject reads when hash differs' + R&S rec2 'make check_all exit codes gating' vs project operator principle Commit-audit-as-error-control (advisory, never gating). Which side of gating line is acceptable?

**C-4 Monolithic specs force full-body reads** [Arch, HCD, IRE, DM]
- protocol-core 291 (six topics), service-contract 262, glossary 254; §7.3 200-line limit already violated; §anchors prose-only not machine-parsable. Fragmentation proposed (IRE rec3, HCD rec4, Arch rec3). IRE open-Q3/SA: fragmentation may ADD navigation hops, negating savings.

**C-5 Dual-tree: unidirectional spec_refs, no reverse spec→guide pointer; guide cascade** [DM, IRE, Arch, HCD, SA]
- DM high (0 specs carry reverse pointers), IRE medium, Arch medium; SA medium: guide with 5 spec_refs forces 3–5 spec opens (architecture-principles case); HCD high: EN-agent has no programmatic signal to skip guides.

**C-6 Selector contour: index-only Layer 1 is speculation; dual-contract divergence risk; policy-not-machine guarantees** [IRE, DM, SA, R&S, Arch]
- IRE high: Layer 1 ranked_ids cannot cite rationale without body knowledge (violates its own index-only constraint); DM high: Layer 2 lacks per-source scope_summary; SA medium: spec + .opencode/agents/selector.md dual hand-maintained contracts (precedent sess-translate-automation); R&S medium: SHA-256 policy-not-enforced in subagent form; Arch medium: section-level map absent compounds C-1.

**C-7 No task-type→read-set mapping; prose-only retrieval obligations** [DM, SA, IRE, HCD]
- DM medium (no consumers/task_types fields), IRE low, SA medium (hub flatness); HCD rec1 (router: task-type→minimal-readset in AGENTS.md).

**C-8 Duplication of write-rule doctrine across 4 files (1200 line-copies)** [SA unique so far] — SA high; nobody else caught it; interacts with C-2 hub concentration. Verify severity.

**C-9 Manifest graph cycles** [SA unique] — operator-ingress ↔ execution-runtime 2-cycle (orchestrator independently verified real); archived mvp cycle. SA Q1: strict-DAG enforcement?

**Isolated findings:**
- IRE: glossary cross-entry §-anchors non-resolvable → linear hop compounding [high, SUBJ-006]
- R&S: AGENTS.md hardcodes non-manifest paths (skill/tools/fallback) with zero drift detection [medium]
- R&S: prose-contract sync (§1.7) unverified by any tool [medium, SUBJ-007]
- DM: abstraction vocabulary prose-only, no enum validation in docmeta [high]
- DM: `references` vs `spec_refs` schema inconsistency [low]
- DM: spec_refs soft-pin drift undetectable from index [medium]
- HCD: archive bloat in manifest (13 entries) inflates scans [medium]
- Arch: constraint-compatibility claims unenforced [low]

## Open divergences for Round 1
1. **Index enrichment depth:** IRE (purpose-only ≤80, reject enrichment) vs DM (summary + guide_ref + task_types + content_hash) vs HCD (abstract + consumers[]). Who is right under Maximum simplicity? What breaks with each?
2. **Gating boundary:** R&S rec2 + IRE 'reject on hash mismatch' vs never-gating principle (AGENTS.md §2, audit exit 0/1/2 informational). Where exactly can a retrieval-integrity check sit without becoming a gate?
3. **Fragmentation net gain:** does splitting monoliths add more hops than it saves (multi-topic tasks)? Which of the 3 trace tasks improves/degrades?
4. **Doctrine consolidation (SA C-8):** is 4-file duplication real redundancy or intentional layering (audience differs: agent-router vs normative vs skill-procedure)? Which file should be sole home, and does Content Authority §2.7 already answer it?
5. **Cycles & DAG enforcement:** blocking vs advisory; who fixes the 2 live cycles.
