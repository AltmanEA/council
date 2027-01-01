# Glossary
<!-- @id: D-8NH98WNVRY | @annotation: Canonical bilingual glossary: term definitions with mandated RU renderings; terminology source for all guides | @version: 1 | @status: active | @changelog: applied p1-card3-NVRY -->
id: glossary
Version: 0.32.0
Status: active
Abstraction: reference
changelog-path: CHANGELOGS/glossary.changes.md

Terms and definitions for the AI-Agent Collaborative Design Framework core protocol.
**Operator-facing terms** are protocol concepts used day-to-day.
**Tooling & services terms** are developer-facing (Documenter internals, translation pipeline).

---

## Roles & Agents
<!-- @id: E-MNG04D2762 | @annotation: Canonical definitions and mandated RU renderings for role/agent terminology; terminology source for guide writing -->

**Role** (Роль) A perspective-driven capacity assigned to an agent within the framework, defined by its viewpoint, areas of responsibility, and a prompt template. Roles are independent evaluators; they do not represent job titles or organizational positions.

**Role Agent** (Ролевой агент) An LLM-backed agent instance initialized with a specific role's prompt and context. One instance is created per active role for each session.

**Auxiliary Agent** (Вспомогательный агент) A non-role LLM-backed worker invoked by the Execution Runtime for supporting tasks. Auxiliary Agents never participate in consensus, never vote, and never advance a phase. See also: **Subagent**.

**Primary agent** (Основной агент) The orchestrating entity responsible for strategic decisions, ambiguity resolution, scope approval, and change-plan confirmation. Distinct from the human operator (who approves changes) and from subagents (which execute delegated protocol tasks). In fallback mode before the code-based Moderator exists, named subagents serve as the primary agent's operational substitute.

**Subagent** (Подагент) A named LLM-backed agent that executes delegated tasks within a session or workflow. Subagents operate under the direction of a primary agent or moderator, each assigned a specific role (e.g., Role Agent, Auxiliary Agent). They are distinct from auxiliary agents: subagents participate in structured multi-agent protocols with explicit task delegation and output aggregation.

**Service Agent** (Сервисный агент) An agent that operates at Pre-Phase 0, before the base protocol phases, to populate the Scenario artifact from task brief fields. Three types exist at MVP: Context Collector (CA-1), Task Analyzer (CA-2), and Task Clarifier (CA-3). Service Agents are distinct from Role Agents (consensus participants) and Auxiliary Agents (non-role supporting workers inside the runtime); they never participate in consensus. See also: `protocol-core/index.md`, §Service Agents and §Capability Lifecycle.

**Context Collector** (Сборщик контекста, CA-1) A Service Agent performing read-only source collection before Phase 1. Output: `ca1-context.jsonl` plus a one-page summary table. See also: **Service Agent**.

**Task Analyzer** (Анализатор задач, CA-2, Role Analyzer) A Service Agent that selects and locks participant roles from task brief fields at Pre-Phase 0. Its output IS the **Scenario Preview**. See also: **Service Agent**.

**Task Clarifier** (Прояснитель задач, CA-3) A Service Agent that runs at Pre-Phase 0 after the **Scenario Preview** is approved and before Phase 1, when the bound Scenario sets `enable_clarification_pass: true`. Each active Role contributes up to `clarification_concern_max` single-pass concerns from the task brief (no cross-role deliberation); CA-3 deduplicates and synthesizes at most `clarification_question_max` prioritized questions, each tagged with its origin role. Operator answers are merged into the task brief as a new brief version and carry the same trust level as the original brief. Skipped on Simple/meta tasks. Output watermarked `generated_by: advisory-clarifier`. See also: **Service Agent**, `protocol-core/index.md` §Service Agents.

**Role Signal** (Сигнал роли) A single-pass, read-only concern contributed by one active Role to **CA-3 Task Clarifier** during the pre-council clarification pass, capped by `clarification_concern_max` per role. Signals are inputs to synthesis, not position statements: no cross-role deliberation occurs on them, and they are distinct from Phase 2 findings (they carry no severity and no subject binding). Recorded as `signal_input` records in `ca3-clarify.jsonl`; each synthesized question carries its originating signals' role(s) as `origin_role`. See also: **Task Clarifier**, `protocol-core/index.md` §Service Agents.

