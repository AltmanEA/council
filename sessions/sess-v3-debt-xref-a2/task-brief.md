# Session Task Brief — sess-v3-debt-xref-a2

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **MODE:** dev-engine/v2.0.0
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-xref-a2
- **operator-language-rule:** русский простой язык; термины и идентификаторы пояснять скобками при первом упоминании (§6.1)

### Session Goal

Развилка из `WIP.md` строка 130 (архивная запись debt task #6, консенсус `sess-v3-debt-xref`):
операторская опция **A-2** — нормализовать 24 числовых кросс-документных ссылки вида `§N.N`
(например `§2.7`) в path-form (`docs/spec/documentation-rules §2.7`) одним прогоном Documentation
Worker (навык-единственный-писатель документации) — при закрытии была помечена
«NOT executed, justified only at reopen-breach». Оператор дал явный запрос «проведи консилиум»
(2026-12-08). Совет должен вынести вердикт: **исполнять ли A-2 сейчас** (и если да — в каком
объёме/форме), либо повторно отложить с обновлённым reopen-критерием.

Предмет совета — решение о дизпозиции (execute / defer), НЕ написание кода и НЕ сама правка
`docs/` в этой сессии (правка исполняется только через Documentation Worker после операторского
approve, AGENTS.md §2).

### Verified Facts (фактчекинг оркестратора, 2026-12-08)

1. **Замер шума СЕЙЧАС.** `python3 tools/check_all.py` = **258 findings** total (полный аудит).
   In-scope подпопуляция debt #6 (только cross-ref-шум разрешения):
   `ambiguous-section-reference/low` = **34**, `unresolved-reference/low` = **24**.
   (`exempt-reference` = 4 — НЕ шум, корректные exempt `fallback/index.md`;
   `review-language-compliance` = 193 — ДРУГОЕ правило, вне объёма debt #6;
   `brief-header-alias/medium` = 3 — дефекты пинов, вне объёма.)
   Реальный предмет = 34 + 24 = **58** low. Пороги reopen_criteria debt #6:
   total-low > 100 ИЛИ любой single-token > 15. Сейчас 58 < 100 и топ-токен `Phase 5 Extension` = 9 < 15
   → **порог НЕ нарушен** (запись WIP строка 35 это подтверждает: «currently WITHIN criteria, no action»).
   Значит единственное легитимное основание трогать A-2 сейчас — явный запрос оператора,
   который и есть повод этой сессии.
2. **Что такое A-2.** Из 58 in-scope low: 24 — numeric `§N.N`, которые предикат разрешает ТОЛЬКО
   внутри контекста файла → low «implementation-style». Все они кросс-документные: ссылаются на
   нумерованные разделы `docs/spec/documentation-rules` (у неё реально есть заголовки
   `### 2.7`, `### 7.7`, `## 8.`, `### 2.2`, `### 5.5`, `### 3.2`, `### 3.3`, `### 7.10`).
   A-2 = переписать `§2.7` → `` `docs/spec/documentation-rules` §2.7 `` (привязка файла на строке).
3. **Механика (проверено на коде `tools/check_all.py` rule-4, L1000–1075).** Привязка файла на
   строке («(b) *.md токен непосредственно перед §») резолвит в этот файл: hit по заголовкам → PASS,
   miss → broken-anchor **HIGH**. Для numeric-привязки: целевой файл обязан иметь ЧИСЛОВОЙ заголовок.
   `documentation-rules` имеет все нужные числовые заголовки (см. факт 2) → нормализация
   даёт hit → PASS для всех 24, false-HIGH не возникнет (в отличие от §Name-привязок, где цель
   неоднозначна; те debt #6 принял как structural, A-2 их НЕ трогает).
4. **Локация 24 numeric-находок по файлам:** `docs/spec/documenter-service/index.md` ×6,
   `documenter-service/impl-guide.md` ×4, `docs/guide/index.md` ×3, `docs/spec/glossary/index.md` ×2,
   `docs/guide/version-workflow/index.md` ×2, по 1: `service-contract/error-management`,
   `spec/scenario/index`, `planned-architecture/decisions/index`, `guide/session-scenarios`,
   `guide/operator-workflow`, `guide/getting-started`, `guide/architecture-principles`.
   Итого **12 файлов**.
5. **Частоты numeric-значений:** `§2.7`×8, `§8`×3, `§7.7`×3, `§2.2`×2, единичные `§2`,`§3`,`§3.2`,
   `§3.3`,`§4`,`§5`,`§5.5`,`§7.10` = 5. Часть numeric-ссылок указывает НЕ на documentation-rules:
   `documenter-service/index.md:18` «(`documentation-rules` §7.7)» уже привязан и ловится потому что
   candidate-контекст включает AGENTS.md; часть `§2.7` в documenter-service ссылается на tier-правило
   content-authority (= documentation-rules §2.7). Совет обязан учесть: нормализация безопасна там,
   где цель — документ с ЧИСЛОВЫМ заголовком; ссылки на НЕчисловые цели (например «§Principles»)
   к numeric НЕ относятся и A-2 их не касается.
6. **Стоимость (Operations-ракурс).** Documentation Worker прогон: 12 файлов, prose-only правки без
   изменения заголовков → §7.5 version bump (patch, если чисто проза; minor при структурной правке —
   решает Worker), regenerate manifest (`gen_manifest.py` — единственный писатель манифеста),
   prose-contract синхронизация при необходимости. Acceptance-инвариант debt #6 (OP-3, не машинный
   гейт): post-commit `check_all` low ≤ pre И high ≤ pre.
7. **Прецеденты.** debt #6 основной путь = accept-as-structural (unanimous) + accept-as-convention;
   A-2 был осознанно НЕ исполнен ради Maximum simplicity (24 правки × bump × guide-stale ripple
   против never-gating low). Прецедент batch prose-правки без правки заголовков — debt #4 (ADR paths).
   Прецедент «canon формы ссылки» — `documentation-rules` §7.7 (principle citation, sess-principle-identifiers).

### Focus Areas
- Исполнять ли A-2 сейчас при незакрытом reopen-пороге (только по явному операторскому запросу) —
  или повторно отложить (свежий `deferral_expires` + причина)?
- Объём: все 24 или подмножество с однозначной числовой целью? Как отсечь numeric-ссылки, чья цель
  НЕ documentation-rules или НЕ имеет числового заголовка-цели (риск ложного HIGH)?
- Форма привязки: `` `docs/spec/documentation-rules` §2.7 `` vs `docs/spec/documentation-rules §2.7`
  (backticks обязательны для (b)-биндинга?) + §7.9 link forms.
- Приёмочный инвариант (low ≤ pre, high ≤ pre), route: consensus → propose → operator approve →
  Documentation Worker lands → regenerate manifest → один атомарный коммит (AGENTS.md §2).
- Не создаёт ли частичное исполнение обратный phantom progress / неоднородность конвенции
  (часть guides нормализована, часть нет).

### Questionnaire per Role

**Architect:**
- Q1: Корректна ли дизпозиция «нормализовать numeric-подкласс к path-form» как однократная
  конвенция, или это временная косметика без нормативного основания (§7.2 регламентирует
  идентификаторы документов, не внутритекстовые §)? Нужна ли норма-строка в documentation-rules §7?
- Q2: Как гарантировать «цель имеет числовой заголовок» до правки (pre-check corpus-wide), чтобы
  ни одна привязка не дала ложный broken-anchor HIGH?

**Reliability & Security Specialist:**
- Q1: Риск ложного HIGH при привязке numeric к файлу без такого числового заголовка — достаточен ли
  pre-check, или нужен приёмочный прогон гейтом до мержа?
- Q2: Acceptance-инвариант (low ≤ pre, high ≤ pre) — машинно проверяем или операторская сверка
  (OP-3)? Как зафиксировать чтобы не было silent partial?

**Human-Centric Designer:**
- Q1: Когнитивная выгода оператору/ревизору от −24 low при том что они never-gating? Окупает ли
  явный запрос (не breach) этот surface?
- Q2: Минимальный surface приёмки: одна approve-реплика на packet (объём+форма+инвариант)?

**Operations Engineer:**
- Q1: Стоимость Documentation Worker прогона (12 файлов, bump, manifest) против Maximum simplicity;
  где порог? Окупается ли при never-gating low?
- Q2: Governance-route и атомарность: как связать consensus → propose → approve → Worker lands →
  regenerate → один коммит; нужен ли отдельный backlog-item при частичном исполнении?

### Output Limits
- Maximum findings per role: 5
- Maximum recommendations per role: 3
- Maximum open questions per role: 2
- Total output: ~120 lines

### Expected Discussion Rounds
- 1 round (до 2 при необходимости)

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings
- **analyzer_enabled:** false (meta-task: documentation-only consistency review, Meta-task Exemption
  `session-complexity-threshold.md`; advisory analyzer опущен, прецедент debt-сессий)
- **enable_clarification_pass:** false (CA-3 не запланирован → trace не обязателен)

### Task Complexity Assessment

**Classification:** Moderate

Rationale: выбор дизпозиции (execute/defer) для noise-triage подкласса; читает несколько файлов;
без нового компонента; при execute — обратимо (git revert prose-коммита Worker'а + regenerate
manifest), при defer — только WIP-аннотация. Ни одного Complex-измерения → Moderate.

### Analyzer Artifacts
- Analyzer опущен (meta-task exemption); CA-3 не запланирован.

### Extended Role List
- Operations Engineer (стоимость Worker-прогона, governance-route Documentation Worker;
  прецедент debt-сессий)

### Subjects
- `SUBJ-001`: исполнять ли A-2 сейчас (при незакрытом reopen-пороге, только по операторскому запросу) vs повторно defer
- `SUBJ-002`: объём и форма нормализации 24 numeric-ссылок (все vs подмножество с однозначной числовой целью; backtick-биндинг)
- `SUBJ-003`: pre-check «цель имеет числовой заголовок» против ложного broken-anchor HIGH
- `SUBJ-004`: acceptance-инвариант (low ≤ pre, high ≤ pre) + governance-route + атомарность коммита + phantom-progress guard
