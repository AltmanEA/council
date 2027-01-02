<!-- CHANGES v0.11.1: closing step: shipped subset prose lists the bump classifier and shared text helpers (matches project-boundaries 0.5.0) -->
<!-- CHANGES v0.11.0: step 2: document-home shipped subset includes the document audit engine and shared text helpers -->
<!-- CHANGES v0.10.0: step 1 boundary refactor: host core documentation corpus includes the documentation canon exported from the pinned document-home tag; core classification table and build stage updated -->
<!-- CHANGES v0.9.0: ownership boundary, shipped subsets, pin semantics and reverse pin delivery consolidated into project-boundaries; distribution spec keeps mechanics and links the new spec -->
<!-- CHANGES v0.8.0: DR-AC8: DocAssist wheel built from the council-docs pin; lock group council_docs_docassist_wheel/_sha256 replaces the retired docassist_* group (ten-key lock) -->
<!-- CHANGES v0.7.0: VB implementation-home pin: council_impl_* lock group, 16-implhome section, sync_implhome.sh, core skills removed, acceptance A11 -->
<!-- CHANGES v0.6.1: VA3 follow-up: Documenter workflow wording in §8 updated to approval answer per documentation-rules §6.1 -->
<!-- CHANGES v0.6.0: VA2 reverse pin delivery: tools/sync_docshome.sh materializes the pinned documentation skill + writer cluster from bundle.lock into the Council dev workspace; check_all/classify_bump/hook import the delivered path -->
<!-- CHANGES v0.5.0: VA1 document-home pin: seven-key bundle.lock (council_docs_* group), 15-docshome install.d section and manifest generation, core extract of documentation skill + writer cluster, 15-stage dry run (A10) -->
<!-- CHANGES v0.4.0: Remove retired opencode-aside from the distribution spec (track 0'): four-key bundle.lock, sections council+docassist, legacy host removal procedure, 14-stage acceptance -->
<!-- CHANGES v0.3.1: canonicalize archive-over-the-wall as normative for confirmed external-adopter audience; second-place digest publication as binding release obligation (closes sess-v4-dist-channel OQ2, operator decision 2026-12-21); strip invalid @version fields from element metadata lines (docassist ELEMENT_FIELDS allows only id/annotation/replaces) -->
<!-- CHANGES v0.3.0: promote draft to active: rewrite under canonical D1-D8 of consensus sess-v4-dist-channel (vendored bundle channel, sectional installer, opencode.jsonc write authorization, doctrine wording, acceptance matrix A1-A9) -->
<!-- CHANGES v0.2.0: Spec+Guide dist migration (consensus sess-dist-spec-guide-migration): Option X content policy, docs/spec corpus, translation subsystem retired (§7), host-transition notices (§5), Option-Y extension row, no-translation acceptance criterion -->
# Council Distribution System Changelog

## 0.1.0 — 2026-11-21

Initial specification. Defines zero-registry archive-based distribution
with core/template separation, `init`/`overlay` installer, and self-updater.
