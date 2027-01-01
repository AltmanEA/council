# Consensus Document — sess-v5-d5-backlog-archaeology

## Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a1
- **arbiter:** n/a (сессия не gate-окна; ad-hoc Mode A по решению оператора, вне квоты окон)
- **operator-language-rule:** русский простой язык; термины расшифрованы inline; Terms-блок в конце

## Verdict
consensus — Phase 4: 3/3 support; статусы: Architect concerns, R&S concerns, HCD agree (concerns без блоков); 1 раунд перекрёстного обсуждения (Moderate). Analyzer: exemption meta-task (ca3_skipped, meta).

## Факт-проверка оркестратора (машино-подтверждено, pre-session + cross-round)
- 34 записи: 32 `resolved`, 2 `superseded`, 0 `open`/`deferred`. `--rule backlog-schema` rc=0.
- 17 resolved-записей не имели доказательств-аннотаций; **все 17 носителей восстановлены из git** (таблица D1): fix-1..-7 — consensus `sess-v3-win1-backlog` (коммит `22b67ce`, 2026-12-06) + именованные ссылки прямо в prose-спеках (`docs/spec/protocol-core/index.md` §Observability; `docs/spec/execution-runtime/index.md` rule 4; `docs/spec/service-contract/index.md` enum `economy_skip`; `arbiter-gate-rules.md` правило 8; `docs/spec/documentation-rules/index.md` «Drift reserve»); swi-1 → `5b23e03`, swi-2 → `9793f18` (2026-12-01, «closes BLG-sess-swi-1/-2» в сообщениях); v3--7/-8/-9/-10/-12/-14 → `4512c20`; v3--11/-13/-15/-16 → `e402ff8` (2026-12-06).
- **Коррекция брифа (находка-образец F1):** `BLG-sess-debt--3`, названная task-brief'ом носителем closure-convention, **никогда не существовала** (пусто во всей git-истории backlog-файла). Реальный носитель конвенции — annotation `BLG-sess-v3--6` + consensus `sessions/sess-v3-debt-blhg/consensus-doc.md`. Конвенция признаётся действующей через фактического носителя; расхождение фиксировано здесь.
- 6 resolved-записей несли осиротевшие (без хозяина) `reopen_criteria`+`deferral_expires` (сроки 2027-03-02/07): swi-3, sel-1, sel-2, sel-3, v3--2, v3--6. Записей легального статуса `deferred` — 0.
- Противоречие: `BLG-sess-sel-1` — `status: resolved` при дословной annotation «Status deferred (not resolved — operator Q5)» (2026-12-02).
- `justification_hash` (все 34) — анти-дедуп хэш summary+impact из `tools/extract_project_findings.py`, создаётся при рождении, никогда не перепроверяется; доказательством закрытия НЕ является.
- Все цитируемые аннотациями артефакты существуют: коммиты (`d2a609c`, `d1d467e`, `a5a91bf`, `0222105`, `a5fa0e0`, теги `d4-closed-2026-12-12`, `v4.0.1`), каталоги сессий (24 имени в `sessions/` или `archive/sessions/`), файлы dist (проверки `sha256sum -c`, `COUNCIL_OUT_DIR`).

## Decisions

### D1 — По-записные диспозиции всех 34 записей (SUBJ-001…003)

Действие «closed:-строка» = добавить одну строку `- closed: <дата> (<тип> <носитель-id>)` (канонический формат, прецедент v4--1/v4--2). «void» = удалить осиротевшие `reopen_criteria`/`deferral_expires`, заменив одной строкой `- criteria void: <причина> <носитель>`. Все носители из таблицы — машино-проверены оркестратором (`git cat-file -e`, `ls`).

