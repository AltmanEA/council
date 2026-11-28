# WIP

Current work state of this workspace (see AGENTS.md §1.9). Operational state
only — requirements and specifications live in `docs/`.

## v2 Implementation Tasks

- [ ] Dogfood test-run series «сбор находок» (operator decision 2026-11-27; collection mode, one engine draft@808d5bb / tag draft-rehearsal-1; no doc/tools/backlog-manual edits during series, analysis + fix plan after):
    - [x] Run 2 — sess-doc-council-conduct-audit: council-conduct docs audit (engine + protocol-core/scenario/service-contract/execution-runtime; no service modules). Full protocol: analyzer (3 extended, roster override ≤5), CA-3 (5 answers), 6 roles, 1 round, conditionally resolved; Post-Council round (Q1: redesign complexity thresholds — line-count criterion rejected; Q2=A path policy; Q3=A base-roles table) + learning round. Backlog: BLG-sess-doc-4/5. Conflicts SUBJ-006/004 severities carried to fix plan. Procedural findings: subagents must launch with configured model (operator correction); Phase 2 prompts omitted Project-Wide capture-marking (orchestrator deviation, recorded). Artifacts in `sessions/sess-doc-council-conduct-audit/`.
    - [x] Run 3 — sess-doc-retrieval-efficiency: documentation-structure optimization for minimal agent retrieval (read-cost audit). Full protocol: analyzer (4 extended recommended; operator cut to 3 → roster 6), CA-3 (5 questions, 5 answers Q1=A/Q2=A/Q3=B/Q4=A/Q5=A), 6 roles, 2 rounds (R1 full + R2 targeted ×2 joint notes), conditionally resolved → Resolved (clarifications exhausted); Post-Council Q1–Q3 all DISMISS. Gate: 5 marks, 3 retained (F1 critical approve, F2 high approve, F3 high defer; F4 cap-cut, F5 dismiss). Backlog: BLG-sess-doc-6/7/8. Convergences: manifest = path-resolver not index; minimal enrichment package (summary + mechanical content_hash + auto guide_ref), task_types deferred on evidence; verify-and-signal replaces all gating proposals (never-gating held); router block in AGENTS.md (no new artifact); paired doctrine consolidation (documenter-service §Principles canonical). Unique: 4-way doctrine duplication ~1200 line-copies; verified manifest 2-cycle operator-ingress↔execution-runtime; ghost fallback/index.md refs (10 files, 5 live). Residual IRE×DM field-naming dispute → DISMISS to fix plan. Artifacts in `sessions/sess-doc-retrieval-efficiency/`.
    - [ ] Fix plan (A-1..A-10 from run 1 + findings of run 2 + SUBJ-006/004 severity verdicts + complexity-threshold redesign + run 3 retrieval-findings: enrichment wave, verify-and-signal, router block, doctrine consolidation, ghost-ref annotation, fragmentation measurement, field-naming decisions) — **deferred until series completes** (analysis after runs).
      - [x] #1 CA-3 trace schema divergence (BLG-sess-doc-5) — FIXED via council `sess-fix-ca3-trace-schema` (dev-engine v0.6.1@ab9ae1f, 4/4 agree): single-file model, step 6 → `ca3-clarify.jsonl` only; protocol-core 0.13.0 (CA-3 exception + Observability de-claim), service-contract 0.10.0 (gap-validation de-claim, configuration_source decoupled); guide pins updated; premise-shift: none (CA-3 absent in v1). Deferred follow-ups raised as project-wide candidates (crash-corruption rule; generic ca-run.jsonl fate; run-2 duplicate sequence_id) — pending promotion verb block.
    - BLOCKER: none.

- [ ] Dogfood council: Documenter documentation consistency & completeness (consensus sess-doc-documenter-consistency-v2; supersedes invalid v1):
    - [x] v1 invalidation + procedural findings migrated (CA-3 skip-guard trust; analyzer enforcement) → backlog.
    - [x] Pre-Phase 0 analyzer (2 extended roles accepted) + CA-3 pass (5 questions, 4 answers) — full protocol chain per engine draft@808d5bb.
    - [x] Phase 2–5: 6 roles, 1 discussion round, conditionally resolved; operator Q1=A (card canonical impl-guide), Q2=A (vendor chain DELETE), Q3=A (README canonical inventory); learning round 1 complete, no contradictions.
    - [x] Backlog patch via extract tool: BLG-sess-doc-1..3 (CA-3 validation gap, analyzer enforcement gap, claim-vs-truth checker).
    - [ ] Execution of fix plan A-1..A-10 — **deferred by operator** (2026-11-27): no doc edits during the multi-run series on one engine (draft@808d5bb); backlog + documentation findings are collected across runs, analysis and fixes come after the series (A-1 vendor DELETE spans tools/ incl. check_all.py docstring co-deletion).
    - BLOCKER: none.

