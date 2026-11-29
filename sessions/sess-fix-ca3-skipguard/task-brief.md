# Session Task Brief — Fix-list L28: CA-3 skip-guard trusts orchestrator classification (BLG-sess-doc-1, high)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-1
- **pin:** n/a (fix-design council, not a gate window)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L28 (BLG-sess-doc-1, high, run 1):
страж пропуска CA-3 доверяет классификации оркестратора — обязательный
уточняющий раунд (Hybrid Grill) можно молча пропустить (так и случилось в
невалидной v1-сессии). Предложение находки: валидация полей брифа перед
Phase 1. Консилиум разрешает неоднозначные вопросы (Ambiguities A–E ниже)
и утверждает итоговый changeset proposal. Лендинг — через операторское
step-(5) approve и Документатора (§2 write rule), один атомарный коммит.

## Background (verified at HEAD aad707c, 2026-11-29 — claim-vs-truth сверено оркестратором)

Механизм пропуска CA-3 существует и в draft/, и в спеках, и решение
принимает **оркестратор по самооценке**, без внешней проверки:

1. **`draft/index.md` §Clarification Pass — Hybrid Grill (CA-3) L133–136:**
   pass идёт только при `enable_clarification_pass: true` (default false);
   **Skip guard:** «Simple (all D1–D4 green) and meta tasks skip the entire
   pass unconditionally (session economy, `protocol-core` §Service Agents)».
2. **`draft/session-task-brief-template.md` L71–83:** поля `analyzer_enabled`
   (`true|false|auto`) и `enable_clarification_pass` (`true|false`), плюс
   чеклист «Task Complexity Assessment» D1–D4 (галочки YES/NO заполняет
   оркестратор вручную) и «Meta-task Exemption» L94–96 (оператор ставит
   `analyzer_enabled: false` для meta-задач).
3. **`docs/spec/protocol-core/index.md`** L118 (Session economy: Simple all
   D1–D4 green + meta skip CA-1/2/3) и L157 (Pre-Phase 0: Simple/meta → CA-3
   skipped even when flag set). Это **проза fallback**, где она и есть
   реализация.
4. **`docs/spec/service-contract/index.md`** L200–201: `clari_pass_skipped`
   (boolean) + `skip_reason` (enum `synthesis_failed|llm_timeout|
   prompt_violation`). **Нет значения/поля для «skip по economy guard»** —
   контракт описывает только skip от отказа синтеза, не плановый skip.
5. **`docs/spec/execution-runtime/index.md`** L41 (Clarification gate),
   L62 (artifact assembly), L134 (fallback mode EXEMPT от SessionManifest —
   код-валидации нет).

Дефект: в fallback-режиме нет механической проверки того, что «Simple /
meta»skip действительно обоснован (чеклист D1–D4 мог не заполняться,
«meta» — субъективно). Оркестратор может пропустить обязательный CA-3,
не оставив ни следов, ни повода для сигнала. Это тот же класс, что
silent-routing (L17): тихий сбой не отслеживается.

**Пересечение с уже зарегистрированным BLG-sess-fix-4** (`brief-header-sanity`
advisory в check_all.py, medium, origin sess-fix-brief-provenance/ops): та же
поверхность — механическая сверка шапки/полей task-brief. Риск дублирования
механизма.

**Прецеденты серии (обязаны соблюдаться):**
- **never-gating / verify-and-signal** (L17 silent-routing, L18 engine-links):
  новый детект — advisory в `check_all.py`, потолок medium, никогда не
  блокирует; блокирующий pre-gate остаётся отдельным BLG-sess-doc-4.
- **Maximum simplicity**; **Commit audit as primary error control**; sole-owner
  текста (без четырёхкратного дублирования доктрины); v1/master frozen
  (`premise-shift: none` ожидается — CA-3/economy guard в v1 absent).
- Облегчённый протокол (4 Core роли, 1 раунд, без analyzer/CA-3) — прецедент
  #4–#6 серии.

## Ambiguities (консилиум обязан разрешить)
- **A. Объект валидации.** Что механически проверяется: (i) наличие и
  заполненность D1–D4 чеклиста + явного skip-обоснования в брифе, (ii)
  пересчёт классификации по метрикам (НО D2-критерий «строки» сам под
  ре-дизайном L32 — не закрепить ли устаревший критерий?), (iii) требование
  явного операторского skip-акта, (iv) только согласованность полей
  (`enable_clarification_pass` vs факт наличия `ca3-clarify.jsonl` / skip-флагов)?
- **B. Гейтинг vs advisory.** Advisory-группа в check_all (never-gating,
  потолок medium) — или где-то всё же блокирующий pre-Phase-1 валидатор?
  (прецедент: блокирующий остаётся на gate / BLG-sess-doc-4)