| Запись | Диспозиция | Основание / носитель |
|---|---|---|
| BLG-sess-fix-1 | подтверждена resolved + closed:-строка | consensus sess-v3-win1-backlog `22b67ce` + prose-контракт protocol-core §Observability (именованная ссылка на ID) |
| BLG-sess-fix-2 | подтверждена resolved + closed:-строка | там же + execution-runtime rule 4 (guardrail, именованная) |
| BLG-sess-fix-4 | подтверждена resolved, без правок | аннотация-доказательство есть (brief-header группа check_all, тесты, README — конвенция соблюдена) |
| BLG-sess-fix-5 | подтверждена resolved + closed:-строка | 22b67ce + service-contract enum `economy_skip` (именованная) |
| BLG-sess-fix-6 | подтверждена resolved + closed:-строка | 22b67ce + arbiter-gate-rules правило 8 + `tools/check_gate_preflight.py` |
| BLG-sess-fix-7 | подтверждена resolved + closed:-строка | 22b67ce + documentation-rules «Drift reserve» (именованная, reopen-по-инциденту) |
| BLG-sess-swi-1 | подтверждена resolved + closed: commit `5b23e03` | R2 crash-resume atomicity, draft/index.md WAL-контракт (2026-12-01) |
| BLG-sess-swi-2 | подтверждена resolved + closed: commit `9793f18` | R1 skeleton fix, COPY-ME/CANONICAL сниппеты (2026-12-01) |
| BLG-sess-swi-3 | подтверждена resolved (known-risk бессрочно, `a5fa0e0` 2026-12-23) + void | критерий-призрак: code-Moderator закрыт решением 2026-12-12 (тег `d4-closed-2026-12-12`) |
| BLG-sess-sel-1 | подтверждена resolved-as-prose-layer + void; противоречие аннотации снимается аддитивной строкой «deferred-пакет перенесён в sel-2; sel-2 закрыт obsolete 2026-12-23» | prose-слой §7.10 + presence-only guarantee-marker; deferred-хвост закрыт через sel-2 (прецедент «Status deferred» больше не читается висячим) |
| BLG-sess-sel-2 | подтверждена resolved-as-obsolete (`a5fa0e0`) + void | Selector удалён `d2a609c`; объект class-correctness-контракта отсутствует |
| BLG-sess-sel-3 | подтверждена resolved-as-obsolete (`a5fa0e0`) + void | основание идентично sel-2 (контракт bind-ился на удалённый контур) |
| BLG-sess-v3--1 | подтверждена superseded, без правок | superseded_by — 5 каталогов сессий, все существуют |
| BLG-sess-v3--2 | подтверждена resolved (`a5fa0e0`, критерий молча удовлетворён) + void | reopen_criteria удовлетворён инвариантами check_all.py (wal-vs-guard, knowledge-parity, host-boundary, audit-invariants — проверено машиной) |
| BLG-sess-v3--3 | подтверждена superseded, без правок | note: rejected as redundant (Maximum simplicity + правило 6 арбитра) |
| BLG-sess-v3--4 | подтверждена resolved, БЕЗ ПРАВОК | реестр свидетельств V1/V2/V3; прецедент OP-3 «Evidence records immutable» — не сжимать |
| BLG-sess-v3--5 | подтверждена resolved, без правок | annotation sess-v3-debt-sel5 (фальсифицированный locus + фактическое закрытие) |
| BLG-sess-v3--6 | подтверждена resolved; checklist-формула конвенции переносится в шапку файла; osиротевшие поля → void | критерий-событие («повтор cosmetic-resolved») перенимается advisory-предикатом Phase 5 Extension; сама запись остаётся носителем конвенции |
| BLG-sess-v3--7…-10,-12,-14 (6) | подтверждены resolved + closed: commit `4512c20` | Track A verifier hardening, 2026-12-06 |
| BLG-sess-v3--11,-13,-15,-16 (4) | подтверждены resolved + closed: commit `e402ff8` | Tracks B+C, 2026-12-06 |
| BLG-sess-v3--17 | подтверждена resolved (`a5a91bf`), без правок | dist/README §Releasing: sha256sum -c + version-vs-tag (проверено в файле) |
| BLG-sess-v3--18 | подтверждена resolved (`a5a91bf`), без правок | COUNCIL_OUT_DIR в build.sh/test-dry-run.sh + TestSmokeArchivesIsolated (проверено) |
| BLG-sess-v4--1 | подтверждена resolved, без правок | `- closed: 2026-12-19` уже канонической формы (draft §Host Deployment, `1759b5b`) |
| BLG-sess-v4--2 | подтверждена resolved, без правок | `- closed: 2026-12-19` (COUNCIL GENERATED маркер, `6694409`) |
| BLG-sess-doc-1 | подтверждена resolved, без правок | «по факту» + носители: глоссарий `0222105`, AGENTS.md v4.2.0 (human-verified оркестратором: термин в глоссарии есть) |
| BLG-sess-doc-2 | подтверждена resolved, без правок | AGENTS.md v4.2.0 §1.6 descriptive-категории + consumer-guard (human-verified) |

