# Documentation Governance Specialist Review

## Summary Position
Аудит выявил критические разрывы разрешимости кросс-ссылок в файлах движка после Spec+Guide миграции, устаревшие версионные заявления и остаточные ссылки на сервисные модули, не маркированные как исторические.

## Key Findings

- [severity critical] **Разрыв разрешимости кросс-ссылок `../docs/…` — путь `docs/spec/` вместо `docs/`:** После миграции Spec+Guide все спеки перемещены из `docs/<id>/` в `docs/spec/<id>/`. В файле `.engine/draft-rehearsal-1/index.md` строка 341 содержит `../docs/protocol-core/index.md` и `../docs/glossary/index.md` — оба пути не существуют на диске (`docs/` содержит только директорию `spec/` и `guide/`). Это делает документ невалидным для любого парсера ссылок. Аналогично `index.md` строки 35, 74, 129 используют имена файлов без полных путей (`protocol-core/index.md`), которые требуют контекстного разрешения относительно движка. `<SUBJ-001>` `.engine/draft-rehearsal-1/index.md:341`, `.engine/draft-rehearsal-1/index.md:35`, `.engine/draft-rehearsal-1/index.md:74`, `.engine/draft-rehearsal-1/index.md:129`; `.engine/draft-rehearsal-1/koda-execution-mode.md:115`

- [severity critical] **Использование `draft/` как абсолютного пути внутри `.engine/` без явного контекста:** Файл `session-task-brief-template.md` содержит три ссылки вида `draft/index.md` (строки 23, 62, 72) и одну ссылку `draft/session-complexity-threshold.md` (строка 83). Относительно директории `.engine/draft-rehearsal-1/` эти пути ведут за пределы `draft/` или на несуществующие узлы — движок генерирует ссылки, но относительное разрешение от `draft/` vs `.engine/` различается. Строка 109 в `index.md` также ссылается на `draft/session-task-brief-template.md`. Без единого базового URL (BOM) ссылка не может быть разрешена. `<SUBJ-001>` `.engine/draft-rehearsal-1/session-task-brief-template.md:23`, `.engine/draft-rehearsal-1/session-task-brief-template.md:62`, `.engine/draft-rehearsal-1/session-task-brief-template.md:72`, `.engine/draft-rehearsal-1/session-task-brief-template.md:83`, `.engine/draft-rehearsal-1/index.md:109`

- [severity high] **Устаревшее версионное заявление «Aligned with»:** В `.engine/draft-rehearsal-1/index.md` строка 343 заявлено «*Aligned with planned architecture v0.4.0 and project reference 0.3.1*». Согласно манифесту, текущие версии — `planned-architecture` v0.6.1 и `project-reference` v0.5.1. Разница major-версии (v0.4 → v0.6 / v0.3 → v0.5) указывает на неполную синхронизацию контента, а сам атрибут alignment теряет ценность. `<SUBJ-008>` `.engine/draft-rehearsal-1/index.md:343`

- [severity high] **Устаревшее версионное заявление consolidation prompt:** `.engine/draft-rehearsal-1/session-consolidation-prompt.md` строка 164 гласит «*Aligned with fallback/index.md 0.3.0*». Операционный `fallback/` находится в другом workspace (`../council/`) и его версия должна быть проверена отдельно, однако этот engine-файл ссылается на него как на авторитет, создавая путаницу между v2-черновиком и v1-регламентом. Если fallback/version не соответствует 0.3.0, ссылка вводит в заблуждение. `<SUBJ-008>` `.engine/draft-rehearsal-1/session-consolidation-prompt.md:164`

- [severity medium] **Остаточная ссылка на `documenter-service` через `tools/check_all.py` в council-conduct docs:** `.engine/draft-rehearsal-1/index.md` строка 111 упоминает `tools/check_all.py` для schema-валидации `review-analyzer.json` — audit tool, чья спецификация частично описывает Documenter. Документация council-conduct ссылается на инструменты Documenter-контура внутри council-conduct документов; это residue выведенных сервисных модулей. При этом документер-сервис удалён (AGENTS.md §1.5), но ссылка остаётся живой. `<SUBJ-008>` `.engine/draft-rehearsal-1/index.md:111`

