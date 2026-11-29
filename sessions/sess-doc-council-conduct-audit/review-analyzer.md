# Pre-Phase 0 Role Recommendation — Council-Conduct Audit

## Recommended Extended Roles

### 1. Documentation Governance Specialist
This role brings structural audit discipline to the documentation ecosystem itself. The task's focus on cross-reference resolvability after the Spec+Guide migration (SUBJ-001), dangling references to retired service modules (SUBJ-008), and workspace-convention compliance requires a perspective trained in document lifecycle management, path-mapping hygiene, and version-aware artifact tracking. Where Core roles assess the content quality of individual documents, this role maps the *connections* between them and checks whether every reference resolves correctly against the current filesystem layout.

### 2. Contract Conformance Auditor
Phase 5 extensions (Promotion Gate, Clarification Round) are described in engine fallback prose yet must conform to formal schemas defined in `service-contract` (field names like `ca3-clarify.jsonl`, severity/stance enumerations, artifact caps). This role specializes in detecting prose-to-schema drift — where natural-language protocol instructions diverge from the wire-level contract definitions, or where phase state-machine guards in `execution-runtime` misstate field requirements drawn from `service-contract`.

### 3. Template Author
The task-brief template, analyzer contract, and complexity-threshold checklist form an interdependent triad: SUBJ-005 flags coherence issues here. A template author's perspective ensures that field names, defaults, skip guards, and mandatory flags are consistent across all three — that operators can fill out a brief without ambiguity, that complexity classification criteria are unambiguous, and that derived artifacts (scenario previews, consensus docs) receive exactly the fields they expect.

---

**Complexity classification: Complex** (D1–D4 all fail; ≈9–10 files, ≈1766 total lines, 5 directories, multi-domain scope).

Core roles (Architect, Reliability & Security Specialist, Human-Centric Designer) are locked per specification — no exclusions recommended.

---

## Operator Decision (Instant operator approval, 2026-11-27)

**Accepted all three extended roles → final roster 6 roles.** Note: this exceeds the
`protocol-core` §Role Activation Rules ceiling (max 5 under the sequential protocol);
operator override recorded (same as previous series run). The ceiling breach is itself
carried as a session finding (analyzer recommended 6 without flagging the cap).