- [x] Implementation of Pre-Council Grill (Hybrid A+) (consensus sess-pre-council-grill-impl):
    - [x] `protocol-core`: CA-3 contract detail (ca3-clarify.jsonl records, brief_snapshot_hash, ACCEPT/ABORT failure gate, framing).
    - [x] `service-contract`: Ca3ClarifyRecord; manifest `pre_phase_0`, `clari_pass_skipped`, `skip_reason`, brief archive layout.
    - [x] `execution-runtime`: pre-1 clarification gate, artifact assembly order, crash-resume rules.
    - [x] `draft/index.md` + `draft/session-task-brief-template.md`: fallback Hybrid Grill procedure + `enable_clarification_pass` field.
    - [x] `planned-architecture/layer-1.md` CA-3 propagation; glossary term `Role Signal` (0.28.0).
    - BLOCKER: none; deferred — `preceding_consensus_sha256` session-lineage binding (candidate dedicated session).

- [x] Implementation of Post-Council Clarifications (Clarification Round, consensus sess-post-council-questionnaire-v2; supersedes v1 B-hybrid):
    - [x] `protocol-core`: Clarification Round as Phase 5 extension (materiality, flow steps 1–6, contradiction rule, DISMISS).
    - [x] `service-contract`: `material_questions` (RoleReview); `post_consensus_questions` + `consensus_hash` (ConsensusVerdict); `supplement_rounds_used/max` (≤2), `learning_complete`, `questionnaire_version` (SessionManifest); codes `VAL.supplement_scope_widened`, `VAL.amendment_contradiction`, `notice.contradiction_unresolved`.
    - [x] `operator-ingress`: clarification delivery/resolution path (non-escalation).
    - [x] `draft/` templates: fallback layout (task-brief-amended.md, answers.md, learning-round-<role>.md), checklist format, status lines, delta one-pager, exhaustion note copy.
    - [x] Glossary term `Clarification Round` added (v0.27.0, operator-approved 2026-11-26), distinguished from Task Clarifier (CA-3).


- [x] Implementation of Out-of-Scope Findings Channel (consensus sess-out-of-scope-findings-channel):
    - [x] `service-contract` 0.9.0: Action Item `scope: enum(task,project)` (default task) + provenance fields (`origin_session`, `origin_role`, `origin_review_id`, `justification_hash`); `Consensus Document Structure` (two-zone + footer backlog-mention line). NO Finding schema change.
    - [x] `protocol-core` 0.12.0: Phase 5 promotion gate `[draft]` — prose marking convention, ≤3/session severity-first cap, APPROVE/DISMISS/DEFER batch verbs, dismissed-excess footer logging, one-line visibility mention.
    - [x] `draft/index.md` + consolidation prompt + task-brief template: fallback procedure (two-zone layout, verb block example, orchestrator write path steps 1–5, backlog governance note, `backlog_id:` header field for raised briefs).
    - [x] `tools/extract_project_findings.py` (new): parse → validate → dedup → patch per C-7/C-8; exit 0 clean patch, 1 candidates awaiting operator. Tests: `tests/test_extract_project_findings.py` (23).
    - [x] `tools/check_all.py`: advisory `backlog-schema` rule group (ID format/uniqueness, required fields, hash format, status/severity enums, subjects, field lengths). Tests: `tests/test_check_all_backlog_schema.py` (23).
    - [x] `backlog/project-backlog.md` seed file (git-tracked, manifest-excluded, sole-writer rule in header).
    - BLOCKER: none; deferred — deviation log: `BLG-<first-8-of-session-id>` taken literally (8 chars incl. `sess-` prefix), validator regex `[a-z0-9-]{8}`; origin-vs-dir check replaced by review-format check (candidate glossary/ADR clarification if operator wants strict sid match).