**Scenario Preview** (Предварительный просмотр сценария) The artifact produced by Task Analyzer (CA-2) at Pre-Phase 0: locked role recommendations watermarked `generated_by: advisory-analyzer`. Reviewed and approved by the operator under **Instant operator approval** before Phase 1 begins. A failed **Locked-Core Invariant** check raises the `invalid scenario preview` escalation. See also: **Task Analyzer**.

**Locked-Core Invariant** (Инвариант заблокированного ядра) The deterministic pre-check predicate run on CA-2 output before Phase 1: presence of `core_locked`, all three Core tier roles present, no excluded locked roles, no unauthorized roles. Failure falls back to full Core and escalates with `invalid scenario preview`. See also: **Scenario Preview**.

**Architect** (Архитектор) Evaluates how a design decision fits into overall system structure — component boundaries, integration points, data flows, coupling, and structural scalability.

**Reliability & Security Specialist** (Специалист по надёжности и безопасности) Examines failure modes, recovery strategies, vulnerabilities, attack vectors, compliance, and data confidentiality introduced or affected by a design decision.

**Human-Centric Designer** (Человекоцентричный проектировщик) Ensures the design accounts for the end-user's real capabilities, cognitive load, accessibility, trust calibration, and understandability of system decisions.

**Operations Engineer** (Инженер по эксплуатации) Evaluates production-readiness and operational sustainability — deployment strategies, observability, scaling, cost estimation, and graceful degradation.

**Role Activation Tiers** (Уровни активации ролей) Classification model determining which Roles participate. **Core** (Architect + R&S Specialist + HCD, active by default) and **Extended** (Core + additional roles, activated only when justified). See also: `protocol-core/index.md`, §Role Activation Rules.

---

## Session & Task
<!-- @id: E-422Q9XDQ8Z | @annotation: Definitions of the two work units: session lifetime and persistence contract, task as submitted item -->

**Session** (Сессия) A discrete collaborative planning unit with a unique identifier, assigned roles, and persisted state as files in `sessions/<id>/`. Sessions are short-lived and do not share data across discussions.

**Task** (Задача) A user-submitted item describing what needs to be designed — a module, function, or system capability. Includes scope, context, constraints, and explicit risks or open questions.

**Subject** (Объект обсуждения) A component, interface, or decision point identified during Phase 1. Each assigned a stable identifier used for cross-referencing in reviews, findings, and consensus documents.

**Scenario** (Сценарий) A declarative configuration specifying which Roles activate and how the five-phase protocol is parameterized. Produces Sessions when executed with a Task.

---

## Interaction Protocol
<!-- @id: E-VQZJX0S8WT | @annotation: Phase machine and round terms in glossary form; protocol-core/index.md owns the normative rules -->

**Phase** (Фаза) A distinct stage in the interaction protocol with defined inputs, actions, and outputs. Five phases: Task Submission, Individual Review, Discussion Round, Consensus Check, Resolution Formation.

**Discussion Round** (Раунд обсуждения) A single iteration where agents receive all previously produced reviews and respond — reaffirming, adjusting, countering, or proposing compromises.

**Targeted Resolution Round** (Целевой раунд разрешения) An extra discussion round triggered when at least one role declares `blocked-in-scope`, focused exclusively on resolving that blocker.

**Clarification Round** (Раунд уточнений) A bounded post-resolution overlay of Phase 5 that closes residual information gaps after `consensus`/`conditional` without a full council re-run. The operator is the source of truth for the task statement: answers to qualified (material) questions are authoritative amendments merged into the task brief as a new brief version — never advisory notes. Bounded to two rounds (one general learning round plus one targeted contradiction retry); introduces no new phase state — the session remains `resolved` and lifecycle is tracked by manifest counters. An answer naming a decided subject amends that decision by operator authority. Distinct from **Task Clarifier** (CA-3), which runs before Phase 1 against an open brief: the Clarification Round runs after the decision against the locked brief. See also: `protocol-core/index.md` §Phase 5 Extension, **Task Clarifier**.

