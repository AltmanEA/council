# Session Task Brief — Fix #7: Tool inventory divergence across four sources (SUBJ-003, run 1; fix-list L26)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** n/a (fix-list item, run 1 SUBJ-003; not a BLG entry)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L26 (SUBJ-003, run 1, high):
инвентари инструментов дают несовместимые версии в четырёх местах; операторское
решение серии Q3=A / action A-4 предписывает: **канон `tools/README.md`** +
указатели в остальных источниках + boundary-буллет + freshness-маркер.
Консилиум утверждает итоговый changeset и разрешает три неоднозначных вопроса
(см. Ambiguities). Результат — changeset proposal; лендинг через операторское
step-(5) approve и Документатора (§2 write rule), один атомарный коммит.

## Background (verified at HEAD, 2026-11-28 — claim-vs-truth сверено оркестратором)
- **Диск:** `tools/` содержит **12** операционных инструментов
  (`bump_version.py, check_all.py, check_engine_sync.py, check_forward_port.py,
  classify_bump.py, collect_telemetry.sh, docmeta.py, extract_project_findings.py,
  gen_engine.sh, gen_manifest.py, install-hooks.sh, tests_helpers.py`) плюс
  `hooks/pre-commit`, `tests/`, `archive/`. Буква находки «14 на диске»
  устарела частично: vendor-цепочка (`record_vendor_patch.py`) удалена фиксом
  L25 (`41f21be`) — на момент аудита run 1 было 13+README.
- **`tools/README.md`:** таблица 18 строк (16 операционных + 2 archived-строки
  retired-инструментов). **Подтверждённый дефект (instance BLG-sess-doc-3):**
  строка L25 `| tests/ | (empty after ADR-014…) | removed |` — ложна:
  `tools/tests/fixtures/check_drift/phase4/` существует (10+ файлов мёртвых
  фикстур retired drift-машинерии). Одновременно `impl-guide.md` L162 делает
  `tools/tests/fixtures/` живым DoD-контрактом («fixture dry-run under
  tools/tests/fixtures/») — контракт ссылается на каталог, чья единственная
  проекция врёт про себя.
- **Корневой `tests/`:** 40 активных `.py`-файлов; ни один инвентарь их не
  покрывает и не описывает границу ответственности.
- **`AGENTS.md` §1.7:** перечисляет ~6 инструментов Operational (check_all,
  gen_manifest, docmeta, bump_version, classify_bump, tests_helpers) + retired-
  заметку; НЕ упоминает 6 инструментов (`gen_engine.sh, check_engine_sync.py,
  check_forward_port.py, extract_project_findings.py, collect_telemetry.sh,
  install-hooks.sh`) — часть из них описана в §1.8, что размывает картину.
  При этом §1.7 позиционируется как «Deterministic tools (tools/)» — второй
  источник правды об инвентаре.
- **`docs/spec/documenter-service/impl-guide.md` (спека, 0.6.1):** матрица
  «Component inventory and allocation matrix» даёт 5 script-строк + hook — по
  существу матрица компонентов Документатора, но читается с поверхности как
  третий инвентарь `tools/`; правка — только через Документатора (bump+changelog).
- **Процесс-контекст:** прецеденты фиксов #1–#6 (`sessions/sess-fix-*`);
  #4–#6 шли облегчённым протоколом (Core-4, без analyzer/CA-3, 1 целевой раунд).
  Прошлый фикс L25 (`41f21be`) синхронизировал prose-контракт README — частичная
  подготовка канона уже есть.

## Ambiguities (консилиум обязан разрешить)
1. **Boundary-буллет без критерия.** A-4 требует boundary-буллет (что входит в
   инвентарь `tools/`, что — project/dev tooling: dist-скрипты, `tools/hooks`,
   корневой `tests/`, `archive/`). Открытый вопрос серии прямо говорит: граница
   «Documenter-core vs project/dev tooling» не определена. Варианты: письменный
   критерий в каноне README; отложение с `[open question]`-аннотацией; иной.
2. **Судьба `tools/tests/fixtures/check_drift/`.** Мёртвые фикстуры retired
   машинерии: удалить (recoverable via git, прецедент L25) / архивировать в
   `tools/archive/` / оставить, переписав строку README честно. Учитывать
   DoD-контракт `impl-guide` L162, который ссылается на каталог как convention.
3. **Freshness-маркер: механика.** Варианты: ручная дата «verified <date>» в
   каноне; автоматическая advisory-проверка в `check_all.py` (claim-vs-truth
   сверка таблицы vs листинг `tools/`); ничегонеделание с ссылкой на
   BLG-sess-doc-3. Ограничение: never-gating (severity-потолок advisory),
   Maximum simplicity.

## Focus Areas
- Arch: sole-source структура (канон/указатели), отсутствие четвёртого источника;
 Consistency с prose-contract реестром README (Contract column).
- R&S: claim-vs-truth риск (ложная строка как уже реализованный класс); что
  именно гарантирует канон; never-gating при freshness-механизме.
- HCD: онбординг-поверхность (новичок читает AGENTS.md → должен попасть в канон
  одной ссылкой, без «трёх версий правды»); стоимость поддержки списков.
- Ops: механическая проверяемость (тесты, check_all), объём изменений, baseline
  тестов, dist-потребители README (dist/out копирует README; remap).

## Questionnaire per Role

**Architect:**
- Q1: Где единственное место, описывающее ГРАНИЦУ инвентаря, если критерий
  Documenter-core vs project/dev tooling не определён?
- Q2: Не создаёт ли «канон README + матрица impl-guide» скрытое дублирование
  (матрица тоже перечисляет tools/*.py)?

**Reliability & Security Specialist:**
- Q1: Как канон защищает от повторной порчи (свежая ложная строка), если
  freshness-маркер ручной?
- Q2: Какая severity у claim-vs-truth drift-проверки, совместимая с never-gating?

**Human-Centric Designer:**
- Q1: Какой минимальный текст в AGENTS.md §1.7 даёт онбординг без ложной
  полноты?
- Q2: Как отметить свежесть канона, чтобы это читалось человеком честно?

**Ops Engineer:**
- Q1: Реализуема ли сверка README-таблицы vs листинг `tools/` в check_all.py
  дёшево и advisory-но; какой потолок severity?
- Q2: Что делать с dist-копией README и remap — нужен ли учёт в changeset?

## Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: ~150 lines — brevity encouraged.

## Expected Discussion Rounds
- 1 целевой раунд (облегчённый протокол, прецедент #4–#6) + целевое разрешение при необходимости.

## Protocol (operator precedent #4–#6)
Core-4 (Architect, R&S, HCD, Ops), без Pre-Phase 0 analyzer, без CA-3,
1 целевой раунд. Конфликт, требующий оператора, — вынести в карточку approve.

## Additional Context / Constraints
- `docs/` правки — только через Документатора после approve (§2); канон README и
  AGENTS.md — implementation files (свободная правка, но в том жеChangeset).
- в1/master не трогать (`premise-shift` оценить; ожидание `none`).
- Находка L26 в fix-list — аннотировать `[x]` с итоговой формулировкой (включая
  поправку «14→12» как claim-vs-truth annotation, прецедент L19).