- **C. Консолидация с BLG-sess-fix-4.** Один механизм проверки бриф-шапки
  (включая CA-3-guard поля) или два отдельных правила?
- **D. Слой.** draft/ (проза = реализация) vs спеки (protocol-core/service-contract
  economy-guard gap: у `clari_pass_skipped` нет skip-reason для планового
  economy-skip) vs инструмент. Что правим, где sole-owner.
- **E. «Trust at brief level».** Нужен ли affirmatивный skip-акт оператора
  (явная строка в брифе: «CA-3 skipped: <reason>»), вместо доверия
  классификации оркестратора?

## Focus Areas
- Механически проверяемый инвариант: «если бриф НЕ помечен Simple-all-green
  / meta ИЛИ skip не обоснован явной строкой — отсутствие CA3-артефактов
  = advisory signal». Формулировка guard'а.
- Разрешение A–E с явным голосованием по каждой.
- Согласованность с `service-contract` `clari_pass_skipped`/`skip_reason`
  (нужен ли новый enum-значимый skip-reason для economy-skip, или skip-guard
  не является `clari_pass_skipped`).
- Не задеть ре-дизайн D2 (L32): фикс не должен закреплять числовой D2.
- Состав changeset, newly-red=0, bump-уровни, prose-контракты (§1.7).

## Questionnaire per Role

**Architect:**
- Q1: Какой минимальный проверяемый инвариант закрывает «silent skip», не
  вводя самовалидации оркестратора (A, E)? Где sole-owner текста guard'а
  (draft проза vs спека)?
- Q2: Consolidation с BLG-sess-fix-4 (C) — один rule-group или два?

**Reliability & Security Specialist:**
- Q1: Какие тихие сбои остаются после предложенного guard'а (обход через
  ложную пометку «meta»)? Достаточен ли verify-and-signal или нужен affirmatивный
  skip-акт (E)?
- Q2: Never-gating соблюдён? Не создаёт ли новый флаг второй источник истины,
  расходящийся с `clari_pass_skipped`/`skip_reason` (D)?

**Human-Centric Designer:**
- Q1: Минимально достаточная строка skip-обоснования в брифе (не перегрузить
  оркестратора/оператора)?
- Q2: Как guard остаётся понятным в fallback (нет код-валидации)?

**Operations Engineer:**
- Q1: Точный список файлов changeset, где в `check_all.py` rule-group,
  ceiling, newly-red=0 baseline, bump-уровни docs/spec, prose-контракт
  `tools/README.md`.
- Q2: dist/hook/premise-shift: v1 frozen подтверждён?

## Subject List
- `SUBJ-001`: Формулировка механически проверяемого CA-3 skip-guard инварианта (A, E).
- `SUBJ-002`: Advisory vs gating позиция (B) — never-gating held.
- `SUBJ-003`: Консолидация с BLG-sess-fix-4 brief-header-sanity (C).
- `SUBJ-004`: Согласованность со `service-contract` skip-контрактом + слой правки (D).
- `SUBJ-005`: Классификация mechanical/semantic, bump-уровни, состав атомарного коммита, prose-sync §1.7, newly-red=0.

## Output Limits
- Maximum findings per role: 5–7
- Maximum recommendations per role: 3–5
- Maximum open questions per role: 2–3
- Total output: ~150 lines per role — shorter is acceptable; brevity encouraged.

## Expected Discussion Rounds
- 1 round (ожидаемо; при конфликте равных — targeted resolution).

## Additional Context / Constraints
- Движок: `.engine/ab9ae1f/index.md` (v0.6.1, fallback, оператор как Moderator).
  Режим lightweight: без analyzer/CA-3 (прецедент серии; meta-задача про CA-3).
- В1/master не трогать; `premise-shift: none` ожидается (CA-3/economy guard в v1
  absent), роль обязана верифицировать.
- Never-gating: никаких новых блокирующих гейтов; блокирующий pre-gate = BLG-sess-doc-4.
- Maximum simplicity; sole-owner (не дублировать доктрину в 4 файлах).
- Правки `docs/**`, манифеста, `CHANGELOGS/` — только через Документатора после
  операторского approve; сессия производит только proposal.
- Файлы для чтения: `dogfood-findings-fix-list.md` (L28, L17, L18, L32),
  `backlog/project-backlog.md` (BLG-sess-doc-1, BLG-sess-fix-4),
  `draft/index.md` (§Clarification Pass L128–166),
  `draft/session-task-brief-template.md` (L60–104),
  `draft/session-complexity-threshold.md` (D1–D4),
  `docs/spec/protocol-core/index.md` (L112, L118, L147–157),
  `docs/spec/service-contract/index.md` (L200–201),
  `docs/spec/execution-runtime/index.md` (L41, L62, L134),
  `tools/check_all.py` (структура rule-groups), `tools/README.md` (проза-контракт).
