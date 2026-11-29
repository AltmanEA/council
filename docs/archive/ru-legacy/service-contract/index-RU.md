# Кросс-сервисный контракт на Артефакты и события

id: service-contract
Version: 0.5.0
Status: draft
Abstraction: format
has_translation: docs/ru/service-contract/index-RU.md
references: [service-contract-error-management]
allow_non_index_paths: true
changelog-path: CHANGELOGS/service-contract.changes.md

---

## Область применения

Схемы на уровне полей для артефактов, пересекающих границу сервиса, канонического конверта событий, замороженных перечислений и реестра кодов ошибок. Указываются только те поля, которые читает правило протокола или рендерит Точка входа оператора; для всего остального авторитетным источником остается текстовое описание.

Нецели: полная схема JSON Schema для каждого артефакта, цепочка миграции схем и специфичные для провайдеров полезная нагрузка (`SUBJ-006`, отложено).

## Общие соглашения

- Объекты JSON в кодировке UTF-8, ключи в `snake_case`, без повторяющихся ключей.
- `schema_version`: целое число, в настоящее время `1`; обязательно для `SessionManifest` и `EventEnvelope`, наследуется встроенными артефактами.
- Метки времени: ISO 8601 UTC с `Z` (`2026-11-08T15:00:00Z`). Хэши: `sha256:<64 lowercase hex>`.
- Неизвестные поля: производители НЕ ДОЛЖНЫ их генерировать; потребители ОБЯЗАНЫ отклонять их (`VAL.001`).
- `null` означает «явное отсутствие значения». Отсутствие обязательного поля является недействительным, а не null. Обязательно для `stance`.
- Идентификаторы: `session_id` `^sess-[a-z0-9][a-z0-9-]{2,63}$`; `subject_id` `^SUBJ-[0-9]{3}$`; `escalation_id` `^esc-[a-z0-9][a-z0-9-]{2,63}$`; `event_id` `^evt-[a-z0-9][a-z0-9-]{2,63}$`; `review_id` `^rev-[a-z0-9][a-z0-9-]{2,63}$`; `audit_id` UUIDv4; `operator_id` `^op-[a-z0-9][a-z0-9-]{2,63}$`.
- Происхождение Эскалации: человеческие эскалации указывают идентификатор каталога Роли в `raised_by_role`; автоматические эскалации устанавливают `raised_by_system` в идентификатор `sys-*` (`^sys-[a-z0-9][a-z0-9-]{2,63}$`, например, `sys-ca2-invariant-check`). Присутствует ровно один из двух.

## Замороженные перечисления

Значения wire-формата записываются в нижнем регистре с использованием kebab-case; строки отображения локализуются через Точка входа оператора и никогда не сохраняются.

| Перечисление | Значения |
|------|--------|
| `severity` | `low`, `medium`, `high`, `critical` |
| `stance` | `support`, `oppose`, `null` |
| `role_status` | `agree`, `concerns`, `blocked-in-scope`, `blocked-escalation` |
| `escalation_reason` | `information-gap`, `irresolvable-conflict`, `risk-threshold-breach`, `invalid-scenario-preview` |
| `phase_id` | `0` pre-task-analysis (infrastructure-only), `1` submission, `2` individual review, `3` discussion, `4` consensus check, `5` resolution |
| `session_mode` | `fallback`, `moderator` |

Метки глоссария сопоставляются с wire-значениями: `information gap` → `information-gap`, `irresolvable conflict` → `irresolvable-conflict`, `risk threshold breach` → `risk-threshold-breach`, `invalid scenario preview` → `invalid-scenario-preview`.

## Схемы Артефактов

### Вывод

| Поле | Тип | Обязательно | Правило |
|-------|------|----------|------|
| `subject_id` | string | да | Должен существовать в списке объектов обсуждения сессии |
| `severity` | enum | да | |
| `stance` | enum \| null | да | `null`, если не addressed к предложенному решению |
| `summary` | string | да | 1–500 символов; без секретов или полного текста документа |
| `justification` | string \| null | условно | Обязательно для `critical`; указывает на режим отказа или атаку и ссылается на `subject_id` |
| `recommendation` | string \| null | нет | Действие, ориентированное на оператора |
| `evidence_ref` | string \| null | нет | Путь к артефакту или хэш; засекречено |

