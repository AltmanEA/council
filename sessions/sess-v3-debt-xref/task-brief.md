# Session Task Brief — sess-v3-debt-xref

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **MODE:** dev-engine/v2.0.0
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-xref

### Session Goal

Выбрать дизпозицию закрытия WIP Debt task #6 «Low-severity cross-ref noise — disambiguate
or accept as structural»: принять ~57 low-находок как постоянный структурный шум (a) или
батч-дизамбигуировать top-frequency токены явными файловыми привязками в прозе (b).
Определить: реальную природу и разбивку шума, где проходит граница «структурный» vs «устранимый»,
объём changeset'а и нужен ли инструментальный guard. Сессия выбирает план, изменения в
`docs/` исполняются только через Documentation Worker после операторского approve.

### Verified Facts (фактчекинг оркестратора, 2026-12-02)

1. **Замер шума.** `python3 tools/check_all.py` = **66 findings** total. Разбивка по
   правилу+severity: `ambiguous-section-reference/low` = **33**, `unresolved-reference/low`
   = **24**, `exempt-reference/low` = **4**, плюс 5 brief-header/medium (это НЕ этот task —
   известные дефекты пинов из debt #3, вне объёма). Итого low cross-ref-шум = **61**
   (WIP-оценка «~50» занижена; уточнить в annotation). Из них `exempt-reference` = 4 —
   это НЕ шум разрешения: `fallback/index.md` в 4 спеках корректно помечен exempt
   (implementation territory, AGENTS.md §1.6), предикат их лишь informational-лог.
   Реальный «дизамбигуируемый» кандидат = 33 ambiguous + 24 unresolved-low = **57**.
2. **Разбивка ambiguous (33) по токенам (частоты):** `Phase 5 Extension` ×9,
   `SessionManifest` ×6, `Core Principles` ×4, `Pre-Phase 0` ×3, `Principles` ×2,
   `ConsensusVerdict` ×2, единичные ×9 (`Session`, `Schema`, `RoleReview`, `Role Model`,
   `Role Activation Rules`, `Phase 5`, `Consensus Document Structure`). Топ-6 токенов =
   26/33 (79%). Это §Name-токены, совпадающие с заголовками/терминами в нескольких
   документах (spec+guide split + общий глоссарий) — подтверждает тезис WIP о
   «structural byproducts of Spec+Guide split and shared terminology».
3. **Разбивка unresolved-low (24):** ВСЕ — numeric §refs (`numeric §N.N` matched no numbered
   heading). Частоты: `§2.7` ×8, `§8` ×3, `§7.7` ×3, `§2.2` ×2, единичные. Это КРОСС-ДОКУМЕНТНЫЕ
   числовые ссылки guides→`documentation-rules` (у неё нумерованные §2–§8), которые предикат
   разрешает только внутри контекста файла → low «implementation-style». Это ОТДЕЛЬНЫЙ класс от
   ambiguous: чинится не файловыми привязками §Name, а либо (i) принятием как implementation-style
   convention, либо (ii) преобразованием в `docs/spec/documentation-rules §2.7` форму.
4. **Локация шума.** low cross-ref-находки: `docs/spec/` = 47, `docs/guide/` = 10. Top files:
   `planned-architecture/decisions` ×8, `service-contract/index` ×7, `protocol-core/index` ×7,
   `documenter-service/index` ×6, `documentation-rules/index` ×5, `impl-guide` ×4.
5. **Механика предиката** (`tools/check_all.py` L1000–1063, rule-4 cross-ref-anchors): §Name
   с привязкой файла на строке (`docs/spec/… §Name` или sibling) → разрешается в этот файл
   (hit→pass, miss→broken-anchor HIGH). Без привязки → containing-file+hint, затем
   corpus-wide heading index: 1 match→pass, ≥2→**ambiguous LOW**, 0→**unresolved MEDIUM**.
   Numeric → только внутри контекста, miss→**unresolved LOW**. КЛЮЧЕВОЕ: (b)-фикс «привязать
   файл на строке» для ambiguous-токена переводит low→(hit: pass) ИЛИ (miss: broken-anchor HIGH).
   То есть b-правки РИСКУЮТ поднять low-шум до high если привязка неверна. Это material-риск
   против «prose-only, no heading change» обещания WIP (l.82).
6. **Нормативные якоря:** `docs/spec/documentation-rules/index.md` §7.2 (cross-references use
   stable anchors, reference by canonical identifier), §7.9 (link forms: sibling + repo-root-absolute),
   §7.7 (principle-citation by bold name — прецедент «канон формы ссылки», consensus
   sess-principle-identifiers). `docs/spec/glossary/index.md` — определения `SessionManifest`,
   `Core Principles`, `ConsensusVerdict`. Прецедент batch-правки прозы без изменения заголовков:
   debt #4 (ADR provenance paths, 1 коммит) + debt #2 (prose-contract sync §1.7).
7. **Never-gating:** все эти правила advisory (low/medium), никогда не блочат (OP-3 commit audit
   = контроль, revert = восстановление). Maximum simplicity: не строить guard ради low-шума без
   потребительского сигнала.

### Focus Areas
- Является ли весь 57-шум однородно «структурным», или numeric-unresolved (24) и ambiguous (33)
  требуют РАЗНЫХ дизпозиций (a для одного класса, b для другого)? Гибридная дизпозиция допустима?
- Риск (b): привязка файла поднимает low→broken-anchor HIGH при неверной цели (§Fact 5). Где
  безопасный порог: только top-N токенов с УНИКАЛЬНЫМ каноническим носителем (Phase 5 Extension
  → engine/service-contract; SessionManifest → glossary/service-contract)?
- Если (a) accept — где ДОКУМЕНТИРОВАТЬ решение (annotation WIP task #6? одна строка в
  documentation-rules §7? backlog annotation?), и не создаёт ли это обратный phantom progress
  («шум принят» без критерия ре-открытия при росте)? Нужен ли reopen-порог (например «если
  total low > 100 или любой single-token > 15 — пересмотреть»)?
- Инструментальный guard: нужен ли advisory «ambiguous-token frequency» трекер, или это
  scope-creep против Maximum simplicity (прецедент debt #7 deferred-predicate threshold)?
- Объём changeset'а при (b): сколько токенов реально закрыть за один атомарный prose-only
  коммит, и как гарантировать «no heading text changes» (только добавление префикса-привязки
  перед `§`)?

### Questionnaire per Role

**Architect:**
- Q1: Две подпопуляции (ambiguous §Name vs numeric cross-doc) — одна ли дизпозиция или разные?
  Корректно ли «structural» утверждение WIP для обеих, или numeric — это defect conventions
  (guides должны ссылаться `docs/spec/documentation-rules §2.7`, не `§2.7`)?
- Q2: (b)-риск low→high при неверной привязке — достаточен ли критерий «привязывать только к
  документу с ЕДИНСТВЕННЫМ носителем токена», или нужен corpus-wide uniqueness pre-check перед
  каждой правкой?

**Reliability & Security Specialist:**
- Q1: (a) accept-without-criterion = phantom-progress-риск (шум «принят» без reopen-триггера,
  тихо растёт). Нужен ли числовой reopen-порог в annotation, и кто его проверяет (advisory
  rule vs ручной замер)?
- Q2: (b) массовая prose-правка 61→меньше — regression-риск: одна ошибочная привязка = new HIGH
  broken-anchor, невидимый пока не запустят check. Нужен ли приёмочный инвариант «check_all low
  строго уменьшается, high не увеличивается» в критерии?

**Human-Centric Designer:**
- Q1: Когнитивная цена 57 low-находок для оператора/будущего ревизора: «cries wolf» vs шум
  легитимен? При (a) — как записать решение чтобы читатель понял «это осознанный accept, не
  забытый долг», без деградации сигнала?
- Q2: Минимальный surface приёмки: одна операторская реплика approve на packet (дизпозиция +
  порог + changeset-объём) — ок, или нужна раздельная приёмка по двум подклассам?

**Operations Engineer:**
- Q1: Стоимость: (a) 1 annotation строка (0 правок docs) vs (b) batch правка 26 токенов
  через Documentation Worker + regenerate manifest + version bumps (spec minor per §7.5).
  Где порог Maximum simplicity? Окупается ли b при том что noise never-gating?
- Q2: Governance-маршрут: правки `docs/` — только Documentation Worker (AGENTS.md §2),
  annotate WIP task #6 — оркестратор (implementation file). Как связать: консенсус → propose
  → operator approve → Documentation Worker lands? Нужен ли отдельный backlog-item если (b)
  откладывается частично?

### Output Limits
- Maximum findings per role: **5**
- Maximum recommendations per role: **3**
- Maximum open questions per role: **2**
- Total output: **~120 lines** — shorter is acceptable.

### Expected Discussion Rounds
- **1 round** (до 2 при необходимости)

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** false (advisory analyzer опущен, операторский lightweight-протокол,
  прецедент sess-v3-debt-sel5 / sess-v3-debt-tests / sess-v3-debt-wal4 / sess-v3-debt-blhg)
- **enable_clarification_pass:** true
- **ca3_skipped:** true
- **ca3_skip_reason:** operator (лёгкий протокол; уточнения через Post-Council Clarifications)

### Task Complexity Assessment

**Classification:** Moderate

Rationale: выбор дизпозиции + порог + объём changeset'а для noise-triage; чтение нескольких
файлов, без нового компонента; при (b) — обратимо (git revert prose-коммита), при (a) — только
annotation.

### Analyzer Artifacts

- Analyzer опущен (см. Analyzer Settings); сигналы CA-3 не собирались (skip documented).

### Extended Role List

- Operations Engineer (стоимость приёмки (a) vs (b), governance-маршрут Documentation Worker;
  прецедент debt-сессий)

### Subjects

- `SUBJ-001`: дизпозиция ambiguous §Name-подкласса (33) — accept vs file-bind batch
- `SUBJ-002`: дизпозиция numeric-unresolved-подкласса (24) — accept vs normalize-to-path-form
- `SUBJ-003`: форма accept-решения и reopen-порог (если (a)) — carrier + числовой триггер
- `SUBJ-004`: объём changeset'а + (b)-риск low→high + acceptance invariant + guard scope-creep