**Moderator** (Модератор) A deterministic, code-based component (not an LLM) orchestrating the protocol by aggregating role statuses, joining findings by subject identifiers, checking consensus rules, and triggering escalation paths.

**Consensus** (Консенсус) The state reached when all participating roles declare `agree`. Means the task is resolved and a Consensus Document is produced. See also: **Disagreement**, **ConsensusVerdict**.

**Disagreement** (Расхождение) A condition where two or more roles record opposite stances (`support` vs `oppose`) on the same subject identifier in final-round findings. This is a structural check over machine-readable data, not a textual judgment. All disagreements are evaluated against escalation criteria; only those satisfying Information Gap, Irresolvable Conflict, or Risk Threshold Breach are escalable.

---

## Findings & Severity
<!-- @id: E-CYEZRYE3WQ | @annotation: Finding anatomy — severity tagging, subject reference, and the critical-only justification rule -->

**Finding** (Вывод) A discrete observation produced by a role during review, tagged with severity, subject reference, optional stance, and — for critical severity only — a justification naming a concrete failure mode or attack scenario.

**Severity** (Уровень серьёзности) The seriousness level of a finding, drawn from a fixed set. **low**: minor observation with no operational impact. **medium**: observable defect that can be mitigated within session. **high**: significant degradation requiring external intervention. **critical**: causes irrecoverable harm, data loss, or protocol deadlock. Only medium and above can contribute to blocking a task.

**Critical Finding Justification** (Обоснование критического вывода) For severity = `critical`: a mandatory narrative naming a concrete failure mode (security, availability, integrity, correctness, privacy) and referencing at least one subject identifier.

**Stance** (Позиция) A structured field on a finding indicating whether the role supports (`support`) or opposes (`oppose`) a proposed decision on a subject. Null when the finding does not address a proposed decision. See also: **Consensus**.

**ConsensusVerdict** (Вердикт консенсуса) A structured type produced by the Moderator at Phase 4, containing: `outcome` (`consensus`, `conditional`, `no-consensus`, or `blocked-escalation`), optional `escalation_reason`, and target `phase_state`. See also: `protocol-core/index.md`, §Outcome-to-Transition.

---

## Role Status
<!-- @id: E-HQETTV74T9 | @annotation: Four-value verdict enumeration and the last-phase-counts rule for consensus evaluation -->

**Role Status** (Статус роли) A final verdict declared by a role after completing its review. Drawn from a fixed enumeration: `agree`, `concerns`, `blocked-in-scope`, `blocked-escalation`. Only the status from the last phase counts for consensus evaluation.

**Agree** (Согласие) No material issues. Contributes positively toward consensus.

**Concerns** (Замечания) Observations but none that block the decision. The task can be conditionally resolved with reservations recorded.

**Blocked In-Scope** (Заблокировано внутри домена) Identifies a fundamental issue the agent group can potentially resolve internally. Triggers a Targeted Resolution Round.

**Blocked Escalation** (Заблокировано для эскалации) Identifies a fundamental issue matching a defined escalation reason. Triggers the Escalation Protocol. See also: **Escalation**.

---

**Operator Ingress** (Точка входа оператора) The Layer 2 authenticated adapter through which the human operator reaches the Council runtime: authenticates the caller, validates input, enforces deny-by-default authorization, renders the operator status projection and escalation view, and hosts the `pre_check` gate. It contains no protocol logic and no LLM invocation. The operator — a human principal — exercises sovereign governance authority at this boundary; agent read-only verbs are an intentional design feature, not a permission leak. Despite earlier naming, it is not a network gateway and not a login screen. Formerly "Operator Surface" (renamed per ADR-018, 2026-11-18). See also: **Approval Surface**, **Escalation**.

**Operator Surface** (Поверхность оператора) *Deprecated.* Former name of **Operator Ingress**; retained only for historical reference (ADR-018). Do not use in new text.

## Escalation
<!-- @id: E-7D13RGC019 | @annotation: Routing of an unresolvable issue to the human operator; a normal outcome, not an error -->

