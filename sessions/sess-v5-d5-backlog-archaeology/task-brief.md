# Session Task Brief — sess-v5-d5-backlog-archaeology

PRE-FLIGHT · sess-v5-d5-backlog-archaeology · (orchestrator ritual at session open: gen_engine.sh v4.0.1 → check_engine_sync.py → engine index.md present → emit single line `PRE-FLIGHT · sess-v5-d5-backlog-archaeology · pin:ok · purpose:ok · coherence:ok · proceed (PP)`; строка печатается при открытии, до неё сессия не начинается — отсутствие строки делает сессию invalid, AGENTS.md §1.8)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v4.0.1@c65c2a1
- **arbiter:** n/a (сессия не gate-окна; ad-hoc Mode A по решению оператора, вне квоты окон)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании; в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

**D5 backlog-archaeology** (позиция WIP v5; происхождение — AI-9 открывающего consilium v3: «назначить отдельную сессию археологии бэклога после стабилизации new-intake»). Триггер наступил: приток новых находок остановлен, в `backlog/project-backlog.md` 0 записей `status: open` (34 записи: 32 resolved, 2 superseded; последние закрытия — эксплуатационная пачка `a5a91bf` и re-entry пакет наследия v3 2026-12-23). Совет, ведомый движком v4, проводит **ревизию всего слоя записей backlog** и выдаёт по-записные диспозиции; приёмка — consensus-doc с разбором каждой из 34 записей + аннотации в backlog-файле (bullet-edit оркестратора, прецедент `d1d467e`) в том же changeset.

### Focus Areas

- [F1] **Ревизия resolved-записей (32)**: для каждой — верна ли аннотация-доказательство: ссылается ли на реально существующий носитель (коммит существует в git, consensus-doc на диске, удалённый контур действительно удалён). Класс находки-образца: аннотация, ссылающаяся на носитель, которого больше нет.
- [F2] **Молчаливое удовлетворение reopen_criteria**: записи, пережившие откладывание (BLG-sess-debt--3 cosmetic-convention, `reopen_criteria` + `deferral_expires: 2027-03-02`), — проверить, не выполнен ли критерий уже молча (прецедент: BLG-sess-v3--2 закрыт 2026-12-23 именно так). Записи с удалённым объектом — в obsolete-закрытие с указанием коммита удаления (прецедент: sel-2/sel-3, удаление `d2a609c`).
- [F3] **Дедлайн deferral_expires 2027-03-02/07**: мандаторный пересмотр оставшихся отложенных полей к дате (~10 недель). Сессия делает пересмотр заранее: для каждого оставшегося `deferral_expires` — закрыть окончательно / продлить с явной причиной / переформулировать reopen_criteria фальсифицируемо.
- [F4] **Формальная целостность слоя**: соответствие closure-convention (носитель — аннотация BLG-sess-debt--3 от 2026-12-02): каждая ли resolved-запись имеет доказательство-аннотацию; нет ли осиротевших `reopen_criteria`/`deferral_expires` у resolved; `--rule backlog-schema` rc=0 как necessary-условие финального состояния.

### Questionnaire per Role

**Architect:**
- Q1: По F1/F4: классифицируй аннотации закрытий по типу носителя (коммит / consensus-doc / удалённый контур / «по факту» без носителя) — какие resolved-записи держатся на ссылке, не проверяемой машиной, и как это фиксировать без второго реестра (Maximum simplicity)?
- Q2: По F3: что делать с записями, чей reopen_criteria привязан к code-Moderator (решение 2026-12-12: боевой активации не будет)? Общее правило для «критериев-призраков».

**Reliability & Security Specialist:**
- Q1: По F1: какие аннотации-доказательства сегодня фальсифицируемы дешёвой машинной проверкой (git cat-file коммита, ls consensus-doc), а какие — только человеческим суждением? Предложи минимальный чеклист проверки, который оркестратор исполнит постфактум.
- Q2: По F2/F3: риски «вечного отложения» (запись лежит, критерий не проверяется, срок продлевается) — достаточен ли deferral_expires как гарантия, нужен ли advisory-предикат в check_all (кандидат в Phase 5 Extension, если находка project-wide)?

**Human-Centric Designer:**
- Q1: По F4: читаем ли backlog-файл сегодня глазами оператора (порядок секций, полнота annotation-строк, шум из history-записей)? Что мешает ответить «что открыто и что ждёт меня»?
- Q2: По F2: где формулировки reopen_criteria написаны так, что их невозможно ни подтвердить, ни опровергнуть (нечитаемый критерий = ложная гарантия)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Medium task: **1 round**

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `false` (meta-task exemption — ревизия реестра записей без правок протокола/кода, `session-complexity-threshold.md` §Meta-task Exemption; прецедент sess-v4-zone1-modea)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — ревизия реестра backlog (meta-task exemption).

### Task Complexity Assessment

**Classification:** Moderate — 1 раунд обсуждения. Rationale: 34 записи, разбор по фиксированным пунктам F1–F4, решения-диспозиции, без правок `draft/` и кода.

### Extended Role List
(пусто — base set Core)

---

### Subject List
- `SUBJ-001`: ревизия 34 записей backlog (аннотации-доказательства, reopen_criteria, deferral_expires)
- `SUBJ-002`: closure-convention (BLG-sess-debt--3) как стандарт закрытия и пересмотра
- `SUBJ-003`: критерии-призраки (reopen_criteria по code-Moderator) и общее правило obsolete
- `SUBJ-004`: читаемость backlog для оператора (порядок, шум, полнота аннотаций)

### Additional Context / Constraints
- Ведущий текст сессии — `.engine/v4.0.1/index.md` (materialize: `bash tools/gen_engine.sh v4.0.1`; затем `python3 tools/check_engine_sync.py`). `draft/` — не объект и не правится (правила 3/4 `arbiter-gate-rules.md` к этой сессии неприменимы; draft/ чист и трогать его не нужно).
- Единственный объект ревизии: `backlog/project-backlog.md` (34 записи `## BLG-...`). Файл правится ТОЛЬКО оркестратором post-session (bullet-edit аннотаций, прецедент `d1d467e`; sole-writer новых записей — `extract_project_findings.py`, сюда не привлекается: новых записей сессия не создаёт, только аннотации к существующим; если роль предъявит project-wide находку — она идёт в Phase 5 Extension по обычному каналу).
- Исторические pointer'ы для проверки аннотаций: git-история `v5-dev`/`main`, каталоги `sessions/` и `archive/sessions/`, коммиты удалённых контуров (`d2a609c` Selector, удаление `human-helper` 2026-12-20).
- Приёмка (фиксируется в consensus-doc + WIP): (1) по-записной разбор всех 34 записей в consensus-doc (таблица: ID → диспозиция → основание); (2) аннотации в backlog-файле для записей, получивших пересмотр; (3) `python3 tools/check_all.py --rule backlog-schema` rc=0; (4) `check_all` baseline NO_DELTA (408/high 0); (5) позиция D5 в WIP закрывается pointer'ом на consensus-doc.
- Режим: оркестратор — резервный модератор (fallback); сессия ad-hoc Mode A по per-session решению оператора (текущая практика §1.8), не gate-окно, кап окон не тратит.
