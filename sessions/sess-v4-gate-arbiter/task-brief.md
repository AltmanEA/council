# Session Task Brief — sess-v4-gate-arbiter

PRE-FLIGHT · sess-v4-gate-arbiter · pin:ok · purpose:ok · coherence:ok · proceed (PP) — no independent machine verifier — class states the call path in scope
(orchestrator ritual, 2026-12-21: арбитр ведётся операционным движком v3 `.engine/v3.0.0` (gen_engine.sh v3-latest, check_engine_sync OK v3.0.0@3b7ea067, index.md present) · gate preflight окна уже исполнен открывающим прогоном (`preflight-links: OK` на `.engine/draft-freeze-4`) · окно G цикла v4: 3/3 completed на едином пине + Mode A сессия · draft-guard окна b31ab46abe45685d kickoff==finish во всех window-сессиях · арбитр НЕ редактирует draft/ (правило 1))

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v3.0.0@3b7ea06
- **arbiter:** v3.0.0@3b7ea06 <!-- арбитр и есть сессия; двойной пин окна — в consensus-doc'ах window-сессий (правило 2) -->
- **pin:** draft-freeze-4 (объект вердикта: окно на `engine: draft@1759b5ba`)
- **operator-language-rule:** русский простой язык; каждый термин/аббревиатура/идентификатор — расшифровать inline при первом упоминании; в конце — блок терминов ≤8 строк; норма `docs/spec/documentation-rules/index.md` §6.1

### Session Goal
Вынести **GATE VERDICT: PASS|FAIL** (правило 7 `arbiter-gate-rules.md`) по gate-окну G цикла v4 на пине `draft@1759b5ba` (tag `draft-freeze-4`): засчитать сессии окна по эталонному чеклисту правила 9 (построчно, расхождение ⇒ эскалация), оценить реестры находок 1–15 + [A10]–[A15] + G3-R1…R4 на предмет незакрытых **critical** (их ноль по статусам ролей — арбитр проверяет independently), и проверить «черновик выполним на себе» (правило 5: ни одна сессия окна не сорвалась по противоречию в самом черновике). Вердикт — основание go-live для switch-over v4; утверждает оператор (Мгновенное утверждение, без гейтинга). Арбитр не редактирует `draft/` и не исполняет пачку.

### Вход досье (артефакты окна, данные)
1. `sessions/sess-v4-gate-1-docsep/` — task-brief + consensus-doc (реестр 1–9, guard kickoff==finish, WAL-пары) + отзывы r1/r3.
2. `sessions/sess-v4-gate-2-dogfood/` — task-brief + consensus-doc (реестр 10–15) + отзывы.
3. `sessions/sess-v4-gate-3-friction/` — task-brief + consensus-doc (поправки [A10]–[A15], класс G3-R1…R4, носитель-раздел, WAL-пары) + отзывы.
4. `sessions/sess-v4-zone1-modea/` — consensus-doc (консолидированная пачка-таблица T/D/C, cut-журнал 4 классов, bridge-дефекты v3-текста) — вне квоты, материал для OQ.
5. `rehearsal-plan.md` v2.2.0 + diff коммита `c4f7c5a` (исполненный реплей П.0 до арбитра — ответ на OQ1 сессии G3; T0-оговорка spot-check).
6. `arbiter-gate-rules.md` (правила 1–9, прецедент ADJUDICATION-1) — норматив засчитывания.
7. Объект: `.engine/draft-freeze-4/` (замороженный снимок пина) + git-факты: tag `draft-freeze-4` → `1759b5ba`, коммиты окна `1db8084`, `e0b72cc`, `fa84dd0`, `c4f7c5a`, `e8257c0`.

### Focus Areas
- [F1] **Засчитывание по правилу 9**: построчная сверка эталонного чеклиста каждой из 3 window-сессий (артефакты, пины не-алиасы, MODE-канон, guard kickoff==finish — независимый пересчёт `_draft_tree_hash_at('.', 'draft-freeze-4')` арбитром, не доверие декларации). Mode A-сессия — вне квоты (правило 2 требует двух пинов; у неё `arbiter: n/a (reason)` — арбитр выносит суждение: это правило-совместимо для не-gate сессии, прецедент OQ2 Mode A).
- [F2] **Critical-проверка**: ни одна позиция реестров не замолчена как critical; максимальная severity окна — high; проверить, что high-находки (WAL-словарь 10, COPY-ME 11+[A11], класс неименованных полей 12+[A12], stale-П.0 G3-R1) не есть «критический дефект протокола» (правило 6) — они в пачке T/D/C, исполняются после PASS.
- [F3] **Выполнимость на себе**: 4 сессии (3 Mode B + 1 Mode A) доведены до consensus-doc без срыва по внутреннему противоречию черновика; импровизации оркестратора задокументированы (реестр G3), не замолчаны.
- [F4] **Суждение по OQ арбитра** (собранные открытые вопросы 4 сессий, ключевые): OQ G1 (cap Project-Wide), OQ G2 (cost-recovery collision, владелец словаря, строгость предиката), OQ G3 (вердикт по правленому чеклисту vs stale-снимку — правленый, diff `c4f7c5a` предъявлен; граница предиката; self-witness fallback), OQ Mode A (саморечие баннера — D3 vs AGENTS.md-правка; позиция 1 C2 как условие или рекомендация; третья форма `arbiter:`).

