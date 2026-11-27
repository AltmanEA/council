# Project Backlog

> **Governance (sole-writer rule, C-7 / AGENTS.md §1.6).** This is a git-tracked
> implementation file, outside the Documenter manifest. The **sole writer is the
> orchestrating agent**, and only via `tools/extract_project_findings.py`
> (parse → validate → dedup → patch), reviewed by the operator as a diff and
> committed atomically with the Consensus Document. **Manual prose-append by any
> agent is prohibited; operator typing from scratch is prohibited.** Schema and
> ID format: `docs/en/service-contract/index.md` §Action Item; advisory
> validation: `tools/check_all.py --rule backlog-schema`.
>
> Entry status enum: `open | deferred | resolved | superseded`. Emergence: a
> entry is raised as a task brief by copying it into a new brief whose header
> carries `backlog_id: BLG-<…>`; status → `resolved` on closure, or `superseded`
> (with `superseded_by:`). See `draft/index.md` §Phase 5 Extension — Project-Wide
> Promotion Gate (consensus `sess-out-of-scope-findings-channel`).

_No cross-session findings yet._
## BLG-sess-doc-1
- summary: CA-3 skip-guard trusts orchestrator classification; no pre-Phase-1 validation
- origin: sess-doc-documenter-consistency-v2/reliability-security
- related_subjects: SUBJ-001
- severity: high
- impact: mandatory clarification pass can be silently skipped
- status: open
- justification_hash: sha256:34c2a47e5a838bb3a71052c3d597238d67d0cb44939b3c4e6c7a4c0a90aaf25d


## BLG-sess-doc-2
- summary: Role Analyzer contract unenforced: artifacts, operator decision unchecked
- origin: sess-doc-documenter-consistency-v2/architect
- related_subjects: SUBJ-001
- severity: medium
- impact: analyzer silently skippable; audit trail broken
- status: open
- justification_hash: sha256:4fdfb9ab4e4e19baa94757c23dba5efa4f69393f2a1fb3ccf60772fa8509aa9d


## BLG-sess-doc-3
- summary: No mechanical claim-vs-truth check for tool listings and contract anchors
- origin: sess-doc-documenter-consistency-v2/operations-engineer
- related_subjects: SUBJ-003
- severity: medium
- impact: inventories and anchors rot silently (tests/removed lie)
- status: open
- justification_hash: sha256:ad880eaa7ea520d24763a2bc919f23b36e2e4404b885b50fc1c0631e79d42706