- [severity medium] **Неконсистентность фазовой нумерации Pre-Phase 0:** Движок определяет Pre-Phase 0 со служебными агентами CA-1/CA-2/CA-3 (`index.md` строки 72–159), тогда как `protocol-core/index.md` определяет Pre-Phase 0 шаг 5 как Clarification Pass (CA-3), а CA-1 и CA-2 являются частью Protocol Defaults step 1–4. В движке Pre-Phase 0 объединён Role Analyzer + Clarification Pass, что семантически расширяет protocol-core определение. Не является defect по B-ответу оператора Q2 (restatement-level drift), но создаёт риск рассинхронизации при следующем изменении protocol-core. `<SUBJ-003>`,`<SUBJ-004>` `.engine/draft-rehearsal-1/index.md:72`, `docs/spec/protocol-core/index.md:147–155`

- [severity low] **Отсутствие явной маркировки исторических консенсус-ссылок:** Ссылки на consenso-документы `sess-council-role-selection`, `sess-pre-council-grill-v2`, `sess-post-council-questionnaire-v2`, `sess-out-of-scope-findings-channel` (строки 74, 125–126, 217, 255 в index.md) содержат дату, но не имеют аннотации «[archive]» или аналогичной. По мере эволюции протокола эти consensus могут стать историческими и потребуют архивной маркировки согласно правилам AGENTS.md §2. `<SUBJ-008>` `.engine/draft-rehearsal-1/index.md:74`, `.engine/draft-rehearsal-1/index.md:125`, `.engine/draft-rehearsal-1/index.md:217`, `.engine/draft-rehearsal-1/index.md:255`

## Round 1 Responses

### Кросс-ссылки SUBJ-001 (общий грунт с Architect и CCA)

- **Подтверждаю** с Architect общую диагностику: `../docs/glossary/index.md` (line 341) и пять вхождений `../docs/protocol-core/index.md` (lines 20, 306, 316, 335, 341) ведут в никуда — подтверждено фактической структурой диска (`docs/glossary/` конвертирован в `docs/spec/glossary/` при миграции). Путь `.engine/draft-rehearsal-1/index.md` → `../../docs/glossary/index.md` → `docs/glossary/index.md` не существует; верный путь `docs/spec/glossary/index.md`.

- **Counter severity RS:** RS классифицирует `../docs/protocol-core/index.md` как *medium*, аргументируя что «в режиме fallback оператор читает вручную, это не меняет поведение». Однако governance-принцип требует проверяемости ссылок автоматически даже до code-based Moderator: если любой инструмент (такой как `check_engine_sync.py` из AGENTS.md §1.7) попытается верифицировать резолвимость refs — он упадёт. Кроме того, Broken-link-semantic error (когда оператор видит линк, который ведёт туда, где ничего нет) — это уже информационный дефект, нарушающий принцип self-contained readability engine-документов. Персистентный паттерн ошибок такого рода (уже дважды фиксированный, cfr. Architect note "has already fired twice") оправдывает сохранение **critical**.

- **Касательно `draft/` путей:** согласен с Architect и TA — неоднозначность разрешения относительных путей `draft/` зависит от рабочей директории вызова. Для dogfood-gate это блокирующая проблема, поскольку gate windows должны быть reproducible независимо от того, откуда запущена сессия.

### CA-3 артефакты SUBJ-004 (CCA, Architect, HCD overlap)

- **Adjust severity CCA:** CCA определил [critical] defect по полю `sequence_id` в `ca-run.jsonl` (line 156 engine/index.md). Я переклассифицирую в **не defect**: `ca3-clarify.jsonl` (Ca3ClarifyRecord, protocol-core §Service Agents line 112) и `ca-run.jsonl` (trace log, index.md line 156) — это два разных файла с разными схемами. Первый — содержательный артфакт CA-3 (сигналы, синтезированные вопросы, merge-рекорды); второй — исполняющий лог вызовов CA-3 агентов (append-only, monotonic `sequence_id`). CCA интерпретирует их как конфликт схемы, но contract-документы определяют их как отдельные artefacts. HCD также отмечает двойные ссылки, но справедливо — это вопрос ясности документации (почему два файла?), а не дефект контракта. Рекомендую отметить как **advisory** (уточнить назначение каждого файла в engine prose).

