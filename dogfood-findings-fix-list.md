# Замечания серии догфуд-сессий — список для поэтапного исправления

> Источник: три сессии серии «сбор находок» (движок `draft@808d5bb` / tag `draft-rehearsal-1`):
> - Run 1 — `sessions/sess-doc-documenter-consistency-v2/` (контур Документатора)
> - Run 2 — `sessions/sess-doc-council-conduct-audit/` (документы проведения консилиума)
> - Run 3 — `sessions/sess-doc-retrieval-efficiency/` (стоимость поиска по документации)
>
> Режим серии — только сбор; все исправления отложены до конца серии.
> Порядок пунктов — по важности (критические → высокие → средние → низкие → отложенные).
> Статусы: `[ ]` не начато / `[x]` готово.

---

## 🔴 Критические

- [x] **Схема трассировки CA-3 расходится с контрактом.** **ИСПРАВЛЕНО 2026-11-28** (консилиум `sess-fix-ca3-trace-schema`, 4/4 agree, коммит `855f0a2`): однофайловая модель — шаг 6 движка пишет только `ca3-clarify.jsonl`; `protocol-core` 0.13.0 (исключение CA-3 из `ca-run.jsonl` + де-клам Observability); `service-contract` 0.10.0 (де-клам gap-валидации, `configuration_source` отвязан); BLG-sess-doc-5 → resolved; `premise-shift: none`. Движок пишет `ca-run.jsonl` не по задокументированной схеме `Ca3ClarifyRecord` — будущий код-Модератор разберёт её неверно. (F2 run 2 / BLG-sess-doc-5, critical, APPROVE оператора; SUBJ-004, серьёзность была спорной — решение в fix-плане)
- [x] **Класс тихих сбоев маршрутизации не отслеживается.** **ИСПРАВЛЕНО 2026-11-28** (консилиум `sess-fix-silent-routing`, 4/4 agree): advisory-правило `manifest-source-drift` в `check_all.py` — on-the-fly сверка каждой записи манифеста с фронтоматтером/файлом источника (version/status → medium, title/abstraction → low, ghost-path → medium; потолок medium — never-gating, block-хук не задевается); схема манифеста не менялась (Q2=A, DEFER F3 цел); `documentation-rules` §2.2 0.10.0→0.10.1; README/SKILL.md синхронизированы; `premise-shift: none`. Реализован verify-and-signal (advisory, никогда не блокирует — принцип commit-audit-as-error-control). (F1 run 3, critical, APPROVE, BLG-sess-doc-6)
- [x] **Битые перекрёстные ссылки в движке после миграции Spec+Guide** — класс сработал третий раз. Ссылки `../docs/…` ведут в никуда (≥7 мест в index.md: 20, 306, 316, 335, 341…); `draft/…`-ссылки неоднозначны из `.engine/` (нет базового URI) → переписать на `docs/spec/…`, зафиксировать base-URI (решение оператора Q2=A: rewrite + base-URI + pre-flight). (SUBJ-001, critical у Arch/DocGov/CCA/TA) **ИСПРАВЛЕНО 2026-11-28** (консилиум `sess-fix-engine-links`, 4/4 agree, CA-3 5/5): двухканон notation — sibling-форма для intra-engine + `docs/spec/…` от корня репо (base-URI = корень неявно, без нового поля — Maximum simplicity); конвенция закреплена в `documentation-rules` §7.9 (0.10.1→0.11.0, единственный нормативный дом — Q4), pointer-строки в каждом движковом файле; v1 frozen не трогается (Q3, `premise-shift: none`); advisory-покрытие двух точек: `engine-links` группа в `check_all.py` (warning, draft/ + draft-pinned движки, v1 exempt) + двухпроходный link-check в `check_engine_sync.py` (engine-sync + engine-links, exit всегда 0) — блокирующий pre-gate остался BLG-sess-doc-4 (Q2). 13 новых тестов.
- [x] **Шаблон task-brief без секции Provenance**, которая есть во всех реальных брифах. **[уточнено при верификации на пине 2026-11-28: секция существует и на пине аудита `808d5bb`, и на HEAD — буквальная формулировка ложноположительна; реальный дефект — отсутствие поля `arbiter` (11/11 реальных брифов несут, шаблон не декларировал) + расхождение уровня заголовка `###` vs `##` (11/11 практика).]** **ИСПРАВЛЕНО 2026-11-28** (консилиум `sess-fix-brief-provenance`, dev-engine v0.6.1@ab9ae1f, 4/4 agree, облегчённый протокол без CA-3 по решению оператора): canonical Provenance-секция шаблона — H2, `+ arbiter` после `engine` с pointer на `arbiter-gate-rules.md` L9–10 (sole owner текста, без дублирования — SUBJ-003), `backlog_id` с явной формулировкой (пустое значение исключено); severity критичная находка снижена до high (bounded/reversible, universal workaround `n/a (reason)`); v1 НЕ тронут (`premise-shift: none`, 4/4 — speculative change без consumer'а). Deferred BLG-кандидаты → зарегистрированы оператором 2026-11-28: `BLG-sess-fix-4` (`brief-header-sanity` advisory в check_all.py), `BLG-sess-fix-3` (claim-vs-truth верификация fix-list items перед консилиумом); поле `pin` — **включено в шаблон** (operator decision Q1 «включи», follow-up после approve). (critical→high, SUBJ-005, run 2)
- [x] **Когнитивная перегрузка шага 4 консолидации:** матрица N×6 + тройной дедуп + консенсус + лимит 300 строк за одну ручную операцию (находка HCD, critical, другими ролями не оспорена). (SUBJ-002/006, run 2) **ИСПРАВЛЕНО 2026-11-28** (консилиум `sess-fix-consolidation-overload`, dev-engine v0.6.1@ab9ae1f, 4/4 agree, облегчённый протокол без CA-3 по решению оператора): декомпозиция шага 4 на подшаги 4a/4b/4c с `--- CONSOLIDATION CHECKPOINT ---` маркерами + `## Consolidation Progress` секцией в ЕДИНОМ consolidation output (файловые чекпоинты отклонены 3:1 — критерий рабочей памяти); Step 0 Inventory (сверка сдавших ролей, без трогания «three roles» — граница с L21 соблюдена); L28 «6 columns»→«5 columns»; stance-эвристика в Step 1 + Stance-секция в Output Structure (`draft/index.md`, проза догоняет service-contract); cap 300 = main body финального документа, appendix вне cap с in-place ссылкой + критерий must-stay/can-move; устранено противоречие L146 («remove empty sections») vs L158 («never skip») в пользу `— None —`; prose-контракты `draft/index.md` L315–317 + `draft/koda-execution-mode.md` Phase Mapping (Steps 1–3→0–3) синхронизированы; v1 НЕ тронут (`premise-shift: none`). BLG-кандидаты: canonical stance rubric + machine-readable checkpoint-контракт для code-Moderator. (critical→fixed, SUBJ-002/006, run 2)
- [x] **«Exactly three roles» в промпте консолидации** против модели Core+Extended — дефект в fallback-режиме, где проза и есть реализация; спор о серьёзности (DEFECT vs ADVISORY) дошёл до оператора. (SUBJ-006 CONFLICT → решение в fix-плане) **ИСПРАВЛЕНО 2026-11-28** (консилиум `sess-fix-three-roles-constraint`, dev-engine v0.6.1@ab9ae1f, 4/4 agree, облегчённый протокол без CA-3 по решению оператора): вердикт **DEFECT** (4/4; ADVISORY-позиция run 2 CCA/DocGov опровергнута — koda-shim действует только в Koda, не в дефолтном OpenCode fallback). Параметризованы два экземпляра одного корня: `draft/session-consolidation-prompt.md` L11 «exactly three roles (…)» → «the activated roles listed in the task brief (Core roles plus any Extended roles activated for this session)» (generic, без имён ролей — sole-source, консенсус 2:2 разрешён в пользу generic) + `draft/session-task-brief-template.md` L11 «all three subagents» → «all activated subagents» (2-й экземпляр, подтверждён при верификации MATERIAL-вопроса); удалён мёртвый абзац **Role-count parameterization** в `draft/koda-execution-mode.md` L158–163 (prose-contract sync §1.7). Step 0 Inventory согласован (awareness-line уже есть); WARNING-sentinel отклонён 4/4 (redundant, never-gating). Реальные сессии серии = 6 ролей → риск-поверхность реализована. v1 НЕ тронут (`premise-shift: none`, 4/4).

## 🟠 Высокие

- [ ] **Цепочка vendor-patch: описана как рабочая, фактически мертва** (`record_vendor_patch.py` — всегда exit 2; `check_vendor_integrity()` — молча «чисто», что хуже громкого падения) → УДАЛИТЬ всю цепочку (решение Q2=A, action A-1, P0): инструмент, запись в RULE_DISPATCH, `vendor/techdoc-translator/`, каталог патчей; со-удалить упоминание в docstring `check_all.py`. Восстановление — только через git history. (×6 сошлись роли, SUBJ-002)
- [ ] **Списки инструментов дают три несовместимых версии:** 14 на диске vs 6–7 в AGENTS.md §1.7 vs 5 в impl-guide; README вдобавок утверждает «tests/ удалены», хотя там 40+ активных файлов → канон `tools/README.md` + указатели + boundary-буллет + freshness-маркер (решение Q3=A, action A-4). Поверхностная поверхность онбординга — safety-critical. (SUBJ-003)
- [ ] **Approval Card живёт в трёх документах в трёх вариантах** (SKILL.md — 8 полей; impl-guide — без `Archive:`; спец — без шаблона) → канон impl-guide + дописать буллеты с условным `Archive:`, SKILL.md делегирует одной ссылкой-перекрёстом (решение Q1=A, action A-2, P0); рассмотреть never-render негативный тест. (SUBJ-001/SUBJ-007, test-gap)
- [ ] **Страж пропуска CA-3 доверяет классификации оркестратора** — обязательный уточняющий раунд можно молча пропустить (так и случилось в невалидной v1-сессии) → валидация полей брифа перед Phase 1. (BLG-sess-doc-1, high)
- [ ] **Нет автоматической pre-flight проверки ссылок для догфуд-gate** — класс битых ссылок срабатывает уже третий раз, чинится вручную grep'ом → добавить обязательную pre-gate валидацию (post-fix блокирующую на gate, не в аудите). (F1 run 2, high, APPROVE, BLG-sess-doc-4)
- [ ] **Четырёхкратное дословное дублирование доктрины:** ~1200 строковых копий в 4 файлах (AGENTS.md, спец, documentation-rules, скилл); любая правка документации требует чтения всех четырёх → парная консолидация, канонический дом — `documenter-service §Principles`. (F2 run 3, high, APPROVE, BLG-sess-doc-7)
- [ ] **Манифест не годится для отбора документов:** обязательный префикс ~816 строк (AGENTS.md + манифест + глоссарий), 5–6 открытий вслепую на задачу; полей смыслового отбора нет → волна обогащения `summary` + механический `content_hash` + авто-`guide_ref` (аддитивно); router-блок (задача→набор чтения) внутрь AGENTS.md, без нового артефакта. **Статус: DEFER оператора (F3, BLG-sess-doc-8)** — имена/лимиты полей и `manifest_schema_version` решаются при реализации. (SUBJ-001/003)
- [ ] **Критерии сложности D1–D4 выведены из числа строк** — оператор потребовал переделать сам критерий целиком (`session-complexity-threshold.md`); D2 (набор входных документов) неоднозначен → ошибочная классификация сложности ломает гейтинг analyzer/CA-3. (run 2, Q1 оператора; SUBJ-005)
- [ ] **`analyzer_enabled: auto`** — заявленная, но не специфицированная возможность (мёртвый код): специфицировать авто-разрешение или убрать значение. (high, SUBJ-005, run 2)
- [ ] **Устаревшие заявления «Aligned with v0.4.0/v0.3.1»** при фактических v0.6.1/v0.5.1 и claim «fallback 0.3.0» → решить, автоподдерживаемые или удалить. (high, SUBJ-008, run 2)

## 🟡 Средние

- [ ] **Контракт Role Analyzer ничем не контролируется:** существование артефактов и решение оператора не проверяются → enforcement. (BLG-sess-doc-2, medium)
- [ ] **Нет механической проверки «claim-vs-truth»** для списков инструментов и контракт-якорей — инвентари и якоря гниют молча (prose-контракты §1.7 подкреплены только прозой). (BLG-sess-doc-3, medium; instance из run 3: двойной контракт Selector)
- [ ] **Ссылки на разделы распадаются неконтролируемо:** ~50 advisory в check_all (~20 ambiguous, ~30 unresolved); §-якоря между записями глоссария нерезolvable → линейное нарастание переходов → shallow term-index. (SUBJ-006, run 3)
- [ ] **AGENTS.md содержит захардкоженные пути вне манифеста** без drift-детекции; ghost-ссылки на удалённый `fallback/index.md` в 10 файлах (5 живых спецификаций) → аннотировать `[archival-mode-only]` (frozen fallback не трогать); AGENTS.md L53: призрачный путь `documenter-service/` → `documenter/` (A-6). (SUBJ-001/006)
- [ ] **Следы миграций `docs/en`/`docs/ru` presented prescriptively:** archive-guard L17/L22 (мисконструкция пути власти), SKILL.md L61, ru-legacy index (двойная маркировка + битые `../en/`-ссылки), `has_translation:` в архивном frontmatter — только аннотация, без правки архивного контента. (A-5/6/7/8, SUBJ-002/006)
- [ ] **index.md L74: фантомное утверждение «audit warns heuristically»** — реализации нет → заменить на «оператор вручную смотрит историю коммитов»; инвариант переформулировать процедурно (не строить гейтинг!). (A-3)
- [ ] **docmeta.py: контракт-якорь указывает на архив** → перепривязать к живому (documentation-rules §7.2) или пометить историческим. (A-9)
- [ ] **`agreed` vs замороженный enum `agree`;** display vs kebab-case wire-значения в движке vs контрактах. (medium, SUBJ-002)
- [ ] **`subjects.md` в списке артефактов Koda** — двойной источник против брифа. (medium, SUBJ-007)
- [ ] **Вектор инъекции через stdin в Koda-профиле** — принять историю санитизации; пока принят как осознанный риск dogfood-фазы. (medium, SUBJ-007, RS не оспорен)
- [ ] **Phase 5 требует ручного SHA-256** и длинного форматирования provenance-строк → механизировать. (medium, SUBJ-003)
- [ ] **Цикл графа манифеста `operator-ingress ↔ execution-runtime`** (2-cycle, верифицирован) → cycle-advisory в `gen_manifest.py`. (SUBJ-006, run 3)
- [ ] **`abstraction` — словарь только в прозе,** нет enum-валидации в docmeta (advisory); `references` vs `spec_refs` — несогласованность схем. (SUBJ-008/004, run 3)

## 🟢 Низкие

- [ ] **Коллизия BLG-ID:** `session_id[:8]` даёт `sess-doc` для всех сессий серии → пересмотреть схему ID. (low, SUBJ-008)
- [ ] **Ops Engineer числится Base Role вопреки тир-модели** — подтверждено оператором: описка, чинить таблицу (Q3=A). (low)
- [ ] **Неполный список исключений** (`prompts/`, `raw-*.json`, `runs.log`). (low/informational, SUBJ-008)
- [ ] **Мелочи стиля/терминологии:** §7.7 OP-1 акронимы в живых телах; расстановка glossary Write-Gate; дрейф RU-гида (термин «Анализатор задач», язык approve-примера, заметка про `Archive:`-строку) — A-10; provenance `card_contract` не задокументирован.
- [ ] **Consensus-ссылки датированы, но не помечены `[history]`** — долг роста. (DocGov reservation)

## ⚪ Отложенные оператором (не чинить без решения)

- [ ] **Fragmentation монолитных спеков** (protocol-core 291 строка / 6 тем) — только за measurement-gate. (F4 cut by cap; F5 glossary eager-read — DISMISS как дубль класса F3; HCD: количественные данные до рекомендации)
- [ ] **`task_types` в манифесте** — отложено до операционных данных (run 3).

## Процессные замечания самой серии (оркестратор)

- [ ] Субагенты обязаны запускаться с конфигурированной моделью (поправка оператора, run 2).
- [ ] Run 2: промпты Phase 2 пропустили конвенцию `Project-Wide:` — вторичные находки назначены оркестратором; отклонение от протокола зафиксировано.

## Открытые вопросы (кандидаты на отдельные сессии)

- §7.7: обязательность внутри тел документов `Status: archive` — кодифицировать в правилах (OQ1 run 1).
- Грамматика approve-фразы: мультикатегорийность, пограничные mechanical/semantic, override-семантика (OQ2 run 1).
- Граница «Documenter-core vs project/dev tooling» не определена — инвентари не заякориваются без письменного критерия (Project-Wide run 1).
