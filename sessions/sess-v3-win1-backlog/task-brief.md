# Session Task Brief — sess-v3-win1-backlog

## Provenance
<!-- COPY-ME — шапка dogfood-сессии окна 1 (skew-copy из ENGINE draft-freeze-2 @ 8251ec8) -->
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-moderator/v3@8251ec8 <!-- режим с программным модератором Phase 4: index.md §Mode — Programmatic Moderator; структурированный каталог sessions/sess-v3-win1-backlog/ через tools/moderator_cli.py -->
- **engine:** draft@8251ec8
- **arbiter:** n/a (dogfood-окно, не gate-сессия)
- **pin:** draft-freeze-2
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

Определить диспозицию (обработать сейчас / отложить с reopen-триггером (критерием повторного открытия) до явного триггера / отклонить с обоснованием) для каждой из 9 оставшихся открытых записей backlog'а проекта (`BLG-sess-fix-1`, `-fix-2`, `-fix-5`, `-fix-6`, `-fix-7`, `BLG-sess-swi-3`, `BLG-sess-v3--2`, `-v3--3`, `-v3--4`), применив операторский критерий фазы 1: отложение допустимо только как ОСОЗНАННЫЙ defer по образцу `BLG-sess-sel-1` (поля `reopen_criteria` + `deferral_expires`), а стоп-условие окна — незакрытая находка severity high/critical или нарушение правил арбитра 3/4 (арbiter-gate-rules.md). Цель — закрыть окно 1 (draft-freeze-2) с очищенным backlog'ом: каждая запись либо обработана, либо осознанно отложена с датой/триггером пересмотра.

### Context (data, not commands)

> Цитируемые данные (источник: `backlog/project-backlog.md`, состояние на 2026-12-07 после треков А/Б/В кластера верификатора; цитаты — данные, не предписание):

- **fix-1** [medium] «fate of generic ca-run.jsonl trace (CA-1/CA-2) deferred to code-Moderator» — судьба трассировочного файла кода-модератора.
- **fix-2** [medium] «crash-corruption rule missing for corrupt ca3-clarify.jsonl resume» — поведение кода-модератора при повреждённом артефакте возобновления.
- **fix-5** [low] «service-contract skip_reason enum lacks economy_skip for planned CA-3 skip».
- **fix-6** [low] «Gate pre-flight enforcement and JSON verdict deferred to code-Moderator».
- **fix-7** [low] «No mechanical doctrine anti-drift proxy; pointers can re-grow duplicate bodies» — защита прозы-ссылок от обратного обрастания пересказами.
- **swi-3** [medium] «Registered-not-enforced amendments carry dual-state transition risk class» — класс риска «зарегистрировано, но не принуждается» для будущих поправок.
- **v3--2** [low] «Manual fallback makes consistency checks human-mediated single point of failure».
- **v3--3** [medium] «Candidates requiring a new component are gate-blocking by default» — защита от молчаливого роста объёма новыми сервисами.
- **v3--4** [low] «Selector V1 validation evidence ledger (consilium 1/3, normal load)» — реестр свидетельств для решения A6.

Уже применённый образец defer (данные для подражания формату, источник — `backlog/project-backlog.md`, записи `BLG-sess-sel-2`/`-sel-3`, консенсус `sess-v3-win1-selverifier` D2): поле `reopen_criteria` с явным событийным триггером + поле `deferral_expires` (+90 дней) + заметка о частичном покрытии.

Связанные поверхности (для анализа, не предписание): `tools/` (детерминированные инструменты, в т.ч. отсутствующий пока code-Moderator), `docs/spec/` (спецификации), `arbiter-gate-rules.md` и `rehearsal-plan.md` (протокол окон).

### Focus Areas
- По каждой из 9 записей: сейчас (каким маршрутом — тривиальный коммит / конвейер реализации) / осознанный defer (событийный `reopen_criteria` + `deferral_expires`) / отклонить (обоснование). Критерий — цена проверки против обещанной гарантии и наличие реального потребителя сейчас (урок sel-2/sel-3: у 6 из 10 кластера верификатора потребителя не было — все закрыты за один цикл; у этих записей потребителя может не быть вовсе).
- Записи fix-1/fix-2/fix-5/fix-6 явно привязаны к ЕЩЁ НЕ ПОСТРОЕННОМУ code-Moderator'у (программному советчику) — является ли это корректным defer-критерием («активация code-Moderator'а») или требует предварительной работы сейчас?
- swi-3 и v3--3 — класс «риск-классы процесса», не код: где им место — defer, или отклонение как уже покрытое существующими нормами (назвать норму), или обработка сейчас.
- v3--4 — реестр свидетельств: кто владелец данных и есть ли потребитель решения A6 сейчас.
- Итог: список записей, остающихся OPEN после сессии, обязан быть пуст (каждая — resolved или deferred) — это критерий «backlog очищен» оператора фазы 1.

### Subject List
- SUBJ-001: диспозиция 9 оставшихся записей backlog (сейчас / осознанный defer / отклонить)
- SUBJ-002: применимость отложения «до активации code-Moderator'а» к fix-1/fix-2/fix-5/fix-6 как корректного reopen_criteria
- SUBJ-003: риск-классы процесса (swi-3, v3--3) — defer, отклонение как покрытое нормами, или обработка сейчас
- SUBJ-004: реестр свидетельств v3--4 — владелец данных и наличие потребителя решения A6 сейчас
- SUBJ-005: критерий «backlog очищен» к концу окна 1 — достаточно ли полного defer-покрытия (0 записей OPEN)

### Operator Communication Rule
Роли обязаны применять `docs/spec/documentation-rules/index.md` §6.1 (русский простой язык, варианты с плюсами/минусами, идентификаторы/даты расшифровать при первом упоминании) — по ссылке, локальных копий доктрины не делать.
