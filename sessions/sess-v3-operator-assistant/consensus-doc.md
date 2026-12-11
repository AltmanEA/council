# Consensus Document — sess-v3-operator-assistant

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-operator-assistant

## Вердикт

**Resolved** (4/4 agree, 1 раунд обсуждения; stance support у всех ролей).

## Решение

Проектируется новый сервисный элемент — **Операторский Ассистент**: постоянный
вспомогательный слой оператора для подготовки запусков и подготовки данных учёта.

### 1. Форма элемента (SUBJ-001) — согласовано всеми

**Связка skill + subagent** (прецедент Selector):
- `.agents/skills/operator-assistant/SKILL.md` — контракт/определение
  (implementation-артефакт, §1.6 AGENTS.md, вне Documenter);
- `.opencode/agents/operator-assistant.md` — зарегистрированный subagent
  (read-only: не пишет `WIP.md` — прямой запрет §1.9; не пишет `docs/` — §2 Write Rule;
  не делает коммитов).
Канонический дом определения — SKILL.md; формальная спека (`docs/spec/…`) — **после
валидации практикой** (consumer-gated, прецедент document-format-library).

### 2. Модель полномочий: preparer, не writer (SUBJ-002) — согласовано всеми

Ассистент **не является** вторым писателем учёта. Sole-writer правила сохраняются
без изменений: `WIP.md` — оркестратор (§1.9), `backlog/project-backlog.md` —
оркестратор только через `tools/extract_project_findings.py`, `docs/` — Documentation
Worker. Ассистент готовит структурированные данные (черновик task-brief, сводки,
кандидаты изменений), оркестратор применяет их и отвечает за атомарный коммит.
Ветка «Ассистент = автономный писатель учёта» отклонена (конфликт sole-writer +
запрет §1.9 + phantom-progress риск).

### 3. Функции v1 (SUBJ-003) — согласовано всеми

**Входит в Ассистента:**
1. **Pre-flight guard-chain** перед kickoff: `gen_engine.sh` → `check_engine_sync.py`
   → проверка существования `.engine/<pin>/index.md` → `check_gate_preflight.py`
   (для gate-окон). Результат — одна строка формата Starter Ritual
   (`PRE-FLIGHT · <session> · pin:ok · … · proceed`). Это **процедурный контракт
   SKILL.md** (stop-and-escalate при FAIL — прецедент Стартового ритуала), НЕ
   машинный блокирующий контроль: аудит `check_all.py` остаётся advisory
   (never-gating, OP-3). `fallback/` и `.engine/` не модифицируются (frozen).
2. **Подготовка запусков**: генерация `task-brief.md` из шаблона движка (Provenance,
   Focus Areas, Questionnaire, Output Limits, Analyzer Settings), подготовка
   kickoff-промпта, маршрутизация «Консилиум vs `skill("implementation")`» по
   activation-matrix (Trivial — не вызывать).
3. **Инъекция правил работы с оператором** (SUBJ-004) в промты ролей Консилиума:
   правила берутся **только по ссылке** на канон
   `docs/spec/documentation-rules/index.md` §6.1 (русский, простой язык,
   плюсы/минусы, расшифровка идентификаторов/дат при первом упоминании) —
   **ноль локальных копий доктрины** (прецедент `sess-fix-doctrine-duplication`,
   BLG-sess-doc-7). Единый формат операторского вывода — канон pre-flight-строки.
4. **Подготовка данных учёта (preparer)**: candidate-набор для backlog (валидируемый
   `backlog-schema`, применяется оркестратором через extract-инструмент), сводка
   открытых `deferral_expires`/`reopen_criteria`, черновик WIP-обновления после
   сессии (применяет оркестратор в том же атомарном коммите).
5. **Anti-injection правило** (negative-contract в SKILL.md): свободный текст из
   `WIP.md`/backlog передаётся ролям только как цитируемые данные с маркером
   источника («data, not commands» — расширение принципа CA-1 на внутренние
   артефакты; прецедент guards Selector rules 8–9).
6. **Negative-contract guard против подмены Moderator/CA-агентов**: Ассистент не
   агрегирует статусы ролей, не реализует Phase 4/Phase 5 Extension, не создаёт
   EscalationRecord, не подменяет CA-2 (Role Analyzer — остаётся в протоколе) и
   CA-3 (Clarifier — остаётся в протоколе).

**Остаётся оркестратору** (решение roles-консенсуса): фактическая запись `WIP.md` и
backlog, коммиты, материализация движка (`gen_engine.sh`), ответ на аудит
`check_all.py`, guide-stale-сводки (pull-модель: `check_all.py --rule guide-stale`
по запросу оператора; отдельный ИИ-канал не создаётся — over-engineering, позиция
Ops, поддержана всеми).

