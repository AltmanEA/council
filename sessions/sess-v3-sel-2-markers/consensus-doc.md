# Consensus Document

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-dogfood/v3@23a8186
- **engine:** draft@23a8186
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-sel-2-markers
- **backlog_id:** BLG-sess-sel-2
- **brief_version:** 1

## Decision
Развернуть **Changeset B** (output-surface guarantee-маркеры + активация advisory-правила
`guarantee-marker` в presence-only режиме) **сейчас**, связав consumer-событие активации с
**первым live-маркерным dogfood** — которым является настоящая сессия: её Selector
Layer-2 audit (`selector-SEL-SEL2-001.md`) несёт живые guarantee-класс-маркеры и потому
исполняет `reopen_criteria` BLG-sess-sel-1 (оператор Q3=A: audit-файла достаточно;
Q2=C: «раньше из двух»). Развертывание проходит через Documentation Worker отдельным
утверждённым коммитом после operator approve (AGENTS.md §2), не внутри этой сессии.

**Связывающее условие (R&S critical):** Changeset B НЕ выставляет `(ME)` от prose-оркестратора.
Путь вызова без dispatch через `runtime/layer2_adapter.py` = `[PROSE POLICY]`/`[LLM
SELF-MONITORED]`, никогда `[MACHINE ENFORCED]`. Активированный `check_guarantee_marker` =
presence-only (по прецеденту `ca3-skipguard`), class-correctness отложена к code-потребителю
(BLG-sess-sel-2). Каждый маркер сопровождается honest-limitation строкой.

## Rationale
- Q2=C оператора уже переопределил consumer-gate: «раньше из» code-Moderator / первый
  live-маркерный dogfood (consensus `sess-v3-sel-1-closure`). Dogfood легитимен как
  consumer-событие, только если акт маркировки производит реальный consumer-объект —
  Selector audit-файл с `manifest_sha256_verified` и factual references (Architect), что
  и сделано (hash реально вычислен `sha256sum`, citation-verification guard соблюдён).
- Класс sel-1 (prose-guarantee выдаётся за enforced) не воспроизводится, потому что
  live-аудит честно выставил `(LS)/(PP)`, не `(ME)` — эмпирическая проверка условия R&S
  самим экспериментом (dry-run отдельный не нужен, Q1=C).
- Cost-asymmetry (Ops): defer до code-Moderator = ~90 дней неопределённости +
  принудительный ревью на `deferral_expires` 2027-03-02 без прироста информации;
  развертывание сейчас = один коммит.
- Presence-only предикат не создаёт circular self-validation (прецедент ca3-skipguard);
  canonical carrier остаётся `documentation-rules` §7.10, output-поверхности — производные.
- Scope маркеров ограничен тремя §7.10-поверхностями (не каждый роль-выход) —
  уважение BLG-sess-v3--1 (cognitive load solo-operator).
- Анти-phantom (BLG-sess-v3--6): sel-1 → `resolved` только с явной цепочкой; swi-3 →
  `open` (срыв `deferred_by` не auto-close), sel-2/sel-3 остаются genuinely open.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (dogfood=consumer-event для активации sel-2) | Agreed | легитимен по Q2=C+Q3=A при условии реального consumer-объекта (audit-файл) |
| SUBJ-002 (набор маркеров + носитель предиката) | Conditionally Agreed | presence-only предикат, запрет (ME) от prose, honest-limitation обязательна; canonical carrier §7.10 |
| SUBJ-003 (форма Changeset B) | Agreed | один атомарный коммит, 3 surface-поверхности, анти-phantom цепочка, swi-3→open |

## Conflicts & Disagreements
— None — (结构化 stance-сравнение по SUBJ: oppose отсутствует; единственный concerns
(R&S SUBJ-разряд) разряжен пакетом условий раунда 1.)

## Reservations
- R&S: gaming-surface остаётся — оператор может прочесть присутствие `(ME)` как
  evidence machine-enforcement, когда путь реально prose; смягчается обязательной
  honest-limitation строкой. Принято per Q5-подобной операторской терпимостью,
  детектируется audit-log replay.
