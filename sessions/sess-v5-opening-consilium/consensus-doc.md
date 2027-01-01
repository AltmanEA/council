# Consensus Document — sess-v5-opening-consilium

## Provenance (копия шапки task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a11
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v5-opening-consilium

## Decision

v5 принимается как цикл «сделать роли Council обучаемыми» (операторский тезис R1, 2026-12-21): ядро ролей (locked Core: Architect, Reliability & Security, Human-Centric Designer; Operations — базовый набор) обучается внутри проекта Council, extended-роли (уровень активации по задаче из `protocol-core`) — на внешнем хост-продукте (установка через `dist/RUNBOOK.md`), части цикла реализации (конвейер `.agents/skills/implementation/`) — тоже на хосте; цикл планируется размеченной трёхзонной картой в WIP.md (носитель-прецедент consilium v4) с обязательным содержанием: определением носителя обученности, трёхпольным критерием «роль обучена», dist-позицией с триггером и легендой зон/статусов; без любого из четырёх пунктов окна не открываются.

## Rationale
- Конвергенция 4/4 (раунд 3): тезис связен только с назначенным носителем «выученного» — свёрнут на один объект: секция ролей в `draft/index.md` под freeze-пином (тег `draft-freeze-<N>`+sha); отдельный журнал ролей отклонён по Maximum simplicity (R&S r3); доказательство — только tracked-артефакт (consensus-doc квалифицируемого окна на `v4.0.1@c65c2a11`), untracked-рецензии доказательством не являются.
- Конвергенция 4/4: критерий «роль обучена» = три поля (1) носитель с пином, (2) ≥1 completed сессия-доказательство на движке v4.0.1, (3) negative-check (обученное поведение НЕ срабатывает); не хватает любого ⇒ статус «учится». Observable через pointer на gate-артефакт, без новой метрики в WIP (HCD r3 принимает; закрывает self-witness — свидетель приёмки окно, не роль).
- Конвергенция 4/4: два разных «хоста» разделены в шапке карты (Хост A = workspace Council: черновик+окна; Хост B = внешний продукт через dist/RUNBOOK, контейнер `.council/` read-only). Зона B не схлопывается в зону A: текст R1 определяет объект ядра, но не делает Council хостом для extended-ролей; extended-роль, «обученная» на профиле самого Council, = wrong-generalization (прецедент contamination BLG-sess-fix-1). Зона B пуста до первого внешнего хоста, но грамматически жива; transfer probe отложен до реального хоста, synthetic-probe — только cheap-fallback с пометкой `probe-synthetic` (Architect r3 OQ1 закрыт голосованием против синтетики как достаточного).
- Конвергенция 4/4: contamination-норма входит в карту зоной-1 prose-позицией с владельцем (оркестратор) и acceptance event = первое применение (первая promotion-запись с хвостом `profile: <host>` либо явное «применений пока нет»); schema `extract_project_findings.py` в v5-opening не меняется (R&S).
- Конвергенция 4/4: gate-объект v5 наследует прецедент v4 — вердикт арбитра по dogfood-окнам (`arbiter: v4.0.1@c65c2a11`), без отдельного метрического порога «доказуемого обучения»; в verdict-чеклист включена строка достаточности карты (4 обязательных пункта) и строка «у каждой заявленной обученной роли все три поля присутствуют».
- Налог на цикл ( Ops): платёжеспособен при капах «1 активное окно / ≤6 оконных позиций зоны gate» как standing rule с исключением через точечный approve оператора; тяжёлые позиции (dist, зона C, tools-трек) выведены за кап — окна платят налог только за пачки `draft/`.
- Disposition R2 исполнена: пост-gate пачка T/D/C цикла v4 в карту не перенесена; re-adopt — ровно три находки явными решениями с обоснованием (№2 доability-заметка в шапку; №3 exact-token `_REASON_MARKERS` и №4 kickoff-hash presence — tools-трек, не оконные) плюс одна новая находка текущей сессии (дефект `gen_engine.sh`); остальное — история.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (декомпозиция тезиса, носитель, критерий) | Agreed | носитель = секция ролей draft/ + freeze-пин; три поля; зона B ≠ зона A; зона C отложена |
| SUBJ-002 (карта WIP: формат, легенда, кап, re-adopt) | Agreed | грамматика строки v4 + суффикс приёмки/триггера/диспозиции; статус задаёт зона; легенда 3 строки; кап standing rule; re-adopt №2/№3/№4 |
| SUBJ-003 (объект gate-приёмки, достаточность карты) | Agreed | вердикт арбитра по окнам + чеклист достаточности карты (4 пункта) — нет пункта ⇒ окна не открывать |