**Итог по 34: 0 пересмотров статуса закрытия; 17 закрытий дополнены канонической closed:-строкой; 6 осиротевших полей → criteria void; 1 противоречие (sel-1) снято аддитивной аннотацией; 0 записей удалено.**

### D2 — F3: мандаторный пересмотр deferral_expires 2027-03-02/07 исполняется заранее

Все шесть носителей сроков закрыты по D2/D1: критерии признаны void (объект удалён `d2a609c` / потребитель закрыт `d4-closed-2026-12-12` / критерий удовлетворён `a5fa0e0` / перенесён в канон шапки). **Записей с живым `deferral_expires` в файле не остаётся; даты 2027-03-02/07 снимаются как обязательства.** Продлений не требуется — ни одна дата не продлевалась (история одной сессии, не «вечное отложение»).

### D3 — F4: closure-convention канонизируется в governance-шапке файла (SUBJ-002)

Одной правкой шапки (оркестраторский bullet-edit, прецедент `d1d467e`): (1) канон закрытия — обязательна ровно одна из форм: `- annotation:` с ≥1 машино-проверяемым токеном (sha/путь), либо `- closed: <дата> (<тип> <id>)`; запись без них — defect-класс cosmetic-resolved; (2) правило ghost-criteria: объект reopen_criteria исчез (удалён/закрыт решением) → поле удаляется вместе с deferral_expires в том же edits'е, строка `criteria void:` с указанием коммита/решения; (3) ссылка конвенции ведёт на реального носителя (annotation v3--6 + `sessions/sess-v3-debt-blhg/consensus-doc.md`), а не на несуществующую debt--3; (4) legacy-блок «Cleanup 2026-11-30» переписывается в однострочную историческую сноску (решение оператора `894f2c2`), устаревшая фраза про «retained entries are candidates» снимается.

### D4 — Нормативные правила на будущее (приняты, исполняются с этого момента)

1. **append-only для аннотаций** (прецедент v3--4, OP-3): существующие слои не переписываются и не сжимаются; новые — только дозаписью вниз; исторические слои живут в git/consensus, в записи — итог. (Конвергенция HCD×Architect×R&S в раунде 2; ретро-сжатие отклонено.)
2. **без нового enum**: `obsolete` остаётся текстом внутри resolved («CLOSED AS OBSOLETE <sha>», прецедент sel-2/sel-3 `a5fa0e0`); enum `_VALID_STATUSES` check_all.py не трогать (Maximum simplicity).
3. **без секционирования файла**: порядок записей не перестраивается (`_BACKLOG_SCHEMA_RE` парсит любой `^## `, extract дозаписывает в конец — порядок рождения неизбежен); навигация — строка-ответчик в шапке: `Open: 0 (сверено 2026-12-23, sess-v5-d5-backlog-archaeology)`; живым доказательством нуля служит греп `- status: open`.
4. **justification_hash ≠ доказательство** — фиксируется текстом в шапке (одна строка), чтобы его не читали как хэш целостности закрытия.

### D5 — Phase 5 Extension (кандидат project-wide, вне этого changeset'а)

