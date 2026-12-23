# Consensus Document — sess-doc-documenter-adoption

> **SUPERSEDED (2026-12-13, операторское решение):** сессия mis-scoped — консилиум ушёл в приёмку и мелкие фиксы вместо принципиального улучшения Документатора. Заменена сессией `sess-doc-documenter-fundamental`. Артефакты сохранены как данные (измерения, баг-лист), не как повестка.

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06
- **arbiter:** n/a (не gate-окно)
- **session:** sess-doc-documenter-adoption
- **brief:** v1 (рамка оператора O1–O4, CA-3 не запускался)

## Decision
Полное заведение Documenter как источника истины **на текущем состоянии (0.1.4) не оправдано** по критерию «экономика + качество»: write-path дороже текущего контура в 4–9× по вызовам/токенам при 4–5 согласованиях вместо 0–1, read-path выигрывает только на чтении целых документов и §-адресации (0.94–0.96×) и проигрывает на окнах (1.22–1.34×) и поиске (3–200× grep), а смена носителя истины ломает действующий якорь отката (`git revert` одного атомарного коммита). Консилиум принимает **поэтапную модель допуска**: (1) экспериментальный **read-mirror** (БД только читается, `docs/` — истина) разрешён уже сейчас; (2) **write pilot** — только после gate O3 + наблюдаемости lifecycle + audit-in-card + минимальной идентификации клиента; (3) **full cutover** — только после полного операторского канала approve, rehearsed rollback, refusal на divergent re-import, prehistory boundary и прохождения измеренных baseline-порогов. Три вопроса (границы корпуса, порог экономики, канонический носитель approve) вынесены оператору.

## Rationale
- **Экономика (4/4):** измерено ~9× токенов и 4× вызовов на пакете «создание+3 правки+bump» (16 вызовов / ~3 050 токенов / 5 approvals против 7 действий / ~330 токенов / 0–1); один неудачный шаг T3 добавил 12 вызовов и повторное согласование. Read-path выигрывает только на whole-doc чтении; section-overfetch +22% (D4), до 5.9× на узком окне; lexical recall 0.38, 4/9 запросов пустые.
- **Модель владения (Arch, поддержано R&S):** после cutover git становится односторонним экспортом (ADR-003/ADR-010), `git revert` перестаёт быть точкой отката; спецификация 2.2.0 буквально утверждает «There is no Documenter service» — полное заведение требует нормативной правки через Documentation Worker, а не только продуктовой.
- **Read-mirror безопасен по конструкции (4/4):** запись остаётся у Documentation Worker, БД пересобирается `import`/`reindex`; второй источник истины не возникает, откат — удаление БД. Риск — ложное доверие из-за `verify = match` при потере frontmatter (BUG-006) и неполного coverage (guides 0/6, legacy RU, non-md).
- **Gate привязан к этапу (4/4):** O3 (DOC-BUG-011/012/014 + WISH-017/018) блокирует запись, не чтение; auth и rollback — условия поздних этапов, а не запрет зеркала. Price-gate (экономика) и integrity-gate (auth, rollback, lifecycle) ортогональны.
- **Откат и история — главный структурный риск (R&S+Arch):** нет единого якоря «БД+git»; backup БД — единственная единица резерва, snapshot — производная; `prehistory: unavailable` и divergent re-import необратимо затирают version notes. Лечится rehearsed rollback + prehistory boundary + refusal, а не лозунгом.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (модель владения) | Conditionally Agreed | dual-plane, staged; полное заведение только после нормативной правки; гайды — открытый вопрос |
| SUBJ-002 (read-path) | Agreed | read-mirror разрешён сейчас (never-write); ценность — whole-doc + §; улучшения WISH-010/011/013/014, BUG-006/007 |
| SUBJ-003 (write-path) | Conditionally Agreed | O3 + lifecycle + audit-in-card + minimal auth; пакетная карточка с per-doc delta; `semantic_object` обязателен |
| SUBJ-004 (переход/непрерывность) | Conditionally Agreed | prehistory boundary; rehearsed rollback; refusal на divergent re-import; docs — генерируемый экспорт |
| SUBJ-005 (ворота/критерии) | Conditionally Agreed | price-gate и integrity-gate раздельно; baseline-измерения обязательны; kill-критерии |

