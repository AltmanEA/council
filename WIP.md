# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## v3 phase sequencing — dogfood windows → gate → code

- [ ] Phase 1 — dogfood window series, backlog clearance on pinned engine (Mode B, AGENTS.md §1.8; окна по образцу `rehearsal-plan.md` П.6: freeze-тег → 3–5 completed-сессий на едином пине; substantive правки `draft/` — коммитами между окнами с перезапином):
  - [ ] До старта окна — операторские решения: done-критерий «backlog очищен» (все открытые items закрыты или осознанный defer) + класс «критичной проблемы» как стоп-условия перехода к коду (кандидат: дефекты, обесценивающие сессию — arbiter rules 3/4 — и открытые находки класса high); ограничитель: максимум 2–3 окна, остаток — в осознанный defer
  - [ ] Отработка backlog задачи `v3 development cycle` в окнах (D1, D5, BLG-sess-v3--5, wal-vs-inventory)
  - [ ] D4 code-Moderator / Layer-2 adapter — операторское решение (freeze/proceed) до эскалации трипвайра (≤2 council-цикла от sess-v3-opening-consilium)
- [ ] Phase 2 — финальный freeze + gate-окно: новый `draft-freeze-<N>` на пине после очистки + gate-сессия арбитра (`arbiter-gate-rules.md`); `GATE VERDICT: PASS` = проверка «критичных проблем не выявлено»; исполнение `switch-over-procedure.md` — отдельное операторское расписание, не блокер фазы кода
  - BLOCKER: none.

## Selector & Documenter code implementation

depends-on: v3 phase sequencing — dogfood windows → gate → code (Phase 2 gate PASS)

- [ ] Implement Selector and Documenter in code (AI-agent validation complete: A1 V1–V3 PASS, evidence ledger BLG-sess-v3--4, A6 code block lifted 2026-12-01; run as separate implementation cycles via the implementation skill). Normative inputs: `docs/spec/selector/index.md`, `docs/spec/documenter-service/index.md` + `impl-guide.md`, `docs/spec/document-format-library/` (read-side interface, 0.1.0-draft):
  - [ ] Contract inventory: extract implementable requirements from the three specs above (Selector guarantees matrix in `.agents/skills/selector/` + `.opencode/agents/selector.md` rules 8–9; Documenter audit contract) into an implementation backlog
  - [ ] Selector code: Layer 2 default (facts + references, `reveal_code=True`), Layer 1 opt-out (index-only), telemetry counters (tokens_used/files_read/audits_written/manifest_sha256_verified), hash-fabrication + citation-verification guards enforced in code
  - [ ] Selector deterministic verification tooling under `tools/` (prose contract in `tools/README.md` in the same commit)
  - [ ] Documenter code: audit engine per `docs/spec/documenter-service/index.md` §audit contract (extend `tools/check_all.py` inventory accordingly)
  - [ ] Shared format library — consumer-gated (consensus sess-selector-documenter-implementation-strategy: NOT now; start only when Selector/Documenter code gives it a real consumer)
  - [ ] Integration: switch skill wrapper to the code implementation; `fallback/` stays frozen (AGENTS.md §1.5)
  - BLOCKER: none.

## v3 development cycle

- [ ] v3 development cycle (AGENTS.md §1.8; Mode A `dev-engine` / Mode B `dev-dogfood`; gate windows per `rehearsal-plan.md` + `arbiter-gate-rules.md`):
  - [ ] D1 swi-3 core + BLG-sess-fix-4: re-verify via fresh v3-draft dogfood post-V3 ("defer, do-not-close")
  - [ ] D4 code-Moderator / Layer-2 adapter — consumer-gated DEFER (tripwire: escalates to operator freeze/proceed if not materially planned within 2 operational council cycles from sess-v3-opening-consilium)
  - [ ] D5 separate backlog-archaeology session after new-intake stabilizes
  - [ ] BLG-sess-v3--5 — docs retrieval-efficiency cleanup (promotion 1/3 from sess-v3-dogfood-v3)
  - [ ] Advisory wal-vs-inventory tooling (deferred from R2 sess-v3-r2-crash-resume; separate changeset)
  - BLOCKER: none.

## Review 2026-12-02 findings

Discovered during agent review of project state (WIP + backlog + audit + code):

