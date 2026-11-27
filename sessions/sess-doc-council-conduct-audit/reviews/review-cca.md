# Contract Conformance Auditor Review

## Summary Position
Движок draft-rehearsal-1 содержит три критических/высокосредних дефекта расхождения с контрактами — два имени артефактов в trace-слое и одно поле SessionManifest без явного перечисления всех требуемых полей; остальные расхождения носят advisory характер (restatement drift без потребительского эффекта).

## Key Findings

- [severity critical] **DEFECT (behavioral)** `SUBJ-004` — Имя артефакта CA-3: engine использует `ca3-clarify.jsonl` (index.md строки 137, 143), что согласовано с сервис-контрактом (service-contract §Ca3ClarifyRecord, строка 137) и protocol-core §Service Agents (строка 112). **Однако** engine/index.md строка 156 записывает trace-рекорды каждого вызова CA-3 в `sessions/<id>/service-agents/ca-run.jsonl` как `sequence_id` (monotonic), тогда как protocol-core §Service Agents (строка 116) описывает `ca-run.jsonl` как единый logtrace со структурой `timestamp, agent, input_hash, output_hash, decision, operator_overridden`. В engine используется **иная схема записи**: запись идёт через append-only JSONL с `sequence_id`, что читается инструментами (`check_all.py`, advisory gap-валидация sequence_id в Ca3ClarifyRecord, service-contract строка 139-142) — **расхождение схемы чтения tooling**. Это меняет парсинг: инструменты ожидают поля Ca3ClarifyRecord, а получают поля каRunTraceRecord.

- [severity high] **ADVISORY (restatement)** `SUBJ-003` — Syntax formatting of operator verb block differs slightly between engine/index.md (line 228: `APPROVE: 1 3 · DISMISS: 2 · DEFER: 4`) and protocol-core §Phase 5 Extension (line 254: `APPROVE: <n…> · DISMISS: <n…> · DEFER: <n…>`). No behavioral effect if the parser accepts space-separated integers either way.

- [severity medium] **DEFECT (behavioral)** `SUBJ-003/SUBJ-004` — Поля SessionManifest `supplement_rounds_used`, `supplement_rounds_max`, `learning_complete`, `questionnaire_version` упоминаются в engine/index.md (строки 259, 278-282) как tracking counters Clarification Round lifecycle, но в template (session-task-brief-template.md) отсутствует секция для этих полей, и краткое описание Post-Council Clarifications (index.md строки 262-279) не ссылается на конкретные имена полей манифеста. Это создаёт риск неполного воспроизведения при ручном запуске fallback. **DEFECT (behavioral)**: если orchestrator полагается исключительно на template для генерации manifest, эти поля будут отсутствовать, что изменит поведение фазы 5 extension.

- [severity low] **ADVISORY (restatement)** `SUBJ-004` — Brief amendments v2 operator answer (task-brief.md, line 101) shows `pre_phase_0` content `{state: complete, analyzer: accepted-3-extended, clari_pass: complete, answers_merged: 5, dismissed: 0}` that extends beyond the schema defined in service-contract §SessionManifest line 199 (`{state: pending|complete, completed_at: timestamp, brief_version_before: integer}`). Since operator input is authoritative under Q2=B and no tool parses the internal structure of `pre_phase_0` (only checks presence/state), this is advisory drift.

- [severity low] **ADVISORY (restatement)** `SUBJ-002` — Engine index.md (строка 25-32, table «Base Roles») lists four base roles including Operations Engineer as a *base* role alongside Architect, R&S Specialist, and Human-Centric Designer. Protocol-core §Role Model lines 43-102 distinguishes Core tier (first three roles) from Extended tier (Operations Engineer, line 84). Engine text line 35 refers to "Extended roles from the Extended tier (protocol-core/index.md, §Role Activation Tiers)", yet Operations Engineer appears in the same table as Core roles under "Base Roles". This is a **structural presentation inconsistency** (restatement) that does not affect parsing — role activation rules are described separately and correctly reference tier model.

- [severity low] **ADVISORY (restatement)** `SUBJ-006` — Engine `session-consolidation-prompt.md` line 13 hardcodes «exactly three roles» as a constraint. Koda profile `koda-execution-mode.md` lines 160-165 provides a reading instruction: "read 'three roles' as 'the activated roles'". This resolves the drift but creates an implicit dependency: anyone reading the consolidation prompt without the koda profile would follow the hardcoded constraint literally. Advisory only because the fix is a prose interpretation, not a structural change.