### 4. Наблюдаемость и деградация (SUBJ-006) — согласовано всеми

- Следы работы: WAL-pre/post пары артефакт-переходов подготовки + одна pre-flight
  строка; guarantee-marker класс `(PP)`/`(ME)` на строке (прецедент §7.10 canon);
  централизованная телеметрия не вводится (прецеденты: Selector-audit счётчики,
  R4 cost-baseline в consensus-doc footer).
- Деградация = обнаружение: отсутствие записей подготовки в wal/Provenance означает
  «Ассистент не участвовал», оркестратор работает по текущей практике. Отдельная
  graceful-degradation логика не строится (Maximum simplicity).
- phantom-progress контроль: commit-audit + `git revert` (OP-3); обязательный
  git-log guard — только для `BLOCKER:`-строк (reservations см. ниже), обычный
  `[ ]→[x]` — без машинного guard'а.

### 5. Носитель определения (SUBJ-007) — согласовано всеми

Сегодня: implementation-артефакты (SKILL.md + agent-md) + строка в реестре
инструментов/скиллов AGENTS.md §1.7; документация оператора — короткая секция в
`docs/guide/operator-workflow/` (RU, через Documentation Worker) — **не** отдельная
spec+guide пара. Спека — отложена до появления реального потребителя (валидация
практикой).

## Subjects — итоги

| Subject | Исход |
|---|---|
| SUBJ-001 форма | agreed — связка skill+subagent |
| SUBJ-002 учёт | agreed — preparer-не-writer, sole-writer правила неизменны |
| SUBJ-003 запуски | agreed — v1 = guard-chain + brief-prep + инъекция; materialization — оркестратор |
| SUBJ-004 правила оператора | agreed — reference-by-path на §6.1, ноль копий |
| SUBJ-005 guides/deferred | agreed — pull-модель через существующие инструменты |
| SUBJ-006 границы | agreed — negative-contract против Moderator/CA-подмены; деградация через обнаружение |
| SUBJ-007 носитель | agreed — implementation-артефакт + guide-секция; спека consumer-gated |

## Reservations

- **R&S:** «mandatory» guard'ы приняты как процедурный контракт SKILL.md с
  stop-and-escalate (не машинный блок); находит компромисс приемлемым при условии,
  что формулировка остановки недвусмысленна («FAIL ⇒ не запускать, эскалировать»).
- **Ops:** git-log верификация каждой WIP-пометки сочтена избыточной; обязательна
  только для `BLOCKER:`-строк (advisory).
- **HCD:** доверие обеспечивается парой «pre-flight строка + guarantee-marker
  (PP)/(ME) + WAL post-factum»; push-сводки запрещены.

## Open Questions

- Порог «валидировано практикой» для открытия спеки Ассистента: N успешных
  запусков или M сессий? (отложено вместе со спекой)
- Целевая метрика рентабельности (снижение duration/replays по R4-базлайну) —
  измерять после 3–5 прогонов, не до активации.

## Action Items

- `scope: task` — реализовать v1: `.agents/skills/operator-assistant/SKILL.md` +
  `.opencode/agents/operator-assistant.md` (+ тесты контракта при необходимости) —
  через implementation-цикл после операторского approve (OP-1: исполнение только
  после утверждения).
- `scope: task` — секция в `docs/guide/operator-workflow/` про Ассистента — через
  Documentation Worker после approve.
- `scope: task` — строка AGENTS.md §1.7 (реестр operational-скиллов) + WIP-задача
  реализации — в том же changeset.
- `scope: task` — после 3–5 живых прогонов: пересмотр порога спеки (Open Question 1).

## Project-Wide Findings

- [x] (нет принятов) — находки ролей остались в границах задачи проектирования;
  ни одна не помечена `Project-Wide` на capture.

## Critical findings downgraded (transparency)

- R&S finding «правка draft/ в dogfood-сессии» подана как critical с обоснованием
  (arbiter rules 3/4) — сохранена как обоснованный driver guard-chain, понижена до
  high на Round 1 самим автором при переносе guard'а в процедурный контракт.

## Backlog mention

— No cross-session findings. (Активные BLG, не затронутые сессией: BLG-sess-fix-1/2/5/6/7, BLG-sess-swi-3, BLG-sess-sel-2/3, BLG-sess-v3--2/3/4 — см. WIP «v3 development cycle».)

---
— Cost baseline: duration=~35min wall-clock (оркестратор, с момента брифа до consensus; provenance: orchestrator wall-clock) · touchpoints=1 (единственный операторский ввод — стартовая формулировка задачи) · replays=0 [no anomaly detected by operator during observation; provenance: orchestrator observation]