- [x] **Bug `check_all.py` `guide-stale` message** — variable `ver` captured the last manifest entry's version (0.3.0) instead of the referenced spec's version. Fixed: derive `spec_ver` from `specs[spec_id]` tuple.
- [x] **6 real `guide-stale` items** — getting-started/operator-workflow/troubleshooting/version-workflow pinned outdated `spec_refs` versions (protocol-core 0.13.0→0.13.1, documentation-rules 0.12.0→0.15.0). Landed via Documentation Worker (operator approve `обновление spec_refs в 6 guides`); manifest regenerated.
- [x] **ca3-skipguard** — `sess-v3-sel-2-markers/task-brief.md` retro-annotated `ca3_skipped: true` + `ca3_skip_reason: operator` (operator-decided lightweight single-round protocol, clarifications via Post-Council Clarifications; enum `economy` not a valid value — BLG-sess-doc-1).
- [x] **Dead test import** — `tests/archive/test_translation_status_ai_review.py`: `WORKTREE` was `dirname×2` (resolved to `tests/` after relocation, one level too shallow); fixed to `dirname×3` (repo root) + added `tools/archive/` to `sys.path` (module retired there). Test passes again.
- [x] **Archived `check_drift` tests fail on collection** — moved to `## Debt cleanup — post-Stage A remediation` task #1 (test suite repair). Same root cause as A4: `dirname×2` WORKTREE stale path after `tests/` relocation + retired module in `tools/archive/`.

## Debt cleanup — post-Stage A remediation

depends-on: Review 2026-12-02 findings (Stage A complete)

Technical debt and audit-noise items remaining after the 2026-12-02 review Stage A closure. Each item is self-contained; normative inputs are listed so the task can be executed without reference to this session.

- [x] 1. **Test suite repair — fix pre-existing pytest failures (including archived check_drift tests)** — DONE (consensus sess-v3-debt-tests, operator approve 4-part packet; see 2026-12-02 Archived)

- [x] 2. **BLG-sess-v3--5 — remove dead metadata from Selector runtime** — DONE (consensus sess-v3-debt-sel5, operator approve packet D1–D5, gate DISMISS:1; see 2026-12-02 Archived). Fact-check falsified the finding's primary locus (runtime clean); actual scope closed: docmeta `has_translation` removed + surgical archive tolerance, dead `description` branches removed in runtime+layer2, `discoverable` re-derived from title+path, prose contracts synced. BLG-sess-v3--5 → resolved with locus-falsified annotation. Acceptance achieved: check_all 86→86 findings (unknown-key=0), full test suite green (965), live selector yields real discoverable values.

- [x] 3. **BLG-sess-fix-4 — mechanical brief-header sanity check rule** — DONE (rule group `brief-header` landed via implementation cycle, 3 iterations, consensus sess-v3-debt-fix4 decisions: narrow scope, strict per-file exempt, header-only extraction, warn-low; acceptance met — live 5 known defects, 0 legacy noise, 21 unit tests green, tools/README prose same commit §1.7; BLG-sess-fix-4 → resolved, tripwire closed; see 2026-12-02 Archived)
  - **Problem:** Task briefs carry no early mechanical validation of Provenance/session-header *forms*. Malformed pins (alias `v2-latest@…`, placeholder `draft@9662fb7`), non-canonical `MODE:` on dogfood/gate briefs, and analyzer↔Classification divergence are caught only at arbiter verdict time or via manual review.
  - **Scope (corrected per consensus sess-v3-debt-fix4 — original formulation exceeded the template: `engine:`/`arbiter:` are NOT presence-required for non-gate briefs; template owns optionality):** Add advisory rule group `brief-header` to `check_all.py`. Target: `sessions/*/task-brief*.md` with Provenance anchor; exempt-before-parse (headerless legacy briefs not scanned; evasion accepted under OP-3, code-Moderator deferred). Header-only extraction (prose pin mentions must not match). Checks: pin-form validity at presence (`semver@sha`/`draft@sha` 7+ hex; `_KNOWN_PIN_ALIASES` module-level set + placeholder `draft@9662fb7`, distinct sub-predicates); canonical `MODE:` on dogfood/gate; unrecognized `mode:` value → warn-low (operator decision 2026-12-02); analyzer_enabled↔Classification consistency (Complex+false undocumented → medium, Moderate+false → low, legacy exempt). Ceiling medium, never-gating.
  - **Acceptance criterion:** `check_all.py --rule brief-header` crash-free with exactly 5 findings on live corpus (sess-v3-debt-sel5 alias; sess-gate-1/2/3 + sess-rehearsal-1 placeholder), 0 on 41 headerless legacy briefs; tools/README §Rule coverage row + expected-corpus note in the same commit (§1.7). Full plan: `sessions/sess-v3-debt-fix4/consensus-doc.md` (SUBJ-004 implementation invariants).
  - **Next:** implementation-skill code cycle (tripwire BLG-sess-fix-4 closes at that land); README expected-corpus wording finalizes at code-packet approve.

