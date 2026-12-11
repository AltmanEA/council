# Session Task Brief — sess-v3-dogfood-v3

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-dogfood
- **engine:** draft@1c797ed
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-dogfood-v3
- **backlog_id:** BLG-sess-v3--4

### Session Goal

Провести fabricated stress-test-сессию консилиума на движке v3-draft (Mode B) —
слот V3 evidence-лидера BLG-sess-v3--4: ≥3 глубоких вызова Selector Layer 2 с
`reveal_code=True`, честная телеметрия, измерение cost range (токены/файлы против
бюджетов). Плюс боёвая проверка R4: сессия впервые закрывается по новому контракту
cost baseline (консенсус `sess-v3-dogfood-v2`). Итог — consensus-doc +
evidence-запись; правки `draft/` — только отдельным утверждённым коммитом.

### Focus Areas
- Есть ли сегодня реальный потребитель enriched-полей манифеста (`summary` +
  механический `content_hash` + авто-`guide_ref` + router-блок из волны L31/F3):
  advisory-правила `check_all.py`, gate-префлайт, будущий code-Moderator,
  Selector Layer 1/2 manifest-first routing.
- Если потребителя нет — судьба L31: удаление из плана DEFERRED-зоны (default per
  D2, консенсус `sess-v3-opening-consilium` Q2 consumer-gated) vs сохранение defer.
- Цена enrich для текущих практик: кто платит (генератор `gen_manifest.py`,
  аудит `manifest-source-drift`) и кто выигрывает (роль/оператор/инструмент).
- Границы: Maximum simplicity, не плодить новые артефакты/сервисы, manifest schema
  не менять без потребителя.

### Questionnaire per Role

**Architect:**
- Q1: Кто сегодня читает манифест программно (gen_manifest, check_all,
  selector Layer 1/2, gate preflight) и есть ли среди них потребитель
  enriched-полей, а не только id/path/title/version?
- Q2: Если enrich мёртв — удаление из DEFERRED-зоны чисто или оставляет висячую
  ссылку (BLG-sess-doc-8, dogfood fix-list L31 в git-истории)?

**Reliability & Security Specialist:**
- Q1: Какой failure mode у преждевременного enrich (дрейф enriched-полей ↔
  источник, ложная свежесть summary, content_hash как новый surface drift)?
- Q2: Какой failure mode у удаления (потеря отложенного намерения, повторная
  находка с нуля, cost повторного планирования)?

**Human-Centric Designer:**
- Q1: Видит ли оператор из текущего манифеста, какой документ читать по задаче,
  или 816-строчный префикс находки L31 остаётся нерешённым практически?
- Q2: Читаемо ли решение «удалить defer» через месяцы без реставрации контекста?

**Operations Engineer:**
- Q1: Какова эксплуатационная цена поддержки enriched-полей (перегенерация,
  drift-аудит, тесты) против измеряемой выгоды сегодня?
- Q2: Есть ли операционный потребитель в близком плане (code-Moderator tripwire
  D4, BLG-sess-sel-3) и меняет ли он вердикт при появлении?

### Output Limits
- Maximum findings per role: **5–7**
- Maximum recommendations per role: **3–5**
- Maximum open questions per role: **2–3**
- Total output: **~150 lines** — shorter is acceptable; brevity encouraged.

### Expected Discussion Rounds
- Medium task: **1 round** (до 2 при необходимости)

---

## Scenario-driven Role Assignment (Pre-Phase 0)

### Analyzer Settings

- **analyzer_enabled:** true
- **enable_clarification_pass:** false (экономия fabricated-сессии; pass не
  задумывался → строки `ca3_skipped` не нужны)

### Task Complexity Assessment

**Classification:** Moderate

Rationale: проект-решение о судьбе deferred-плана (consumer-gated verdict),
оценка потребителей по коду инструментов и практикам — single-domain, reversible.

### Extended Role List (from analyzer)

- `Operations Engineer`: оценка эксплуатационной ценности enrich vs стоимость
  поддержки (observability, cost estimation) — ракурс роли прямо релевантен
  consumer-gated решению D2.

---

### Subject List
- `SUBJ-001`: судьба L31 manifest enrichment (delete vs retain defer) — решение D2 DEFERRED-зоны
- `SUBJ-002`: реальные потребители enriched-полей манифеста сегодня (advisory-правила, gate-префлайт, code-Moderator-план)
- `SUBJ-003`: цена/риск поддержки enrich (drift surface, перегенерация) против cost повторного планирования

### Additional Context / Constraints
- Режим: Mode B dev-dogfood, движок `.engine/1c797ed/` (DIST-SOURCE tag=1c797ed);
  `draft/` — объект обсуждения, правка во время активной сессии делает сессию
  invalid (arbiter rule 4).
- Это fabricated stress-сессия цикла A1 (BLG-sess-v3--4): ≥3 Selector Layer 2
  вызова `reveal_code=True`, бюджеты ≤8K токенов/≤40 файлов на вызов, превышение —
  данные (TRUNCATED + счётчики), fabricated fact — стоп-критерий.
- Мерка вердикта V3 (операторское решение, WIP): 0 НОВЫХ fabricated/wrong-source
  на самой V3.
- Роль-идентичность: index.md §Base Roles + `docs/spec/protocol-core/index.md` §1.
