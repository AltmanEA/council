# Consensus Doc — sess-v3-seldoc-dogfood (window code-dogfood, D1–D3)

## Provenance (copied from task-brief)
- **worktree-path:** /home/pn/projects/council-dev
- **MODE:** dev-engine
- **engine:** v2.0.0@1c797ed
- **arbiter:** n/a (dogfood mini-window, not a gate window)

Окно: code-dogfood (мини-окно D1–D3, решение оператора 2026-12-04). Draft-integrity
guard: kickoff hash 193553605cef878948ec9ee167972e0f6001255b; re-check на всех
kickoff/phase/consensus границах D1, D2, D3 — **без изменений** (все сессии валидны).
Live-дерево: `git diff --quiet` чист; live baseline аудита 61 → 61 на всех точках.

## Ход окна
- **D1 — Selector combat** (`consensus-doc-d1.md`): боевой запрос через
  `tools/selector_query.py` (exit 0, hash вычислен, verified=true) + verifier
  `--guarantee-path adapter` (pass 44/0 {ME:14,LS:4}) + fail-loud демонстрация
  fallback-пути (fail exit 1); ME-vs-PP сопоставление CLI против prose-роли;
  живой ME-гейт: harness отказал prose-роли в записи вне allowance. 6 findings.
- **D2 — negative drills** (`consensus-doc-d2.md`): 7 дриллов в руках не-автора —
  tampered hash / wrong class / bad citation → fail exit 1; scratch-удаление
  manifest-doc → DOC-A-16; фиктивный audit engine → DOC-A-01; tokens=999999 →
  **pass** (breach-демонстрация D2-F2); fail-closed positive → fail. 7 findings.
- **D3 — closure**: guarantee-marker по всем артефактам окна — 0 findings;
  hardening доказательной базы: `d2-drill1b-integrity-dup.json` (слепое поле
  `integrity.manifest_sha256`: подменён → верификатор pass) и ME-gate repro
  (raw `permission.rejected` на не-conforming имя аудита; позитивный контроль —
  цикл 6 `selector-SEL-DOGFOD-001.md` записан тем же механизмом ⇒ SEL-I-01
  работает ровно по спецификации); closure-данные BLG-sess-sel-2/sel-3.

## Итоговое наблюдение
Кодовый контур Selector (CLI + verifier gate) и расширенный audit-контракт
Documenter (controlled-file-deletion, audit-invariants) **работают в бою как
декларировано**: детерминированные гарантии ME наблюдаемы числами, prose-путь
честно деградирует в PP/LS, negative-гейты срабатывают, fail-loud корректен.
Найденные расхождения — не отказы гейтов, а дырки покрытия проверок (см. Action
Items) и решения по контракту классов (SEL-I-08/09).

## Инциденты (честная фиксация)
1. **WAL-дефекты оркестратора (процедурные, найдены RelSec в D3):** seq 11
   `d2-kickoff` pre без формального post; seq 15 claims-verification post без pre.
   Зааннотированы в WAL seq 20 (история не переписывается). Содержательно на
   findings не влияют.
2. **Неверный вывод роли о ME-гейте (D3):** роль заключила «edit denied even by
   pattern» — опровергнуто оркестратором: имя `d3-megate-repro-audit.md` не
   соответствует паттерну `selector-*.md`; позитивный контроль (цикл 6)
   подтверждает запись conforming-имён. Вывод роли отклонён.
3. **Инцидент метода D2:** первая подмена hash попала в непроверяемое
   `integrity.*`-поле → silent pass — породил находку D2-F1 и hardening-артефакт.

## Closure-данные (кандидаты; закрытие — решение оператора)
**BLG-sess-sel-3** (activation контракта на не-fallback runtime, gating «code-Moderator
**or equivalent programmatic caller**»): CLI-контур циклов 2–6 + D1–D3 удовлетворяет
enforceable core [SHA-256 verify ✓ / validators ✓ / telemetry emit ✓ / budget clamp
частично — token ceiling не проверяется, D2-F2; контрактом токены «observational,
never coercive»]. Кандидат: annotation `activated_via: cli-code-dogfood-consumer` +
переход в deferred-pending-regression. Доказательства: d1-envelope.json (hex64
hashes верbatim), d1-verify-adapter.json (44/0), d2-drill1..7.
**BLG-sess-sel-2** (class-correctness + honestly-computed ME tokens): (б) честно
вычисленные ME-токены — **полностью доказано** (hash verbatim, citation drill 20/0,
fail-loud на подмене класса); (а) class-correctness — частично (enforceability 18/0
против inventory + drill 2; но presence-only предикат и нерешённая классификация
SEL-I-08/09 = D1-F1 остаются gated). Кандидат: частичное закрытие (ME-honesty
satisfied), class-correctness — отдельный bounded scope (SEL-I-08/09 решение +
upgrade предиката). Ноль fabricated-fact/wrong-source инцидентов за окно
(citation drill 20/0 + negative drills).

