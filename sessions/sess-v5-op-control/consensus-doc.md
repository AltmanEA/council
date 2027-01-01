# Consensus Document — sess-v5-op-control

Коротко для оператора:
- Что произошло: проведена контрольная сессия — одна реальная операционная сессия на релизе v5.0.0 (движок `v5.0.0@9205a99`): три роли (Architect, Reliability & Security Specialist, Human-Centric Designer) прошли фазы 1–5, WAL-ритуал и Starter Ritual; критических дефектов go-live не найдено.
- Вердикт: операционный регламент v5.0.0 работоспособен — **PASS с fix-list** (conditionally resolved: 3/3 support, 0 блоков, 0 противоположных stances).
- Что требуется: ваше решение по хвостам — (a) принять как известные ограничения v5.0.0 или заказать точечный фикс до установки хостов (полный operational COPY-ME, легализация Starter Ritual: `arbiter: n/a` и `rollback-anchor:`); (b) запустить/отложить tools-пакет v6 (слепота wal-vs-guard к operational-брифам, строгая проверка MODE, парсер `ca3_skip_reason`, запись v5.0.0 в changelog).
- Ограничения и запреты: правки регламента v5.0.0 — только по подтверждённым дефектам; автоматических фиксов и откатов нет.
- Необратимое: push в origin публикует коммиты и теги; откат — к якорю `v5.0.0` = `9205a99` (решение оператора).
- Цена ошибки: без фикса operational-шапка собирается вручную (неканоническая форма машинными предикатами не ловится); зелёный `tools/check_all.py` не означает проверенную форму операционной сессии.

## Provenance (копия шапки task-brief)
- **worktree-path:** C:\workspace\council
- **MODE:** operational/v5.0.0
- **engine:** v5.0.0@9205a99
- **arbiter:** n/a (операционная сессия, не gate-окно)
- **rollback-anchor:** v5.0.0 = 9205a99e13a6f7a7f32a4003129b7776537770fe
- **verdict:** PASS с fix-list (Phase 4: 3/3 support; статусы P3: R&S `agree`, Architect и HCD `concerns`; блоков и opposing stances нет)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор расшифрован inline при первом упоминании; блок терминов ≤8 строк в конце; норма `docs/spec/documentation-rules/index.md` §6.1
- **provenance-оговорка (обязательная):** бриф вёлся движком пина `v5.0.0@9205a99`; вердикт относится к live `fallback/` @ HEAD `8c1cf9d`, что по пустому `git diff v5.0.0..HEAD -- fallback/` тождественно дереву тега `v5.0.0`. Класс критического дефекта v4 («движок запинен ниже баннерного коммита») не воспроизвёлся: `.engine/v5.0.0` побайтово совпадает с live после маркера `<!-- COUNCIL GENERATED: v5.0.0 @ 9205a99 -->` и нормализации EOL (проверено всеми тремя ролями); `check_engine_sync.py --engine-dir .engine/v5.0.0 --ref v5.0.0` → `engine-sync: OK | pin=v5.0.0@9205a99e current=9205a99e`, `engine-links: OK`. Повторный прогон не требуется.

## Status
completed · 1 discussion round (Moderate) · roster: Core-трио (Architect, Reliability & Security Specialist, Human-Centric Designer), analyzer off (meta exemption), CA-3 skipped (meta) · контрольная сессия switch-over шага 7.4 для v5 (особое решение оператора 2027-01-01 — gate/dogfood/арбитр пропущены; процедура `switch-over-procedure.md`).

## Decision

**Операционный регламент v5.0.0 работоспособен: контрольная сессия пройдена целиком по нему (Starter Ritual, фазы 1–5, WAL, отзывы) без обращений к dev-слою; критического дефекта go-live нет.** Ручная operational-шапка (`MODE: operational/v5.0.0`, `engine: v5.0.0@9205a99`, `arbiter: n/a (…)`) исполнимы и проходят `tools/check_all.py` без новых находок; дефекты v4-контроля закрыты частично (routing-строка и штамп §Mode landed), а обещанная «пачка v5» (полный operational COPY-ME, легализация Starter Ritual, строгая проверка MODE, false-green набор) в v5.0.0 не исполнена. Открытые хвосты — confirmed-defect / follow-up класс; решение об их land/defer — за оператором (правило v5.0.0: правки только по подтверждённым дефектам; автоматических фиксов и откатов нет). Пониженных critical-находок нет (critical не заявлялось).

