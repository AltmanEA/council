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
- status: resolved
- justification_hash: sha256:34c2a47e5a838bb3a71052c3d597238d67d0cb44939b3c4e6c7a4c0a90aaf25d
- resolution: closed by sess-fix-ca3-skipguard (consensus, 4/4 agree) — ca3_skipped/ca3_skip_reason brief fields + orchestrator presence check (draft template/index.md) + ca3-skipguard advisory in check_all.py (medium, never-gating); economy_skip enum deferred to BLG-sess-fix-5 (Moderator-time)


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


## BLG-sess-doc-4
- summary: Dogfood gate lacks automated pre-flight cross-ref validation for engine docs
- origin: sess-doc-council-conduct-audit/architect
- related_subjects: SUBJ-001, SUBJ-003
- severity: high
- impact: path-break class fired third time after 808d5bb
- status: resolved
- justification_hash: sha256:c61be02ff89f1a9bd7ae3c95e57ef09f65c0f9da7fbeae1a28f47d0e193c9203
- resolution: closed by sess-fix-gate-preflight-links (consensus, 4/4 agree) — blocking tools/check_gate_preflight.py (exit 0/1, materialized pin engine only, v1-exempt), mandate rule 8 in arbiter-gate-rules.md + П.0/П.6 integration; enforcement deferred to code-Moderator (BLG-sess-fix-6)


## BLG-sess-doc-5
- summary: CA-3 trace artifact schema divergence ca-run.jsonl vs ca3-clarify.jsonl
- origin: sess-doc-council-conduct-audit/contract-conformance-auditor
- related_subjects: SUBJ-004
- severity: critical
- impact: future code-Moderator adapter would mis-parse CA-3 traces
- status: resolved
- justification_hash: sha256:14f228948dfafeb7fd79f4b23d7c740a4e10bc8e36d50c3ebf54dd5246dc2e53
- resolution: closed by sess-fix-ca3-trace-schema (consensus, 4/4 agree) — single-file CA-3 model, step 6 rewritten, claim-vs-truth de-clams; specs protocol-core 0.13.0, service-contract 0.10.0


## BLG-sess-doc-6
- summary: Silent routing failure class undetected: no manifest hash check, no stale signal
- origin: sess-doc-retrieval-efficiency/reliability-security-specialist
- related_subjects: SUBJ-001, SUBJ-003
- severity: critical
- impact: agents act on stale manifest entries and ghost refs unaware
- status: resolved
- justification_hash: sha256:ee11831bbb17141c4f98b74b34347222621a44cb6e8d9026a9854ef65835355a
- resolution: closed by sess-fix-silent-routing (consensus, 4/4 agree) — manifest-source-drift advisory rule in check_all.py (on-the-fly entry↔source verify-and-signal, never-gating, medium ceiling); documentation-rules §2.2 0.10.1


## BLG-sess-doc-7
- summary: Four-way verbatim doctrine duplication forces 4-file read on every doc-write
- origin: sess-doc-retrieval-efficiency/systems-analyst
- related_subjects: SUBJ-005, SUBJ-006
- severity: high
- impact: line-copies across AGENTS.md, spec, rules, skill files
- status: open
- justification_hash: sha256:836fb29fb828e52c34e4063209542ee56f50dc4782953e18ced76893fe82c3f0


## BLG-sess-doc-8
- summary: Manifest lacks semantic selection fields; docs unselectable without opens
- origin: sess-doc-retrieval-efficiency/information-retrieval-engineer
- related_subjects: SUBJ-003, SUBJ-004
- severity: high
- impact: Layer 1 index-only ranking is speculation, forces re-open
- status: deferred
- justification_hash: sha256:db23f33804265d90ce6ccc233b7cf052e541f26812eaf5a197e65940ad7c6d62


## BLG-sess-fix-1
- summary: fate of generic ca-run.jsonl trace (CA-1/CA-2) deferred to code-Moderator
- origin: sess-fix-ca3-trace-schema/architect
- related_subjects: SUBJ-001
- severity: medium
- impact: orphaned trace contract may rot as claim-vs-truth case
- status: open
- justification_hash: sha256:136b1dcdfb98d959457c3a7d43d2d4516b416e35b385af33336b62276bda410f


## BLG-sess-fix-2
- summary: crash-corruption rule missing for corrupt ca3-clarify.jsonl resume
- origin: sess-fix-ca3-trace-schema/reliability-security-specialist
- related_subjects: SUBJ-004
- severity: medium
- impact: Moderator resume behavior ambiguous on artifact corruption
- status: open
- justification_hash: sha256:31fbcf571e42ffa9264f3e51d08c5e30f2073e84dfd953222c56ec2450a343fc


