# Consensus Document — sess-v3-debt-t7

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-t7

## Outcome
**Resolved** — 4/4 agree. Phase 2: 2× concerns (R&S, Ops), 1× split/concerns (HCD),
1× agree (Architect). Discussion Round 1: unanimous **agree**, converged (no new
positions introduced in round 2; prior ones reaffirmed/adjusted only).

Classification: Moderate (two sub-predicates in an existing rule group; code small &
revertable; read-only analysis + a ~8-line activation + a stub registration). One
discussion round used. Roles: Architect, Reliability & Security, Human-Centric
Designer, Operations Engineer (extended). analyzer_enabled: false (operator lightweight
protocol, `ca3_skipped: true`, reason: operator).

## Decision

Развилка WIP Debt task #7 (строка 89) решается как **STAGED ACTIVATION — раздельные
пути двух sub-predicates в одном changeset'е**, НЕ сплошной defer и НЕ сплошной activate:

### D-1 · pred1 `superseded ⇒ superseded_by present` → **ACTIVATE NOW**

- Advisory sub-predicate внутри `check_backlog_schema()` (`tools/check_all.py`,
  ~8 строк, по образцу существующих `_REQUIRED_FIELDS`/enum-проверок): запись со
  `status: superseded` обязана нести bullet `superseded_by:`.
- Ceiling **medium, never-gating** (unanimous; OP-3 commit-audit остаётся контролем).
- **Zero-noise today:** единственная superseded-запись `BLG-sess-v3--1` уже несёт
  `superseded_by:` (backlog L150–151) → приёмочный инвариант «текущий корпус чист»
  выполняется (0 findings по правилу, baseline сохранён).
- **Обоснование активации (conceded R&S+Ops):** deferral делает предикат
  *unfalsifiable-by-design* — пока guard выключен, негативный образец
  (`superseded` без `superseded_by`) никогда не будет пойман и не накопится; порог
  «≥2 успешных superseded-образца» из D-4 **не может наступить сам**. Все четыре роли
  признали deadlock (Ops — high, R&S — low); «defer forever» при high-находке
  самопротиворечиво.

### D-2 · pred2 `annotation-date-format` → **STUB NOW, ACTIVATE LATER**

- Зарегистрировать именованный, **inert** (returns empty / skip) sub-predicate
  `annotation-date-format` (warn-low, never-gating) — прецедент stub-then-activate
  `guarantee-marker` (BLG-sess-sel-1). Полный предикат НЕ выкатывать сейчас.
- **Hard precondition к активации (unanimous):** НИКАКОГО монolingual (ISO-only)
  enforcement на двуязычном корпусе. Активируемая форма принимает ISO `YYYY-MM-DD`
  **И** русскую длинную форму `D месяц YYYY г.` (frozen-set месяцев, прецедент
  `_KNOWN_PIN_ALIASES`), и — по D-4 — валидирует *форму* даты, флагая только реально
  битые значения, а не «не-ISO».
- Обоснование stub (vs build-now): стоимость не «~8 строк», а frozen-set (12 имён) +
  dual-pattern regex + двуязычные фикстуры + README prose = отдельный changeset
  (Ops); R&S: «строить whitelist по одному образцу — угадывание»; корпус RU-дат
  наблюдаем, но корректный shape-validator требует тестов → staged.

### D-3 · Объём changeset'а / маршрут (SUBJ-004)

- **Один changeset, два numbered-check'а (9 и 10) внутри `check_backlog_schema()` под
  существующим rule group `backlog-schema`** (не отдельная группа; Architect+Ops
  converged: `--rule backlog-schema` фильтрует оба вместе = нужная observability-граница;
  отдельные коммиты фрагментировали бы покрытие).
- **Раздельные lifecycle:** pred1 активен сразу; pred2 ships inert (`if`-guard / stub-fn).
  Реализация — **implementation-skill цикл** (pred1: test author → code author → test
  runner → analyst; предсказуемо 1 итерация для ~8 строк; pred2 stub — тривиален).
- **tools/README.md §Rule coverage** — строка `backlog-schema` обновляется в ТОМ ЖЕ
  коммите (prose-contract §1.7).
- **WIP.md task #7** → `[x]` DONE с аннотацией staged-решения (bullet-edit, вне Documenter).
- Приёмка: `check_all.py --rule backlog-schema` — (a) флагит superseded-без-superseded_by
  (синтетический негатив в тесте), (b) НЕ флагит текущий корпус (0 findings; RU-дат
  pred2 не касается, т.к. inert), (c) unit-тесты: pred1 позитив/негатив; pred2 stub
  зарегистрирован и возвращает пусто.

## Subjects Outcomes

| Subject | Outcome |
|---|---|
| SUBJ-001 (defer-vs-activate; порог ≥2) | **agreed** — deadlock признан; pred1 активируется сейчас, порог отменён как unreachable-триггер |
| SUBJ-002 (pred1 superseded⇒superseded_by) | **agreed** — ACTIVATE now, medium, never-gating, zero-noise |
| SUBJ-003 (pred2 annotation-date-format + двуязычие) | **agreed** — STUB now; активация только после bilingual shape-validator (hard precondition: no ISO-only) |
| SUBJ-004 (объём/marшрут/приёмка) | **agreed** — один changeset, checks 9/10 в backlog-schema, pred2 inert; implementation-цикл; README same-commit |

