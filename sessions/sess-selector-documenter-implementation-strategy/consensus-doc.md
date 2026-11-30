# Consensus Document — Selector & Documenter Implementation Strategy

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-selector-documenter-implementation-strategy
- **brief_version:** 2 (CA-3: Q1–Q3 merged, Q4 DISMISS)
- **roster:** Core 3 (Architect, Reliability & Security, Human-Centric Designer) + Extended Operations Engineer (analyzer-recommended, operator-accepted)
- **classification:** Complex (C1 planned-architecture semantics; C2 partially irreversible sequencing; C3 3+ perspectives)
- **protocol:** CA-3 ran (6 signals → 4 questions, 3 answered, 1 dismissed); 1 discussion round; 4 roles

## Session Goal
Определить: (Q-A) реализовывать ли Селектор в коде сейчас или сначала проверить через ИИ-агентную реализацию; (Q-B) делать ли Селектор и Документатор совместно на общем библиотечном слое работы с документ-форматом.

## Decision

**Q-A — Селектор: СНАЧАЛА валидация через ИИ-агентов, код ОТЛОЖЕН.**
Текущая ИИ-агентная реализация (skill + subagent + python Layer-2 core) остаётся рабочей моделью. Кодификация machine-enforced гарантий (бюджеты, SHA-256, валидаторы) откладывается до сбора доказательств и до появления потребителя (code-Moderator).

**Q-B — Общая библиотека: НЕ сейчас и НЕ ко-имплементация.**
Библиотека документ-формата — возможный будущий шаг, а не приоритет первого цикла. Разрешение противоречия с операторским A-Q3 (см. §Central Conflict): проектирование **спеки интерфейса** (read-side primitives, дёшево) допустимо сейчас, но **код-реализация смещается за валидационные консилиумы**. Ко-имплементация Селектора и Документатора запрещена: миграция последовательная, по одному потребителю за раз, каждый перенос со своим Approval Card и одним коммитом.

**Операторский A-Q3 сохранён по сути** (общий модуль предшествует миграции, удаление старых скриптов в конце), **но фаза «build library» (код) перенесена после валидации.**

### Central Conflict — разрешение (конвергенция 4/4)
Операторский A-Q3 описывает *порядок реализации*; A-Q2 описывает *валидацию*. Это два независимых слота. Рекомендовать перестановку легитимно: A-Q3 — архитектурный выбор (implementation plan), а не утверждение о фактах; оператор авторитетен в фактах, но **Maximum simplicity** («default=deletion», эволюция от малого) — нормативный ограничитель на все проектные решения, в том числе на план оператора; и оператор явно вынес порядок на обсуждение. Создание абстракции до доказательства необходимости нарушает сам принцип, на который ссылается оператор. Evolution stance предписывает displacement по фактам, не по плану.

### Принятый план (4 шага, консенсус ролей)
1. **Валидационный слот:** ≥3 консилиума с текущим Layer-2 Селектором через fallback; evidence (token-cost, качество фактов, аномалии) → backlog (`BLG-sess-selector-evidence`).
2. **Спека библиотеки (интерфейс, без кода):** read-side primitives (`manifest_parser`, `frontmatter_accessor`, `source_reader`), versioned API, граница: библиотека знает `path/version/frontmatter`, НЕ знает «что ищет Селектор» и «что пишет Документатор». Write-side вне зоны библиотеки.
3. **Реализация библиотеки + изолированные тесты** — только после evidence, оправдывающего код.
4. **Миграция:** Селектор → тест → Документатор → тест → **удаление старых скриптов** (порядок A-Q3; удаление только после миграции ОБОИХ + операторский approve).

## Subjects with Outcomes

| Subject | Outcome |
|---------|---------|
| SUBJ-001 (Селектор: sequencing code vs валидация) | **Согласовано:** валидация первой, код отложен. Критерий остановки валидации принят. |
| SUBJ-002 (общая документ-библиотека) | **Согласовано:** не сейчас; spec-first (read-side), код после evidence; не ко-имплементировать. |
| SUBJ-003 (размещение/связность/удаление) | **Согласовано:** Supporting Services вне слоёв подтверждён; удаление — phase-gated (после обоих потребителей) + compat-matrix grep. |

