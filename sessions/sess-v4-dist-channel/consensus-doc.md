# Consensus Document — sess-v4-dist-channel

## Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v3-latest@3b7ea06
- **arbiter:** n/a (analysis-сессия, не gate-окно)
- **session-id:** sess-v4-dist-channel
- **roster:** Core: Architect · Reliability & Security Specialist · Human-Centric Designer; Extended: Operations Engineer · Documentation Strategist · Risk/QA (analyzer Complex, оператор делегировал состав оркестратору)
- **rounds:** Phase 2 (6 обзоров) + Phase 3 Раунд 1 (6 ответов) — достаточно, блокиResolved

## Session Goal
Канал дистрибуции (способ установки) для связки из трёх компонентов — Консилиум (`dist/`-канал этого репа), DocAssistent (wheel-пакет из `~/projects/documenter`), opencode-aside (TS-плагин из `~/projects/opencode-aside`) — such that в целевом OpenCode-проекте набор ставится и самоконфигурируется без ручной выкладки конфигурации. Решения: вариант канала (Trade-off Analysis), отдельно — submodule-вопрос по каждому компоненту. Реализация вне объёма сессии.

## Consensus Verdict
**Resolved** (6/6 agree; 3/6 пришли через concerns→agree после Раунда 1). Ключевые расхождения (форма инсталлера; судьба aside-пакета) разрешены компромиссом в Раунде 1 без второго раунда. Оговорки ролей записаны в D-решения; два остатка вынесены в Open Questions (не блокируют формулу).

---

## Решения

### D1. Форма канала: единый vendored-архив поверх действующего dist/-канала (SUBJ-001)
Принятая формула (схождение Ops/HCD/RelSec/RiskQA; Architect — после Раунда 1, отказавшись от сетевого bootstrap):

**ОДИН self-contained tar.gz (расширение действующего `dist/build.sh`), ОДИН вход `install.sh`, внутри — три компонентные секции с общим интерфейсом `install_section | verify_section | rollback_section <name>` (механика — фрагменты `components/install.d/NN-*.sh`, Ops), каждая со своим completion-маркером, своим миром отката и опцией `--components=council,docassist,aside`.**

