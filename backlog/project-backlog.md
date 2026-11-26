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
