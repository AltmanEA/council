# Consensus Document

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v3@1c797ed
- **engine:** draft@1c797ed
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-sel-1-closure
- **backlog_id:** BLG-sess-sel-1
- **brief_version:** 2

## Decision
Класс «registered-not-enforced / false enforcement claim» (BLG-sess-sel-1, один класс с
BLG-sess-swi-3 по операторскому ответу Q1) закрывается проектным паттерном маркировки:
канон enforceability-класса в `docs/spec/documentation-rules` (три маркера
`[MACHINE ENFORCED]` / `[PROSE POLICY]` / `[LLM SELF-MONITORED]` + запрет заявлять класс
выше фактического) + честный deferred-статус записи с измеримыми reopen-критериями.
Output-слой (маркеры на PRE-FLIGHT / WAL actionability / Selector audit) и advisory-чекер
`guarantee-marker` регистрируются как намерение (stub) и активируются только с
code-потребителем (BLG-sess-sel-2).

## Rationale
- Q1 (authoritative): единый defect-class с swi-3 ⇒ локального A3-матрицы Selector
  недостаточно; нужен проектный носитель правила (Q2: documentation-rules, централизованный
  audit target) (Architect).
- Развертывание output-маркеров до появления кода-потребителя воспроизвело бы класс sel-1
  (люди увидят метки раньше честного счетчика) — 3 convergent critical (R&S/Ops/HCD)
  разрежены deferred-пакетом: single rightmost marker + honest-limitation строка +
  dry-run формы на следующем dogfood перед канонизацией (HCD условие).
- Двойная подпись/хэш-провенанс R&S отвергнуты как непропорциональные Maximum simplicity;
  вместо них commit-trace по доктрине Commit-audit-as-primary-error-control (Ops).
- Stub-чекер с named owner и activation trigger — административный след без преждевременной
  механики (Ops/R&S сходимость); пустое тело = зарегистрированное намерение, honesty-framed.
- `deferred` вместо `resolved` исключает phantom progress; `deferral_expires: +90d` и
  `reopen_criteria` снимают риск «усопшей» critical-записи на горизонте 60–90 дней
  (HCD/Ops); Q5 (authoritative): закрытие не горит, defer допустим.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (критерий закрытия = проектный паттерн) | Agreed | changeset A/B split; deferred-status с measurement criteria |
| SUBJ-002 (носитель правила + форма маркировки output) | Agreed | канон в documentation-rules; токен-форма editorial (оператор выбирает при коммите A); dry-run до канонизации |
| SUBJ-003 (уровень обеспечения + разделение сейчас/потом) | Conditionally Agreed | stub `guarantee-marker` при условии named owner + activation trigger (sel-2) |

## Conflicts & Disagreements
— None — (结构化 stance-сравнение: oppose отсутствует; все `concerns` разряжены
раундом 1: dual-signature снят R&S как over-engineered; Ops SUBJ-002 critical→high при
принятии deferred-пакета; HCD критическая находка условно-понижена наличием
honest-limitation строки.)

## Reservations
- R&S: residual gaming surface (ретроградная переклассификация) остаётся; принят per Q5,
  детектируем audit-log replay.
- Ops: если BLG-sess-sel-2 стагнирует, deferred-пакет требует принудительного ревью по
  `deferral_expires` (не по памяти).
- HCD: форма токена `(PP)/(ME)/(LS)` обязательна к dry-run верификации на практике
  до внесения в канон (прецедент R4 non-gating measurement).

## Open Questions
- Итоговая токен-форма маркера (`[PP]` vs `[PR]` vs слова) — editorial, фиксируется
  коммитом A после dry-run.
- Нужен ли honesty-framing и для CA-3/ca3-skipguard строк (найдено частично, dismissed
  item 3 покрыл принцип в общем виде).

## Material Questions (per role)
- R&S: OQ (gaming-предикат после активации чекера).
- HCD: Q1 (достаточен ли dry-run dogfood как тест формы).
- Ops: Q2 (точка линии A/B для tools/README prose-контракта).
Union для questionnaire (dedup, cap 3): Q1 dry-run как тест формы; Q2 activates чекера;
Q3 форма reopen-критерия после first production marker.

## Action Items
1. **Changeset A commit:** `docs/spec/documentation-rules` canon subsection (через
   Documentation Worker + operator approve) + `docs/spec/selector/index.md` cross-ref.
   (orchestrator; P1)
2. **Changeset A commit:** `tools/check_all.py` stub `guarantee-marker` в
   `_RULES_BY_GROUP` (empty body, named owner, activation=sel-2) + prose-контракт строка
   в `tools/README.md` (тот же коммит, AGENTS.md §1.7). (orchestrator; P1)
3. **Backlog patch (extract tool):** sel-1 → `deferred` + `reopen_criteria` +
   `deferral_expires: +90d`; `deferred_by: BLG-sess-sel-1` на sel-2/sel-3/swi-3.
   (orchestrator; P1)
4. **Retroactive audit annotation:** pre-defer selector-audit файлы —
   `guarantee_class: prose-only (pre-defer)` note. (orchestrator; P3)
5. **Dry-run next dogfood:** форма маркера на PRE-FLIGHT строке, результат логируется
   advisory в consensus-doc (прецедент R4). (orchestrator; P2)
