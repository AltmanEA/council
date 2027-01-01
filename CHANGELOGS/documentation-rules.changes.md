<!-- CHANGES v0.21.0: step 0 refactor: extract operator communication and closed answer grammar to operator-communication; pointer retained at section 6 -->
<!-- CHANGES v0.20.0: VA3: unified closed answer grammar for both approval paths; documentation path as special case (одобрено / одобрено: <object>), dual-lexicon transition, legacy approve wording retired after pilot -->
<!-- CHANGES v0.19.0: одобряю: карточка решения и грамматика ответа в правилах документации -->
<!-- CHANGES v0.18.0: consensus sess-v5-operator-communication D5-D6: §6.1 adds language-check modes and acceptance barrier (observation, >=15, hard mode rewrite-only) and propagation class; operator approve 2026-12-28 -->
<!-- CHANGES v0.17.0: consensus sess-v5-operator-communication D3-D5: extend §6.1 Operator Communication (human-first format, Short-for-the-Operator block, stop-list and exceptions, two-layer translation dictionary and sync rule; operator approve 2026-12-28) -->
<!-- CHANGES v0.16.1: Card M3-1 (docassist write-path migration item 3): bind unbound §-refs to canonical files in 5.1 and 7.7 (operator approve: cross-reference binding in documentation-rules, 2026-12-19) -->
<!-- CHANGES v0.16.0: BLG-sess-fix-7 (consensus sess-v3-win1-backlog): drift reserve under ownership rule; mechanical predicate deferred to first detected drift incident -->
<!-- CHANGES v0.15.0: Activate §7.10 output-surface markers + presence-only guarantee-marker predicate (consensus sess-v3-sel-2-markers, operator approve packet B) -->
<!-- CHANGES v0.14.0: add §7.10 Guarantee Enforceability Marking (consensus sess-v3-sel-1-closure, BLG-sess-sel-1) -->
<!-- CHANGES v0.13.0: Add §6.1 Operator Communication: operator-facing text in plain Russian, options with pros/cons, time/ID tokens explained at first mention -->
<!-- CHANGES v0.12.0: S5.1 doctrine restatement reduced to canonical-name citation + pointer (consensus sess-fix-doctrine-duplication) -->
<!-- CHANGES v0.11.0: Add §7.9 Engine Artifact Link Conventions (sibling form + repo-root-absolute spec refs, forbidden ../docs/ and draft/ forms, advisory engine-links coverage) per consensus sess-fix-engine-links -->
<!-- CHANGES v0.10.1: sess-fix-silent-routing: §2.2 capability note — manifest-source-drift advisory verify-and-signal (BLG-sess-doc-6) -->
<!-- CHANGES v0.10.0: Spec+Guide model adoption: §2 two-tree layout, §3 language policy, §4 glossary RU-source, §5.5 Migration Protocol, §7.8 guide regime (consensus sess-doc-redesign-spec-guide) -->
<!-- CHANGES v0.9.0: §3.3 RU synchronization suspended pending translator update (operator decision 2026-11-26): report-only drift audit during suspension; lift condition = upstream techdoc-translator release via sync_translator.sh + removal of # patched: annotations; RU mirror synced in same changeset -->
<!-- CHANGES v0.8.0: Added section 7.7 Principle Citation Form: bold-name citation mandatory, acronyms and positional references prohibited (consensus sess-principle-identifiers 2026-11-25) -->
<!-- CHANGES v0.7.0: §4.1 Glossary Management — entry grammar made normative for machine-consumed glossaries (operator-approved 2026-11-23, root cause of the host glossary format defect): round brackets hold the Russian equivalent only (engine enforce_glossary substitutes contents verbatim); annotations/category tags/synonyms go after the closing parenthesis; no-equivalent entries (ru=None) allowed only in human-reference glossaries; deterministic pre-flight check_drift.py --validate-glossary referenced. Root cause fixed: previously only translation-project/contract.md carried the grammar while §4.1 described fields in prose and invited free-form category tags. RU mirror synchronized; RU Version aligned 0.5.0->0.7.0 (closes pre-existing Version mismatch flagged by check_drift during E-7 cleanup). -->
<!-- CHANGES v0.6.0: удаление нормы Concurrency limit из §5.4 documentation-rules -->
<!-- CHANGES v0.5.0: Fixed stale normative references after Documenter v1.5.0 reconstruction (manifest provenance anchored in §2.2/gen_manifest.py; removed archived configuration-guide/mvp-interfaces pointers; clarified session workspace scope outside Documentation Worker/Documenter docs scope). RU mirror synchronized. -->
<!-- CHANGES v0.4.0: Add §2.7 Content Authority and Precedence as the normative conflict-resolution home; redirect AGENTS and service-contract pointers -->
<!-- CHANGES v0.3.0: Classification vocabulary: §5.2 Phase 3 delegation now carries classification mechanical|semantic instead of trust level (EN+RU, structure parity preserved) -->
<!-- CHANGES v0.2.1: Promotion to active status per operator request 2026-11-20 (readiness review) -->
<!-- CHANGES v0.2.0: status vocabulary extension and addition of the Archive Layout section -->
# Changelog: documentation-rules

<!-- CHANGES v0.1.1: §2.5 first words reworded ("Changelog files store version history...") to avoid check_drift metadata-fingerprint false positive on body lines starting with the known key prefix `Version`; has_translation field added; RU created via Translation Project CLI (cloud consent, ADR-012). -->
<!-- CHANGES v0.1.0: Initial version — normative home of documentation rules relocated from AGENTS.md §§2–8 (section numbering preserved); created per operator-approved plan, sess-agents-context-slimming 2026-11-15. -->
