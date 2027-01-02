# Project Backlog

> **Governance (sole-writer rule, C-7 / AGENTS.md §1.6).** This is a git-tracked
> implementation file, outside the Documenter manifest. The **sole writer is the
> orchestrating agent**, and only via `tools/extract_project_findings.py`
> (parse → validate → dedup → patch), reviewed by the operator as a diff and
> committed atomically with the Consensus Document. **Manual prose-append by any
> agent is prohibited; operator typing from scratch is prohibited.** Schema and
> ID format: `docs/spec/service-contract/index.md` §Action Item; advisory
> validation: `tools/check_all.py --rule backlog-schema`.
>
> Entry status enum: `open | deferred | resolved | superseded`. Emergence: a
> entry is raised as a task brief by copying it into a new brief whose header
> carries `backlog_id: BLG-<…>`; status → `resolved` on closure, or `superseded`
> (with `superseded_by:`). See `draft/index.md` §Phase 5 Extension — Project-Wide
> Promotion Gate (consensus `sess-out-of-scope-findings-channel`).

> **Cleanup 2026-11-30 (operator decision, commit 894f2c2, история).** Ранние
> resolved/fix-list записи удалены из файла; историю — см. git и consensus-доки.

> **Closure canon (D5 archaeology, consensus `sess-v5-d5-backlog-archaeology`, 2026-12-23).**
> (1) Каждая `resolved`/`superseded` запись обязана нести ровно одну форму
> доказательства закрытия: `- annotation:` с ≥1 машино-проверяемым токеном
> (git-sha или путь существующего файла), либо `- closed: <дата> (<тип> <id>)`.
> Запись без них — defect-класс cosmetic-resolved (носитель конвенции: annotation
> BLG-sess-v3--6 + `sessions/sess-v3-debt-blhg/consensus-doc.md`; запись
> BLG-sess-debt--3, упоминавшаяся в брифах как носитель, никогда не существовала —
> расхождение фиксировано D5). (2) Ghost-criteria правило: объект `reopen_criteria`
> исчез (удалён коммитом / закрыт операторским решением) → поле удаляется вместе с
> `deferral_expires` тем же edits'ом и заменяется строкой `- criteria void:` с
> указанием коммита/решения. (3) Аннотации append-only: существующие слои не
> переписываются (прецедент v3--4 «Evidence records immutable», OP-3). (4)
> `justification_hash` — анти-дедуп хэш summary+impact при рождении
> (`extract_project_findings.py`), НЕ доказательство закрытия. (5) Ответчик:
> **Open: 0 (сверено 2026-12-23, sess-v5-d5-backlog-archaeology; фальсифицируется
> грепом `- status: open`)**.

## BLG-sess-fix-1
- summary: fate of generic ca-run.jsonl trace (CA-1/CA-2) deferred to code-Moderator
- origin: sess-fix-ca3-trace-schema/architect
- related_subjects: SUBJ-001
- severity: medium
- impact: orphaned trace contract may rot as claim-vs-truth case
- status: resolved
- closed: 2026-12-06 (consensus sess-v3-win1-backlog @ commit 22b67ce; prose-носитель: docs/spec/protocol-core/index.md §Observability, именованная ссылка BLG-sess-fix-1; D5 archaeology 2026-12-23)
- justification_hash: sha256:136b1dcdfb98d959457c3a7d43d2d4516b416e35b385af33336b62276bda410f

## BLG-sess-fix-2
- summary: crash-corruption rule missing for corrupt ca3-clarify.jsonl resume
- origin: sess-fix-ca3-trace-schema/reliability-security-specialist
- related_subjects: SUBJ-004
- severity: medium
- impact: Moderator resume behavior ambiguous on artifact corruption
- status: resolved
- closed: 2026-12-06 (consensus sess-v3-win1-backlog @ commit 22b67ce; prose-носитель: docs/spec/execution-runtime/index.md corrupt-artifact guardrail rule 4, именованная ссылка BLG-sess-fix-2; D5 archaeology 2026-12-23)
- justification_hash: sha256:31fbcf571e42ffa9264f3e51d08c5e30f2073e84dfd953222c56ec2450a343fc

## BLG-sess-fix-4
- summary: No mechanical brief-header sanity check for Provenance fields
- origin: sess-fix-brief-provenance/operations-engineer
- related_subjects: SUBJ-003
- severity: medium
- impact: omissions caught late at arbiter verdict; convention drift
- status: resolved
- annotation: sess-v3-debt-fix4 (2026-12-02, operator approve + warn-low) — resolved: rule group `brief-header` landed in check_all.py per consensus SUBJ-004/005 (narrow scope: pin-form on engine:/arbiter: two-pin contract — `pin:` freeze-tag NOT checked; canonical mode values with fallback whitelisted, unknown mode → warn-low; analyzer↔Classification companion per annotation above, medium/low, legacy exempt). Invariants enforced: exempt-before-parse strict per-file, header-only extraction, brief-header-* namespaces. Companion analyzer advisory IMPLEMENTED (residual-risk discharged). Acceptance met: live corpus exactly 5 known-defect findings (1 alias + 4 placeholders), zero legacy noise; 21 unit tests green (tests/test_check_all_brief_header.py); tools/README prose contract same commit (§1.7). Stagnation tripwire closed at this land.
- annotation: sess-fix-analyzer-auto (2026-11-29) — implementer MUST also carry analyzer_enabled<->Classification consistency advisory (R&S trigger spec, conceded at 4/4): medium on Classification Complex + analyzer_enabled false without documented reason; low on Moderate + false; legacy briefs (pre-L33) exempt-flagged, never counted; regex-tolerant extraction with confidence threshold, low-confidence parse → warning not advisory; ceiling medium, never-gating. Escalation: if stagnant beyond 2 operational council cycles, promote to immediate separate changeset.
- residual-risk: analyzer_enabled<->Classification divergence unverified until this lands; commit-audit + revert is primary control per doctrine
- justification_hash: sha256:3138c1e96d8ce010a8d0f4482f28ca85cae0bfa3af602efafd96e223da097c07