## Task Findings (merged)

- [critical→resolved][SUBJ-001] self-referential deadlock порога «≥2 superseded-образца»
  (converged: Architect high, Ops high, HCD low, R&S low; conceded в раунде) → предикат
  unfalsifiable в deferral → **закрыто D-1 (activate pred1)**.
- [high][SUBJ-003] ISO-only `annotation-date-format` флагит корректные RU-аннотации
  (`2 декабря 2026 г.`, BLG-sess-v3--5) = false-positive + alert-fatigue (converged все 4;
  promoted to high) → **закрыто D-2 (stub; активация только bilingual shape-validator)**.
- [medium][SUBJ-002] phantom supersession (superseded без provenance) через bullet-edit
  (R&S: узкая поверхность, detectable via OP-3 commit-audit; ceiling medium достаточен) →
  **закрыто D-1**.
- [medium][SUBJ-004] предикаты — «два разнородных concerns»; не паковать lifecycle →
  **закрыто D-3** (один changeset, но pred2 inert / независимый revert).
- [low]×3 (frozen-set RU spelling-варианты; «soft ceiling» на число concurrent advisory
  правил; `superseded_by` conditional-in-`_REQUIRED_FIELDS` — оставлено вне scope) →
  Accepted Risk / routed (см. Open Questions).

## Project-Wide Findings (promotion gate, operator verb block)

— No cross-session findings. (Ни одна роль не аннотировала находку `Project-Wide:` в
Phase 2–3; все находки task-scope.)

## Action Items

- [ ] scope: task — implementation-skill цикл: pred1 activate + pred2 stub в
  `check_backlog_schema()` (checks 9/10) + unit-тесты + tools/README §Rule coverage
  (тот же коммит) — после операторского approve (OP-1).
- [ ] scope: task — по завершении: WIP.md task #7 → DONE (staged-аннотация); предикат
  `annotation-date-format` остаётся зарегистрированным stub'ом с явным reopen-триггером
  «bilingual shape-validator реализован».
- [ ] scope: task — follow-up changeset для pred2-активации (RU-month frozenset +
  dual-format shape-validator + двуязычные фикстуры) — отдельный цикл, не блокер.

## Critical Findings Downgraded

None. (Находка SUBJ-001 критичной не заявлялась — deadlock задокументирован как
high/structural; ни одна role-находка не снижена.)

## Post-Council Clarifications

Operator answered all three (2026-12-03): **Q1=a, Q2=a, Q3=a** — brief not amended
(answers confirm the decided dispositions; no position deltas → no learning round).

- [x] Q1 (Reliability & Security): Как часто реально происходит manual bullet-edit
  backlog за квартал? Если близко к нулю — достаточен ли вообще commit-audit (OP-3)
  вместо medium-ceiling для pred1? · why: влияет на нужен ли pred1 как код или хватит
  prose-конвенции в шапке backlog · Options: (a) предположить low-freq, оставить medium
  pred1 (cheap, активируем); (b) снизить pred1 до warn-low; (c) prose-only convention.
  · **Answer: (a)** — pred1 остаётся medium (дешёв, zero-noise, механическая гарантия).
- [x] Q2 (Human-Centric Designer): Финальная семантика pred2 при активации —
  shape-validator, принимающий ISO **и** RU и флагaющий только битые даты, или
  ISO-нормализация (flag non-ISO как debt)? · why: определяет объём follow-up
  changeset'а pred2 · Options: (a) shape-validator (converged на раунде, рекомендовано);
  (b) ISO-normalize enforcement. · **Answer: (a)** — follow-up = bilingual shape-validator.
- [x] Q3 (Architect): Нужны ли в RU-month frozen-set исторические/сокращённые варианты
  написания месяцев, или полной генитивной формы достаточно для всего текущего корпуса?
  · why: completeness whitelist'а перед активацией pred2 · Options: (a) полная форма
  достаточно; (b) добавить abbreviations. · **Answer: (a)** — полная родительная форма;
  расширять `_RU_MONTH_NAMES` по факту появления нового написания.

## References

- WIP.md task #7 (строки 89–93) — целевая развилка.
- sessions/sess-v3-debt-blhg/consensus-doc.md D-4 — источник defer-решения («≥2 samples»).
- tools/check_all.py `check_backlog_schema` (L1343) — предикат-хост; `_KNOWN_PIN_ALIASES`
  (frozen-set precedent); `guarantee-marker` stub (L176, L2329+).
- backlog/project-backlog.md — BLG-sess-v3--1 (L150–151, единственная superseded, несёт
  superseded_by); BLG-sess-v3--5 (RU long-form date).
- docs/spec/service-contract/index.md §Action Item — Emergence-правило (superseded_by).

## Footer

Backlog visibility: Active BLG — без изменений (этот changeset не патчит статусы
backlog-записей; pred-активация = tooling). Escalations: none. Clarifications: pending
(3). Предикат pred1 активируется после операторского approve (OP-1).
