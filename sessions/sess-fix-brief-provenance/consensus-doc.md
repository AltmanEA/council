# Consensus Document — Fix #4: Task-Brief Template Provenance Field Divergence

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **session_id:** sess-fix-brief-provenance
- **arbiter:** n/a (fix-design council, not a gate window)
- **protocol:** облегчённый (решение оператора): Core-4, без Pre-Phase 0 analyzer, без CA-3, 1 раунд дискуссии

## Decision
Находка `dogfood-findings-fix-list.md` L19 («Шаблон task-brief без секции Provenance»,
SUBJ-005 run 2) **реструктурирована**: буквальная формулировка ложноположительна —
секция Provenance существует в шаблоне и на пине аудита (`808d5bb`), и на HEAD.
Настоящий дефект — **расхождение набора полей и уровня заголовка** между шаблоном
и практикой всех 11+ реальных брифов. Итоговый changeset (один атомарный коммит
через Документатора после операторского step-(5) approve):

1. **`draft/session-task-brief-template.md`** — canonical Provenance-секция:
   - уровень заголовка `### Provenance` → `## Provenance` (верхний уровень,
     соответствие 11/11 реальным брифам);
   - добавить `- **arbiter:** [semver@sha for gate windows | n/a (reason) otherwise]`
     сразу после `engine`, с pointer-комментарием на sole owner текста —
     `arbiter-gate-rules.md` (L9–10), **без дублирования контента правила**;
   - `backlog_id`: оставить на месте, заменить `optional`-формулировку на явную
     («если raised from backlog; полностью опустить иначе»);
   - порядок: `worktree-path, mode, engine, arbiter, backlog_id`.
2. **`dogfood-findings-fix-list.md`** L19 — аннотация реструктуризации находки:
   `[уточнено при верификации на пине: секция существует; дефект — отсутствие поля
   arbiter + уровень заголовка; исходная буквальная формулировка вводила в заблуждение]`.