- [severity low] **ADVISORY (restatement)** `SUBJ-002` — Engine index.md line 190 references `blocked-in-scope` escalation logic ("If the block persists after the round, the role reclassifies it as blocked-escalation") matching protocol-core §Interaction Protocol Phase 3 (line 196). However, engine line 221 uses `information gap` as the escalation reason text, while service-contract §Frozen Enumerations (строка 37) freezes the wire value as `information-gap` (kebab-case). This is a display-string vs wire-value distinction — Operator Ingress handles localization, but if the engine prose is consumed by automated routing, the kebab-case variant should be used.

## Round 1 Responses

### To Architect Review

- **SUBJ-001 cross-ref path breaks (critical):** I do not dispute the existence of broken cross-refs in `../docs/protocol-core/index.md` and `../docs/glossary/index.md` (engine index.md line 341). However, under Q2=B materiality gate, a path resolution failure is only a **DEFECT** when it causes automated tooling to fail or produces incorrect behavior. Tools like `check_engine_sync.py` and `check_all.py` do parse cross-refs, so a path that resolves wrong → silent degradation for any tool consuming engine docs. **Reaffirm: critical defect.** Architect's assessment aligns with CCA's own SUBJ-004 trace-schema finding — both arise from post-migration path inconsistencies causing tool-level divergence.

- **SUBJ-006 "exactly three roles" (high→critical):** Architect upgrades this to material defect claiming it affects parsing/constraints in the prompt. Under Q2=B, I **counter**: the consolidation prompt is prose consumed by a human operator or LLM subagent — neither parses "three" as a numeric constraint enforcing roster size. The actual guard against roster size is the task brief's Role List. Therefore, this remains **ADVISORY** per CCA's position. Even acknowledging Q1=C (leave to council), the consumer-effect test fails: no behavioral change exists at runtime.

