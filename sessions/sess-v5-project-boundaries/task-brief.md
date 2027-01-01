# Session Task Brief — sess-v5-project-boundaries

PRE-FLIGHT · sess-v5-project-boundaries · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier beyond check_engine_sync — class states the call path in scope
(Оркестраторский ритуал открытия, 2026-12-31: Mode A, research-only, вне окон v5; движок `.engine/v4.0.1` уже материализован; `python3 tools/check_engine_sync.py --engine-dir .engine/v4.0.1 --ref v4.0.1` = `engine-sync: OK | dir=.engine/v4.0.1 pin=v4.0.1@c65c2a11 current=c65c2a11`; `engine-links: OK`; `DIST-SOURCE` commit `c65c2a11cf84e26c6ce8aceb61da752b1077b4d0`; `index.md` present.)

**Коротко для оператора:** Вы подтвердили три проекта поэтапно и принцип: всё, что касается документов — в отдельный репозиторий, взаимодействие с пользователем — в Консилиуме; попросили обсудить границы проектов детальнее. Этот консилиум готовит детальную карту: какой артефакт, норма, инструмент, тест и роль к какому из трёх проектов относится, где точно проходит граница «документы ↔ взаимодействие с пользователем», какая топология репозиториев и как этапы выноса выглядят пошагово. В этой сессии ничего не меняется; выход — рекомендация с развилками для вашего решения.

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** C:\workspace\council
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a11
- **arbiter:** n/a (не gate-окно)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании; в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

Детализировать границы трёх проектов после одобрения оператором трёхпроектной архитектуры (поэтапно: всё в одном → вынос документов → вынос реализации) и его принципа «всё, что касается документов — в отдельный репозиторий; взаимодействие с пользователем — в Консилиуме»: дать карту владения артефактами (нормы, инструменты, навыки, тесты, корпуса, дистрибуция, знания), определить точный шов «документы ↔ взаимодействие с пользователем», топологию репозиториев, межпроектные контракты, пошаговый план этапов VA → VB, критерии приёмки/отката, риски и что паркуется; выход — `consensus-doc.md` с решениями, ожидающими одобрения оператора.

### Постановка оператора (дословно, диспозиция по `sess-v5-architecture-boundaries`, 2026-12-31, in-chat)

> «1 три проекта поэтапно (всё в одном → вынос документов → вынос реализации) 2 Все. что касается документов - в отдельный репозиторий. Взаимодействие с пользователем - в Консилиуме. 3 Давай обсудим границы проектов детальнее 4 подтверждаю 5 подтверждаю 6 подтверждаю»

Действующая рамка (зафиксировано в `sessions/sess-v5-architecture-boundaries/consensus-doc.md`, раздел «Операторская диспозиция»):
- п.1 — три проекта поэтапно (V0 → VA → VB) — принято;
- п.2 — «всё, что касается документов — в отдельный репозиторий; взаимодействие с пользователем — в Консилиуме» — принцип оператора; он расходится с рекомендацией прошлого совета (держать инструменты корпуса в Council и доставлять пином), поэтому детальная карта строится от этого принципа;
- п.3 — детальное обсуждение границ проектов — цель настоящей сессии;
- п.4 — Stage 0 (починка сборки + зелёный dry-run) и отдельный трек отказа от opencode-aside до/независимо от выносов — подтверждено;
- п.5 — единый дистрибутив и инварианты (единственный писатель, единый канон одобрения, digest-привязка, fail-closed пины, атомарный коммит, never-gating, четыре операторских критерия) — подтверждено;
- п.6 — VD (монорепозиторий с пакетами) и V0 как цель отклонены, V0 остаётся промежуточным состоянием — подтверждено.

### Факты и входные данные (проверено чтением репозиториев 2026-12-31; дополняют факты из `sessions/sess-v5-architecture-boundaries/task-brief.md`)

Это входные данные для совета, не выводы. Полная картина текущего состояния — в брифе и консенсус-документе прошлой сессии; ниже — то, что особенно важно для детальной границы.

#### 1. Что физически существует и требует распределения по проектам