### Questionnaire per Role (locked Core, без Extended; analyzer settings — по тексту движка)

**Architect:**
- Q1: По F1: pin chain (tag `draft-freeze-4`→`1759b5ba`; пины 3 window-сессий идентичны; Mode A — v3-движок, вне окна) — согласован? Засчитывание каждой сессии по правилу 9 — твой построчный итог.
- Q2: По F2: high-находки — классифицируй: дефект черновика (в пачку, PASS возможен) vs критический дефект протокола (правило 6, FAIL). Граница — назови применимо.

**Reliability & Security Specialist:**
- Q1: По F1/F3: независимый пересчёт guard-хэша и статусов WAL — совпадение с декларациями? Где само-свидетельство fallback (OQ3 G3) меняет вес, но не состав вердикта?
- Q2: По F2: «ноль незакрытых critical» — проверь independently: есть ли в реестрах позиция, которую ты считаешь critical вопреки downgrade ролей (прецедент само-даунгрейд-правил)? Если да — это FAIL-триггер или пачка?

**Human-Centric Designer:**
- Q1: По F3/F4: доводимость 4 сессий до consensus-doc без операторской раскачки (D5-замеры 0/0/0/0) — выполнение «выполним на себе»? Где практикой опровергается?
- Q2: По F4: суждение по OQ Mode A (баннер/позиция 1/третья форма arbiter) — условия PASS vs рекомендации оператору.

### Output Limits
- Maximum findings per role: **5–7** · recommendations **3–5** · open questions **2–3** · ~150 lines.

### Expected Discussion Rounds
- 1 round (Moderate) — вердикт-секция заполняется оркестратором после ролевых статусов, утверждает оператор.

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** `false` (арбитраж регламента — meta-exemption, `session-complexity-threshold.md`; locked Core по правилу 1 без Extended — analyzer не расширяет состав)
- **enable_clarification_pass:** `false`
- **ca3_skipped:** `true`
- **ca3_skip_reason:** `meta` — арбитраж регламентного окна (прецедент сессий 1–3 окна, Mode A; gate-сессия v3 `sess-v3-gate-arbiter-g`).

### Task Complexity Assessment
**Classification:** Moderate — 1 раунд. Rationale: засчитывание по готовым артефактам + вердикт-секция.

### Extended Role List
(запрещён правилом 1 — locked Core)

---

### Subject List
- `SUBJ-001`: засчитывание 3 window-сессий (правило 9 построчно, независимый пересчёт guard) + статус Mode A (вне квоты)
- `SUBJ-002`: critical-аудит реестров 1–15+[A]+[G3-R] (правила 5/6)
- `SUBJ-003`: выполнимость черновика на себе (4 сессии до consensus)
- `SUBJ-004`: вердикт-секция GATE VERDICT + суждения по OQ

### Additional Context / Constraints
- Полномочия арбитра — только вердикт, не правки (шапка `arbiter-gate-rules.md`); `draft/` не редактируется; пачка T/D/C исполняется после PASS отдельными approved-коммитами.
- Оркестратор НЕ выдаёт и не имитирует вердикт: секция `GATE VERDICT` заполняется по ролевым статусам и выносится на утверждение оператора (правило 7, AGENTS.md §1.8).
- Прецедент ADJUDICATION-1 — применять только при полном совпадении precondition 1–6 с проверкой фактов (окно v4: MODE-формы каноничны у всех window-сессий — прецедент не нужен, но готов к проверке).
- Формат вердикта: `GATE VERDICT: PASS|FAIL` + таблица статусов + обоснование (правило 7) — в consensus-doc этой сессии.
- После вердикта и операторского утверждения: switch-over-procedure.md (replay v4, 7 шагов) — отдельное расписание оператора.
