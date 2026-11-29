# Session Task Brief — Pre-Council Grill (Idea 1): Clarification Pass Before Phase 1

worktree-path: /home/pn/projects/council-dev
mode: dev-engine
engine: v0.6.1@ab9ae1f
date: 2026-11-26
session-id: sess-pre-council-grill
status: incomplete
archival-note: 2026-11-29 — abandoned early attempt (4 role reviews, no consensus-doc).
  Idea-1 was adopted and implemented via sess-pre-council-grill-v2 (consensus) +
  sess-pre-council-grill-impl (both completed, WIP [x]). Marked incomplete for the
  switch-over pre-flight (procedure step 1); non-blocking per consensus.

## Session Goal

Decide whether and how to introduce a clarification pass («прожарка» / Pre-Council Grill)
before Phase 1: service agents/roles formulate 3–5 prioritized clarifying questions for
the human developer; answers supplement the task brief before formal review starts.
Outcome: adopt/reject the idea and select one of the three implementation variants
(A / B / C) or a hybrid, with conditions.

## Task Under Discussion (verbatim idea)

**Idea 1: Прожарка перед консилиумом (Pre-Council Grill)**

Суть: Перед Phase 1 (Task Submission) Роли формулируют уточняющие вопросы для
человека-разработчика.

Анализ (автора идеи): Текущий протокол начинается с Phase 1 — человек уже подаёт задачу.
Pre-Phase 0 ограничен CA-1/CA-2 (контекст + анализ ролей). Введение «прожарки» требует
нового сервисного агента или сценария.

Варианты реализации:

- **Вариант А — Service Agent CA-3 (Task Clarifier)** ⭐ (рекомендуется автором).
  После CA-2 добавить CA-3, который получает task brief и проверяет его полноту по
  контрольному списку. Выдаёт 3–5 уточняющих вопросов, сгруппированных по приоритету.
  Человек отвечает — ответы дополняют task brief перед Phase 1.
  Плюс: не нарушает пятифазную структуру; Pre-Phase 0 расширяется сценарием.
  Минус: требует нового агента и сценария-«Grill».

- **Вариант Б — Split Phase 1.** Phase 1 разбивается: человек подаёт brief → Роли делают
  «clarification pass» (1 абзац + 1–2 вопроса) → человек отвечает → Phase 2.
  Плюс: Роли участвуют, вопросы более целевые.
  Минус: нарушает «Protocol structure immutability» (scenario §Non-negotiable
  Invariants #1). Требует изменения протокола.

- **Вариант В — Grill Scenario.** В `scenario/index.md` уже есть иллюстративный пример
  «Grill» — intense adversarial clarification mode. Формализовать сценарий как
  параметризуемый: при `scenario_id: grill` активировать CA-3 до Phase 1.
  Плюс: не трогает базовый протокол; reuse абстракции Scenario.
  Минус: требует реализации сценария в каталоге.

## Normative Constraints (read before reviewing)

- `docs/en/protocol-core/index.md` §Service Agents (CA-1/CA-2 contracts, Pre-Phase 0
  invariant, session economy: Simple/meta tasks skip CA-1/CA-2), §Pre-Phase 0.
- `docs/en/scenario/index.md` §Non-negotiable Invariants #1 (Protocol structure
  immutability — scenarios never insert/remove/reorder phases); §Scope (L16: scenarios
  «do not add preparatory pre-phases: Pre-Phase 0 is provided exclusively by the
  protocol via CA-1 and CA-2»; scenarios do not define new pre-phases); §Illustrative
  patterns («Grill» entry — explicitly NOT part of initial implementation); catalog
  invariants (fixed catalog at launch; operator-authored templates deferred until a
  governance model exists).
- `docs/en/project-concept` §Core Principles: Maximum simplicity; Code over instruction
  (service agents themselves are candidates for conversion to code upon verification);
  service agents are today AI instructions.
- Session economy: each added pre-phase agent costs tokens/latency on every session;
  the operator already reviews and approves the CA-2 scenario preview before Phase 1
  (a natural human checkpoint exists).
- Note: the idea text contains an internal contradiction the council must resolve —
  Variant A claims «Pre-Phase 0 расширяется сценарием», but scenario/index.md forbids
  scenarios from defining pre-phases; and Variant C («при scenario_id: grill активировать
  CA-3») conditions a protocol-level service agent on a scenario parameter, which
  inverts the declared dependency direction (CA-2 populates Scenario from task brief,
  not vice versa).

