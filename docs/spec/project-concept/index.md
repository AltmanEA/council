# Council
<!-- @id: D-QJH2PF5DRX | @annotation: Conceptual definition of Council: purpose, the six core principles, and the scope boundary | @version: 1 | @status: draft | @changelog: applied a1-d-qjh2pf5drx -->
id: project-concept
Version: 0.4.0
Status: draft
Abstraction: conceptual
changelog-path: CHANGELOGS/project-concept.changes.md

## Purpose
<!-- @id: E-0WZ63RK3QQ | @annotation: What Council is: multi-agent decision framework at the design stage; consensus doc as primary artifact, English-only -->

A framework for collaborative decision-making among multiple AI agents when designing systems that combine humans, AI models, and algorithmic software. It is applied during the specification and module- or function-planning stage — defining behavior, interfaces, and implementation approaches without generating code.

The primary output artifact is a structured consensus document that records decisions, open questions, and a risk assessment. All artifacts produced by Council are written in technical English.

---

## Core Principles
<!-- @id: E-Y14E08D21C | @annotation: The six binding project principles cited by canonical bold name (multi-perspective, consensus, escalation, code-over-instruction, dynamic scenarios, …) -->

1. **Multi-perspective evaluation.** Each design artifact is analyzed independently by different roles before agreement is reached. This prevents the "blind spots" that inevitably arise from a single-perspective view of a task.
2. **Consensus before commitment.** A recommendation is not considered final until all participants converge or the escalation path is triggered. No single agent holds a monopoly on the decision.
3. **Escalation capability.** The system explicitly tracks situations where alignment is impossible and routes such issues to the human operator. Escalation is a normal outcome, not a failure.
4. **Iterative evolution.** Roles, protocols, and escalation rules are updated as the system is used. We start minimal and refine in practice.
5. **Code over instruction.** Whatever can be done with code is done with code —
   this is the end state of the system. During development the simplest variant
   is built first: an AI instruction (a prompt contract), refined together with
   code. Capabilities verified in real operation are converted into code; an AI
   instruction is a draft of a future code function.
6. **Dynamic scenario formation.** Pre-written rigid scenario catalogs are not
   used. Before a Council session, auxiliary agents run as service agents: a
   context collector gathers the information the task requires, and a task
   analyzer determines the Council participants — forming the scenario on the
   fly, subject to operator approval.

---

## Out of Scope
<!-- @id: E-YGKWERXBY6 | @annotation: Excluded capabilities: code generation/analysis, execution monitoring, general chat, project management beyond one task -->

- Software code generation or code analysis
- Code execution or runtime monitoring
- General-purpose chat or conversational AI
- Project management beyond the boundary of a single task

These capabilities may be built on top of Council, but they are not part of its core design.
