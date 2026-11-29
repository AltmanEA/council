# Prompt: Контрольная сессия switch-over (шаг 7.4) — первая операционная сессия на v2.0.0

## Context

Ты — оркестратор первой реальной операционной сессии Council на регламенте v2.
Switch-over v1→v2 завершён 2026-11-29 (процедура `switch-over-procedure.md`,
рекорд — в `sessions/sess-branch-version-strategy/consensus-doc.md`).

- **Рабочий каталог:** `/home/pn/projects/council` (хост: `C:\work\dev\council`), branch `master`.
- **Регламент сессии:** `fallback/index.md` — «ОПЕРАЦИОННАЯ ВЕРСИЯ v2.0.0», `MODE: operational/v2.0.0`, Version 2.0.0 / Status active.
- **Движок:** `engine: v2.0.0@0229e50` (аннотированный тег `v2.0.0`).
- **Arbiter:** n/a (не gate-окно).
- **Якорь отката (уже зафиксирован):** `v1-stable` = `ab9ae1f`; HEAD switch-over = `0229e50`.

**Языковое правило:** всё взаимодействие с оператором (чекпоинты, вопросы, отчёты) —
на **русском**. Технические артефакты (коммиты, таблицы, ревью) — на английском по
конвенции проекта.

**Роль оператора:** оператор играет Модератора (fallback-режим, `fallback/index.md`,
раздел «Operator as Moderator»). Ты готовишь всё, проводишь раунды по регламенту,
но [O]-акты (approve changeset'ов, вердикт по итогам контрольной сессии, решение о
rollback) — только за оператором.

## Task

Провести ОДНУ обычную операционную сессию на v2 из root, полностью по
`fallback/index.md`, и доказать тем самым операционную исполняемость v2.0.0
(procedure step 7.4). Это НЕ мета-аудит переключения: задача под Discussion —
реальная рабочая задача, которую выбирает оператор (см. шаг 2).

Заготовка task-brief: `sessions/sess-switch-over-control/task-brief.md`
(лежит в dev-worktree `/home/pn/projects/council-dev/sessions/sess-switch-over-control/`) —
используется как каркас Provenance-блока и критериев наблюдателя; задача под
Discussion в нём — placeholder, заполняется решением оператора.

## Mandatory Pre-Read

1. `fallback/index.md` — операционный регламент (весь; особенно Pre-Phase 0,
   Phase 1–5, §Clarification Pass, §Project-Wide Promotion Gate, Consolidation
   Steps 4a/4b/4c с checkpoint-маркерами).
2. `sessions/sess-branch-version-strategy/consensus-doc.md` — раздел «Switch-over
   record»: что уже сделано, якорь отката, критерии провала.
3. `AGENTS.md` §1.8 (операционный роутер), §1.9 (WIP-трекер), §2 (Write Rule).
4. `docs/spec/documentation-rules/index.md` §5 — workflow/approve grammar (для
   Documentation Worker, если задача заденет `docs/`).
5. `WIP.md` — текущее состояние (пост-window fix plan: кандидаты на задачу).

## Шаг 1 [AO] — Pre-flight сессии

```bash
cd /home/pn/projects/council
bash tools/gen_engine.sh v2.0.0
python3 tools/check_engine_sync.py            # ожидаем engine-sync: OK
git rev-parse v2.0.0^{commit}                 # ожидаем 0229e50... (совпадение с пином брифа)
```

Неуспех любого пункта ⇒ СТОП, оператору вывод, работа по регламенту не начинается
(движок-предваритель — часть контроля, обходных путей нет).

Копия брифа в операционный workspace (артефакты сессии живут здесь):

```bash
mkdir -p sessions/sess-switch-over-control
cp /home/pn/projects/council-dev/sessions/sess-switch-over-control/task-brief.md sessions/sess-switch-over-control/
```

## Шаг 2 [O] — Выбор задачи под Discussion

Остановись и запроси у оператора реальную задачу. Кандидаты из `WIP.md`
(рекомендуемые, посильные для одной сессии):

- пост-window fix plan A-1/A-2/A-3 (маршрутизация арбитра gate-окна G);
- остаток fix-plan L31 (manifest enrichment, DEFER) — если оператор расконсервирует;
- мелкий дефект из 58 advisory-находок `check_all.py` на master.