## Critical stopping criterion for Selector validation (конвергенция)
Переход к коду оправдан, когда за ≥3 валидационных консилиума:
- ни одного инцидента класса `fabricated fact` / `wrong source attributed` (критич.) на выходе Селектора;
- нет unresolved находок уровня medium+ в backlog за последние 2 сессии;
- третий консилиум — stress-test (deep queries, reveal_code) для диапазона стоимости.
Счётчик «3» принят единогласно (Operations первоначально «≥2», уступил: 2 недостаточно для оценки variance между контекстами консилиумов).

## Task Findings (consolidated)

- **[critical] SUBJ-001 (Reliability, HCD, Operations — 3-way convergence)** Пока гарантии Селектора — проза (fallback без shell), возникают три конкретных отказа: (а) ложная уверенность в «enforced» (агент видит форму v2 с `integrity{}`/`sources[]` SHA-256 и заявляет enforcement, которого машина не проверяла); (б) неконтролируемый budget overrun (>8K токенов / >40 файлов) с неограниченным token-cost при серии консилиумов и нулевой телеметрией; (в) дрейф манифеста между `discover()` и чтением незамеченным. Remediation: defer code + BLG-кандидат контракта + маркеры гарантий + телеметрия (см. action items).
- **[high] SUBJ-001 (Operations)** Machine-enforced гарантии без вызывателя = sunk cost: без code-Moderator ни один модуль не вызывает код-Селектор; ROI активуется только при появлении runtime-вызывателя. Отсрочка доминирует до этого момента независимо от срока Модератора.
- **[high] SUBJ-002 (Architect, Reliability, HCD — convergence)** Преждевременная общая библиотека = over-engineering + единый домен отказа для двух write-critical утилит (defect парсера ломает обе сразу; при замороженном Модераторе обнаружение — только ручная проверка + `check_all.py` (never-gating)). Абстрагировать ФОРМАТ, не поведение; n×m рост сложности. Remediation: defer + spec-first узкий контракт + изолированный test suite.
- **[medium] SUBJ-003 (Reliability, Operations)** Удаление старых скриптов (`gen_manifest.py`, `docmeta.py`, `classify_bump.py`, `bump_version.py`) несёт неявное знание: внешние/CI/backport-потребители ломаются тихо; single-commit revert при смешанном tools/+docs/ коммите требует ручной триажи. Remediation: phase-gated deletion + compat-matrix grep (`fallback/`, `.engine/`, внешние пайплайны) перед каждым удалением + explicit `verify:`-секция в commit message.
- **[medium] SUBJ-003 (HCD)** Оператор путает Документатор (skill + машино-детерминированные tools) и Селектор (skill + LLM-проза); общий слой стирает различие → ошибка доверия (к Селектору применяют стандарты проверяемости Документатора). Remediation: «Guarantees matrix» в одной секции спеки Селектора + явные маркеры гарантий.
- **[medium] SUBJ-002 (Operations)** Shared library удваивает бремя дистрибуции council-dist (installer/updater, version-lock, import-path, v2 backport). Remediation: уточнить ship-область (dist vs dev-only); если библиотека >50 LOC — подпакет `tools/lib/` + ship-only-if-importable dry-run в install.sh.

## Project-Wide Findings (операторский глагол 2026-11-30: `APPROVE: 1 2 · DISMISS: 3`)

- [x] BLG-sess-sel-1 · [critical] · Маркировка machine-enforced vs прозаических гарантий как проектный паттерн · why: Селектор не один; любая prose-promise без потребителя кода вводит в заблуждение · APPROVE
- [x] BLG-sess-sel-2 · [high] · Принцип «гарантия без вызывателя = sunk cost; не кодить до появления runtime-потребителя» · why: переиспользуется при code-Moderator и других Supporting Services · APPROVE
- [ ] (dismissed) [medium] · Отклонение Консилиума от операторского *порядка реализации* легитимно при конфликте с Maximum simplicity (план ≠ факт) · why: процедурный прецедент для всех будущих окон · DISMISS

## Role Reservations (tied to subjects)

- **Reliability & Security** — retains SUBJ-001 critical (prose-guarantee false-enforcement). Status: concerns. Условие: код-Селектор не начинать до BLG-фиксации контракта machine-enforced гарантий и гарантий, что fallback явно документирован как «works *without* enforcement».
- **Architect** — SUBJ-001 critical снижен до high после spec-split. Status: concerns. Открыто: контракт SHA-256 audit-модуля (TBD, внутренняя подзадача библиотеки, не публичный API); versioned API complexity для draft-level Селектора.
- **Human-Centric Designer** — Status: agree с поправкой (библиотека после валидации). Настаивает: маркеры гарантий в текущей спеке/скилле (без кода), формальный критерий остановки, Guarantees matrix.
- **Operations Engineer** — Status: agree. Условие: телеметрия счётчиков сразу в fallback-wrapper; не удалять скрипты до миграции обоих потребителей.