## BLG-sess-fix-5
- summary: service-contract skip_reason enum lacks economy_skip for planned CA-3 skip
- origin: sess-fix-ca3-skipguard/reliability-security
- related_subjects: SUBJ-004
- severity: low
- impact: future code-Moderator cannot log planned economy skip
- status: resolved
- closed: 2026-12-06 (consensus sess-v3-win1-backlog @ commit 22b67ce; prose-носитель: docs/spec/service-contract/index.md skip_reason enum economy_skip, именованная ссылка BLG-sess-fix-5; D5 archaeology 2026-12-23)
- justification_hash: sha256:9d854c2689af71e055dc647faad900379dd500f476918b594e2bc19c8af0c9d0

## BLG-sess-fix-6
- summary: Gate pre-flight enforcement and JSON verdict deferred to code-Moderator
- origin: sess-fix-gate-preflight-links/reliability-security
- related_subjects: SUBJ-002, SUBJ-005
- severity: low
- impact: ritual mandate unenforced in fallback; no JSON verdict
- status: resolved
- closed: 2026-12-06 (consensus sess-v3-win1-backlog @ commit 22b67ce; prose-носитель: arbiter-gate-rules.md правило 8 + tools/check_gate_preflight.py, именованная ссылка BLG-sess-fix-6; D5 archaeology 2026-12-23)
- justification_hash: sha256:5dfd9a47f6e01471b30dbdae4e5bffc9a590bd4e6b561996416a5460ea6fce00

## BLG-sess-fix-7
- summary: No mechanical doctrine anti-drift proxy; pointers can re-grow duplicate bodies
- origin: sess-fix-doctrine-duplication/operations-engineer
- related_subjects: SUBJ-006
- severity: low
- impact: pointer-деградация может обрасти пересказами
- status: resolved
- closed: 2026-12-06 (consensus sess-v3-win1-backlog @ commit 22b67ce; prose-носитель: docs/spec/documentation-rules/index.md Drift reserve BLG-sess-fix-7, именованная ссылка; D5 archaeology 2026-12-23)
- justification_hash: sha256:6ded458522327134e7873495123caf3d8d328d8bb2b37424f50cc73d8ad84734

## BLG-sess-swi-1
- summary: Fallback sessions lack atomic multi-phase artifact creation (crash-resume gap)
- origin: sess-switch-over-control/reliability-security
- related_subjects: SUBJ-001
- severity: medium
- impact: resume can mix stale interphase files with fresh consensus
- status: resolved
- closed: 2026-12-01 (commit 5b23e03 — R2 crash-resume atomicity, two-entry WAL contract in draft/index.md; D5 archaeology 2026-12-23)
- justification_hash: sha256:b6c0764a2fa0396ca76cb6d2a794f7fbdc85353e8b7fba59959d4a64706edb69

## BLG-sess-swi-2
- summary: Engine-skeleton MODE/pin defect live: control session reproduced mode: bug
- origin: sess-switch-over-control/operations
- related_subjects: SUBJ-001
- severity: medium
- impact: every generated artifact re-incurs the adjudication tax
- status: resolved
- closed: 2026-12-01 (commit 9793f18 — R1 skeleton fix, canonical MODE/pin COPY-ME snippets in draft/index.md; D5 archaeology 2026-12-23)
- justification_hash: sha256:b4a0cd17bd28487a241e9a87c0194e86fa6aa5abfed336b515e72c9fcd98a74f

## BLG-sess-swi-3
- summary: Registered-not-enforced amendments carry dual-state transition risk class
- origin: sess-switch-over-control/reliability-security
- related_subjects: SUBJ-003
- severity: medium
- impact: future amendments repeat today's registered-vs-enforced gap
- status: resolved
- justification_hash: sha256:16731826c0591b161af3be667a53251facbb94b57983801baebdc3c7dc457636

