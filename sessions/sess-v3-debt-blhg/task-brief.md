# Session Task Brief — sess-v3-debt-blhg

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-blhg

### Session Goal

Выбрать дизпозицию закрытия WIP Debt task #5 «Backlog hygiene» для двух развилок:
(BLG-sess-v3--1 → `superseded` proposed; BLG-sess-v3--6 → `resolved` proposed) —
подтвердить/скорректировать proposed-статусы и форму annotation'ей, определить
объём changeset'а. Сессия выбирает план, изменения в backlog исполняются после
операторского approve.

### Verified Facts (фактчекинг оркестратора, 2026-12-02)

1. **BLG-sess-v3--1** (high, `status: open`, без annotation'ей): «Four finding-classes
   discussed in parallel overload solo operator at intake», origin
   sess-v3-opening-consilium/human-centric-designer. В consensus-doc той сессии
   (archive/sessions/sess-v3-opening-consilium/consensus-doc.md): исходный critical-finding
   HCD downgrade-нут до high (R1, resolved на раунде); roadmap был разбит на
   сериальные зоны R1–R4 (WIP line 107: «v3 opening consilium + GATE zone R1–R4 complete»,
   2026-12-01, 5 завершённых сессий на сериальных окнах). Практика сериальных
   focused-окон продолжается (деbt-сессии #1–#4 шли одна за другой).
2. **BLG-sess-v3--6** (high, `status: open`, без annotation'ей): «Resolved-status without
   chained linked entries creates phantom progress», origin sess-v3-sel-1-closure/HCD.
   Конвенция закрытия продемонстрирована на живой паре: BLG-sess-sel-1 → `resolved`
   с явными `reopen_criteria` + `deferral_expires` (+ chained closure-chain annotation,
   backlog L117–120), BLG-sess-sel-2/sel-3/swi-3 → остались `open` с ясными criteria
   (ни одна не закрыта «вслепую»). Формулировка конвенции: consensus
   sess-v3-sel-1-closure (sessions/sess-v3-sel-1-closure/consensus-doc.md, L34–35, 55, 79–80).
3. **Схема backlog** (backlog/project-backlog.md header + docs/spec/service-contract/index.md
   §Action Item): enum статуса `open | deferred | resolved | superseded`; Emergence-правило:
   «status → `resolved` on closure or `superseded` (with `superseded_by:` reference)».
   Валидация: `tools/check_all.py --rule backlog-schema` (advisory medium; обязательные
   поля: summary, origin, related_subjects, severity, impact, status, justification_hash;
   `superseded_by`/`annotation` — свободные bullet-поля, схемой не запрещены).
   Текущий замер: `check_all.py --rule backlog-schema` — чисто (0 findings).
4. **Governance backlog:** sole writer = orchestrating agent; ручное prose-append
   НОВЫХ записей запрещён; патч статуса существующей записи с annotation — прецедент
   sess-v3-sel-1-closure («Backlog patch (extract tool)», committed atomically with the
   Consensus Document).
5. **Нормативные ограничения:** OP-1 Instant operator approval (execution — только после
   approve оператора); OP-3 commit audit (revert = контроль); Maximum simplicity;
   acceptance criterion task #5 (WIP l.76): обе записи несут обновлённый `status` +
   `annotation` со ссылкой на разрешающую сессию/конвенцию; `check_all.py --rule
   backlog-schema` остаётся чистым.

### Focus Areas
- Корректен ли proposed-статус для каждой развилки (`superseded` vs `resolved` vs `open`
  с причинами), и не является ли закрытие BLG-sess-v3--6 самим актом phantom progress
  (запись — прививка ОТ phantom progress; кто её «закрывает» и по какому критерию)?
- Формулировка `superseded_by` / annotation для --1: на что именно ссылается
  supersession (процессное изменение = консенсус R1–R4 + практика окон)?
- Достаточна ли демонстрация конвенции на паре sel-1/sel-2 для закрытия --6, или нужен
  второй независимый цикл применения (promotion-style 2/3)?
- Объём changeset'а: только backlog patch + WIP-аннотация в одном коммите с consensus-doc;
  не нужен ли инструментальный guard «superseded без superseded_by» (scope-creep против
  Maximum simplicity).

### Questionnaire per Role

**Architect:**
- Q1: Семантическая пара `superseded`(процесс вытеснил finding) vs `resolved`(находка
  устранена) для --1/--6 — какая привязка к Emergence-правилу service-contract корректна?
- Q2: Достаточно ли ссылке `superseded_by: sess-v3-opening-consilium R1–R4 process split`
  (консенсус, не артефакт-код), или нужен материальный носитель процесса?

**Reliability & Security Specialist:**
- Q1: Риск преждевременного закрытия --6: если будущие closures снова станут
  cosmetic-resolved, кто заметит? Нужен ли reopen_criteria/--deferral для самой --6?
- Q2: Аннотации без backdating, hash-целостность untouched (justification_hash
  неизменяем) — достаточен ли audit-контур (OP-3 revert) для двух high-записей?

**Human-Centric Designer:**
- Q1: Что читатель WIP/backlog должен унаследовать после закрытия обеих развилок —
  «конвенция живёт в §closure convention consensus'а», без деградации сигнала?
- Q2: Минимальный когнитивный surface приёмки: одна операторская реплика approve
  на packet из 2 дизпозиций + changeset — ок, или нужен разбор по одной?

**Operations Engineer:**
- Q1: Стоимость: 2 status-flip + 2 annotation (0 кода) vs дополнительный predicate
  backlog-schema «superseded ⇒ superseded_by». Где порог Maximum simplicity?
- Q2: Маршрут исполнения: extract tool vs прямой bullet-edit существующих записей —
  какой путь соответствует governance (sole writer, no manual append) для STATUS-patch?

### Output Limits
- Maximum findings per role: **5**
- Maximum recommendations per role: **3**
- Maximum open questions per role: **2**
- Total output: **~120 lines** — shorter is acceptable.

### Expected Discussion Rounds
- **1 round** (до 2 при необходимости)

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** false (advisory analyzer опущен, операторский lightweight-протокол,
  прецедент sess-v3-debt-sel5 / sess-v3-debt-tests / sess-v3-debt-wal4)
- **enable_clarification_pass:** true
- **ca3_skipped:** true
- **ca3_skip_reason:** operator (лёгкий протокол; уточнения через Post-Council Clarifications)

### Task Complexity Assessment

**Classification:** Moderate

Rationale: две развилки закрытия backlog-записей; чтение нескольких файлов, без нового
компонента, полностью обратимо (revert / status-flip назад).

### Analyzer Artifacts

- Analyzer опущен (см. Analyzer Settings); сигналы CA-3 не собирались (skip documented).

### Extended Role List

- Operations Engineer (governance-маршрут backlog-patch, стоимость приёмки; прецедент debt-сессий)

### Subjects

- `SUBJ-001`: дизпозиция BLG-sess-v3--1 (superseded/resolved/open + форма superseded_by)
- `SUBJ-002`: дизпозиция BLG-sess-v3--6 (resolved/open + reopen_criteria для самой записи)
- `SUBJ-003`: форма annotation'ей и их ссылки (consensus/entries, no backdating)
- `SUBJ-004`: объём changeset'а и governance-маршрут patch (extract tool vs bullet-edit;
  нужен ли новый predicate backlog-schema)
