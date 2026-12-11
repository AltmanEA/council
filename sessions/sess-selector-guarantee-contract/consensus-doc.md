# Consensus Document — Selector Non-Fallback Guarantee Contract (A4)

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-selector-guarantee-contract
- **brief_version:** 1 (CA-3 не предусматривался: бриф производен от уточнённого родительского консенсуса)
- **roster:** Core 3 (Architect, Reliability & Security, Human-Centric Designer) + Extended Operations Engineer (решение оператора, прецедент родительской сессии)
- **classification:** Moderate (1 discussion round; C1 частично, без C2/C3)
- **protocol:** Phase 2 (4 независимых ревью) → Phase 3 (1 раунд согласования) → Phase 4 (4/4 agree) → Phase 5

## Session Goal
Сформулировать и принять BLG-кандидат (project-wide finding): контракт machine-enforced гарантий Селектора для non-fallback runtime — закрытие action item A4 родительского консенсуса `sess-selector-documenter-implementation-strategy`.

## Decision

**Регистрировать project-wide запись BLG-sess-sel-3** (severity **high**): контракт machine-enforced гарантий Селектора для non-fallback runtime, **consumer-gated** (обязательство активируется при появлении code-Moderator; код адаптера до этого запрещён — наследование BLG-sess-sel-2).

Принятые параметры контракта (для будущего реализатора):

1. **Форма контракта** — набор обязательных полей output-пакета + инварианты (presence/format/range), БЕЗ модульных имён, путей и сигнатур вызова: `facts[]`, `sources[].sha256`, `integrity{}`, audit record с `call_id` + budget counters (`tokens_used`, `files_read`, `audits_written`, `manifest_sha256_verified`).
2. **Граница binding** (form-dependent enforceability): «binds on any Selector runtime invoked as Supporting Service by a code-based Moderator or equivalent programmatic caller; fallback skill invocation is excluded».
3. **SHA-256 minimum viable shape** (SUBJ-003): вход `manifest_sha256` (hex64) pre-condition; выход `sources[].sha256` post-condition на каждый источник; storage policy — декларированная открытая зависимость `deferred_to: code-Moderator` (транспорт аудита резолвится только с Модератором).
4. **Граница с A5**: BLG определяет *что* принуждать (гарантии); спека библиотеки (A5) — *как* устроены read-side примитивы; interface overlap отсутствует; Guarantees matrix — ссылка, не репродукция.
5. **Телеметрия — observational, never coercive**: счётчики A2 не являются доказательством принуждения.
6. **Stagnation clause** (прецедент BLG-sess-fix-4): если code-Moderator materially не запланирован в течение 2 операционных циклов консилиумов — status → `deferred` с пересмотром.

**Отклонено:** unified audit/telemetry schema fallback↔code-path как жёсткое ограничение адаптерного контракта (Reliability R1 [critical]) — понижено до medium-наблюдения и отнесено в фазу интеграции Moderator / A5 (конвергенция 4/4 во Round 2: ops-планирование, не дефект контракта).

## Subjects with Outcomes

| Subject | Outcome |
|---------|---------|
| SUBJ-001 (состав и форма контракта) | **Согласовано:** output-поля + инварианты, consumer-gated, stagnation N=2, severity high. |
| SUBJ-002 (граница Layer-2 adapter code) | **Согласовано:** interface/data-shapes только, без full impl flow; binding sentence исключает fallback. |
| SUBJ-003 (SHA-256 audit-модуль) | **Согласовано:** minimum viable shape (hex64 in/out); storage — декларированная TBD-зависимость `deferred_to: code-Moderator`. |

## Task Findings (consolidated)

