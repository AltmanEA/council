# Consensus Document

## Session Provenance
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood
- **engine:** draft@1c797ed
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-dogfood-v3
- **backlog_id:** BLG-sess-v3--4

## Decision
L31 manifest enrichment (summary + content_hash + guide_ref + router-block) **удаляется** из DEFERRED-зоны v3-роадмапа (D2), дефолт consumer-gated решения консенсуса `sess-v3-opening-consilium` (Q2, AI-5) исполнен: за три audit-цикла (SEL-V3-001/002/003, reveal_code=True) структурный потребитель enriched-полей не выявлен. Удаление сопровождается специфицированным trigger повторного открытия (без кода и новых артефактов).

## Rationale
- Zero structural consumers: все читатели манифеста (`gen_manifest.py`, группы правил `check_all.py`, `docmeta.py`, `check_gate_preflight.py`, `selector_runtime.py rank()`) обращаются только к базовым полям схемы (§2.2 `documentation-rules`); enriched-поля отсутствуют в генераторе и в 39 записях манифеста (convergent: Architect, R&S, Ops).
- Tolerant-to-missing = functionally no consumer: `entry.get("description","")` деградирует грациозно — аргумент «код уже готов к полю» отвергнут 4/4.
- SEL-V3-003: 0 противоречий удаления с канонами — §2.2 задаёт минимум схемы, `draft/index.md` манифест/enrichment не упоминает; формулировки AI-5 и WIP D2 семантически идентичны.
- Стоимость поддержки превышает выгоду: каждое enriched-поле = генератор + drift-правило + тесты + prose-контракт (≈5–7 мест); summary создаёт silent false-freshness без детектора, content_hash — вычисление без верификатора (R&S, Ops).
- Навигационная боль HCD (~816-стр. префикс, 5–6 blind opens/task) реальна и остаётся задокументированной (`sess-doc-retrieval-efficiency`) как будущая evidence; решение — не schema bloat, а измерение zero-code в следующих dogfood (прецедент R4 non-gating). HCD после раунда 1 перешёл на support удаления.

## Subjects with Outcomes
| Subject | Status | Notes |
|---|---|---|
| SUBJ-001 (судьба L31) | Agreed | delete + специфицированный reopen trigger (Architect rec 2) |
| SUBJ-002 (потребители сегодня) | Agreed | 0 структурных; tolerant-to-missing code-ссылки потребителем не считаются |
| SUBJ-003 (цена поддержки vs повторное планирование) | Conditionally Agreed | delete при условии фиксации измеримого criteria reopen (HCD/Ops reservation) |

## Conflicts & Disagreements
— None — (после stance-normalization: формальные `oppose` у R&S/Ops эксплицитно означали oppose-enrich = support удаления; реальных оппозит-пар по subjects нет. Единственный узел — «кто потребитель» (HCD R2) — разрешён раундом 1: consumer-gating Q2 оперирует code-consumers; когнитивная польза — UX-довод, не architectural justification; HCD conceded.)

## Reservations
- HCD: боль навигации не решена, а задокументирована — удаление допустимо только вместе с Action Item измеримого reopen criteria (принято, см. Action Items 2–3).
- Architect: «удалено навсегда» не формулируется; reopen возможен при concrete design spec (см. Action Item 1).
- R&S: будущие gates предпочтительно дискретные/аудитные, не self-reported continuous метрики (принято как направление).

## Open Questions
- Какой quantitative threshold «достаточно трения для schema change» (HCD OQ1) — требует ongoing measurement.
- Даст ли non-manifest решение (lazy-summary при ранжировании, лёгкий индекс) тот же навигационный эффект (HCD OQ2 / Architect Q2)?
- Требовать ли Selector adapter output-shape spec до повторной оценки D2 (Ops Q1)?
- Может ли `check_all.py` --summary-drift сверять на лету вместо хранения (Ops Q3)?

## Material Questions (per role)
- Architect: Q2 (lazy-enrich vs pre-generation).
- R&S: OQ2 (требования v3-спеки к summaries/hashes), OQ3 (content_hash как integrity guard манифеста).
- HCD: OQ2 (non-manifest solution).
- Ops: Q2 (brief-purpose frontmatter как summary-equivalent).
Union для questionnaire (dedup, cap 3): Q1 non-manifest/lazy альтернативы; Q2 требования code-Moderator spec к полям; Q3 content_hash как integrity guard.

## Action Items
1. **Delete D2/L31 из `WIP.md` DEFERRED-зоны** — `[x] D2 L31 manifest enrichment — deleted (no consumer; sess-v3-dogfood-v3)` — commit после оператора (роль hint: orchestrator; priority P1).
2. **Reopen trigger (prose, без кода):** задача обогащения манифеста открывается ТОЛЬКО при (a) concrete design spec code-Moderator, где required fields включают content_hash (integrity) и/или summary (navigation), ИЛИ (b) Router-protocol с API-контрактом на machine-readable routing metadata (Architect rec 2 + HCD criteria).
3. **Zero-code navigation baseline measurement:** в следующих dogfood-сессиях оркестратор логирует opens-per-task advisory в consensus-doc (прецедент R4 non-gating); критерий HCD: average opens-per-task ≥ 3 (rolling 5-session) — сигнал к re-evaluation (Ops rec 2, HCD rec 2).
4. **Router-маршрутизация — только AGENTS.md prose, не YAML-поле** (convergent 4/4; reversible vs irreversible schema commitment).
5. `auto-guide_ref` — отдельная минимальная задача (≈4 строки, neutral cost), НЕ связана с решением L31 (Architect rec 4; priority P3, opportunistic).
6. Clean dead metadata (incomplete schema retirement) — `scope: project · origin: sess-v3-dogfood-v3/operations-engineer · review: review-operations-engineer · subjects: SUBJ-002 · severity: medium · summary: Clean dead metadata: desc dead-code in rank(), has_translation in KNOWN_KEYS · impact: False field-readiness + validator noise + dead-ref growth · hash: sha256:134b166061743ec374dbe2ee1a32ef316b42b175c6e5509816fd0a9607be2400`

