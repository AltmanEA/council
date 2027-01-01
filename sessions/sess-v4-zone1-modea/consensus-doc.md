# Consensus Document — sess-v4-zone1-modea

## Provenance (копия шапки task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06
- **arbiter:** n/a (сессия не gate-окна; вердикт засчитывания окна — за отдельной gate-сессией арбитра)
- **verdict:** conditionally resolved (Phase 4: support×3, статусы agree×2 + concerns×1, ноль blocked; оператор approve «Conditionally resolved для sess-v4-zone1-modea» 2026-12-21)
- draft-guard: session вне gate-окна; контроль `draft/` — git status (0 изменений на finish), hash окна `b31ab46abe45685d` не двигался.

## Status
completed · 1 discussion round (Moderate) · roster: Core-трио (Architect, Reliability & Security, Human-Centric Designer), analyzer off (meta exemption), CA-3 skipped (meta) · Mode A-сессия (совет ведёт v3-движок `.engine/v3.0.0`, `draft/` — объект) · засчитывается в закрытие **Mode A-зоны Зоны 1** (WIP), НЕ в квоту gate-окна ≥3.

## Decision

**Три реестра окна G (1–9, 10–15, поправки [A10]–[A15] + класс G3-R1…R4) консолидированы в единый пост-gate план с committing-порядком: tools-цикл (T0/T1) → ОДИН атомарный draft-коммит (суб-кортежи D1/D2/D3 внутренне синхронны) → freeze-5 + новое окно; cut-журнал с тремя классами (`executed` / `absorbed` / `caveat-not-predicated`) фиксирует отброшенное с traceability.** Mode A-прогон подтвердил работоспособность режима (совет о v4-черновике на v3-движке доведён до consensus без блокирующих импровизаций) и выявил три bridge-дефекта v3-текста (ниже) — они не блокируют вердикт арбитра, но входят в канон v4 на freeze-5. Носитель консолидированной таблицы — этот consensus-doc (decision-only, без живых статус-колонок); живое трекирование — `WIP.md` со ссылкой сюда; пятого план-файла нет (конвергенция HCD r3).

## Консолидированная пачка-таблица (порядок исполнения ПОСЛЕ PASS арбитра; пункт · слой · commit-порядок)

### T — tools-контур (implementation, вне draft-пачки; идёт ПЕРВЫМ)
- **T0** · implementation · до арбитра: spot-check-подтверждённая оговорка о полноте реплея `c4f7c5a` (пины резолвятся в теги, decode-строки П.0 на месте, stale-имена только в истории — живой spot-check R&S r3); «cycle-consistent» целиком — human-diff, остаётся честной оговоркой арбитру, не предикатом.
- **T1** · tools-цикл (implementation-цикл, не draft): (1) pattern-set предикат brief-header [A11] + allowlist двух легальных форм `arbiter:` (gate-форма | `n/a (<причина>)`) + проверка формы `pin:` + presence-предикат `draft-guard-kickoff-hash` [A15]; (2) exact-token фикс `_REASON_MARKERS` (позиция 15, статус **rejected-latent-open** — см. cut-журнал; сам-подстроки «(», «)», « » делают любую скобку самооправданием, аудит уязвим и работает при analyzer off — подтверждено grep `check_all.py:2129,2317-2325`); (3) `tools/guard_hash.sh` (пересчёт guard + `git status --porcelain -- draft/`, G3-R3); (4) WAL-writer. Условие HCD: self-documenting сообщения об ошибках (§6.1), не карать легальные non-gate формы.

