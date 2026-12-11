# Consensus Document — sess-v3-debt-fix4

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-fix4
- **backlog_id:** BLG-sess-fix-4
- brief_version: 2 (CA-3 amended); discussion rounds: 1; roster: Core×3 + Operations Engineer

## Decision

Plan закрытия WIP Debt task #3 / BLG-sess-fix-4: advisory rule group **`brief-header`** в
`tools/check_all.py`, один атомарный changeset, потолок medium, never-gating.

### Subject outcomes

- **SUBJ-001 (scope) — agreed (4/4).** Узкий scope по операторскому Q1=a: каноническая
  строка `MODE:`/`mode:` у dogfood/gate-брифов; валидация формы пина `engine:`/`arbiter:`
  при присутствии строки (канон `semver@sha`/`draft@sha`, 7+ hex); отвержение alias
  (`_KNOWN_PIN_ALIASES`, параметризованный module-level set с origin-комментарием на
  каждую запись) и placeholder (`draft@9662fb7` — отдельный sub-predicate
  `placeholder-rejection` vs `alias-rejection`; классификация по таксономии брифа,
  concede R&S/Round-1). Обязательное присутствие полей у не-gate брифов НЕ проверяется
  (соответствует шаблону; широкая версия — только через поправку шаблона в `draft/`).
- **SUBJ-002 (exempt легаси) — agreed (4/4) с registered known-evasion trade-off.**
  Предикат «нет Provenance-шапки (`worktree-path:` anchor) ⇒ бриф не сканируется»
  принимается как есть (операторский Q2=a); контрмера уклонения — commit-audit (OP-3).
  Post-cutoff existence-guard отложен к code-Moderator (консенсус раунда: revert
  достаточен сегодня). Evasion tolerance задокументирована в описании правила —
  намеренный trade-off, а не gap.
- **SUBJ-003 (analyzer↔Classification в том же changeset) — agreed (4/4)** (операторский
  Q3=a). Predicates: Complex + `analyzer_enabled: false` без documented reason → medium;
  Moderate + false → low; легаси exempt; regex-tolerant parse, low-confidence → warning.
  Трипвайр stagnation BLG-sess-fix-4 закрывается полным land'ом.
- **SUBJ-004 (организация кода) — agreed (4/4)** (операторский Q5=a). Новая группа
  `_RULES_BY_GROUP["brief-header"]`, переиспользование `_brief_files_under_sessions`;
  ca3-skipguard не переименовывается. Обязательные инварианты реализации:
  1. **exempt-before-parse** — exempt-фильтр исполняется первым, до любого field-parsing
     (иначе regex-парсинг безголовых файлов даст spurious findings; Architect medium);
  2. **header-only extraction** — полеизвлечение останавливается на первом blank line /
     начале тела (прозаические упоминания `draft@9662fb7` в gate-arbiter-1 и брифах не
     должны давать находки: иначе 5→7; Ops addendum + Architect Round-1);
  3. **distinct finding namespaces** — `brief-header-*` префиксы против `ca3-skipguard`;
     предикаты ортогональны (`enable_clarification_pass` vs pin/MODE/analyzer),
     circular self-validation отсутствует (converged 4/4).
- **SUBJ-005 (приёмка) — agreed (4/4).** Ожидаемый набор на живом корпусе = ровно **5**:
  `sess-v3-debt-sel5` (alias `v2-latest@0229e50`), `sess-gate-1/2/3` + `sess-rehearsal-1`
  (placeholder `draft@9662fb7` в поле `engine:`). Легаси-базлайн: 41 безголовый бриф →
  0 находок. Приёмочные команды: `python3 tools/check_all.py --rule brief-header` (crash-free,
  ровно 5), полный прогон без регрессий, tools/README §Rule coverage + inventory — в том
  же коммите (§1.7). Сам тест «ровно 5 при нуле ложных» детерминированно верифицирует
  exempt-before-parse (Ops Round-1).

### Scope correction (операторский Q4=a, прецедент falsified-locus debt-sel5)