- **Поддерживаю рекомендацию Architect** (#4) задокументировать placement contract для fallback mode явно — это real architectural ambiguity между structured mode и fallback mode.

### «Exactly three roles» SUBJ-006 (Architect, RS, HCD, TA, CCA)

- **Подтверждаю** совместную позицию пяти ролей. HCD и Architect отмечают, что оператор, читающий consolidation-prompt без koda-profile overlay, получит противоречивые инструкции. CCA верно замечает, что Koda-профиль обеспечивает reading instruction override («read 'three roles' as 'activated roles'»), поэтому по критерию оператора Q2=B (materiality gate) это advisory-restatement-drift, а не behavioral defect — пока koda-overlay присутствует. Тем не менее, HCD справедливо подчёркивает: fallback operator, работающий полностью вручную и не имеющий доступа к `koda-execution-mode.md`, столкнётся с этим конфликтом напрямую. Рекомендую консервативный compromise: оставить Advisory severity (по Q2=B), но поддержать рекомендации Architect/CCA по замене жёсткого текста на dynamic reference, чтобы предотвратить дефект при любом способе использования.

### Исторические ссылки и [archive]-маркировка

- **Reaffirm original position.** Архитектурно корректная позиция: ссылки на консенсус-документы, помеченные датой, но без `[archive]` / `[history]` тегов, создают шум в будущем. Это low severity сейчас (пока всё работает), но growth debt. Поддерживаю рекомендацию #3.
- **Примечание о критерии легитимности:** из Task Brief Amendments Q5=A (strict collect, no live escalation) следует, что историческое качество ссылки определяется не только путём-под-архивом, но и аннотацией. Ссылка на устаревший консенсус без `[archive]` — дефект governance, потому что создаёт ложную иллюзию актуальности.

### Версионные заявления SUBJ-008

- **Ре-affirm.** Устаревшие версии v0.4.0/v0.3.1 при реальных v0.6.1/v0.5.1 — это clear divergence. Сохранение таких метаданных без автообновления вреднее чем их отсутствие.

### Session Manifest поля SUBJ-004 (CCA)

- **Соглашаюсь с переклассификацией CCA.** Изначально identified как medium behavioral defect, CCA корректно переклассифицировал в **advisory** (operator input authoritative per Q2=B, tools не парсят внутреннюю структуру `pre_phase_0`). Consistent с materiality gate.

## Recommendations

1. **Привести все кросс-ссылки к абсолютному пути `docs/spec/<id>/index.md`** — заменить `../docs/protocol-core/index.md` и `../docs/glossary/index.md` на корректные пути в пределах текущего workspace. Для ссылок на файлы движка (например `draft/index.md`) добавить базовый BOM-URL или явно зафиксировать base directory в преамбуле engine.

2. **Актуализировать версионные заявления** — обновить строку 343 index.md до `planned-architecture v0.6.1` и `project-reference v0.5.1` (или удалить атрибут alignment, если он больше не поддерживается автоматически). Проверить соответствие fallback/index.md 0.3.0 во втором workspace.

3. **Маркировать исторические consensus-ссылки** — для всех ссылок на устаревшие консенсусы (pre-migration) добавить явную аннотацию `[history]` или `[retired]` вместе с датой, чтобы отличить их от живых ссылок.

4. **Рассмотреть удаление ссылки на `tools/check_all.py` из council-conduct docs** — поскольку документер-сервис удалён, упоминание audit tool Documenter-контура внутри council-conduct документов создаёт ложную связь. Перейти к нейтральному описанию функции (schema validation).

5. **Задокументировать расхождение Pre-Phase 0 структуры** — явно указать в index.md, что в fallback mode Pre-Phase 0 расширен за счёт Role Analyzer (§Pre-Phase 0) сверх protocol-core определения, чтобы избежать путаницы при чтении protocol-core в отрыве от engine.

## Open Questions

- [MATERIAL] Какова ожидаемая стратегия разрешения `draft/` путей в engine-генерируемых документах? Должны ли ссылки `draft/index.md` разрешаться относительно `draft/` workspace (как указано в шапках) или требовать явного base URI? `<SUBJ-001>`

- [MATERIAL] Являются ли версионные заявления «Aligned with» в engine docs автоподдерживаемыми или ручными артефактами? Если автоподдержка отсутствует, следует ли вообще хранить их, учитывая что они уже рассинхронизировались? `<SUBJ-008>`

- [MATERIAL] Какую роль играет `koda-execution-mode.md` в текущей архитектуре? Файл ссылается на `fallback/index.md` как на authoritative источник, но `fallback/` отсутствует в текущем workspace — это архитектурный остаток или преднамеренный cross-workspace reference? `<SUBJ-007>`

## Status
concerns
