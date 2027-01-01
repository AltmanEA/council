# Consensus Document — sess-v4-gate-1-docsep

## Provenance (копия шапки task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v4@1759b5ba
- **engine:** draft@1759b5ba
- **arbiter:** v3.0.0@3b7ea06
- **pin:** draft-freeze-4
- **draft-guard-kickoff-hash:** b31ab46abe45685d — **guard-finish: b31ab46abe45685d** (сверен независимым пересчётом `_draft_tree_hash_at` на пине; `draft/` не изменялся за сессию, kickoff==finish)
- **verdict:** conditionally resolved (Phase 4: 3/3 support+concerns, ноль blocked; оператор approve «Conditionally resolved для sess-v4-gate-1-docsep»)

## Status
completed · 1 discussion round (Moderate) · roster: Core-трио (Architect, Reliability & Security, Human-Centric Designer), analyzer off (meta exemption), CA-3 skipped (meta)

## Decision

**Черновик v4 на пине `draft-freeze-4` содержательно согласован достаточно для продолжения gate-окна; критичного блокиратора нет.** Сверка секции §Host Deployment: Document Separation (пачка `1759b5b`, принципы D1–D7) с остальным текстом черновика выявила девять сводных находок (реестр ниже); все классифицированы ролями как **реестр пачки правок `draft/` ПОСЛЕ gate** (правка черновика внутри активного окна запрещена правилами 3/4 `arbiter-gate-rules.md`; пачка сдвинет пин — новый freeze+окно по AGENTS.md §1.8). Единственная исходная critical-находка (конфликт канона шапки) **конвергентно сведена всеми тремя ролями к high** (см. п.1 реестра), незакрытых critical нет — gate rule 5 не нарушена. Операторские решения сессии: (1) определение Phase 4 — Conditionally resolved (approve verbatim в чате 2026-12-21); (2) находки — в реестр пачки после gate, без выгрузки в `backlog/project-backlog.md` (extract tool не вызывался); (3) расширение `tools/check_gate_preflight.py` третьим паттерном ссылок §7.9 — владелец **tools-контур, цикл implementation** (прецедент REC-4: инструмент + тесты + prose-contract синхронным коммитом; вне этого окна).

## Реестр находок (вход арбитру + основа пачки правок draft/ после gate)
1. [high] (ex-critical, downgrade 3/3 конвергентно) Принцип 3 §Host Deployment объявляет канон шапки «valid frontmatter first + HTML-comment», фактические файлы пина — comment-first без frontmatter; независимые основания downgrade: аудит принципа 7 не проверяет форму шапки (заявленный failure mode не срабатывает) + расхождение уже отслеживается долгом BLG-sess-v4--2 (правка `gen_engine.sh` отдельным implementation-изменением). Выбор канона (comment-first факт vs frontmatter-first D3) — за оператором. Предложение арбитру: пометка «известный дефект, не разрушитель окна» (SUBJ-001/004).
2. [high] (convergence R&S+HCD, Architect настаивал high против medium) Мёртвая секция §Mode — Programmatic Moderator: `tools/moderator_cli.py` отсутствует, `dev-moderator` вне `_KNOWN_MODES`; COPY-ME блок `session-task-brief-template.md` предписывает копировать `MODE: dev-moderator` дословно — скриптованный failure mode. Удалить/пометить `[NOT IMPLEMENTED — retired]` пачкой; закрыто консенсусом `sess-v4-fallback-primary` (SUBJ-002).
3. [high] Класс «внешнее подключение» (симлинк/регистрация по абсолютному пути) отсутствует в принципах 6/7 и FM-таксономии `sess-v4-docsep`; класс инцидента 2026-12-04 (симлинк плагина → внешний репозиторий; компрометация = подмена кода, видящего каждый ход). Architect дополнил: второй пример того же пробела — сам dev-workspace (`.engine/`, `tools/`, `draft/` вне контейнера). Добавить явный пункт о sole-writer и потолке точек для внешних подключений (SUBJ-001/003).
4. [high] Устаревшее описание плагина в §Operator Tooling: `~/projects/human-helper` назван домом исходников + symlink под `.opencode/plugins/`; репозиторий удалён операторским решением 2026-12-20, живой канал — `~/projects/opencode-aside` (регистрация абсолютным путём в `opencode.jsonc`). Исправить пачкой (SUBJ-002).
5. [high] Ownership managed-блока AGENTS.md хоста распределён между принципами 4 и 6 без взаимной ссылки (хост-манифест «ноль записей» vs installer как писатель блока vs обычный редактор файла — хост-агент); риск взаимного затирания при PP-гарантиях. Кросс-ссылка 4↔6 + единая формулировка «файл — хоста, содержимое блока — installer» (SUBJ-001).
6. [medium] Ссылки вне двух канонических форм §7.9 — один корень, три вектора: (а) частичные spec-шорткаты `service-contract/index.md` и т.п. (8 в index.md + 7 в koda-helper, в дереве движка не резолвятся); (б) paths репо-разработчика (`sessions/sess-v4-docsep/…`, `arbiter-gate-rules.md`) — не sibling/spec; (в) мёртвые internals хелперов. `check_gate_preflight.py` не покрывает ни один (паттерна ровно два) — расширение третьим паттерном, tools-контур (решение оператора 3 выше) (SUBJ-004).
7. [medium] Принцип 2 перечисляет класс `draft/` в контейнере, исключая его из production-деплоя → постоянный false positive manifest↔disk аудита (принцип 7). Разделить «классификационную таксономию» и «deployable classes» (SUBJ-004).
8. [medium] Неопределённый агент классификации сложности (кто классифицирует Simple/Moderate/Complex — оркестратор предлагает, оператор подтверждает; fix HCD принят Architect, дубликат снят) (SUBJ-003).
9. [low…medium] Когнитивные/текстовые: жаргон принципов D1–D7 для оператора-новичка без расшифровки; оговорка exempt для dev-workspace («principles bind production hosts; dev-workspace governed by AGENTS.md §1.8» — позиция Architect: одна строка scope carve-out вместо реклассификации); weak reference-by-path указатели (SUBJ-001/003).