- **Протокол и регулирование Council:** `draft/index.md` (v5 fallback mode: роли, фазы, output structure, workspace convention, durable write contract, starter ritual, host deployment separation), `draft/` (шаблоны брифа/сводки/сложности), `docs/spec/protocol-core/index.md`, `docs/spec/project-concept/index.md`, `docs/spec/planned-architecture/*` (слои 0–2, решения, `council-distribution.md`), `docs/spec/scenario/`, `docs/spec/selector/`, `docs/spec/service-contract/`, `docs/spec/execution-runtime/`, `.engine/`, `sessions/`, `backlog/`, `knowledge/` (frequently-used-roles, ops/host-docassist-* — 5 граней профиля хоста docassist), `WIP.md`, `chat-findings.md`, `AGENTS.md` (контекст-роутер, §1.6 разделение, §1.7 инструменты, §1.8 v5-разработка, §1.9 WIP, §1.10 operator_dialog), `rehearsal-plan.md`, `arbiter-gate-rules.md`, `switch-over-procedure.md`, `council.local.yaml` (хост-конфиг), `HOST-CODING-RULES.md` (хост-правила), `.opencode/opencode.jsonc`.
- **Документационный контур (сегодня в Council):**
  - Нормы: `docs/spec/documentation-rules/index.md` v0.19.0 — §2 организация/манифест, §3 язык, §4 глоссарий, §5 workflow/approval (включая Approval Card), §6 неоднозначность, **§6.1 Operator Communication** (карточка решения, закрытая грамматика ответа, «Коротко для оператора», «Технические подробности», link-not-restatement), §7 конвенции файлов (включая §7.9 ссылочная конвенция движка, §7.10 классы гарантий), §8 compliance; `docs/spec/documenter-service/index.md` v2.2.1 (принципы Instant operator approval / Maximum simplicity / Commit audit as primary error control, operating loop, audit contract, tool inventory), `docs/spec/documenter-service/impl-guide.md` v0.8.0 (Approval Card canon, workflow), `docs/spec/document-format-library/index.md` v0.1.0; `docs/spec/glossary/index.md`.
  - Навык: `.agents/skills/documentation/SKILL.md` v3.1.0 (Documentation Worker; заявляет «NOT part of the Council framework»; Docassist write path; Approval Card; стадии write/audit; ссылки на `tools/`).
  - Инструменты (см. `tools/README.md`): `docmeta.py` (frontmatter parser + D7-a), `gen_manifest.py` (единственный писатель манифеста), `bump_version.py` (frontmatter version → changelog → manifest), `classify_bump.py` (классификация корпусных изменений), `header_geometry.py` (общая геометрия заголовка), `tests_helpers.py` (slugify/line count, `DOCASSIST_META_RE`), `check_documenter_audit_contract_inventory.py` + `tools/documenter_audit_contract_inventory.json`, `check_all.py` (audit engine: **смешанные** группы — документационные (line-count, changelog, cross-ref, manifest-parity, naming, schema, link-integrity, guide-stale, manifest-source-drift, element-metadata?) и советные/сессионные (backlog-schema, ca3-skipguard, wal-vs-guard, brief-header, guarantee-marker, review-language-compliance, controlled-file-deletion, audit-invariants, knowledge-parity, host-boundary, backlog-evidence-exists, engine-links, tools-inventory)), `hooks/pre-commit`.
  - Корпус: `docs/` (spec + guide), `docs-manifest.yaml` (генерируемый), `CHANGELOGS/` (per-document), `docs/CHANGELOGS/` (per-corpus changelog docassist, локальный), `docs/.docassist/` (локальный кэш).
  - `tools/README.md` и инвентарь, `decomposition/modules.yaml` (12 модулей инструментов), `decomposition/contracts.md`, `decomposition/task-graph.md` (T1–T12 + карта v3/13 модулей), тесты `tests/test_docmeta.py`, `test_gen_manifest.py`, `test_bump_version.py`, `test_classify_bump.py`, `test_header_geometry.py`, `test_tests_helpers.py`, `test_check_all*`, `test_documenter_audit_contract_inventory.py`, `test_dual_tree.py`, `test_card_contract.py` и др.
