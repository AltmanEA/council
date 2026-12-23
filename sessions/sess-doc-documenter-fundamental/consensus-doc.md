# Consensus Document — sess-doc-documenter-fundamental

> **CLOSED WITHOUT RESULT (2026-12-13, операторское решение, verbatim: «закрыть консилиум без результата»).** Вердикт не принят, action items не запускаются, follow-up нет. Артефакты сессии — история обсуждения, не решение.

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06
- **arbiter:** n/a (не gate-окно)
- **session:** sess-doc-documenter-fundamental
- **supersedes:** sess-doc-documenter-adoption (mis-scoped)
- **brief:** v1 (рамка F1–F5: принципиальное улучшение, не фиксы)

## Decision
Документатор имеет фундаментальный смысл **только как C2 — детерминированный read-only «docs compiler»**: git остаётся единственной истиной и журналом аудита, а Документатор становится пересобираемой производной — индексом точного текста с passage/line-адресацией, literal-поиском (семантика — opt-in), графом ссылок, coverage/scopesheet, цитатами с привязкой к git-ref и честным abstention. **C1 (БД как источник истины, changesets, approvals, сервер, snapshots) не имеет фундаментального смысла** и переводится в not-planned; C3 (слой изменений) и C5 (модель знаний) — двери, не дорожная карта. Заведение C2 происходит только через эксперимент E1 (1–2 дня, офлайн, literal-only): если он закрывает ≥50% реальных read-интентов первым ответом с цитатой при цене ≤ grep+read и детерминированной пересборке — C2 строится; иначе принимается C6 (не заводить компонент, усилить grep и правила `check_all`).

## Rationale
- **4/4 против C1:** сервис-владелец корпуса дублирует гарантии git (атомарность, история, revert, diff) за измеренные 4–9× по токенам/вызовам и ломает `git revert` как точку отката; его уникальные преимущества существуют только внутри сервисной БД.
- **4/4 за C2:** единственная измеренная дыра текущего контура — не хранение, а извлечение: passage/line retrieval с цитатой, impact analysis и coverage; fidelity зеркала уже доказана (27/27), discovery — нет (recall 0.38, 3–200× grep, overfetch до 5.9×).
- **Скрытое состояние — корень всех симптомов:** 14 багов читаются как одно свойство «два представления одного корпуса с непроверяемой связностью»; у C2 скрытого состояния нет by design (артефакт пересобирается из git, откат = `rm`).
- **Человеческая ценность — на чтении, а не записи:** агент делает десятки чтений за сессию, оператор — единицы активаций; карточка без delta делает approve ритуалом, а passage с цитатой и abstention снижают и нагрузку агента, и риск ложных утверждений.
- **C5/C3 преждевременны:** модель знаний на ~37 документах — оверинжиниринг; слой изменений не окупается без измеренной частоты multi-doc пакетов. Максимальная простота: сначала доказать ценность индекса.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (job-to-be-done) | Agreed | работа агента — чтение/извлечение под нагрузкой контекста; файлы+grep не дают passage/цитату/impact/coverage |
| SUBJ-002 (концепции) | Agreed | C2 выбрана; C1 отвергнута; C3 — дверь; C5 — закрыта; C6 — fallback при провале E1 |
| SUBJ-003 (порог «10x») | Agreed | passage/line + citation + impact + coverage + abstention + determinism; числа — в E1 |
| SUBJ-004 (минимальная форма) | Agreed | build-артефакт + CLI, без сервера/состояния; семантика opt-in; ноль новых активаций оператора |
| SUBJ-005 (решение/kill) | Agreed | E1 1–2 дня; success/fail; C1 — not-planned сразу, архивная фиксация после E1; governance-вопросы оператору |

