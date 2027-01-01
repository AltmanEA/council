# Consensus Document — sess-v4-gate-2-dogfood

## Provenance (копия шапки task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v4@1759b5ba
- **engine:** draft@1759b5ba
- **arbiter:** v3.0.0@3b7ea06
- **pin:** draft-freeze-4
- **draft-guard-kickoff-hash:** b31ab46abe45685d — **guard-finish: b31ab46abe45685d** (независимый пересчёт `_draft_tree_hash_at` на пине; `draft/` за сессию не изменялся, kickoff==finish)
- **verdict:** conditionally resolved (Phase 4: 3/3 support+concerns, ноль blocked, ноль незакрытых critical; оператор approve «Conditionally resolved для sess-v4-gate-2-dogfood» 2026-12-21)

## Status
completed · 1 discussion round (Moderate) · roster: Core-трио (Architect, Reliability & Security, Human-Centric Designer), analyzer off (meta exemption), CA-3 skipped (meta)

## Decision

**Хелперы черновика v4 на пине `draft-freeze-4` образуют проектно непротиворечивую машину сессии (sole-owners + sync-правила явны), но на живом материале окна выявлен класс дефектов «регламент расходится с практикой в именуемых артефактах»; критичного блокиратора нет.** Сверка четырёх хелперов (`session-task-brief-template.md`, `session-consolidation-prompt.md`, `session-complexity-threshold.md`, `koda-execution-mode.md`) с основным `index.md` и с фактическими артефактами сессии 1 этого же окна (`sessions/sess-v4-gate-1-docsep/`: бриф, 6 отзывов, consensus-doc, wal.jsonl как данные) дала шесть сводных находок (реестр ниже) — все направлены в **реестр пачки правок `draft/` ПОСЛЕ gate** (правила 3/4 `arbiter-gate-rules.md`; пачка сдвинет пин — новый freeze+окно по AGENTS.md §1.8). Оркестраторская самокоррекция зафиксирована verbatim: подсказка брифа F1 «COPY-ME блок несёт `MODE: dev-moderator» неточна (значение только в inline-комментарии строки MODE:, закрыто consensus `sess-v4-fallback-primary`); ветки отзывов, опиравшиеся на эту подсказку, отозваны ролью Architect в раунде 3; вывод о четырёх устаревших пинах COPY-ME подтверждён grep независимо.

## Реестр находок (вход арбитру + основа пачки правок draft/ после gate; реестр сессии 1 продолжается со сквозной нумерации 10)
10. [high] (конвергенция 3/3) **WAL-словарь переходов — само-референтная петля**: `index.md` (Durable write contract, строка ~440) требует «`transition` matches the `ATOMICITY-SLOT` label», при этом слоты хелпера консоллидации — только стрелки `Step N → Step N+1` (не имена); живые WAL сессий окна (`phase2-dispatch` и т.п.) не совпадают ни с одним текстом → crash-resume несравним между оркестраторами. Фикс: единая таблица переходов фазовой гранулярности в `index.md` §Durable write contract (sole-owner c sync-правилом), хелпер ссылается по пути; helper line 129 уже выводит 4a/4b/4c за durable-границы — расхождение сужается до гранулярности фаз (SUBJ-002).
11. [high] (конвергенция) **COPY-ME-канон саморечив**: несёт значения v3-цикла (`draft@9662fb7`, `v0.6.1@3d29792`, `pin: draft-freeze-1`) и одновременно запрещает ручную печать значений — слепое копирование даёт «правдоподобно-зелёную шапку» на устаревшем пине. Предикат `brief-header` ловит только литерал-плейсхолдер (`check_all.py:2251`), форму `pin:` не проверяет, модифицированные плейсхолдеры пропускает. Фикс (первичный): механический pattern-set предикат — tools-контур, цикл implementation, REC-4 прецедент; условно HCD: self-documenting сообщения об ошибке (§6.1) + сверка проверяемого набора с каноническим списком полей (не карать легальные non-gate формы `arbiter: n/a`, отсутствие `pin:`). Фикс (вторичный): v4-значения примера в COPY-ME обоих файлов (синхронный коммит) + чеклист подстановки (SUBJ-001).
12. [high-класс, 2 инстанса] **Машинный ритуал с неименованным полем**: `draft-guard-kickoff-hash` используется окном (оба брифа), но grep по дереву движка — 0 вхождений: поле не имеет владельца ни в хелперах, ни в sha-bearing списке §Starter Ritual; аналогично `verdict` в consensus-doc. Фикс-кандидат (конвергенция R&S Q2): kickoff-hash входит в COPY-ME-канон обязательной строкой window-сессий (носитель — brief-template, §Starter Ritual ссылается по пути); `verdict` — post-phase артефакт, отдельная позиция пачки (в шаблон брифа не входит) (SUBJ-001/002).
13. [medium] **Koda-профиль без штампа статуса**: `koda` в workspace отсутствует (read-only probe), профиль описывает неисполнимый путь без пометки — класс «мёртвый режим» как dev-moderator (позиция 2 реестра сессии 1). Конвергенция: одна строка-штамп статуса в таблице профилей `index.md` (не удаление — компромисс Architect/R&S против предпочтения HCD «удаление чище»; R&S сознательно отказался от механического предиката как непропорционального). Просьба к арбитру: пометка «известный дефект, не разрушитель окна» (SUBJ-004).
14. [medium] **Cost-baseline: форма practice против контракта**: footer сессии 1 (`phase2_wall=…`) расходится с формой контракта хелпера (`duration=…`) — high→medium после раунда (0 просьб пояснить = безопасная импровизация, но переносимость между оркестраторами не держится); collision crash-ветки (N/A vs reconstruct-from-inventory) R&S снял в open question арбитру — разные механизмы, не merged (SUBJ-002).
15. [low] **Spoofable + novice-hop**: маркер `"meta"` как подстрока в `ca3_skip_reason` делает проверку analyzer↔Classification spoofable (нужен точный токен); threshold-хелперу не хватает одной проработанной строки-примера v4 (классификация окна Moderate через meta-освобождение видна только из практики) (SUBJ-003).

## Subjects with outcomes
- `SUBJ-001` (task-brief-template): **agreed (conditionally)** — находки 11/12 (COPY-ME канон, kickoff-hash/verdict вне носителя), кандидаты пачки.
- `SUBJ-002` (consolidation-prompt): **agreed (conditionally)** — находки 10/12/14 (WAL-словарь, cost-базлайн); шаг 0–5 сводки исполнимы на материале сессии 1, кромe словаря переходов.
- `SUBJ-003` (complexity-threshold): **agreed** — критерии C1–C3 и мета-освобождение работают на практике обеих сессий; находка 15 low.
- `SUBJ-004` (koda-execution-mode): **agreed (conditionally)** — находка 13 (штамп); cross-ссылочная гниль профиля (`fallback/index.md` ×7) подхватана позицией 6 реестра сессии 1.

## Role reservations (tied to subjects)
- R&S (SUBJ-002): open questions арбитру — collision cost-recovery веток; owner файла таблицы словаря (подтвердить `index.md` §Durable write contract); порог строгости нового предиката.
- Architect (SUBJ-002/001): фикс COPY-ME двух файлов — строго одним синхронным коммитом (sync-канон самого шаблона).
- HCD (SUBJ-001): новый предикат не должен карать легальные non-gate формы; v4-пример обязателен в обеих копиях COPY-ME.

## Task Findings
См. «Реестр находок» 10–15 (сквозная нумерация с реестром сессии 1; ролевая атрибуция — в отзывах r1/r3).

## Project-Wide Findings
— Нет (реестр живёт в consensus-docах окна, extract tool не вызывался; cap ≤3 не тратится — прецедент решения оператора сессии 1).

## Open Questions (передаются арбитру)
1. Cost-recovery collision: `consolidation` N/A-форма vs reconstruct-from-inventory при crash — какая ветка приоритетна (R&S, снято из находок в OQ).
2. Владелец таблицы словаря переходов — подтвердить `index.md` §Durable write contract при пачке (конвергентное предложение,needs утверждение).
3. Строгость pattern-set предиката: набор проверяемых форм (`pin:`, плейсхолдеры, арбитр-pins) — финальная граница за tools-циклом при участии оператора.

## Action Items
- scope: task · реестр 10–15 включён в gate-досье арбитра (сессия `sess-v4-gate-arbiter`); засчитывание — за арбитром (правило 9).
- scope: task · после PASS арбитра: позиции 10–15 в пачку правок `draft/` (позиции 1–9 — consensus-doc сессии 1) → новый freeze+окно по §1.8; позиции 11(предикат) — отдельным tools-циклом (вне draft-пачки).
- scope: task · G3 (реестр трения окна) — по отдельному операторскому запуску (решение «Пауза» 2026-12-21).

## Оркестраторский замер (горизонт D5, редакция 2026-12-11)
Просьб оператора «понять» за сессию: **0** (журнал — эта строка; цитата при N>0).

## References
- Раунды: review-architect.md / review-architect-r3.md, review-reliability-security.md / review-reliability-security-r3.md, review-human-centric.md / review-human-centric-r3.md.
- WAL: wal.jsonl — полные пары starter-ritual, phase2-dispatch, phase3-dispatch.
- Фактчекинг оркестратора: grep `kickoff` по `.engine/draft-freeze-4/` = 0 (поле вне канона — подтверждено); COPY-ME блок: 4 устаревших значения verbatim (строки 20–26 шаблона) + `MODE: dev-moderator` только в inline-комментарии строки MODE:; `check_all.py:2251` — литеральный предикат плейсхолдера; `_draft_tree_hash_at('draft-freeze-4')=b31ab46abe45685d` на finish.
- Живой материал: `sessions/sess-v4-gate-1-docsep/` (данные).

## Термины сессии
(агрегаты блоков ролей; полные таблицы — в отзывах)
- COPY-ME — блок шаблона «копировать дословно, затем заменить значения»; ручная печать запрещена.
- правдоподобно-зелёная шапка — шапка брифа, проходящая проверки формы, но указывающая на устаревший пин.
- ATOMICITY-SLOT — помета хелпера консоллидации «здесь граница атомарной записи».
- spoofable проверка — предикат, обходимый подбором текста (здесь — подстрока «meta»).
- sole-owner — единственный носитель правила/текста; остальные ссылаются по пути.
- pattern-set предикат — проверка по набору допустимых форм вместо сверки с одним литералом.
- cost-baseline — строка базлайна стоимости сессии в футере consensus-doc.
- штамп статуса — строка-пометка «режим не реализован/выведен» у описания режима.

---
Backlog: активно BLG-sess-swi-3 (deferred, deferral_expires 2027-03-07); с прошлой сессии не разрешено ничего; новых записей нет.

cost: phase2_wall=4m16s · phase3_wall=4m02s · rounds=1 · touchpoints(operator replies)=1 · role_outputs=6 · replays=0