## Conflicts & Disagreements
- **Гайды в корпусе БД (открыт).** Architect: гайды обязаны войти в БД, иначе Spec+Guide ломается наполовину. Ops/R&S: допустима явная граница «spec-корпус в БД, guides/legacy/non-md — файловая плоскость». HCD: важна явная печать scope. → Post-Council Q1.
- **Порог экономики (открыт).** Architect: break-even ≤2× на пакетах ≥3 ops (≤1× — архитектурный пол из 4 вызовов). Ops: даже 1× не окупает постоянные издержки при малом корпусе и редких пакетах. HCD: содержание одобрения важнее числа активаций. → Post-Council Q3.
- **Канонический носитель approve (условно разрешён).** HTTP-changeset допустим при обязательном `semantic_object`, карточке с per-doc delta и идентифицированном операторском канале; in-chat форма остаётся фасадом. Нужна правка спецификации 2.2.0 → Post-Council Q2.
- **Auth как блокер (разрешён).** Architect/R&S сначала требовали WISH-020 до заведения; принято этапное решение: минимальная фиксация клиента на pilot, полный канал на full cutover.
- **Read-mirror до O3 (разрешён).** Ops R-01 требовал O3 до любого эксперимента; принято: O3 относится к записи, зеркало — never-write.

## Reservations
- **Architect:** единого автоматического якоря «БД+git» нет; это документированный known-risk, а не тихое допущение. Полное заведение без гайдов в корпусе нарушает Spec+Guide.
- **Reliability & Security:** integrity-gate не снимается дешёвой экономикой; до замыкания границы in-chat акт сильнее endpoint; divergent re-import — refusal на cutover; `verify` обязан сравнивать все поля.
- **Human-Centric Designer:** пакетный approve допустим только с per-document delta (delta-collapse); `semantic_object` обязателен сервером; нужен человекочитаемый журнал approve поверх снапшотов; `docs/` остаётся читаемым экспортом.
- **Operations Engineer:** пороги — гипотеза до baseline (частота multi-doc пакетов, approval cadence, dry-run cutover); операционные издержки (backup + drill + model cache + releases) могут перевесить даже 1×.

## Session Terms
- **read-mirror** — режим, где БД только читается и пересобирается импортом, а `docs/` остаётся источником истины.
- **write pilot** — ограниченная запись через changeset на изолированном поддереве при работающем файловом контуре.
- **cutover** — необратимый шаг смены носителя истины с файлов на БД.
- **price-gate** — экономическое условие допуска (токены/вызовы/согласования против baseline).
- **integrity-gate** — условие целостности (аутентификация approve, rehearsed rollback, наблюдаемый lifecycle), независимое от цены.
- **rehearsed rollback** — отрепетированный в изолированной копии откат БД→экспорт→git→повторный импорт с замером времени и потерь.
- **delta-collapse** — сводная карточка пакета с разворачиваемым diff по каждому документу.
- **dual-plane** — явное разделение плоскости БД-истины и файловой плоскости (guides/legacy/non-md/engines).

## Open Questions
1. Входят ли гайды (Spec+Guide, RU) в корпус БД при полном заведении, или остаются файловой плоскостью с явным scope-отчётом?
2. Каков финальный порог экономики: ≤2× на пакетах ≥3 ops достаточно, или нужен отдельный учёт операционных издержек даже при 1×?
3. Является ли HTTP-акт approve допустимым каноническим носителем Instant operator approval после замыкания границы, или канон требует in-chat акт, а HTTP остаётся админ-фасадом?
4. Кто владеет исправлениями Documenter и приёмкой этапов (отдельный репозиторий `../documenter`), и как фиксируется решение оператора по каждому этапу?
5. Должен ли read-mirror включать архив (читается по id, но не индексируется) или архив остаётся вне эксперимента?

## Material Questions (per role)
- **Architect:** [1] гайды в корпусе; [3] канонический носитель approve.
- **R&S:** [2] достаточность rehearsed rollback против непрерывной сверки; [4] владелец приёмки; [5] архив в зеркале.
- **HCD:** [1] scope и читаемость `docs/`; [3] журнал approve; [2] содержание против числа активаций.
- **Ops:** [2] порог экономики; [4] кто платит за этапы; [1] второй контур гайдов.