### Неверный формат

Генерируется функцией `extract_role_status()` уровня 0, когда текст рецензии не может быть разобран (перечисление статуса не распознано, отсутствуют обязательные поля). Потребители НЕ ДОЛЖНЫ выводить значение по умолчанию для статуса; сессия переходит в состояние `blocked-escalation` с `escalation_reason = information-gap`.

| Поле | Тип | Обязательно | Правило |
|-------|------|----------|------|
| `error_code` | string | да | Всегда `invalid-format` |
| `raw_text_hash` | string | да | `sha256` исходного текста отзыва, отправленного ролью |
| `parse_attempted` | boolean | да | `true` — указывает, что попытка была предпринята и завершилась неудачей |
| `role_id` | string \| null | нет | Если известно из контекста конверта; отсутствует, если сам отзыв некорректен |
| `session_id` | string \| null | нет | Если известно из контекста конверта; отсутствует, если сам отзыв некорректен |

### Обзор ролей

| Поле | Тип | Обязательно | Правило |
|-------|------|----------|------|
| `escalation_reason` | enum \| null | нет | Обязательно при status = `blocked-escalation`; один из: information-gap, irresolvable-conflict, risk-threshold-breach, invalid-scenario-preview. В остальных случаях null. Извлекается структурно из текста обзора через Layer 0 `extract_role_status()`. |
| `review_id` | string | да | Формат идентификатора |
| `session_id` | string | да | |
| `role_id` | string | да | Должен существовать в каталоге ролей |
| `phase_id` | integer | да | `2` или `3` |
| `round` | integer | да | `0` для индивидуального обзора |
| `summary_position` | string | да | 1–2000 символов |
| `findings` | Finding[] | да | Может быть пустым |
| `status` | enum | да | `role_status` |

В отзыве также содержатся поля `recommended_actions` и `open_questions` (массивы строк, которые могут быть пустыми).

### Статус роли

Создано функцией `extract_role_status()` из Layer 0; статус, заявленный в обзоре, не считается достоверным, пока не появится здесь.

| Поле | Тип | Обязательно | Правило |
|-------|------|----------|------|
| `role_id` | string | да | Должно существовать в каталоге ролей |
| `status` | enum | да | `role_status` (`agree`, `concerns`, `blocked-in-scope`, `blocked-escalation`) |
| `phase_id` | integer | да | Фаза, формирующая данный статус |
| `source_review_id` | string | да | Идентификатор проверки, из которой происходит данный статус |
| `escalation_reason` | enum \| null | условно | Обязательно при status = `blocked-escalation`; один из `information-gap`, `irresolvable-conflict`, `risk-threshold-breach`, `invalid-scenario-preview`. Null в остальных случаях. Извлекается структурно из проверки, никогда не выводится из свободного текста. |
| `extraction` | enum | да | `parsed` или `invalid-format` |

### Вердикт консенсуса

| Поле | Тип | Обязательно | Правило |
|-------|------|----------|------|
| `session_id` | string | да | |
| `phase_id` | integer | да | `4` |
| `outcome` | enum | да | `consensus`, `conditional`, `no-consensus`, `blocked-escalation` |
| `role_statuses` | RoleStatus[] | да | По одному на каждую активную роль; без пропусков |
| `blocking_subjects` | string[] | да | Субъекты со статусом блокировки |
| `disagreement_subjects` | string[] | да | Субъекты, имеющие как `support`, так и `oppose` в финальном раунде |
| `escalation_reason` | enum \| null | условно | Обязательно при `outcome = blocked-escalation` |
| `computed_at` | timestamp | да | |

### ValidationResult

`{check: subject-reference|justification-format|status-extraction, subject_id: string|null, valid: boolean, code: VAL.*|PROT.*, message: string (redacted), severity: severity|null}` — `subject_id` и `severity` необязательны; остальные обязательны.

### EscalationRecord

