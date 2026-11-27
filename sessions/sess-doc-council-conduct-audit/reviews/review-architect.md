# Architect Review

## Summary Position
Engine draft-rehearsal-1 @808d5bb is structurally coherent with its target specs but contains five material defects — four cross-reference path-breakages caused by the Spec+Guide migration and one artifact-layout drift between the Koda profile and fallback conventions — that will prevent automated tooling from resolving documented paths or matching roles across profiles. Round 1 responses below refine severities against the operator's Q2 materiality gate (B) and reconcile overlapping findings from five external reviews.

## Key Findings

- [severity critical] **SUBJ-001 — Две кросс-ссылки в engine/index.md ведут по старым путям после Spec+Guide миграции.** Строка 341 ссылается на `../docs/glossary/index.md` (от пути engine это `../../docs/glossary/index.md`). Каталог `docs/glossary/` был конвертирован в `docs/spec/glossary/` при миграции; оригинальный путь сломан. Строка 320 ссылается на `execution-runtime/index.md` и `service-contract/index.md` через имена без полных путей (`protocol-core/index.md` style), которые требуют контекстного разрешения относительно движка — docgov найден ещё ~5 таких ссылок со старыми путями. Ошибка классифицируется как critical из-за прямого механизма отказа: любая утилита, парсящая кросс-рефы engine (например `check_engine_sync.py`), упадёт при проверке этого конкретного ref'a, что блокирует dogfood gate (весь audit chain).

- [severity critical] **SUBJ-001 — Ссылка `draft/session-task-brief-template.md` в engine/index.md (строка 109) нелокализована относительно самого файла engine.** Файл лежит в `.engine/draft-reheal-1/index.md`; относительный путь `draft/` указывает на корневой `draft/`, а не на `../draft/` или `../../draft/`. В контексте dogfood mode рабочая директория — repo root — путь разрешится, но если сессия запущена из другой directory (`sessions/sess-xxx/`), ref падает. Template сам содержит три ссылки вида `draft/index.md` (строки 23, 62, 72) и одну `draft/session-complexity-threshold.md` (строка 83) — TA подтвердил эту проблему. Механизм отказа: роль, получающая prompt с этим рефом, попытается открыть файл по неверному пути → пустой результат → silent degradation.

- [severity high, ADJUSTED] **SUBJ-006 — `session-consolidation-prompt.md` жёстко кодирует «exactly three roles» (строка 14), что конфликтует с Core+Extended моделью ролей.** HCD также выявил это как critical из-за противоречия операторского выбора: Koda профиль (строки 160–165) предписывает читать «three roles» как «activated roles», но без Koda профиля оператор следует буквальному тексту. CCA снизил до advisory, ссылаясь на интерпретационную фиксу через Koda reading instruction. Однако моя позиция остаётся high: проблема не только в интерпретации, а в том, что consolidation-prompt — это standalone документ, который читается оператором напрямую. Если бриф имеет 4+ ролей (как текущий audit), operator получает инструкцию «вы ровно три роли» для задокументированного числа участников — это не restatement-drift, а functional contradiction. Q2=B материальность gate: constraint changes *expectation* set for manual execution, which is material in fallback mode where prose = implementation. Рекомендую сохранить high с обоснованием: breaking expectation ≠ breaking parsing, но в fallback mode expectation IS the contract.

- [severity medium] **SUBJ-004 — Разрыв в именовании артефактов CA-3:** index.md (строка 137) ссылается на `ca3-clarify.jsonl`, что согласовано с service-contract §Ca3ClarifyRecord. HCD и RS указали дополнительный слой проблемы: engine/index.md строка 156 использует `ca-run.jsonl` для trace-записей с иной схемой (`sequence_id` вместо `timestamp, agent, input_hash, output_hash, decision` как описано protocol-core §Service Agents). Это не просто двусмыслённость расположения — это conflict между schema записи и schema чтения tools. CCA подтвердил как DEFECT (behavioral): инструменты ожидают поля Ca3ClarifyRecord, а получают каRunTraceRecord. Мой verdict: medium, так как fallback mode exempted от structured contracts (namespace rule), и defect проявляется преимущественно при переходе к code Moderator.

