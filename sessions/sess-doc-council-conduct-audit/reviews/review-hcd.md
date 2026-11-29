# Human-Centric Designer Review

## Summary Position
Документация обладает глубокой концептуальной проработкой, но для оператора, вручную исполняющего fallback-процедуру, перегружена когнитивными требованиями к одновременной обработке структурных схем и свободного текста, а также содержит противоречия в терминах ролей и артефактов, которые затрудняют безальтернативное исполнение протокола человеком.

## Key Findings

- [severity critical] `session-consolidation-prompt.md` требует от оператора одновременно нормализовать матрицу N×6, дедуплицировать находки по трём различным критериям (identical, conflicting, converging), определить паттерны консенсуса и записать структурированный документ до 300 строк — всё в одной ручной операции без автоматической помощи. Это превышает разумную рабочую память человека при работе с техническими спецификациями: оператор вынужден выполнять роль и модератора, и аниматора, и рецензента одновременно. `SUBJ-002`, `SUBJ-006`.

- [severity critical] Противоречие в подсчёте ролей создаёт риск некорректного состояния сессии: `session-consolidation-prompt.md` (строка 14) однозначно гласит «You are reading output from exactly three roles», тогда как `koda-execution-mode.md` (строки 160–165) предписывает читать «three roles» как «activated roles» (то есть переменное число). Оператор, читающий consolidated prompt как инструкцию, не сможет определить, является ли третья роль недостающей или он просто должен игнорировать extended roles. При этом `protocol-core/index.md` §Role Activation Rules допускает до пяти активных ролей. `SUBJ-006`.
  - **Подтверждено Architect**: тот же conflict идентифицирован как SUBJ-006 [severity high]; Architect рекомендует параметризовать constraint на «activated roles». Я подтверждаю severity до **critical** с точки зрения HCD: это не архитектурный дефект, а операторская точка отказа — инструкция в consolidation prompt прямо задаёт неверное ожидание перед тяжёлой операцией консолидации; если оператор пропустит extended роль из-за жёсткого «three», консенсус-документ будет структурно неполным, что может сделать весь раунд invalid.

- [severity medium] Терминологический разрыв между `role_status` из `service-contract/index.md` (§Frozen Enumerations: `agree`, `concerns`, `blocked-in-scope`, `blocked-escalation`) и текстом `review-<role>.md` структуры в `index.md` (строка 62: `agreed` — опечатка вместо `agree`) и в `protocol-core/index.md` (строка 188: `agree`): оператор будет использовать слово `agreed` (по образцу шаблона), а Layer 0 ожидает `agree`. В fallback-режиме это приводит к `invalid-format` → `blocked-escalation` с `reason = information-gap` согласно `service-contract` §InvalidFormat Policy, что парадоксально превращает простую опечатку в критический блок. `SUBJ-002`, `SUBJ-004`.
  - **Уточнено по CCA**: CCA подтверждает различие display-string (`information gap`, пробел) vs wire-value (`information-gap`, kebab-case) в engine/index.md строке 221, что подтверждает опасение о каскаде ошибок через frozen enumerations. Я адаптирую формулировку: проблема не только в `agreed`/`agree`, но и шире — несоответствие prose-форматов wire-value across engine, brief template и service contract создаёт operator confusion, который особенно опасен в fallback где нет auto-validation. Severity остаётся medium — ошибка исправима, но паттерн системный.

