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

- [ ] 1. **Test suite repair — fix pre-existing pytest failures (including archived check_drift tests)**
  - **Problem:** `pytest tests/ --ignore=tests/archive` reports 20 failures in `test_install_hooks.py`, `test_collect_telemetry.py`, `test_link_integrity.py`. Separately, `pytest tests/archive/` reveals failures in `test_check_drift*.py` (the A4 `ModuleNotFoundError` masked these). All failures are pre-existing and unrelated to Stage A.
  - **Root causes to investigate:**
    - `test_install_hooks.py` — `tearDown` sets `self.tmp` as a tuple (likely `os.path.split()` or `path.dirname()` misuse) causing `shutil.rmtree` to fail with `TypeError: lstat: path should be string, bytes or os.PathLike, not tuple`.
    - `test_collect_telemetry.py` — `InstallEnableTelemetry` / `InstallNoTelemetry` fail (diff is 8855 chars; run `pytest -v` to inspect exact mismatch).
    - `test_link_integrity.py::TestLiveCorpus::test_full_scan_baseline_unchanged` — stored baseline snapshot drifts from current corpus after spec/guide version updates in Stage A. Likely requires snapshot regeneration or narrowed assertion scope.
    - `tests/archive/test_check_drift*.py` — same stale `WORKTREE` path bug as A4 (`dirname×2` instead of `dirname×3` after `tests/` relocation in 2026-11-28 cleanup), plus retired `tools/check_drift.py` now living in `tools/archive/`.
  - **Normative inputs:** `tools/README.md` §Installation (hook contract), `tests/test_install_hooks.py` (fixture source), `tests/test_link_integrity.py` (baseline mechanism), `tools/archive/check_drift.py` (retired module contract, ADR-014 history).
  - **Acceptance criterion:** `pytest tests/ --ignore=tests/archive` → zero failed. `pytest tests/archive/` → zero `ModuleNotFoundError` / import failures (behavioral assertions on retired logic may legitimately fail if the module API changed; goal is clean collection and no infra crashes).

- [ ] 2. **BLG-sess-v3--5 — remove dead metadata from Selector runtime**
  - **Problem:** The Selector's runtime `KNOWN_KEYS` still lists `has_translation`, but the manifest schema no longer carries this field (Spec+Guide migration retired all EN↔RU translation/parity machinery on 2026-11-27 per consensus `sess-doc-redesign-spec-guide`). Legacy `desc` / `description` scoring dead code may also remain in `rank()`.
  - **Normative inputs:** `docs/spec/selector/index.md` §Guarantees matrix (manifest field contract), `docs/spec/document-format-library/index.md` §read-side interface (current manifest schema), `.agents/skills/selector/runtime/selector_runtime.py` (source code). Consensus: `sess-v3-dogfood-v3` finding (ops-engineer, promotion 1/3).
  - **Expected changes:** Remove `has_translation` from `KNOWN_KEYS`; prune `desc`-related dead code from `rank()` / scoring if present; verify audit artifact format and manifest parse remain stable.
  - **Acceptance criterion:** `check_all.py` clean post-change; `skill("selector")` invocation loads manifest without error; no new findings introduced.

- [ ] 3. **BLG-sess-fix-4 — mechanical brief-header sanity check rule**
  - **Problem:** Task briefs carry no early mechanical validation for required Provenance/session-header fields. Inconsistencies (missing `engine:` / `arbiter:` pins, malformed `MODE:`, `enable_clarification_pass` declaration without supporting trace) are caught only at arbiter verdict time or via manual review.
  - **Normative inputs:** `arbiter-gate-rules.md` rule 2 (pin & MODE requirements, two-pin contract), `draft/session-task-brief-template.md` (canonical header schema), `docs/spec/documentation-rules/index.md` §5 (workflow/approval surface), `tools/check_all.py` existing rule patterns (`ca3-skipguard`, `backlog-schema`), consensus `sess-fix-brief-provenance`.
  - **Scope:** Add advisory rule group `brief-header` to `check_all.py`. Target: `sessions/*/task-brief.md` + `task-brief-amended.md`. Checks: presence of `engine:` and `arbiter:` when `mode:` implies dogfood/dev-dogfood; canonical `MODE:` form; `enable_clarification_pass` consistency with `ca3-clarify.jsonl` / `ca3_skipped` documentation. Severity ceiling: medium. Never gating (commit audit as primary error control).
  - **Acceptance criterion:** `check_all.py --rule brief-header` runs without crash; findings match known historical defects; prose contract updated in `tools/README.md` §Rule coverage table.

- [ ] 4. **wal-vs-guard legacy sessions — bulk annotation or exemption**
  - **Problem:** `check_all.py` emits 24 medium `wal-vs-guard` findings for sessions predating the R3 Starter Ritual guard (REC-4). These sessions never created `wal.jsonl` because the WAL atomicity contract (`two-entry WAL`, `pre/post starter-ritual pair`) did not exist at their runtime.
  - **Normative inputs:** `draft/index.md` §WAL/Atomicity (crash-resume contract, introduced in `sess-v3-r2-crash-resume`, commit `5b23e03`), `rehearsal-plan.md` (session lifecycle), consensus `sess-v3-r3-guard-rails` (REC-4 advisory), `backlog/project-backlog.md` (advisory wal-vs-inventory item).
  - **Decision required (operator):** (a) bulk-create minimal `wal.jsonl` for each legacy session with a `type: pre-r3-annotation` entry, or (b) add an exemption predicate to `wal-vs-guard` (e.g. session directory predates a known cutoff commit or carries a `.pre-r3-exempt` marker file).
  - **Acceptance criterion:** After chosen method, `check_all.py --rule wal-vs-guard` reports only actionable findings on post-R3 sessions; legacy noise eliminated.

- [ ] 5. **Backlog hygiene — close superseded / demonstrated items**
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