- [severity medium] **SUBJ-007 — Koda profile `koda-execution-mode.md` декларирует layout artifacts с файлом `subjects.md`**, которого нет ни в brief-template, ни в protocol-core, ни в execution-runtime. Brief template имеет секцию "Subject List" внутри одного файла `task-brief.md`, а Koda profile отдельно перечисляет `subjects.md` как самостоятельный файл. Фундаментально: redundant copy (dual-writer risk) или undiscovered contract gap. DocGov добавил вопрос об архитектуре файла `koda-execution-mode.md` и его связи с `fallback/index.md` — архитектурная точка разлома.

- [severity low] **SUBJ-003 — Phase 5 Promotion Gate: provenance run format расхождения.** Engine использует backticked provenance run с полем `hash: sha256:<64hex>`, тогда как protocol-core не специфицирует format hash на prose-уровне, а service-contract требует `justification_hash` как отдельное поле. CCA снизил до advisory для operator verb block syntax formatting, но мой find — про provenance hash format, не verb syntax. RS подтвердил cryptographic mismatch как medium. Верdict: low (согласно Q2=B, отсутствие code Moderator означает no behavioral impact currently), но материален для future-proofing.

- [severity low] **SUBJ-008 — Session workspace convention в engine/index.md (строки 326–334) перечисляет `dedup-candidates.md` как per-session artifact**, но execution-runtime §Session Directory Contract не включает его в canonical layout. RS noted incomplete exclusion list (пропущены `prompts/`, `raw-*.json`, `runs.log`). Архитектурная ambiguity: кто очищает этот файл после обработки dedup?

- [severity new / low] **Documenter residue (docgov find)** — index.md (строка 111) упоминает `tools/check_all.py` для schema-validation `review-analyzer.json`, но Documenter сервис удалён (AGENTS.md §1.5). Это residual link создаёт ложную связь между council-conduct docs и Documenter contour. Advisory per Q2=B, так как tools сами по себе работают вне документа.

- [severity new / high, TA find reaffirmed] **Пропуск `provenance:` секции в session-task-brief-template.md** — TA нашёл критический дефект: шаблон не содержит заполняемую Provenance-шапку (worktree-path, mode, engine, arbiter), которая есть во всех реальных брифах. Вdogfood генерация автогенерируемых брифов явно зависит от этой секции. Critical из-за прямого failure mode для auto-gen pipeline.

## Recommendations

1. **Fix `docs/glossary/` → `docs/spec/glossary/` path in engine/index.md line 341** — update the single broken cross-ref as part of deferred fix cycle. Mechanical, zero-risk change.

2. **Relax the «exactly three roles» hard-coded constraint in `session-consolidation-prompt.md` line 14** to parameterized language ("the activated roles"), mirroring what Koda profile already does at line 160–165. The clarification-pass section already works correctly for variable rosters; only the Step 1 intro text needs correction. This eliminates the SUBJ-006 material defect without requiring a protocol-level decision about role counts.

3. **Resolve the `subjects.md` vs `task-brief.md` dual-source ambiguity** in koda-execution-mode.md line 178. Either remove `subjects.md` from the artifacts list (brief is the single source) or define it as an optional convenience file. Recommend removal.

4. **Standardize CA-3 trace artifact naming.** Decide whether `ca-run.jsonl` carries per-agent generic logs (per protocol-core §Service Agents line 116) or whether CA-3-specific trace records go into `ca3-clarify.jsonl`. Create one canonical name and update all engine files accordingly. HCD recommended removing `ca-run.jsonl` link entirely.

5. **Add a pre-flight cross-reference validation step to the dogfood gate.** Before running any council on a draft engine, check all `../docs/…` and `draft/…` references against the actual filesystem. Should be automatic (a new subcommand of `check_engine_sync.py` or integration). Current setup requires manual grep to catch path breaks — a known category of error (808d5bb kind) that has fired twice already.