- R&S: эффективность honest-limitation против suppression `(ME)` эмпирически не
  проверена (dry-run отменён оператором Q1=C); рекомендация оставить advisory-флаг
  до фактической демонстрации читаемости токенов.
- HCD: форма однострочной honest-limitation (~8 слов, §6.1 plain-Russian) —
  подтверждается оператором.

## Open Questions
- Токен-форма `(PP)` vs `[PP]` и нужен ли glossary-entry токенов до коммита — editorial,
  фиксируется коммитом B.
- Текстовка honest-limitation (`[PROSE POLICY — no independent machine verifier]` vs
  русская форма) — canonicalized или session-conditional (Ops Q1).

## Material Questions (per role)
- R&S: SUBJ-001 (подтверждение: operator-facing документ не трактует (ME) как machine-enforced), SUBJ-002 (fallback-mode guard — warning при (ME) под fallback-пином).
- HCD: SUBJ-001 (достаточность honest-limitation ~8 слов), SUBJ-002 (glossary-entry токенов до коммита).
- Architect: SUBJ-002 (фиксировать токен-форму сейчас vs editorial-коммит после dry-run).
- Ops: SUBJ-003 (текстовка honest-limitation; таймеры deferral_expires на sel-2/sel-3 после срыва ссылки).
Union для questionnaire (dedup, cap 3): Q1 форма/носитель токена; Q2 guard (ME)-под-fallback; Q3 текстовка honest-limitation.

## Action Items
1. **Changeset B commit (через Documentation Worker + operator approve):** токены
   `(PP)/(ME)/(LS)` на трёх §7.10-поверхностях (PRE-FLIGHT, WAL actionability, Selector
   audit header) + honest-limitation строка; НЕ трогать содержимое §7.10 (Changeset A).
   (orchestrator; P1)
2. **`tools/check_all.py`:** активировать `check_guarantee_marker` из REGISTERED STUB в
   **presence-only** предикат (проверка наличия маркера на guarantee-поверхностях; НЕ
   class-correctness) + prose-контракт строка в `tools/README.md` в том же коммите
   (AGENTS.md §1.7). Named owner: operator. (orchestrator; P1)
3. **Backlog patch (extract tool):** sel-1 → `resolved` с явной цепочкой
   (`reopen_applied: true`, `first_live_marker_at: SEL-SEL2-001`); swi-3 → `open`
   (срыв `deferred_by` без auto-close); sel-2 → снять `deferred_by: sel-1`,
   annotation `activated_via: first-live-marker-dogfood`, остаётся open как
   consumer-gated activation owner; sel-3 → снять `deferred_by`, остаётся open.
   (orchestrator; P1)
4. **Commit trailers:** `premise-shift: affects=sess-v3-sel-1-closure`,
   `relates-to: BLG-sess-sel-2, BLG-sess-swi-3`; one-line justification в commit message,
   почему dogfood (не code-Moderator) = activation event (ссылка Q2=C). (orchestrator; P1)
5. **Retroactive annotation (consensus Action Item 4, sess-v3-sel-1-closure):**
   pre-defer Selector-audit файлы → `guarantee_class: pre-defer` note. (orchestrator; P3)

## Task Findings
- [high] `(ME)` от prose-оркестратора без детерминированного компонента воспроизводит
  sel-1-класс; нейтрализуется presence-only предикатом + honest-limitation + запрет
  (R&S, Architect, Ops сходимость).
- [high] Presence-only vs class-correctness: активированный чекер обязан быть
  presence-only (прецедент ca3-skipguard), иначе circular self-validation (R&S).
- [high] Фантомный прогресс при закрытии sel-1 без цепочки `deferred_by` на
  sel-2/sel-3/swi-3 (BLG-sess-v3--6) (Architect, Ops, HCD).
- [medium] Срыв `deferred_by: BLG-sess-sel-1` на swi-3 при закрытии sel-1 должен вести
  swi-3→open, не auto-close (Ops, R&S).
- [medium] Scope маркеров ограничен тремя §7.10-поверхностями ради cognitive load
  solo-operator (BLG-sess-v3--1) (HCD).
- [low] Токен-форма и glossary-entry — editorial; не блокирует коммит.