Исходный текст WIP task #3 требовал обязательного присутствия `engine:`/`arbiter:` при
dogfood-режимах — это шире официального шаблона (поля опциональны вне gate-окон;
15 легаси-брифов без `arbiter:` конформны). **Scope скорректирован консилиумом**:
WIP task #3 переформулирован оркестратором в том же changeset; «дефекты», которые
породил бы широкий scope, дефектами не являются. Будущий читатель: чистый прогон правила
после закрытия 5 находок = намеренно узкий scope + легаси-exempt, а не «правило удалено»
(доказательство активности: регистрация в `_RULES_BY_GROUP` + строка tools/README,
проверяемая `tools-inventory` advisory).

### Reservations (не блоке́ры)

- **HCD (concerns→не блоке́р):** точная формулировка expected-corpus заметки в
  tools/README («expected findings ≤5 known defects; legacy-exempt = 0») согласуется с
  оператором перед land'ом; static alias list — отметить как будущую tech-debt точку
  роста (mitigation: origin-комментарий на запись — принято Ops).

### Operator decision (disagreement resolved, Conflict Aggregation Rule 2)

- **Unrecognized `mode:` value:** Architect+HCD — предупреждение low; Ops+R&S — молча
  пропускать. **Операторское решение (2026-12-02, approve + warn-low): warn-low** —
  значение `mode:` вне `operational|dev-engine|dev-dogfood` даёт low-находку
  «unrecognized MODE value» (видимость дрейфа/опечатки; advisory, never-gating;
  легитимный новый режим требует обновления списка вместе с поправкой шаблона).

## Task Findings (агрегат)

- [medium] exempt-before-parse порядок предикатов критичен (SUBJ-005/004, Architect) — закрыто инвариантом №1.
- [medium] header-only parsing против прозаических pin-упоминаний 5→7 (SUBJ-005, Ops addendum) — закрыто инвариантом №2.
- [medium] evasion-вектор exempt-предиката (SUBJ-002, R&S/Architect/HCD конвергенция) — принятый trade-off, документирован.
- [medium] смешанный output surface трёх классов проверок — триаж по severity (SUBJ-003, HCD) — снято операторским Q3=a + OP-3.
- [medium] alias-детекция статична (R&S) — закрыто параметризованным `_KNOWN_PIN_ALIASES` + origin-комментариями.
- [medium] prose-contract §1.7 обязательна в том же коммите (Ops/R&S/HCD) — в приёмке.
- [high→downgraded н/т] Architect high по пересечению brief-header/ca3-skipguard — резолв Round-1: предикаты ортогональны, namespaces различны; не дефект.
- [low] analyzer↔Classification наследует circular-trust (неверная классификация → молчаливое уклонение) (R&S) — принято: advisory класс, commit-audit backstop.

## Project-Wide Findings

— No cross-session findings. (Ни одна роль не аннотировала находку `Project-Wide:`;
процессные следствия уже зарегистрированы в существующих backlog-записях.)

## Action Items

- [x] scope: task — реализовать `brief-header` по SUBJ-004 инвариантам + warn-low для
  unrecognized mode (implementation skill цикл), с приёмкой SUBJ-005;
  README-формулировка expected-corpus заметки финализируется при approve пакета кода.
  DONE 2026-12-02: impl-run-2026-12-02T08-10-1 (3 итерации; diff-review отклонил merge
  на итерации 2 — удалён repo-level any_provenance prose-fallback хак, добавлен T13
  анти-хак регресс; acceptance: live 5, unit 21 green, suite 991 OK).
- [x] scope: task — BLG-sess-fix-4 → resolved через extraction tool на закрытии changeset.
  DONE 2026-12-02: status resolved + annotation (оркестратор, Phase-5 write path).

## Critical-downgrade list

— (критических находок не заявлялось).

## Backlog visibility

Active: BLG-sess-fix-4 (open, этот консенсус — план закрытия), BLG-sess-sel-2/3, BLG-sess-swi-3 (unchanged). Resolved since previous session: BLG-sess-v3--5 (sess-v3-debt-sel5).