| Поле | Тип | Обязательно | Правило |
|-------|------|----------|------|
| `escalation_id` | string | да | Формат идентификатора |
| `session_id` | string | да | |
| `raised_by_role` | string \| null | условно | Обязательно, если `raised_by_system` отсутствует/null; идентификатор роли из каталога. Null, если `raised_by_system` задано. |
| `raised_by_system` | string \| null | нет | Идентификатор `sys-*` автоматического происхождения, когда эскалация была инициирована детерминированной проверкой, а не ролью человека. |
| `reason` | enum | да | `escalation_reason` |
| `severity` | enum | да | |
| `blocker` | string | да | 1–2000 символов |
| `positions` | object[] | да | `{role_id, stance, summary}` для каждой стороны |
| `operator_request` | string | да | Одно конкретное решение или недостающий ввод |
| `fallback_strategy` | string | да | Что происходит, если оператор не отвечает |
| `timeout_at` | timestamp \| null | да | `null`, если срок не установлен |
| `resolution` | object | да | `{state: pending\|accepted\|rejected\|superseded\|expired, note, operator_id, resolved_at}` |
| `resume_phase` | integer | да | Точная фаза для возобновления |

### SessionManifest

| Поле | Тип | Обязательно | Правило |
|-------|------|----------|------|
| `schema_version` | целое число | да | `1` |
| `session_id` | строка | да | Формат идентификатора |
| `mode` | enum | да | `session_mode` |
| `scenario_id` | строка | да | |
| `task_ref` | строка | да | Относительный путь к краткому описанию Задачи |
| `current_phase` | целое число | да | `0`–`5` (`0` = Пред-Фаза 0, только инфраструктура; никогда не показывается оператору) |
| `excluded_core_roles` | string[] | да | Всегда присутствует; пустой массив, когда все Рольи Ядра активны. Явно исключённые идентификаторы Роль Ядра. Каждая запись должна ссылаться на определённый идентификатор Роль уровня Ядра (`VAL.006`). Используется только при наличии `operator_approval`. |
| `operator_approval` | boolean | нет | `true`, когда исключения Роль Ядра являются преднамеренными и одобрены оператором. Должно быть `false` или отсутствовать, когда `excluded_core_roles` пуст. Если `true`, `excluded_core_roles` НЕ ДОЛЖНО быть пустым. |
| `no_consensus_budget` | целое число | да | Максимальное количество раундов обсуждения до исчерпания бюджета, после чего происходит переход 4→`awaiting-operator`. См. таблицу Outcome-to-Transition в протоколе-core для семантики. Бюджет уменьшается каждый раунд Фаза 3; нулевое значение исчерпывает его и принудительно вызывает `blocked-escalation` при следующей оценке Фаза 4. |
| `phase_state` | enum | да | `active`, `awaiting-operator`, `resolved`, `failed` |
| `active_roles` | string[] | да | Роль Ядра, если они не перечислены в `excluded_core_roles` с `operator_approval: true`; см. §InvalidFormat Policy для полного правила. |
| `pending_operator_action` | строка \| null | да | `null`, если нет |
| `configuration_source` | enum | да | `auto_generated` (сформировано агентами службы на основе краткого описания Задачи), `operator_edited` (оператор установил или изменил конфигурацию), `mixed` (оба). Сопоставляется с трассировками `ca-run.jsonl`: трассировки записывают то, что произошло во время выполнения агентов; это поле записывает, кто авторизовал окончательную форму конфигурации. |
| `role_agent_config` | объект | да | Параметры, фактически используемые для каждой Роль |
| `artifacts` | объект | да | Пути к файлам Фаза и конечным артефактам |
| `created_at` / `updated_at` | timestamp | да | |
| `manifest_hash` | строка | да | Хэш канонического JSON без этого поля |
| `previous_manifest_hash` | строка \| null | да | Цепочка хэшей; `null` при первой записи |
| `pre_check_override` | строка \| null | нет | Причина, записанная при вызове `council.override_precheck` (глагол оператора). Пусто или отсутствует, когда переопределение не применялось. Логируется как событие `precheck.overridden` в журнале событий. |

## Политика InvalidFormat

