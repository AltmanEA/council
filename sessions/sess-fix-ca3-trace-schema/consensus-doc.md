# Consensus Document

> **purpose:** исправление находки #1 fix-плана серии догфуд (BLG-sess-doc-5,
> critical, оператор APPROVE в run 2): расхождение схемы CA-3 трейса.

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **session_id:** sess-fix-ca3-trace-schema
- **backlog_id:** BLG-sess-doc-5

## Decision
**Однофайловая модель (вариант b) для CA-3.** CA-3 пишет единственный артефакт
`sessions/<id>/service-agents/ca3-clarify.jsonl` (схема `Ca3ClarifyRecord`);
упоминание `ca-run.jsonl` из шага 6 движка удаляется. Generic Observability
(`ca-run.jsonl` для CA-1/CA-2) в `protocol-core` сохраняется как контракт будущего
код-Модератора с явным исключением для CA-3. Ложные claim-vs-truth утверждения о
проверках `check_all.py` де-клантируются. Forward-port в v1 не требуется
(`premise-shift: none`; CA-3 в v1 отсутствует).

Статус: **Resolved** (4/4 agree: Architect, R&S, HCD, Operations Engineer;
конфликтов нет; 1 раунд обсуждения).

## Rationale
- Root cause: шаг 6 движка конструирует «монотонный sequence_id»-трейс в
  `ca-run.jsonl`, тогда как `protocol-core` L116 определяет для этого файла
  СОВСЕМ другую запись (`{timestamp, agent, input_hash, output_hash, decision,
  operator_overridden}`), а законный дом `sequence_id` — `ca3-clarify.jsonl`
  (`service-contract` §Ca3ClarifyRecord). Фактический прогон run 2 писал только
  контентный артефакт — проза движка неверна. (critical, подтверждено 4 ролями)
- Вариант (a) (двухфайловая) отвергнут: расширяет поверхность race-condition и
  post-crash рассогласования (R&S), ложный выбор «куда писать» для оператора-
  исполнителя (HCD), два парсера на одну сущность против Maximum simplicity (Ops).
  Вариант (c) (переименование) отвергнут: маскирует, не лечит; третья сущность.
- Двухсторонний claim-vs-truth (SUBJ-003): `service-contract` L137 («gap-validated
  by check_all.py») и `protocol-core` L116 («Validated by check_all.py») — обе
  проверки отсутствуют в `tools/check_all.py` (1907 строк, проверено). Консенсус —
  ДЕ-КЛАМ, не реализация: BLG-sess-doc-3 (claim-vs-truth checker) — отдельный
  backlog item; consumer (код-Модератор) не существует (consumer-gated);
  Maximum simplicity; commit-audit-as-error-control. Риск silent drift принят
  осознанно как риск dogfood-фазы (прецедент: stdin-injection run 2).

## Subjects with Outcomes
| Subject | Status | Notes |
|---------|--------|-------|
| SUBJ-001 canonical artifact model | Agreed | вариант (b); шаг 6 → только `ca3-clarify.jsonl`, императивно, со ссылкой на схему |
| SUBJ-002 configuration_source | Agreed | убрать пару с `ca-run.jsonl`; формулировка source-oriented, без имени файла |
| SUBJ-003 check_all.py claims | Agreed | де-клАМ обоих утверждений; реализация → BLG-sess-doc-3; advisory forever |
| SUBJ-004 forward-port | Agreed | v1 CA-3 не содержит → draft/spec-only, `premise-shift: none` |

## Changeset (4 файла, ~8 строк, один атомарный коммит через Документатора)
1. `draft/index.md` §Clarification Pass шаг 6: заменить упоминание `ca-run.jsonl`
   на `ca3-clarify.jsonl` (императив + ссылка на `service-contract`
   §Ca3ClarifyRecord; без rationale-прозы — rationale в changelog).
2. `docs/spec/protocol-core/index.md` §Service Agents L116: добавить exception
   clause — «CA-3 does not write to `ca-run.jsonl`; its run records are preserved
   in the content artifact `ca3-clarify.jsonl` per Ca3ClarifyRecord»; де-клантировать
   «Validated by `check_all.py` (advisory)» для generic trace (контракт пустого
   consumer'а — validationdeferred to code-Moderator).
3. `docs/spec/service-contract/index.md` §Ca3ClarifyRecord L137: «gap-validated by
   `check_all.py` (advisory)» → «monotonic per session; manually auditable in
   fallback mode; gap-validation deferred to code-Moderator (advisory)».
4. `docs/spec/service-contract/index.md` §SessionManifest `configuration_source`
   (L213): убрать «Pairs with `ca-run.jsonl` traces»; source-oriented формулировка.

## Reservations
- Нет. Все MATERIAL-вопросы раунда 1 закрыты в раунде 2.

## Action Items
- [ ] A-1: исполнить changeset (Documentation Worker, approve оператора, один
  коммит с trailer `premise-shift: none`); закрыть BLG-sess-doc-5.
- [ ] `scope: project · origin: sess-fix-ca3-trace-schema/reliability-security-specialist · review: review-rs · subjects: SUBJ-004 · severity: low · summary: run 2 ca3-clarify.jsonl has duplicate sequence_id 18 (two answer_merge records) · impact: evidence human fallback violates monotonicity silently; future Moderator validation must cover · hash: sha256:7a5a346f80c3aea5491917f211133437be53a6f67d88cc9e416147e8b7e6d340`
- [ ] `scope: project · origin: sess-fix-ca3-trace-schema/architect · review: review-architect · subjects: SUBJ-001 · severity: medium · summary: fate of generic ca-run.jsonl general-agent trace (CA-1/CA-2) undecided — deferred until code-Moderator exists (consumer-gated) · impact: orphaned Observability contract may rot as next claim-vs-truth instance · hash: sha256:136b1dcdfb98d959457c3a7d43d2d4516b416e35b385af33336b62276bda410f`
- [ ] `scope: project · origin: sess-fix-ca3-trace-schema/reliability-security-specialist · review: review-rs · subjects: SUBJ-004 · severity: medium · summary: crash-corruption rule undefined for pre_phase_0 complete + corrupt ca3-clarify.jsonl · impact: Moderator resume behavior ambiguous on artifact corruption · hash: sha256:31fbcf571e42ffa9264f3e51d08c5e30f2073e84dfd953222c56ec2450a343fc`

## Retrospective Findings (фиксация, не changeset)
- Duplicate `sequence_id: 18` в `sessions/sess-doc-council-conduct-audit/service-agents/ca3-clarify.jsonl` (две `answer_merge`) — нарушение «no gaps or reversals», прошло unnoticed в human-фолбэке. Не правится задним числом (артефакт завершённой сессии — история); будущая валидация — BLG-sess-doc-3 / код-Модератор.
- Learning-эффект HCD: пересмотр собственной severity run 2 (двойственность имён low→high): различие имён артефактов — интерфейс исполнителя, а не текстовая несостыковка.
- Процесс: analyzer (Pre-Phase 0) не запускался — в v1-движке Mode A его нет (задокументированное ограничение режима, не отклонение).

## Open Questions
- Нет (все закрыты; три отложены Action Items'ами выше).

## Critical findings downgraded
- Нет.

---
*Backlog: BLG-sess-doc-5 → `resolved` (closed by this changeset). Project-wide findings
1–3 await operator promotion verb block (APPROVE/DISMISS/DEFER); extraction via
`tools/extract_project_findings.py` pending gate reply. Resolved since last session:
BLG-sess-doc-5.*