### D — один атомарный draft-коммит (пачка freeze-5; суб-кортежи внутренне синхронны, НЕ последовательны)
- **D1** · draft · таблица WAL-переходов фазовой гранулярности в `index.md` §Durable write contract (sole-owner), хелпер ссылается по пути (реестр 10) + порядок `starter-ritual` → `phase2-dispatch` в тексте ритуала (G3-R2, тот же файл — отдельного index-коммита нет, конвергенция r3).
- **D2** · draft · COPY-ME обеих копий шаблона синхронно: v4-значения-пример, kickoff/finish-строки guard-хэша как обязательные для window-сессий, чеклист подстановки (реестры 11, 12 [A11]/[A12]) + секция «Ритуальные команды и формы» (WAL-имена, форма cost-footer `phase_wall=` против `duration=` — выбор формы фиксируется здесь, [A14]) + проза-легитимизация ручной подстановки — ТОЛЬКО в этом коммите, после вступления в силу T1-предиката (ось «предикат до прозы»).
- **D3** · draft · позиции реестра 1–9 (согласованность: мёртвый dev-moderator §Mode — штамп/удаление, канон шапки Принцип 3 (реестр 1 — ждёт операторской диспозиции, см. caveat), внешнее подключение §Host, human-helper → opencode-aside, ownership managed-блока, ссылки §7.9 ×3 вектора, классификатор сложности, жаргон D1–D7) + Koda-штамп (реестр 13; компромисс: строка-штамп статуса, не удаление) + две bridge-строки баннера v4 (usage: dev-engine/объект `draft/` + легальность `arbiter: n/a (<причина>)` вне gate-окон — формулировки HCD r3) + exact-правило cross-reference гнили (реестр 6).
- Завем: `MODE`-канон R-1 (pending-freeze amendment) пересматривается тем же коммитом (реестр R-1 плана).

### C — вне пачки
- **C1** · implementation (сейчас, без ожидания арбитра): уточнение владельца баннера-саморечия — AGENTS.md §1.8 (+преамбула `gen_engine.sh` по желанию); канонический фикс — bridge-строки в D3 на freeze-5; `.engine/v3.0.0/` не регенерится (frozen).
- **C2** · operator: позиция 1 (канон шапки) — требует операторской диспозиции (frontmatter-требование vs фактическое отсутствие frontmatter в движках) до включения в D3.

## Cut-журнал (traceability для арбитра; правило: cut-записи не несут обещаний процессных гарантий — R&S r3)
- `executed` — G3-R1/R4 stale-пины П.0 (реплей v2.2.0, коммит `c4f7c5a`; T0-строка проверяет полноту; недочёт = отдельная операторская правка до арбитра, не переделка в пачке).
- `absorbed` — дубли кросс-ссылочной гнили из отзывов сессии 2 (подхвачены реестром 6 п.6); cost-recovery collision (OQ сессии 2 — арбитру, не пачке).
- `caveat-not-predicated` — реестр 1 (до C2), Koda «бинарник есть ≠ живость» (штамп D3 — минимальная гарантия), `witness: none (fallback)` (внешнего свидетеля в fallback нет — строка-присутствие).
- `rejected — latent-open` — позиция 15 («meta»-подстрока): cut HCD отбит R&S и Architect независимо, оркестратор подтвердил grep'ом (`_REASON_MARKERS`substr 2129; fallback «любая скобка = причина» 2324-2325); уходит в T1(2).

## Bridge-дефекты v3-текста (найдены Mode A- прогоном; канон — в D3, сейчас — C1)
1. Баннер движка сам себя объявляет черновиком «не для ведения сессий» — противоречит usage AGENTS.md §1.8 (Mode A).
2. COPY-ME несёт только gate-форму (`arbiter` обязателен); легальная non-gate шапка `arbiter: n/a (reason)` не печатается ни одной канонической формой — собрана вручную против ADJUDICATION-1 (механический ответ — T1 allowlist).
3. В тексте движка нет отображения «ведущий текст ≠ объект обсуждения» и формулировки «пачка сдвигает пин ⇒ новый freeze+окно» — оба живут в AGENTS.md §1.8 (implementation-слой).

## Subjects with outcomes
- `SUBJ-001` (единая пачка): **agreed** — таблица T/D/C выше, носитель — этот consensus-doc + WIP-ссылка.
- `SUBJ-002` (зависимости): **agreed** — инвариант «T1-предикат до D2-прозы»; D-коммит атомарен; allowlist `arbiter:` merged в [A11].
- `SUBJ-003` (Mode A-демонстрация): **agreed (conditionally)** — режим работоспособен; три bridge-дефекта в D3/C1; Mode A-зона Зоны 1 закрыта.
- `SUBJ-004` (cut-лист): **agreed** — cut-журнал 4 классов; позиция 15 rejected-latent-open (оркестраторский grep-фактчек приложен).

