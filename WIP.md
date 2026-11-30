# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## v3 Implementation Tasks

- [ ] v3 development cycle (opened by operator 2026-11-30 per switch-over post-conditions; same scheme as v2: dev-worktree + anchors + `draft/` + gate):
    - [ ] Opening consilium (Mode A, `engine: v2.0.0@0229e50`) — defines v3 scope. Candidates (operator/consilium to prioritize): BLG-sess-swi-1/2/3 (crash-resume atomicity, skeleton A-2, registered-not-enforced), post-window fix plan (A-2/A-3, L31 manifest enrichment), gate-window medium/low findings class, R#1 findings F1–F3 (brief-header `pin:` carrier, purpose-marker guard, pin-vs-brief coherence assertion), fix-plan remainder (see «Dogfood fix-list remainder» task below), code-based Moderator (§1.5). Task-brief to be prepared for first session.
    - BLOCKER: none.

- [ ] Dogfood fix-list remainder (source `dogfood-findings-fix-list.md` retired to git history 2026-11-30; backlog `backlog/project-backlog.md` BLG-sess-doc-* / BLG-sess-fix-* entries are authoritative for enforcement-class items):
    - [ ] L31 manifest enrichment wave (`summary` + mechanical `content_hash` + auto `guide_ref`, router block in AGENTS.md) — **DEFER operator** (F3, BLG-sess-doc-8); field names/limits + `manifest_schema_version` decided at implementation.
    - [ ] Medium class — Role Analyzer enforcement (BLG-sess-doc-2); claim-vs-truth checker (BLG-sess-doc-3); section-link decay (~50 check_all advisories, shallow term-index); ghost-ref annotation + AGENTS.md hardcoded paths (incl. L53 `documenter-service/`→`documenter/`); migration-trace annotation (docs/en|ru prescriptive sites); index.md phantom «audit warns heuristically»; docmeta archive-anchored contract re-pin; `agreed` vs `agree` enum; `subjects.md` double source (Koda); Koda stdin injection (accepted dogfood risk); Phase 5 manual SHA-256 mechanization; manifest 2-cycle graph advisory; `abstraction` enum validation in docmeta.
    - [ ] Low class — BLG-ID collision (`session_id[:8]`); Ops Engineer base-role typo (Q3=A table fix); incomplete exclusion list; style/terminology cleanup (§7.7 acronyms, glossary Write-Gate, RU-guide drift, provenance `card_contract`); consensus-links `[history]` tags.
    - [ ] Operator-deferred (no fix without decision) — spec fragmentation (measurement-gate only); `task_types` in manifest (operational data).
    - [ ] Open questions (separate-session candidates) — §7.7 `Status: archive` body mandate; approve-grammar boundary cases; Documenter-core vs project/dev tooling boundary criterion.
    - BLOCKER: none.

- [ ] Selector & Documenter strategy action items (from council `sess-selector-documenter-implementation-strategy`, archived; decisions: Selector validated via AI agents first — code deferred; shared format library NOT now, spec-first read-side interface OK):
    - [ ] A2 Selector telemetry counters (tokens_used/files_read/audits_written/manifest_sha256_verified) in fallback skill wrapper — pending scheduling.
    - [ ] A3 Selector guarantee markers [MACHINE ENFORCED]/[PROSE POLICY]/[LLM SELF-MONITORED] + Guarantees matrix section (via Documenter) — pending scheduling.
    - [ ] A4 register BLG candidate: machine-enforced guarantee contract for non-fallback runtime — pending (operator).
    - [ ] A5 library interface spec (read-side, format-only, versioned API, no code) — deferred behind A1 evidence.
    - [ ] A1 validation councils ≥3 (BLG-sess-selector-evidence) — deferred; note: candidates may fold into the v3 opening-consilium scheduling above.
    - BLOCKER: none.

## Archived

2026-11-25: Bring docs in line with project-concept v0.4.0 (items 1–10 complete)
2026-11-25: Prose-contract: check_drift --validate-glossary flag missing (closed as obsolete by sess-document-state-check — `--validate-glossary` is implemented, contract matches CLI)
2026-11-25: Batch: operator-ingress reconciliation (sess-operator-ingress-reconciliation, EN 1.4.0, RU mirror sync deferred)
2026-11-25: Batch: cross-ref and audit hygiene (consensus sess-document-state-check)
2026-11-26: Batch: metadata normalization — `id:` policy resolved (required per §7.2), `project-reference` 0.5.1-draft → 0.5.1, RU offenders normalized
2026-11-26: Vendor patch provenance — `translate-sh-deviation` recorded via a87641c precedent (SHA256SUMS + lock annotation)
2026-11-26: AGENTS.md §1.7 stale `check_parity.py` listing removed (3.4.0→3.4.1, WIP batch 5)
2026-11-26: Implementation of Pre-Council Grill Hybrid A+ (consensus sess-pre-council-grill-impl; deferred — preceding_consensus_sha256 lineage binding)
2026-11-26: Implementation of Post-Council Clarifications Clarification Round (consensus sess-post-council-questionnaire-v2)
2026-11-27: Implementation of Out-of-Scope Findings Channel (consensus sess-out-of-scope-findings-channel)
2026-11-29: Documentation migration to Spec+Guide model (consensus sess-doc-redesign-spec-guide; M1+M2+M3 landed, dist channel Spec+Guide migration D1/D2/D4 EXECUTED via sess-dist-spec-guide-migration)
2026-11-29: Switch-over step 7.4 control session sess-switch-over-control (operator verdict PASS; A-2/A-3 skeleton fix carried to v3 opening-consilium candidates, BLG-sess-swi-2)
2026-11-29: Gate window G closed — arbiter gate verdict PASS, operator approved (post-window fix plan routing A-1/A-2/A-3 + gate-1/2/3 action items carried to v3 opening-consilium candidates)
2026-11-29: Dogfood test-run series «сбор находок» (sess-rehearsal-1 + runs 2–3; fix list L25 vendor DELETE + L26 tool inventories + L27 approval card canon + L28 CA-3 skip-guard + L29 gate pre-flight links + L30 doctrine consolidation + L32 complexity criteria + L33 analyzer_enabled + L34 version claims + #1–#6 all FIXED; remainder L31 manifest enrichment DEFER + medium/low classes + R#1 F1–F3 carried to v3 opening-consilium candidates)
2026-11-29: Dogfood council Documenter documentation consistency & completeness (consensus sess-doc-documenter-consistency-v2 — fix plan A-1..A-10 executed via dogfood fix list L25–L34; obsolete)
2026-11-30: Council Selector & Documenter implementation strategy (consensus sess-selector-documenter-implementation-strategy — conducted, 4/4; Q-A validate-first / Q-B no shared library now; open action items A1–A5 moved to v3 tracking above)
2026-11-30: v3 cycle setup — branch v3-dev from master + v2-dev frozen as evidence; anchors v2-stable/v2-latest=0229e50 (v2.0.0) + v3-pre-dev=master HEAD; draft/ seeded from fallback/ (banners, index 2.1.0-draft, threshold 0.9.0-draft, seed commit 51df205); AGENTS.md §1.8 v3 dev-router 3.5.0→3.6.0 (Mode A dev-engine / Mode B dev-dogfood); Mode A engine .engine/v2-latest materialized (engine-sync + engine-links OK); forward-port clean at cycle start