## BLG-sess-fix-3
- summary: Fix-list literal wording can contradict artifact at pin; verify before council
- origin: sess-fix-brief-provenance/orchestrator
- related_subjects: SUBJ-001
- severity: low
- impact: councils re-litigate false-positive premises
- status: open
- justification_hash: sha256:3afd4f2ffd0a166707844343d75d8e27714a09e55e3e4ded2da32ed07f973019


## BLG-sess-fix-4
- summary: No mechanical brief-header sanity check for Provenance fields
- origin: sess-fix-brief-provenance/operations-engineer
- related_subjects: SUBJ-003
- severity: medium
- impact: omissions caught late at arbiter verdict; convention drift
- status: open
- annotation: sess-fix-analyzer-auto (2026-11-29) — implementer MUST also carry analyzer_enabled<->Classification consistency advisory (R&S trigger spec, conceded at 4/4): medium on Classification Complex + analyzer_enabled false without documented reason; low on Moderate + false; legacy briefs (pre-L33) exempt-flagged, never counted; regex-tolerant extraction with confidence threshold, low-confidence parse → warning not advisory; ceiling medium, never-gating. Escalation: if stagnant beyond 2 operational council cycles, promote to immediate separate changeset.
- residual-risk: analyzer_enabled<->Classification divergence unverified until this lands; commit-audit + revert is primary control per doctrine
- justification_hash: sha256:3138c1e96d8ce010a8d0f4482f28ca85cae0bfa3af602efafd96e223da097c07


## BLG-sess-fix-5
- summary: service-contract skip_reason enum lacks economy_skip for planned CA-3 skip
- origin: sess-fix-ca3-skipguard/reliability-security
- related_subjects: SUBJ-004
- severity: low
- impact: future code-Moderator cannot log planned economy skip
- status: open
- justification_hash: sha256:9d854c2689af71e055dc647faad900379dd500f476918b594e2bc19c8af0c9d0


## BLG-sess-fix-6
- summary: Gate pre-flight enforcement and JSON verdict deferred to code-Moderator
- origin: sess-fix-gate-preflight-links/reliability-security
- related_subjects: SUBJ-002, SUBJ-005
- severity: low
- impact: ritual mandate unenforced in fallback; no JSON verdict
- status: open
- justification_hash: sha256:5dfd9a47f6e01471b30dbdae4e5bffc9a590bd4e6b561996416a5460ea6fce00
## BLG-sess-fix-7
- summary: No mechanical doctrine anti-drift proxy; pointers can re-grow duplicate bodies
- origin: sess-fix-doctrine-duplication/operations-engineer
- related_subjects: SUBJ-006
- severity: low
- impact: pointer-деградация может обрасти пересказами
- status: open
- justification_hash: sha256:6ded458522327134e7873495123caf3d8d328d8bb2b37424f50cc73d8ad84734


## BLG-sess-swi-1
- summary: Fallback sessions lack atomic multi-phase artifact creation (crash-resume gap)
- origin: sess-switch-over-control/reliability-security
- related_subjects: SUBJ-001
- severity: medium
- impact: resume can mix stale interphase files with fresh consensus
- status: open
- justification_hash: sha256:b6c0764a2fa0396ca76cb6d2a794f7fbdc85353e8b7fba59959d4a64706edb69


## BLG-sess-swi-2
- summary: Engine-skeleton MODE/pin defect live: control session reproduced mode: bug
- origin: sess-switch-over-control/operations
- related_subjects: SUBJ-001
- severity: medium
- impact: every generated artifact re-incurs the adjudication tax
- status: open
- justification_hash: sha256:b4a0cd17bd28487a241e9a87c0194e86fa6aa5abfed336b515e72c9fcd98a74f


## BLG-sess-swi-3
- summary: Registered-not-enforced amendments carry dual-state transition risk class
- origin: sess-switch-over-control/reliability-security
- related_subjects: SUBJ-003
- severity: medium
- impact: future amendments repeat today's registered-vs-enforced gap
- status: open
- justification_hash: sha256:16731826c0591b161af3be667a53251facbb94b57983801baebdc3c7dc457636


## BLG-sess-sel-1
- summary: Prose-only guarantees mislead as enforced; mark machine vs prose
- origin: sess-selector-documenter-implementation-strategy/reliability-security
- related_subjects: SUBJ-001
- severity: critical
- impact: agents/users trust unverified enforcement claims
- status: open
- justification_hash: sha256:09c566218028909c3e5dbbe26bf868ad5980e4367b16dc87c09aa591f9a18632


## BLG-sess-sel-2
- summary: Enforced guarantee without a code caller is sunk cost; defer until consumer
- origin: sess-selector-documenter-implementation-strategy/operations-engineer
- related_subjects: SUBJ-001
- severity: high
- impact: premature code wastes effort before runtime consumer
- status: open
- justification_hash: sha256:b93d4e2d3800c301c3f92c4fcedc8dfd7c04f57f3fb0f28f7c937feb587fb9b4


