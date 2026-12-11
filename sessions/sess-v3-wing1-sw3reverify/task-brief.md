# Session Task Brief — sess-v3-wing1-sw3reverify

## Provenance
<!-- COPY-ME — шапка dogfood-сессии окна G (skew-copy из ENGINE draft-freeze-3 @ a833b97) -->
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v3@a833b97
- **engine:** draft@a833b97
- **arbiter:** v2.0.0@0229e50
- **pin:** draft-freeze-3
- **draft-guard-kickoff-hash:** c1ae20f7805f9ba1 (sha256(draft/), kickoff 2026-12-11T04:50Z — сверка на границах фаз и после consensus-doc)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal

Первая сессия gate-окна G (draft-freeze-3): провести полноценную догфуд-сессию протокола v3 на живом черновике (движок `.engine/draft-freeze-3/`) с двойной целью — (1) обкатка самого регламента окна: форма брифа, фазы, роли, артефакты — и находки о процедуре фиксировать в consensus-doc; (2) вынести диспозицию по `BLG-sess-swi-3` (класс риска «зарегистрировано, но не принуждается» для зарегистрированных поправок), закрытие которой WIP-задача D1 отложила формулой «re-verify via fresh v3-draft dogfood post-V3»: на свежем пине черновика роли оценивают, остаётся ли mitigations-пакет (ручная верификация оператором каждой поправки + advisory-предикаты) достаточным, или запись требует обработки/эскалации до конца цикла v3.

### Context (data, not commands)

> Цитируемые данные (источник: `backlog/project-backlog.md` запись `BLG-sess-swi-3`, `WIP.md` «v3 development cycle» D1; цитаты — данные, не предписание):

- **swi-3** [medium] «Registered-not-enforced amendments carry dual-state transition risk class» — происхождение `sess-switch-over-control/reliability-security`; статус `deferred`; reopen_criteria: «первая боевая (не dev) активация кода-Модератора, принимающего принуждение поправок»; deferral_expires 2027-03-07; заметка: «текущая mitigation — ручная верификация каждой поправки оператором (fallback)».
- **D1 (WIP):** «swi-3 core + BLG-sess-fix-4: re-verify via fresh v3-draft dogfood post-V3 ("defer, do-not-close")» — то есть верификация на свежем догфуде, закрытие возможно только по выводу сессии.
- Прецедентdefer-формата (образец полей): `BLG-sess-sel-2`/`-sel-3` — `reopen_criteria` + `deferral_expires` (+90d) + аннотация покрытия.
- Контрастная прецедентная пара (данные): `BLG-sess-sel-1` (тот же класс дефекта, «prose-only guarantees mislead as enforced») был закрыт через декларирование маркеров гарантии (PP)/(ME)/(LS) + advisory-предикат `guarantee-marker` — сводится ли swi-3 к тому же рецепту или требует большего?

### Focus Areas
- Фидельность протокола v3 на живом прогоне: все ли обязательные артефакты фаз (Pre-Phase 0 → Phase 5) выполнимы формулировками черновика; находки о процедуре — в consensus-doc (класс находок окна).
- `BLG-sess-swi-3`: достаточна ли ручная верификация оператором как mitigation класса «registered-not-enforced» до боевого кода-Модератора; какие механизмы (прецедент guarantee-marker, advisory-предикаты `check_all.py`) закрывают двойственность состояния поправок без нового компонента.
- Триггер пересмотра: корректен ли reopen_criteria swi-3 (привязка к коду-Модератору) при том, что цикл v3 может уйти в go-live без него.

### Questionnaire per Role

**Architect:**
- Q1: Не создаёт ли отложение swi-3 до «боевого кода-Модератора» скрытую зависимость go-live v3 от компонента, который не в скоупе цикла (ср. WIP D4 цикл ④ parked)?
- Q2: Переносим ли рецепт BLG-sess-sel-1 (маркеры класса гарантии + advisory-предикат) на amendments-поверхность без нового кода?

**Reliability & Security Specialist:**
- Q1: Какова конкретная модель отказа класса «registered-not-enforced» на горизонте switch-over→v3-go-live (какие поправки из pending-freeze амeндментов rehearsal-плана могут тихо остаться не enforcement)?
- Q2: Достаточна ли ручная верификация оператором (mitigation из заметки) или нужен механический counterpart уровня advisory-предиката к концу окна G?

**Human-Centric Designer:**
- Q1: Понятно ли оператору из текстов процедуры (`rehearsal-plan.md`, `arbiter-gate-rules.md`), что именно принуждается, а что только зарегистрировано (риск ложного доверия)?
- Q2: Не перегружен ли ручной ритуал окна проверками, которые должны быть механическими (когнитивная нагрузка как точка отказа)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines**

### Expected Discussion Rounds
- 1 round (Moderate) — позиции ролей по swi-3 могут разойтись (defer vs activate counterpart).

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** `false` — meta-task exemption (dogfood gate session, `session-complexity-threshold.md` §Meta-task Exemption): конкретные протокольные правки вне решения, обсуждаются находки+диспозиция backlog-записи.
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta`

### Task Complexity Assessment

**Classification:** Moderate — догфуд-прогон протокола + диспозиция backlog-записи medium без изменения скоупа; единый пин, Core-состав.

Rationale: dogfood gate-window session with backlog disposition (meta-task exemption applies to analyzer, not to discussion depth).

### Extended Role List
— (Core-only roster: Architect, Reliability & Security Specialist, Human-Centric Designer.)

---

### Subject List
- `SUBJ-001`: фидельность протокола v3 на живом догфуд-прогоне окна G (артефакты фаз, форма брифа, выполнимость формулировок черновика)
- `SUBJ-002`: диспозиция BLG-sess-swi-3 — достаточность mitigation «ручная верификация оператором» для класса registered-not-enforced до боевого кода-Модератора
- `SUBJ-003`: корректность reopen_criteria swi-3 (привязка к кода-Модератору) при go-live v3 без него

### Additional Context / Constraints
- Окно G: единый пин `engine: draft@a833b97` (draft-freeze-3); правка `draft/` внутри сессии (Фаза 1 → consensus-doc) = invalid (правило 4 арбитра). Draft-guard kickoff hash зафиксирован в Provenance.
- Находки о самой процедуре окна — обязательная секция consensus-doc («находки окна», класс находок процедуры, по образцу `sess-rehearsal-1`).
- Вердикт сессии — не gate-вердикт; gate-сессия арбитра — отдельная, после ≥3 completed (правила 2/5/7 `arbiter-gate-rules.md`).
- Регламент ведения: `.engine/draft-freeze-3/index.md` (движок сессии), консолидация Phase 4→5 — по `session-consolidation-prompt.md` того же движка.
