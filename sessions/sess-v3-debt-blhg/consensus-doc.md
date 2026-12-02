# Consensus Document — sess-v3-debt-blhg

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-blhg

## Outcome
**Resolved** — 4/4 roles support (Phase 2: 3× concerns + 1× agree; Discussion Round 1: 4× agree,
converged; Architect residual concern resolved via compromise #1).

Classification: Moderate (two disposition decisions, read-only analysis, zero code, fully
revertable). One discussion round used. Roles: Architect, Reliability & Security,
Human-Centric Designer, Operations Engineer (extended). analyzer_enabled: false
(operator lightweight protocol, `ca3_skipped: true`, reason: operator).

## Decision

Обе развилки WIP Debt task #5 закрываются **подтверждёнными, но уточнёнными**
proposed-дизпозициями:

### D-1 · BLG-sess-v3--1 → `superseded`

- `status: open → superseded` ( unanimous, SUBJ-001).
- `superseded_by: sess-v3-opening-consilium + R1–R4 serial focused windows (2026-12-01)`.
  Ссылка на консенсус + **явное перечисление** материальных носителей процесса
  (5 сериальных сессий: sess-v3-opening-consilium, sess-v3-r1-skeleton-fix,
  sess-v3-r2-crash-resume, sess-v3-r3-guard-rails, sess-v3-dogfood-v2), observable
  в WIP.md Archived + engine pins. Generic «consensus» без перечисления — отвергнуто
  (R&S high: будущий ревизор не найдёт подтверждающий артефакт).
- Annotation: форма precedent sel-1 `sess-v3-debt-blhg (2026-12-02, operator approve) —
  <one-line rationale>`; superseded ≠ resolved различим визуально по ключу
  `superseded_by:` (HCD compromise). Disposition-only annotation допустима
  (reopen_criteria для superseded не требуется — Architect medium).
- Масштабируемость процесса при новом batch intake >4 классов (HCD OQ) — Accepted Risk:
  сериальные окна масштабируются по зонам; не блокер закрытия.

### D-2 · BLG-sess-v3--6 → `resolved` + собственные reopen_criteria

- `status: open → resolved` (**не deferred**; 3:1 → unanimous after Round 1).
  Семантика service-contract: `resolved` = core claim verified by evidence — конвенция
  институционально применена; `deferred` резервирован за отложенными mitigation
  (кейс sel-1: prose→code), здесь же «реализация» = сам консенсус. `deferred` создал бы
  обратный phantom progress — визуально открытую запись при работающей конвенции
  (HCD критический аргумент; R&S уступил).
- **Обязательные атрибуты** (защита от самозамыкания defect class — critical finding,
  все 4 роли): `reopen_criteria: повторное применение cosmetic-resolved без
  chained-linked entries / reopen_criteria / deferral_expires к любой backlog-записи`
  + `deferral_expires: 2027-03-02 (+90d)` — по образцу sel-1 (backlog L119–120).
- Annotation обязана содержать: (a) self-applicable фразу (Architect high, compromise 1):
  «closure-convention applied to this entry itself; future entries exhibiting this
  finding shall carry reopen_criteria»; (b) multi-instance evidence: «convention
  demonstrated on chained entries BLG-sess-sel-1 (resolved, full chain) +
  BLG-sess-sel-2/sel-3/swi-3 (open с criteria)» (Ops medium, R&S); (c) краткий
  checklist применяемой конвенции (R&S Round-1 medium): chained-linked-entries present?
  reopen_criteria defined? deferral_expires set? — чтобы reader применял без поиска
  оригинала.
- Single positive demonstration признана достаточной при high severity + measurable
  reopen_criteria (converged Architect/HCD; promotion-style 2/3 — только для изменения
  taxonomy/critical).

### D-3 · Governance-маршрут исполнения (SUBJ-004)

- Статус-patch существующих backlog-записей = **bullet-edit оркестратора в атомарном
  коммите консенсуса с operator diff review** — канон, прецедент commit `d1d467e`
  («orchestration-layer status patch per schema»), закрыто фактчекингом обеих OQ Ops'а.
  `extract_project_findings.py` — только аппенд новых записей; патч-режим НЕ создавать
  (Maximum simplicity). Backlog — implementation file (AGENTS.md §1.6), вне Documenter.
- Единый атомарный коммит: backlog patch + consensus-doc + WIP update (single-commit
  invariant; Ops verdict, Architect отказался от A/B-разноса для финального пакета).
- `justification_hash` обеих записей **не трогать** (immutable evidence trail, OP-3).

### D-4 · Отложено: предикат `backlog-superseded-by`

- Проверка «superseded ⇒ superseded_by present» (+ annotation-date-format) —
  **debt-task #7**, НЕ этот changeset (unanimous: Ops «после двух успешных superseded
  sample», R&S «defer», Architect «advisory stub precedent guarantee-marker»).
  Маршрутизируется в WIP план.