## Task Findings
- [critical] Q2 «consumer» = code-consumer (call-sites); навигационное чтение человеком — path-resolver роль манифеста по AGENTS.md §1, не retrieval index (Architect).
- [critical] Enriched-поля: 0/39 записей, не генерируются, не читаются; удаление чисто, висячих ссылок нет (Architect, SEL-V3-001).
- [high] Selector `description` scoring — dead-but-tolerant код: иллюзия готовности поля (3 роли, SEL-V3-001).
- [high] Mechanical summary (first-para) = drift relocation: body-vs-derivat stale без детектора (R&S).
- [high] Cost-measurement gate без инструмента = gaming/fabrication surface; consumer-gate была binary и проверяема (R&S).
- [high] Dead-metadata accumulation системный паттерн: has_translation в KNOWN_KEYS, description в rank() (Ops, Architect).
- [high] Навигационная боль задокументирована (816 стр. префикс, 5–6 opens/task) — сохраняется как evidence без схемы (HCD).
- [medium] content_hash: нет верификатора в audit-цепочке; ad-hoc sha256sum достаточен (Ops, R&S, HCD).
- [medium] D4 tripwire не триггернут; re-eval только при substantive plan (Ops).
- [low] D4-tripwire horizon ~early-mid Jan 2027, freeze/proceed маловероятно с новыми field-требованиями (Ops).

## Project-Wide Findings
Gate (operator reply, 2026-12-01): APPROVE: 2 · DISMISS: 1 3.
- Item 1 (proven-consumer gate) — DISMISSED, не в backlog.
- Item 2 (schema-retirement cleanup) — APPROVED → Action Item scope:project (см. Action Items, item 6).
- Item 3 (discrete-gate принцип) — DISMISSED, не в backlog.

Примечание: находка «proven-consumer gate» (dismissed item 1) остаётся учтённой в Rationale как довод за удаление L31, но отдельным backlog-полем не заведена по решению оператора.

## Post-Council Clarifications
- [x] Q1 (HCD, Architect): Даст ли non-manifest/lazy решение (lazy-summary при ранжировании, отдельный лёгкий индекс) эквивалентное снижение blind opens без роста схемы? · why: определяет, закрыта ли навигационная боль совсем · Options: [A да, достаточно lazy/B нужен manifest-field/C боль терпима] → **ответ оператора: C**
- [x] Q2 (Ops, Architect): При появлении code-Moderator spec — требовать ли Selector adapter output-shape spec как precondition повторной оценки enrichment? · why: защищает от спекулятивного re-planning · Options: [A требовать/B не требовать] → **ответ оператора: B**
- [x] Q3 (R&S): Может ли content_hash служить integrity-guard самого манифеста (детект corruption/несанкционированных правок), меняя вердикт с delete на security-feature scope? · why: единственный нереализованный легитимный consumer-сценарий · Options: [A нет, ad-hoc sha256sum/B да, отдельная задача] → **ответ оператора: A**

## Escalation References
— None —

## Downgraded Critical Findings
— None — (обе Phase 2 critical находки Architect имели обоснования; self-adjustment HCD critical→concession был сменой позиции, не downgrade протокола)

## Clarification Supplement Log
Answers: Q1=C (боль терпима), Q2=B (spec не требуется), Q3=A (content_hash ad-hoc достаточно). Dismissed: — none. Unresolved-archived: — none.
Delta table (learning round 1, single pass; все ответы подтверждают delete-консенсус):

| Role | Subject | Pre | Post | Delta |
|---|---|---|---|---|
| Architect | SUBJ-001 | support delete | support delete | none |
| R&S | SUBJ-003 | oppose enrich | oppose enrich | none |
| HCD | SUBJ-003 | support delete (adjusted) | support delete | none |
| Ops | SUBJ-001 | support delete | support delete | none |

reopened_subjects = ∅; `VAL.amendment_contradiction` — не поднят (ни один ответ не отменяет решение). Amended brief: `task-brief-amended.md` (brief_version 2, trace `answers.md`, hash-chained). Consensus Document effective version: v2. Label: **Resolved**.

## Footer
Active BLG: BLG-sess-v3--4 (open — V3 evidence вносится оркестратором post-session); BLG-sess-v3--1/2/3 (open, без изменений). Resolved since previous session: — none new. Promotion gate log: 3 marks received, 1 retained (APPROVE: 2; DISMISS: 1 3).
— Cost baseline: duration=35min · touchpoints=2 · replays=0 [no anomaly detected by operator during observation; provenance: orchestrator wall-clock (session entry 2026-12-01T15:41Z → Phase 5 exit ~16:16Z, date -u observed); touchpoints = 2 operator chat interactions (kickoff-posting, clarification/gate/approve reply), replays = 0 full Phase 3 reruns observed]