- **Контур реализации (сегодня в Council):** `.agents/skills/implementation/SKILL.md` v1.11.0 (73 637 байт; тиры T0–T3, роли `roles/`: option-planner, test-author, code-author, test-runner, analyst, reviewer; helpers: `cycle-state.schema.json`, `verdict.schema.json`, `path-gate.sh`, `host_rules.py`, `final_report.py`, `payload_complete.py`, `whitelist.default`; §Operator Cards, §Escalation, §Governance Gates (8 слоёв), §Configuration, §Model Policy); `.agents/skills/decomposition/SKILL.md` v1.7.0 (23 371 байт; `helpers/boundary_check.py`, `templates/`; Artifacts, Activation, Boundary script, Dist portability); `decomposition/` (данные слоя для самого Council); проза-тесты навыков (`tests/test_*_prose.py`, `test_escalation_schema.py`, `test_escalation_skill_prose.py`, `test_path_gate_writes.py`, `test_host_rules_*.py`, `test_payload_complete.py`, `test_final_report_check.py`, `test_decomposition_*.py` и др.); `council.local.yaml`, `HOST-CODING-RULES.md`.
- **Документационный проект DocAssist:** `C:\workspace\docassist` — отдельный публичный репозиторий (MIT, автор «Council project», Python ≥3.10, stdlib-only, CLI `docassist`: `prepare`/`apply --intent --digest`, digest-привязка, `changed_paths`, сам не коммитит); собственные `docs/`, `docs-manifest.yaml`, `sessions/`, `decomposition/`, `WIP.md`, `tests/` (по WIP 733 теста), навык `docassist/skills/docassist-worker/SKILL.md`, `README.md` §Layer ownership; одновременно **Хост B** установки Council (`.council/`, `council.local.yaml`, `HOST-CODING-RULES.md`). В Council поставляется офлайн-wheel из тега через `dist/build.sh`, пин в `dist/bundle.lock` (`docassist_tag=v0.1.3`, commit, wheel, sha256).
- **Дистрибуция (`dist/`):** `build.sh` (дефолт `COUNCIL_DOCASSIST_REPO=$HOME/projects/documenter` устарел), `bundle.lock` (6 ключей: docassist ×4 + aside ×2), `components/install.d/` (`10-council`, `20-docassist`, `30-aside`, общие `lib/`), `install.sh`, `update.sh`, `README.md`, `RUNBOOK.md`, `test-dry-run.sh` (ступени до [14/14]), `host-rules/` (`universal.md`, `hosts/docassist.md`), `remap_host_paths.py`, `stubs/`; три хоста: `ai_tutor`, `docassist`, `opencode-aside`. В ядро архива сегодня идут `.agents` (все три навыка!) и `tools/`.
- **Активные следствия прошлых решений:** `sessions/sess-v4-dist-channel/consensus-doc.md` D2 (docassist — независимый репозиторий; граница владения — запись в `bundle.lock`); `sessions/sess-v5-docassist-inclusion-aside-drop/consensus-doc.md` (рекомендация B по docassist + отказ от opencode-aside; диспозиции оператора по нему не было — действует диспозиция оператора 2026-12-31 по `sess-v5-architecture-boundaries`); `sessions/sess-v5-architecture-boundaries/consensus-doc.md` (три проекта, этапы, инварианты, «Операторская диспозиция»); `tools/README.md` (прецедент выноса `question_gate`/`operator_dialog_core` в `human-helper` 2026-12-10; удаление `moderator_cli.py` 2026-12-12); `WIP.md` (открытые позиции, парковки).

#### 2. Ключевые развилки детальной границы (роли должны рассмотреть, дробить, уточнять, предлагать)