## Project-Wide Findings
Gate (operator reply, ожидает): — (на этой сессии новых project-wide находок не
заявлено; конвергенция касается закрытия существующих sel-1/sel-2/sel-3/swi-3).
- No new cross-session findings (0 marks received, 0 retained).

## Post-Council Clarifications
- [x] Q1 (HCD, Architect): Зафиксировать ли токен-форму `(PP)/(ME)/(LS)` (и glossary-entry)
      в Changeset B сейчас, или отложить форму до отдельного editorial-коммита после
      dry-run обратной связи? · why: определяет состав коммита B · Options: [A
      фиксировать сейчас/B editorial-коммит позже/C форма не блокирует B] →
      **ответ оператора: A (фиксировать сейчас)**
- [x] Q2 (R&S): Добавить ли в presence-only предикат warning-finding, если `(ME)`
      встречается в сессии под fallback-пином (нет code-исполнителя)? · why: дешёвый
      guard против sel-1-регрессии без class-correctness · Options: [A да/B нет/C позже] →
      **ответ оператора: A (да)**
- [x] Q3 (Ops): Текстовка honest-limitation — канонизируется `[PROSE POLICY — no
      independent machine verifier]` (или русская форма §6.1), или остаётся
      session-conditional? · why: консистентность operator-facing строк · Options:
      [A канон EN/B канон RU/C session-conditional] →
      **ответ оператора: A (канон EN)**

## Escalation References
— None —

## Downgraded Critical Findings
— None — (R&S critical SUBJ-001 понижена самими ролями до high при принятии пакета
условий раунда 1, не протокольным downgrade.)

## Clarification Supplement Log
Answers: Q1=A (форма токена фиксируется сейчас), Q2=A (warning-finding под fallback-пином — да),
Q3=A (канон EN для honest-limitation). Dismissed: — none. Unresolved-archived: — none.
Delta table (learning round 1, single pass; ни один ответ не отменяет решение,
reopened_subjects = ∅, `VAL.amendment_contradiction` не поднят):

| Role | Subject | Pre | Post | Delta |
|---|---|---|---|---|
| Architect | SUBJ-002 | support (форма editorial/отложить) | support (Q1=A фиксирует форму сейчас) | none (answer-removal, не смена позиции) |
| R&S | SUBJ-002 | concerns (gaming residual) | support (Q2=A добавляет fallback-предикат guard) | concerns→support (условие разряжено ответом) |
| HCD | SUBJ-001 | support (honest-limitation условна) | support (Q3=A канонизирует EN-строку) | none |
| Ops | SUBJ-003 | support | support (Q3=A фиксирует текстовку) | none |

Consensus Document effective version: v2 (clarification-amended). Label: **Resolved**.
Operator APPROVE: `approve: пакет B — оживить проверку как «присутствие значка», значки
на трёх поверхностях, сессия sess-v3-sel-2-markers` (2026-12-02). Changeset B исполняется
после approve (Documentation Worker + extract tool, один атомарный коммит).

## Footer
Active BLG: BLG-sess-sel-1 → **resolved** (packet B approved 2026-12-02;
`first_live_marker_at: SEL-SEL2-001`); BLG-sess-sel-2 (open, activation owner, `deferred_by`
снят, activated_via first-live-marker-dogfood); BLG-sess-sel-3 (open, `deferred_by` снят);
BLG-sess-swi-3 (→ open, срыв deferred_by без auto-close); BLG-sess-v3--1/2/3/5/6 (open),
BLG-sess-fix-1/2/4/5/6/7 (open), BLG-sess-v3--4 (open). Resolved since previous session:
BLG-sess-sel-1 (packet B, operator approve 2026-12-02).
— Cost baseline: duration=135min · touchpoints=4 · replays=0 [no anomaly detected by
operator during observation; provenance: orchestrator wall-clock (engine materialization
2026-12-02T02:14Z → packet-B commit; operator-pause between checkpoints excluded from
active attention); touchpoints = 4 operator chat interactions (kickoff, §6.1 language-compliance
correction, checkpoint reply 1A/2A/3A+approve, continue), replays = 0 full Phase 3 reruns
observed; honest estimate per R4 cost-baseline contract]
