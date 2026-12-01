# Consensus Document

## Consolidation Progress
- Step 0 Inventory: ✓ expected 3, received 3 (Architect, RelSec, HCD); Operations Engineer not activated (analyzer advisory, operator accepted)
- Step 1 Normalize: ✓ 16 rows from 3 roles
- Step 2 Dedup: ✓ 11 merged, 1 conflict (RelSec round-1 downgrade — resolved in targeted resolution)
- Step 3 Consensus: ✓ conditionally resolved
- Step 4a Analysis: ✓
- Step 4b Determination: ✓
- Step 4c Draft: ✓ main body < 300

## Session Provenance
- worktree-path: /home/pn/projects/council-dev
- mode: dev-engine
- engine: v2.0.0@0229e50
- arbiter: n/a (не gate-окно)
- session: sess-v3-r1-skeleton-fix

## Decision
Проект change-коммита в `draft/` (diff-уровень, см. §Change Proposal) принят всеми ролями с записанными резервациями: канонические COPY-ME сниппеты MODE/pin в обоих скелетах, компактный фазовый артефактный перечень с reservations атомарности (inline-комментарии, Q1=B), секция `## Session Provenance` в consensus-doc скелете; без нового канон-файла; R-1 остаётся pending-freeze.

## Rationale
- Convergent (3/3): `**mode:**` lowercase + отсутствие copyable MODE/pin сниппетов в обоих скелетах — прямой механизм BLG-sess-swi-2 (`mode: bug` прецедент, ADJUDICATION-1 precondition 1 дословно называет «строчная `mode:` без значения-префикса» примером form-gap). [SUBJ-001]
- Convergent (3/3, после targeted resolution): consensus-doc skeleton не имеет provenance-шапки, а rule 2 требует два пина в шапке consensus-doc ⇒ структурный дефект скелета, не халатность оператора. [SUBJ-003]
- Convergent (3/3): новый канон-файл с `<!-- include -->` нежизнеспособен — `gen_engine.sh` копирует `draft/` verbatim, include не раскрывается; сниппеты самодостаточны в каждом скелете с prose-правилом синхронности. [SUBJ-001]
- Convergent (3/3): A4 — скелет строго копирует текущий канон rule 2 (`dev-dogfood/...`); R-1 остаётся pending-freeze. [SUBJ-003]
- Convergent (2/1, HCD+RelSec против `<details>`): скрытые секции = audit hazard для арбитра; всё всегда видимо. [SUBJ-002]

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 | Agreed | COPY-ME блоки в обоих скелетах; канонический `MODE:` регистр; пример-значения + inline форматные пометки (A5); самодостаточность, без include |
| SUBJ-002 | Agreed | единый перечень Mandatory/Conditional (A1) + slot-reservations inline-комментариями на границах шагов (A2, Q1=B); резервация RelSec по hash-check снята (Q2=да в R1) |
| SUBJ-003 | Agreed | R-1 → pending-freeze без изменений; `## Session Provenance` в consensus-doc скелете |

## Conflicts & Disagreements
- SUBJ-001/003 (раунд 1): RelSec понизил SUBJ-001 до LOW и объявил SUBJ-003 «operator responsibility» — против verbatim текста ADJUDICATION-1 cond.1 и rule 2. Targeted resolution: REVISE — SUBJ-001 восстановлен до HIGH, SUBJ-003 поднят до MEDIUM (structural omission). Конфликт закрыт фактической проверкой.
- SUBJ-001 notation: Architect (канон-файл+include) против HCD/RelSec (самодостаточные COPY-ME) — разрешено в пользу последних (факт verbatim-копирования gen_engine.sh).

## Reservations
- **Architect:** SUBJ-002 — условно принимаю per-phase split без отдельного перечня conditional-артефактов в ранней позиции; финально принял Mandatory/Conditional разбиение RelSec. Линейный бюджет ≤20 на все добавления consolidation-prompt считаю натянутым; допускаю ≤22 без потери читаемости.
- **RelSec:** pin-notation остаётся prose-примером (regex-валидация — скоуп R2/тулинга, не R1); hash-check пина против `.engine/` — candidate для R2.
- **HCD:** итоговый бюджет — инвентарь ≤10 строк, слоты ≤6, provenance-шапка ≤7; при превышении — сокращать прозу Anti-Patterns, не таблицу.

## Open Questions
— None — (обе разрешены Post-Council Clarification Round: Q1=B, Q2=да в R1)

## Material Questions (per role)
- Architect: [0] (слот-notation — из его OQ3)
- RelSec: [0] (hash-check OQ-1)
- Human-Centric Designer: [0] (entries >8 fallback-формат — закрыт консенсусом enumerated-list fallback)

## Change Proposal (diff-уровень; результат сессии, исполняется отдельным утверждённым коммитом)

### D1. `draft/session-task-brief-template.md`
1. **L19** `**mode:**` → каноническая форма (правит form-gap ADJUDICATION-1 cond.1):
   ```
   - **MODE:** dev-dogfood/v3@9662fb7 <!-- канон rule 2: <режим>/<версия>@<pin>; dev-engine сессии: MODE: dev-engine; никогда голый алиас -->
   ```