- [x] 4. **wal-vs-guard legacy sessions — bulk annotation or exemption** — DONE (consensus sess-v3-debt-wal4, operator approve full packet; variant **(d) lifecycle-релокация**, 3/4 agree + HCD reservation. See 2026-12-02 Archived)
  - **Resolution:** 24 legacy session dirs moved `sessions/` → `archive/sessions/` (23 `git mv` + 1 merge into existing archive dir for `sess-telemetry-distribution-2026-11-22`). Guard scans only `sessions/` (`_brief_files_under_sessions`); `check_wal_vs_guard` predicate **unchanged** (strict for all live sessions). Relocation implements engine §Session workspace lifecycle. `check_all.py --rule wal-vs-guard` → 0 findings.
  - **FALSIFIED (a)** (was: bulk-create `wal.jsonl` with `type: pre-r3-annotation`): does NOT reach acceptance — predicate requires a `transition: starter-ritual, status: pre|post` pair; a `type:` record is off-schema and silently dropped by `_parse_wal_lines` (check_all.py L2252–2266). Only workaround = retro-synthesize pre/post = **fabrication of a guard trace** (forbidden, precedent hash-fabrication BLG-sess-v3--4). Rejected live option.
  - Rejected alternatives: (b1) marker-file `.pre-r3-exempt` — fabrication vector (create file → guard bypassed); (b2) git-cutoff — new git-dep failure mode in `check_all.py`; (c) accept-as-is — 24/90 medium (~27%) drowns the silent-skip signal.
  - Side-effect (fixed same changeset): 3 provenance-column paths in `docs/spec/planned-architecture/decisions/index.md` ADR-015/016/017 pointed at `sessions/<legacy>/consensus-doc.md`; rewritten to `archive/sessions/…`. link-integrity guard checks only `docs/...` tokens → `sessions/` paths not auto-flagged; manual fix.
  - **wal-vs-inventory item (was line ~35):** `superseded` by (d) — after relocation, inventory (`sessions/`) ≡ guard scan-target; separate inventory tooling redundant.

- [x] 5. **Backlog hygiene — close superseded / demonstrated items** — DONE (consensus sess-v3-debt-blhg Mode A dev-engine v2.0.0@0229e50, 4/4 support, operator approve changeset D-1..D-4; BLG-sess-v3--1 → superseded (superseded_by: opening-consilium + R1–R4 serial windows, 5 сессий-носителей перечислены); BLG-sess-v3--6 → resolved + reopen_criteria + deferral_expires 2027-03-02 + self-applicable annotation; promotion gate 1/0 DISMISS; governance-route = orchestrator bullet-edit precedent d1d467e; see 2026-12-02 Archived)
  - **Items to process:**
    - `BLG-sess-v3--1` (high): "Four finding-classes overload solo operator at intake" — mitigated by the R1–R4 zone split introduced in `sess-v3-opening-consilium` (operator now breaks large intakes into serial focused windows). Proposed: close as `superseded` by process change, link to `sess-v3-opening-consilium/consensus-doc.md`.
    - `BLG-sess-v3--6` (high): "Resolved-status without chained linked entries creates phantom progress" — closure convention demonstrated via `BLG-sess-sel-1` (resolved with explicit `reopen_criteria`/`deferral_expires`) and `BLG-sess-sel-2` (left open with clear criteria). Proposed: close as `resolved` after annotating convention application.
  - **Normative inputs:** `backlog/project-backlog.md` (entry schema, status enum `open|deferred|resolved|superseded`, annotation format), `docs/spec/service-contract/index.md` §Action Item (lifecycle), consensus `sess-v3-sel-1-closure` §closure convention.
  - **Acceptance criterion:** Both entries carry updated `status` + `annotation` referencing the session/convention that resolved them; `check_all.py --rule backlog-schema` remains clean.

- [ ] 6. **Low-severity cross-ref noise — disambiguate or accept as structural**
  - **Problem:** ~50 low findings from `ambiguous-section-reference` and `unresolved-reference` (numeric §refs in guides; §Name tokens like `SessionManifest`, `Core Principles`, `Phase 5 Extension` matching multiple documents).
  - **Normative inputs:** `docs/spec/documentation-rules/index.md` §7 (cross-reference conventions), §7.9 (link/sibling path forms), `docs/spec/glossary/index.md` (term definitions). These are structural byproducts of Spec+Guide split and shared terminology.
  - **Decision required (operator):** (a) accept as permanent structural noise and document the decision, or (b) batch-disambiguate top-frequency tokens by adding explicit file bindings in prose (e.g. `§SessionManifest in documentation-rules` instead of bare `§SessionManifest`).
  - **Acceptance criterion:** Operator decision recorded in this task's annotation. If (b), single atomic prose-only commit with no heading text changes (to avoid breaking other references).