Advisory-предикат `backlog-evidence-exists` в `tools/check_all.py`: каждый sha-токен annotation/closed → `git cat-file -e`, каждый путь/каталог сессии → `ls`; severity low, never-gating (стиль guarantee-marker); ловит ровно класс F1 («ссылка в пустоту», образец — debt--3). Исполнение — **Tools-трек отдельной позицией WIP** (решение раунда 2: Architect настаивал на этом changeset'е, R&S — на Phase 5 Extension; консенсус — Tools-трек, бо́льшая часть, и он же точка входа новых инструментов по AGENTS.md §1.7; приёмка: живой корпус rc=0 после D1, анти-reversed-тесты с фикстуцией «несуществующий sha»). Человеческая половина проверки (соответствие «по факту»-аннотаций содержанию носителя) остаётся за постфактум-чеклистом оркестратора: (a) sha → cat-file, (b) сессии → ls, (c) closed: → существование раздела-носителя, (d) status↔annotation противоречия.

## Rationale

Фаза 2 дала конвергенцию: все три роли независимо указали на «декларативную честность» слоя — закрытия без носителя внутри записи. Факт-чек оркестратора превентивно снял главный риск ревизии (ложные восстановления): все 17 «немых» закрытий оказались воспроизводимы из git за одну команду каждое, включая именованные ссылки в prose-спеках для fix-1..-7. Раунд 2 разрешил четыре спорные точки аргументами структуры (парсеры против секций — Architect), стоимости (<1 c на git-вызов — R&S) и прецедента (OP-3 неизменность улик — Architect/R&S против ретро-сжатия HCD; HCD смягчилась сама).

## Reservations

- **Architect (R2):** предикат откладывается — до его land'инга класс F1 снова не ловится машиной; окно риска закрывается позицией Tools-трека.
- **R&S (R1):** sel-1 остаётся записью с самой сложной историей (4 слоя аннотаций); аддитивная строка D1 снимает противоречие для читателя, но не чистит шум — принято осознанно (append-only).
- **HCD (R2):** строка-ответчик Open: 0 — непроверяемая декларация до land'инга предиката; mitigation — греп-доказательство в самой строке.

## Action Items

1. Оркестраторский bullet-edit `backlog/project-backlog.md` по таблице D1 + шапка D3 (один changeset с этим consensus-doc; карточка ≤30 ops предъявлена оператору; прецедент `d1d467e`).
2. Приёмка: `--rule backlog-schema` rc=0; `check_all` NO_DELTA (baseline 408/high 0); грепы: `- status: open` = 0, `deferral_expires` = 0, `reopen_criteria` = 0; каждая из 17 closed:-строк содержит машино-проверяемый токен.
3. Позиция Phase 5 Extension (предикат) — запись в WIP Tools-трек; исполнение отдельным T-циклом.
4. WIP: позиция D5 закрывается pointer'ом на этот consensus-doc.

## Project-Wide Findings

- 1 метка принята (кандидат в Phase 5 Extension): класс «носитель closure не проверяется машиной» — project-wide характер (любой реестр с аннотациями-доказательствами); маршрут — D5 выше (не новая backlog-запись: реализация = Tools-трек, sole-writer канала не задействован новых записей).

## Open Questions

1. (к оператору) Подтвердить снятие дат 2027-03-02/07 как обязательств (D2) — или оставить контрольную сверку слоя к той дате?
2. (к оператору) Числа карточки: bullet-edit предъявляется одной карточкой (~24 ops) — приемлемо или дробить (annotations / header / void)?

## Session Terms

- **осиротевшее поле** — reopen_criteria/deferral_expires у записи без статуса deferred: условие есть, исполнять нечему
- **критерий-призрак** — reopen_criteria, объект которого удалён или закрыт решением; наступить не может
- **cosmetic-resolved** — запись помечена закрытой без машино-проверяемого носителя
- **машино-фальсифицируемое доказательство** — проверяемое одной командой: `git cat-file -e <sha>`, `ls <путь>`
- **criteria void** — строка-замена удалённого критерия: «критерий погашен, вот причина и носитель»
- **advisory-предикат** — правило check_all.py, сообщающее о дефекте, никогда не блокирующее
- **ответчик** — строка в шапке, отвечающая на «что открыто и ждёт меня» за 3 секунды
- **bullet-edit** — точечная правка реестра оркестратором по прецеденту d1d467e

## Footer

Backlog-mentions: 34 записи обработаны (D1), новых записей 0, меток Project-Wide: 1 (retained 1 → Tools-трек). Раундов: 1 (перекрёстный). Переспрашиваний: 0. Phase 5 clarifications: не проводились (meta-exemption).