На сборке (`build.sh`) вендорятся ( вкладываются ) артефакты: wheel docassist (пересобирается из тегового чекаута) и дерево исходников aside (без `node_modules` — dependency'и плагина только dev-ные, OpenCode грузит TS сам; exclusions фиксируются в билд-скрипте явно). `bundle.lock` (механика — D5) запечатывает тройку. Офлайн-свойство и доктрина SHA256SUMS сохраняются.

Trade-off Analysis рассмотренных вариантов:

| Вариант | Плюсы | Минусы | Вердикт |
|---|---|---|---|
| **А. Расширение dist/-архива (vendoring)** — выбранный | один релизный ритуал для соло-оператора; офлайн-установка; проверяемость до исполнения (`tar tf` + суммы); network node отсутствует по построению (снят RCE/floating-ref вектор RelSec); минимальный exit cost (демонтируется дешевле всех — Risk/QA); наследует проверенный пайплайн init/overlay/update/backup | архив растёт; риск «протухшего вендора» (купирован — D6); требует тег-ритуала docassist как предусловия (D4) | **принят** |
| **Б. Тонкий сетевой bootstrap + bundle.lock + три внешних источника** | тонкий слой; компоненты обновляются независимо | приватные репо = стена доступа для adopter (HCD high); supply-chain/floating-ref/RCE (RelSec critical); ломает «No package registry» и офлайн; два уровня команд (HCD) | отвергнут (после Раунда 1; прежняя Rec.1 Architect снята им самим) |
| **В. Template repository** | нулевой installer для greenfield | не покрывает overlay на существующий проект (основной сценарий); живые хосты расходятся с шаблоном (Risk/QA) | отвергнут |
| **Г. Публичные реестры (PyPI для docassist, npm для aside)** | привычный канал, автообновления | публикация необратима (max exit cost, Risk/QA); конфликт с записанной доктриной; Консилиуму всё равно нужен свой installer; преждевременно для соло-оператора | отвергнут (future-опция не запрещена) |
| **Д. git subtree / vendors-папка в репозитории** | пин «бесплатно» | постоянный clone/CI overhead, не помогает доставке (Ops); дублирование истории | отвергнут (как форма канала; механика vendoring'а на сборке — вариант А — его вытесняет) |

Составная (гибридная) форма, прошедшая раунд: от Architect сохранены внутренняя декомпозиция (секции с единообразным интерфейсом — «разнородная логка в одном пути запрещена») и lock-файл; от Ops/HCD — единый вход и единый артефакт.

### D2. Submodule-вопрос (SUBJ-002/003) — единого ответа «на всё» нет, по компонентам:
- **DocAssistent: НЕ submodule — независимый репозиторий** (6/6). Wheel — готовый артефакт с нулевыми runtime-зависимостями; submodule тащил бы в council-dev никогда не правимые здесь исходники и привязал бы каждый релиз Консилиума к bump-у submodule-pin — выгода нулевая, цена реальна. В архив попадает как артефакт сборки (wheel), с upstream-pin в lock — не как git-ссылка. Канон-граница владения сохраняется записью в lock, а не расположением файла (Architect R3).
- **opencode-aside: НЕ submodule — независимый репозиторий** (6/6; Architect допускал submodule как вариант B, сам снял после факта оркестратора о dev-only dependencies). В архив — копия дерева исходников по тегу (v0.4.x + hash дерева в lock); на хосте — `.council/vendor/opencode-aside/plugin/aside`, регистрация в `opencode.jsonc` хоста managed-блоком с ОТНОСИТЕЛЬНЫМ путём `"package": "./.council/vendor/opencode-aside/plugin/aside"` (чинит нынешнюю непереносимую абсолютную строку council-dev). Единственная линия загрузки соблюдается (в `.opencode/plugins/` ничего не копируется — README aside, data). Смешение владения внутри `.council/` митигируется managed-маркером «read-only, изменения через upstream» + advisory-сверкой хэша vendor-дерева при update (RelSec).
- Общий вывод для протокола: submodule-механика отвергнута как канал доставки; воспроизводимость достигается пинами в lock + вендорингом на сборке.

### D3. Самоконфигурация хоста (SUBJ-004) — контракт installer'а (must-have, консолидированный список ролей):
1. **Fail-closed проверка сумм на INSTALL и UPDATE одинаково** (сайдкар ≠ подлинность: закрывается сверкой `sha256 артефакта ↔ bundle.lock`; не совпало ⇒ ERROR, не WARNING).
2. **Идемпотентный повторный запуск = primary recovery** каждой секции (completion-маркеры; приёмка A4).
3. **Uninstall-контракт по трём мирам** (`.council/` → backup; python-мир — предпочесть изолированное окружение (pipx-стиль/`.council`-venv) затиранию `.venv` хоста — Architect; конфиг — снятие managed-блока из `opencode.jsonc`) — приёмка A7; нигде в текущем канале uninstall не тестирован (Risk/QA critical).
4. **Правило двух машин:** ноль абсолютных путей в хост-конфиге — приёмка A8.
5. **Занятые чужие ключи конфига — warn-not-overwrite** (прецедент `skills`-ключа; тот же режим для `plugins`).
6. **Post-install «bundle map»-отчёт** (HCD): версии/пины/места/владелец/команда обновления по каждому компоненту.

### D4. Тег-ритуал DocAssistent — внешний блокатор РЕАЛИЗАЦИИ (SUBJ-002, critical, Architect+RelSec)
У `~/projects/documenter` нет ни git-тегов, ни remote: wheel-пины невоспроизводимы, проверяемого источника у компоненты нет ( RelSec: «единственная компонента вообще без проверяемого источника»). До первой поставки канала: git-тег на коммите, порождающем wheel, wheel-hash в lock; `build.sh` консилиума fail-fast отказывает собрать архив без тега+хэша в lock (защита от протухшего вендора: dirty lock ⇒ FATAL, пересборка с молчаливо старым wheel невозможна — Risk/QA). Организационно — ритуал владельца репозитория documenter (вне council-dev; директива «внешние репо не трогать» сохраняется — исполнение отдельной сессией/задачей в контуре documenter).

### D5. Версионирование связки (SUBJ-005)
Версий-матриц НЕ вводить (Architect Rec.4, принят всеми). `bundle.lock` — генерируется при сборке dist/-сборкой council-dev (владелец — dist/, ответ на Architect OQ-3), содержит: тег релиза Консилиума, upstream-пины (docassist тег+sha256 wheel, aside тег+hash дерева), sha256 самих вендоренных файлов. Обновляется только явно; `update.sh`-паттерн связки: тот же вход `update.sh <archive>`, перечитывает lock, переустанавливает секции идемпотентно; уведомления об обновлениях — ручные (авто-fetched сломал бы pinned-модель — Ops). Проверка «проверенной вместе тройки» = один пин связки на архив.

### D6. Защита вендоринга и приёмка канала (Risk/QA, must-have)
Риски вендоринга и механические купюры: протухший вендор → lock-hash сверка + mandatory явный lock-bump (dirty lock = FATAL); wheel без тега → build физически не может его взять (D4); bloating → whitelist-манифест вендоренного содержимого (`node_modules` исключён); размывание границ → vendored-файлы вне `core/` и отсутствуют в `core-manifest.txt` (update.sh их не трогает как core).
Приёмка до первой реальной host-установки — единый combined dry-run (расширение прецедента `dist/test-dry-run.sh`): A1 build+суммы; **A1′ vendored-хэши ↔ lock fail-closed**; A2 init-empty; **A2′ aside зарегистрирован относительным путём, `/home/` в результате запрещено**; A3 overlay-dirty; A4 идемпотентный re-run; A5 частичный провал + **A5′ консистентность после `--components` (фантомных регистраций нет)**; A6 update; A7 uninstall; A8 two-machines rule; **A9 детерминизм пересборки**. Ритм: A1/A9 — на каждый change, A2–A8 — полный прогон как приёмочный гейт релиза.

### D7. Канон контракта канала и доктрина (DocStrat, SUBJ-контрактный)
- Единый канон — `docs/spec/planned-architecture/council-distribution.md` (проверено по манифесту: существует, draft v0.2.0, НЕ архивный) — повышать draft→active через Documentation Worker отдельным changeset'ом (содержимое+фронтматтер → changelog → manifest regen последним, один атомарный коммит). Реализация dist/ (скрипты, README, RUNBOOK) — ВТОРОЙ, отдельный changeset оркестратора (implementation-территория, §1.6); общие коммиты запрещены.
- `dist/README.md` / `RUNBOOK.md` — производные операционные указатели, не тела доктрины (анти-прецедент sess-fix-doctrine-duplication; сейчас доктрина «No package registry» дублируется в спке и README — при повышении спека привести к reference-by-path).
- Формулировка доктрины (зафиксирована): **«No package registry» подтверждается на месте в council-distribution §1; вендоринг артефактов в один пинуемый hash-проверяемый self-contained архив — НЕ реестр** (сеть в рантайме отсутствует, публикация в чужие индексы не производится).
- Норма, авторизующая installer'а писать `opencode.jsonc` хоста — в каноне-спеке одной фразой: managed-запись ключей `skills`/`plugins`, только относительные `.council/`-пути, occupied key → warn-not-overwrite, config restore при uninstall (кодитифицирует фактическое поведение install.sh).
- Prose-contract synchronization (матрица DocStrat): при реализации одним changeset-ростом — спек+changelog+manifest (Documentation Worker); dist/README+RUNBOOK+scripts (оркестратор); README внешних репо — короткие локальные HOWTO + одна reference-строка на канон, отдельными коммитами в своих репо. Прогноз старения: RUNBOOK → комментарии скриптов → dist/README → внешние README (автоматикой не покрыто вне `docs/`).

### D8. Authenticity (подлинность) — честный объём v1 (RelSec)
bundle.lock/sha256 дают целостность, не подлинность (сайдкар считает тот же сборщик). Минимум v1: теги на артефактопорождающих коммитах + публикация дайджеста релиза во ВТОРОМ независимом месте (release-заметки публичного репозитория) — must-have-lite; fail-closed lock↔файл при установке. GPG/detached signature — explicitly опционально (соло-оператор, риск незаподдерженности). Внешний adopter без доступа к приватным источникам — модель **archive-over-the-wall** (архив передаётся файлом; как сегодня tar.gz+SHA256SUMS); публикация — future-опция, не обязательство.

---

## Subjects — outcomes
- SUBJ-001 (носитель канала): **agreed** — D1 (vendored-архив + install.d-секции; Б/В/Г/Д отвергнуты с trade-off).
- SUBJ-002 (docassist топология): **agreed** — D2 (не submodule; wheel-артефакт + D4 тег-ритуал).
- SUBJ-003 (aside топология): **agreed** — D2 (не submodule; vendor-дерево в `.council/vendor/`, относительный managed-путь).
- SUBJ-004 (самоконфигурация): **agreed** — D3 (+ D7 норма-разрешение в спеке).
- SUBJ-005 (пин связки): **agreed** — D5 (+D8 authenticity-объём).

## Role reservations (связанные, не блокирующие)
- Architect: секции обязаны оставаться раздельными функциями (не слитой логикой); isolated python-env предпочтительнее `.venv` хоста.
- RelSec: при любом будущем возврате к сетевой доставке — только immutable commit-SHA + fail-closed, иначе oppose возвращается.
- Risk/QA: канал, принятый без uninstall-теста и теста повторного запуска, — не принимать.
- HCD: `--components` не документировать при первом запуске (доверие сначала, мощность потом).

## Open Questions (не блокируют)
1. Владелец python-окружения для wheel: pipx-стиль vs dedicated `.council/venv` vs выбор оператора — решение на этапе спецификации секции docassist (пересечение D3.3/D4).
2. Внешние adopter'ы без доступа к репозиториям — подтверждённая ли аудитория (тогда archive-over-the-wall канонизируется в спеке явно; HCD/Architect OQ).

## Action Items
1. `dist/build.sh`: офлайн-вендоринг (пересборка wheel docassist из тега; копия дерева aside по тегу, exclusions), генерация `bundle.lock`, fail-fast на dirty/неполном lock · scope: task→след. сессия · prerequisite D4/D5/D6
2. `dist/install.sh`: секционная архитектура `components/install.d/NN-*.sh` с `install|verify|rollback_section`, completion-маркерами, `--components`; fail-closed sums на install · prerequisite D1/D3
3. Uninstall-контракт по трём мирам + managed-блок `plugins` в `opencode.jsonc` с относительным путём · D3.3/D3.5
4. Combined dry-run: стадии A1–A9 (прецедент `dist/test-dry-run.sh`) · D6
5. Documentation Worker changeset: promote `council-distribution.md` draft→active (канон D1/D2/D3/D5/D7/D8-тексты, норма-разрешение opencode.jsonc, доктрина-формулировка) + changelog + manifest regen · вне объёма оркестратора, отдельный approve
6. Контур documenter: git-тег релиза wheel + тег-ритуал (внешний блокатор D4) · scope: project? — нет: вне этого репозитория, отдельная задача контура documenter; здесь — only as prerequisite note
7. RUNBOOK/README-синхронизация — вторым changeset'ом после спека (матрица D7)

## Project-Wide Findings
— No cross-session findings. (Ни одна роль не аннотировала находку `Project-Wide:`; candidates: D4-ритуал живёт в чужом контуре, но это внешний prerequisite, не находка проекта.)

## Downgrades
— Критических находок с невалидной мотивацией не обнаружено (все critical имели названный режим отказа).

## Critical findings transparency log
- [critical] RelSec: fail-open update.sh / install.sh не проверяет суммы → закрыто D3.1 (fail-closed обеими дорогами).
- [critical] Architect: docassist без тегов → D4 (внешний блокатор реализации).
- [critical] Risk/QA: нет uninstall-теста нигде → D3.3 + A7.
- [critical] RelSec: floating-ref bootstrap = RCE → вариант Б отвергнут (D1).

## Cost baseline
- Запросов оператора за сессию (горизонт D5): **0** (роster делегирован при запуске; aside-канал не использовался).
- Раунды: 1 (план Complex ≤2); артефакты: task-brief, analyzer (json+md), 6 review-*.md, discussion-round-1.md, wal.jsonl (9 парных transitions), consensus-doc.md.

## Operator disposition
- 2026-12-20: оператор утвердил итоги сессии (реплика «Утвердить итоги сессии»; объект — consensus-doc сессии sess-v4-dist-channel, решения D1–D8). Утверждение фиксирует D1–D8 как направление реализации; задача и BLOCKER (docassist тег-ритуал) остаются открытыми в WIP до исполнения Action Items.