## Conflicts & Disagreements
- **Границы корпуса (разрешён).** R&S в Phase 2 допускал specs-only; Ops/HCD/Arch — весь `docs/`. Принято: весь манифест-трекаемый корпус (specs + guides + archive с явным статусом); legacy/non-md — вне scope с reason-coded scopesheet. Иначе coverage остаётся 43%-классом.
- **Семантика в MVP (разрешён).** Принято: opt-in extra (pinned модель, model-id в артефакте, degradation до literal); в критический путь E1 не входит, чтобы не засорять экономику.
- **Форма доставки (разрешён).** Принято: файловый read артефакта; HTTP-сервер в MVP запрещён; C4-фасад — только при доказанном спросе dist-хостов.
- **Срок похорон C1 (разрешён).** Architect: после E1; R&S/Ops: not-planned сразу; HCD: решением, не постепенно. Принято: not-planned сразу (никаких работ по сервису), архивная фиксация кода — после E1.
- **Governance: где живёт компилятор (открыт).** Architect/R&S — пакет в `../documenter` + wheel; Ops — обычный детерминированный инструмент в `council-dev/tools/`. → Post-Council Q1.

## Reservations
- **Architect:** C2-only MVP; C4 отложен; JSON-каталог + meta.json; exhaustive recall literal = 1.0 — kill-порог; решение о судьбе C1 — по E1, а не по инерции приёмки.
- **Reliability & Security:** determinism, citation→revision и scopesheet — контрактные требования до E1, а не фичи; любое недетектированное расхождение артефакта с источником — немедленный kill; approve только in-chat.
- **Human-Centric Designer:** каждая выдача — цитата + doc-id + file + line-range + git-ref; abstention 100%; ноль новых активаций; индекс обязан отвечать «чего он не знает».
- **Operations Engineer:** baseline и kill-счётчики — до старта; без телеметрии мерить по read-логам сессий и git log; семантика не должна тянуть Linux-x86_64-привязку в MVP.

## Session Terms
- **C1–C6** — концепции-кандидаты: служба-истина / compiled index / change layer / context service / knowledge model / не заводить.
- **docs compiler** — детерминированная сборка индекса из `docs/` + git; артефакт-производная, не носитель истины.
- **passage retrieval** — выдача точного фрагмента с номерами строк, а не документа/секции целиком.
- **scopesheet** — явный перечень того, что вошло в индекс и что исключено с reason-кодом.
- **abstention** — честный ответ «не найдено / вне scope» вместо правдоподобного мусора.
- **determinism/rebuild** — тот же git-ref даёт побайтово тот же артефакт при независимой пересборке.
- **impact analysis** — ответ «что затронет изменение документа/секции X» через граф ссылок.
- **context pack** — собранный набор passages с цитатами, бюджетом и freshness под задачу агента.

## Open Questions
1. Где живёт компилятор: `../documenter` как Python-пакет + wheel, `council-dev/tools/` как обычный инструмент, или гибрид (ядро в `../documenter`, тонкий CLI в `tools/`)? Что происходит с репозиторием-службой?
2. Кто исполняет и принимает E1 (оркестратор, оператор, отдельная сессия), и кто владеет компилятором после успеха?
3. Сохраняется ли имя «Документатор» за компилятором, или продукт переименовывается (например, `docs-index`), чтобы разорвать связь с убитой концепцией службы?
4. Когда включать семантический слой: сразу после E1 при доказанном спросе или только при провале literal-режима на части интентов?
5. Включать ли guides/archive в первый артефакт или начать со specs и расширить после E1? (Консенсус — весь корпус; вопрос на случай, если оператор захочет сузить MVP.)

## Material Questions (per role)
- **Architect:** [1] где живёт компилятор; [3] имя/идентичность.
- **R&S:** [1] governance; [4] условие включения семантики; [2] владелец приёмки.
- **HCD:** [3] имя и объяснение оператору; [5] границы первого артефакта; [4] семантика.
- **Ops:** [1] где живёт и кто платит; [2] кто исполняет E1; [5] стоимость полного корпуса.

