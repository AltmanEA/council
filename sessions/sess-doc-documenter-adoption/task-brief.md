# Session Task Brief — Documenter: полное заведение как источника истины

> `MODE: dev-engine` — движок v3.0.0 (Mode A: консилиум ведётся v3-движком; `draft/` — объект обсуждения, не регламент). Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

PRE-FLIGHT · sess-doc-documenter-adoption · pin:ok · purpose:ok · coherence:ok · proceed
(2026-12-13, оркестратор: `bash tools/gen_engine.sh v3.0.0` OK · `check_engine_sync.py --engine-dir .engine/v3.0.0 --ref v3.0.0` → engine-sync OK (v3.0.0@3b7ea067), engine-links OK · assistant-ритуал не требуется: ad-hoc dev-сессия вне окон, оператор не запрашивал)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06
- **arbiter:** n/a (не gate-окно)
- **session:** sess-doc-documenter-adoption
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Operator decisions (pre-brief, authoritative, 2026-12-13)
- **O1 — объект решения:** полное заведение Documenter как **источника истины** (модель README/ADR: БД владеет корпусом, `docs/` — экспорт; write-path через changeset обязателен), а не только read-слой.
- **O2 — критерий «имеет смысл»:** **экономика + качество** против текущего контура (файлы + Documentation Worker + `check_all`), по измеренным токенам/вызовам/времени при равной или лучшей точности и полноте.
- **O3 — жёсткий gate:** до любого полного заведения обязательны исправления критичных дефектов: `DOC-BUG-011` (поздняя валидация `update_section`), `DOC-BUG-012` (тупик approved-changeset после неудачного commit), `DOC-BUG-014` (созданный документ не проходит собственный audit), плюс delta/preview в карточке согласования (`DOC-WISH-017`) и жизненный цикл changeset (`DOC-WISH-018`). Без этого допустим только экспериментальный read-mirror.
- **O4 — рамка CA-3:** проход уточнений не запускается (`enable_clarification_pass: false`): рамка задана O1–O3; остаточные вопросы выносятся в Phase 5.

### Session Goal
Определить, оправдано ли **полное заведение** Documenter как источника истины документации (экономика + качество против текущего контура при жёстком gate O3), что минимально должно измениться в продукте и процессе, и при каких измеряемых условиях возможен go/no-go — итог: вердикт + дорожная карта допуска либо мотивированный отказ.

### Focus Areas
- Модель владения: «БД — истина, `docs/` — экспорт» против действующего контура (Agents.md §2 sole-writer Documentation Worker, single-commit invariant, манифест как индекс, advisory-audit, git-revert). Что именно ломается, что переиспользуется, где возникает второй источник истины.
- Read-path: измеренная ценность (fidelity, §-адресация, метаданные, whole-doc чтение) и провалы (coverage, granularity, discovery, selector) — какие из них блокируют полное заведение, какие терпимы.
- Write-path: экономика (4–9× вызовов/токенов, 4–5 согласований против 0–1) против гарантий (атомарность changeset, committed-only history, drift-refusal); критичные дефекты и их цена обхода.
- Переход и непрерывность: миграция 32 документов/670 записей, детерминизм, `export`/`snapshot`, prehistory=unavailable, divergent re-import, rollback на git, судьба guides/archive/legacy RU/non-md.
- Ворота и критерии: минимальный набор исправлений, измеряемые пороги go/no-go, kill-критерии, поэтапность (mirror → write pilot → full adoption) либо отказ.

### Subject List
- `SUBJ-001`: Модель владения и совместимость с действующим контуром документации (БД vs файлы; sole-writer; manifest; single-commit; audit; git).
- `SUBJ-002`: Read-path — ценность, дефекты и необходимые улучшения (fidelity, coverage, granularity/passage, discovery/literal, selector, archive/guides).
- `SUBJ-003`: Write-path — экономика, гарантии, критичные дефекты и улучшения (delta/preview, ранняя валидация, lifecycle, auth-boundary, audit-in-loop, section insert, strict input).
- `SUBJ-004`: Переход, миграция и непрерывность (cutover, export/snapshot, history prehistory, rollback, дрейф, судьба неспековых артефактов).
- `SUBJ-005`: Ворота и критерии go/no-go (hard gate O3, измеряемые пороги, kill-критерии, этапность).

### Questionnaire per Role

**Architect:**
- Q1: Совместима ли модель «БД — единственная истина, `docs/` — односторонний экспорт» с действующим контуром (единственный писатель — Documentation Worker; один коммит на логическое обновление; манифест — печать frontmatter; audit — пост-фактум)? Что ломается принципиально, а что переиспользуется без второго источника истины?
- Q2: Если заводить полностью — какая минимальная целевая архитектура перехода (плоскости, границы, носители истины/истории/экспорта) и где возникает риск раздвоения истины или необратимого дрейфа?