2. **После блока Provenance** — COPY-ME блок (пример-значения A5, форматные пометки):
   ```
   <!-- COPY-ME — шапка gate/dogfood сессии (копировать дословно, затем заменить значения):
   MODE: dev-dogfood/v3@9662fb7
   engine: draft@9662fb7
   arbiter: v0.6.1@3d29792
   pin: draft-freeze-1
   purpose: rehearsal — not a switch-over gate   (только репетиционные окна; иначе строку убрать)
   -->
   <!-- Значения: sha из `git rev-parse --short <tag>` (7+ hex); engine=draft@<sha>; arbiter=<semver>@<sha>; алиасы запрещены. Отсутствие артефакта или пина ⇒ non-countable (rule 2). -->
   <!-- (Q2-R1) Перед вставкой сверьте <sha> с именем каталога .engine/<sha>, из которого ведётся сессия. -->
   ```
3. Поля `engine:`/`arbiter:` Provenance — пример-формат вместо длинного описания в скобках (ссылочная форма сохраняется).

### D2. `draft/session-consolidation-prompt.md`
1. **Перед Step 0** — секция `## Phase Artifact Inventory (binding)`: Mandatory таблица 5 строк (`Artifact | Created at (exit) | Consumed at (entry)`: review-analyzer.json/.md; task-brief.md; review-<role>.md; discussion-round-N.md; consensus-doc.md) + одна строка Conditional (ca3-clarify.jsonl при проходе CA-3, иначе `ca3_skipped: true` в брифе; brief-archive/vN.md при amendment; dedup-candidates.md при дедуп-срабатывании).
2. **На границах шагов** — slot-reservations (A2; reservation-only, R2 популяризирует):
   `<!-- ATOMICITY-SLOT: Pre-Phase 0 → CA-3 | reserved (R2: WAL+rename) -->` и т.д. по переходам.
3. **Consensus-doc skeleton (Step 4), после `# Consensus Document`** — `## Session Provenance` (COPY-ME, 5 полей как в D1.2; gate-обязательны по rule 2).
4. **Anti-Patterns** — одна строка: не печатать MODE/pin вручную — только из COPY-ME (ручная форма = form-gap, ADJUDICATION-1).
5. Бюджет: ≤22 строк net на все D2-добавления (HCD/Architect резервация).

### D3. Правило синхронности (prose, в обоих файлах односоставный текст COPY-ME)
Единый канонический блок текста в обоих скелетах; будущие расширения (R-1) — правка обоих файлов одним коммитом. Новый файл-канон НЕ создаётся (gen_engine.sh verbatim; include не раскрывается; 2/3 против).

### D4. commit-message note (R1→R2 мост)
«Slots are reservation-only; R2 SHALL populate WAL/rename; R1 does NOT specify fsync ordering or crash-resume semantics (BLG-sess-swi-1).»

### Не входит
`../council/fallback/`, `.engine/`, `tools/` — без изменений. R-1 (rehearsal-plan.md) — без изменений. Приёмка коммита: `gen_engine.sh` + `check_engine_sync.py` + engine-links чисты; `check_gate_preflight.py` OK; smoke-consensus по новому скелету даёт каноническую MODE/pin-форму; BLG-sess-swi-2 → `resolved` на operator approve.

## Action Items
- [ ] Исполнить change-коммит `draft/` по D1–D4 после operator approve (responsible: orchestrator; priority: high — precondition R2)
- [ ] Smoke-consensus по новому скелету (приёмочный ритуал: копирование COPY-ME → каноническая форма без чтения правил) (ops)
- [ ] R2 (BLG-sess-swi-1) — populate ATOMICITY-SLOT + WAL/rename контракты; рассмотреть hash-check пина (RelSec OQ-1) (project-adjacent, track R2)
- [ ] BLG-sess-swi-2 → `resolved` на approve change-коммита (orchestrator, через extract/backlog write-path)

## Task Findings
- [HIGH] SUBJ-001 (Arch, RelSec, HCD): `**mode:**` + отсутствие copyable сниппетов ⇒ `mode: bug` репро; ADJUDICATION-1 cond.1 дословно про эту форму.
- [HIGH] SUBJ-001 (Arch, RelSec): нет единого источника канона; include-механизм нежизнеспособен (verbatim copy).
- [MEDIUM] SUBJ-002 (Arch, RelSec, HCD): нарративное описание артефактов без структурированного перечня/слотов — нет якоря R2.
- [MEDIUM] SUBJ-002 (RelSec): conditional-артефакты без skip-видимости ⇒ phantom mismatch в Step 0.
- [MEDIUM] SUBJ-003 (RelSec, HCD): consensus-doc skeleton без provenance-шапки ⇒ rule 2 структурно неисполним из скелета.
- [LOW] SUBJ-002 (HCD): рост 236-строчного файла давит working memory — бюджет ≤22 строк.
- [LOW] SUBJ-003 (Arch): R-1 pending-freeze корректен (A4).

## Project-Wide Findings
— None — (0 marks received, 0 retained)

## Post-Council Clarifications
- [x] Q1 (Architect; Reliability & Security Specialist): **RESOLVED — B**: inline-комментарии `<!-- ATOMICITY-SLOT: … -->` на границах шагов; колонка в таблице инвентаря не вводится (см. Clarification Supplement Log).
- [x] Q2 (Reliability & Security Specialist): **RESOLVED — да в R1**: prose-пометка сверки `<sha>` с `.engine/<sha>` включена в COPY-ME (D1.2).

## Escalation References
— None —

## Footer
Active BLG: BLG-sess-swi-1 (open, R2), BLG-sess-swi-2 (open → resolved на approve R1-коммита), BLG-sess-swi-3 (open, D1 deferred). Resolved since previous session: —.

## Downgraded Critical Findings
- RelSec F-N1 (SUBJ-001, CRITICAL→HIGH по итогам targeted resolution): обоснование корректно, но severity HIGH достаточна — failure mode один (form-gap tax), не системный parser-краш. Зафиксировано прозрачности ради.