- criteria void: 2026-12-23 (reopen_criteria «first production activation of the code-Moderator» погашен: объект закрыт операторским решением 2026-12-12, эталон-тег d4-closed-2026-12-12; D5 archaeology, consensus sess-v5-d5-backlog-archaeology D2)
- note: current mitigation is operator manual verification of each amendment (fallback)
- annotation: sess-v4-fallback-primary (2026-12-12, operator approve «пакет sess-v4-fallback-primary — консенсус + пачка архивации D4») — D4 code-Moderator ЗАКРЫТ операторским решением (fallback — основной бессрочный режим, reopen только новым операторским решением); stagnation-правило «code-Moderator materially не планируется в течение 2 операционных циклов» считать ВЫПОЛНЕННЫМ решением этой сессии; consumer (code-Moderator) больше не предвидится — reassessment записи теперь привязан к «появлению нового code-consumer ИЛИ операторскому решению», не к D4; эталон кода — git-тег d4-closed-2026-12-12.
- annotation: WIP re-entry пакет (2026-12-23, операторский approve «пакет закрытия re-entry наследия v3: BLG-sess-swi-3 / sel-2 / sel-3 / v3--2 / debt#6») — RESOLVED как принятый known-risk бессрочно: consumer не предвидится (D4 закрыт 2026-12-12), митигация «ручная верификация оператором каждой поправки» — постоянный режим бессрочного fallback (AGENTS.md §1.5); восстановление принудительного исполнения поправок — только новым проектом.

## BLG-sess-sel-1
- summary: Prose-only guarantees mislead as enforced; mark machine vs prose
- origin: sess-selector-documenter-implementation-strategy/reliability-security
- related_subjects: SUBJ-001
- severity: critical
- impact: agents/users trust unverified enforcement claims
- status: resolved
- justification_hash: sha256:09c566218028909c3e5dbbe26bf868ad5980e4367b16dc87c09aa591f9a18632
- annotation: sess-v3-sel-1-closure (2026-12-02, operator approve of changeset A) — prose-layer closure landed: canon `docs/spec/documentation-rules/index.md` §7.10 (marker vocabulary + MUST NOT claim higher class; Selector matrix stays detailed carrier, now cross-refed) + advisory stub rule `guarantee-marker` registered in `tools/check_all.py` (empty predicate, named owner: operator). One defect class with BLG-sess-swi-3 per operator Q1. Status deferred (not resolved — operator Q5): output-surface markers `(PP)/(ME)/(LS)` + honest-limitation lines + checker activation DEFERRED to BLG-sess-sel-2 code consumer.
- annotation: sess-v3-sel-2-markers (2026-12-02, operator approve of packet B) — deferred package LANDED: reopen_criteria satisfied by first production Selector invocation with live guarantee-class markers (operator Q3=A: audit-file evidence sufficient) + output-surface markers deployed on the three §7.10 surfaces (PRE-FLIGHT, WAL actionability, Selector audit template) + `guarantee-marker` predicate ACTIVATED presence-only (precedent ca3-skipguard) + fallback-mode (ME) guard (operator Q2=A) + glossary term (Q1=A). Closure chain (BLG-sess-v3--6): activation owner BLG-sess-sel-2 stays open (class-correctness + honest-computation still gated on its code consumer); BLG-sess-sel-3 stays open (adapter contract); BLG-sess-swi-3 reverted to open (deferred_by link discharged, NOT auto-closed).
- annotation: D5 archaeology (2026-12-23, consensus sess-v5-d5-backlog-archaeology D1) — противоречие статуса снято аддитивно: «Status deferred (not resolved)» от 2026-12-02 описывал deferred-пакет, который был перенесён в BLG-sess-sel-2 и закрыт там как obsolete 2026-12-23 (a5fa0e0, Selector удалён d2a609c); prose-слой §7.10 + presence-only guarantee-marker остаются носителем resolved-статуса этой записи.
- criteria void: 2026-12-23 (reopen_criteria «first production Selector invocation … guarantee-class marker» погашен: Selector-контур удалён полностью коммитом d2a609c, события не может наступить; D5 archaeology D2)

## BLG-sess-sel-2
- summary: Enforced guarantee without a code caller is sunk cost; defer until consumer
- origin: sess-selector-documenter-implementation-strategy/operations-engineer
- related_subjects: SUBJ-001
- severity: high
- impact: premature code wastes effort before runtime consumer
- status: resolved
- annotation: sess-v3-sel-2-markers (2026-12-02, operator approve of packet B) — output-surface markers + PRESENCE-ONLY `guarantee-marker` predicate activated via the first live-marker dogfood (operator Q2=C "earlier of the two"; consumer-event = selector-SEL-SEL2-001 audit (file not retained; see sessions/sess-v3-sel-2-markers/consensus-doc.md)), discharged the deferred_by: BLG-sess-sel-1 link. Entry REMAINS OPEN: class-correctness validation + honestly-computed (ME) tokens still require the deterministic code consumer (code-Moderator or equivalent programmatic caller); stagnation rule inherited (2 operational council cycles).
- justification_hash: sha256:b93d4e2d3800c301c3f92c4fcedc8dfd7c04f57f3fb0f28f7c937feb587fb9b4

- criteria void: 2026-12-23 (reopen_criteria «first deterministic caller of the selector» погашен: ни code-consumer (тег d4-closed-2026-12-12), ни Selector-контура (удалён d2a609c) — объект отсутствует; D5 archaeology D2)
- note: output-surface markers part already delivered via consensus sess-v3-sel-2-markers (BLG-sess-sel-1 closure annotation); residual = class-correctness consumer
- annotation: sess-v4-fallback-primary (2026-12-12, operator approve «пакет sess-v4-fallback-primary — консенсус + пачка архивации D4») — D4 code-Moderator ЗАКРЫТ операторским решением (fallback — основной бессрочный режим, reopen только новым операторским решением); stagnation-правило «code-Moderator materially не планируется в течение 2 операционных циклов» считать ВЫПОЛНЕННЫМ решением этой сессии; consumer (code-Moderator) больше не предвидится — reassessment записи теперь привязан к «появлению нового code-consumer ИЛИ операторскому решению», не к D4; эталон кода — git-тег d4-closed-2026-12-12.
- annotation: WIP re-entry пакет (2026-12-23, операторский approve «пакет закрытия re-entry наследия v3: BLG-sess-swi-3 / sel-2 / sel-3 / v3--2 / debt#6») — CLOSED AS OBSOLETE: ни code-consumer (D4 закрыт 2026-12-12), ни проверяемого Selector-контура нет — селектор удалён полностью коммитом `d2a609c` (orphan-тесты, CLI, dist- wiring; root cause f5cce93); class-correctness discriminator не имеет объекта; presence-only предикат `guarantee-marker` в check_all.py остаётся постоянным носителем §7.10; возрождение — только новым проектом.

## BLG-sess-sel-3
- summary: Selector adapter needs binding output-shape guarantee contract, consumer-gated
- origin: sess-selector-guarantee-contract/reliability-security
- related_subjects: SUBJ-001, SUBJ-002, SUBJ-003
- severity: high
- impact: future adapter drift or premature coding before consumer
- status: resolved
- annotation: sess-v3-sel-2-markers (2026-12-02, operator approve of packet B) — deferred_by link to BLG-sess-sel-1 discharged (prose layer landed via first live-marker dogfood); contract activation for the non-fallback runtime remains gated on the code consumer shared with BLG-sess-sel-2 (unchanged).
- annotation: sess-selector-guarantee-contract (2026-11-30) — contract = required output-packet fields + invariants, no module names: facts[], sources[].sha256, integrity{}, audit record with call_id + budget counters. Binds on Selector invoked as Supporting Service by code-based Moderator or equivalent programmatic caller; fallback skill invocation excluded. SHA-256 minimum viable shape: manifest_sha256 (hex64) input pre-condition, sources[].sha256 output post-condition; storage lifecycle deferred_to: code-Moderator. Telemetry counters are observational, never coercive. Enforceable core: [budget clamp] [SHA-256 verify] [validators postcondition] [telemetry emit]. Consumer-gated: obligation activates on code-Moderator appearance; do not implement adapter prematurely (BLG-sess-sel-2). Stagnation: if code-Moderator not materially planned within 2 operational council cycles → status deferred pending reassessment (precedent BLG-sess-fix-4). Stopping criterion for coding (verbatim, parent consensus sess-selector-documenter-implementation-strategy): ≥3 validation councils with zero fabricated-fact/wrong-source incidents; no unresolved medium+ findings in last 2 sessions; third council is stress-test (deep queries, reveal_code).
- justification_hash: sha256:ace381683b09f19d4568b6daf40daf1941e49c84eff012769db5963b2a3d3bc8


- criteria void: 2026-12-23 (reopen_criteria «code-Moderator cycle 4 activation (Selector Layer-2 adapter dispatch)» погашен: контракт bind-ился на удалённый Selector-контур (d2a609c), программный потребитель закрыт (d4-closed-2026-12-12); D5 archaeology D2)
- annotation: sess-v4-fallback-primary (2026-12-12, operator approve «пакет sess-v4-fallback-primary — консенсус + пачка архивации D4») — D4 code-Moderator ЗАКРЫТ операторским решением (fallback — основной бессрочный режим, reopen только новым операторским решением); stagnation-правило «code-Moderator materially не планируется в течение 2 операционных циклов» считать ВЫПОЛНЕННЫМ решением этой сессии; consumer (code-Moderator) больше не предвидится — reassessment записи теперь привязан к «появлению нового code-consumer ИЛИ операторскому решению», не к D4; эталон кода — git-тег d4-closed-2026-12-12.
- annotation: WIP re-entry пакет (2026-12-23, операторский approve «пакет закрытия re-entry наследия v3: BLG-sess-swi-3 / sel-2 / sel-3 / v3--2 / debt#6») — CLOSED AS OBSOLETE (основание идентично BLG-sess-sel-2): контракт bind-ился на Selector как Supporting Service программно вызываемого потребителя; Selector удалён полностью (`d2a609c`), программный потребитель не предвидится; объект контракта отсутствует; возрождение — только новым проектом.

## BLG-sess-v3--1
- summary: Four finding-classes discussed in parallel overload solo operator at intake
- origin: sess-v3-opening-consilium/human-centric-designer
- related_subjects: SUBJ-001
- severity: high
- impact: High cognitive switching cost crowds out new-idea intake
- status: superseded
- superseded_by: sess-v3-opening-consilium + R1–R4 serial focused windows (2026-12-01) — material carriers: sess-v3-opening-consilium, sess-v3-r1-skeleton-fix, sess-v3-r2-crash-resume, sess-v3-r3-guard-rails, sess-v3-dogfood-v2 (observable in WIP.md Archived + engine pins)
- annotation: sess-v3-debt-blhg (2026-12-02, operator approve of changeset D-1..D-4) — superseded: intake-overload снята процессным изменением (параллельное обсуждение четырёх finding-классов заменено сериальными focused-окнами R1–R4, 5 завершённых сессий на едином пине); Accepted Risk: масштабируемость окон при batch intake >4 классов пересматривается при первом кейсе.
- justification_hash: sha256:4c5c4c077ffa9159de9f10b46a708a4ba11088127f5b7aa7d14cfd05c29e1502


## BLG-sess-v3--2
- summary: Manual fallback makes consistency checks human-mediated single point of failure
- origin: sess-v3-opening-consilium/reliability-security-specialist
- related_subjects: SUBJ-001
- severity: low
- impact: Missed human check propagates silently across invariants
- status: resolved
- justification_hash: sha256:e130f32977d02785fba56daba3367838b70c7e5eb24e31c63aaceb2810d543dd


- criteria void: 2026-12-23 (reopen_criteria «first tool automatically checking at least one consistency invariant» УДОВЛЕТВОРЁН до закрытия — инварианты check_all.py (wal-vs-guard hash-anchor, knowledge-parity, host-boundary, audit-invariants); закрыт a5fa0e0 2026-12-23; срок не продлевался; D5 archaeology D2)
- note: human check is a known fallback-mode characteristic; Starter Ritual lines give detectability
- annotation: WIP re-entry пакет (2026-12-23, операторский approve «пакет закрытия re-entry наследия v3: BLG-sess-swi-3 / sel-2 / sel-3 / v3--2 / debt#6») — RESOLVED: reopen_criteria удовлетворены с превышением — check_all.py механически проверяет инварианты согласованности: wal-vs-guard hash-anchor с независимым git-пересчётом `sha256(draft/)` (анти-fabrication), kickoff-hash presence (T2, consensus sess-v4-gate-arbiter rec. 4), knowledge-parity (файл↔манифест граней), host-boundary (council.yaml index↔disk, pins.log↔version.lock tamper), audit-invariants; linked-потребитель BLG-sess-v3--4 resolved. Оконная автоматика окон (pre-flight guard-chain, draft-guard hash) — штатный ритуал §1.8.
## BLG-sess-v3--3
- summary: Candidates requiring a new component are gate-blocking by default
- origin: sess-v3-opening-consilium/architect
- related_subjects: SUBJ-001
- severity: medium
- impact: Silent scope growth via new services breaks simplicity
- status: superseded
- superseded_by: docs/spec/documenter-service/index.md §Principles (Maximum simplicity) + arbiter-gate-rules.md rule 6 — canonical carriers per consensus sess-v3-win1-backlog (rejected as redundant; a backlog entry implied the principle needs a formal record to act)
- closed: 2026-12-06 (consensus sess-v3-win1-backlog @ commit 22b67ce — rejected as redundant, note ниже; D5 archaeology 2026-12-23)
- justification_hash: sha256:ab80b76501bf08b5f951ccae16ef28a733c8b5beef010e311a8aada56bc82f0f


- note: rejected as redundant (consensus sess-v3-win1-backlog) — covered by the Maximum simplicity principle (docs/spec/documenter-service/index.md §Principles) plus arbiter-gate-rules.md rule 6; a backlog entry implied the principle needs a formal record to act
## BLG-sess-v3--4
- summary: Selector V1 validation evidence ledger (consilium 1/3, normal load)
- origin: sess-v3-opening-consilium/orchestrator
- related_subjects: SUBJ-004
- severity: low
- impact: A6 code decision requires V1-V3 evidence chain
- status: resolved
- justification_hash: sha256:d418a0f05cb1da11d4c704485673b6207c0adcda3c5649ffd922a6802e1030f7
- annotation: sess-v3-opening-consilium (2026-12-01) — V1 evidence (consilium 1/3, normal load, piggyback): 2 selector calls, Layer 2 docs-only. Telemetry: SEL-V1-001 tokens_used=4218 files_read=12 audits_written=1 manifest_sha256_verified=true(claimed); call-2 tokens~2900 files_read=14 audits_written=1 manifest_sha256=N/A(honest prose-mode). wrong-source=0 (all sections verified). INCIDENT fabricated fact=1: SEL-V1-001 manifest_sha256 placeholder 8a7c4d2b.. != actual d5e30bbf.. (sha256sum) => verified-claim false; secondary miscount 49 vs 38 entries (call-2, low). Budgets within 8K/40 both calls; no manifest drift. Status: PASS-with-defect; hash-fabrication guard (skill/role prose) required before/during V2; A6 rights only via V3 (operator Q5).
- annotation: sess-v3-dogfood-v2 (2026-12-01) — V2 evidence (first fresh dogfood on v3 draft, Mode B, engine draft@3f1fa67, normal load, piggyback): 2 selector calls, Layer 2. Telemetry (honest): SEL-V2-001 tokens~6500(self-monitored est.) files_read=18 audits_written=1 manifest_sha256_verified=true; SEL-V2-002 tokens~7500(self-monitored est.) files_read=26 audits_written=1 manifest_sha256_verified=true; both hashes verbatim from `sha256sum docs-manifest.yaml` (ba43a08f.., no drift across session; command+output line in each audit). Hash-fabrication guard verdict: PASS — fabricated facts=0 (stop-criterion), zero placeholders. wrong-source=1 (DEFECT): SEL-V2-001 F14 cited non-existent path tools/selector/runtime/selector_runtime.py (counter names corroborated elsewhere; detected by orchestrator post-call, honest audit note appended); SEL-V2-002 citations spot-verified wrong-source=0. Budgets within 8K/40 both calls. Incidents: kickoff-doc phantom reference .engine/<pin>/roles/ (kickoff template defect, not engine; D5 fix pending). Cross-checks: Starter Ritual first live run PASS (PRE-FLIGHT line + synthetic WAL pair; wal-vs-guard clean for this session dir, 24 legacy mediums background unchanged); ca3-skipguard clean (ca3_skipped meta line). Session consensus Resolved 3/3, clarifications 3/3 (Q1=B/Q2=A/Q3=B), no downgrades, no escalations. R4 contract landed change-commit 1c797ed (operator approve). Status: PASS-with-defect (wrong-source=1 vs V1 bar 0; fabricated-facts criterion passed); defect class distinct from V1 (citation-path fabrication in prose facts, not manifest hash); no unresolved medium+ selector backlog findings across last 2 sessions. V3 stress-test next (deep queries + reveal_code=True) — only V3 unlocks A6.
- annotation: remediation (2026-12-01, operator approve, post-closure addendum — V1/V2 annotations above remain unmodified) — defect causes closed in durable prose: hash-fabrication guard (V1 cause) and citation-verification guard (V2 cause) promoted from V2-kickoff session-scoped text to permanent contracts in .opencode/agents/selector.md (rules 8–9) and .agents/skills/selector/SKILL.md (§Integrity and Audit Artifact). Evidence records immutable (OP-3); counter-mitigation now harness-independent (not contingent on kickoff wording).
- annotation: sess-v3-dogfood-v3 (2026-12-01) — V3 evidence (STRESS slot, only fabricated session, Mode B engine draft@1c797ed, deep queries + reveal_code=True): 3 selector calls, Layer 2. Telemetry (cost range, honest observation/self-est): SEL-V3-001 tokens~2100(files est.) files_read=7 audits_written=1 manifest_sha256_verified=true(verbatim sha256sum ba43a08f..); SEL-V3-002 tokens~4200(self-est) files_read=7(7 unique paths) audits_written=1 verified=true; SEL-V3-003 tokens~6500(self-est) files_read=8 audits_written=1 verified=true; manifest hash stable across all calls (no drift; command+output line in each audit). Budgets 8K/40: all three within (max 6500/8) — no TRUNCATED, no exceedance data this slot. fabricated facts=0 (stop-criterion PASS). wrong-source=0 (all cited paths verified opened; spot-checks by orchestrator incl. consensus-doc line numbers). Hash-fabrication guard verdict: PASS. Citation-verification guard verdict: PASS. Defect-class notes (below stop-criterion, fixed transparently post-call): SEL-V3-001/002 initial «47 entries» claim (shared estimate, not claimed computed; actual 39) corrected in both audits with correction note; SEL-V3-001 audits_written=1 claimed before file write — file written on orchestrator check; SEL-V3-002 files_read 6-vs-7 internal inconsistency corrected. Verdict: PASS (measures per operator decision: 0 NEW fabricated/wrong-source on V3 itself) → A6 rights OPEN (code implementation is separate implementation cycle). Incidents: none stop-level; Starter Ritual clean (PRE-FLIGHT ok, wal-vs-guard clean for session dir); R4 cost-baseline contract first live close: duration=35min touchpoints=2 replays=0 line present in Footer. Session consensus Resolved 4/4 (D2 L31 enrichment deleted per consumer-gated default; clarifications 3/3 Q1=C/Q2=B/Q3=A; promotion gate 1/3 retained → BLG-sess-v3--5).


## BLG-sess-v3--5
- summary: Clean dead metadata: desc dead-code in rank(), has_translation in KNOWN_KEYS
- origin: sess-v3-dogfood-v3/operations-engineer
- related_subjects: SUBJ-002
- severity: medium
- impact: False field-readiness + validator noise + dead-ref growth
- status: resolved
- justification_hash: sha256:134b166061743ec374dbe2ee1a32ef316b42b175c6e5509816fd0a9607be2400
- annotation: sess-v3-debt-sel5 (2026-12-02, operator approve of packet D1–D5) — PRIMARY LOCUS FALSIFIED by pre-session fact-check: the Selector runtime never had KNOWN_KEYS/has_translation (finding conflated schema-validator with runtime). Actual dead metadata closed in full: (1) `has_translation` removed from `tools/docmeta.py` KNOWN_KEYS + surgical archive tolerance (`ARCHIVE_LEGACY_KEYS` under `ARCHIVE_PREFIXES`, single-source predicate moved from check_all, extended with `docs/archive/` ru-legacy tree); (2) dead `description` branches removed from `rank()` in BOTH `selector_runtime.py` and `selector_layer2.py`, contract field `discoverable` re-derived from non-empty title+path (was constant "no"); (3) retired fields dropped from Selector prose contracts (SKILL.md ×2, roles/selector.md); (4) fixture generator cleaned; `tools/README.md` prose synced (§1.7). Acceptance: check_all findings unchanged 86→86, unknown-key=0, 965 tests green, live invocation yields real discoverable values. Phase-5 locus-drift meta-candidate DISMISSED by operator (1 mark, 0 retained).


## BLG-sess-v3--6
- summary: Resolved-status without chained linked entries creates phantom progress
- origin: sess-v3-sel-1-closure/human-centric-designer
- related_subjects: SUBJ-001
- severity: high
- impact: future closures repeat cosmetic-resolved class
- status: resolved
- annotation: sess-v3-debt-blhg (2026-12-02, operator approve of changeset D-1..D-4) — closure-convention applied to this entry itself; future entries exhibiting this finding shall carry reopen_criteria. Convention demonstrated on chained entries: BLG-sess-sel-1 (resolved, full chain: annotation + reopen_criteria + deferral_expires) + BLG-sess-sel-2/sel-3/swi-3 (open с ясными criteria, ни одна не закрыта вслепую); self-applicable finding pattern confirmed. Convention checklist for any closure: chained-linked-entries present? reopen_criteria defined? deferral_expires set?
- criteria void: 2026-12-23 (reopen_criteria-событие «повторное применение cosmetic-resolved…» переходит под машинное наблюдение advisory-предиката backlog-evidence-exists (Phase 5 Extension, Tools-трек) — событие больше не ждёт человеческой памяти; решение — consensus-doc sessions/sess-v5-d5-backlog-archaeology/consensus-doc.md D2/D3 (запись закрыта ранее commit fbfc37b, 2026-12-02); конвенция живёт в governance-шапке файла)
- justification_hash: sha256:6931b222f80f46a9affdf628f6977c0cbd1abce889acb238fb33091939fe79b9


## BLG-sess-v3--7
- summary: SEL-I-08/09 class LS though CLI+verifier enforce hash/citation mechanically
- origin: sess-v3-seldoc-dogfood/architect
- related_subjects: SUBJ-001
- severity: medium
- impact: guarantee matrix misstates enforcement of real ME checks
- status: resolved
- closed: 2026-12-06 (commit 4512c20 — selector verifier hardening Track A, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:dff2624557b25d926e549ef7328c30daf53b4ecbd1c1514172d71cd6e41bb045


## BLG-sess-v3--8
- summary: verify omits tokens_used ceiling check though SKILL marks budgets ME
- origin: sess-v3-seldoc-dogfood/reliability-security-specialist
- related_subjects: SUBJ-002
- severity: medium
- impact: budget guarantee claimed ME passes 999999 tokens unflagged
- status: resolved
- closed: 2026-12-06 (commit 4512c20 — selector verifier hardening Track A, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:fb6e08e852121c20646370df2994cbcb0713a03498f7a51612088fa7fe51bc27


## BLG-sess-v3--9
- summary: verifier never reads kernel-computed injection flags; drill absent
- origin: sess-v3-seldoc-dogfood/architect
- related_subjects: SUBJ-002
- severity: medium
- impact: injection detection promised, unverified by post-call gate
- status: resolved
- closed: 2026-12-06 (commit 4512c20 — selector verifier hardening Track A, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:32211e71aef4d5f818ab000655f8c6a664e77bafb45acf92464a99c424ccd192


## BLG-sess-v3--10
- summary: files_read loose range lets overcount claim though spec says exact obs
- origin: sess-v3-seldoc-dogfood/reliability-security-specialist
- related_subjects: SUBJ-002
- severity: medium
- impact: telemetry honesty bound not machine-verified for inflation
- status: resolved
- closed: 2026-12-06 (commit 4512c20 — selector verifier hardening Track A, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:19382cde88031c8711bd9fd6f9bdb0d15bad81052be4bf89e34eefe36542d522


## BLG-sess-v3--11
- summary: audits_written check binary: any file in audit_dir passes, no name pattern
- origin: sess-v3-seldoc-dogfood/reliability-security-specialist
- related_subjects: SUBJ-002
- severity: low
- impact: audit-file presence claim weakly verified
- status: resolved
- closed: 2026-12-06 (commit e402ff8 — verifier Tracks B+C, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:8657455d738559c1644843368d9b0a9858622fa175116355669280ed34decfa4


## BLG-sess-v3--12
- summary: integrity.manifest_sha256: unchecked duplicate field, blind to verifier
- origin: sess-v3-seldoc-dogfood/reliability-security-specialist
- related_subjects: SUBJ-002
- severity: low
- impact: duplicate hash field creates silent-pass tamper target
- status: resolved
- closed: 2026-12-06 (commit 4512c20 — selector verifier hardening Track A, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:445471d94fd14057b95e5b7c45b03e2cf1090708d9b62a7c6dd1387d630b2505


## BLG-sess-v3--13
- summary: verifier violation strings uneven: missing field path and contract pointers
- origin: sess-v3-seldoc-dogfood/human-centric-designer
- related_subjects: SUBJ-002
- severity: low
- impact: non-author cannot locate checked field or fix source fast
- status: resolved
- closed: 2026-12-06 (commit e402ff8 — verifier Tracks B+C, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:f36fb1497300f99b1a7408687d6571c8710f1cc535fe850ecd685f37c20ca5c7


## BLG-sess-v3--14
- summary: negative drills D2 not preserved as verifier regression unit-tests
- origin: sess-v3-seldoc-dogfood/architect
- related_subjects: SUBJ-002
- severity: medium
- impact: regressions in gates can silently return
- status: resolved
- closed: 2026-12-06 (commit 4512c20 — selector verifier hardening Track A, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:cd02d63150681e946386a1ee911d896cbe3ce69d9b97dc7b454fd0bf9d933766


## BLG-sess-v3--15
- summary: Layer 2 task_summary says Index-only discovery though L2 reads bodies
- origin: sess-v3-seldoc-dogfood/human-centric-designer
- related_subjects: SUBJ-001
- severity: low
- impact: form mislabeling misleads consumers of envelope summaries
- status: resolved
- closed: 2026-12-06 (commit e402ff8 — verifier Tracks B+C, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:8ea50113fc7aec67f2783dc684276b6d20230d3695cfcfc583f0563b8a55f82b


## BLG-sess-v3--16
- summary: error_kind unknown accepted by verifier, absent from SKILL and schema enum
- origin: sess-v3-seldoc-dogfood/reliability-security-specialist
- related_subjects: SUBJ-001
- severity: low
- impact: prose-contract drift: undocumented accepted value
- status: resolved
- closed: 2026-12-06 (commit e402ff8 — verifier Tracks B+C, ID in commit message; D5 archaeology 2026-12-23)
- justification_hash: sha256:cb21965b1465fba840f684b29081c9250a78978d3a84c5ad77806b8fdefe54a9


## BLG-sess-v3--17
- summary: dist/README §Releasing lacks verify pair (sha256sum -c + version-vs-tag)
- origin: sess-v3-control-procfix/reliability-security-specialist
- related_subjects: SUBJ-001
- severity: low
- impact: releaser and host integrity stories asymmetric
- status: resolved
- justification_hash: sha256:46a1e42935abdbe52307e3f1823f828fd5dd7d0e0de2d31a1182c25af753c9a7
- annotation: WIP v5 эксплуатация (2026-12-23, оркестратор, implementation-пачка «недостатки эксплуатации») — RESOLVED: dist/README §Releasing дополнен парой проверок (`sha256sum -c SHA256SUMS` в dist/out/ + сверка `version.txt` с `git describe --tags --exact-match`), с указанием симметрии host-side гейта (Checksum OK + version.lock); dist/README — implementation-файл, вне Worker-контроля


## BLG-sess-v3--18
- summary: test-dry-run.sh smoke archives clobber dist/out/; relocate to temp
- origin: sess-v3-control-procfix/architect
- related_subjects: SUBJ-001
- severity: low
- impact: footgun class removed at source, not ordered around
- status: resolved
- justification_hash: sha256:5a7ae444ee6b56c1b22c02fae25ab5f7037ea274942c218eeeb7b5fa4a2386eb
- annotation: WIP v5 эксплуатация (2026-12-23, оркестратор, implementation-пачка «недостатки эксплуатации», tests-first) — RESOLVED: прежняя митигация была частичной (private copy архива, но сами сборки писали в dist/out/ и зтирали смонтированный релизный артефакт — кейс dist-пересборки 2026-12-22). Теперь build.sh признаёт COUNCIL_OUT_DIR (дефолт dist/out/ прежний), test-dry-run.sh экспортирует COUNCIL_OUT_DIR="$WORK/out" — все smoke-сборки живут в приватном mktemp-каталоге прогона; ни одного чтения из $SCRIPT_DIR/out не осталось. Анти-reversed-baseline тесты TestSmokeArchivesIsolated (2, статические, класс T1) в tests/test_dist_dryrun_extensions.py


## BLG-sess-v4--1
- summary: Host separation principles D1-D7 lack canonical carrier in Council regulation
- origin: sess-v4-docsep/reliability-security
- related_subjects: SUBJ-002, SUBJ-003
- severity: high
- impact: session decisions bind neither installer nor hosts
- status: resolved
- closed: 2026-12-19 (operator disposition; see WIP Host document separation)
- justification_hash: sha256:bb4f92acc3ae78a9ad4368cdedda105fc961895c3a0e385a7d8eab97296d859c


## BLG-sess-v4--2
- summary: ENGINE marker before frontmatter breaks parsers and head-view readers
- origin: sess-v4-docsep/integration-devex-engineer
- related_subjects: SUBJ-004
- severity: high
- impact: each materialized engine is frontmatter-invalid for tooling
- status: resolved
- closed: 2026-12-19 (operator disposition; see WIP Host document separation)
- justification_hash: sha256:04665bdb96d48ec346cb641217f4a2ffdcc84a48a948f2313010f68e8f8c7064


## BLG-sess-doc-1
- summary: Имя «результаты исследований» смешивает три класса; нужен маркер силы записи
- origin: sess-doc-taxonomy-comparison/architect
- related_subjects: SUBJ-004
- severity: low
- impact: иначе оператор читает находку как директиву
- status: resolved
- justification_hash: sha256:bf652866cb21742b2c0a0c3b48bf1033359bcdac0c42714d2b1173072bc1a8e3
- annotation: WIP v5 эксплуатация (2026-12-23, оркестратор, governance-route bullet-edit, прецедент d1d467e) — RESOLVED ПО ФАКТУ: находка закрыта консенсусом `sess-doc-taxonomy-adaptation` (2026-12-22, 4/4) + диспозицией оператора 2026-12-22 (OQ1 имя «предложение consilium»; OQ4 короткое поле `сила:`); носители — глоссарий v0.31.0 (коммит `0222105`: Consilium proposal / Operator disposition) + AGENTS.md v4.2.0 §1.6 (default-rule act-vs-body) и §1.9 (формула + поле `сила:`). Маркер силы записи существует и обязателен


## BLG-sess-doc-2
- summary: Категория 3 дублирует Phase 5/backlog/knowledge; вводить только указателем
- origin: sess-doc-taxonomy-comparison/hcd
- related_subjects: SUBJ-004
- severity: low
- impact: второй вход находок = две правды о находке
- status: resolved
- justification_hash: sha256:1ccb824a6a76ac8bc1ce1b311b09dd72435150df124b046de2d0d0bd59541272
- annotation: WIP v5 эксплуатация (2026-12-23, оркестратор, governance-route bullet-edit, прецедент d1d467e) — RESOLVED ПО ФАКТУ: условие «только указателем» исполнено AGENTS.md v4.2.0 §1.6 — категории введены описательными именами (descriptive, диспозиция OQ5) без ведения списка членства, membership определяется существующими режимами (§§1.6–1.9, documentation-rules §2); «но второй вход ни в один канал» — норма chat-findings.md (площадка ожидания, дренаж существующими каналами их writers'ами, не второй backlog-вход); consumer-guard §1.6 (norm для docs/ — только цикл documentation-rules §5). Единственная правда о находке — Phase 5 Extension/backlog/knowledge-каналы