6. **Add `### Provenance` section as a fillable template** in `session-task-brief-template.md` with placeholders for worktree-path, mode, engine, and backlog_id. Reaffirmed from TA's critical finding.

7. **Remove or annotate stale version statements** (DocGov find) — update line 343 index.md alignment references and check consistency of fallback version claims.

8. **Annotate historical consensus links** with `[history]` or `[retired]` markers as recommended by DocGov, for long-term maintainability.

## Open Questions

- **MATERIAL: Should the consolidation-prompt «three roles» constraint be resolved now, or is the operator's Q1 answer sufficient to defer?** After Round 1, I see HCD (critical) and TA implicitly agree this is structural. CCA argues advisory via koda override interpretation. My position: in fallback mode, prose IS implementation — therefore expectation-breaking is material even if parser-tolerant. The constraint must be fixed regardless of Q1 deferral.
- **MATERIAL: What is the authoritative location for `ca3-clarify.jsonl` in fallback mode?** HCD and RS both flag the `ca-run.jsonl` vs `ca3-clarify.jsonl` conflict as behavioral defect. The namespace rule exempts fallback from structured contracts, but CA-3 output is inherently structured JSONL. Is the fallback mode expected to maintain JSONL artifacts, or should Clarification Pass be Markdown-only in fallback?
- **MATERIAL (new from RS/TA): Should `analyzer_enabled: auto` remain in the task-brief template?** TA flagged this as high-severity dead-code (declared behavior with no specification for the auto-resolve mechanism). Q3=C leaves authority to the council. Architect view: if the field is accepted, the auto-resolve logic MUST be specified before the template can be trusted as operational guidance. If rejected, simply mark allowed values as explicit enum (`true|false`) without `auto`.
- Does `tools/extract_project_findings.py` support the Koda profile's backticked provenance format, or does it expect the flat `justification_hash` field from service-contract? Integration question between engine-level artifact spec and tool implementation.

## Status
concerns

## Round 1 Responses

### RS → Path breakage (medium)
RS found `../docs/protocol-core/index.md` as medium severity. I had covered this under SUBJ-001 at critical (same root cause: path prefix mismatch post-migration). **Reaffirm**: RS's count (~5 occurrences) shows scale; our combined analysis strengthens the case for critical severity due to systemic nature. No action needed — merged into my SUBJ-001.

### RS → Stdin injection vector via Koda profile (medium)
RS identified a new security concern: stdin data passed to `koda -p` without sanitization, allowing CLI flag injection. **Adjust**: This is a valid new finding outside my original scope. I add it as supplementary architect note — potential high-severity security defect, but requires deeper security analysis. For now, recorded as open material question pending RS escalation in later rounds.

### RS → Crash-resume protection (low)
RS found lack of checkpoint for Phase 4/5 transition in consolidation prompt. **Compromise**: Valid reliability concern for long-running manual operations. However, crash semantics are partially covered by execution-runtime §Crash Semantics (line 125) and Pre-Phase 0 state tracking. Low severity accepted; may revisit if HCD finds operator burden compounding.

### HCD → Cognitive overload in consolidation (critical)
HCD found the operator must simultaneously normalize N×6 matrix, deduplicate by three criteria, detect consensus patterns, and produce up-to-300-line structured doc in a single operation. **Reaffirm**: I hadn't explicitly analyzed this UX dimension, but from an architecture perspective, a single-operator bottleneck that combines analysis + synthesis + documentation tasks is a structural fragility point. The architecture assumes operator capacity exceeds reasonable bounds. This supports keeping SUBJ-006 at high — the "three roles" constraint compounds the cognitive load by adding incorrect context. Severity for pure cognitive overload: accept as low-advisory (documentary), but it reinforces why fixing SUBJ-006 matters practically.