## Subjects Outcomes

| Subject | Outcome |
|---|---|
| SUBJ-001 (--1 disposition) | **agreed** — superseded + explicit R1–R4 enumeration |
| SUBJ-002 (--6 disposition) | **agreed** — resolved + reopen_criteria + deferral_expires + self-applicable note |
| SUBJ-003 (annotation forms) | **agreed** — precedent-sel-1 form, visually distinct superseded_by/resolved keys, checklist inline |
| SUBJ-004 (changeset & governance route) | **agreed** — orchestrator bullet-edit, single atomic commit, predicate → debt #7 |

## Task Findings (merged)

- [critical][SUBJ-002] --6 resolved без reopen_criteria = самозамыкание defect class
  phantom progress; audit replay не выявит (converged: A/R&S/HCD). → закрыто D-2 атрибутами.
- [high][SUBJ-001] --1 superseded с generic-ссылкой теряет provenance → закрыто D-1
  перечислением носителей.
- [high][SUBJ-002] --6 без self-applicable фразы читается как ординарный resolved-item
  (Architect R2) → закрыто D-2(a).
- [high][SUBJ-004] extract tool append-only; «extract tool» в consensus sel-1 относился
  к новым записям → закрыто D-3 (прецедент d1d467e).
- [high][SUBJ-003] annotation без format-guard — evasion-поверхность low-severity →
  routed to debt #7.
- [medium]×4 (OP-3 reactive; --6 «convention demonstrated ≥2×» note; self-ref checklist;
  WIP.md unstable carrier) → учтены в D-2/D-3 или routed to debt #7.
- [low]×3 (visual triage; justification_hash recomputability — code-Moderator; template
  note) → Accepted Risk / routed.

## Project-Wide Findings (promotion gate, operator verb block)

- [ ] 1 · BLG-sess-v3-debt-blhg · [low] · Backlog status-patch canon not written down:
  future operators may not know bullet-edit (not extract tool) is the canonical route for
  existing-entry mutations · why: governance knowledge lives only in commit d1d467e
  message + this consensus; propose one-line note in session-task-brief-template.md or
  tools/README backlog section · **operator: DISMISS** (2026-12-02)

*(1 mark received, 0 retained — operator DISMISS: 1; nothing else marked by roles in
Phase 2–3. Not promoted to backlog; governance-route knowledge remains in D-3 of this
consensus + commit d1d467e precedent.)*

## Action Items

- [ ] scope: task — Execute D-1/D-2 backlog patch + WIP task #5 closure per D-3 route
  (single atomic commit after operator approve).
- [ ] scope: task — Register debt-task #7 (`backlog-superseded-by` +
  annotation-date-format advisory predicates) in WIP.md plan.

## Critical Findings Downgraded

None (all criticals carried valid justifications; none downgraded).

## Open Questions

- (informational, Accepted Risk) Масштабируемость сериальных окон при intake >4
  классов — пересмотреть при первом batch-intake кейсе.

## References

- WIP.md task #5 (строки 71–76) — целевая задача.
- sessions/sess-v3-sel-1-closure/consensus-doc.md — closure convention.
- archive/sessions/sess-v3-opening-consilium/consensus-doc.md — origin --1, R1 resolution.
- backlog/project-backlog.md — entries BLG-sess-v3--1, BLG-sess-v3--6, BLG-sess-sel-1..3.
- docs/spec/service-contract/index.md §Action Item — статусный enum, Emergence-правило.
- commit d1d467e — governance precedent status-patch.

## Footer

Backlog visibility: Active BLG — BLG-sess-v3--1 → **superseded**, BLG-sess-v3--6 →
**resolved** (патч ожидает операторского approve, D-3); resolved since previous session:
BLG-sess-sel-1 (sess-v3-sel-2-markers, prior). Escalations: none. Clarifications: pending.