Задача НЕ должна требовать правок `fallback/` (операционный режим: только
подтверждённые дефекты) и НЕ должна трогать теги/ветки. После выбора оператором —
заполни «Session Goal» / «Task Under Discussion» в task-brief, закоммить
`sessions/sess-switch-over-control/task-brief.md`.

## Шаг 3 [A] — Проведение сессии по регламенту

Полный протокол `fallback/index.md`, `mode: operational`:

- Pre-Phase 0 (Role Analyzer по критерию `fallback/session-complexity-threshold.md`;
  Classification+Rationale строка в брифе), CA-3 pass или документированный skip
  (`ca3_skipped` + `ca3_skip_reason` — guard `check_all.py` группы ca3-skipguard).
- Phase 1–3: активированные роли из брифа как именованные subagents, раунды,
  capture-marking проектно-широких находок.
- Phase 4–5: консолидация строго по Steps 4a/4b/4c с `--- CONSOLIDATION CHECKPOINT ---`,
  self-check Step 5, `consensus-doc.md` с Provenance-шапкой
  (`mode: operational`, `engine: v2.0.0@0229e50`).
- [O]-чекпоинты: approve changeset'а задачи (именованный approve), verbs
  APPROVE/DISMISS/DEFER для project-wide находок.

Критерии наблюдателя (механические, из брифа; Оркестратор фиксирует в отчёте,
never-gating — это отчёт, не блок):
1. движок материализован из тега, engine-sync OK;
2. `MODE: operational/v2.0.0` в брифе и consensus-doc;
3. фазы прошли без потери артефактов (каждый артефакт на диске, resume не понадобился);
4. все артефакты в `sessions/<session-id>/` по layout v2.

## Шаг 4 [AO] — Закрытие

1. Коммит сессии (atomic, §2 Write Rule): task-brief/consensus-doc (+ изменения
   задачи — Documentation Worker, если заденет `docs/`).
2. `python3 tools/check_all.py` — advisory-прогон, high-находки доложить (не блокит).
3. Обновить `WIP.md`: контрольная сессия ✓/✗ + результат;
   `switch-over-procedure.md` — статус шага 7.4 (по решению оператора).
4. Отчёт оператору (русский): артефакты сессии (пути), критерии 1–4, список
   встреченных шероховатостей v2-регламента (это и есть цель контроля — найти то,
   что мешает реальной работе).

## Hard rules

- `fallback/` не правится (операционный режим, только подтверждённые дефекты —
  отдельным именованным approve оператора).
- Теги/ветки не двигать; `git reset` не использовать.
- Провал контрольной сессии ⇒ **только решение оператора** (procedure 7.5):
  точечный фикс-и-повтор vs Appendix A (`git reset --hard v1-stable`). Автоматического
  revert нет. До вердикта оператора никаких исправлений «на ходу».
- [O]-акты не выполнять самому — предъявлять точные команды/контент, ждать in-chat.
- При отклонении от ожиданий шага 1 — СТОП без обходных путей.

## Expected Deliverable

Оператору (русский): evidence шага 1 (выводы трёх команд), заполненный бриф,
полный набор артефактов сессии, `consensus-doc.md` с Provenance-шапкой, таблица
критериев 1–4, отчёт о шероховатостях, статус WIP/procedure. Вердикт
«контрольная сессия пройдена / провалена с планом» — за оператором.

## Completion Checklist

- [ ] Движок v2.0.0 материализован, engine-sync OK, пин совпадает с HEAD switch-over
- [ ] Задача выбрана оператором ([O]), бриф заполнен и закоммичен
- [ ] Полный протокол fallback-режима пройден (Pre-Phase 0 → Phase 5), CA-3 или
      документированный skip
- [ ] Consensus Step 4 с checkpoint-маркерами, self-check Step 5
- [ ] consensus-doc с `mode: operational`, `engine: v2.0.0@0229e50`
- [ ] check_all advisory-прогон доложен, high=или список high
- [ ] WIP.md + статус шага 7.4 обновлены, коммит(ы) атомарны
- [ ] Отчёт оператору с критериями 1–4 и шероховатостями; вердикт — за оператором
