# Clarification Answers — operator (2026-11-27)

Hash chain: answers supplement to consensus-doc (session sess-doc-documenter-consistency-v2).
Answers are authoritative brief amendments (CA-3 authority per `draft/index.md` §Phase 5
Extension — Clarification Round).

## Post-Council answers

- **Q1 (Approval Card canonical home): A** — impl-guide.md is canonical; fill its bullets
  to cover all 8 fields incl. conditional `Archive:`; SKILL.md card aligns by reference.
  (Operator decision resolves the 2-camp + unified split; §2.7 tier4 reading adopted.)
- **Q2 (vendor-chain disposition): A** — delete. `record_vendor_patch.py` removed from
  operational inventory and tools/ (git history preserves); `vendor-integrity` rule removed
  from `check_all.py` RULE_DISPATCH + function body; `vendor/techdoc-translator/` and
  `documenter/artifacts/translation/patches/` cleared per Maximum simplicity; all prose
  references removed or reduced to one dated retirement trace.
- **Q3 (inventory mechanism): A** — `tools/README.md` is the single canonical tool
  inventory; AGENTS.md §1.7 / index.md §Surviving tooling / impl-guide table become
  curated pointers + scope-boundary statement ("here: tools invoked in the Documentation
  Worker loop; full inventory in tools/README.md"); pointer carries freshness marker.

## Project-wide gate answer

`APPROVE: 1 2 3 4 5` — five marks received; orchestrator applies contract cap ≤3,
severity-first (see consensus-doc footer log). Operator additionally raised mark 6.

## Operator-raised finding (mark 6, added at answer time)

Questions delivered to the operator (scenario preview, CA-3 package, Post-Council
questionnaire) must be in **Russian from the outset, with the essence explained**
(each question understandable without reading the consensus machinery).
Why: operator decision quality degrades when the questionnaire is in a foreign
language or assumes protocol context. Severity: medium.

## Learning-round scope

Material questions Q1–Q3 belonged to all six roles → learning round 1: all six re-review
(amended brief + own review + answers), one-line position delta each; contradiction
flags (VAL.amendment_contradiction) if any answer conflicts with a role-stated decision.
