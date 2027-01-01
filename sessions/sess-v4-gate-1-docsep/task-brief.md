# Session Task Brief — sess-v4-gate-1-docsep

PRE-FLIGHT · sess-v4-gate-1-docsep · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier — class states the call path in scope
(orchestrator ritual, 2026-12-21: gen_engine.sh draft-freeze-4 --path draft/ OK · check_engine_sync --ref draft-freeze-4 OK (1759b5ba) · engine index.md present · check_gate_preflight OK · draft-guard kickoff b31ab46abe45685d)

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v4@1759b5ba
- **engine:** draft@1759b5ba
- **arbiter:** v3.0.0@3b7ea06
- **pin:** draft-freeze-4
- **draft-guard-kickoff-hash:** b31ab46abe45685d
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании (известность термину определяет модель по контексту); в конце вывода — блок «Термины, впервые упомянутые в этом отзыве» (≤8 строк, однострочные русские пояснения); норма — `docs/spec/documentation-rules/index.md` §6.1

### Session Goal
Проверить содержательную согласованность черновика v4 (`draft/index.md` 3.2.0-draft + хелперы) после пачки `1759b5b` (перенос принципов D1–D7 разделения документов хоста в устав): не противоречат ли новые секции остальному тексту, разрешимы ли cross-ссылки, выполним ли черновик «на себе» (ни одна сессия окна не должна сорваться по причине противоречия в самом черновике) — БЕЗ правок `draft/` (заморожен на пине), findings только как вход арбитру.

### Focus Areas
- [F1] Секция `draft/index.md` §Host Deployment: Document Separation (принципы 1–7, консенсус `sess-v4-docsep`): внутренняя согласованность принципов между собой (path-primacy vs генераторные маркеры vs манифесты; single container vs managed-блоки в корне хоста; sole-writer установщика vs оркестраторские ритуалы) и с остальным текстом черновика (Operator Tooling, Session workspace convention, Durable write contract).
- [F2] Разрешимость ссылок: cross-ссылки новой секции и хелперов (`koda-execution-mode.md`, `session-complexity-threshold.md`, `session-consolidation-prompt.md`, `session-task-brief-template.md`) по конвенции `documentation-rules` §7.9 (sibling-имена + `docs/spec/…` от корня репо); есть ли висячие/двусмысленные ссылки, появившиеся с пачкой `1759b5b`.
- [F3] Выполнимость черновика на себе: может ли fallback-сессия провести протокол по тексту 3.2.0-draft без внешней импровизации (фазы 1–5, Pre-Phase 0 analyzer, CA-3, Phase 5 Extensions, Starter Ritual); где текст требует действий, не описанных в самом черновике.
- [F4] Совместимость баннеров/режимов: шапка-баннер «ЧЕРНОВИК v4», `MODE: dev-dogfood/v4@<pin>`, остатки v3-текста (например, упоминания плагина `~/projects/human-helper` в §Operator Tooling против состояния 2026-12-20: репозиторий удалён) — дефекты содержания, требующие пачки после окна (НЕ править сейчас).

### Questionnaire per Role

**Architect:**
- Q1: По F1: образуют ли принципы D1–D7 непротиворечивую модель разделения (классы, контейнер, манифесты, роутер)? Где два принципа предписывают разное одному артефакту?
- Q2: По F3: выдерживает ли черновик собственный цикл разработки (draft → freeze → окно → switch-over), описанный в AGENTS.md §1.8 и опирающийся на ссылки из черновика?

**Reliability & Security Specialist:**
- Q1: По F1/F3: где модель разделения оставляет вектор «Council-документ прочитан агентом хоста как инструкция» или «хост-файл правится как council-артефакт» невзаимно закрытым (напоминает инцидент с симлинком плагина 2026-12-04)?
- Q2: По F2: какие висячие ссылки способны провалить gate-префлайт следующего окна, и почему префлайт их сегодня не поймал (или поймал)?

**Human-Centric Designer:**
- Q1: По F4/F1: поймёт ли оператор-новичок из текста черновика, где проходит граница council/хост, без чтения consensus-doc `sess-v4-docsep`? Где нужен указатель по пути, а где текст избыточен?
- Q2: По F3: какие формулировки черновика заставят оркестратора импровизировать (двусмысленные глаголы, неопределённый агент действия)?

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

- **analyzer_enabled:** `false` (meta-task exemption — dogfood gate-сессия по регламенту, `session-complexity-threshold.md` §Meta-task Exemption; ролей не меняем)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — dogfood gate-сессия (meta-task exemption, `session-complexity-threshold.md` §Meta-task Exemption; прецедент сессий окна G цикла v3).

### Task Complexity Assessment

**Classification:** Moderate — 1 раунд обсуждения. Rationale: кросс-секционная сверка одного регламентного документа с четырьмя хелперами, без изменений.

### Extended Role List
(пусто — base set Core)

---

### Subject List
- `SUBJ-001`: секция `draft/index.md` §Host Deployment: Document Separation (принципы 1–7)
- `SUBJ-002`: согласованность черновика `draft/index.md` (3.2.0-draft) с хелперами `draft/`
- `SUBJ-003`: выполнимость черновика на себе (полный цикл фаз 1–5 + ритуалы по тексту 3.2.0-draft)
- `SUBJ-004`: cross-ссылки и конвенция §7.9 (sibling/spec-формы) в затронутых пачкой `1759b5b` файлах

### Additional Context / Constraints
- Черновик заморожен на пине `draft-freeze-4 @ 1759b5ba327db6ce84bb3c0ac5f4d6f1ecc8aeb0`; любые правки `draft/` запрещены до конца окна (правила 3/4 `arbiter-gate-rules.md`). Находки-кандидаты на правку фиксируются как findings/action items, не как edits.
- Движок сессии: `.engine/draft-freeze-4/` (материализован `bash tools/gen_engine.sh draft-freeze-4 --path draft/`).
- Это сессия 1 из 3 gate-окна G цикла v4 (единый пин). Операционный регламент (`../council/fallback/`) — только справочник, не объект.
- Режим: оркестратор — резервный модератор (fallback-Moderator, Phase 4 по тексту движка); вердикт засчитывания — за арбитром (`arbiter-gate-rules.md` правило 9).