## Action Items
1. **Оператор:** утвердить поэтапную модель допуска (Приложение A) и ответить на Post-Council Q1–Q3.
2. **Оркестратор (council-dev):** после approve добавить секцию дорожной карты в `WIP.md` и закоммитить артефакты сессии одним atomic-коммитом.
3. **Documenter (`../documenter`):** закрыть gate O3 — DOC-BUG-011 (ранняя валидация `update_section`), DOC-BUG-012 (терминальный lifecycle, cancel/list/failed), DOC-BUG-014 (native-документ не даёт `schema/changelog-path-missing`), DOC-WISH-017 (delta/preview в карточке), DOC-WISH-018 (list/cancel/failed).
4. **Documenter:** условия write pilot — lifecycle-наблюдаемость под синтетическим сбоем commit, audit-in-card (DOC-WISH-021, advisory, never-gating), минимальная идентификация клиента (pid/uid/port + предупреждение при совпадении submit/approve), обязательный `semantic_object`.
5. **Documenter:** условия full cutover — полный операторский канал approve/commit (токен/socket), rehearsed rollback drill с замером, refusal вместо dump+warn на divergent re-import, compare-all-fields в `verify` (класс DOC-BUG-006).
6. **Оркестратор/Ops:** собрать baseline до вердикта — частота multi-doc пакетов из git history `docs/spec/` за Q4 2026, текущая cadence approval-карт, длительность dry-run cutover на throwaway DB.
7. **Оркестратор + Documentation Worker:** после approve — нормативная правка `docs/spec/documenter-service/index.md` 2.2.0 (убрать «There is no Documenter service», описать этапы/плоскости), `AGENTS.md` §2 и `documentation-rules` §5; один changeset через Documentation Worker.
8. **Documenter:** обновить журналы `BUGS.md`/`WISHES.md` ссылками на эту сессию и статусами gate-условий.
9. **Оператор/оркестратор:** зафиксировать kill-критерии этапов (Приложение A) до старта write pilot.

## Task Findings
- [critical] **OWNERSHIP-BREAK:** модель «БД — истина» ломает `git revert`/single-commit как точку отката; нужен rehearsed rollback и нормативная правка (Architect).
- [critical] **AUTH-ANCHOR:** approve/commit не аутентифицированы; `operator_id` — заявленный, не фактический; якорь целостности неверифицируем (R&S, подтверждено Architect/HCD).
- [critical] **NO-ROLLBACK:** нет проверенной точки отката содержимого БД; backup — единственная единица резерва, snapshot — производная (R&S).
- [high] **WRITE-TAX:** 4–9× вызовов/токенов и 4–5 согласований против 0–1; атомарность не окупает налог на текущем корпусе (Ops+Architect).
- [high] **DUAL-WRITER:** гайды/legacy/non-md вне корпуса создают второй источник истины при объявлении `docs/` экспортом (Architect).
- [high] **HISTORY-IRREVERSIBLE:** `prehistory: unavailable` и divergent re-import необратимо затирают version notes (Architect+R&S).
- [high] **COVERAGE-GAP:** 6 guides, 2 legacy-RU, non-md вне корпуса; coverage 43% на сессии v2; archive не индексируется (Ops).
- [major] **ORPHAN-CHANGESETS:** approved после неудачного commit — тупик без cancel/list; сироты невидимы (R&S).
- [major] **FALSE-VERIFY:** `verify` печатает `match` при потере frontmatter; ложный сигнал целостности (R&S).
- [major] **AUDIT-EROSION:** созданный через API документ даёт `high` в собственном audit; audit не в карточке (R&S+HCD).
- [major] **CARD-WITHOUT-DELTA:** карточка без delta и обязательного `semantic_object` делает approve ритуалом (HCD).
- [medium] **SEARCH-ECONOMICS:** lexical recall 0.38, end-to-end 3–200× grep, precision 0.18 (Ops+Architect).
- [medium] **BASELINE-MISSING:** цена cutover, частота пакетов и approval cadence не измерены (Ops).
- [low] **KILL-CRITERIA-MISSING:** пороги остановки не формализованы (Ops).

## Project-Wide Findings
- [ ] 1 · [medium] BLG: нормативный дрейф — спецификация 2.2.0 утверждает «There is no Documenter service», тогда как сервис реализован и испытывается · why: документация может молча противоречить рантайму · approve/dismiss/defer?
- [ ] 2 · [low] BLG: отсутствие механической проверки границ корпуса (гайды/legacy/non-md) · why: неполнота корпуса маскируется под истину · approve/dismiss/defer?

## Post-Council Clarifications
- [ ] Q1 (Architect+Ops): Границы корпуса при полном заведении: A — гайды входят в БД (полная Spec+Guide модель); B — в БД только specs, guides/legacy/non-md — файловая плоскость с явным scope-отчётом; C — отложить до данных пилота · why: определяет объект решения O1 и риск второго источника истины · Options: [A/B/C]
- [ ] Q2 (Architect+R&S+HCD): Канонический носитель approve: A — HTTP-changeset после замыкания границы (токен + обязательный `semantic_object` + per-doc delta), in-chat — фасад; B — in-chat акт остаётся каноном, HTTP — админ-фасад; C — отложить до нормативной правки · why: определяет, сохраняется ли принцип Instant operator approval · Options: [A/B/C]
- [ ] Q3 (Ops): Порог экономики: A — измеренный break-even ≤2× на пакетах ≥3 ops + approvals <2× текущей cadence + собранный baseline; B — строже: даже 1× недостаточно, пока не измерены операционные издержки; C — оператор назначает после baseline · why: без порога вердикт «заведено/нет» неверифицируем · Options: [A/B/C]