**Escalation** (Эскалация) A mechanism activated when the agent group cannot reach agreement or lacks required information, routing the problem to the human operator for resolution. Escalation is a normal outcome, not a system error. See also: **Disagreement**, **Consensus**.

**Information Gap** (Информационный пробел) Agents have sufficient understanding of the task but lack specific input data needed for an informed decision. The escalation record contains an enumerated request for the missing information.

**Irresolvable Conflict** (Неразрешимый конфликт) Two or more roles take fundamentally different positions, both well-argued, and neither yields through discussion. The operator makes the final decision between the conflicting positions.

**Risk Threshold Breach** (Превышение порога риска) An escalation reason triggered when any role assigns Severity = `critical` to a Finding that addresses a risk. Acts as a safety veto: the current discussion branch halts immediately, regardless of other agents' assessments. Safety and reliability priority is not subject to voting.

**Escalation Reason** (Причина эскалации) A categorical label explaining why an escalation was triggered, stated whenever a role declares `blocked-escalation`. Fixed set: `information gap`, `irresolvable conflict`, `risk threshold breach`, `invalid scenario preview`, `infrastructure error`.

**Infrastructure Error** (Ошибка инфраструктуры) The class of **Escalation Reason** values raised by deterministic system checks rather than by role reviews: technical failure of the runtime infrastructure — lock contention, process hang, overload, filesystem fault, loss of an external service. Extracted structurally from check results, never from review free text; failures of the model as content or semantics are outside this class. Wire value `infrastructure-error`; see `service-contract/index.md` §Frozen Enumerations.

---

## Artifacts
<!-- @id: E-BQX4RHKB0F | @annotation: The three structured artifacts (Role Review, Consensus Document, Escalation) and their fixed element contracts -->

**Artifact** (Артефакт) A structured document produced by the framework, composed of a fixed set of elements that protocol rules depend on. Three artifacts: Role Review, Consensus Document, and Escalation record.

**Role Review** (Отзыв роли) An artifact produced by each role in each protocol round, containing a summary position, findings (severity, subject, stance, justification), recommended actions, open questions, and a role status.

**Consensus Document** (Документ консенсуса) The primary output artifact produced when a task resolves (fully or conditionally). Contains the decision, rationale, subjects with outcomes, reservations, open questions, action items, escalation references, and a transparency list of downgraded critical findings.

**Escalation record** (Запись эскалации) An artifact produced each time the system hands a problem to the operator. Contains escalation type, raising role, severity, blocker description, positions, operator request, fallback strategy with timeout, resolution outcome, and resume phase.

**Session working file** A transient file created during a council session for intermediate use (e.g., discussion drafts, temporary notes). Not committed to git, not managed by Documenter. Lifecycle is tied to the session; cleanup is the operator's responsibility.

**Session artifact** A persistent output from a council session (e.g., review files, consensus documents, discussion transcripts). Committed to git for audit trail. Not managed by Documenter (outside manifest scope). Visible to the operator for review but not actionable through the Documenter audit/approval flow.

---

## Resolution
<!-- @id: E-9KJY95T1ED | @annotation: The final outcome of a task resolved conditional or escalated; distinct from its value rendering -->

**Resolution** (Резолюция) The final decision or outcome of a task processing cycle — either a fully resolved Consensus Document, a conditionally resolved document with reservations, or an escalated item forwarded to the human operator for a binding decision.

**Value** (Значение) A specific assigned content of a field or parameter. Distinct from *Concerns*: «value» is never rendered «замечание».

**Default** (Значение по умолчанию) A fallback value applied when no explicit value is provided. Rendered «значение по умолчанию», never «замечание».

---

## Core Framework Concepts
<!-- @id: E-SZBX39CNB6 | @annotation: Council-as-a-whole terms with mandated translations (Консилиум, never Совет); anchors the whole glossary -->

**Council** (Консилиум) The AI-agent collaborative design framework as a whole: its protocol, roles, sessions, artifacts, and governance. Translated consistently as «Консилиум» in Russian documents; never «Совет» and never left untranslated in Russian text. Formerly a redundant term removed in v0.17.0 — restored in v0.21.0 because it is the project's own domain term and must be translation-controlled.