- [ ] 7. **Advisory backlog predicates — `superseded ⇒ superseded_by` + annotation-date-format** (deferred from consensus sess-v3-debt-blhg D-4; Maximum simplicity: defer until ≥2 successful `superseded` samples exist)
  - **Problem:** `backlog-schema` (check_all.py) validates status/severity enums + required fields + hash format, but does NOT check `superseded` carries a `superseded_by:` reference, nor that `annotation:` dates follow ISO 8601. Manual bullet-edit (canonical status-patch route, precedent commit d1d467e) leaves an unguarded surface for `superseded`-without-provenance and malformed annotation dates.
  - **Scope (unanimous role verdict):** add advisory `backlog-schema` sub-predicates — `superseded ⇒ superseded_by present` (medium, never-gating) + `annotation-date-format` (warn-low, ISO `YYYY-MM-DD`). Stub-then-activate precedent: `guarantee-marker` (BLG-sess-sel-1). Frozen-set pattern precedent `_KNOWN_PIN_ALIASES` applies.
  - **Acceptance criterion:** `check_all.py --rule backlog-schema` flags any `superseded` entry lacking `superseded_by` and any `annotation` with non-ISO date; current corpus (BLG-sess-v3--1 now superseded WITH superseded_by) stays clean; tools/README §Rule coverage row updated in same commit (§1.7).
  - **Next:** implementation-skill code cycle when sample threshold met.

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
2026-11-30: Dogfood fix-list remainder (L31 manifest enrichment DEFER + medium/low classes + operator-deferred + open questions) — NOT to be worked off; superseded by fresh dogfood sessions to re-verify operation on the v3 draft. Source `dogfood-findings-fix-list.md` retired to git history; matching backlog entries purged 2026-11-30 (resolved doc-1/4/5/6 + un-worked doc-2/3/7/8 + fix-3; history in git and consensus docs).
2026-11-30: v3 cycle setup — branch v3-dev from master + v2-dev frozen as evidence; anchors v2-stable/v2-latest=0229e50 (v2.0.0) + v3-pre-dev=master HEAD; draft/ seeded from fallback/ (banners, index 2.1.0-draft, threshold 0.9.0-draft, seed commit 51df205); AGENTS.md §1.8 v3 dev-router 3.5.0→3.6.0 (Mode A dev-engine / Mode B dev-dogfood); Mode A engine .engine/v2-latest materialized (engine-sync + engine-links OK); forward-port clean at cycle start
2026-12-01: V3 stress-test dogfood consilium (consensus sess-v3-dogfood-v3; engine draft@1c797ed — Selector A1 validation PASS, A6 code block lifted; D2 L31 manifest enrichment deleted; first live R4 cost-baseline close)
2026-12-01: v3 opening consilium + GATE zone R1–R4 complete (consensus sess-v3-opening-consilium, sess-v3-r1-skeleton-fix, sess-v3-r2-crash-resume, sess-v3-r3-guard-rails, sess-v3-dogfood-v2; R3 advisory REC-4 wal-vs-guard shipped via implementation cycle; D3 swi-2 closed by R1; two-zone roadmap retired in plan cleanup)
2026-12-01: Selector AI-agent validation A1 — V1/V2/V3 chain PASS (evidence ledger BLG-sess-v3--4; defect remediation: hash-fabrication + citation-verification guards made permanent in selector agent rules 8–9 + SKILL.md §Integrity)
2026-12-01: Selector strategy action items A2–A5 complete (wrapper telemetry counters, guarantee markers A3, BLG-sess-sel-3 registered, document-format-library 0.1.0-draft read-side interface spec)
2026-12-02: Dogfood council BLG-sess-sel-1 closure criteria (consensus sess-v3-sel-1-closure; changeset A landed — documentation-rules §7.10 guarantee-marking canon + selector matrix cross-ref + guarantee-marker stub rule registered in check_all.py with tools/README contract + backlog sel-1→deferred/reopen_criteria/+90d, sel-2/sel-3/swi-3 chained; new BLG-sess-v3--6 closure-convention. Changeset B (output-surface markers, checker predicate) deferred to BLG-sess-sel-2 consumer)
2026-12-02: Dogfood council Changeset B — first live-marker dogfood (consensus sess-v3-sel-2-markers, operator approve packet B, Q1=A/Q2=A/Q3=A; consumer-event per Q2=C = this session's selector-SEL-SEL2-001.md audit with live (PP)/(LS) markers → BLG-sess-sel-1 resolved; §7.10 markers on three surfaces PRE-FLIGHT/WAL-actionability/audit template; guarantee-marker predicate ACTIVATED presence-only + fallback (ME) guard Q2=A; glossary term Guarantee Enforceability Class; pre-defer retroactive annotations; sel-2/sel-3/swi-3 links discharged, remain open; documentation-rules 0.15.0, glossary 0.29.0)
2026-12-02: Debt task #2 BLG-sess-v3--5 dead-metadata cleanup (consensus sess-v3-debt-sel5 Mode A dev-engine v2.0.0@0229e50, 4/4 agree, operator approve D1–D5 + CA-3 5/5 Q1=c/Q2=a/Q3=a/Q4=b/Q5=WIP + gate DISMISS:1; primary locus falsified by fact-check — runtime чист, дефект был в docmeta.KNOWN_KEYS + prose; closed: docmeta has_translation removed + surgical ARCHIVE_LEGACY_KEYS tolerance under unified ARCHIVE_PREFIXES (incl. docs/archive/ ru-legacy), dead description branches removed from rank() in runtime+layer2, discoverable re-derived from title+path, SKILL.md/roles prose synced §1.7, fixture cleaned; 5 new docmeta tests; acceptance 86→86 findings unknown-key=0, 965 passed, live discoverable real values)
2026-12-02: Debt task #3 brief-header rule implementation (implementation cycle impl-run-2026-12-02T08-10-1, 3 iterations: iter1 spec over-checks fixed — pin: freeze-tag + fallback mode whitelisted; iter2 diff-review rejected merge — repo-level any_provenance prose-fallback hack removed, T13 anti-hack regression; iter3 strict per-file exempt restored; rule group brief-header in check_all.py + tools/README prose + 21 tests; acceptance: live exactly 5 known defects, 0 legacy noise, full suite 991 OK, audit 85→90 = +5 by design; BLG-sess-fix-4 resolved, tripwire closed; per consensus sess-v3-debt-fix4 operator approve + warn-low)
2026-12-02: Debt task #1 test suite repair (consensus sess-v3-debt-tests Mode A dev-engine v2.0.0@0229e50, 4/4 agree, operator approve all-4 + Q1=X + Q2=yes; D-A install.sh phantom fallback entry removed + fixture synced to real dist composition; D-B split-assertion high-awareness + scoped --rule link-integrity guard, task #4 decoupled; D-C tearDown self.tmp[0] fix + archive check_drift tests deleted per ADR-014; dist README/RUNBOOK conditional-fallback prose synced; acceptance: 956 passed / 0 failed, archive clean collection; AI-6 --rule test-class scope convention DISMISSED at promotion gate (operator DISMISS: 6))
2026-12-02: Debt task #4 wal-vs-guard legacy sessions (consensus sess-v3-debt-wal4 Mode A dev-engine v2.0.0@0229e50, 3/4 agree + HCD reservation, operator approve full packet; variant (d) lifecycle-релокация — 24 legacy dirs git mv sessions/→archive/sessions/ (23 mv + 1 merge), predicate check_wal_vs_guard unchanged, implements engine §Session workspace lifecycle; (a) falsified (bulk-create wal.jsonl = trace fabrication), b1/b2/c rejected; 3 ADR-015/016/017 provenance paths sessions/→archive/sessions/ via Documentation Worker (planned-architecture-decisions 0.18.0→0.18.1); wal-vs-inventory item superseded; acceptance: wal-vs-guard 24→0, total audit 90→66, brief-header 5 unchanged, full suite green)
2026-12-02: Debt task #5 backlog hygiene (consensus sess-v3-debt-blhg Mode A dev-engine v2.0.0@0229e50, 4/4 support, 1 discussion round, operator approve changeset D-1..D-4; BLG-sess-v3--1 → superseded [superseded_by: opening-consilium + R1–R4 serial windows, 5 сессий-носителей]; BLG-sess-v3--6 → resolved + reopen_criteria + deferral_expires 2027-03-02 + self-applicable annotation + convention checklist; --6 resolved-not-deferred unanimous after Round 1 (deferred обратный phantom progress); governance-route = orchestrator bullet-edit (extract tool append-only) precedent d1d467e; promotion gate 1 mark DISMISS:1 → 0 retained; debt-task #7 registered: advisory backlog predicates superseded⇒superseded_by + annotation-date-format)