3. **v1 (`../council/fallback/session-task-brief-template.md`) — НЕ трогать.**
   `premise-shift: none` (по прецеденту фикс #1/#2). Forward-port v1 — отдельное
   операторское решение на switch-over.
4. **Deferred BLG-кандидаты** (вне changeset, per Maximum simplicity):
   - advisory-правило `brief-header-sanity` в `check_all.py` (presence полей
     Provenance, never-gating);
   - поле `pin` в Provenance-наборе (operator decision, см. Conflicts).

## Rationale
- Convergent (4/4): claim-vs-truth верификация на пине подтвердила: секция есть;
  реальный дефект — отсутствие `arbiter` (11/11 реальных брифов несут поле, шаблон
  его не декларирует) + heading divergence (11/11 H2 vs шаблон H3).
- Convergent (4/4): severity понижен с critical — отказ арбитром **видимый и
  обратимый** (bounded: слот окна, перезапуск), universal workaround
  `arbiter: n/a (<причина>)` задокументирован практикой; hard-требование несут
  `arbiter-gate-rules.md` L10 (не шаблон). Итоговая severity: **high**
  (P0-priority: частота расхождения ~100% при заполнении из шаблона).
- Convergent (4/4): pointer-only форма поля `arbiter` (sole owner текста —
  `arbiter-gate-rules.md`); прецедент SUBJ-007 (двойной источник = дрейф).
- Convergent (4/4): v1-draft-only; paired-hotfix сейчас — speculative change
  без consumer'а (R&S уступил Ops/Architect/HCD).
- Convergent (4/4): аннотация ложноположительной находки в fix-list — часть
  этого же changeset (claim-vs-truth integrity).
- Convergent (4/4): `brief-header-sanity` advisory — отдельный BLG (Maximum
  simplicity, never-gating).

## Subjects with Outcomes
| Subject | Status | Notes |
|---------|--------|-------|
| SUBJ-001 формулировка дефекта и честная severity | Agreed | false-premise снят; critical→high (P0); Ops medium, Architect high-latent, R&S/HCD high — конвергенция на high |
| SUBJ-002 canonical набор полей/оформление | Conditionally agreed | arbiter+heading+backlog_id — agreed; **`pin` — конфликт, операторское решение (Q1)** |
| SUBJ-003 владение текстом `arbiter` | Agreed | pointer-only, sole owner `arbiter-gate-rules.md`, дублирование запрещено |
| SUBJ-004 forward-port v1 | Agreed | draft-only, `premise-shift: none`; v1-hotfix — отдельное решение на switch-over |

## Conflicts & Disagreements
- **Поле `pin` в Provenance (SUBJ-002):** Architect + Ops — включить
  (required для gate-окон, опционально иначе; дрейф нотации gate/fix-брифов);
  R&S — вне scope bounded prose fix; HCD — не включал в свой canonical block.
  Вопрос выходит за Subject List брифа → **операторское решение Q1** (см. ниже).

## Reservations
- **R&S:** pointer-комментарий должен явно ссылаться на конкретный раздел/строки
  `arbiter-gate-rules.md` (L9–10), а не на файл целиком — иначе discoverability
  деградирует при росте файла.
- **Architect:** latent-parser-риск (будущий code-Moderator) учитан severity high;
  при появленииModerator-адаптера — пересмотреть heading/field контракт Provenance
  как machine-readable.

## Action Items
- [x] (operator) step-(5) approve changeset → Documentation Worker → один атомарный
      коммит (draft/ template + fix-list annotation). Executed 2026-11-28, `5ca3580`.
- [x] (after approve) обновить `dogfood-findings-fix-list.md` L19 статус `[x]` +
      аннотация реструктуризации + `WIP.md` (item #4 fix-плана). Executed `5ca3580`.
- [x] (operator decision Q1) поле `pin`: включено в шаблон (operator decision
      2026-11-28: «включи») — follow-up commit после approve.
- [ ] (BLG candidate) `brief-header-sanity` advisory rule в `check_all.py` —
      registered via extract tool below.
- [ ] `scope: project · origin: sess-fix-brief-provenance/orchestrator · review: review-hcd · subjects: SUBJ-001 · severity: low · summary: Fix-list literal wording can contradict artifact at pin; verify before council · impact: councils re-litigate false-positive premises · hash: sha256:3afd4f2ffd0a166707844343d75d8e27714a09e55e3e4ded2da32ed07f973019`
- [ ] `scope: project · origin: sess-fix-brief-provenance/operations-engineer · review: review-ops · subjects: SUBJ-003 · severity: medium · summary: No mechanical brief-header sanity check for Provenance fields · impact: omissions caught late at arbiter verdict; convention drift · hash: sha256:3138c1e96d8ce010a8d0f4482f28ca85cae0bfa3af602efafd96e223da097c07`

Gate (operator, 2026-11-28): `APPROVE: F1` (Project-Wide), Q1 `включи` (pin),
регистрация brief-header-sanity — «регистрируй». 2 marks received, 2 retained, 0 dismissed.

## Task Findings
Primary zone — findings deciding this council (full detail in reviews/):
- [high] Шаблон не декларирует поле `arbiter`, обязательное для gate-сессий
  (`arbiter-gate-rules.md` L10); 11/11 реальных брифов несут его, ни один не получил
  из шаблона — convention by oral tradition. SUBJ-001/002.
- [high] Heading divergence `###` (шаблон) vs `##` (11/11 практика) — ломает
  машинное копирование шапки в consensus-doc (latent для code-Moderator'а).
  SUBJ-002 (Ops/Architect/R&S; Ops поднял medium→high).
- [medium] `backlog_id`: `[optional — set ONLY when...]` — пустое vs отсутствующее
  семантически неоднозначно. SUBJ-002.
- [medium] Findings-list содержит ложноположительную формулировку, introduceвшую
  error-класс «находка противоречит артефакту»; три роли run 2 приняли её на веру.
  SUBJ-001 (HCD).
- [low] Нет mechanical-проверки шапок брифов — deferred BLG. SUBJ-003 (Ops).

## Project-Wide Findings
- [ ] F1 · [low] · Класс находок «буквальная формулировка противоречит артефакту
  на пине» — fix-list items требуют claim-vs-truth верификации перед консилиумом ·
  why: SUBJ-005 run 2 mislead three roles; критично для оставшихся 20+ пунктов
  fix-плана · approve/dismiss/defer?