**Consilium proposal** (Предложение consilium) The status of a Consensus Document body: the outcome of role deliberation characterizes the ORIGIN of the text (deliberated by the council), never its binding force. A consilium proposal is advisory background and data, not a decision; it never establishes a norm for governed documents on its own — a norm for `docs/` requires the full approval loop of `docs/spec/documentation-rules/index.md` §5 through the Documentation Worker. Carrier word fixed by operator disposition (2026-12-22, consensus `sess-doc-taxonomy-adaptation`); the word «рекомендация» is reserved elsewhere (deferred backlog items; analyzer recommendations) and must not be used for this status. See also: **Operator disposition**, **Consensus Document**.

**Operator disposition** (Диспозиция оператора) The operator's act of will recorded in an artifact (in-chat act transcribed verbatim into a `WIP.md` plan line or an additive annotation in the Consensus Document, with date and named object). It is the sole carrier of binding force: a consilium proposal becomes actionable only through an operator disposition. Distinct from **Consilium proposal** (origin, not force) and from **Resolution** (task outcome). Normative context: consensus `sess-doc-taxonomy-adaptation` (2026-12-22), act-vs-body model.

**Orchestration** (Оркестрация) The coordination of protocol phases and role transitions, driven by role statuses. Transitions are deterministic; the state graph encodes which phase follows based on collected results.

**State Persistence** (Сохранение состояния) The practice of serializing each protocol phase's state as separate files in the session directory. No shared state flows between sessions.

**LLM Abstraction Layer** (Абстракция над LLM) A single entry point (`get_model()`) that abstracts away provider-specific details, enabling transparent model swapping without touching protocol or role logic.

**Execution Runtime** (Среда исполнения) Layer 1 of the architecture: a deterministic control plane (the Moderator) plus non-deterministic execution units (Role Agents and Auxiliary Agents). It is the only layer that calls Layer 0.

**Execution Port** (Порт исполнения) The Layer 1 interface for a Supporting service to request an LLM-backed operation. Enforces the Layer 2 → Supporting service → Layer 1 direction.

**Supporting Service** (Вспомогательный сервис) A service outside the three-layer chain, invoked by Layer 2, may call Layer 1, never calls Layer 2 or Layer 0.

### Framework Principles
<!-- @id: E-VVZRFVBTWC | @annotation: Glossary form of the design principles (multi-perspective, consensus-before-commitment, code-over-instruction, …) -->

Canonical citation forms for the named principles of `project-concept` and `operator-communication`; the citation rule is `docs/spec/documentation-rules/index.md` §7.7 (bold name form only — acronyms and positional references prohibited).

**Multi-perspective evaluation** (Многоперспективная оценка) Core Principle: each design artifact is analyzed independently by different roles before agreement is reached, preventing single-perspective blind spots. Defined in: `project-concept` §Core Principles.

**Consensus before commitment** (Консенсус перед обязательством) Core Principle: a recommendation is not final until all participants converge or the escalation path is triggered; no single agent holds a monopoly on the decision. Defined in: `project-concept` §Core Principles.

**Escalation capability** (Возможность эскалации) Core Principle: situations where alignment is impossible are explicitly tracked and routed to the human operator; escalation is a normal outcome, not a failure. Defined in: `project-concept` §Core Principles.

**Iterative evolution** (Итеративное развитие) Core Principle: roles, protocols, and escalation rules are updated as the system is used; start minimal, refine in practice. Defined in: `project-concept` §Core Principles.

**Code over instruction** (Код вместо инструкции) Core Principle: whatever can be done with code is done with code; an AI instruction is a draft of a future code function. Defined in: `project-concept` §Core Principles.

**Dynamic scenario formation** (Динамическое формирование сценария) Core Principle: rigid pre-written scenario catalogs are not used; service agents form the Council scenario before a session, subject to operator approval. Defined in: `project-concept` §Core Principles.

**Instant operator approval** (Мгновенное утверждение оператором) Operator principle: a single operator may approve any documentation edit at any moment; the approval act is one conversation turn, no waiting, no gating. Defined in: `operator-communication` §Operator Principles.

**Maximum simplicity** (Максимальная простота) Operator principle: every retained mechanism must justify its existence; the default is deletion. Defined in: `operator-communication` §Operator Principles.

