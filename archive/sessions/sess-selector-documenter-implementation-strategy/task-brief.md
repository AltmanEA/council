# Session Task Brief

> `MODE: dev-engine` — движок v2.0.0. Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-selector-documenter-implementation-strategy

### Session Goal
Определить: (Q-A) реализовывать ли Селектор в коде сейчас, или сначала проверить его через текущую ИИ-агентную реализацию и собрать эмпирические данные; и (Q-B) стоит ли делать Селектор и Документатор совместно, на общем библиотечном слое работы с документами в проектеном формате (manifest-first, docs/spec+docs/guide, frontmatter, changelogs).

### Focus Areas
- Последовательность реализации: code (machine-enforced гарантии: бюджеты, SHA-256, валидаторы) vs сначала валидация через ИИ-агентов (LLM-policy гарантии, сбор доказательств).
- Общая библиотека формата документов: переиспользование между Селектором и Документатором; границы связности; кто единственный владелец.
- Соответствие принципам: Maximum simplicity, Code over instruction, Evolution stance (детерминистические действия → скрипты), never-gating.
- Риски преждевременного code-переводка vs риски бессрочного «прозаического» состояния без machine-enforcement.
- Operational: стоимость поддержки LLM-фоллбэка vs кода; наблюдаемость; влияние на CI/сборку.

### Subject List
- `SUBJ-001`: Селектор — sequencing решения (код сейчас vs ИИ-валидация сначала).
- `SUBJ-002`: Общая документ-библиотека (manifest/frontmatter/links) как shared layer для Селектора и Документатора.
- `SUBJ-003`: Архитектурное размещение и границы: Supporting Services вне слоёв; единственный владелец формата; coupling Селектор↔Документатор.

### Questionnaire per Role

**Architect:**
- Q1: Создаст ли общая библиотека нездоровую связность между Селектором и Документатором, или это rightful sole-owner форматного слоя?
- Q2: Что станет бутылочным горлышком / точкой раскола при совместной реализации?

**Reliability & Security Specialist:**
- Q1: Какие failure modes остаются открытыми, пока гарантии Селектора — только проза (LLM-policy), а не machine-enforced?
- Q2: Какие риски вносит преждевременный code-слой (ложная уверенность в enforced-гарантиях)?

**Human-Centric Designer:**
- Q1: Поймёт ли оператор/агент, какая гарантия сейчас enforced, а какая — прозаическая?
- Q2: Не перегружает ли разделение «проза vs код» когнитивно при принятии решения?

**Operations Engineer:**
- Q1: Какова стоимость поддержки LLM-фоллбэк-Селектора vs кода в эксплуатации (наблюдаемость, обновление, сборка)?
- Q2: Можно ли эксплуатировать и наблюдать shared-библиотеку без code-Moderator (заморожен)?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines**

### Expected Discussion Rounds
- Complex task: **до 2 раундов** + targeted resolution при необходимости.

## Brief v2 — CA-3 Authoritative Amendments (operator answers, 2026-11-30)
- **A-Q1 (границы/владелец библиотеки):** Новая библиотека **заменит** существующие скрипты работы с документ-форматом (displacement, не конкурирующий слой; соответствует Evolution stance «prefer displacement»).
- **A-Q2 (критерий достаточности):** Для проверки Селектора будет проведено **несколько консилиумов**; работу Селектора оценим по **каналу сторонних находок** (backlog / Phase 5 promotion gate).
- **A-Q3 (контракт/порядок/откат):** Порядок: создаём библиотеку → тестируем → переводим на неё сначала **Селектор**, потом **Документатор** (возможно наоборот) → тестируем → **удаляем старые скрипты**.
- **A-Q4:** DISMISS (исключён из слияния, ничего не правит).

*brief_version: 2 · ca3 trace: `service-agents/ca3-clarify.jsonl` · brief_snapshot_hash @merge: `sha256:5d3e849656ecd9c879b5d1b4976748b606a76b3e7a139363fd112d6b6f1a8474`*

## Analyzer Settings
- **analyzer_enabled:** true
- **enable_clarification_pass:** true
- **ca3_skipped:** false

### Task Complexity Assessment
**Classification:** Complex — C1 (затрагивает семантику planned-architecture / sequencing), C2 (частично необратимое решение о последовательности и shared-слое), C3 (3+ перспектив: sequencing, архитектура/связность, эксплуатация).

Rationale: architecture sequencing decision across Selector+Documenter, shared-library coupling.

### Extended Role List (from analyzer)
- **Operations Engineer**: runtime sustainability, deployment impact, operational cost of LLM fallback vs code enforcement, maintenance burden of shared library.

### Additional Context / Constraints
- Движок Mode A: `.engine/v2-0-0@0229e50`; `draft/` — объект обсуждения, не регламент.
- Selector spec: `docs/spec/selector/index.md` (v0.7.0 draft). Documenter spec: `docs/spec/documenter-service/index.md` (v2.2.0 active).
- Planned architecture: `docs/spec/planned-architecture/index.md` (v0.6.1) — Documenter и Selector = Supporting Services вне цепочки слоёв.
- Идея «shared library» НЕ зафиксирована ни в одной спеке — это проектное предложение на обсуждение.
- Принцип Code over instruction (`planned-architecture` §Overview); Evolution stance (`documenter-service` §Principles): детерминистические действия → скрипты под tools/, скрипты не имеют независимой write-власти.
- never-gating; Maximum simplicity (default = deletion).
