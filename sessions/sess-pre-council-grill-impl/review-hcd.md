# Human-Centric Designer Review

## Summary Position
The Hybrid A+ clarifier pass can stay within acceptable cognitive-load bounds only if its presentation mirrors the Post-Council Clarification Round pattern exactly—and if the fallback file-touch procedure is reduced to a single edit-and-merge action per answer rather than scattered file operations.

## Key Findings
- [high] **<SUBJ-001>** Role-signal solicitation risks "review-stacking fatigue": asking activated roles for 1–2 concerns after scenario approval reads to the operator as a *second* review round because no narrative bridge explains why this is a *signal-gathering* step distinct from the earlier preview acceptance. Without a framing line such as "These are focused signals only—not a re-review"—operators may experience procedural bloat. Solution: the orchestrator emits a one-line preamble before the role-signal collection begins, e.g. `[SIGNAL GATHERING — single-pass, do not re-evaluate]`, placed immediately after step 4 in Pre-Phase 0. This creates a perceptual wall between scenario approval and clarification. Additionally, the CA-3 contract text should explicitly state that role contributions are read-only inputs (not position statements), which calibrates trust correctly.

- [medium] **<SUBJ-004>** Fallback-mode question delivery lacks a concrete template. The draft describes the phase conceptually but does not specify the exact Markdown structure the human-moderator presents to the operator. The Post-Council Clarification Round (§Phase 5 Extension) already uses the `- [ ] Qn (<origin_role>): <text> · why: <decision driver>` checklist form, plus `DISMISS: <n>`. This same form must be adopted verbatim for the pre-council ≤5 list to achieve interaction parity—operators learn one pattern and transfer it. Deviating even slightly (different bullet style, different numbering convention) doubles the mental model the operator must hold at decision time.

- [medium] **<SUBJ-004>** File-touch burden in fallback mode. The task-brief asks whether role signals use per-role files (`ca3-signals-<role>.md`) and where the answers file lives. In fallback, the operator/orchestrator must touch: (a) create/append to signal file(s), (b) create synthesis document with ≤5 questions, (c) receive answers, (d) create the amendment file, (e) update brief version. That is five discrete artifact touches—the most any manual process can avoid—but only if the synthesizer is clearly the *same actor* acting under the `[draft]` CA-3 contract (no separate persona switch). If the orchestrator switches roles mid-flow ("now you are CA-3"), the operator experiences context-switch cost comparable to a second review. Recommendation: consolidate into one "Grill block" artifact containing signals → synthesis → answers zone in a single Markdown file per session.

- [low] **<SUBJ-002>** State-label ambiguity during waiting. While awaiting operator answers, `phase_state` should carry a human-readable label like `"pre-1 (clarification pending)"` rather than a raw numeric or technical state. Operators scanning session status need instant comprehension without cross-referencing the state machine diagram. This parallels the Post-Council label convention (`Resolved (clarifications pending)` → see protocol-core line 246).

- [low] **<SUBJ-003>** Post-answer confirmation gap. After the operator answers, there must be explicit feedback that "your answers landed." In fallback mode this means the orchestrator produces a one-line delta summary (e.g., `Brief v2: 3 answer merges applied, 1 subject unchanged`) visible before Phase 1 proceeds. In code mode, the manifest response includes the diff-hash of the new version. This closes the operator trust loop—they must *see* that their input changed the artifact, not just hope it did.

## Recommendations
- Adopt the Post-Council Clarification Round checklist format verbatim for pre-council questions: `- [ ] Q<n> [<origin_role>]: <text> · why: <one-line driver> · Options: <optional>`, followed by `DISMISS: <n>` instructions, presented as a single batch before any answers are accepted.
- Add the `[SIGNAL GATHERING]` preamble line in the orchestrator output separating scenario approval from the ≤5 question presentation, eliminating perceived duplication.
- Consolidate fallback-mode Grill artifacts into a single file (`grill-session.md` or similar) containing sections: Signals, Synthesis, Operator Answers—and merge directly into brief v2 via append, not multi-file patching.
- Introduce a human-readable `phase_state` display label mapping (`pre-1` → `"Pre-Phase 0 (clarification pending)"`) so operators understand state without reading schematics.
- Require the orchestrator to emit a one-line post-answer delta (merged subjects + version bump confirmation) before proceeding to Phase 1.

## Open Questions
- Should the `[origin_role]` tag use the full role name (e.g., `[Human-Centric Designer]`) or a short alias (e.g., `[HCD]`) in the ≤5-question display? Full names improve clarity for operators less familiar with abbreviations; aliases save space and match the Phase 5 Extension convention of inline role references.
- For SUBJ-004: when multiple concerns from different roles synthesize into one question, should the `origin_role` tag list all contributors (`[Architect, R&S]`) or the dominant contributor only? Multi-origin tagging aids traceability but increases visual weight.
- Does the `enable_clarification_pass` flag belong in the scenario preview artifact (step 4) or only in the bound scenario definition? The former gives the operator visibility earlier; the latter keeps the flag purely architectural.

## Status
agree

## Escalation Reason
(n/a)
