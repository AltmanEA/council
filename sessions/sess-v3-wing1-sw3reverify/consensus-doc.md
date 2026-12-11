# Consensus Document — sess-v3-wing1-sw3reverify

## Provenance (копия шапки task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v3@a833b97
- **engine:** draft@a833b97
- **arbiter:** v2.0.0@0229e50
- **pin:** draft-freeze-3
- **draft-guard-kickoff-hash:** c1ae20f7805f9ba1 — finish-hash сверен: совпал (draft/ не изменялся за сессию)
- **verdict:** conditionally resolved (Phase 4: 3/3 support+concerns, ноль blocked)

## Status
completed · 1 discussion round (Moderate) · roster: Core-трио (Architect, Reliability & Security, Human-Centric Designer), analyzer off (meta exemption), CA-3 skipped (meta)

## Decision

**Диспозиция BLG-sess-swi-3: «defer, do-not-close» с условиями** (консенсус 3/3, WIP-формула D1 «re-verify via fresh v3-draft dogfood» выполнена — запись ре-верифицирована живым догфудом на пине draft-freeze-3, вывод: отложение остаётся корректным при приведённых ниже условиях):

1. **reopen_criteria swi-3** заменяется на трёхветлевой дизъюнкт: «(1) боевая активация кода-Модератора, принимающего принуждение поправок, ИЛИ (2) go-live v3 (switch-over PASS), ИЛИ (3) истечение deferral_expires 2027-03-07 — при наступлении ЛЮБОЙ: активировать mechanical-counterpart ЛИБО формально закрыть запись как accepted-risk с явным операторским обоснованием в аннотации». Вилка «активация или accepted-risk» обязательна (R&S: голый факт go-live повторяет архитектуру дефекта «событие есть, решения нет»). Ветвь R&S «два independent-наблюдения» в критерий НЕ входит — она перенесена в идеи advisory-предиката (детектор ≠ критерий; Architect r3b).
2. **Носители (синтез трёх позиций):** таблица pending-freeze в `rehearsal-plan.md` = реестр состояния — каждая строка получает класс-токен `(PP)` и статус-токен `pending-freeze | applied | superseded`; `backlog/project-backlog.md` аннотация = доказательство — строка «verified/applied <дата|сессия>, файл Y, коммит Z» при каждой ручной верификации/amend-flow. Рабочий `amendment-verification-log.md` в каталоге окна — опционален (HCD отозвала обязательность; R&S приняла при git-tracking). Правило единого дома каждого типа факта соблюдён.
3. **Staged counterpart (паттерн Debt task #7):** (1) вне окна G отдельным approved-коммитом до switch-over: канон §7.10 amendments-поверхность + расширение presence-only предиката `guarantee-marker` четвёртой поверхностью + синхрон `tools/README.md` (prose-contract); (2) ≤90 дней после switch-over (жёстче deferral_expires): аннотация-итог amend-flow в backlog по каждому окну. Дедлайн «внутри окна» снят R&S сознательно (конвергенция: Architect rec 3 + контр-аргумент HCD о стоимости канонизации Documentation Worker-ритуалом посреди окна).
4. **R-3 двухрольное подтверждение:** поправка, меняющая тексты приёмки (`arbiter-gate-rules.md`, `switch-over-procedure.md`, `rehearsal-plan.md`), фиксируется `applied` только после подтверждения второй роли в discussion-round либо явного операторского вердикта в consensus-doc. Подтверждено Architect (r3c) и HCD (r3d, с удешевлением до условной одной строки).
5. **Владелец polling'а deferral_expires** (HCD OQ-2): Operator Assistant в lifecycle-префлайте (поле `deferral_expires` / `reopen_criteria` сводка — уже в его Preparer duties, SKILL.md «Preparer duties»); оркестратор переносит в WIP при сессиях. Закрывает риск второго registered-not-enforced на самом deferral-механизме.

## Subjects with outcomes
- `SUBJ-001` (фидельность протокола v3 на живом прогоне): **agreed** — протокол выполним (форма брифа, фазы, артефакты); находки окна ниже, класс — наблюдения, не дефекты.
- `SUBJ-002` (mitigation registered-not-enforced): **agreed (conditionally)** — п.2–3 решения выше; резервации ролей сняты конвергенцией раунда 1.
- `SUBJ-003` (reopen_criteria): **agreed** — п.1 решения выше.

## Role reservations (tied to subjects)
- Architect (SUBJ-002/003): окончательные формулировки п.1 и п.2 утверждаются оператором.
- R&S (SUBJ-002): форма accepted-risk-закрытия — отдельный approved-коммит с обоснованием предпочтительнее голого поля status (OQ-3′, на усмотрение оператора).
- HCD (SUBJ-001):wrapper П.0 (`window_preflight.sh`) зарегистрирован project-wide кандидатом, вне скоупа.

## Task Findings
- [high→residual medium] Ручная верификация без носителя неотличима от пропуска (Architect F, r2) — закрыто п.2 решения (наблюдаемый carrier); остаточный риск — человек может не заполнять аннотацию, подхвачен staged-предикатом (п.3).
- [high] Модель отказа F-1: поправка R-1 реестра pending-freeze бессрочно расходится с целевым файлом — триггер review не привязан к событиям switch-over (R&S) — закрыто п.1 (событийный дизъюнкт) + п.2 (статус-токены) + п.3 (предикат).
- [medium] Ожидание mechanical counterpartа в окне G vs стоимость Documentation Worker-ритуала посреди окна (R&S vs HCD) — разрешено staged-планом (п.3).
- [low] Recall discharged deferred_by цепочек (sel-1→swi-3) живёт только в прозе аннотаций, предиката нет (Architect) — зафиксировано как наблюдение, кандидат в будущий backlog-предикат.
- [low] Нагрузка ритуала П.0 — 7 механических шагов (HCD) — project-wide кандидат `window_preflight.sh`.

## Project-Wide Findings
- [ ] BLG-sess-v3--17 · low · wrapper window_preflight.sh: 7 шагов П.0 одним прогодом, одна строка статуса · why: усталость оператора к 3-й сессии окна, пропуск шага = invalid (HCD rec 4) · approve/dismiss/defer?
- [ ] BLG-sess-v3--18 · low · предикат наличия verified-аннотаций у deferred-записей с manual mitigation + discharged-link recall · why: «верифицировал» неотличим от «пропустил» без предиката (Architect r2/r3) · approve/dismiss/defer?

## Open Questions (ролевые, закрыты в раунде)
- Architect Q-A → решён включением вилки accepted-risk в п.1.
- R&S OQ-1 → оператор выбирает self-sufficient ветвь; решение — все три ветви равноправны (п.1).
- R&S OQ-2 → пост-фактум-аннотация принята; pre-коммит-гейт отклонён ((PP)-процедура, Architect r3c); исключение — класс gate-протокола, п.4 (R-3).
- R&S OQ-3 → зафиксировано п.2/п.3: тот же defect-класс, что guarantee-marking sel-1 (одна строка в аннотации swi-3 при исполнении п.1).
- HCD OQ-1 → log-файл опционален; при ведении — git-tracked артефакт окна (R&S OQ-1′ поддержан).
- HCD OQ-2 → закрыто п.5 (владелец — Operator Assistant).
- R&S OQ-2′ (порог ≥3 unchecked строк) — передан оператору как рекомендация; при принятии войдёт в аннотацию swi-3.

## Action Items
- scope: task · применить п.1–2 к записи BLG-sess-swi-3 и таблице `rehearsal-plan.md` (оркестратор, после approve оператора; вне `draft/` — правило 5 плана).
- scope: task · зарегистрировать project-wide кандидатов (секция выше) через extract tool после gate-вердикта оператора APPROVE/DEFER/DISMISS.
- scope: task · D1 WIP: отметить ре-верификацию выполненной с отсылкой на этот consensus-doc; закрытие записи — только после закрытия swi-3.
- scope: project · п.3(1) amendments-поверхность: канон §7.10 + guarantee-marker + tools/README — отдельный approved changeset ДО switch-over (Documentation Worker + implementation лёгкий путь, вне окна).
- scope: project · п.3(2) ≤90 дней после switch-over: аннотация-итог amend-flow по каждому окну (кандидат в предикат).

## Operator disposition (2026-12-11, по одному вопросу)
- **Решение 1 (диспозиция swi-3 ①–⑤): ОТЛОЖИНО** оператором. Запись `BLG-sess-swi-3` остаётся в текущем состоянии (odnovetevй reopen_criteria «боевой code-Moderator», deferral_expires 2027-03-07). Файлы `backlog/project-backlog.md` и `rehearsal-plan.md` НЕ правятся. Условия ①–⑤ остаются проектом решения в этом consensus-doc — предъявить заново при следующем пересмотре swi-3 или до go-live.
- **Решение 2 (project-wide кандидаты): ОТЛОЖЕНЫ оба** вместе с Решением 1 — в backlog не выгружаются (extract tool не вызывался), формулировки живут здесь, повторное предъявление — вместе с пересмотром swi-3.
- **Решение 3 (порог «≥3 unchecked»): ОТЛОЖЕНО** вместе с Решением 1.
- **Решение 4 (форма accepted-risk): ОТЛОЖЕНО** вместе с Решением 1; формат (отдельный approved-коммит против поля status) зафиксировать при принятии лечения.
- Сессия при этом остаётся **completed** (артефакты полные, draft-guard kickoff==finish); засчитывание окну — механическая проверка артефактов, финальный verdict за арбитром (правила 2/5).

## References
- Раунды: review-architect.md / -r3.md, review-reliability-security.md / -r3.md, review-human-centric.md / -r3.md; WAL full pairs; draft-guard kickoff==finish.

## Термины сессии
(агрегаты блоков ролей; полная таблица — в исходных отзывах)
- registered-not-enforced — защита заявлена текстом, но ничем механически не проверяется.
- accepted-risk — явное операторское закрытие записи «риск принимаем» с обоснованием, в противовес молчаливому истечению срока.
- pending-freeze — поправка зарегистрирована в реестре, но не применена к целевому тексту.
- staged activation — развёртывание меры частями с разными сроками (дешёвая — сейчас, дорогая — с дедлайном позже).
- presence-only predicate — проверка наличия токена без оценки корректности.
- carrier (носитель) — артефакт, физически хранящий факт состояния; один тип факта = один дом.

---
Backlog: активно BLG-sess-swi-3 (deferred→условный defer по решению сессии); с прошлой сессии не разрешено ничего; кандидаты BLG-sess-v3--17/--18 ожидают gate-вердикта оператора.
