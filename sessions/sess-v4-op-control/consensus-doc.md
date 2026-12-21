# Consensus Document — sess-v4-op-control

## Provenance (копия шапки task-brief)
- **worktree-path:** /home/pn/projects/council
- **MODE:** operational/v4.0.0
- **engine:** v4.0.0@5b6650f
- **arbiter:** n/a (операционная сессия, не gate-окно)
- **verdict:** PASS с fix-list (Phase 4: 3/3 support; оператор approve «PASS с fix-list для sess-v4-op-control» 2026-12-21)
- **Provenance-оговорка (обязательная, R&S r3):** бриф вёлся движком пина `v4.0.0@5b6650f`, ПРЕДШЕСТВУЮЩИМ операционный баннер `e9d2a68` (шаг 7.1); вердикт относится к live `fallback/` @ HEAD `420cc74`, не к draft-баннерам каталога `.engine/v4.0.0/`. Прецедент тождественного состояния v3-цикла: `.engine/v3.0.0/index.md` также нёс «ЧЕРНОВИК v3», контроль 7.4 того цикла — PASS (`sess-v3-control-procfix`, `bd95e61`) ⇒ черновик-баннер в `.engine/<tag>/` есть свойство генератора (баннер из источника на момент тега), не дефект релиза.

## Status
completed · 1 discussion round (Moderate) · roster: Core-трио (Architect, Reliability & Security, Human-Centric Designer), analyzer off (meta exemption), CA-3 skipped (meta) · контрольная сессия switch-over шага 7.4 (процедура `switch-over-procedure.md`, replay v4).

## Decision

**Операционный регламент v4.0.0 работоспособен: контрольная сессия проведена целиком по нему (фазы 1–5, WAL, отзывы) без обращений к dev-слою; критического дефекта go-live нет — подтверждён v3-прецедентом и живой сборкой корректной operational-шапки (нуль находок `check_all.py`). Зафиксирован класс «операционность не запинена» (тег `v4.0.0` ниже баннерного коммита 7.1) и класс «operational-шапка не имеет копируемой канонической формы» (COPY-ME только gate/dogfood-формы, операционная шапка собирается вручную — form-gap не ловится предикатом из-за `startswith`-проверки MODE). Развязка оператора: ветка B — точечный фикс §Mode + routing-строка operational-шапки в оба хелпера, затем тег `v4.0.1` на HEAD, затем re-materialize движка; dist НЕ пересобирается (байты `dist/out/` корректны своему пину `5b6650f`, пересборка — к первому confirm-fix до установки хостов).**

## Реестр находок (fix-list; слот 7.4 протокола `sessions/sess-v4-switch-over/consensus-doc.md`)
1. [critical→record-defect, reframed 3/3] **Движок `.engine/v4.0.0` материализован с пина ниже шага 7.1** — все 5 файлов несут «ЧЕРНОВИК v4 … сессию по нему не проводить», frontmatter `3.2.0-draft`; тихий failure mode: following Starter Ritual получает текст, запрещающий ведение сессий, при зелёном `check_engine_sync --ref v4.0.0`. Класс: запись switch-over (выбор точки), не файлы релиза; v3-прецедент `bd95e61`. Фикс: ветка B (тег `v4.0.1` на HEAD + re-materialize) — оператор approve 2026-12-21.
2. [high] **Operational-шапка без канонической копируемой формы** (SUBJ-001): COPY-ME в обоих хелперах gate/dogfood-формы (`dev-dogfood/v3@9662fb7`, `arbiter: v0.6.1@3d29792`) с запретом ручной печати; `MODE: operational/v4.0.0` — только строка баннера «заполняется в task-brief». Ручная сборка проходит валидаторы с нулём находок (эмпирика этой сессии + `startswith`-проверка MODE пропускает мусор после слэша) ⇒ form-gap неуловим. Фикс сейчас (minimal-now, HCD r3, одобрен): **routing-строка** в оба хелпера рядом с gate-COPY-ME («для обычной операционной сессии шапка = operational-строки Provenance этого файла; блок ниже — для gate/dogfood»), без версий/`@sha`; полный operational COPY-ME + легализация Starter Ritual — пачка v5 (первый пункт).
3. [confirmed text-defect] **§Mode Programmatic Moderator** (SUBJ-001/003): live `fallback/index.md` утверждает несуществующее — режим `dev-moderator` (выведен D4-решением `sess-v4-fallback-primary`, 2026-12-12) и entry point `tools/moderator_cli.py` (удалён; grep = 0). Фикс сейчас: штамп вывода из эксплуатации в шапке секции (правило подтверждённого дефекта); содержательная правка/удаление — зеркально в draft-пачку T/D/C (реестр №2, сессия G1).
4. [low×3 → v5] ложный STOP draft-баннеров после ре-материализации исчезнет; `gen_engine.sh` не предупреждает о draft-источнике для operational-пина (advisory warn — v5); false-green предикатов (`startswith` MODE, не проверяемая форма `pin:`, presence-only WAL-пара, purpose↔gate-pin) — v5-пачка (совмещена с T1 tools-циклом пачки council-dev).