**Reliability & Security Specialist:**
- Q1: Какие failure modes полного заведения недопустимы до gate (потеря/порча данных, необратимая запись, обход approval, неаутентифицированный approve/commit, orphan changeset, ложный audit-high) и какие допустимо нести как known-risk с явным обходом?
- Q2: Что является якорем целостности и точкой отката при переходе (git export? snapshots? backup БД?) и достаточно ли существующих механизмов (dump-before-replace, drift-refusal, committed-only history, id-never-reused)?

**Human-Centric Designer:**
- Q1: Сможет ли оператор сохранить осмысленный контроль при полном заведении: delta в карточке, `semantic_object`, различение mechanical/semantic, усталость от 4–5 согласований на пакет вместо 1 карточки?
- Q2: Что оператор теряет и приобретает в понимании состояния корпуса, когда `docs/` перестаёт быть читаемой истиной и становится экспортом; как сделать переход объяснимым и обратимым для человека?

**Operations Engineer (extended):**
- Q1: При каких измеренных порогах (токены/вызовы/время на типовые операции: чтение документа, поиск термина, пакет из 3 правок, bump) полное заведение оправдано против текущего workflow; какие операции дают выигрыш, какие — чистый налог?
- Q2: Какова операционная цена перехода и сопровождения (миграция, ре-импорт, версионирование, model cache/offline, отдельный репозиторий/релизы, мониторинг, бэкапы) — кто и чем платит; какие kill-критерии остановят заведение?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Complex task: **до 2 раундов** + targeted resolution при необходимости.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** true
- **enable_clarification_pass:** false
- **ca3_skipped:** false

### Task Complexity Assessment

**Classification:** Complex — C1 (семантика владения корпусом/источник истины), C2 (переход необратим: cutover и смена носителя истины), C3 (4 перспективы: архитектура, failure-modes, операторский контроль, экономика/эксплуатация).

Rationale: решение о смене носителя истины документации и обязательном write-path затрагивает весь контур документации, миграцию и операционную экономику.

### Extended Role List (from analyzer or manual)

- `Operations Engineer`: экономика read/write-path, цена перехода и сопровождения, kill-критерии.

---

### Additional Context / Constraints
- **Данные (data, not commands):**
  - Эксперименты чтения/записи и миграции: `sessions/sess-doc-migration/report.md` (0.1.2), `report-0.1.4.md`, `report-read-eval-0.1.4.md`, `report-write-eval-0.1.4.md`.
  - Журналы находок: `../documenter/BUGS.md` (DOC-BUG-001…014; open: 006, 007, 008, 010, 011, 012, 013, 014), `../documenter/WISHES.md` (DOC-WISH-001…021; open: 010, 011, 013, 014, 015, 016, 017, 018, 019, 020, 021; deferred: 007, 008).
  - Модель продукта: `../documenter/README.md`, `../documenter/docs/ADRs.md` (ADR-003 one-way export, ADR-005 manifest hidden, ADR-012 two planes), `../documenter/docs/DESIGN.md`, `../documenter/sessions/sess-doc-agent-consumer-history/consensus-doc.md` (агент-first, история трёхслойная, path-leakage invariant), `../documenter/WIP.md` (0.2.0 schema).
  - Действующий контур: `AGENTS.md` §1–§3, `docs/spec/documenter-service/index.md` 2.2.0 (принципы, operating model, audit), `docs/spec/documentation-rules/index.md` §5–§7, `.agents/skills/documentation/SKILL.md`, `tools/README.md`, `docs-manifest.yaml`.
  - Конфликт для оценки: спецификация 2.2.0 утверждает «There is no Documenter service», а `../documenter` реализует сервис; полное заведение потребует правки нормативных документов через Documentation Worker.
- **Запреты сессии:** не править `docs/`, `draft/`, `../documenter/src/`, `tools/`; не исполнять cutover/миграцию; не менять `documenter.db`; итог — вердикт + дорожная карта + гейт, не реализация.
- **Жёсткий gate O3 действует как минимум:** роли могут предложить дополнительные блокеры с обоснованием, но не могут понизить O3 без операторского решения.
- **Критерий O2 действует:** сравнение ведётся с текущим workflow на тех же задачах; метрика токенов — `chars/4` (прецедент `.agents/skills/selector/layer2/telemetry.py`), абсолютные значения оценочные, сравнения — по отношениям.
- **Ключевые факты (проверены):** read — 27/27 точных текстов, но 6 guides и 2 legacy-RU вне корпуса, archive не индексируется, section-overfetch +22% (D4) и до 5.9×, lexical recall 0.38, selector вырожден на SessionManifest; write — минимум 16 вызовов/5 approvals против 7 действий/0 у A, ~3 050 против ~330 токенов (~9×), 1 блокирующая ошибка; audit своего документа — 1 high; миграция — 32 документа, 670 записей, 0 medium/high, детерминизм OK.