## Action Items
1. **Оператор:** утвердить концепцию C2 и запуск E1; ответить на Post-Council Q1–Q2 (Q3–Q5 — по желанию).
2. **Оркестратор:** провести E1 по протоколу Приложения A (офлайн, literal-only, 1–2 дня) и опубликовать отчёт pass/fail с числами.
3. **При успехе E1:** построить C2 MVP по контракту Приложения B — CLI `build/query`, JSON-артефакт + `meta.json`, scopesheet, цитаты с git-ref, детерминизм, без сервера и записи; семантика — отдельным opt-in extra.
4. **При провале E1:** принять C6 — усилить grep-обёртку и правила `check_all`, компонент не заводить; зафиксировать решение в WIP.
5. **`../documenter`:** пометить C1 not-planned (ADR-003/005/010, changesets, approvals, serve, snapshots, import-as-truth, auth); сохранить git-историю; извлечь активы (section extractor, §-адресация, FTS-обвязка, embeddings-bootstrap) для компилятора.
6. **После E1, через Documentation Worker:** нормативные правки — `documenter-service/index.md` 2.2.0 (производный статус, смерть службы), `AGENTS.md` §1.7/§2, `documentation-rules`, `tools/README.md` (prose-contract synchronization); один atomic commit после approve.
7. **Baseline для C3:** измерить частоту multi-doc пакетов по git history `docs/spec/` и cadence approval-карт; зарегистрировать kill-счётчики.
8. **WIP:** после approve добавить секцию «Documenter → docs compiler» с E1 как первым шагом.

## Task Findings
- [critical] **C1-ACCIDENTAL-COMPLEXITY:** сервис-владелец корпуса дублирует гарантии git за 4–9× и ломает `git revert`; это свойство концепции, не реализации (Architect).
- [critical] **APPROVE-NOT-CENTRALIZABLE:** акт approve не переносится в HTTP без потери канонического носителя; write-path создаёт второй канал согласования (R&S, подтверждено HCD/Arch).
- [critical] **HIDDEN-STATE:** два представления корпуса с непроверяемой связностью порождают весь баг-лист; у C2 этого класса нет by construction (R&S).
- [high] **READ-IS-THE-JOB:** дефицит текущего контура — passage/line, цитата, impact, coverage, abstention, а не хранение/запись (Architect+HCD).
- [high] **READ-ECONOMICS-FAIL:** recall 0.38, 4/9 пустых запросов, 3–200× grep, overfetch до 5.9× (все роли).
- [high] **APPROVE-RITUAL:** карточка без delta и обязательного объекта превращает approve в ритуал; человеческая ценность — видимая цитата и «не найдено» (HCD).
- [high] **C5-OVERKILL:** модель знаний на ~37 документах — случайная сложность; C3 не окупается без измеренного спроса (R&S+Ops+Architect).
- [medium] **ACTIVATION-CURRENCY:** число операторских активаций — валюта доверия; компонент обязан давать ноль новых (HCD).
- [medium] **ZERO-STATE:** build-артефакт удаляется/пересобирается без последствий; сервер/БД/кэш — накладное состояние (Ops+Architect).
- [medium] **BASELINE-MISSING:** частота пакетов, cadence и стоимость сборки не измерены; kill-счётчики не зарегистрированы (Ops).
- [low] **IDENTITY-DRIFT:** имя «Документатор» связано с убитой концепцией службы; нужна ясность имени/владельца (Architect+HCD).

## Project-Wide Findings
— No cross-session findings. —

## Post-Council Clarifications
- [ ] Q1 (Architect+Ops): Где живёт компилятор: A — `../documenter` как Python-пакет + wheel; B — `council-dev/tools/` как обычный инструмент; C — гибрид (ядро в `../documenter`, тонкий CLI в `tools/`) · why: определяет владельца, поставку и стоимость сопровождения · Options: [A/B/C]
- [ ] Q2 (Architect+R&S+Ops): Кто исполняет и принимает E1: A — оркестратор в этой сессии/следующей; B — отдельная сессия с оператором; C — внешний исполнитель · why: E1 — точка go/no-go, нужен владелец результата · Options: [A/B/C]
- [ ] Q3 (HCD+Architect): Имя продукта: A — оставить «Документатор» за компилятором; B — переименовать в `docs-index`/`docs-compiler`; C — решить после E1 · why: разрыв с убитой концепцией службы · Options: [A/B/C]

## Escalation References
— None —

## Footer
— Backlog: активные deferred BLG-sess-swi-3 / sel-2 / sel-3 / v3--2 (expires 2027-03-02/07), open BLG-sess-v3--17/--18; разрешённых с прошлой сессии: нет.
— Cost baseline: duration=~35m · touchpoints=1 (коррекция рамки оператором) · replays=0 [provenance: WAL timestamps, operator reply count; D5-журнал: 0 запросов пояснений]

## Downgraded Critical Findings
— None —

