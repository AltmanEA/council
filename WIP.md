# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## v3 Implementation Tasks

- [ ] v3 development cycle (opened by operator 2026-11-30 per switch-over post-conditions; same scheme as v2: dev-worktree + anchors + `draft/` + gate):
    - [x] Opening consilium (Mode A, `engine: v2.0.0@0229e50`) — done 2026-12-01 (consensus `sess-v3-opening-consilium`; two-zone roadmap adopted per operator Q4).
    - v3 Roadmap (two-zone per consensus sess-v3-opening-consilium; ★ = new-intake, ≤2/zone, GATE ≤6):
      - GATE zone (correctness-critical before switch-over):
        - [x] R1 A-2 skeleton fix: skeleton enforces phase-transition structure — precondition of R2 (separate commit, same track). Done 2026-12-01 (consensus `sess-v3-r1-skeleton-fix`; change-commit 71234eb accepted by operator; acceptance passed: engine-sync/links, gate preflight, smoke COPY-ME canonical PASS; BLG-sess-swi-2 resolved)
        - [x] R2 swi-1 crash-resume atomicity: WAL + atomic rename per phase in fallback artifact writing (WAL+atomic-rename; prose contract + wrapper); Mode B dogfood sessions on draft — done 2026-12-01 (consensus `sess-v3-r2-crash-resume`; resolved 3/3, clarifications 3/3; change-commit D1–D4 executed: two-entry WAL contract, slots populated, index.md durable subsection; BLG-sess-swi-1 resolved; advisory wal-vs-inventory tooling = separate changeset)
        - [x] R3 R#1 F1–F3 skill-wrapper guard rails: brief-header `pin:` carrier, purpose-marker guard, pin-vs-brief coherence (prose/wrapper, no code) — done 2026-12-01 (consensus `sess-v3-r3-guard-rails`; resolved 3/3, clarifications PQ1–PQ3 all A; change-commit D1–D4 executed d018a54 accepted by operator `approve: Starter Ritual guard rails subsection in draft/index.md`: Starter Ritual subsection in index.md +42/−0, zero skeleton lines, synthetic starter-ritual WAL pair, PRE-FLIGHT line; acceptance passed: gen_engine+engine-sync+engine-links OK, gate preflight OK (on .engine/d018a54 draft-pin engine), smoke a/b/c derivable from committed wording (c `pin-mismatch(resolvable…)` verbatim worked example; a alias + b `rehearsal-without-marker` by step-1 alias clause + purpose fail-clause); advisory wal-vs-guard rule = separate changeset, register before dogfood-V2)
        - [x] R4 ★ Fallback cost baseline recording per session close (duration, touchpoints, replays; non-gating observability) — done 2026-12-01 (consensus `sess-v3-dogfood-v2`; operator Q1=B/Q2=A/Q3=B; change-commit 1c797ed accepted by operator `approve: R4 contract change-commit D1+D2`: consolidation-prompt §Cost baseline contract sole owner +32, index.md ref line +4, ONE-commit sync; acceptance passed: gen_engine+engine-sync+engine-links, gate preflight, check_all zero draft findings; glossary D3 pending via Documentation Worker)
      - Action items (R3 follow-ups):
        - [x] Advisory `check_all.py` wal-vs-guard (REC-4: session-active brief without complete pre/post `starter-ritual` pair in wal.jsonl → medium advisory, never-gating) — done 2026-12-01 via implementation cycle (run 2026-12-01T00-00-1; tests 16 new + ca3 regression green in worktree AND main tree; full suite green except 3 pre-existing failures at HEAD, unrelated: test_collect_telemetry/test_install_hooks/test_link_integrity reproduced at d018a54; prose contract tools/README.md row in same commit; RelSec reservation "register before dogfood-V2" satisfied). Precondition of dogfood-V2 met.
      - DEFERRED zone (known risk / consumer-gated):
        - [ ] D1 swi-3 core + BLG-sess-fix-4 registered known risk; re-verify via fresh v3-draft dogfood post-V3 ("defer, do-not-close")
        - [ ] D2 L31 manifest enrichment (default = deletion if no dogfood consumer)
        - [x] D3 swi-2 skeleton MODE/pin defect — closed 2026-12-01 by R1 (consensus sess-v3-r1-skeleton-fix; BLG-sess-swi-2 resolved)
        - [ ] D4 code-Moderator / Layer-2 adapter — DEFERRED, consumer-gated (no consumer appeared; Q2)
        - [ ] D5 ★ Separate backlog-archaeology session after new-intake stabilizes
      - BLOCKER: none. Tripwire (ops safeguard, not gate rule): D4 escalates to operator freeze/proceed decision if code-Moderator not materially planned within 2 operational council cycles from sess-v3-opening-consilium.