## Action Items
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/architect · review: review-architect · subjects: SUBJ-001 · severity: medium · summary: SEL-I-08/09 class LS though CLI+verifier enforce hash/citation mechanically · impact: guarantee matrix misstates enforcement of real ME checks · hash: sha256:dff2624557b25d926e549ef7328c30daf53b4ecbd1c1514172d71cd6e41bb045`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/reliability-security-specialist · review: review-reliability-security · subjects: SUBJ-002 · severity: medium · summary: verify omits tokens_used ceiling check though SKILL marks budgets ME · impact: budget guarantee claimed ME passes 999999 tokens unflagged · hash: sha256:fb6e08e852121c20646370df2994cbcb0713a03498f7a51612088fa7fe51bc27`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/architect · review: review-architect · subjects: SUBJ-002 · severity: medium · summary: verifier never reads kernel-computed injection flags; drill absent · impact: injection detection promised, unverified by post-call gate · hash: sha256:32211e71aef4d5f818ab000655f8c6a664e77bafb45acf92464a99c424ccd192`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/reliability-security-specialist · review: review-reliability-security · subjects: SUBJ-002 · severity: medium · summary: files_read loose range lets overcount claim though spec says exact obs · impact: telemetry honesty bound not machine-verified for inflation · hash: sha256:19382cde88031c8711bd9fd6f9bdb0d15bad81052be4bf89e34eefe36542d522`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/reliability-security-specialist · review: review-reliability-security · subjects: SUBJ-002 · severity: low · summary: audits_written check binary: any file in audit_dir passes, no name pattern · impact: audit-file presence claim weakly verified · hash: sha256:8657455d738559c1644843368d9b0a9858622fa175116355669280ed34decfa4`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/reliability-security-specialist · review: review-reliability-security · subjects: SUBJ-002 · severity: low · summary: integrity.manifest_sha256: unchecked duplicate field, blind to verifier · impact: duplicate hash field creates silent-pass tamper target · hash: sha256:445471d94fd14057b95e5b7c45b03e2cf1090708d9b62a7c6dd1387d630b2505`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/human-centric-designer · review: review-hcd · subjects: SUBJ-002 · severity: low · summary: verifier violation strings uneven: missing field path and contract pointers · impact: non-author cannot locate checked field or fix source fast · hash: sha256:f36fb1497300f99b1a7408687d6571c8710f1cc535fe850ecd685f37c20ca5c7`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/architect · review: review-architect · subjects: SUBJ-002 · severity: medium · summary: negative drills D2 not preserved as verifier regression unit-tests · impact: regressions in gates can silently return · hash: sha256:cd02d63150681e946386a1ee911d896cbe3ce69d9b97dc7b454fd0bf9d933766`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/human-centric-designer · review: review-hcd · subjects: SUBJ-001 · severity: low · summary: Layer 2 task_summary says Index-only discovery though L2 reads bodies · impact: form mislabeling misleads consumers of envelope summaries · hash: sha256:8ea50113fc7aec67f2783dc684276b6d20230d3695cfcfc583f0563b8a55f82b`
- [ ] `scope: project · origin: sess-v3-seldoc-dogfood/reliability-security-specialist · review: review-reliability-security · subjects: SUBJ-001 · severity: low · summary: error_kind unknown accepted by verifier, absent from SKILL and schema enum · impact: prose-contract drift: undocumented accepted value · hash: sha256:cb21965b1465fba840f684b29081c9250a78978d3a84c5ad77806b8fdefe54a9`

## Subjects
- SUBJ-001: Selector контрактный контур (CLI, роли, SKILL-контракты)
- SUBJ-002: верификатор и предикаты гейтов (selector_verify.py, check_all.py группы)
- SUBJ-003: доказательная база гарантийных классов (ME/PP/LS маркировка, closure sel-2/sel-3)

## Гарантийный маркер
(PP) no independent machine verifier — класс отражает путь вызова сессии;
детерминированные прогоны исполнены оркестратором, дословные артефакты в директории
(d1-*, d2-drill1..7, d2-drill1b, wal.jsonl seq 1–22).