## Реестр находок (fix-list; с ролевой атрибуцией)

1. [high] **Operational-шапка без канонической копируемой формы (operational COPY-ME отсутствует)** — SUBJ-001, SUBJ-002. Action item v4-контроля «полный operational COPY-ME + легализация Starter Ritual — пачка v5, первый пункт» (`sessions/sess-v4-op-control/consensus-doc.md:48`) не исполнен: в обоих хелперах COPY-ME — только gate/dogfood-форма (`session-task-brief-template.md:56–62`, `session-consolidation-prompt.md:180–186`), операционная шапка собирается вручную по routing-строке, при этом анти-паттерн `session-consolidation-prompt.md:351` («Don't hand-type… copy it verbatim») противоречит routing-строке. Запись `v4.0.1-pre` в `CHANGELOGS/fallback-mode.changes.md` фиксирует отсрочку «deferred to v5 batch» ⇒ упущение относительно записанного плана, не принятый хвост. Form-gap не ловится: MODE проверяется `startswith` (`brief_header.py:169–171`). Атрибуция: HCD P2 #1 (high), Architect P2 #3 + P3 (medium→согласился с high), R&S P2 #2 + P3 (medium→high по конвергенции). Convergence — highest severity high. Не critical: ручная шапка прошла валидаторы, routing-строка landed.
2. [high] **Предикат wal-vs-guard слеп к operational-брифам** — SUBJ-001, SUBJ-003. `_has_session_provenance` (`tools/check_all_lib/wal_vs_guard.py:29–56`) требует inline `session:`/`session-id:` либо заголовок `## Session Provenance`; operational-шапка (`## Provenance (mandatory, …)` + `worktree-path:`) под фильтр не подходит — проверено прогоном по брифам этой и v4-сессий (`False`). Класс v4-реестра №4 (presence-only WAL-пара) в v5.0.0 не закрыт. Атрибуция: R&S P2 #1 + P3 (изолированная находка). Не критично для go-live: правило advisory, never-gating, ритуал prose-enforced, backstop — commit audit.
3. [medium] **`ca3_skip_reason` с хвостовой аннотацией невидим парсеру** — SUBJ-003. `_field_declaration` (`tools/check_all_lib/brief_io.py:33–42`) отклоняет строку с вторым токеном не в скобках; живая строка брифа парсится в `None` (ca3-skipguard проходит только благодаря `ca3_skipped: true`). Расхождение prose↔predicate. Атрибуция: R&S P2 #3 + P3 (изолированная). 
4. [medium] **§Mode dev-moderator: мёртвое тело и висяк пути правки** — SUBJ-002, SUBJ-003. `fallback/index.md:431–471` описывает retired-режим и несуществующий `tools/moderator_cli.py`; строка 441 ложно заявляет регистрацию в `_KNOWN_MODES` (`brief_header.py:27`: только operational/dev-engine/dev-dogfood/fallback); `session-task-brief-template.md:67` направляет в `MODE: dev-moderator`; штамп отсылает правку в «плановую draft-пачку», но каталога `draft/` в операционном workspace больше нет. Атрибуция: R&S P2 #4 + P3 (medium), HCD P2 #4 + P3 (medium), Architect P2 #2 + P3 (low). Convergence — highest medium. Штамп достаточен для go-live; prose-фиксы — по решению оператора.
5. [medium] **`arbiter: n/a` не легализован прозой Starter Ritual** — SUBJ-001, SUBJ-003. Машинно форма легальна (`brief_header.py:111`: `n/a` → легальный пропуск для non-gate сессий), но prose §Starter Ritual (`fallback/index.md:558–562`: «any sha-bearing field… unknown forms fail under "no alias accepted"») форму не называет — асимметрия prose↔predicate. Атрибуция: R&S P3 (medium), HCD P2 #2 (medium→P3 low), Architect P3 (low). Highest severity medium (Conflict Aggregation №1). Семья «легализация Starter Ritual».
6. [medium] **`rollback-anchor:` — импровизация вне шаблона** — SUBJ-001. Строка есть в брифе этой сессии (`task-brief.md:11`), в хелперах отсутствует (grep по `fallback/*.md` — 0); якорь отката предписан особой записью switch-over (WIP/шаг 7.3), но канонического носителя в шаблоне нет. Атрибуция: R&S P3 (medium), HCD P2 #3 + P3 (medium→low), Architect P3 (подтверждает). Highest severity medium. Семья «легализация Starter Ritual».
7. [low] **Мёртвые и устаревшие указатели** — SUBJ-002. `fallback/index.md:422` → `sessions/sess-v3-opplugin-council/architecture.md` (файла нет ни на диске, ни в git); `index.md:395` анкор «§1.x» в `protocol-core` отсутствует; в баннере `session-complexity-threshold.md` нет указателя §7.9 (в отличие от остальных трёх хелперов); self-указатели `koda-execution-mode.md` ведут корневым путём; dev-термин «Mode B is not exempt» (`index.md:564–565`). Атрибуция: Architect P2/P3, HCD P2 #5 + P3, R&S P2/P3.
8. [low] **Нет записи v5.0.0 в `CHANGELOGS/fallback-mode.changes.md`** — SUBJ-003 (верхняя запись — `v4.0.1-pre`). Атрибуция: R&S P3. Вне объёма go-live; записать в v6-пакете.
9. [verified positive] **Движок ≡ live; self-указатели хелперов резолвятся; остатков `draft/`-путей нет (кроме намеренных плейсхолдеров gate-формы и §Host Deployment)**; WAL-ритуал и Starter Ritual самодостаточны в `fallback/index.md`; прогон `check_all.py` — только предсуществующие находки (v3/v4-брифы, review-файлы, guide-stale) плюс low `review-language-compliance` на локальных (gitignored) review-файлах этой сессии (класс, общий для прошлых сессий); новых medium/high нет; по нашему брифу `wal-vs-guard`/`brief-header-mode` находок нет (подтверждает слепоту предиката, п. 2).

## Subjects with outcomes
- `SUBJ-001` (операционная шапка/режим v5.0.0): **conditionally agreed** — работоспособно (PRE-FLIGHT `ok`, ручная шапка проходит, движок тождественен live); открытые фиксы 1, 2, 5, 6.
- `SUBJ-002` (хелперы после switch-over v5): **conditionally agreed** — routing-строка landed, self-указатели хелпер→index резолвятся, остатков `draft/` нет; открытые фиксы 1, 4, 7.
- `SUBJ-003` (проходимость фаз 1–5 / WAL / Starter Ritual): **conditionally agreed** — фазы, WAL и Starter Ritual пройдены текстом v5.0.0 без dev-слоя; замечания 2, 3, 4, 8.

## Role reservations (tied to subjects)
- R&S (SUBJ-001/003): без tools-пакета зелёный `check_all.py` не означает проверенную форму операционных сессий; слепота `_has_session_provenance` — главная тихая зона; предложен дедлайн решения — до первой установки на хосты.
- HCD (SUBJ-001): без operational COPY-ME новичок получает внутреннее противоречие routing-строка ↔ анти-паттерн; исполнимый минимум — routing-строка и прецеденты, но долг записан явно.
- Architect (SUBJ-002): мёртвый указатель index→session и анкор «§1.x» требуют решения land/defer; повторный прогон control-сессии не нужен (diff `v5.0.0..HEAD -- fallback/` пуст).

## Task Findings
См. «Реестр находок» (ролевая атрибуция и convergence указаны по пунктам).

## Project-Wide Findings
— Нет (cap ≤3 не тратится).

## Open Questions (к оператору)
1. Отсутствие полного operational COPY-ME в v5.0.0 — осознанный descope особого решения 2027-01-01 или упущение относительно записанного плана (CHANGELOG `v4.0.1-pre` фиксирует отсрочку «deferred to v5 batch»)? От ответа зависит статус записи.
2. Должен ли `§Brief header` существовать как секция `fallback/index.md` (F1 брифа на неё ссылается), или достаточна связка routing-строка + Starter Ritual — и где sole owner операционной формы шапки?
3. Где канонический носитель `rollback-anchor:` — шаблон брифа, `switch-over-procedure.md` или только запись WIP?
4. Land/defer точечных фиксов (фиксы 4, 5, 6, 7) и `_has_session_provenance` (фикс 2) — минимальный точечный фикс сейчас или tools-пакет v6?

## Action Items
- scope: task · Решение оператора по хвостам go-live (принятый риск vs точечный фикс до установки хостов): operational COPY-ME, легализация Starter Ritual (`arbiter: n/a`, `rollback-anchor:`, снятие конфликта анти-паттерна) — один changeset по правилу синхронности `session-task-brief-template.md:64`; без auto-fix.
- scope: project · v6 tools-пакет: расширить `_has_session_provenance` на operational-форму, строгая проверка MODE вместо `startswith`, парсер `ca3_skip_reason`, запись v5.0.0 в `CHANGELOGS/fallback-mode.changes.md`; подтверждённые prose-дефекты (строка 441 `index.md`, комментарий строки 67 шаблона, мёртвый указатель `architecture.md`, анкор «§1.x», §7.9-указатель, «Mode B»).
- scope: task · WIP-запись шага 4 (контрольная сессия — PASS с fix-list; вердикт и якорь отката) и публикация в origin (`main`, `v5-dev`, теги) — по одобрению оператора («Контрольная сессия да, пуш да»).
- scope: task · повторная контрольная сессия не требуется (вердикт относится к live `fallback/`, тождественному пину `v5.0.0`).

## Оркестраторский замер (горизонт D5, редакция 2026-12-11)
Просьб оператора «понять» за сессию: **0**.

## References
- Раунды: `review-architect.md` / `review-architect-p3.md`, `review-reliability-security.md` / `review-reliability-security-p3.md`, `review-human-centric.md` / `review-human-centric-p3.md`.
- WAL: `wal.jsonl` — полные пары starter-ritual, brief-write, phase2-dispatch, phase3-dispatch, phase5-consensus.
- Фактчекинг оркестратора и ролей: `.engine/v5.0.0/DIST-SOURCE` (`commit=9205a99e…`), `check_engine_sync.py` OK + `engine-links: OK`; `git diff v5.0.0..HEAD -- fallback/` пуст; `git hash-object` файлов `fallback/` = блобы `v5.0.0`; grep «ЧЕРНОВИК»/draft-баннеров по `.engine/v5.0.0/*.md` = 0; `tools/check_all.py` — новых находок нет; `session-task-brief-template.md:55,64`, `session-consolidation-prompt.md:179,188,351`, `brief_header.py:27,111,169–171`, `wal_vs_guard.py:29–56`, `brief_io.py:33–42` — проверены.
- Прецеденты: `sessions/sess-v4-op-control/consensus-doc.md` (v4-контроль, PASS с fix-list), `sessions/sess-v3-control-procfix` (v3-контроль), `switch-over-procedure.md` шаг 7.3–7.4.

## Термины сессии
- operational-шапка — Provenance-заголовок операционной сессии (`MODE: operational/<версия>`, `engine: <версия>@<sha>`, `arbiter: n/a (причина)`).
- operational COPY-ME — готовый к копированию блок шапки для операционной сессии (в v5.0.0 отсутствует; есть только gate/dogfood-форма).
- WAL (write-ahead log) — журнал предварительной записи `wal.jsonl`: append-only пары pre/post для каждого перехода.
- Starter Ritual — обряд входа в сессию (проверка пина, назначения и связности движка) до первой записи артефакта.
- form-gap — неканоническая, но проходящая машинные предикаты форма (класс ADJUDICATION-1).
- false-green — зелёный результат предиката из-за слепоты проверки, а не корректности формы.
- routing-строка — комментарий-указатель в хелперах, какая форма шапки к какому типу сессии относится.
- ATOMICITY-SLOT — словарь допустимых меток переходов `wal.jsonl` (норма `fallback/index.md` §Durable write contract).

---
Backlog: — No cross-session findings (backlog не изменялся).
cost: phase2_wall=6m50s · phase3_wall=3m23s · rounds=1 · touchpoints(operator replies)=1 · role_outputs=6 · replays=0
