# Session Task Brief — Fix #1: CA-3 Trace Schema Divergence (BLG-sess-doc-5)

## Provenance (copied to consensus-doc header)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-5

### Session Goal
Fix the CA-3 trace-record schema divergence (dogfood run 2, F2/SUBJ-004, severity
critical, operator APPROVE, BLG-sess-doc-5): produce ONE canonical contract for the
CA-3 trace artifact so a future code-Moderator parses it correctly, and land it in
`draft/index.md` §Clarification Pass step 6 + `docs/spec/protocol-core` §Service
Agents + `docs/spec/service-contract` §Ca3ClarifyRecord (+ coupled prose contracts),
with a forward-port decision for v1 per the hotfix flow.

### Background (verified at pin, 2026-11-28)
- `draft/index.md` L154–156 (== `.engine/draft-rehearsal-1/index.md` L155–156): every
  CA-3 invocation appends a record to `sessions/<id>/service-agents/ca-run.jsonl`
  "(append-only, monotonic sequence_id)".
- `docs/spec/protocol-core/index.md` L116 (Observability): `ca-run.jsonl` trace record
  schema is `{timestamp, agent, input_hash, output_hash, decision, operator_overridden}`
  — no `sequence_id`.
- `docs/spec/service-contract/index.md` §Ca3ClarifyRecord (L135–149): the CA-3 content
  artifact is `ca3-clarify.jsonl` with `sequence_id` monotonic records;
  `SessionManifest.configuration_source` (L213) pairs with `ca-run.jsonl` traces.
- Run 2 fallback run actually wrote `service-agents/ca3-clarify.jsonl` per
  Ca3ClarifyRecord and did NOT write `ca-run.jsonl`.
- Round-2 positions (contested, carried to fix plan): CCA — critical DEFECT
  (tooling schema mismatch); DocGov — not a conflict, two distinct artifacts, needs
  prose disambiguation; Architect — medium, fallback exempt from structured contracts.

### Focus Areas
- [ ] Root cause: engine step 6 conflates the generic per-agent **trace** log
      (`ca-run.jsonl`, protocol-core schema) with CA-3 **content records**
      (`ca3-clarify.jsonl`, `sequence_id`). Choose the fix shape:
      (a) step 6 writes the protocol-core trace schema into `ca-run.jsonl` (two-file
      model: content + trace, disambiguated in prose);
      (b) drop the separate trace step for CA-3, keep single
      `ca3-clarify.jsonl` (HCD/Architect option — one artifact, no dual-file confusion);
      (c) rename the trace artifact (e.g. `ca3-trace.jsonl`) to avoid name collision.
- [ ] `sequence_id` scope: confirm it belongs to Ca3ClarifyRecord only; engine step 6
      must not re-define it for the trace file.
- [ ] claim-vs-truth: `service-contract` L137 says `sequence_id` is
      "gap-validated by `check_all.py` (advisory)" — **no such validation exists in
      `tools/check_all.py`** (verified by grep). Decide: implement the advisory check
      in this fix, or fix the prose claim.
- [ ] Where the fix lands: `draft/index.md` (prose IS the implementation in
      fallback), `docs/spec/protocol-core`, `docs/spec/service-contract`,
      prose-contract sync (§1.7: tools/README if any).
- [ ] v1 forward-port: is the CA-3 contract part of v1 (no — CA-3 was added to v2
      drafts after ab9ae1f; v1 fallback has no CA-3), and does anything in `../council`
      need a paired hotfix commit with `backport-of:` trailers, or is this
      draft/spec-only (premise-shift: none)?

### Subject List
- `SUBJ-001`: canonical CA-3 trace/content artifact model (name + schema + which file
  carries `sequence_id`) and the exact text changes to engine step 6 and specs
- `SUBJ-002`: `configuration_source` pairing with the chosen trace artifact
- `SUBJ-003`: `check_all.py` sequence_id advisory — implement vs de-claim
- `SUBJ-004`: forward-port / versioning path (draft + docs/spec only, or v1 hotfix)

### Additional Context / Constraints
- Conducted by the v1 engine (dev-engine, Mode A): `draft/` is the object of
  discussion, never the protocol. Engine materialized: `.engine/ab9ae1f`
  (engine-sync OK, verified 2026-11-28).
- Session is design + changeset proposal; actual landing of doc edits goes through
  the operator step-(5) approve and the Documentation Worker (§2 write rule), one
  atomic commit after this council.
- Operator directive (run 1, authoritative): operator-facing blocks (preview,
  questions, approval card) in Russian with the essence explained.
- Materiality gate from run 2 Q2=B remains a useful lens: divergence is a defect
  when it changes behavior/parsing.
- Subagents launch via the `general` agent; the `force-subagent-model` plugin pins
  the configured model for all subagent launches (operator correction from run 2).