## Open Questions (non-material — не меняют позиции; идут в fix-plan/BLG)
- Контракт SHA-256 audit (вход/выход/хранение) → в BLG «contract for non-fallback runtime».
- Библиотека — public API или internal-only для tools/ → решается на фазе спеки библиотеки (шаг 2).
- Срок/план code-Moderator → операторский вводный; не material (defer доминирует независимо).

## Critical findings downgraded for invalid justification
— None. Все критические находки называют конкретный failure mode + subject (SUBJ-001: budget overrun + manifest drift + epistemic gap).

## Escalations
— None. No blocked-escalation; all stances support; consensus = conditionally resolved (2 concerns, no blocks).

## Clarification Round (Phase 5 extension)
Не требуется: material_questions нет — открытые вопросы либо решены в сессии (число консилиумов = 3), либо отложены в BLG (SHA-256 контракт), либо не меняют позицию (срок Модератора). `learning_complete: true` по исчерпанию уточнений.

## Action Items

| # | Action | Owner | scope |
|---|--------|-------|-------|
| A1 | Провести ≥3 валидационных консилиума Селектора; evidence → `BLG-sess-selector-evidence`; строгий stopping criterion (§ выше) | оператор | task |
| A2 | Немедленно добавить телеметрия-счётчики в fallback skill wrapper Селектора: `tokens_used`, `files_read`, `audits_written`, `manifest_sha256_verified` | implementation | task |
| A3 | Добавить в спеку/скилл Селектора маркеры гарантий `[MACHINE ENFORCED]/[PROSE POLICY]/[LLM SELF-MONITORED]` + секцию «Guarantees matrix» (через Документатор) | Documenter | task |
| A4 | Зарегистрировать BLG-кандидат: контракт machine-enforced гарантий для non-fallback runtime (Layer-2 adapter code) | оператор (extract tool) | task |
| A5 | Спека библиотеки (read-side интерфейс, versioned API, граница format-only) — проект, БЕЗ кода, до evidence | Documenter+Architect | task |
| A6 | Реализация библиотеки только после evidence, оправдывающего код; изолированный `tests/test_document_format_lib.py` | implementation | task |
| A7 | Phase-gated deletion: не удалять старые скрипты до миграции обоих потребителей; compat-matrix grep перед удалением; `verify:` в commit | implementation | task |
| A8 | Уточнить ship-область библиотеки (dist vs dev-only); если >50 LOC — `tools/lib/` + ship-only-if-importable в install.sh | implementation | task |

### Project-wide Action Items (APPROVE 1, 2; promote-gate write-path)

- [ ] A9 · Маркировать machine-enforced vs прозаические гарантии как проектный паттерн · `scope: project · origin: sess-selector-documenter-implementation-strategy/reliability-security · review: review-reliability · subjects: SUBJ-001 · severity: critical · summary: Prose-only guarantees mislead as enforced; mark machine vs prose · impact: agents/users trust unverified enforcement claims · hash: sha256:09c566218028909c3e5dbbe26bf868ad5980e4367b16dc87c09aa591f9a18632`
- [ ] A10 · Гарантия без вызывателя = sunk cost; не кодить до появления runtime-потребителя · `scope: project · origin: sess-selector-documenter-implementation-strategy/operations-engineer · review: review-operations · subjects: SUBJ-001 · severity: high · summary: Enforced guarantee without a code caller is sunk cost; defer until consumer · impact: premature code wastes effort before runtime consumer · hash: sha256:b93d4e2d3800c301c3f92c4fcedc8dfd7c04f57f3fb0f28f7c937feb587fb9b4`

## Backlog Visibility
Новые project-wide находки сессии: `BLG-sess-sel-1` (critical, open), `BLG-sess-sel-2` (high, open). Разрешено с прошлого окна: — (нет). Прочие активные: BLG-sess-doc-2/3/7 (open), BLG-sess-doc-8 (deferred), BLG-sess-fix-1..6 (open), BLG-sess-swi-1/2/3 (open).

*Promotion gate: 3 marks received, 2 retained (1 dismissed per operator verb `APPROVE: 1 2 · DISMISS: 3`).*