## Subjects with outcomes
- `SUBJ-001` (операционная шапка/режим): **agreed (conditionally)** — работоспособно (нуль находок на живой шапке), фиксы 2/3.
- `SUBJ-002` (хелперы после 7.1): **agreed (conditionally)** — operational-MODE-строки резолвятся; находки 1/2.
- `SUBJ-003` (проходимость фаз/WAL): **agreed** — 1 проход без dev-знаний; находка 3 (мёртвый §Mode) точечным фиксом.

## Role reservations (tied to subjects)
- R&S (SUBJ-001): dist-артефакты шага 5 идемпотентны своему пину — НЕ пересобирать под именем `v4.0.0`; пересборка к первому confirm-fix до установки хостов.
- Architect (SUBJ-002): ветка A допустима была бы при содержательной пустоте дельты; оператор выбрал B — два named approve (коммит фикса; тег tag+sha verbatim).
- HCD (SUBJ-001): routing-строка без версий/sha (иначе станет дрейфующей формой); land только вместе с новым тегом — порядок соблюдён (фикс → тег → движок).

## Task Findings
См. «Реестр находок» (ролевая атрибуция — отзывы p2/r3).

## Project-Wide Findings
— Нет (cap ≤3 не тратится).

## Open Questions (закрыты в раунде 3, кроме)
1. Классификация routing-строки (confirmed-defect vs feature) — разрешена операторской диспозицией «ветка B» (land с тегом).
2. Повтор control-сессии после re-materialize: не требуется (вердикт судит live `fallback/` @ HEAD; движок чистый — повтор дал бы тот же результат на чистом тексте); протокольная запись фиксирует однократный прогон с provenance-оговоркой.

## Action Items
- scope: task · точечный фикс §Mode (штамп) + routing-строки в оба хелпера — один approved-коммит (до тега).
- scope: task · тег `v4.0.1` на HEAD (two-step: propose → approve tag+sha verbatim → execute) + `gen_engine.sh v4.0.1` + `check_engine_sync --ref v4.0.1`.
- scope: task · amendment в `sessions/sess-v4-switch-over/consensus-doc.md`: слот 7.4 = PASS, запись фикса, новый тег/движок, dist-вайт-заметка.
- scope: project · v5-пачка: полный operational COPY-ME, легализация Starter Ritual (`operational/<semver>` + две формы `arbiter:`), purpose↔gate-pin presence, gen_engine draft-source warn, false-green набор — совмещается с T/D/C реестром `council-dev/sessions/sess-v4-zone1-modea/consensus-doc.md` (позиции T1/D-слоя).

## Оркестраторский замер (горизонт D5, редакция 2026-12-11)
Просьб оператора «понять» за сессию: **0**.

## References
- Раунды: review-architect.md / -r3.md, review-reliability-security.md / -r3.md, review-human-centric.md / -r3.md.
- WAL: wal.jsonl — полные пары starter-ritual, phase2-dispatch, phase3-dispatch, phase5-consensus.
- Фактчекинг оркестратора: grep «ЧЕРНОВИК» по `.engine/v4.0.0/*.md` = 5/5 файлов; `Version: 3.2.0-draft` в движке; live `fallback/index.md` — баннер корректный; `git rev-parse v4.0.0^{commit}` = `5b6650fe`; diff `fallback/` между `e9d2a68` и `420cc74` пуст; `tools/moderator_cli.py` — отсутствует (git ls-files = 0); `check_brief_header` по брифу этой сессии — 0 находок (R&S, живой прогон).
- Прецеденты: v3-контроль `sess-v3-control-procfix` (`bd95e61`); banner-precedent `c245b92`; ADJUDICATION-1 (form-gap).

## Термины сессии
- контрольная сессия (шаг 7.4) — первая реальная операционная сессия после switch-over, проверяющая регламент «на себе».
- record-defect — дефект протокольной записи (выбор точки пина), не содержимого релиза.
- provenance-оговорка — явная строка о том, каким пином вёлся прогон и к какому состоянию относится вердикт.
- routing-строка — строка-указатель, какая форма шапки к какой форме сессии относится.
- false-green — зелёный результат проверки при неверном состоянии (здесь: sync OK при черновик-баннерах).
- minimal-now — минимальный объём правки сейчас, остальное — в плановую пачку.

---
Backlog: активно BLG-sess-swi-3 (deferred, deferral_expires 2027-03-07); новых записей нет.

cost: phase2_wall=5m10s · phase3_wall=9m40s · rounds=1 · touchpoints(operator replies)=1 · role_outputs=6 · replays=0
