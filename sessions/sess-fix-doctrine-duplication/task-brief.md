# Session Task Brief — Fix-list L30: 4-way doctrine duplication (F2 run 3, high, BLG-sess-doc-7)

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-7
- **pin:** n/a (fix-design council, not a gate window)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L30 (high, run 3, APPROVE
оператора, BLG-sess-doc-7): доктрина Документатора (три операторских
принципа + operating loop + approval-грамматика + single-commit invariant +
never-gating + sole-writer + archive-discipline) пересказана в четырёх
файлах; любая правка доктрины требует синхронного чтения/правки всех
четырёх → дрейф. Найти канонический дом каждого элемента доктрины и
деградировать остальные до указателей, сохранив операционную работоспо-
собность агентов. Консилиум разрешает Ambiguities A–G и утверждает
итоговый changeset proposal. Лендинг — операторское step-(5) approve +
Документатор (§2 write rule), один атомарный коммит.

## Background (verified at HEAD 65ca4aa, 2026-11-29 — claim-vs-truth сверено оркестратором)

**Уточнение находки (BLG-sess-fix-3 прецедент).** Буквальное «~1200
дословных строковых копий» ЛОЖНОПЛОЖИТЕЛЬНО: попарное пересечение
идентичных строк (≥40ch) между четырьмя файлами = 0–1 строка. Реальный
дефект — **смысловое четверичное пересказывание** одного ядра доктрины
парафразами: AGENTS.md — 27 упоминаний-вхождений, `documenter-service`
spec — 34, `SKILL.md` — 36, `documentation-rules` — 7 (~104 вхождения).
Класс уже срабатывал: Approval Card жил в трёх документах в трёх
вариантах (L27, исправлено канонизацией impl-guide + dual-anchor SKILL).

**Файлы и их статусы:**
1. `AGENTS.md` (117 стр., implementation file, вне Documenter) — §2 Write
   Rule пересказывает принцип **Instant operator approval**, sole-writer,
   approve-грамматику, single-commit invariant, audit-never-gates,
   «Instant operator approval» ×5, «Maximum simplicity» ×3, **Commit audit
   as primary error control** ×2.
2. `docs/spec/documenter-service/index.md` (94 стр., spec 2.1.0,
   §Principles normative) — КАНДИДАТ на канон (так предлагает находка
   F2 run 3, WIP: «канонический дом — documenter-service §Principles»).
3. `docs/spec/documentation-rules/index.md` (199 стр., spec 0.11.0) —
   §5.1–§5.2 workflow содержит пересказ sole-writer/approve-процедуры/
   atomicity-not-authority; §2.2/§2.6 — sole-writer/Archive-line.
4. `.agents/skills/documentation/SKILL.md` (270 стр., implementation
   file, v3.0.1) — пересказывает ВСЁ ядро: Authority note, approve-
   грамматику, single-commit, silent-when-clean, archive discipline,
   advisory-classification (36 вхождений).

**Ключевое прецедентное напряжение (L27, sess-fix-approval-card-canon,
4/4):** «голая ссылка» вместо содержательного текста в SKILL.md
ОТКЛОНЕНА 4/4 — агент автоматически загружает только SKILL, след.
рабочая доктрина обязана быть в его контексте; решение было
**dual-anchor**: guarded skeleton + pointer на sole-owner канон. Любая
консолидация L30 обязана соблюдать этот прецедент или явно его
пересмотреть.

**Прочие прецеденты серии (обязаны соблюдаться):**
- **sole-owner текста** (L19 arbiter pointer, L26 tools/README canonical,
  L27 impl-guide card canon) — канонизация не впервые.
- **Pointer-деградация конкурентных источников уже практиковалась:**
  AGENTS.md §1.7 → «non-exhaustive recall + pointer» (L26, 2:2 →
  компромисс); documenter-service §Surviving tooling → свёрнут в
  pointer (L26).