## Escalation References
— None —

## Footer
— Backlog: активные deferred BLG-sess-swi-3 / sel-2 / sel-3 / v3--2 (expires 2027-03-02/07), open BLG-sess-v3--17/--18; разрешённых с прошлой сессии: нет.
— Cost baseline: duration=~30m · touchpoints=1 (3 вопроса рамки одним блоком) · replays=0 [provenance: WAL timestamps, operator reply count; D5-журнал: 1 запрос уточнений рамки]

## Downgraded Critical Findings
— None —

## Consolidation Progress
- Step 0 Inventory: ✓ expected 4, received 4
- Step 1 Normalize: ✓ 27 rows from 4 roles (матрица — Приложение B)
- Step 2 Dedup: ✓ 14 merged, 3 unresolved/3 resolved conflicts
- Step 3 Consensus: ✓ conditionally resolved (4× concerns, 0 blocked)
- Step 4a Analysis: ✓ rows placed
- Step 4b Determination: ✓ sections filled
- Step 4c Draft: ✓ main body < 300 lines

## Appendix A: Поэтапная дорожная карта допуска

### Этап 0 — Read-mirror (разрешён сейчас)
- Режим: БД только читается; `docs/` — истина; запись только через Documentation Worker; `import`/`reindex` — admin plane; **ни одного changeset'а**.
- Условия: scope-excluded отчёт (что вне корпуса), compare-all-fields `verify` (или явный known-risk BUG-006), freeze-протокол `docs/` на время экспериментов, без `--prune` в проде.
- Метрики: стоимость чтения (whole-doc/окна), coverage %, recall/search, selector; baseline approval cadence.
- Kill: read overhead >1.2× baseline после улучшений; потеря доверия к `verify`; дрейф `docs/`.

### Этап 1 — Write pilot (изолированное поддерево)
- Вход: O3 закрыт (DOC-BUG-011/012/014 + WISH-017/018) + lifecycle-наблюдаемость + audit-in-card (WISH-021) + minimal client identity + обязательный `semantic_object` + пакетная карточка с per-doc delta.
- Режим: один пакет документов; параллельный файловый контур; `export`+diff-verified перед каждым шагом.
- Метрики: токены/вызовы/согласования на пакет ≥3 ops, ошибки, откаты, approval load.
- Kill: write >2× A после фиксов; approvals ≥2× текущей cadence; любой orphan/потерянный changeset.

### Этап 2 — Full cutover (только по явному approve оператора)
- Вход: полный операторский канал approve/commit; rehearsed rollback drill (БД→export→git→wipe→re-import→verify) с замером; refusal на divergent re-import; prehistory boundary tag; нормативная правка 2.2.0/AGENTS/documentation-rules через Documentation Worker; решение по гайдам (Q1).
- Режим: БД — истина; `docs/` — генерируемый экспорт, никогда не пишется руками; re-import запрещён кроме emergency restore.
- Kill: провал drill; потеря prehistory; расхождение export↔DB; нарушение порогов Q3.

### Этап 3 — Улучшения после допуска (read/write)
- Read: passage/line API (WISH-010), literal/exhaustive search (WISH-014), archive search (WISH-011), selector precision (WISH-013), degenerate chunks (BUG-007), coverage endpoint (WISH-015).
- Write: insert/append section (WISH-016), strict input validation (WISH-019), full auth channel (WISH-020), 0.2.0 provenance/revisions/tombstones.

## Appendix B: Нормализационная матрица (сводка)
| Subject | Роли | Сводная находка | Severity |
|---|---|---|---|
| SUBJ-001 | Arch, R&S, HCD, Ops | смена носителя истины ломает revert/единственного писателя; нужен dual-plane и нормативная правка | critical/high |
| SUBJ-002 | Arch, Ops, HCD | read ценен на whole-doc/§, но coverage/discovery неполны; mirror допустим never-write | high/medium |
| SUBJ-003 | Arch, R&S, HCD, Ops | write 4–9×, карточка без delta, auth/lifecycle дефекты; gate O3 + улучшения | critical/high/major |
| SUBJ-004 | Arch, R&S, HCD, Ops | история/откат необратимы без drill/boundary; migration технически детерминирована | critical/high |
| SUBJ-005 | Arch, R&S, HCD, Ops | пороги и kill-критерии не формализованы; price/integrity раздельно; baseline обязателен | medium/low |