### HCD → Role counting contradiction (critical)
HCD independently found the same conflict as mine but at critical severity, citing protocol-core allowing up to 5 active roles. **Reaffirm with adjust on severity**: HCD's finding and mine share the same root cause (text in consolidation-prompt vs actual capability). I maintain high over HCD's critical because the concrete failure mode is wrong *expectation*, not wrong *parsing or output*. In fallback mode, expectation IS the contract — so there's an argument for critical. But since Koda profile provides a reading instruction that resolves the literal text, the defect is mitigated when Koda is used. The true danger is sessions without Koda. High remains appropriate.

### HCD → Wire-format status discrepancy (medium)
HCD found `agreed` vs frozen enum value `agree` in service-contract. **Reaffirm**: This is a real wire-format drift that could trigger `blocked-escalation` per service-contract §InvalidFormat Policy. I add this as a new architect note alongside my existing SUBJ-004 findings. Medium severity stands — operator can self-correct, but automated routing would fail.

### HCD → Phase 5 Promotion Gate SHA-256 manually (low→high?)
HCD flagged that Phase 5 requires manual SHA-256 computation for operators without CLI access. **Adjust severity to high**: Previously I classified similar findings at low (SUBJ-003 provenance format). But from architecture perspective, requiring cryptographic computation from a fully-manual operator is a design incompatibility — the architecture assumes tool-assisted execution, yet documents the process as universally runnable. Recommendation: two-tier gate per HCD's suggestion (full version with SHA-256 for tool-assisted, simplified version with manual markers for fallback).

### HCD → CA-3 naming confusion (low)
HCD found duplicate references to `ca3-clarify.jsonl` and `ca-run.jsonl` creating uncertainty about canonical artifact. **Reaffirm with merge**: This overlaps with my SUBJ-004 and CCA's behavioral defect finding. Combined analysis strengthens the medium classification — the dual-naming creates genuine confusion about where signals go, particularly for multi-step CA workflows.

### HCD → D1–D4 complexity classification ambiguity (open question)
HCD questioned how operators determine Simple/Moderate/Complex when input document set for D2 is ambiguous. **New architect insight**: This is a circular dependency — task-brief itself is counted as input, but its content depends on complexity classification. Architecture needs an explicit resolution: either exclude self-referencing documents from line-count or provide a fixed baseline set. New open question added.

### DocGov → Path breakage scale (critical)
DocGov independently confirmed the path breakage with specific line numbers (~5 additional occurrences of stale `docs/` prefix references). Also found `draft/` absolute path issue within `.engine/` without base URI. **Reaffirm**: DocGov's detailed line citations confirm the systemic nature. Their new find about stale "Aligned with" version statements (v0.4.0 → current v0.6.1/v0.5.1) and the `documenter-service` residual reference are useful additions. I incorporate version staleness as recommendation #7.