## Role reservations (tied to subjects)
- R&S (SUBJ-002): внешняя ось только tools→draft; всё внутри D — один коммит; векторы ложной уверенности guard-хелпера (committed-tree, moved-tag, self-witness, silent-None) — в спецификацию T1(3).
- Architect (SUBJ-001/003): `.engine/v3.0.0/` never regenerated; bridge-фикс баннера — owner AGENTS.md §1.8 сейчас, канон в v4-тексте потом.
- HCD (SUBJ-001/004): таблица без status-колонок; novice-источники: этот doc (обоснование) + WIP (статус); bridge-строки баннера сформулированы verbatim в r3.

## Task Findings
См. «Консолидированная пачка-таблица», «Cut-журнал», «Bridge-дефекты» (ролевая атрибуция — отзывы r1/r3).

## Project-Wide Findings
— Нет (cap ≤3 не тратится — прецедент решения оператора сессий 1–3).

## Open Questions (передаются арбитру)
1. Кто разрешает саморечие баннера движка («draft не ведёт сессии» vs §1.8) — решение текстом v4 (D3) достаточно, или нужна поправка AGENTS.md до freeze-5 (C1 scope)?
2. Позиция 1 (канон шапки): operator-диспозиция C2 до включения в D3 — арбитр фиксирует как условие PASS или как рекомендацию?
3. Строгость T1 allowlist: ровно две формы `arbiter:` (gate | n/a+причина) или третья «наследуются из окна» для Mode A-сессий с двумя пинами?

## Action Items
- scope: project · после PASS арбитра: исполнить порядок T1 → D (один коммит) → freeze-5 + новое окно (реестр-источники: consensus-doc'ы сессий 1–3 + эта таблица).
- scope: task · досье арбитра: реестры 1–9, 10–15, [A10]–[A15]+G3-R1…R4, эта пачка-таблица + cut-журнал, diff `c4f7c5a` (ответ OQ1 сессии G3).
- scope: task · C1 — уточнение AGENTS.md §1.8 про баннер: отдельный propose до freeze-5 (по решению оператора/арбитра — OQ1).

## Оркестраторский замер (горизонт D5, редакция 2026-12-11)
Просьб оператора «понять» за сессию: **0** (журнал — эта строка; цитата при N>0).

## References
- Раунды: review-architect.md / -r3.md, review-reliability-security.md / -r3.md, review-human-centric.md / -r3.md (в каталоге сессии).
- WAL: wal.jsonl — полные пары starter-ritual, phase2-dispatch, phase3-dispatch.
- Фактчекинг оркестратора: `check_all.py:2129` `_REASON_MARKERS` содержит «(», «)», « » (substr); `:2324-2325` — любая скобка ⇒ has_reason=true (позиция 15 latent-open подтверждена); `git tag --points-at` — пины `c4f7c5a` резолвятся (spot-check T0); движок сессии `.engine/v3.0.0` sync OK (`3b7ea067`); `draft/` — 0 изменений.
- Ведущий текст сессии: `.engine/v3.0.0/index.md` (v3 операционный); объект: `.engine/draft-freeze-4/` + `draft/` (данные).

## Термины сессии
(агрегаты блоков ролей; полные таблицы — в отзывах)
- Mode A (`dev-engine`) — совет, ведомый v3-движком, где черновик — объект обсуждения, не протокол.
- bridge-дефект — место v3-текста, не покрывающее usage «совет о v4-черновике».
- пачка — один утверждённый набор правок `draft/`, сдвигающий пин (требует нового freeze+окна).
- суб-кортеж — смысловая часть атомарного коммита (не отдельный коммит).
- cut-журнал — перечень отброшенных позиций с причиной и traceability.
- self-documenting ошибка — сообщение предиката, называющее конкретный починочный шаг (§6.1).
- latent-open — кажущаяся закрытой находка, уязвимость которой переживает ограничение области (analyzer off).
- spot-check — выборочная машинная проверка части утверждения при нерешаемости целого.

---
Backlog: активно BLG-sess-swi-3 (deferred, deferral_expires 2027-03-07); с прошлой сессии не разрешено ничего; новых записей нет.

cost: phase2_wall=4m50s · phase3_wall=6m10s · rounds=1 · touchpoints(operator replies)=1 · role_outputs=6 · replays=0