- **SUBJ-004 CA-3 artifact layout (medium):** Architect flags ambiguity between fallback structured artifacts and markdown conventions. CCA's own finding confirms the same namespace tension but via a different lens (schema mismatch vs file location). I **reaffirm both**: there are two separate problems here — one about *what fields* go into `ca-run.jsonl` (CCA's primary), and one about *where* `ca3-clarify.jsonl` lives in fallback mode (Architect's primary). They compound but are distinct defects.

- **SUBJ-007 `subjects.md` vs brief (medium):** Not a contract conformance concern per se — it's an architectural redundancy question. **Neutral**: outside CCA scope.

- **SUBJ-003 provenance format drift (low):** Architect notes engine inline-concatenates provenance data into backticked string while service-contract expects `justification_hash` as a separate field. **Reaffirm low-advisory**: under Q2=B, future transition to code Moderator is speculative risk, not current behavioral effect. Same conclusion as CCA's pre-classified SUBJ-003.

### To Reliability & Security Specialist Review

- **Broken `../docs/protocol-core/index.md` refs (medium):** RS rates this medium because "in fallback mode the operator reads links manually, creating illusion of connectivity." CCA **disagrees with severity downgrade**. If tools like `check_engine_sync.py` also consume engine files, then these broken paths cause tool failures in dogfood mode. That is observable behavioral deviation, not mere illusion. **Upgrade to critical**, consistent with Architect and DocGov's assessment.

- **Koda stdin injection vector (medium):** Security-focused concern. While valid from a security posture standpoint, CCA's mandate is contract conformance — does `koda-execution-mode.md` violate any explicit contract? The service-contract defines Koda as a process receiving task input; it does not prescribe sanitization layers. **Counter: out of scope for CCA**. Recommend RS retain as advisory for their own review.

- **Hash format mismatch (medium):** RS flags difference between `sha256:<64hex>` with backticks vs `sha256:<64 lowercase hex>` from service-contract Common Conventions. **Adjust: low-advisory**. Q2=B materiality gate: in fallback mode, hashes stored plain-text without verification mean no tool parses them currently. The behavioral divergence only matters when a code Moderator transitions. Same logic as CCA's SUBJ-003 classification. **Medium → low ADVISORY.**

- **"exactly three roles" (low):** RS agrees with CCA's advisory stance. **Confirmed.**

- **Consolidation crash-resume (low):** Operational resilience concern. Not a contract conformance defect — the engine docs describe a process; they don't guarantee crash-resume semantics. **Out of scope.**

- **Artifact naming slug mismatch (low):** `ReliabilitySecurity` slug vs `Reliability & Security Specialist` full name causing file-naming confusion. **Dispute: low-advisory.** Under Q2=B, this only matters if tools match filenames programmatically. In fallback mode, operators handle this manually. No observed behavioral change.

- **Exclusion list incomplete (informational):** **Agree: informational.**

### To Human-Centric Designer Review

- **Cognitive overload / multi-role consolidation (critical):** HCD flags the consolidation prompt requiring simultaneous normalization, deduplication, and consensus determination exceeding human working memory. **Dispute: critical → advisory.** This is a usability/cognitive-load concern, not a contract conformance defect. The docs faithfully reflect the protocol flow; complexity of execution ≠ documentation breach. Under Q2=B, "consumer effect" = behavioral/parsing change, not operator fatigue. **Advisory.**

- **Role count contradiction (critical):** HCD rates the "exactly three roles" vs variable active roles conflict as critical due to "risk of incorrect session state." CCA **maintains advisory**: see response to Architect above. No runtime parsing mechanism enforces the number 3. The session state is determined by the task brief's role list, not by the consolidation prompt's prose. **Advisory only.**

- **`agreed` vs `agree` typo (medium):** HCD flags potential `invalid-format` → `blocked-escalation` chain from using `agreed` instead of wire-format `agree`. **Reaffirm medium-DEFECT.** Unlike other restatement drifts, this is a direct enum value mismatch between template output and frozen enumeration in service-contract §Frozen Enumerations. A downstream validator checking role status values would reject `agreed` vs `agree`. Consumer effect: yes, validation failure. CCA's existing advisory about kebab-case `information-gap` similarly applies but at lower severity since it's a display string vs wire value.

- **Phase 5 SHA-256 manual computation (medium):** HCD flags unfeasibility for non-technical operators. **Dispute: medium → advisory.** The service-contract specifies hash computation as part of Promotion Gate; engine docs mirror this requirement. If the contract requires manual SHA-256, then doing so manually conforms. The user experience problem is real but is not a conformance defect — the docs are correct relative to the spec. **Advisory (usability gap).**

- **Double ref to ca3-clarify.jsonl / ca-run.jsonl (low):** HCD flags same dual-reference confusion CCA already identified at critical severity. **Note:** HCD rated it low while CCA rated SUBJ-004 as critical. The difference: HCD frames it as operator confusion; CCA frames it as tooling schema mismatch. CCA retains critical rating based on tooling consumer-effect. HCD's low is appropriate for her perspective but misses the structural parsing issue.

- **Task brief template missing Extended role questionnaire (low):** HCD notes template only has sections for 3 core roles. **Low-advisory.** Template documents expected inputs; extended roles may add ad-hoc questionnaire items. Not a binding schema violation since the template is guidance, not a formal contract.

### To Documentation Governance Specialist Review

- **Cross-ref resolvability gaps (critical):** DocGov independently corroborates broken `../docs/...` and `draft/...` refs across engine files. CCA **concurs: critical defect.** This is SUBJ-001 territory; both reviews identify the same root cause (Spec+Guide migration). Agreement on severity.

- **Stale version assertions (high):** DocGov flags "Aligned with planned architecture v0.4.0" (actual v0.6.1) and "Aligned with fallback/index.md 0.3.0." CCA **advises: low-advisory.** Version numbers in prose alignment statements are metadata annotations, not contractually binding fields. They mislead human readers but don't cause tool failures or behavioral changes. Under Q2=B: no consumer effect. **High → low ADVISORY.**

- **Residual `documenter-service` reference (medium):** DocGov flags `tools/check_all.py` mention inside council-conduct docs despite documenter-service being retired. CCA **reaffirm low-advisory.** The tool `check_all.py` still exists and performs its function; mentioning it in passing is not a contract breach. The service it originally belonged to is gone, but the tool is independent. Minor stale reference. **Medium → low ADVISORY.**

- **Pre-Phase 0 structure expansion (medium):** DocGov flags engine's Pre-Phase 0 combining Role Analyzer + Clarification Pass vs protocol-core's single-step definition. DocGov says "not a defect per Q2=B." **Concur: low-advisory.** This is a legitimate extension documented per council consensuses, not accidental drift.

- **Historical consensus labels (low):** DocGov flags missing `[archive]` or `[retired]` markers. **Agree: low-advisory.** Per AGENTS.md §2.7, historical references should be marked; absence is a style compliance issue, not a behavioral defect.

### To Template Author Review

- **Missing `provenance:` section in template (critical):** TA flags that task-brief-template.md lacks the 4-line provenance header present in every real brief (sess-doc-council-conduct-audit/task-brief.md lines 7–11). CCA **reaffirm: critical-defect.** The template is the authoritative source for brief generation (per execution-runtime §Session Directory Contract and the brief itself). If the generated engine includes this template, and every real brief carries provenance but the template doesn't specify it, auto-generation will produce malformed briefs. Consumer effect: **parsing failure** — automated tools depend on the provenance block to resolve workspace-path, engine pin, and audit mode. Under Q2=B: this is a behavioral defect — absent provenance field → tool cannot determine operation context. **Critical.**

- **Template path synchronization (high):** TA flags `../council/fallback/...` and `draft/...` references in template as broken relative to engine location. CCA **concur: high-defect.** This is SUBJ-001 territory; template generates from engine, so path breaks propagate to any consumer. Under Q2=B, these path breaks cause resolution failures in tools referencing template content. **High.**

- **`analyzer_enabled: auto` ambiguity (high):** TA flags `auto` value in template with no spec defining how auto-resolution works. Q3=C leaves authority to the council, meaning this is genuinely unresolved. CCA **adjust: medium-advisory.** Under Q2=B, if no tool currently consumes `analyzer_enabled` value to make decisions (the analyzer runs because task is Complex per D1-D4, regardless of the field), then this is dead-code/prose drift. The behavioral reality is: analyzer runs for complex tasks. Whether `analyzer_enabled` is `true`, `auto`, or absent doesn't change that. **High → medium ADVISORY.**

- **D1-D4 checklist semantic drift (medium):** TA flags binary YES/NO format vs tri-category Simple/Moderate/Complex classification. CCA **concur: medium-advisory.** Operator can infer category from results; no tool parses this specific checklist format. Consumer effect: minimal.

- **Skip-guard for clarification pass (medium):** TA flags disagreement between template skip description and index.md/protocol-core skip guards. CCA **confirm: low-advisory.** Skip behavior is implemented in orchestration logic, not in template prose. Template descriptions are summaries; actual behavior follows index.md. No parsing divergence.

- **`backlog_id` optional semantics (low):** TA flags ambiguity between empty value vs absent field. CCA **agree: low-advisory.** YAML parsers treat them differently, but no current tool depends on this distinction.

## Recommendations

1. Standardize CA-3 trace artifact naming: decide whether `ca-run.jsonl` carries per-agent generic logs (per protocol-core §Service Agents line 116) or whether CA-3-specific trace records go into `ca3-clarify.jsonl` alongside signals/questions. Create one canonical name and update all engine files accordingly.

2. Add a Manifest Field Reference section to `session-task-brief-template.md` listing all SessionManifest fields relevant to Pre-Phase 0 and Post-Council operations (`pre_phase_0`, `clari_pass_skipped`, `skip_reason`, `brief_version`, `supplement_rounds_*`, `learning_complete`, `questionnaire_version`) so fallback operators can reconstruct the full manifest without consulting specs independently.

3. Replace the literal «exactly three roles» phrase in `session-consolidation-prompt.md` line 13 with a dynamic reference such as «all activated roles (Core + Extended)» and remove the koda-profile reading instruction override.

4. Ensure all escalation reason references use frozen kebab-case wire values (`information-gap`, `irresolvable-conflict`, `risk-threshold-breach`, `invalid-scenario-preview`) throughout engine prose, or document the display-to-wire mapping convention.

## Open Questions

- MATERIAL: Should the task-brief template carry `pre_phase_0` as an explicit field-level input (as the template carries `analyzer_enabled` and `enable_clarification_pass`), or is its population entirely post-hoc by the orchestrator from other sources? If post-hoc, the crash-resume logic in execution-runtime §Crash Semantics (line 125) depends on a field the template never exposes.
- MATERIAL: The engine lists Operations Engineer as a Base Role in the same table as Core roles (index.md lines 25-32), while the tier model elsewhere places it in Extended. Is this an intentional design choice (operations always active by default) or purely a documentation slip that should be fixed?
- Open: Under Q5=A (strict collect, no live escalation), should critical findings with parsing-level defects be recorded identically to behavioral ones, or is there a separate severity tier for defects that exist only in the documentation layer and have not yet manifested as runtime failures?

## Status
agree

## Escalation Reason
(нет — статус agree)