- [severity medium] Фаза 5 Promotion Gate (engine `index.md` строки 215–248) требует от оператора вычислять SHA-256 хэш над finding'ом вручную (`hash = sha256 over the originating finding's summary+justification at capture time`), затем форматировать длинный provenance run в обратном апострофе, затем запускать скрипт и adjudicate дедуп-кандидатов. Для оператора, не имеющего доступа к командной строке или работающего полностью вручную, эта операция недостижима без инструментальной поддержки. Документация не предусматривает упрощённую версию для ручного исполнения. `SUBJ-003`, `SUBJ-007`.
  - **Подтверждено Architect** (SUBJ-003 [severity low]) и **RS** (cryptographic mismatch found — `sha256:<64hex>` backticked format divergence). RS добавляет важный аспект: отсутствие crash-resume checkpoint для Consolidation Prompt означает, что если оператор прервётся после Step 3 и начнёт заново, все найденные consensus будут потеряны. Из этих двух HCD-находок совместная оценка: SHA-256 hand-calculation — **medium** (оператор может скопировать-вставить через CLI, если доступен), но отсутствие checkpoint — **medium+**, потому что это мультиплицирует когнитивную нагрузку при повторном запуске фазы 3. Рекомендация 3 расширяется: добавить checkpoint mechanism (post-finding-extraction / pre-consensus-write) для обоих уровней gate (full tool-assisted и simplified manual).

- [severity low] Двойные ссылки на `ca3-clarify.jsonl` (engine index.md строка 137) и `ca-run.jsonl` (engine index.md строка 156) в рамках одного Clarification Pass создают путаницу о том, какой файл является единым append-only артфактом CA-3. `protocol-core` (строка 112) говорит об `ca3-clarify.jsonl`, а engine index.md в trace-шаге ссылается на `sessions/<id>/service-agents/ca-run.jsonl` для общего trace. Оператор не знает, куда писать сигналы синтеза. `SUBJ-004`.
  - **Усилено Architect** (SUBJ-004 [severity medium]): Architect выявил, что проблема шире — отсутствует явное размещение артефакта CA-3 в fallback namespace rule. Контракт execution-runtime предполагает canonical JSON artifacts в structured session dirs, но fallback явно exempted. Архитектурная точка разлома между structured-mode и fallback-mode контрактами определяет, *где именно* на диске живёт `ca3-clarify.jsonl` в fallback режиме. HCD подтверждает: для оператора не имеет значения архитектурная тонкость, важно — куда писать/читать. Без чёткой инструкции оператор либо создаст файл в неверном месте, либо пропустит его entirely. Повышаю severity до **medium**.

- [severity low] `session-task-brief-template.md` строка 39–45 определяет Questionnaire per Role строго для трёх ролей (Architect, Reliability & Security Specialist, Human-Centric Designer). Если сессия включает Extended role, оператор не видит явного указания добавить секцию questionnaire для этой роли — инструкция молчаливо расширяется через контекст, но шаблон физически пустой. `SUBJ-005`.
  - **Там же TA**: TA поднимает смежный вопрос Q4 — canonical Subject ID формат (`SUBJ-[0-9]{3}` vs `SUBJ-XXX`). HCD подтверждает: если Extended role не имеет pre-defined questionnaire секции, operator должен знать имя формата Subj-ID для этой роли. Но это уже procedural вопрос, не документальный defect — оставляю severity low.

## Round 1 Responses

### Cross-role synthesis

**1. Path breakages (SUBJ-001) — unanimous agreement on critical/high severity.**
Все пять ролей обнаружили сломанные cross-reference пути после Spec+Guide миграции. Architect и DocGov идентифицировали их как architectural defects, RS — как иллюзию связности, TA — как нерезолvable refs в template. С точки зрения HCD: сломанные ссылки — это не cognitive load, это *blocking* condition. Оператор не может выполнить ни один шаг, требующий открыть referenced файл. Однако для pure fallback-operator без командной строки это решается переопределением путей вручную; поэтому с HCD-точки severity — **medium** (blockable but resolvable by work-around), согласуясь с выводом RS [medium].

**2. «Exactly three roles» constraint (SUBJ-006) — confirmed as HCD-critical.**
All four roles reviewing this (HCD, Architect, RS, CCA) independently flagged the hardcoded «exactly three roles» in consolidation-prompt. Architect rated it high (architectural), RS low (textual), CCA advisory (prose interpretation resolves it). HCD retains **critical** because from the operator's standpoint this is not text — it's a behavioral constraint embedded in the instruction the operator must follow. If the operator sees «three roles» while five were activated, the operator has no guidance on whether to stop and wait, ignore extras, or proceed assuming an error. This is a decision paralysis point — the defining characteristic of HCD-critical severity.

**3. Cognitive overload of consolidation step — unique to HCD, unchallenged.**
No other role independently identified the multi-operation cognitive burden (matrix normalization + triple dedup + consensus pattern detection + 300-line cap in single operation). RS noted crash-resume gap (Step 4 is single-shot without checkpoints), which compounds the problem. This remains HCD-exclusive and stands as **critical** — there is no compensating safety net in the documentation.

**4. Operator answer alignment (Brief Amendments v2).**
- Q1 (leave to council): Roles should note that the authority question itself (consolidation prompt vs engine index) is material — the prompt IS the operator-facing document, so it must be self-consistent regardless of protocol-level decisions.
- Q2 (materiality gate): CCA's reclassification of several items from DEFECT to ADVISORY validates the HCD assessment that many found issues are display/format drift, not behavior-changing. This confirms HCD's severity ratings where applicable.
- Q5 (strict collect): Confirms that severity assessment here is for post-session triage, not live escalation. Does not change severity calibration.

### Material questions answered

- **Classification scope (original OQ)**: Task-brief D2 explicitly scopes «input documents» to engine files (≈936 lines) + audit target specs (≈830 lines). The task-brief itself is the scoping anchor — line 27 states the measurement set. Not material anymore.
- **Stance mapping from markdown-review (original OQ)**: Service-contract §Finding structure mandates stance, but markdown review templates do not have an explicit stance section. HCD proposes: stance should be derived from review conclusion semantics (findings marked negative/severity≥high → oppose; balanced → support; neutral descriptions → null). This is an implementation gap in review templates, not a consolidation prompt bug.
- **Cross-link validity (original OQ)**: Draft refs (`draft/`) are historical from Spec+Guide migration; `../docs/` paths point to `docs/spec/`. All reviewed and resolved above under path breakages.

## Recommendations

1. Добавить в конец консолидационного промпта чеклист «Проверка: сколько ролей отправило обзоры?» с инструкцией сравнить ожидаемое количество с актуальным списком активных ролей из task brief, перед началом нормализации. Это даст оператору точку контроля до начала тяжёлой обработки.

2. Привести значение статуса к единому wire-format во всех файлах engine: заменить `agreed` на `agree` в тексте `index.md` строка 62, и добавить явную директиву «используйте канонические значения kebab-case» в Required Output Structure каждого ролл-шаблона.

3. Предусмотреть двухуровневый Protocol Promotion Gate: полную версию (с SHA-256 и extraction tool) для tool-assisted сессий и упрощённую (operator marks BLG IDs + free-text justification, no hash) для fully-manual fallback с указанием, что item без hash отмечается как `[manual — hash deferred]`. Расширение: добавить checkpoint mechanism после Step 3 консолидации (после извлечения находок, перед генерацией Consensus Document), чтобы partial результат не терялся при сбое.

4. Ввести в Consolidation Prompt отдельный шаг 0 «Inventory»: оператор сначала перечисляет все отправившие роли (copy-paste из task-brief) и получает подтверждение, что число совпадает. Только после этого начинается Step 1. Эта микрооперация снизит риск пропуска extended ролей.

5. Унифицировать имена файлов CA-3: удалить ссылку на `ca-run.jsonl` из `index.md` строка 156 и оставить только `ca3-clarify.jsonl` как единственный артфакт CA-3, перенеся общий trace в отдельный лог или объяснив отношение между двумя файлами. Дополнительно зафиксировать в engine documentation canonical расположение артефакта для fallback mode (подкаталог session dir или root session dir).

## Open Questions

- MATERIAL Как оператор определит, что задача относится к категории Simple / Moderate / Complex, если classification relies on D1–D4, но D2 (Total line count of input documents) — какие документы считать «input»? Brief, спеки, все engine файлы? `task-brief.md` сам ссылается на `session-complexity-threshold.md` и `draft/index.md`, увеличивая счётчик линий. Без точного определения set'a документов оператор не может достоверно классифицировать задачу и рискует либо пропустить extended role, либо создать избыточный overhead. `<SUBJ-005>`

- MATERIAL В `session-consolidation-prompt.md` Step 3 формулируется четырёхвопросная проверка консенсуса, но нигде не указано, как оператору определить stance каждой находки — `support`, `oppose`, или `null`. `service-contract` требует stance для каждой находки Finding, но consolidation prompt просит map to support/oppose/null без указания, откуда оператор берёт информацию для этого маппинга из markdown-review, где stance не является секцией. Неясно, должна ли роль явно декларировать stance в обзоре. `<SUBJ-002>`

- MATERIAL `session-task-brief-template.md` имеет аннулированные ссылки `draft/` на engine docs, а сама spec `draft/` теперь находится в `.engine/draft-rehearsal-1/`. Должны ли все внутренние cross-links engine файлов использовать относительные пути `../docs/spec/...` или оставаться `draft/` как историческую ссылку? `<SUBJ-001>`

## Status
concerns
