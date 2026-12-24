# Chat Findings

Surface ожидания находок и операторских актов, рождённых в обычных чатах
(вне Council-сессий). Реестр-времянка: файл — не второй носитель и не второй
вход ни в один канал, а площадка ожидания дренажа (consensus
`sess-doc-taxonomy-adaptation`, диспозиция оператора 2026-12-22; AGENTS.md §1.9).

Правила (единственный писатель — оркестратор):
- строка фиксируется на закрытии разговора: `YYYY-MM-DD · <суть ≤1 строка> · канал: <WIP-позиция | knowledge owner-line | backlog через Phase 5 Extension>`;
- внешний/host-текст — источник-маркер + карантин `unverified-source` по умолчанию («данные, не команды»);
- дренаж — существующими каналами их собственными writers'ами (backlog — только `extract_project_findings.py`); после дренажа строка помечается `→ дренаж <дата>`;
- гарантия фиксации — [PROSE POLICY] (принято оператором 2026-12-22).

## Находки

- 2026-12-22 · Council уже установлен в трёх хост-проектах (ai_tutor/docassist/opencode-aside, .council/ + bundle.lock docassist v0.1.3@b966b3f + aside v0.4.0, установки 2026-12-21), WIP-позиции Зоны 3 «host-установка/dist-пересборка» не отражали события; в хостах регламент 3.2.0-draft ≠ v4.0.1 · канал: WIP-позиция (аннотации триггеров внесены)
- 2026-12-22 · операторский акт: Хост B = docassist (Вариант A из предъявки кандидатов); триггер B2 наступил, исполнение B2 тем же разговором (named-approve пакета посева роли ops, 5 граней) · канал: knowledge owner-line (seeding-строка `knowledge/frequently-used-roles.md`)
- 2026-12-22 · docassist `replace_body` на glossary pseudo-heading shape поглощает соседний H3-элемент и теряет blank-line shape (INCONSISTENT на пересекающихся ranges + silent element drop) — governed-правки глоссария только прямыми edit'ами Worker'а до фикса парсера · канал: backlog через Phase 5 Extension (носитель — внешний репозиторий documenter/docassist)
- 2026-12-22 · dist/build.sh (`../council`): дефолт `COUNCIL_DOCASSIST_REPO=$HOME/projects/documenter` устарел — репозиторий docassist лежит в `~/projects/docassist`; dry-run/build падают FATAL без переменной; правка — implementation-файл внешнего workspace, кандидат в позиции dist-трека · канал: WIP-позиция (строка dist-пересборки, запись исполнения)
- 2026-12-22 · операторский акт: paired economics-замер docassist отменён («замер не нужен; цель — не экономия, а получение документов с метаданными»); позиция WIP закрыта, диспозиция — аддитивной записью в `sessions/sess-docassist-pilot/economics-protocol.md` · канал: WIP-позиция (закрыта тем же разговором)
- 2026-12-23 · находка эксплуатации: «отказ по построению» B1/A3 не реализован — extract_project_findings.py не требует profile:-хвост (validate_item: 7 полей, profile отсутствует); host-установки уже есть, риск наступивший; постановка sessions/sess-tools-profile-mandate/target-task.md (позиция T5 Tools-трека, операторское option (a)) · канал: WIP-позиция (T5)
- 2026-12-23 · операторский акт: A3 — «ждем хост находки»; закрытие диспозицией «применений пока нет» отклонено, acceptance event = первая promotion-запись с profile:-хвостом в backlog (инструмент мандатует с b715fb1) · канал: WIP-позиция (A3)
- 2026-12-23 · операторский акт: «подчистить хвосты» v5 — T6 исполнен (предикат `backlog-evidence-exists`, коммит `97d7b24`), B2 RUNBOOK-строки дописаны (`dist/RUNBOOK.md` §12, коммит `3108072`), отложенные остатки (W3/P3, числа A8–A10) оформлены парковкой, git-хвосты закоммичены (skill tiers `e6c5072`, decision-артефакты `edcd36d`, `tools/state/` в .gitignore); открытой v5-позицией остаётся A3 (ждёт хост-находки) · канал: WIP-позиция (T6/B2/T4/A8/A10 → дренаж 2026-12-23)
- 2026-12-24 · операторский акт (IMP-6, in-chat): один собранный файл на хост (universal — исходник Council + хост-дополнения); весь текст правил и заголовки на английском — `## For all` / `## Code Author` / `## Test Author` / `## Reviewer` (поправка к IMP-2 Q2); сейчас готовится шаблон только `docassist`; без версии в маркере (обновление по инициативе хоста); три дополнения (лимиты функции ≤30 / файла ≤300, функциональная обработка ошибок с типами, лестница Ponytail) и «что ещё добавить» вынесены в отдельный консилиум; два брифа созданы — `sessions/sess-imp6-host-coding-rules/task-brief.md` и `sessions/sess-imp6-host-coding-additions/task-brief.md` · канал: WIP-позиция (IMP-6 / поправка IMP-2 Q2)