- **Что значит «взаимодействие с пользователем — в Консилиуме»:** точный состав (карточка решения и закрытая грамматика ответа §6.1? «Коротко для оператора»? Approval Card канон? эскалации/меню/карточки навыка реализации? оператор-диалог/каналы? глоссарий терминов?) и как другие проекты им пользуются (ссылка по пути, пинованная производная копия, или иной механизм). Где граница между «документом» и «взаимодействием с пользователем» в Approval Card и в §6.1.
- **Что значит «всё, что касается документов — в отдельный репозиторий»:** входят ли сюда: Documentation Worker skill, `documentation-rules` (целиком или частями — §2–§5/§7/§8 vs §6.1), `documenter-service` (концепция Documenter / принципы), `document-format-library`, `glossary`, инструменты корпуса (`docmeta`, `gen_manifest`, `bump_version`, `classify_bump`, `header_geometry`, `tests_helpers`, `check_documenter_audit_contract_inventory`), `check_all.py` и его группы правил, `docs/` корпус самого Council (содержимое Council или документный проект?), `docs-manifest.yaml`, `CHANGELOGS/`, тесты к ним, `decomposition/` документных модулей, `knowledge/ops/host-docassist-*`? Где остаётся `AGENTS.md`, `WIP.md`, `council.local.yaml`, `HOST-CODING-RULES.md`, `dist/`, `knowledge/`, `backlog/`, `sessions/`.
- **Репозиторная топология документного проекта:** один репозиторий — это расширение существующего `docassist` (в него переезжают навык, нормы, инструменты), или новый документный репозиторий (а docassist остаётся отдельным продуктом/вендором внутри или снаружи), или зонтичный репозиторий с пакетами? Что с публичностью/лицензией/авторством/историей; что с Хостом B (docassist как хост Council).
- **Проект реализации:** организация репозитория (навыки + роли + хелперы + проза-тесты + `boundary_check.py` + шаблоны), что остаётся на хосте; как проект реализации пользуется нормами Совета (Write Rule, §6.1 карточки) и документационным проектом (changelog, docs); судьба `decomposition/`-данных Council (остаются в Council как данные), судьба `council.local.yaml`/`HOST-CODING-RULES.md`.
- **Аудит и тесты при разделении:** судьба `check_all.py` (единый аудитор — где живёт, как аудитит документационные и советные группы, dual-root на хостах), судьба проза-тестов и контрактных тестов (кто владеет, как синхронизируются при переезде), как избежать двух грамматик/двух норм/дрейфа и не ввести новых гейтов.
- **Межпроектные контракты и поставка:** единый `dist/` (подтверждён), `bundle.lock` и секции, `--relock`, dry-run; что поставляется на хосты, что является библиотекой/пакетом; как выглядит «проект документов» как зависимость Council и других хостов; кто владеет `dist/`; порядок этапов VA → VB и их конкретное содержимое (какие файлы/директории/переменные/тесты переезжают на каждом).
- **Промежуточные состояния:** что Council теряет/приобретает на каждом этапе; работоспособность после VA до VB; что паркуется; какие развилки требуют явного выбора оператора; какие можно решить совету.

#### 3. Ограничения сессии

- Сессия **research-only**: код, `draft/`, `docs/`, `.agents/skills/`, `dist/`, `.opencode/`, `WIP.md`, `AGENTS.md`, плагины и тесты в этой сессии НЕ правятся; любые изменения — отдельные позиции после решения оператора.
- Незакоммиченные изменения прошлой сессии (`sessions/sess-v5-architecture-boundaries/` — untracked; `M tests/...`; `?? tests/support.py`) не трогать.
- Отказ от плагина opencode-aside — принятый факт, не предмет консилиума. Stage 0 и трек (0′) подтверждены; в этой сессии они не пересматриваются, а учитываются как предусловия.
- Норма общения с оператором — `docs/spec/documentation-rules/index.md` §6.1 (простой русский, без внутренних идентификаторов в основном тексте; ссылка, не пересказ).
- Не выдумывать факты; ссылаться на прочитанные файлы; непроверяемое помечать.
- Внешние репозитории в этой среде: `C:\workspace\docassist` (доступен для чтения), `C:\workspace\opencode-aside` (только как факт).

### Mandatory Scope (ненарушаемое)

- Ответ совета — рекомендация; ни одно изменение проекта не исполняется в этой сессии.
- Рассмотреть детальные границы всех трёх проектов и их стыки; не подменять вопрос оператора одним прочтением; принцип «всё документное — в отдельный репозиторий; взаимодействие с пользователем — в Консилиуме» принять как рамку, но сказать, где он требует уточнения и какие есть варианты.
- Для каждого решения — границы MVP, порядок, что паркуется, риски и остаточные риски, критерии приёмки (без новых гейтов; never-gating; Maximum simplicity; Commit audit as primary error control).
- Сохранять инварианты прошлого консенсуса (D6) и четыре операторских критерия (D8), если роль не докажет, что детализация требует их уточнения — тогда назвать явно и обосновать.

### Questionnaire per Role

**Architect:**
- Q1: Дайте целевую карту владения артефактами трёх проектов (Council / документный / реализации): для каждого класса (протокол и регламент, роли и знания, сессии/бэклог, корпус `docs/` Совета, нормы документации, Documenter-спека, инструменты документации, `check_all`, навык документации, docassist, навык реализации и decomposition, тесты, `dist/`, хост-файлы, `AGENTS.md`/`WIP.md`) — куда относится и почему. Где точно проходит шов «документы ↔ взаимодействие с пользователем»?
- Q2: Какая репозиторная топология и контракты у трёх проектов (расширение docassist vs новый зонтичный документный репозиторий; новый репозиторий реализации; пакеты/пины/ссылки), где границы владения нормами и как избежать двойного владения и циклов (docassist — Хост B)?
- Q3: Как выглядят этапы VA и VB в терминах «что переезжает/создаётся/остаётся» и каково конечное состояние «Council = ядро протокола + взаимодействие с пользователем»?

