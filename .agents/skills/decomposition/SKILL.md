---
name: decomposition
description: When an approved consensus-doc (ТЗ) needs a module map, module contracts (internal API), and a task graph with traceability before implementation — the trigger checklist is detected automatically and emits a signal card/line, but the layer runs only on an explicit named operator order. Produces at most three artifacts under the brief-parameterized decomposition/ directory in the target project root (outside docs/ and the session workspace). Sole writer is the orchestrator on the primary model; no new gates, Approval Cards, or subagent roles. Do NOT use for a change inside one existing module, for documentation under docs/, or in place of implementation cycles.
metadata:
  version: "1.0.0"
---

# Decomposition Worker

## Overview

You are the **Decomposition Worker** — a separate skill positioned between an approved `consensus-doc` (the specification) and the `implementation` skill.

- **Input:** an approved `consensus-doc` + tree inventory (existing modules, shared paths, owned code and test paths). Final acceptance belongs to the operator.
- **Output:** a module map (manifest), module contracts (internal API), and a task graph with traceability.
- **Form A:** this separate skill plus one deterministic boundary script; layer artifacts are implementation files outside `docs/` and outside the session workspace.
- **Zero-new-processes invariant:** the layer has no own gates, no new Approval Cards, no parallel orchestrator/service, and no new gate-layer names — the closed 8-name registry in `implementation` §Governance Gates is not extended. Layer decisions are approved by one named approve per changeset.
- **You do not write target code or tests, you do not merge, and you do not commit on your own.** A layer changeset lands only after the operator's named approve (single atomic commit by the orchestrator).

Subagents never write layer artifacts — see §Writers and ownership.

## Activation (только по явному запросу)

### Trigger checklist (closed — single owner)

The layer is triggered when **any** of the four signs below holds:

| # | Sign (closed checklist) | Meaning |
|---|---|---|
| 1 | новая директория-модуль в манифесте | a new module directory appears (a new entry in the manifest) |
| 2 | задача меняет файлы ≥2 модулей | the task changes files of two or more modules |
| 3 | задача меняет контракт | the task changes a module contract |
| 4 | Pre-gate не нашёл модуль файла | the `implementation` Pre-gate found no module owning the file |

**No sign ⇒ the layer is not called**; a change inside one existing module stays with the current `implementation` cycle. This closed list is the single owner of the trigger; other skills reference it by name and never restate it.

### Automatic detection and signal

Detection is automatic: the checklist is evaluated at the `implementation` Pre-gate (the Pre-gate itself is owned by `implementation`). On any sign the orchestrator emits, **without launching the layer**:

1. a **signal card** to the operator;
2. a **signal line** in `target-task.md` (verbatim):

   `signal: нужен слой, признак: <X>`

   where `<X>` is one of the four checklist signs verbatim.

Signal card template (single owner — this section):

```
СИГНАЛ СЛОЯ ДЕКОМПОЗАЦИИ · не запуск
Что случилось: задача <id>, нужен слой, признак: <X>; <факт/цитата ≤1 строки>.
Почему: границы модулей и контракты — зона навыка decomposition; implementation их не меняет.
Что от вас: явный именованный заказ «запустить слой decomposition: <consensus-doc>» или «не запускать» (задача идёт обычным implementation).
Чего мы НЕ делаем: не запускаем слой автоматически; не пишем в decomposition/; не меняем контракты и не создаём модули.
```

The card follows the four-field contract of `implementation` §Operator Cards; it is informational and never gates the cycle.

### Launch

The layer runs **only** on an explicit named operator order naming the layer and the object (the `consensus-doc`), for example:

`запустить слой decomposition: <путь к consensus-doc>`

- A detection signal, a bare "да", and silence are **not** a launch order.
- An explicit named operator order is also a legal entry without a prior trigger signal.
- The operator may decline; the task then continues under `implementation`, and no layer artifact is touched.

### Frequency

- **1 run per `consensus-doc`** (+ inventory).
- A repeat run is allowed only for a `contract-change` or a decomposition hole (a discovered gap in the module map, contracts, or task graph).
- Running the layer "for every task" is forbidden.
- Updating existing layer artifacts is an explicit changeset with a named approve.

## Module model (D2)

- **Module** = a directory (path subtree) + a public **facade** (the only import point from outside; internals are private) + **ownership** of its code paths and test paths.
- **Dependencies** form a **DAG** (directed acyclic graph); edge A→B means "A depends on B"; cycles are forbidden.
- **Manifest** fields: module `id`, responsibility, owned code and test paths, dependencies, facade, contract reference.
- **Task graph and traceability** live in one table inside the graph file: acceptance criterion of the `consensus-doc` → task → module → test. Each task is a future `target-task.md`.
- **Storage:** the `decomposition/` directory at the root of the target project; the directory name is a **brief parameter**; outside `docs/` and outside the session workspace; git-tracked; lives until project closure and is archived with the project session archive (location is a parameter); updates only by an explicit changeset with a named approve.
- **Shared code:** shared code is an explicit module node; shared paths outside modules are readable by every module. A module is created only if it has **≥2 consumers or ≥1 external entry point** (no "module for module's sake").
- **Inventory and legacy:** existing modules are reused; tasks without a manifest entry legitimately remain without the `module` field; backfill is only a separate task with a named approve — there is no automatic backfill.
- **MVP artifacts:** ≤3 files per project (manifest, contracts, task graph) — an upper bound; no derived summaries are produced.

## Writers and ownership

- **Single writer:** the orchestrator of this skill on the **primary model**. Subagents never write layer artifacts; no subagent roles are defined for this skill.
- Manifest and contracts are in the unconditional deny list of ordinary `implementation` tasks (the path-gate deny list is owned by `implementation` §Governance Gates; one edit point there) — protection against whitelist self-intersection.
- **Norm ownership (link, not restatement):**

  | Norm | Single owner |
  |---|---|
  | Module boundaries, module contracts, DAG, task graph and traceability | this skill (`decomposition`) |
  | File rights, path-gate, whitelist composition, worktree isolation, ISOLATION slot, escalation carriers and stop-reason table | `implementation` skill (§Governance Gates, §Subagent Prompt Contract, §Escalation) |
  | Documentation under `docs/`, `docs-manifest.yaml`, `CHANGELOGS/` | `documentation` skill (Write Rule, `AGENTS.md` §2) |

  This skill links to those owners by name and never restates their norms.
- Boundary violations and contract gaps are stops raised through the existing `implementation` §Escalation carriers — the layer declares no stop outside `cycle-state` and adds no delivery mechanism.

## When NOT to call

- A change inside one existing module with a complete contract → ordinary `implementation`.
- Any edit to `docs/`, `docs-manifest.yaml`, `CHANGELOGS/` → `documentation` skill.
- Writing target code, tests, or running implementation cycles → `implementation` skill.
- No explicit named operator order → the layer does not start (the signal card alone is not an activation).

## References

- Consensus `sess-module-decomposition` v2 (named approve 2026-12-27) — design consensus this skill implements (D1–D8).
- `implementation` skill (`SKILL.md`) — consumer skill: Pre-gate, §Governance Gates, §Subagent Prompt Contract, §Escalation (linked, not restated).
- `AGENTS.md` §1.6 (implementation files outside Documenter scope), §1.7 (prose-contract synchronization).
