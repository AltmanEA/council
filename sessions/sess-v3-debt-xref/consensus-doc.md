# Consensus Document — sess-v3-debt-xref

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-xref

## Outcome
**Resolved** — 4/4 roles Status=agree (Phase 2: 3× agree + 1× concerns; Discussion Round 1:
4× agree, converged). Classification: Moderate (noise-triage disposition, read-only analysis,
primary path is a WIP annotation only; fully revertable). One discussion round used. Roles:
Architect, Reliability & Security, Human-Centric Designer, Operations Engineer (extended).
`analyzer_enabled: false` (operator lightweight protocol, `ca3_skipped: true`, reason: operator).

## Decision

WIP Debt task #6 закрывается **гибридной дизпозицией**, обе подпопуляции низкочастотного
cross-ref-шума принимаются как управляемый advisory-шум; материальных правок `docs/` в
основном пути нет (изменение — только WIP-аннотация оркестратора). Ключ — различение двух
разнородных классов шума и единый наблюдаемый reopen-порог вместо безмолвного «accepted».

### Измерение (обновляет WIP-оценку «~50»)

`check_all.py` = **66 findings**: `ambiguous-section-reference/low` = **33**,
`unresolved-reference/low` = **24**, `exempt-reference/low` = **4` (не шум — корректные
exempt `fallback/index.md`, AGENTS.md §1.6), `brief-header/medium` = **5` (debt #3, вне объёма).
Предмет task #6 = **57** low (33 + 24).

### D-1 · Подкласс ambiguous §Name (33) → **accept-as-structural** (unanimous)

- `Phase 5 Extension` ×9, `SessionManifest` ×6, `Core Principles` ×4, `Pre-Phase 0` ×3,
  `Principles` ×2, `ConsensusVerdict` ×2 (топ-6 = 26/33), + 7 единичных токенов.
- Причина структурная: единые токены заголовков/терминов в spec↔guide парах + общий
  глоссарий → corpus-wide ≥2 совпадения по построению. Файловая привязка = anti-pattern
  (повышает связность; Architect, §2.3 type-scoping) и **небезопасна**: привязка, не
  попавшая в заголовки цели, поднимает LOW→broken-anchor **HIGH** (check_all L1010–1032;
  R&S high). При батче из 33 даже 3% ошибок ≥1 ложный HIGH = расширение поверхности долга,
  нарушение «debt-коммит обязан уменьшать поверхность».
- Дизпозиция: **принять**, файл-привязку НЕ применять. Наблюдаемость — через D-3 порог.

### D-2 · Подкласс numeric-unresolved (24) → **accept-as-convention** (多数) / **normalize (опция оператора)**

- Все — `numeric §N.N`, разрешаемые только внутри контекста файла; кросс-документные
  (guides→`documentation-rules` §2–§8; единично в specs) → LOW «implementation-style»
  (check_all L1039–1043).
- Конвергенция раунда 1: Architect (инициатор normalize) **уступил** Ops+HCD — §7.2
  регламентирует идентификаторы *документов*, не внутритекстовые секционные ссылки;
  24 правки = ≥6–8 файлов × §7.5 bump × guide-stale ripple без структурного основания.
  Ops: normalize допустим **только если** упакован в существующий DW-прогон пакета
  (иначе → accept). В основном пути DW-прогона нет → **accept по умолчанию**.
- **Резерв (lone dissent R&S, сохраняется для оператора):** R&S считает путь-форму
  (`docs/spec/documentation-rules §2.7`) корректной (§7.2 stable anchor) и reduction
  верифицируемым → рекомендует normalize 24 refs одним DW-батчем. Принимается как
  **операторская опция** (см. Approval Card A-2), НЕ по умолчанию: never-gating low-шум не
  оплачивает DW-run + bumps; reopen-порог (D-3) делает accept наблюдаемым и обратимым, а
  normalize остаётся оправданным отдельным DW-прогоном при пробое порога.

### D-3 · Форма accept-решения + reopen-порог (unanimous, anti-phantom-progress)

Прецедент `sess-v3-debt-blhg` D-2 (accept без reopen-критерия = phantom progress; audit
replay не отличает «стабильно» от «забыто»). WIP-аннотация task #6 **обязана** нести:
- `disposition:` accept-as-structural (ambiguous 33) + accept-as-convention (numeric 24,
  normalize = опция оператора, не выполнена в этом changeset);
- `reopen_criteria:` **`total-low-crossref > 100` OR `any single-token frequency > 15`**
  (значения единогласно от Ops; headroom: сейчас 57 и макс. токен 9 → наблюдаемый запас);
- `deferral_expires:` **2027-03-02 (+90d)** (R&S, зеркалит sel-1/--6);
- acceptance invariant одной строкой: «post-commit `check_all.py` low-count ≤ pre-commit AND
  high-count ≤ pre-commit» — операторская проверка перед marking resolved (R&S; R&S же
  согласился: machine-gate не нужен, tool детерминирован, OP-3 revert покрывает).
- self-applicable фраза: future noise-accept decisions обязаны нести reopen_criteria.

### D-4 · Отклонено / отложено (unanimous)

- **Frequency-tracker guard** — отвергнут (scope-creep, прецедент debt #7 deferred-predicate-
  until-threshold; Maximum simplicity). Наблюдаемость = ручной замер рядом с advisory-прогоном.
- **Строка-политика в `documentation-rules §7`** — отвергнута (3/4: Ops/HCD/R&S). Архитектор
  снял conditional: любая правка файла `docs/` = §7.5 content edit → минимум patch bump +
  DW-run + manifest regen; «non-bump policy annotation» недостижим. Явное решение живёт в
  WIP-аннотации (реализация task #6 acceptance criterion: «Operator decision recorded in
  this task's annotation»), zero-cost. Оператор может добровольно оплатить §7.2 one-liner
  (Approval Card A-3, default NO).

## Subjects Outcomes

| Subject | Outcome |
|---|---|
| SUBJ-001 (ambiguous disposition) | **agreed** — accept-as-structural, no file-binding |
| SUBJ-002 (numeric disposition) | **agreed (accept default)** — normalize preserved as operator option (R&S dissent) |
| SUBJ-003 (accept form + reopen threshold) | **agreed** — reopen_criteria + deferral_expires + invariant, WIP annotation carrier |
| SUBJ-004 (changeset + (b)-risk + guard) | **agreed** — WIP-annotation-only changeset; guard rejected; invariant stated not machine-gated |

## Task Findings (merged)

- [critical][SUBJ-003] accept без reopen_criteria = phantom progress; закрыто D-3 атрибутами
  (converged R&S/HCD/Architect).
- [high][SUBJ-001] (b)-binding LOW→HIGH regression при ошибке цели → D-1 accept (no binding)
  устраняет риск полностью.
- [high][SUBJ-001] (b) top-token uniqueness недостижим corpus-wide (SessionManifest — glossary
  + bold в service-contract) → усиливает D-1 accept.
- [medium][SUBJ-002] numeric accept vs normalize — resolved: accept default (cost), normalize =
  операторская опция (correctness) → Approval Card A-2.
- [medium][SUBJ-004] acceptance invariant не в каноне → stated как операторский критерий
  приёмки, machine-gate не введён (R&S conceded, OP-3).
- [low]×3 (frequency-tracker scope-creep; §7 policy-note cost; absolute-vs-relative порог) →
  D-4 reject / Accepted Risk.

## Project-Wide Findings (promotion gate, operator verb block)

— No cross-session findings. *(0 marks received; ни одна роль не выставила `Project-Wide:`
mark; acceptance-invariant свёрнут R&S в consensus acceptance-criterion, не promoted.)*

## Operator Approval

Операторский approve (2026-12-02): **default-путь** — `A-1=yes · A-2=accept · A-3=no · A-4=close`.
Принят один атомарный коммит (WIP task #6 closure annotation + consensus-doc). `docs/` не
трогается → Documentation Worker не вызывается (§2 Write Rule неприменим: изменения только в
implementation files). Опции A-2 (normalize numeric) и A-3 (§7.2 one-liner) НЕ исполнены;
normalize остаётся оправданным отдельным DW-прогоном при пробое `reopen_criteria` (D-3).

## Action Items

- [x] scope: task — Execute D-1/D-2/D-3: WIP task #6 закрыт (annotation: disposition + counts +
  reopen_criteria + deferral_expires + invariant) — оркестраторский bullet-edit
  (implementation file, AGENTS.md §1.9), исполнено в атомарном коммите после approve.
- [ ] scope: task — (опция A-2, НЕ исполнена; A-2=accept) нормализовать 24 numeric refs →
  путь-форма одним DW-прогоном Documentation Worker; триггер — пробой `reopen_criteria`
  (D-3) либо отдельный операторский запрос. Deferred-путь, не блокер.
- [ ] scope: task — (опция A-3, НЕ исполнена; A-3=no) `documentation-rules §7.2` one-liner;
  исполнять только при отдельном операторском запросе + patch bump через DW.

## Critical Findings Downgraded

None (критических с невалидным обоснованием не было).

## Open Questions

- (Accepted Risk, оператор) Абсолютный vs относительный reopen-порог — абсолютный зафиксирован
  (100/15); пересмотреть при corpus-масштабировании.
- (informational) Порог credibility аудита: когда 57→N low makes reviewers игнорировать вывод —
  пересмотреть при первом пробое reopen_criteria.

## References

- WIP.md task #6 (строки 78–82) — целевая задача.
- tools/check_all.py L1000–1063 — rule-4 cross-ref resolution (bound→HIGH miss; unbound ambiguous→LOW; numeric→LOW).
- sessions/sess-v3-debt-blhg/consensus-doc.md §D-2 — closure-convention / reopen_criteria прецедент.
- docs/spec/documentation-rules/index.md §7.2 (doc-identifier anchors), §7.5 (versioning), §7.9 (link forms).
- backlog/project-backlog.md — BLG cross-ref entries (при необходимости promotion).

## Footer

Backlog visibility: Active BLG — none introduced (0 promotion marks). Escalations: none.
Consensus **Resolved** (operator approve 2026-12-02, default path A-1=yes/A-2=accept/A-3=no/
A-4=close; WIP task #6 closure landed in this commit). Clarifications: closed (A-4=close),
no material questions outstanding.