### DocGov → Version statement staleness (high)
DocGov found `index.md` line 343 claims alignment with v0.4.0/v0.3.1, while current versions are v0.6.1/v0.5.1. Also consolidation-prompt references fallback v0.3.0. **Reaffirm**: High severity accepted — misleading alignment claims create false confidence in synchronization. Added to recommendations (#7).

### DocGov → Historical consensus link marking (low)
DocGov recommended marking historical consensus links with `[history]` or `[retired]`. **Compromise**: Good maintenance practice for long-term health, but not a defect per se. Included as recommendation (#8) — proactive hygiene, not reactive fix.

### DocGov → Pre-Phase 0 structure divergence (medium)
DocGov found engine Pre-Phase 0 expands protocol-core definition (Role Analyzer + Clarification Pass combined vs protocol-core's simpler model). **Adjust to advisory**: Per Q2=B, this is restatement drift without behavioral effect unless a tool parses the expanded structure differently. Noted but downgraded from my initial consideration.

### DocGov → `koda-execution-mode.md` architecture question (open)
DocGov asked about koda profile's relationship to `fallback/index.md` as authoritative source. **Reaffirm**: This is a legitimate architectural question — koda references fallbacK as authoritative but fallback lives in sibling workspace. The answer is likely intentional (cross-workspace reference for operational compatibility), but should be documented explicitly. New open question.

### CCA → Subj-006 downgrade to advisory
CCA downgraded "exactly three roles" to advisory, arguing Koda profile reading instruction resolves it. **Counter**: In fallback mode, prose IS the implementation. Every operator reads the consolidation-prompt directly. The Koda reading instruction is a Koda-specific mitigation, not a fix to the underlying document. Operators using non-Koda modes or reading the prompt standalone inherit the contradiction. The materiality gate (Q2=B) applies to parsing/behavior changes — in fallback mode, wrong expectations ARE behavioral changes because they guide wrong actions. Maintain high.

### CCA → Subj-003 downgraded to advisory (operator verb syntax)
CCA downgraded the operator verb block formatting difference from high to advisory (restatement drift). **Agree with adjustment**: Per Q2=B, space-separated integers parsing works identically either way. No behavioral effect. Reduced to advisory.

### CCA → SessionManifest missing fields (medium)
CCA found SessionManifest tracking fields mentioned in engine but absent from task-brief template. **Compromise**: Per Q2=B and operator answer B, this is advisory if tools only check presence/state, not parse internal structure. Downgrade to low, but retain as recommendation (#2 for manifest field reference).

### CCA → Base Roles tier placement (low)
CCA noted Operations Engineer listed as "Base Role" alongside Core roles despite tier model placing it in Extended. **Reaffirm**: Structural inconsistency in presentation. Low severity accepted — description separately describes correct activation rules. Added to round notes.

### CCA → Escalation reason wire-value (low)
CCA found `information gap` vs kebab-case `information-gap` discrepancy. **Reaffirm**: This aligns with HCD's `agreed`/`agree` finding. Combined pattern: multiple wire-format mismatches in engine prose. Important enough for recommendation #4 (standardize kebab-case throughout).

### TA → Provenance section missing from template (critical)
TA found critical absence of Provenance section in task-brief template, despite all real briefs having it. **Reaffirm**: I initially missed this template coherence angle. This is critical because the auto-generation pipeline depends on it. If the template doesn't declare required provenance fields, the generator may silently omit them. Added as recommendation #6.

### TA → Template path sync (high)
TA found template uses `draft/` and `../council/fallback/` paths incorrectly for engine location. **Reaffirm with merge**: This overlaps with my SUBJ-001 findings. TA's template-specific focus complements my broader engine-file analysis. Combined, the scope of broken paths is wider than initially assessed.

### TA → `analyzer_enabled: auto` dead code (high)
TA found `auto` value in `analyzer_enabled` declared in template but never specified anywhere else. **Reaffirm**: I hadn't caught this template-level dead-code. High severity is justified — it represents a declared capability with no corresponding specification. Added as open question #3.

### TA → D1–D4 binary format vs three-category scale (medium)
TA found checklist D1–D4 uses binary YES/NO format while complexity thresholds define three categories (Simple/Moderate/Complex). **Reaffirm with add**: This compounds HCD's observation about complexity classification ambiguity. The binary format loses information necessary for Composite rule evaluation. Added to recommendations (#3 reformatted to three-option checklist).

### TA → Skip-guard misalignment (medium)
TA found skip-guard description in template diverges from protocol-core/index.md nuance (CA-3 skips even when `enable_clarification_pass: true`). **Reaffirm with adjust**: Medium severity for clarity improvement, not behavioral defect. Added to recommendations (#5).

### TA → Subject ID format canonical (open)
TA raised open question about canonical Subject ID format (`SUBJ-XXX` regex). **New architect insight**: From an architecture perspective, inconsistent ID formats across documents enable regex-based filtering failures. If Subject IDs flow through tooling at any point, this is a latent defect. Suggest standardizing on `SUBJ-\d{3}` as enforced pattern. New open question.

## Status
concerns