## Focus Areas

- [SUBJ-001]: **Value** — is the problem real (low-quality briefs → wasted rounds,
  information-gap escalations) and is a pre-Phase-1 clarification pass the right
  remedy vs. existing mechanisms (Open Questions in role output, operator pre-review,
  CA-1/CA-2, information-gap escalation)?
- [SUBJ-002]: **Variant A (CA-3 Task Clarifier)** — conformance with §Service Agents
  contract model (CA-3 as protocol-provided pre-phase vs «расширяется сценарием»
  contradiction), checklist provenance (who owns the completeness checklist),
  session-economy cost, placement of human answer loop in fallback mode.
- [SUBJ-003]: **Variant B (Split Phase 1)** — is it truly barred by immutability
  invariant, or is there a legitimate protocol-amendment path (protocol variants per
  scenario/index.md scope)? Should the invariant be amended instead?
- [SUBJ-004]: **Variant C (Grill scenario)** — does it actually conflict with
  «scenarios do not add pre-phases»? Can Grill be expressed purely as parameters
  (higher pre-phase round limits, stricter thresholds) without a new agent?
- [SUBJ-005]: **Risk of the clarification loop itself** — question fatigue, gaming /
  ceremonial answers, brief-quality theater; does the pass belong to service agents or
  to Roles (adversarial value vs neutrality of pre-phase agents)?
- [SUBJ-006]: **Adoption conditions** — if adopted: which variant, mandatory vs
  opt-in (scenario_id / task brief flag), exemption for Simple/meta tasks, artifact
  location (`sessions/<id>/service-agents/`?), minimal viable spec to write down and
  where.

## Questionnaire per Role

**Architect:**
- Q1: Where can a clarification pass live without breaking the declared dependency
  direction (protocol → CA-2 → Scenario) and the five-phase immutability?
- Q2: Which of the three variants composes best with the existing CA-1/CA-2 contract
  model, and what exactly in each spec text would have to change?

**Reliability & Security Specialist:**
- Q1: What failure modes does a human Q&A loop before Phase 1 introduce (stall,
  injection via free-form answers, false confidence from «clarified» briefs)?
- Q2: What does the information-gap escalation path already cover, and does CA-3
  duplicate or weaken it?

**Human-Centric Designer:**
- Q1: Will 3–5 prioritized questions per session feel like help or friction to the
  developer? What question budget and phrasing keeps it useful?
- Q2: Which variant produces questions the human can actually answer, given that
  pre-phase service agents (CA-3) see less context than reviewing Roles would?

**Operations Engineer:**
- Q1: Cost per session (tokens, wall-clock, human turnaround) of adding CA-3 to every
  session vs gating it behind a flag/scenario; what is the default?
- Q2: How is the Grill pass operated in fallback mode today (orchestrator-mediated
  questions, artifact storage, auditability), and what minimal spec makes it runnable?

## Output Limits

- Maximum findings per role: 5–7
- Maximum recommendations per role: 3–5
- Maximum open questions per role: 2–3
- Total output: ~150 lines per role — brevity encouraged.

## Expected Discussion Rounds

Medium task: 1 round (Phase 3), plus targeted resolution if a role blocks.

## Subject List

- `SUBJ-001`: Problem reality and value of a pre-Phase-1 clarification pass
- `SUBJ-002`: Variant A — Service Agent CA-3 (Task Clarifier)
- `SUBJ-003`: Variant B — Split Phase 1 / protocol amendment path
- `SUBJ-004`: Variant C — Grill as parameterized scenario
- `SUBJ-005`: Risks of the clarification loop itself (fatigue, ceremony, ownership)
- `SUBJ-006`: Adoption decision and conditions (variant, opt-in, exemptions, artifacts, spec home)

## Additional Context / Constraints

- Mode A (dev-engine): the council is conducted by the v1 engine (`.engine/ab9ae1f/`);
  `draft/` and `docs/en/` are the *object* of discussion, not the protocol.
- Current catalog stance is «fixed catalog at launch»; the Grill pattern is illustrative
  only (scenario §Illustrative patterns) — any adoption must say what spec change
  legitimizes it.
- Maximum simplicity (project-concept): an option «reject the idea / keep existing
  mechanisms» is legitimate and must be argued or eliminated explicitly.
- Critical findings require justification naming a concrete failure mode plus subject
  id; missing justification auto-downgrades to high.
