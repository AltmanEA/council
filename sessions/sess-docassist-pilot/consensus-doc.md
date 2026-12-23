# Consensus Document — sess-docassist-pilot

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06
- **arbiter:** n/a (не gate-окно)
- **session:** sess-docassist-pilot
- **brief:** v2 (v1 + Clarification Round A1–A3, `answers.md` 2026-12-18; CA-3 не intended; operator-assistant ритуал выполнен: pre-flight line в брифе)
- **status:** Resolved

## Non-normative banner
Настоящий вердикт валидирует **возможности инструмента docassist 0.1.0** на полигоне (polygon — валидационная копия корпуса). Он **не определяет, не отменяет и не предрешает** решение о миграции живого корпуса `docs/` — оно резервируется за оператором отдельным будущим решением (операторское решение 2026-12-15 в `~/projects/documenter/docassist/MIGRATION.md`, Phase 5 / Out of scope). Снимок корпуса — только read-only source material (HEAD `f5cce93`).

## Decision
**(1) Достаточность.** docassist 0.1.0 **достаточен** для проведения polygon-валидации на снимке корпуса: блокирующих пробелов в возможностях инструмента нет. Узкие места — не отсутствие команд, а отсутствие **мостов для пакетного авторинга** (между `mint` и вставкой metadata-lines; элементный restructuring — flatten глоссария, lift'ы H4) и процессные решения хоста. Эти пробелы закрываются host-скриптом в staging под аудит-верификацию без изменений в инструменте.

**(2) Вердикт: GO** polygon-пилоту — на **tier-A подмножестве** снимка (~9 документов, ~90–100 аннотаций, бюджет ≈5–7 рабочих дней), с протоколом, kill-критериями и baseline-методикой ниже. Полная миграция снимка (27 governed / ~318 аннотаций / 139 path-ссылок + 85 §-ссылок, 3–4 недели) **не** является условием вердикта и вне рамок сессии. *(amended A2: экономика KC-5 выведена из ворот полигона — пилот решает integrity-вопросы; economics-вердикт — отдельный будущий прогон на естественном потоке.)*

## Rationale
- **Измерительная сила — в покрытии топологий, не в объёме (4/4 роли).** Polygon измеряет инструмент, а не приёмку миграции (MIGRATION.md «When to run», шаг 3): все классы задач (read / write / topology / terms / audit) покрываются 9 документами; полная миграция раздувает стоимость без усиления tool-вывода и де-факто стала бы теневой миграцией через ~600 микро-согласований (HCD [high]).
- **Архитектура docassist снимает главный риск прецедента (Arch, поддержано R&S/Ops).** У предшественника Documenter 0.1.4 (консенсус `sess-doc-documenter-adoption`, 2026-12-13) external БД ломала якорь отката `git revert` и создавала двойной источник истины. У docassist истина — inline-метаданные в файлах, кэш regenerable и gitignored; staging gitignored → откат = удаление; sole-writer = apply. Модель поэтапного допуска прецедента переносима по форме (price-gate и integrity-gate ортогональны), по содержанию — упрощается. Числа прецедента переносимы частично: устарели search 3–200× grep (теперь механический phrase search, hit ≈90 B), known-path дефицит 4.5× (закрыт `open --path`), resolve→open два вызова (`--with-body`) — пилот обязан перемерить, не наследовать.
- **Ложный успех — главный риск полигона, купирован протоколом (R&S [critical]+[high]).** Советующий аудит never-gating и пересобирается: «ноль дефектов» может означать отсутствие аудита, а не качество. Купирование: фиксированные полные аудит-логи `list --audit` до первого `apply` и после финала (diff — доказательный артефакт); явный `--audit`/`--audit-summary` в каждой контрольной команде; class-map инвентаризация шагом 0 (тихий exempt governed-документа неотменяемо искажает весь прогон); три разных heal/replay сценария вместо одной краш-симуляции.
- **Экономика пилота: ~неделя вместо 3–4 недель (Ops).** Phase 1–2 на tier-A ≈2–3 дня (аннотации ~4–7 ч + ref-конверсия ≤40 ссылок + скриптовая вставка метаданных ~2–3 ч + lift/split), стресс+baseline ≈2 дня. Скриптовая вставка metadata-lines в staging (верификация `reindex`+`list --audit` до первого apply) признаваётся легитимной: sole-writer правит governed-записями, staging-построение — авторинг (MIGRATION Phase 2 по определению); но sanctioned-статус скрипта фиксирует оператор до запуска.
- **Метрики измеримы только синтетически и только как отношения (Ops+R&S).** На 27 governed-документах естественный поток задач даёт нулевую значимость; baseline — N=20 задач (4 × 5 классов) на ОБОИХ стеках; пороги — post-baseline, pre-results (см. KC-5 ниже).

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (достаточность 0.1.0) | Agreed | блокирующих tool-пробелов нет; пробелы пакетного авторинга закрываются host-скриптом в staging + идут в список доработок |
| SUBJ-002 (go/no-go + доработки) | Agreed | GO на tier-A; список доработок P1–P3 ниже; non-normative banner обязателен |
| SUBJ-003 (стресс-кейсы) | Agreed | набор зафиксирован (ниже), вкл. синтетический cross-corpus fixture вместо реального `../council/docs` |
| SUBJ-004 (baseline-метрики) | Agreed (amended A2/A3) | методика зафиксирована; по A2 экономика (KC-5) выведена из ворот полигона — polygon решает integrity (KC-1…4); economics-замер перенесён на естественный поток, пороги по A3 — post-baseline, pre-results |

## Polygon scope (tier-A, подписан Architect'ом)
`operator-ingress/index.md` (H4 lift) · `service-contract/error-management.md` (2 H4) · `planned-architecture/decisions/index.md` (split-survivor, 17 КБ, 27 refs, @replaces-цепочка) · `documentation-rules/index.md` (20 refs + oversized «7. File Conventions» 10.5 КБ = стресс >8 КБ) · `execution-runtime/index.md` (14 refs + мёртвый `references:` frontmatter; снимаable первым при просадке) · `glossary/index.md` (flattened subset 15–20 терминов, ≥1 на категорию ×10, convention lines Synonyms/Status; объявляется **partial-glossary**, term-метрики не экстраполируются) · контроль: `scenario/index.md` (чистый) + синтетический new-doc через `create_document`. **Guides — вне** (English-only модель цели; disposition 7 RU-гайдов — отложенное операторское решение, не тащить в tool-validation). Класс-map инвентаризация (27 governed / 37 exempt) — по ВСЕМУ снимку, шаг 0. Потери покрытия честно в отчёте: статистика частотных метрик, long-tail ref-ошибок вне плотных файлов, классификация вне glossary-среза.

## Стресс-кейс набор (SUBJ-003, обязательный минимум)
1. H4-файлы после lift → глубина L1/L2 восстановлена, `DEPTH_VIOLATION` = 0 в governed-копии.
2. Split-survivor `decisions/index.md` → `resolve` walk по @replaces-цепочке (реликтовый ID → терминальный преемник).
3. In-flight split/merge с прерыванием между переименованиями → heal-arm `changelog-completed` (отдельно: ложный applied-штамп → refuse; replay старым digest → `ALREADY_APPLIED` — три сценария, разные ожидаемые исходы, R&S #5).
4. Синтетический cross-corpus fixture (mini-корпус из 2 документов в staging) → `CROSS_CORPUS_REFERENCE` / `--corpus-root` резолвинг; реальный `../council/docs` НЕ используется (не governed).
5. Dirty-git target → `UNCOMMITTED_DRIFT` как ожидаемый warning-шум gitignored staging (не kill).
6. Glossary subset → `<dfn>` first-mention только, коды `TERM_WITHOUT_ENTRY`/`TERM_DEPRECATED`/`MALFORMED_MARKER`; oversized-элемент >8 КБ; deep-but-capped tree.

## Baseline-метрики (SUBJ-004, операционализация)
Метод: dual-stack, один task sheet N=20 (4 × 5 классов: §-lookup · cross-file ref resolution · edit/review цикл ≥3 ops · create_document · glossary term check) на текущем стеке (манифест→grep/sed→полное чтение) и на governed copy (`list --fields`→`open --path/--section`→`resolve --with-body`); измерение — байты envelope (механический прокси) + wall-clock; лист `baseline-sheet.md`, метит оркестратор.
- **tokens/question** — сумма байт выводов стека на задачу (+wall-clock).
- **correctness** — доля задач со верным ответом; отдельный подсчёт: resolvability §-refs (сегодня = 0 — любой ненулевой результат docassist есть новая возможность, KC-4).
- **review cost** — минуты и число approval-активаций на пакет ops; карточки — wrapper формы Approval Card поверх `summary_lines` (digest остаётся внутри docassist).
- **defect counts** — ТОЛЬКО genuinely new классы docassist (dangling/duplicate/cross-corpus/term) внутри одного стека во времени; исчезнувшие классы `check_all.py` (manifest parity, frontmatter, changelog-path) — отдельная строка «neutralized, not fixed» (межстековое сравнение дефектов запрещено, R&S #2 + Ops).
Артефакт: `sessions/sess-docassist-pilot/pilot-report.md` ≤120 строк + приложения (audit-логи до/после, dashboard-таблица, decorativeness-%).

## Kill-критерии (предрегистрированы; провал любого = «no-go», не «обсудить»)
- **KC-1 class-map:** инвентаризация `list --fields id,path,class` = ожидаемый манифест (снимок 27/37; затем tier-A subset) побайтово; расхождение → abort до Phase 2.
- **KC-2 аудит-целостность:** ноль необъяснённых DANGLING/DUPLICATE/CROSS_CORPUS/MISSING_* в governed copy; diff pre-/post-логов — только объяснённые изменения.
- **KC-3 аннотации:** decorativeness ≤15% в выборке после одного раунда rewrite+resample; sampling: 100% тяжёлый split-survivor + glossary subset, ≥30% стратифицированно по остальным + авто-check «аннотация повторяет заголовок» на всех.
- **KC-4 корректность:** docassist ≥ baseline текущего стека на том же sheet И §-refs resolvability >0.
- **KC-5 economics — выведен из kill-list полигона (amended A2):** пилот решает integrity (KC-1…4); синтетический N=20 dual-stack — descriptive-артефакт (кандидат в baseline); будущий economics-прогон на естественном потоке, пороги (read ≤1.2× · multi-op ≤2× · approvals <2× — наследие price-gate ≤2×) предрегистрируются по A3: после baseline, до просмотра результатов. Риск принятого отложения: без потока через квартал — объявить экономику неизмеримой на корпусе явно (Ops).
- **Approval load (HCD):** бюджет 5 batch-карт × ≤30 аннотаций (план ~95); overspend >1.5× плана на checkpoint ИЛИ 3 подряд refusal → пауза + эскалация, не blind retry.

## Доработки docassist/хоста (SUBJ-002, приоритет + effort; S <1д, M 1–3д, L >3д)
| # | Item | Priority | Effort | Кем |
|---|---|---|---|---|
| 1 | Batch mint + metadata-insertion (scripted в staging под reindex+audit верификацией; в инструменте — bulk-authoring режим) | P1 для будущей миграции; P2 для полигона (НЕ блокер) | M (скрипт S) | docassist / host |
| 2 | Approval Card wrapper host-side поверх `summary_lines` (Files/Delta/Classification/Audit из prepare-output; contract test по прецеденту tests/card_contract.py) | P1 полигона (delivered в пилоте) | S | host |
| 3 | Heal/idempotence подтверждение в фактическом стресс-прогоне (3 сценария R&S) | P1 in-pilot | S (0 tool-усилий) | пилот |
| 4 | Element-level restructuring helper (glossary flatten, H4 lifts) | P2 | M | docassist |
| 5 | Terms scoping («first-mention only, live docs») — закрыть unmarked_occurrences бэклог | P2 | S | docassist |
| 6 | Синтетический cross-corpus fixture (2-doc mini-корпус) | P3 | S | host/пилот |

## Conflicts & Disagreements (разрешены раундом 3)
- **KC-5 timing** (R&S: пороги до старта vs Ops: post-baseline) → расслоение: integrity KC-1…4 до старта; economics KC-5 — числа фиксируются после baseline, до просмотра результатов. Оба автора подтвердили (MIGRATION.md букв.).
- **Architect specs-only vs Ops 1 guide** → guides-out (решение миграционной политики не входит в tool-validation); Architect снял оговорку.
- **Sampling 20% (R&S) vs 30% (HCD)** → одна цифра: ≥30% + 100% тяжёлые файлы, порог decorativeness 15% (R&S).
- **Approval cap 20×30 (Arch, устар.) vs 5×30 (HCD)** → 5×30.
- Проектно-широких (`scope: project`) находок не заявлено ни одной ролью.

## Reservations
- **R&S:** вердикт полигона не распространяется на качество миграции полного корпуса (partial-glossary, long-tail refs, частотные метрики) — потери покрытия обязательны отдельным блоком в pilot-report. После A2: вердикт полигона именуется «integrity validated», не «готов к применению»; отложенный economics-прогон обязан применять A3-правило, иначе станет post-hoc подгонкой.
- **Architect:** ~~санкция до запуска~~ — A1 дан, оговорка снята; скрипт вставка механична (@id/@version/@status), аннотации и ref-mapping только руками/выборкой.
- **HCD:** wrapper карточки без contract-test не считается выполненным (иначе форма снова зависит от добросовестности агента — прецедент CARD-WITHOUT-DELTA).
- **Ops:** execution-runtime выпадает из scope первым при просадке бюджета; точный размер glossary subset (15–20) выбирает оркестратор по репрезентативности категорий; A2-отложение не может быть бесконечным (см. Action Item 6).

## Open Questions (Session-level, Phase 5) — закрыты Clarification Round (A1–A3, ответы оператора 2026-12-18)
1. ~~Sanction скриптовой вставки~~ → **A1: дан** (скрипт с верификацией).
2. ~~Носитель economics-вердикта~~ → **A2: отложен до естественного потока** (KC-5 вне ворот полигона).

## Post-Council Clarifications (CLOSED 2026-12-18 — ответы в `answers.md`, brief_version 1→2; learning round: дельты без противоречий, round 2 не требуется)
- [x] Q1 (Architect, R&S): Sanction скриптовой генерации metadata-lines в staging → **A1: «Да, скрипт с верификацией»** — разрешена при верификации `reindex`+`list --audit` до первого apply; скрипт — артефакт сессии; @annotation только руками/выборкой. Bulk-authoring docassist снят с предусловий старта (остаётся P1 будущей миграции). `VAL.amendment_contradiction: none` (Arch: sole-writer [high] правил живой копии, staging-авторинг — вне его; R&S: его protocol-строка вошла в ответ дословно).
- [x] Q2 (Operations Engineer): Носитель economics-вердикта → **A2: «Отложить KC-5 до естественного потока»** (НЕ рекомендация роли). Экономика выведена из ворот полигона — вердикт полигона = **integrity validated** (KC-1…4), не «готов к применению» (R&S). Синтетический dual-stack N=20 — descriptive-артефакт (кандидат в baseline будущего economics-прогона; прогон ~0.5–1 день, решать оркестратору при отсутствии overspend-сигнала). Риск принятого отложения (Ops): поток на 27 governed статистически nil — без потока через квартал экономику объявить неизмеримой на корпусе явно.
- [x] Q3 (R&S): Момент предрегистрации KC-5 → **A3: «Подтвердить — после baseline, до просмотра результатов»** (буква MIGRATION.md); применяется к будущему economics-прогону A2; иначе отложенная метрика станет post-hoc подгонкой.

## Action Items
1. ~~До старта пилота: операторские ответы Q1–Q3~~ → **ВЫПОЛНЕНО 2026-12-18**: A1–A3 в `answers.md`, `task-brief-amended.md` (brief_version 2).
2. [task] Оркестратор (implementation file, вне Documenter): добавить `docs/.docassist/` и staging-кэш в `.gitignore`.
3. [task] Оркестратор пилота: зафиксировать tier-A subset-манифест как артефакт до Phase 2 (KC-1 base); glossary subset 15–20 по репрезентативности категорий; решение о descriptive N=20 прогоне (A2) — при отсутствии overspend-сигнала.
4. [task] Оркестратор пилота: pilot protocol = **KC-1…4 (KC-5 выведен, A2)** + 3 строки протокола R&S (scripted-insert staging-only с A1-условиями; явный `--audit` в контрольных командах; partial-glossary no-extrapolation) + approval cap 5×30 + kill-rules HCD.
5. [task] Доработки #1–#6 из таблицы — carried в consensus как приоритизированный бэклог пилота/миграции (вне scope: проекта не касаются до решения о миграции).
6. [task, срок] Economics-вердикт (A2): при отсутствии естественного потока через квартал (до ~2027-03-18) — отдельным решением объявить экономику docassist неизмеримой на этом корпусе явно (риск-строка Ops).

## Термины сессии (агрегат ролевых блоков)
- **Polygon (полигон)** — изолированная копия корпуса со стресс-кейсами для проверки инструмента до живой миграции.
- **Tier-A subset** — подписанное репрезентативное подмножество (~9 документов) снимка для полигона.
- **Metadata-line** — HTML-комментарий `<!-- @id: … | @annotation: … -->` под заголовком governed-документа.
- **Heal-arm** — самолечение журнала при сбое между записью документа и changelog-записью.
- **Price-gate** — экономический порог допуска решения относительно текущего стека (прецедент ≤2×).
- **Decorativeness** — доля аннотаций, пересказывающих заголовок (смертельная порча disambiguation-роли).
- **Shadow migration (теневая миграция)** — «валидация», потребляющая ресурсы реальной миграции.
- **§-refs** — ссылки вида «§x.y» в прозе; сегодня ни один инструмент их не резолвит.

— No cross-session findings.