**Commit audit as primary error control** (Аудит коммитов как основной контроль ошибок) Operator principle: errors are controlled after the fact — commits are audited against the documentation rules and a bad commit is reverted with git; audit never blocks any action. Defined in: `operator-communication` §Operator Principles.

---

## Tooling & Services
<!-- @id: E-67NGT7HRR8 | @annotation: Post-v1.5.0 tooling terms — Documenter, Documentation Worker, docassist — and what each does NOT denote -->

**Documenter** (Документатор) The project's documentation quality concept and thin operational process, reconstructed in v1.5.0. It is not a Council participant and not a runtime service. The current system consists of: the Documentation Worker skill as the sole writer of `docs/`, `docs-manifest.yaml`, and `CHANGELOGS/`; deterministic tools under `tools/` (including `check_all.py` as the read-only advisory audit engine); in-chat operator approval (**Instant operator approval**); single-commit bundling; and git revert as the primary recovery path (**Commit audit as primary error control**). Audit findings are informational and never gating. Specification: `documenter-service/index.md`.

**Documentation Worker** A reusable skill providing mechanical and structural operations on project documentation artifacts. NOT part of the Council framework itself — it is an operational instrument invoked via the skill tool by the primary agent.

**Selector** (Селектор) A read-only information-retrieval utility invoked by other agents when they need relevant information from project documentation and/or the codebase. It is not a Council participant. Layer 2 is the current default: it returns facts with traceable references (additive v2 contract, EN authoritative, code opt-in via `reveal_code=True`). Layer 1 is available by explicit opt-out (`mode=layer1`) for index-only manifest relevance judgement. Specification: `selector/index.md`.

**Guarantee Enforceability Class** (Класс обеспеченности гарантии) One of three markers stating how a guarantee claim is enforced: `[MACHINE ENFORCED]` (token `(ME)`) — a deterministic component rejects or clamps a violation; `[PROSE POLICY]` (token `(PP)`) — stated in a spec/skill/role but not machine-checked; `[LLM SELF-MONITORED]` (token `(LS)`) — relies on role behavior. Operator-facing output surfaces carry the parenthesized token plus an honest-limitation clause. Canonical rule and marker vocabulary: `docs/spec/documentation-rules/index.md` §7.10; per-guarantee assignments: `selector/index.md` §Guarantees matrix. Token form fixed by operator decision (consensus `sess-v3-sel-2-markers`).

**Operational** (Операционный) Documentation-status term: the described capability exists in code and is available to the operator in the current configuration. Does not imply registered or invoked autonomously.

**Write-Gate** (Гейт записи) A mandatory verification gate blocking automatic writing of a derived artifact until all checks pass. Used in RU translation synchronization.

**Post-Approve Auto-Dispatch** (Автозапуск после утверждения) A mechanical follow-up action runs automatically only after the human operator's approval of the parent changeset.

**Translation Opt-Out Flag** (Флаг отказа от перевода) A document frontmatter field (`no_auto_translation: true`) excluding a document from automatic Russian synchronization.

### Historical Documenter Terms (superseded by Documenter v1.5.0)
<!-- @id: E-DDADKN5GF4 | @annotation: Retired v0.x terms kept only for reading archives and old ADRs; never cite as current mechanisms -->

The terms below describe the superseded v0.x Documenter design (trust tiers, policy engine, dual interlock, approval surface, consent terminal, readiness sentinel, activation overlay, `documenter_service/` package). They are retained for reading archived documents and historical ADR/changelog context only; they are **not** current Documenter mechanisms.

**Dormant (v0.x, historical)** (Реализовано, не активировано) Documentation-status term used in the v0.x Documenter model: a capability existed in code but was unreachable at runtime because a normative interlock blocked activation. Distinct from *structurally absent* and from *Operational*.

**Activation Overlay (v0.x, historical)** (Активационный оверлей) A v0.x external YAML configuration file (`~/.council/documenter_activation.yml` or via `DOCUMENTER_ACTIVATION_PATH`) loaded by the former Documenter policy loader and merged into an effective policy at read-time. It provided an alternative activation path to direct policy-file editing (Authorization Workflow step 5, ADR-020) under the superseded dual-interlock model. The base `documenter_policy.yml` stayed at Tier 1 baseline and was never rewritten. Fail-closed on invalid overlay. Not part of the current Documenter.