6. Closure-convention finding — `scope: project · origin: sess-v3-sel-1-closure/human-centric-designer · review: review-human-centric-designer · subjects: SUBJ-001 · severity: high · summary: Resolved-status without chained linked entries creates phantom progress · impact: future closures repeat cosmetic-resolved class · hash: sha256:6931b222f80f46a9affdf628f6977c0cbd1abce889acb238fb33091939fe79b9`
   (Pre-image for `hash`: summary + LF + impact, per §Phase-5 summary+justification convention; recomputable via `sha256` over `Resolved-status without chained linked entries creates phantom progress\nfuture closures repeat cosmetic-resolved class`.)
   (Integrity note: an earlier draft of this line carried a fabricated placeholder hash; corrected to the honestly-computed value before commit — hash-fabrication guard per `docs/spec/selector` §Guarantees matrix / V1 precedent.)

## Task Findings
- [critical] Развертывание output-маркеров без enforcement-каркаса воспроизводит класс
  sel-1 (Ops R1, R&S, HCD — три сходящихся critical, разрежены deferred-пакетом).
- [high] `resolved` без цепочки связанных записей = phantom progress (HCD+Ops сходимость
  → promoted, см. Project-Wide item 1).
- [high] Class-predicate soundness: «гарантийное заявление» vs обычный MUST — неформализован
  до активации чекера (R&S, Architect).
- [high] WAL/PRE-FLIGHT «ok»/«committed» читаются как verified без honesty-строки (R&S).
- [medium] Stub-правило без named owner/activation trigger → dead-rule tech debt (Ops).
- [medium] Deferral >2 циклов требует grep-ищуемых полей, не памяти оператора (HCD).
- [low] Токен-форма `[PP]/[ME]/[LS]` — editorial выбор, не архитектурное решение.

## Project-Wide Findings
Gate (operator reply, 2026-12-02): APPROVE: 1 · DISMISS: 2 3.
- Item 1 (closure-convention: resolved без цепочки = phantom progress) — APPROVED →
  Action Item scope:project (см. Action Items, item 6).
- Item 2 (stub-rule owner/activation обязательны) — DISMISSED (принцип уже вшит в
  Action Item 2 как условие, отдельной записью не нужен).
- Item 3 (honest-framing для новых advisory-строк) — DISMISSED.
Примечание: dismissed items учтены в Rationale как доводы, отдельными записями не заводятся.

## Post-Council Clarifications
- [x] Q1 (HCD, Architect): Достаточно ли dry-run на следующем dogfood PRE-FLIGHT как теста
  токен-формы маркера перед внесением в канон, или нужна отдельная дизайн-спека? ·
  why: определяет, блокирует ли dry-run коммит A · Options: [A dry-run достаточно/B нужна спека/C форма не блокирует A] → **ответ оператора: dry-run не нужен (форма не блокирует A; вариант C)**
- [x] Q2 (Ops, R&S): Привязать ли activation trigger чекера `guarantee-marker` строго к
  появлению code-Moderator, или к первому dogfood с живыми маркерами? ·
  why: иначе stub рискует остаться мёртвым · Options: [A code-Moderator/B первый живымаркерный dogfood/C любое из двух раньше] → **ответ оператора: C (раньше из двух)**
- [x] Q3 (R&S): reopen_criteria «первый production-вызов Selector с маркером» — измерим ли
  он без кода (audit-файл с правкой оркестратора считается)? ·
  why: критерий не должен стать неисполняемым · Options: [A достаточно audit-файла/B нужен только runtime/C переформулировать] → **ответ оператора: A (audit-файла достаточно)**

## Escalation References
— None —

## Downgraded Critical Findings
— None — (critical-находки раунда 1 понижены самими ролями при принятии компромисса,
не протокольным downgrade; см. Conflicts).

## Clarification Supplement Log
Answers: Q1=C (dry-run не нужен, форма не блокирует A), Q2=C (раньше из двух), Q3=A (audit-файла
достаточно). Dismissed: — none. Unresolved-archived: — none.
Delta table (learning round 1, single pass; ни один ответ не отменяет решение, reopened_subjects = ∅,
`VAL.amendment_contradiction` не поднят):

| Role | Subject | Pre | Post | Delta |
|---|---|---|---|---|
| Architect | SUBJ-002 | support (dry-run условие) | support (условие снято оператором) | none (answer-removal, не смена позиции) |
| R&S | SUBJ-003 | concerns (gaming residual) | concerns (Q3=A легитимирует audit-критерий) | none |
| Ops | SUBJ-003 | support conditional | support (Q2=C фиксирует activation trigger) | none |
| HCD | SUBJ-002 | support conditional | support (условие dry-run снято) | none |

Consensus Document effective version: v2 (clarification-amended). Label: **Resolved**.
Changeset A executed post-approve 2026-12-02 (operator `approve: changeset A sess-v3-sel-1-closure`).

## Footer
Active BLG: BLG-sess-sel-1 → **deferred** (патч исполнен в changeset A, reopen_criteria +
deferral_expires 2027-03-02); BLG-sess-sel-2/sel-3/swi-3 (open, несут `deferred_by:
BLG-sess-sel-1`); BLG-sess-v3--1/2/3 (open), BLG-sess-fix-1/2/4/5/6/7 (open),
BLG-sess-v3--4 (open, V3 evidence closed), BLG-sess-v3--5 (open), BLG-sess-v3--6 (open,
новая closure-convention запись). Resolved since previous session: — none.
Promotion gate log: 3 marks received, 1 retained (APPROVE: 1; DISMISS: 2 3).
— Cost baseline: duration=78min · touchpoints=5 · replays=0 [no anomaly detected by operator during observation; provenance: orchestrator wall-clock (session entry 2026-12-01T17:19Z → Phase 5 close 2026-12-02T01:52Z, date -u observed; overnight operator-pause between phases excluded from active attention); touchpoints = 5 operator chat interactions (kickoff, plain-language request, gate reply, clarification answers + approve, plain-language request 2), replays = 0 full Phase 3 reruns observed]