## Conflicts & Disagreements
- Синтетический transfer probe (R&S допускал cheap-fallback, Architect — против как ложного доказательства универсальности): разрешено компромиссом R&S r3 — probe отложен до реального хоста; синтетика допускается только с явной пометкой `probe-synthetic` и не заменяет будущий реальный probe.
- Статус-суффикс в строке карты (HCD r2) vs зона-задаёт-статус (проще): HCD сняла суффикс в r3 — зона + чекбокс + обязательный хвост приёмки/триггера/диспозиции.
- Кап как вопрос оператору (Ops r2 OQ1) vs как standing rule карты: свёрнут Ops r3 в правило карты с исключением точечным approve — отдельный вопрос снят.

## Reservations
- **Architect:** locked Core как объекты обучения — карта различает «роль Council-сессии» и «карточка конвейера реализации» в каждой строке; отдельные строки «обучить Architect» появляются только как строки оконного поведения, не сущности.
- **R&S:** contamination-норма обязана быть в карте ДО открытия окон (owner-bearing); BLG-sess-swi-3 не привязывать к trained-ролям (условия ①–⑤ не меняются, known-risk до 2027-03-07).
- **Ops:** dist-пересборка — не window-bearing, владелец оркестратор вне окон; dry-run строго до build (шаг 5 процедуры).

## Session Terms
- **носитель обучения** — объект, в котором накапливается и проверяется «выученное» роли (в v5 — секция ролей `draft/index.md` под freeze-пином).
- **negative-check** — прогон, в котором обученное поведение обязано НЕ проявиться.
- **transfer probe** — проверочная сессия на чужом host-профиле до объявления «обучена».
- **host-профиль** — признаки окружения хоста (стек, docs, tests), определяющие переносимость выводов.
- **promotion-канал** — продвижение project-wide находок в `backlog/project-backlog.md` (Phase 5 Extension).
- **standing rule** — правило карты, действующее без повторного подтверждения; исключение — точечный approve.
- **Хост A / Хост B** — workspace Council (черновик+окна) / внешний продукт с установленным Council.
- **tools-трек** — позиции правок `tools/`, не тратящие оконный кап (окно не открывают).

## Open Questions
1. (оператор, не блокирует) Форма первой пачки правок `draft/` цикла v5 (какие поведенческие правки ролей) — определяет содержимое A1 и момент freeze-5.

## Action Items
- scope: task · единый approved-коммит этапа 4: карта v5 в WIP.md, AGENTS.md §1.8 → v5-роутер (4.0.0→4.1.0) + changelog, `rehearsal-plan.md` v2.2.0→2.3.0 (пины цикла v5), `arbiter-gate-rules.md` current cycle → v5 (арбитр v4.0.1@c65c2a11).
- scope: project · contamination-норма: первая promotion-запись с `profile:`-хвостом либо явное «применений пока нет» (владелец — оркестратор).
- scope: project · tools-трек: exact-token `_REASON_MARKERS`; kickoff-hash presence-предикат; gen_engine alias-коллизия (новая находка).
- scope: project · dist-пересборка v4.0.1 — зона Отложено, триггер «первый оператором подтверждённый фикс `fallback/` после v4.0.1 ИЛИ первая попытка host-установки — что раньше».

## Оркестраторский замер (горизонт D5, редакция 2026-12-11)
Просьб оператора «понять» за сессию: **0**.

## References
- Раунды: review-architect.md / -r3.md, review-reliability-security.md / -r3.md, review-human-centric.md / -r3.md, review-operations.md / -r3.md.
- WAL: wal.jsonl — полные пары starter-ritual, phase2-dispatch, phase3-dispatch, phase5-consensus.
- Прецеденты: consilium v4 `sessions/sess-v4-opening-consilium/consensus-doc.md` (носитель карты, кап ≤6, формат строки); gate v4 `sessions/sess-v4-gate-arbiter/consensus-doc.md` (ре-adopt №2/№3/№4); BLG-sess-fix-1 (contamination); `council/sessions/sess-v4-op-control/consensus-doc.md` (dist-wait).
- Новая находка сессии: `tools/gen_engine.sh` при коллизии semver-тега и алиаса на одном коммите (`v4.0.1` vs `v4-stable`) именует каталог по первому совпадению `describe --exact-match` (кейс-список алиасов в скрипте устарел: только `v1-*/v2-pre-dev`); обход — явный target-dir; фикс — tools-трек T3.

---
Backlog: активно BLG-sess-swi-3 (known-risk, deferral_expires 2027-03-07; обучаемые роли условия ①–⑤ не меняют — решение R&S r3); новых записей нет.

cost: phase2_wall=3m57s · phase3_wall=6m14s · rounds=1 · touchpoints(operator replies)=0 · role_outputs=8 · replays=0