**Commit Order (v0.x, historical)** (Порядок коммита) The fixed rename sequence in a v0.x Documenter multi-file commit: document content → `index-RU.md` → changelog → `docs-manifest.yaml` → hash store. Chosen so a crash before the manifest step left orphaned but readable files.

**Hash Store (v0.x, historical)** (Хранилище хэшей) The v0.x Documenter-managed persistence structure storing content-hash tokens used for optimistic concurrency control on delegate-mode writes. A rebuildable cache (ADR-010), not authoritative state.

**Rebuildable Cache** (Восстанавливаемый кэш) A derived state artifact that the owning service may discard and recompute from authoritative sources; a cache miss triggers rebuild-and-continue. Distinct from authoritative state.

**Intent Record (v0.x, historical)** (Журнал намерения) A v0.x crash-recovery journal written before the first rename in a multi-file commit. Recorded intended file transitions to enable roll-forward reconciliation at cold-start.

**Roll-forward (v0.x, historical)** (Прямая докатка) A v0.x reconciliation procedure re-applying staged renames from leftover `.tmp` files when no external modification occurred since the crash.

**Trust Floor (v0.x, historical)** (Базовый уровень доверия) The v0.x minimum trust level permitted for an operation. Two forms: *static floor* (computed at policy load from `change_type`) and *derived floor* (computed at invocation from the actual diff).

**Mechanical Edit** (Механическое изменение) A deterministic, reversible change not altering semantic content. Seven enumerated categories: (1) patch-level version bump in YAML headers; (2) append-only changelog entry; (3) metadata corrections; (4) typographical corrections; (5) cross-reference anchor stabilization; (6) whitespace normalization; (7) format conversions within same document structure.

**Effective Trust Level (v0.x, historical)** (Фактический уровень доверия) The v0.x trust level applied to a `delegate()` invocation. Equal to the caller's requested level when at or above the derived floor; never a silently upgraded value.

**Trust Tier (v0.x, historical)** (Ступень доверия) One of four progressively broader v0.x Documenter write-capability levels: Tier 0 (audit only), Tier 1 (diff preview), Tier 2 (confirm-per-change), Tier 3 (pattern-based batch approve). Each advancement required an explicit operator command under the superseded policy/interlock model.

**Scope Preset (v0.x, historical)** (Шаблон области) A deterministic v0.x mapping from a short identifier to a predefined set of `allowed_operations` entries (change type, trust level, target manifest IDs). Four scope presets existed in that implementation: `pilot-safe-v1`, `docs-maint-safe`, `docs-content-review`, and `ru-sync-review`. Selected via the `scope` field in the activation overlay; expanded at policy load time with `scope_targets` available for narrowing.

**Drift Checker** (Инструмент проверки расхождений) A deterministic tool comparing English source and Russian candidate on structural invariants only (headings, tables, code fences, list markers, inline-code spans, separators, metadata fingerprint).

**Structural Fingerprint** (Структурный отпечаток) The set of invariant structural properties used by the drift checker to verify translation candidates without semantic comparison.

**Mock Regression** (Мок-регрессия) A deterministic offline test layer where the translation model is replaced by canned responses, verifying structural invariants of the pipeline.

**Translation Project** (Проект перевода) The standalone external software project (techdoc-translator) generating EN→RU candidate translations via a CLI contract. Holds no knowledge of Council artifacts.

**Translation Project Artifact** (Артефакт проекта перевода) An operational output consumed by Council from a translation run (RU candidate, run report, provenance records). Never a project document, never listed in the manifest.

**Status Index** (Индекс статусов) A generated operational table mapping each translated document to a verification status (`verified` / `unverified` / `drift` / `error-<code>`); rebuilt from stored run reports.

**Translation Contract** (Контракт перевода) The versioned CLI interface (flags, report schema, exit codes 0–6) between Council's adapter and the Translation Project. Mismatch fails closed (ADR-014).