- **[high] SUBJ-001 (Operations, Architect — convergence)** Запись без consumer-gated оговорки читается как «build now» — интерпретационный риск класса родительской SUBJ-002: premature coding, over-engineering, реальный sunk cost вопреки sel-2. Remediation: оговорка + stagnation clause N=2.
- **[high] SUBJ-001 (HCD, Reliability)** `summary ≤80` не самодостаточен; исполнимое ядро — в annotation (checklist: `[budget clamp] [SHA-256 verify] [validators postcondition] [telemetry emit]`, stopping criterion verbatim, consumer-gated прозаической фразой — паттерн prose-annotation fix-4, без новых YAML-ключей).
- **[medium] SUBJ-002 (Architect, Reliability)** Пересечение с A5 даёт dual-owner interface drift; Remediation: boundary sentence *что vs как* + reference pattern к Guarantees matrix.
- **[medium] SUBJ-003 (Reliability → консенсус R2)** Тотальный TBD по SHA-256 = скрытая зависимость и «хэши разных представлений молча проходят»; Remediation: minimum viable shape сейчас, storage lifecycle — декларированный deferred.
- **[medium] SUBJ-001 (Reliability, понижено R2)** Миграционное окно fallback↔code: несопоставимые схемы аудита; снято с контракта, передано в фазу интеграции Moderator (ops-планирование).
- **[low] SUBJ-001 (Operations)** Узкий margin валидации ≤80/≤60 vs разграничение scope — риск underspecified записи; Remediation: dry-run дедуп+валидация перед submit (исполнено: max overlap 0.25 vs BLG-sess-sel-2, validation OK).

## Project-Wide Findings (операторский глагол 2026-11-30: `APPROVE: 1`)

- [x] BLG-sess-sel-3 · [high] · Selector adapter needs binding output-shape guarantee contract, consumer-gated · why: future adapter drift or premature coding before consumer · APPROVE

## Role Reservations (tied to subjects)

- **Architect** — agree; open: shape moderator-вызова (event/MCP/RPC) остаётся за фазой интеграции; form-switching запрет — prose-политика спеки, не BLG.
- **Reliability & Security** — agree (после R2); Parent-session условие SUBJ-001 закрыто: контракт зафиксирован в backlog (данная запись), fallback документирован как работающий без принуждения (Guarantees matrix A3).
- **Human-Centric Designer** — agree; условие: annotation как носитель исполнимого ядра (4-строки core checklist + stopping criterion verbatim) — включено в write-path шаг 1.
- **Operations Engineer** — agree; условие: stagnation N=2 + consumer-gated формулировка — включены в Decision 1/6.

## Open Questions (non-material)
- Event/schema доставки аудита non-fallback runtime — фаза интеграции Moderator (не меняет запись).
- Weighting стресс-консилиума с reveal_code=True в stopping criterion evidence — вопрос к A1-валидации, не к контракту.
- A5-примитивы и гарантийный слой — резолвится на фазе спеки A5.

## Critical findings downgraded for invalid justification
- Reliability [critical] SUBJ-001 (unified audit schema) → medium по итогам Round 2: failure mode отнесён к ops-планированию миграции, не к дефекту контракта; автор согласился (retract).

## Escalations
— None. Консенсус: 4/4 agree, без блоков.

## Clarification Round (Phase 5 extension)
Не требуется: material_questions нет — все открытые вопросы отнесены к фазам (Moderator-интеграция, A1, A5) и не меняют позицию ролей.

## Action Items

| # | Action | Owner | scope |
|---|--------|-------|-------|
| B1 | Зарегистрировать запись через `tools/extract_project_findings.py` + annotation (core checklist, stopping criterion verbatim, consumer-gated фраза, stagnation N=2, SHA-256 storage deferred) в том же атомарном коммите | оператор-одобренный оркестратор | task |
| B2 | Обновить WIP.md: A4 → [x] | оркестратор | task |
| B3 | A1-валидационные консилиумы учитывают weighting reveal_code-консилиума при подсчёте evidence | оператор | task |

- [x] B1 · Контракт machine-enforced гарантий Селектора для non-fallback runtime · `scope: project · origin: sess-selector-guarantee-contract/reliability-security · review: review-reliability · subjects: SUBJ-001,SUBJ-002,SUBJ-003 · severity: high · summary: Selector adapter needs binding output-shape guarantee contract, consumer-gated · impact: future adapter drift or premature coding before consumer · hash: sha256:ace381683b09f19d4568b6daf40daf1941e49c84eff012769db5963b2a3d3bc8` (зарегистрировано как BLG-sess-sel-3)

## Backlog Visibility
Новая project-wide находка: `BLG-sess-sel-3` (high, open — зарегистрирована через extract tool, approve оператора). Разрешено с прошлого окна: — (нет). Прочие активные: BLG-sess-fix-1/2/4/5/6/7 (open), BLG-sess-swi-1/2/3 (open), BLG-sess-sel-1 (critical, open; A3-маркировка выполнена, закрытие — за оператором), BLG-sess-sel-2 (high, open).

*Promotion gate: 1 mark received, 1 retained (operator verb `APPROVE: 1`).*