- [ ] Selector & Documenter strategy action items (from council `sess-selector-documenter-implementation-strategy`, archived; decisions: Selector validated via AI agents first — code deferred; shared format library NOT now, spec-first read-side interface OK):
    - [x] A2 Selector telemetry counters (tokens_used/files_read/audits_written/manifest_sha256_verified) in fallback skill wrapper — pending scheduling.
    - [x] A3 Selector guarantee markers [MACHINE ENFORCED]/[PROSE POLICY]/[LLM SELF-MONITORED] + Guarantees matrix section (via Documenter) — done 2026-11-30 (spec 0.8.0 + skill/roles/subagent synced).
    - [x] A4 register BLG candidate: machine-enforced guarantee contract for non-fallback runtime — done 2026-11-30 (registered as BLG-sess-sel-3 via council sess-selector-guarantee-contract, extract tool + annotation, operator APPROVE 1).
    - [x] A5 library interface spec (read-side, format-only, versioned API, no code) — done 2026-11-30 (spec `document-format-library` 0.1.0 draft; internal-only + dev-only; selector 0.8.0→0.9.0 cross-ref; interface deferred-behind-A1 for code impl A6).
    - [ ] A1 validation councils ≥3 (BLG-sess-selector-evidence) — piggyback scheme (operator 2026-11-30): validation rides real consiliums that run anyway; Selector writes per-call telemetry audit (`## Telemetry`: tokens_used/files_read/audits_written/manifest_sha256_verified) on each, orchestrator records evidence after each. Stopping criterion (consensus sess-selector-documenter-implementation-strategy): 0 fabricated-fact/wrong-source, no unresolved medium+ backlog findings over last 2 sessions, 3rd = stress-test. Slots:
        - [x] V1 — Opening v3 consilium (Mode A, engine v2.0.0@0229e50); normal load — done 2026-12-01 (consensus `sess-v3-opening-consilium`; evidence ledger BLG-sess-v3--4; PASS-with-defect: 1 fabricated manifest_sha256 field in selector audit SEL-V1-001, wrong-source=0; hash-fabrication guard required before/during V2).
        - [x] V2 — first fresh dogfood on v3 draft (Mode B, engine draft@3f1fa67); normal load — done 2026-12-01 (consensus `sess-v3-dogfood-v2`; evidence ledger BLG-sess-v3--4; PASS-with-defect: 2 selector calls, telemetry honest, fabricated-facts=0 (stop-criterion pass, hash-guard PASS — both hashes verbatim from sha256sum), wrong-source=1 (SEL-V2-001 F14 non-existent source path, detected post-call, honest audit note); budgets within 8K/40; Starter Ritual first live run PASS (PRE-FLIGHT ok, wal-vs-guard clean for session dir, legacy 24-medium background unchanged); R4 contract change-commit 1c797ed approved+landed).
        - [x] Defect-cause remediation after V2: both guards promoted from kickoff-only prose to permanent contracts (operator approve 2026-12-01) — hash-fabrication guard (V1 cause) + citation-verification guard (V2 cause: cite only paths opened this call, files_read = actually opened, scope honored) in `.opencode/agents/selector.md` rules 8–9 and `.agents/skills/selector/SKILL.md` §Integrity and Audit Artifact; V1/V2 evidence annotations remain unmodified (OP-3). Note for V3 verdict: literal A1 stop-criterion (0 fabricated/wrong-source over last 2 sessions) not retroactively satisfiable — operator decision at V3 launch: measure 0 NEW defects on V3 itself, or run an intermediate clean session.
        - [ ] V3 — stress-test session (deep queries + reveal_code=True) for cost range; only fabricated session.
        - [ ] After V3: PASS → lift A6 code block, record outcome in BLG-sess-selector-evidence; FAIL → defects into BLG-sess-selector-evidence, re-run, no code.
    - BLOCKER: none (A6/A7/A8 evidence-gated behind A1).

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
2026-11-30: Dogfood fix-list remainder (L31 manifest enrichment DEFER + medium/low classes + operator-deferred + open questions) — NOT to be worked off; superseded by fresh dogfood sessions to re-verify operation on the v3 draft. Source `dogfood-findings-fix-list.md` retired to git history; matching backlog entries purged 2026-11-30 (resolved doc-1/4/5/6 + un-worked doc-2/3/7/8 + fix-3; history in git and consensus docs).
2026-11-30: v3 cycle setup — branch v3-dev from master + v2-dev frozen as evidence; anchors v2-stable/v2-latest=0229e50 (v2.0.0) + v3-pre-dev=master HEAD; draft/ seeded from fallback/ (banners, index 2.1.0-draft, threshold 0.9.0-draft, seed commit 51df205); AGENTS.md §1.8 v3 dev-router 3.5.0→3.6.0 (Mode A dev-engine / Mode B dev-dogfood); Mode A engine .engine/v2-latest materialized (engine-sync + engine-links OK); forward-port clean at cycle start