- [ ] Documentation migration to Spec+Guide model (consensus sess-doc-redesign-spec-guide; operator-approved M1→M2→M3 in one window):
    - [x] Council session: task-brief, 4 role reviews, 2 rounds + Architect targeted resolution, consensus-doc C-1…C-10 (`sessions/sess-doc-redesign-spec-guide/`).
    - [x] Operator step-(5) approve of the full migration changeset (in-chat, 2026-11-27 — see consensus-doc; no separate approval needed per M1→M3).
    - [x] M1 tooling (TDD cycle, 7 iterations; artifacts in `sessions/sess-doc-redesign-spec-guide/impl-run-2026-11-27T00-40-m1/`): `gen_manifest.py` dual-root + `type:`/`spec_refs` + `(type,id)` uniqueness; `docmeta.py` type/spec_refs validation; `check_all.py` 3-root corpus, `guide-stale` advisory, transitional tolerances (docs/ru live-file; docs/spec↔docs/en equivalence — both removed in M2); `classify_bump.py` `skipped-guide`. Tests: `tests/test_dual_tree.py` (42). Merged into main tree, uncommitted.
    - [x] M1 prose: SKILL.md v3.0.0 (translation workflows removed, guide contour added); AGENTS.md Spec+Guide routing (0 stale paths); `documentation-rules` 0.9.0→0.10.0, `documenter-service` 1.6.0→2.0.0 (staging applied, bumped via bump_version.py); dangling §3.3 refs closed in `scenario` (0.10.1) and `planned-architecture/decisions`; manifest regenerated to v0.4 schema. Gate state: check_all high=0, rc=1 (low advisories only).
    - [x] M1 commit: landed as `6fc880b` (tools + tests + fixtures + docs + AGENTS.md + SKILL.md + manifest + CHANGELOGS + WIP.md).
    - [x] M2 commit (structure+bridge+cleanup, consensus C-9): `git mv docs/en docs/spec`; `git mv docs/ru docs/archive/ru-legacy` (+ provenance README); bridge `docs/guide/index.md` + `docs/guide/getting-started/index.md` (draft, C-10 contract); archive `translation-project` spec (→ `Status: archive`) + `defaults/translation.lock` → `defaults/archive/` + drift tools+tests → `tools/archive/`; **removed transitional tolerances from check_all.py and made the rule-4/link resolver root-aware (`_DOC_ROOTS`)**; obsolete transitional/RU-parity tests dropped; guide-exclusion added to Selector `is_en_doc` (+ test); dead `test_translation_status_ai_review` archived; translation-frontmatter lines stripped (15 files); docs/spec path-sync + `impl-guide` prose-contract sync (retired translation machinery). Gate: check_all high=0 (54 low advisories), manifest parity OK, engine-sync OK, core suites green.
    - [x] M3 commit: 4 guides authored under `docs/guide/` — `session-scenarios`, `architecture-principles`, `operator-workflow`, `troubleshooting` (each `spec_refs`-pinned to current spec versions, glossary RU equivalents, guide→guide relative links); `getting-started` completed (0.1.0-draft→0.2.0 active, stub replaced by real intro) and `guide-index` activated (0.1.0→0.2.0 active, `[COMING]` markers removed); changelogs created/extended; manifest regenerated (31 spec + 6 guide). Guide versions assigned manually (§7.8, guides exempt from classify_bump). Gate: check_all high=0 (58 low advisories: +4 rule-4 numeric/ambiguous section-ref advisories from new guide headings, non-gating), guide-stale=0 on live corpus, manifest parity OK, engine-sync OK, 253 core/selector tests green. Window closed by `[migration] COMPLETE` marker commit.
    - [x] Cleanup: impl worktree removed (`~/.local/share/opencode/worktree/2c62c7/impl-run-2026-11-27T00-40-m1`); post-M3 follow-ups already in consensus (glossary RU-equivalent review SLA; staleness-signal strength re-review).
    - [ ] Follow-up (out of approved M2 scope — switch-over decision, NOT a regression): dist channel (`dist/build.sh`, `install.sh`, `remap_host_paths.py`, `test-dry-run.sh`, stubs + `tests/test_dist_*`) still reads/writes host `docs/en/` layout; needs coupled Spec+Guide migration. dist build is structurally broken in this dev workspace at baseline too (no `fallback/` by design, AGENTS.md §1.8). ~5 dist tests red for this reason. **Plan approved** (consensus `sess-dist-spec-guide-migration`, 2026-11-27): atomic commit D1+D2+D4 (path remap docs/en→docs/spec, translation machinery out of dist, test realignment + prose-contract sync), Option X (no guides on host), council-dist 0.2.0; D3 guide-shipping policy deferred to switch-over. **Execution checklist: `dist-migration-plan.md` (repo root); execution deferred by operator until after test councils (dogfood windows).**
    - BLOCKER: none.

## Archived

2026-11-25: Bring docs in line with project-concept v0.4.0 (items 1–10 complete)
2026-11-25: Prose-contract: check_drift --validate-glossary flag missing (closed as obsolete by sess-document-state-check — `--validate-glossary` is implemented, contract matches CLI)
2026-11-25: Batch: operator-ingress reconciliation (sess-operator-ingress-reconciliation, EN 1.4.0, RU mirror sync deferred)
2026-11-25: Batch: cross-ref and audit hygiene (consensus sess-document-state-check)
2026-11-26: Batch: metadata normalization — `id:` policy resolved (required per §7.2), `project-reference` 0.5.1-draft → 0.5.1, RU offenders normalized
2026-11-26: Vendor patch provenance — `translate-sh-deviation` recorded via a87641c precedent (SHA256SUMS + lock annotation)
2026-11-26: AGENTS.md §1.7 stale `check_parity.py` listing removed (3.4.0→3.4.1, WIP batch 5)
