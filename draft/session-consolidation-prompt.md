# Session Consolidation Prompt

> `MODE: dev-dogfood/v2@<pin>` — ЧЕРНОВИК v2, объект обсуждения, НЕ регламент. Операционный шаблон — `../council/fallback/session-consolidation-prompt.md`. Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

---

## Purpose

After Phase 3 (Discussion Round), collect all final role outputs and produce one consolidated analysis report that serves as input for Phase 4 (Consensus Check) and Phase 5 (Resolution Formation). This prompt gives you, the moderator, a step-by-step method to merge results without duplicating effort or missing conflicts.

**Constraint:** You are reading output from exactly three roles (Architect, R&S Specialist, Human-Centric Designer). Each output is a markdown document following the standard Role Review structure. Produce a single output document under 300 lines total.

---

## Step 1 — Normalize Each Output

For each role's review, extract the following into a flat table row:

| Subject ID | Severity | Stance | Key Finding (≤2 lines) | From Role |
|------------|----------|--------|------------------------|-----------|

Rules:
- One row per unique subject-reference in a finding.
- If a finding has no subject reference, give it a placeholder `[NO-SUBJ]`.
- For stance: map to `support` / `oppose` / `null` (null if the finding is neutral observation).
- Condense the finding text to ≤2 lines; drop examples and elaborations.

You should now have a normalized matrix of roughly N rows × 6 columns.

---

## Step 2 — Deduplicate Findings

Group rows by `Subject ID` (or by semantic similarity if no IDs exist):

### Identical findings
Two findings are identical if they describe the same observation about the same subject, even with different wording. **Rule:** keep only the row with highest severity. Note which other roles converged on the same point.

### Conflicting findings
Two findings conflict if:
- Same subject, opposite stances (`support` vs `oppose`)
- Same subject, both oppose but recommend different actions with equal severity

**Action:** Flag as DISAGREEMENT. Create a separate section listing conflicting pairs with both positions and their severities.

### Converging medium → high
If one role raises `medium` and another independently raises `medium` on the same aspect, note that combined weight may justify promoting to `high`. Mark as `HEURISTIC: promotion candidate`. Do NOT automatically upgrade — record it and let the operator decide in Phase 4.

### Neutral overlap
Different roles citing different aspects of the same problem: keep all as independent rows, no conflict.

---

## Step 3 — Identify Consensus Patterns

Answer these four questions:

1. **All agree?** Did every role declare status `agree`? → YES → proceed to Phase 5 (resolved).
2. **Partial concerns?** Any `concerns` statuses but NO `blocked-*`? → YES → conditionally resolved, list reservations.
3. **Any blocked?** At least one `blocked-in-scope` or `blocked-escalation`? → Record escalation details.
4. **Disagreements detected?** Opposing stances on any subject? → List them explicitly. If structured data alone cannot determine agreement between two roles on a subject, escalate as `information gap`.

Write your answers concisely: one sentence each.

---

## Step 4 — Draft the Consensus Document

Structure:

```markdown
# Consensus Document

## Decision
[One sentence: what was decided.]

## Rationale
[Bullet summary of key argument. Max 5 bullets. Include convergent findings (from multiple roles) first, then isolated observations.]

## Subjects with Outcomes
[Table: Subject | Status (Agreed / Conditionally Agreed / Blocked) | Notes]

## Conflicts & Disagreements
[List each conflict found in Step 2. Format: "SUBJ-XXX: Architect said X, Security said Y. Both severity MEDIUM."]

## Reservations
[Grouped by role. Each reservation ties to a specific subject.]

## Open Questions
[From all roles' open questions, deduplicated.]

## Material Questions (per role)
[From each role review: 0-based indices into that role's open questions whose answer would
change the role's position. Union these for the questionnaire below. — None — if empty.]

## Action Items
[Derived from recommendations across all roles. Each item: action + responsible role hint + priority. Project-wide promotions (from the zone below, operator-approved) get `scope: project` + provenance run.]

## Task Findings
[Primary zone: findings that decide the task now — all role findings except
project-wide marks.]

## Project-Wide Findings
[Secondary zone: prose-marked project-wide concerns (`Project-Wide: <text>` in role
reviews), one line each: `- [ ] BLG-… · [severity] · <summary ≤80> · why: <≤60> ·
approve/dismiss/defer?` Operator replies once: `APPROVE: 1 3 · DISMISS: 2 · DEFER: 4`
(cap ≤3 total, severity-first). Approved/deferred → Action Items with `scope: project`;
dismissed never enter the backlog, footer-logged (`N marks received, M retained`).
Write path: `tools/extract_project_findings.py`. See `index.md`
§Phase 5 Extension — Project-Wide Promotion Gate. — None — if no marks.]

## Post-Council Clarifications
[Questionnaire for the operator, built from the union of the roles' material questions, deduped,
capped at 3 (hard max 5). One line per question, no pros/cons justification:
`- [ ] Q1 (Architect): <question ≤200 chars> · why: <decision driver ≤100 chars> · Options: [A/B]`
Operator answers once, numbered; `DISMISS: <n>` is authoritative. After answers: append
`## Clarification Supplement Log` — answers / dismissals / unresolved-archived, and the one-page
delta table (role | subject | pre | post | delta). See `index.md` §Phase 5 Extension.
Exhaustion note (round cap reached, verbatim copy):
`Post-Council Clarification · <session-id> — <k> of 2 rounds completed. Unresolved:` one bullet
per open subject with the raising role and its position; `Dismissed: <Q-ids>`; `Consensus Document
effective version: v<n>.`]

## Escalation References
[If any blocked-in-scope escalated to blocked-escalation, explain why and what the escalation reason is.]

## Footer
[One-line backlog mention: active BLG-… IDs with status + IDs resolved since the
previous session, or `— No cross-session findings.` Dismissed-excess gate log:
`N marks received, M retained`.]

## Downgraded Critical Findings
[Transparency log: which critical findings were downgraded due to invalid justification, raised by which role.]
```

---

## Step 5 — Self-Check Before Finalizing

Before writing the final version, verify:

- [ ] Every row in the normalized matrix appears in either main body, conflicts, or downgrades section
- [ ] No finding exists twice (deduplication complete)
- [ ] Conflicting pairs are labeled explicitly
- [ ] All role statuses are reflected in the final answer to Step 3
- [ ] The document is under 300 lines (condense where needed — combine open questions, trim rationale bullets, remove empty sections entirely)
- [ ] Subject references use stable identifiers (no free-text descriptions in place of IDs)
- [ ] Task Findings / Project-Wide Findings zones present (or explicit `— None —`), and the footer backlog-mention line is present

---

## Anti-Patterns to Avoid

- **Don't** repeat full role review text in the output. Summarize, don't transcribe.
- **Don't** make judgment calls about merit of findings. Record what each role stated; flag disagreements but don't resolve them yourself (that's the operator's job in Phase 4).
- **Don't** invent subjects that no role mentioned. Only include subjects from the task's canonical list.
- **Don't** exceed 300 lines. Brevity is mandatory. If something doesn't fit, it belongs in an appendix referenced at the bottom of the document.
- **Don't** skip empty sections. Write `— None —` instead of omitting them entirely. Empty sections must remain visible so the operator knows they were considered.

---

*Aligned with fallback/index.md 0.3.0 — session consolidation prompt.*
