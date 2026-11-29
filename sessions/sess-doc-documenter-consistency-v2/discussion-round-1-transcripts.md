# Discussion Round 1 — transcripts (abridged), v2 session

Engine draft@808d5bb · 6 roles · all returned after cross-reading all six Phase-2 reviews.

## Statuses (Phase 4 input)
Architect concerns · R&S concerns · HCD concerns · Ops concerns · Terminology Lead concerns · Compliance Analyst concerns.
No blocks, no escalations → conditionally resolved.

## Learning Round 1 deltas (post-answers, 2026-11-27)
- ARCHITECT: C→A accepted (option selection, tier4 validates hierarchy); notes: record git-recovery path for deleted vendor artifacts, boundary rule verbatim, README freshness-marker convention. CONTRADICTION: none.
- R&S: fully aligned (A/A/A = own recommendations); condition-for-agreement met; note: deletion irreversible-by-design, document as boundary to prevent restoration attempts. none.
- HCD: none — Q1 adopts own compromise; P0 both covered; note: propagate Russian-questionnaire directive to all future rounds. none.
- OPS: none — all choices confirm/improve own; boundary embedded in Q3=A composite (mark 4 not lost); delete fallout nil. none.
- TERMINOLOGY: accepts impl-guide canonical (SKILL.md gains single delegation sentence; CARD_FIELDS stays machine anchor); Q2 delete accepted (uniform precedent); Write-Gate fix unaffected. none.
- COMPLIANCE: narrowed C→accepts delete; surviving-claim check: check_all.py docstring rule-group inventory must co-delete (SUBJ-004, same changeset); CHANGELOGS history lawful; dist/.opencode exempt-verify. none.

## Convergences reached
- **Vendor chain:** all six agree it must stop being presented operational. Disposition split: R&S retire-fully/delete; Architect archive-all-four-no-patch; Compliance annotate `[archived]`-in-place + keep patches as history; Ops option (a) archive. FACT corrections during round: rule's silent form is exit-0-clean (not error); post-retirement patch 2e7c68f(2026-11-26) is legitimate history of last deviation, not malpractice.
- **SUBJ-003 inventory:** high across roles (R&S: onboarding is safety-critical). Mechanism converged on pointer/curation: Ops loop-criterion (§1.7 = DocWorker-loop tools; dev-tools README-only), Architect curated-pointers-with-scope-statement, Compliance Option-A single dev-workspace bullet. Impl-guide table: Ops/Compliance treat as decomposition subset (Q4 exempt w/ scope header); Compliance material caveat: treat as census unless author scopes otherwise.
- **Warn-only claim:** Ops + R&S + Compliance verified hook code: warn default, block opt-in via block-mode.flag, exit semantics match docs → NOT a defect; agreed fix = one qualifier line (§1.7 / impl-guide) re BLOCK mode.
- **tests/ "removed" README claim:** Terminology raised, R&S+Compliance verified: 40+ test files incl. card_contract — README L26 conflates ADR-014 translation-suite move with later card-test additions → medium, prose fix.
- **Archive guard, SKILL.md L61, ru-legacy/index, has_translation:** all converge fix-in-place with Q2 dual markers; severities medium (guard L17 raised by Compliance: prescriptive authority-path misdirection). has_translation: Terminology argues archive immutability → annotate-not-edit consensus; R&S proposes status:archived frontmatter — folded into one annotation action.
- **§7.7 OP-1:** Terminology universal-application (path-based exemptions only) vs HCD observed-nomenclature exception; Compliance: technical violation, low, adopt index.md L22 "Historical note:" pattern. R&S asks operator to codify whether §7.7 binds in-body of Status:archive docs.
- **card_contract test:** Terminology audited: validates shape-when-rendered, does NOT assert never-render → test-gap (negative test missing), not runtime defect.

## Remaining disagreements → operator (Phase 5 questionnaire)
1. Approval Card canonical home: impl-guide canonical + fill bullets (Ops, R&S, Compliance; tier4) vs SKILL.md canonical rendering + impl-guide delegates (Terminology; presentation-ownership, matches CARD_FIELDS) vs Architect unified-identical-8-line-template + precedence sentence.
2. Vendor chain disposition: delete (R&S) vs archive-move (Architect/Ops) vs annotate-in-place (Compliance).
3. Inventory mechanism: pointer/curated (Architect/Ops/Compliance) vs literal 14-tool census in every listing (Q4 plain reading) — incl. impl-guide-table census-vs-subset ruling.
4. Approve-grammar edge cases (carried from CA-3 Q5; all roles deferred).
5. §7.7 binding in Status:archive doc bodies (R&S explicit ask).

## Notable verifications
- check_vendor_integrity early-return at L1301 → silent-clean always; RULE_DISPATCH L1712 entry live.
- record_vendor_patch.py:37 exit 2 always (hardcoded defaults/translation.lock).
- _ARCHIVE_PREFIXES keep-as-is ruling (R&S: superset conservatism; annotate intent).
- tools/state/ lazy-created; Compliance: add .gitkeep or drop claim → .gitkeep recommended.