**Reliability & Security Specialist:**
- Q1: Где при детальной карте проходят границы полномочий, единственного писателя и доверия (всё документное — в отдельный репозиторий; взаимодействие с пользователем — в Council)? Какие артефакты и инварианты нельзя разрывать (одобрение, digest, атомарность, аудит, тесты)?
- Q2: Как разделить `check_all.py`, нормы и тесты, чтобы не получить два аудита/два владельца и не потерять проверки (включая dual-root на хостах, проза-тесты и контракты)? Как избежать дрейфа между репозиториями без новых гейтов?
- Q3: Какие риски и остаточные риски у детализированной границы (включая рекурсию Хоста B, публичность/лицензию, self-attested целостность, доступы) и какие условия приёмки/отката?

**Human-Centric Designer:**
- Q1: Что означает для оператора принцип «всё документное — в отдельный репозиторий; взаимодействие с пользователем — в Консилиуме»: какие касания оператора остаются в Council, какие уходят в документный проект и не появятся ли два-три разных «интерфейса» одобрения?
- Q2: Как детальная карта границ влияет на ежедневный опыт (карточки одобрения документов, карточки решений, эскалации цикла реализации, «где что лежит»); что обязано остаться единым каноном и что может быть локальным?
- Q3: Какие признаки успеха и регресса у детализированной границы; какие вопросы о границах стоит задать оператору?