- **§7.7 Principle Citation Form** требует цитировать принципы по
  canonical bold name — это уже механизмAgainst дрейфа имён (но не тел).
- **never-gating / verify-and-signal**; **Maximum simplicity**; v1/master
  frozen (ожидается `premise-shift: none` — доктринальные тела в v1
  отсутствуют в таком виде; проверить при верификации).
- Облегчённый протокол (4 Core роли, 1 раунд, без analyzer/CA-3) —
  прецедент #4–#6 серии.

## Ambiguities (консилиум обязан разрешить)
- **A. Переформулировка дефекта и severity.** Находка уточнена
  (ложноположительное «дословно 1200»; реально ~104 парафразных
  вхождения). Остаётся ли high? (аргумент: semantic change доктрины =
  4-файловая синхронная правка через 2 write-контура; контраргумент:
  дрейф пока не проявился как конфликт, кард-класс уже закрыт L27.)
- **B. Граница канонизации.** Какие элементы доктрины вообще подлежат
  консолидации, а какие — намеренная операционная полнота (safety-
  критичная redundancy)? Кандидат-таксон: (i) имена+формулировки 3
  принципов, (ii) operating loop 1–5, (iii) approve-грамматика,
  (iv) single-commit invariant, (v) never-gating, (vi) sole-writer,
  (vii) archive-discipline. Что канон в documenter-service §Principles
  (или ином доме)?
- **C. SKILL.md предел урезания.** L27-прецедент: SKILL обязан нести
  рабочую форму доктрины в контексте агента. Сколько оставляем:
  guarded-формулировки с pointer'ами vs полный текст цикла? Допустим ли
  пересмотр L27?
- **D. AGENTS.md (implementation file, вне Documenter).** Деградировать
  §2 до recall+pointer (прецедент §1.7/L26) — или оставить полный текст
  как единственную точку входа для ВСЕХ агентов (не только документатора)?
- **E. documentation-rules §5.1–§5.2.** Норма workflow или пересказ?
  Правка spec = minor bump + guide/spec_refs pins. Граница «rules
  govern workflow» vs «principles live in documenter-service» (既有
  разделение AGENTS↔rules «thin router»)?
- **F. Механический anti-drift.** Нужен ли advisory-детект повторного
  обрастания дублями (класс BLG-sess-doc-3 claim-vs-truth) — или
  prose-контракт + audit-реверт достаточны (Maximum simplicity)?
- **G. Классификация и техника.** semantic (переписывание тел)?
  версии: documenter-service minor?, documentation-rules patch/minor?,
  SKILL/AGENTS метаданные; тесты (card_contract? новые?); newly-red=0;
  premise-shift (проверить v1).

## Focus Areas
- Разрешение A–G с явным голосованием; итог — утверждённый changeset
  proposal (файлы → что остаётся, что → pointer), готовый к step-(5).
- Инвариант: после правки ЛЮБОЙ агент, читающий свой единственный
  входной файл (AGENTS / SKILL / rules), получает рабочую доктрину без
  чтения остальных трёх; при правке принципа — ОДИН дом меняется,
  остальные автоматически не врут (pointer'ы не цитируют текст).

## Constraints
- Не трогать frozen v1 (`../council/`, master) и frozen `fallback/`.
- Не трогать Approval Card канон (impl-guide §Approval Card — только что
  канонизирован L27; повторная канонизация = конфликт прецедентов).
- Один атомарный коммит после approve; SKILL не коммитит сам.

## Output Structure (для каждого ревью)
Status: agree / concerns / blocked-in-scope / blocked-escalation
Findings: ID, subject (SUBJ-00x), severity, description, recommendation.
Subject list: SUBJ-001 (переформулировка/severity — A), SUBJ-002
(граница канонизации/канон-дом — B), SUBJ-003 (SKILL предел — C),
SUBJ-004 (AGENTS предел — D), SUBJ-005 (rules слой — E), SUBJ-006
(anti-drift — F), SUBJ-007 (классификация/версии/тесты — G).