## Subjects with outcomes
- `SUBJ-001` (секция Host Deployment, принципы 1–7): **agreed (conditionally)** — модель структурно непротиворечива (путь-примат → контейнер → генераторные маркеры → non-overlap манифесты → роутер); находки 1/3/5/9 — кандидаты пачки.
- `SUBJ-002` (согласованность index.md с хелперами): **agreed (conditionally)** — находки 2/4, кандидаты пачки; баннеры/режимы живут, мёртвые секции пометить.
- `SUBJ-003` (выполнимость черновика на себе): **agreed** — полный цикл фаз 1–5 + ритуалы проводимы по тексту 3.2.0-draft (эта сессия — живое подтверждение: пин-ритуал, WAL-пары, guard, PRE-FLIGHT отработали); находки 3/8/9 не блокируют.
- `SUBJ-004` (cross-ссылки §7.9): **agreed (conditionally)** — gate-префлайт зелёный (два паттерна), находки 1/6/7 — кандидаты пачки + preflight-расширение.

## Role reservations (tied to subjects)
- Architect (SUBJ-001): окончательный выбор канона шапки (п.1) — за оператором; до выбора пачку не открывать.
- R&S (SUBJ-004): просит арбитром пометку «известный дефект (BLG-sess-v4--2), не разрушитель окна» по п.1.
- HCD (SUBJ-001/003): оговорка exempt dev-workspace — строкой, без пересмотра scope секции.

## Task Findings
См. «Реестр находок» (позиции 1–9; единый сводный реестр, ролевая атрибуция в строках).

## Project-Wide Findings
— Нет (операторское решение 2: находки остаются в реестре пачки этого consensus-doc, extract tool не вызывался; cap ≤3 не тратится).

## Open Questions
- Выбор канона шапки (п.1 реестра: comment-first факт vs frontmatter-first D3) — отложен оператору; определяет объём пачки (текст vs текст + `gen_engine.sh` + перегенерация).
- Формулировка exempt-оговорки dev-workspace (п.9) — черновик формулировки Architect, утверждение при пачке.
- Снятие находки-двойника «WAL recovery не симулирован» — R&S отозвала сама (guard kickoff==finish = штатная crash-детекция), закрыто в раунде.

## Action Items
- scope: task · включить реестр 1–9 во вход gate-досье арбитра (сессия `sess-v4-gate-arbiter`); засчитывание — за арбитром по правилу 9.
- scope: task · после PASS арбитра: пачка правок `draft/` (позиции 1–9) отдельным approved-коммитом → новый freeze+окно по §1.8.
- scope: task · расширение `tools/check_gate_preflight.py` третьим паттерном (§7.9 partial-spec-forms) — tools-контур, цикл implementation, вне окна (решение оператора 3).
- scope: task · WIP: позиция Zone 1 обновляется по итогам окна (оркестратор, atomic commit с сессией).

## Оркестраторский замер (горизонт D5, редакция 2026-12-11)
Просьб оператора «понять» за сессию: **0** (ноль запросов; цитата не требуется при N=0; журнал — эта строка).

## References
- Раунды: review-architect.md / review-architect-r3.md, review-reliability-security.md / review-reliability-security-r3.md, review-human-centric.md / review-human-centric-r3.md.
- WAL: wal.jsonl — полные пары starter-ritual, phase2-dispatch, phase3-dispatch.
- Фактчекинг оркестратора: `_draft_tree_hash_at('draft-freeze-4')=b31ab46abe45685d` (kickoff==finish); `tools/moderator_cli.py` отсутствует; `_KNOWN_MODES=['dev-dogfood','dev-engine','fallback','operational']`; частичные spec-формы пересчитаны (index.md ×5 токенов, koda-helper ×7); канон D3 verbatim — `sessions/sess-v4-docsep/consensus-doc.md` (строка 28).
- Протокол: `.engine/draft-freeze-4/index.md` (движок сессии); правила — `arbiter-gate-rules.md`; план — `rehearsal-plan.md`.

## Термины сессии
(агрегаты блоков ролей; полные таблицы — в исходных отзывах)
- frontmatter — YAML-блок метаданных в начале markdown-файла; канон D3 требует его первым.
- managed-блок — участок чужого файла между маркерами, который пишет только installer.
- sole-writer (единственный писатель) — артефакт меняет только авторитетный канал; ручной ввод запрещён.
- path-primacy — класс документа определяется размещением на диске, а не содержимым.
- partial spec-form — ссылка вида `service-contract/index.md`, не подходящая ни под sibling-, ни под `docs/spec/…`-форму §7.9.
- `(PP)` — класс гарантируемости «обязательство на тексте», машинной проверки нет.
- COPY-ME — помета шаблона «копировать дословно, затем заменить значения».
- manifest↔disk false positive — аудит находит расхождение манифеста с диском там, где расхождение по замыслу.

---
Backlog: активно BLG-sess-swi-3 (deferred, deferral_expires 2027-03-07; carry-over v4); с прошлой сессии не разрешено ничего; новых записей сессия не создала (решение 2 оператора).

cost: phase2_wall=4m11s · phase3_wall=3m01s · rounds=1 · touchpoints(operator replies)=3 · role_outputs=6 · replays=0
