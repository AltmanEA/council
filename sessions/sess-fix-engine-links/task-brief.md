# Session Task Brief — Fix #3: Broken Cross-Links in Engine after Spec+Guide Migration (SUBJ-001, critical)

> **purpose:** исправление находки #3 fix-плана серии догфуд (критическая, SUBJ-001,
> Arch/DocGov/CCA/TA converge; решение оператора run 2 Q2=A: rewrite + base-URI + pre-flight).

## Provenance (copied to consensus-doc header)
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** BLG-sess-doc-4 (связан; pre-flight — см. SUBJ-003)

### Session Goal
Устранить класс битых перекрёстных ссылок в движке (сработал третий раз): (1) переписать
`../docs/…`-ссылки в `draft/`-источниках на корректные `docs/spec/…`-пути; (2) устранить
неоднозначность `draft/…`-ссылок из артефактов `.engine/` (нет базового URI) — зафиксировать
конвенцию base-URI, валидную в ОБОИХ контекстах потребления (каталог `draft/` и материализованный
`.engine/<pin>/`); (3) решить, входит ли механический pre-flight воровка ссылок в этот фикс
или остаётся отдельным пунктом BLG-sess-doc-4; (4) решить вопрос forward-port в v1 (frozen fallback).

### Background (verified at pin, 2026-11-28)
- `draft/index.md` (источник движка) содержит 5 мест `../docs/protocol-core/index.md` /
  `../docs/glossary/index.md` (L18, 307, 317, 336, 342). Из `draft/` они ведут ВНЕ репозитория
  (`../docs` = корень выше репо); из `.engine/<pin>/` — в несуществующий `.engine/docs/`.
  Оба контекста битые. Класс сработал третий раз (серия догфуд).
- `draft/…`-ссылки между файлами движка: `draft/index.md` L107 (`draft/session-task-brief-template.md`),
  `draft/session-consolidation-prompt.md` L109, L118 (`draft/index.md`),
  `draft/session-task-brief-template.md` L21, L60, L70 (`draft/index.md`), L81
  (`draft/session-complexity-threshold.md`). Из `draft/` они битые (двойной префикс:
  `draft/draft/index.md`); из `.engine/<pin>/` — битые (нет каталога `draft/` внутри).
  Файлы материализуются РЯДОМ друг с другом (`gen_engine.sh` снимает префикс источника),
  поэтому sibling-ссылка (`index.md`, `session-complexity-threshold.md`) резолвится в обоих
  контекстах — кандидат на канон (решение консилиума, SUBJ-002).
- `tools/gen_engine.sh` — генератор движка (git plumbing, `--path draft/` для dogfood);
  движ — генерируемый артефакт, правки только в источнике + перематериализация с нового пина.
  Существующие пины (`draft-rehearsal-1`) — история, не правится.
- `check_all.py` link-integrity резолвит только `docs/spec|guide/…` токены от корня репо
  (`_LINK_DOC_PATH_RE`); `../docs/…` и `draft/…` токены НЕ проверяются — класс гниёт молча.
- v1-fallback (`../council/`, origin/master@ab9ae1f) содержит тот же дефект (5× `../docs/…`
  в `fallback/index.md`), но fallback **frozen** (AGENTS.md §1.5): изменение требует
  явного запроса оператора + подтверждённого критического дефекта.
- Решение оператора run 2 (Q2=A, авторитетно): «rewrite + base-URI + pre-flight» — направление
  задано; конкретная конвенция base-URI и граница pre-flight — предметы этого консилиума.
- Прецеденты фиксов серии: `sess-fix-ca3-trace-schema` (4/4 agree), `sess-fix-silent-routing`
  (4/4 agree, CA-3 all-A) — тот же формат: design + changeset proposal → оператор step-(5)
  approve → Documentation Worker → один атомарный коммит.

### Focus Areas
- [ ] SUBJ-001: каноническая нотация ссылок на спеки в источниках движка: `docs/spec/…` от корня
      репо vs иная форма; как фиксируется base-URI, чтобы ссылка была машино-резолвимой и из
      `draft/`, и из `.engine/<pin>/`.
- [ ] SUBJ-002: починка sibling-ссылок между файлами движка (`draft/index.md` → `index.md`?):
      единая форма, валидная в обоих контекстах; аргументация против абсолютных `draft/…`.
- [ ] SUBJ-003: граница с BLG-sess-doc-4: входит ли pre-flight валидатор ссылок движка
      (блокирующий на gate, не в аудите) в этот фикс или остаётся отдельным high-пунктом.
- [ ] SUBJ-004: forward-port: чинить ли `../docs/…` в v1 fallback (frozen; hotfix-flow v1.0.x
      с backport-of-трейлерами) или draft-only + `premise-shift: none`.
- [ ] SUBJ-005: где нормативно фиксируется конвенция base-URI (draft/index.md-доктрина?
      protocol-core? documentation-rules?) + prose-contract sync (§1.7: tools/README, SKILL.md
      — если затронуты).

### Subject List
- `SUBJ-001`: canonical spec-link notation + base-URI convention for engine artifacts
- `SUBJ-002`: sibling-reference form for intra-engine links (valid in both consumption contexts)
- `SUBJ-003`: scope boundary with BLG-sess-doc-4 (pre-gate link checker in or out)
- `SUBJ-004`: v1 forward-port / frozen-fallback decision (premise-shift)
- `SUBJ-005`: normative home of the base-URI convention + prose-contract sync

### CA-3 Clarification Answers (brief v2, merged 2026-11-28)
- **Q1 = A:** канон — sibling-форма (`index.md`) для intra-engine-ссылок + `docs/spec/…` от
  корня репо для spec-ссылок; base-URI фиксируется в DIST-SOURCE/ENGINE-заголовке материализации.
- **Q2 = рекомендация оркестратора:** co-обновление `_LINK_DOC_PATH_RE` (запрещённые формы
  `../docs/…`/`draft/…` становятся проверяемыми в advisory-аудите) — ВХОДИТ в этот фикс;
  блокирующий pre-gate валидатор — остаётся BLG-sess-doc-4.
- **Q3:** v1 frozen fallback НЕ трогать; draft-only + `premise-shift: none` (нет paired hotfix).
- **Q4 = рекомендация оркестратора:** канонический дом конвенции base-URI —
  `documentation-rules`; прочие документы только ссылается на него.
- **Q5 = рекомендация оркестратора:** дешёвая advisory-проверка разрешимости ссылок движка в
  `check_engine_sync.py`; полный блокирующий pre-gate — BLG-sess-doc-4.

### Additional Context / Constraints
- Conducted by the v1 engine (dev-engine, Mode A): `draft/` is the object of discussion,
  never the protocol. Engine materialized: `.engine/ab9ae1f` (engine-sync OK, verified 2026-11-28).
- Session is design + changeset proposal; landing of doc edits goes through operator step-(5)
  approve and the Documentation Worker (§2 write rule), one atomic commit after this council.
- Operator directive (run 1, authoritative): operator-facing blocks (preview, questions,
  approval card) in Russian with the essence explained.
- never-gating принцип аудита (commit-audit-as-error-control): pre-flight, если войдёт,
  блокирует только на gate-окне (решение run 2), не в advisory-аудите.
- Subagents launch via the `general` agent; the `force-subagent-model` plugin pins the
  configured model for all subagent launches (operator correction from run 2).