**Operations Engineer:**
- Q1: Что практически означает «всё документное — в отдельный репозиторий» для эксплуатации: число репозиториев, релизных ритуалов, версий, тестов, публикаций; что переезжает в VA, что в VB; где окажется каждый скрипт/тест; что с тремя хостами и `dist/`?
- Q2: Как выглядит пошаговый план миграции VA → VB (конкретные changeset'ы/коммиты, критерии приёмки/отката, цена/выгода, узкие места сборки/пинов/тестов/документации)?
- Q3: Что паркуется; какие решения по границам требуют явного выбора оператора; как сохранить единый `dist/` и не размножить ритуалы?

### Output Limits
- Maximum findings per role: **6**
- Maximum recommendations per role: **4**
- Maximum open questions per role: **3**
- Total output: **~180 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Complex task: **up to 2 rounds** (планируется 1 основной раунд).

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `false` (because: базовый набор — три заблокированные Core-роли + Operations Engineer — покрывает все существенные углы детальной границы: архитектура, надёжность/безопасность, человек-оператор, эксплуатация; расширенные роли не добавляют нового угла).
- **enable_clarification_pass:** `false` — предстартовое уточнение не проводится: рамка задана диспозицией оператора; вопросы к оператору выносятся в §Post-Council Clarifications.

### Task Complexity Assessment

**Classification:** Complex — per §Complexity Dimensions (`session-complexity-threshold.md`, C1–C3)

Rationale: детализация границ трёх проектов пересекает протокол, документацию, инструменты, тесты и дистрибуцию (C1), меняет канонические границы владения (C2), требует согласования 3+ перспектив и вариантов топологии (C3). Сессия research-only: рекомендация, не исполнение.

### Extended Role List

— None — (базовый набор: Architect, Reliability & Security Specialist, Human-Centric Designer + Operations Engineer).

---

### Subject List

- `SUBJ-001`: Граница Council — что остаётся: протокол/регламент, роли/знания, сессии/бэклог, взаимодействие с пользователем, единый дистрибутив, операционные файлы.
- `SUBJ-002`: Граница документного проекта — «всё, что касается документов»: состав (корпус, нормы, навык, инструменты, Documenter-спека, тесты) и репозиторная форма.
- `SUBJ-003`: Граница проекта реализации — состав (Implementation + Decomposition + роли/хелперы/шаблоны/тесты) и его зависимости от Совета и документного проекта.
- `SUBJ-004`: «Взаимодействие с пользователем в Консилиуме» — определение, состав (§6.1, карточки, грамматика ответа, «Коротко для оператора», Approval Card, эскалации/меню, каналы), владелец, способ использования другими проектами.
- `SUBJ-005`: Топология репозиториев и межпроектные контракты: docassist repo / новый / зонтичный документный; репозиторий реализации; ссылки/пины/пакеты, единый `dist/`, `bundle.lock`, Хост B.
- `SUBJ-006`: Аудит, тесты, нормы и дрейф: судьба `check_all.py`, документационных инструментов, проза-тестов и контрактных тестов, документации-как-данных; инварианты и способы избежать дрейфа без новых гейтов.
- `SUBJ-007`: Пошаговый план VA → VB: что переезжает/создаётся/остаётся на каждом этапе; приёмка/откат; риски и остаточные риски; что паркуется; Stage 0 и трек (0′) как предусловия.
- `SUBJ-008`: Операторский опыт детализированной границы: единство интерфейса одобрения, карточки, «где что лежит», признаки успеха/регресса, вопросы оператору.

### Additional Context / Constraints

- Все утверждения ролей должны ссылаться на реально прочитанные файлы (путь/раздел); непроверяемое помечать как «по документам Council» или «не проверено».
- Формат ответа роли — строго по `draft/index.md` §Output Structure: `# <Role Name> Review`, `## Summary Position`, `## Key Findings` (с `[severity: critical|high|medium|low]` и subject-id), `## Recommendations`, `## Open Questions`, `## Stance` (support/oppose/null), `## Status` (`**Phase:** 2`, `**Review:** rev-<role>-p2`, `**Status:** agree|concerns|blocked-in-scope|blocked-escalation`), `## Session Terms` (≤8 строк; `— None —` если нет). Critical findings обязаны содержать конкретный сценарий отказа/атаки и затронутые subject-id.
- Язык — русский, простой; при первом упоминании термин/аббревиатура расшифровывается inline.
- Роли не пересматривают подтверждённые пункты диспозиции (1, 4, 5, 6); они детализируют границы в рамках принципа п.2 и предлагают варианты там, где принцип требует уточнения.
- Ответы ролей — данные для оркестратора.
- Внешние репозитории: `C:\workspace\docassist` (доступен для чтения), `C:\workspace\opencode-aside` (только как факт).

---

## Brief Amendment v2 (2026-12-31, operator disposition after Round 1; brief_version = 2)

Оператор ответил на вопросы Post-Council / решения 1–7 (дословно):

> «1 Что считать «всеми документами»: A. 2 Инструменты корпуса (сейчас в Council) -- уточни, какие инструменты, может нужно перенести только часть? 3 Форма документного репозитория  B (рекомендуется) — новый документный репозиторий, DocAssist переписывается в нем с помощью нового цикла реализации. 4 Граница взаимодействия с пользователем, подтверждаю, унификацию включить в план. 5 подтверждаю 6 подтверждаю 7 подтверждаю как цель, план перехода уточни»

Зафиксированные решения и новые вопросы целевого раунда 2:
- Q1 = A: «всё, что касается документов» = документы документного проекта (навык, нормы его контура, корпус, инструменты-писатели, тесты); корпус docs/ Совета, check_all.py, documenter-service, канон §6.1/Approval Card, движковые инструменты, dist остаются в Council.
- Q3 = B: новый документный репозиторий; DocAssist переписывается в нём с помощью нового цикла реализации (Implementation/Decomposition).
- Q4: граница «взаимодействие с пользователем — в Council» подтверждена; унификацию двух существующих грамматик одобрения (документная approve/approve: <объект> и закрытая §6.1) включить в план.
- Q5, Q6 подтверждены (состав VA/VB, единый dist, порядок Stage 0 → трек (0′) → VA → VB, критерии приёмки, §9-дайджест, базовые прогоны).
- Q7: цель подтверждена (один явный владелец хост-копий навыков; два источника запрещены); план перехода требует уточнения.
- Q2: требуется уточнить, какие именно инструменты корпуса относятся к документному проекту и нужно ли переносить только часть; дать таблицу по каждому инструменту (кто владелец, куда идёт, зависимости, тесты, пин/поставка).

Целевой раунд 2 (Round 2 Addendum) должен дать: (1) таблицу владения каждым инструментом из tools/ (Python-модули, shell/hook, данные/инвентарь) с рекомендацией «перенести / оставить / пином»; (2) уточнённый пошаговый план перехода с учётом нового документного репозитория и переписывания DocAssist новым циклом реализации, унификации грамматик одобрения, судьбы старого репозитория docassist/Хоста B и трёх хостов; риски, приёмка, откат.