`extract_role_status()` возвращает `RoleStatus.extraction = invalid-format`, если статус не может быть распознан однозначно. Runtime НЕ ДОЛЖЕН использовать Значение по умолчанию для `agree` или `concerns`. Сессия переходит в состояние `blocked-escalation` с `escalation_reason = information-gap`; исходный текст проверки сохраняется, и Роль не считается как дающая Согласие. Оператор может продолжить после предоставления интерпретации или повторного запуска Роль.

Отсутствующая Роль Core является блокирующей ошибкой протокола, а не упрощением: `blocked-escalation` с `escalation_reason = risk-threshold-breach`.

## Конверт события

Один конверт для всех сервисов. `documenter.issue` и `documenter.approval` у Документатора — это типы событий внутри этого конверта, а не отдельный контракт.

| Поле | Тип | Обязательно | Правило |
|-------|------|----------|------|
| `schema_version` | integer | да | `1` |
| `event_id` | string | да | Уникальный; ключ идемпотентности |
| `event_type` | enum | да | `session.phase-changed`, `role.review-completed`, `consensus.computed`, `escalation.opened`, `escalation.resolved`, `documenter.issue`, `documenter.approval`, `documenter.override_gate`, `notice.simplification-applied`, `notice.fallback-deferred`, `precheck.running`, `precheck.passed`, `precheck.failed`, `precheck.overridden`, `precheck.unavailable` |
| `emitted_at` | timestamp | да | |
| `session_id` | string \| null | да | Обязательно для событий, специфичных для сессии; может быть пустым (`null`) только для всеобъемлющих проверок Документатора, сканирующих все сессии. |
| `phase_id` | integer \| null | да | |
| `actor` | object | да | `{kind: operator\|agent\|service, id}` |
| `severity` | enum \| null | да | |
| `payload` | object | да | Зависит от типа; засекречено |
| `causation_id` / `correlation_id` | string \| null | да | Исходное событие и раунд протокола |
| `caller_class` | string \| null | нет | При наличии дублирует разрешение класса вызывающего объекта из слоя аутентификации (`operator`, `agent` или `service`). Устанавливается входным шлюзом уровня 2 до того, как события поступят на уровень 1; опускается, когда аутентификация неприменима к данному источнику событий (например, внутренние переходы уровня 1). |

Актер содержит два отдельных поля: `actor.kind` — это класс вызывающего объекта (`operator`, `agent` или `service`); `actor.id` — это идентификатор субъекта (например, `op-...` для операторов, UUID для агентов). Конверт также неявно фиксирует результат валидации на уровне аутентификации через `severity` при возникновении события, связанного с аутентификацией (см. коды ошибок AUTH.* ниже).

Примечание к заглушке (D7): `documenter.override_gate` сохранена только как спящая заглушка — сервис Documenter был удалён при реконструкции v1.5, и ни один живой продюсер не генерирует это событие; операционный путь — `council.override_precheck` с `precheck.overridden`. Запись сохраняется исключительно для совместимости воспроизведения журналов событий архивных сессий. `precheck.unavailable` также не имеет живого продюсера в текущей двухпроверочной модели предварительной проверки (см. `error-management.md` §Спецификация шлюза предварительной проверки); сохранена как зарезервированная заглушка под будущую проверку готовности (readiness probe).

Правило редактирования: манифесты и события НЕ ДОЛЖНЫ содержать секреты, полные промпты или текст документа. Хэши, идентификаторы, количества и краткие резюме разрешены.

## Управление ошибками

Коды ошибок, приоритеты конфигурации, версионирование схем, проверка критических выводов и эталонные тестовые данные находятся в `error-management.md`.

## Перекрестные ссылки

- `error-management.md` — коды ошибок, конфигурация, процесс валидации, золотые тестовые данные
- `planned-architecture/layer-0.md` — функции, потребляющие эти схемы
- `planned-architecture/layer-1.md` — производители артефактов Роль
- `execution-runtime/index.md` — семантика Фаза и персистентность
- `operator-ingress/index.md` — рендеринг и доставка Эскалация
- `archive/documenter-service/configuration-guide.md` — полезная нагрузка событий Документатор (SUPERSEDED, архив)