## Consolidation Progress
- Step 0 Inventory: ✓ expected 4, received 4
- Step 1 Normalize: ✓ 24 rows from 4 roles (матрица — Приложение C)
- Step 2 Dedup: ✓ 12 merged, 5 resolved/1 open conflict
- Step 3 Consensus: ✓ resolved (4× agree, 0 blocked)
- Step 4a Analysis: ✓ rows placed
- Step 4b Determination: ✓ sections filled
- Step 4c Draft: ✓ main body < 300 lines

## Appendix A: Протокол эксперимента E1 (1–2 дня)

**Цель:** опровергнуть или подтвердить гипотезу, что read-only literal-индекс даёт новую ценность по сравнению с файлами + grep.

**Вход:** текущий `docs/` (specs + guides + archive), `CHANGELOGS/`, git-ref HEAD. Без сети, без ONNX, без сервера.

**Артефакт-прототип:** JSON-каталог: документы; секции с точными line-range; literal-индекс (полный обход); граф ссылок; scopesheet (включено/исключено с reason); `meta.json` (git-ref, хэши входов). Никакой записи, никаких changeset'ов.

**Интенты:** 9 search-запросов и 36 read-интентов из `report-read-eval-0.1.4.md` (D4: 22; v2: 14). Baseline — токены прямого grep+read из того же отчёта.

**Критерии успеха (все обязательны):**
1. ≥50% интентов закрыты первым ответом на уровне passage с цитатой (file + line-range + git-ref) без чтения целого документа.
2. Стоимость закрытого интента ≤ стоимости grep+read по baseline (метрика `chars/4`, отношения).
3. Независимый rebuild из чистой копии при том же git-ref даёт побайтово идентичный артефакт.
4. На заведомо бессмысленном запросе — abstention, без «ответа по всему корпусу».
5. Scopesheet полон: каждый исключённый путь имеет reason-код.

**Провал любого критерия → C6:** компонент не заводим; усиливаем grep-обёртку и правила `check_all`; фиксируем в WIP. Семантика в E1 не участвует.

**Отчёт:** `sessions/<id>/e1-report.md` с числами, примерами цитат, pass/fail по каждому критерию и решением.

## Appendix B: Контракт C2 MVP (при успехе E1)

- **Форма:** CLI `docs-index build [--ref <git-ref>]` / `docs-index query` (exit-codes 0/1/2 informational, как `check_all.py`); JSON-артефакт + `meta.json`; сервер отсутствует.
- **Вход:** `docs/` + `CHANGELOGS/` + git-ref; scope — весь манифест-корпус; legacy/non-md — excluded с reason.
- **Выход:** документы, секции, passages с line-range; literal-поиск (regex/дефисы/фразы); граф ссылок; impact analysis; scopesheet; цитаты с git-ref; abstention.
- **Семантика:** opt-in extra (pinned модель, model-id в meta, degradation до literal); не входит в базовый артефакт.
- **Trust:** детерминизм (rebuild побайтово); каждая выдача — цитата + doc-id + file + line-range + git-ref; ответ «вне scope» ≠ «не найдено».
- **Запись:** отсутствует. `docs/` пишется только Documentation Worker; git — истина и журнал аудита.
- **C4:** context packs — режим выдачи того же артефакта; HTTP-фасад только при доказанном спросе dist-хостов.

## Appendix C: Диспозиция C1 и активов

**Not-planned:** ADR-003 (one-way export as truth), ADR-005 (manifest hidden as service interface), ADR-010 (snapshot as recovery), changesets/approval endpoints, serve/ThreadingHTTPServer, schema-миграции, auth-канал, import-as-truth, backup-drills как единица резерва.

**Переиспользовать в компиляторе:** section extractor и §-адресация (§Name/§x.y), FTS5-обвязка для literal-индекса, embeddings/bootstrap (opt-in), abstention-floor, тесты на детерминизм/идемпотентность импорта.

**Сохранить:** git-историю `../documenter`; журналы BUGS/WISHES как историю пределов C1; consensus v1 как данные.

**C3 (дверь):** валидатор патчей поверх git; входной билет — измеренная частота multi-doc пакетов и дельта+audit в карточке. Работ сейчас нет.
**C5 (закрыта):** вернуться только при конкретном запросе потребителя на machine-readable claims.
