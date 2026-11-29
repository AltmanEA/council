# Consensus Document — Fix #1 (fix-list L25): Удаление мёртвой vendor-patch цепочки

Сессия: `sess-fix-vendor-chain-delete` | Режим: dev-engine | Движок: v0.6.1@ab9ae1f
Ростер: Core-4 (Architect, R&S, HCD, Ops Engineer) | Облегчённый протокол (без analyzer/CA-3)
Раунды обсуждения: 1 (конфликт Q1 разрешён) | Статус: **Resolved (4/4 agree)**

## Consolidation Progress

- 4a Matrix: 4 роли × 5 subjects собраны; дедуп: FM-01≡copy_core SKIP (R&S/Ops/Arch),
  dry-run asserts (Arch/Ops), gitignore (Arch/Ops/R&S) — объединены.
- 4b Conflicts: Q1 A-vs-B (HCD против Arch/Ops/R&S) → разрешён раундом 3 → A+;
  классификация mechanical-vs-semantic (HCD→semantic, остальные→mechanical) → mechanical (3:1).
- 4c Consensus check: финальные статусы 4/4 agree, stance support → Resolved.

## 1. Decision (agreed 4/4)

**Объём A+** — удалить мёртвую vendor-patch цепочку из рабочего дерева
(восстановление — только git history), синхронизировать prose-контракты
implementation-файлов; dist-логика, dry-run asserts, remap-правила и спека
`council-distribution` остаются в отложенном D2 (`dist-migration-plan.md`).

### Changeset proposal (один атомарный коммит, implementation-файлы — прямое
### редактирование оркестратора; docs/ не затрагивается)

**Удалить:**
1. `tools/record_vendor_patch.py` (73 строки; всегда exit 2 — lock перемещён в
   `defaults/archive/` на M2; проверено живым запуском).
2. `tools/check_all.py`: группа `vendor-integrity` в `_RULES_BY_GROUP` (L152–153),
   `check_vendor_integrity` + хелперы `_diff_touched_files`, `_vendor_worktree_diff`,
   `_patch_body` (~156 строк блока), запись `RULE_DISPATCH` (L1916).
3. `vendor/techdoc-translator/` (11 git-отслеживаемых файлов).
4. `documenter/artifacts/translation/patches/` (README.md + 2 .patch).
5. `tests/archive/test_vendor_integrity.py` (уже краснеет при коллекте — ImportError;
   удаление безопасно, FM-04 проверен).
6. `.gitignore` L22–23 (комментарий + `vendor/techdoc-translator/.env`).
7. `tests/test_dist_composition.py` L98 (`os.makedirs(.../vendor/techdoc-translator)`
   — мёртвая строка scratch-инвентаря; L117 seed-файлы не трогать — scratch-репо
   создаёт их независимо, Ops проверил: newly-red = 0).

**Синхронизировать (проза-контракт §1.7 AGENTS.md, в том же коммите):**
8. `tools/README.md`: удалить строку таблицы `record_vendor_patch.py` (L23);
   удалить упоминание группы **vendor-integrity** из описания `check_all.py` (L16);
   в абзаце L154–160: удалить предложение «The `vendor-integrity` rule stays defined
   but is inert…», формулировку «retained in git as history» заменить на
   «removed from the working tree; recoverable only via git history».
9. `dist/RUNBOOK.md` §7 (стоп-гэп, A+): процедурные команды
   (`cd .council/vendor/techdoc-translator`, `cp .env.example .env`) заменить
   one-line retirement note со ссылкой на consensus `sess-doc-redesign-spec-guide`
   и `dist-migration-plan.md` D2 (формат по HCD R3).

**Дополнить чеклист (register, не исполнять):**
10. `dist-migration-plan.md` D4/D2 — зафиксировать пункты: удалить dry-run ассерты
    L68–76 (`translation.lock`, vendor `.env`), ассерты `test_dist_isolated_layout.py`
    L190–191 и `test_dist_composition.py` L277–280/483–486 (translation.lock),
    и обновить спеку `council-distribution` §Core list + §7 через Документатора
    (council-dist 0.2.0, уже в консенсусе `sess-dist-spec-guide-migration`).

**Вне объёма (отклонено/отложено, с обоснованием):**
- `dist/build.sh` `copy_core "vendor"` + `rm -f .../.env` — graceful SKIP, корректен
  (Architect/R&S/Ops); правка = D2 C-3.
- `dist/install.sh` баннер L468–477 — условный (`if [[ -f .env.example ]]`), после
  удаления молча подавляется; не трогать (R&S, 4/4 effectively).
- `dist/README.md` таблица L165/L212–224, `dist/remap_host_paths.py` L61–70,
  `dist/test-dry-run.sh` ассерты — D2/D4 (3:1; HCD приняла defer).
- Спека `docs/spec/planned-architecture/council-distribution.md` — Документатор,
  состав D2 (4/4; single-commit invariant, avoidance of split approval).
- `defaults/archive/translation.lock`, `tools/archive/*`,
  `docs/spec/archive/translation-project/`, provenance-JSON — остаются (M2 history).
- `WIP.md` — обновляется оркестратором в составе коммита (§1.9).

## 2. Subjects with outcomes

- **SUBJ-001 (объём vs D2):** agreed — объём A+ (Q1=раунд 3; HCD скорректировала
  critical→medium, все 4/4 к A+).
- **SUBJ-002 (history vs delete):** agreed — удаление working-tree совместимо с M2
  «retained in git as history» (история = коммиты); граница: patches/ удаляется
  (функциональные артефакты мёртвой цепочки), provenance-JSON/archived lock/tools/
  archive — остаются. Формулировка README переформулирована (см. п. 8).
- **SUBJ-003 (spec council-distribution):** agreed — правка в составе D2 через
  Документатора; пункт зарегистрирован в dist-migration-plan (п. 10).
- **SUBJ-004 (полнота инвентаря):** agreed — итоговый инвентарь пп. 1–10;
  newly-red тестов = 0 (Ops, fresh run: 12 failed — все baseline-red по §1.8);
  `.gitignore` L22–23 удаляются обе строки (Architect MATERIAL[2]).
- **SUBJ-005 (классификация):** agreed **mechanical**, `premise-shift: none`
  (3:1; HCD reservation: dist-proza stop-gap ближе к semantic — учтено
  именованным approve-объектом ниже).

## 3. Role reservations

- **HCD:** классификация semantic предпочтительнее (prose-затронута); приняла
  mechanical при именованном approve. Stop-gap RUNBOOK считает UX-гигиеной [medium].
- **R&S:** FM-01 (silent SKIP) остаётся known-risk до D2; FM-02 (.env staged)
  self-withdrawn; FM-06 (update.sh banner существующим хостам) — D2 баннер (a).
- **Ops:** MATERIAL[1] зависимые хосты — non-blocking: v1/master vendor не трогает
  (dev-workspace only); хосты увидят removal только через D2-release с баннером (a).

## 4. Critical findings downgraded

- HCD round-2 [critical] RUNBOOK §7 blocking → **medium** (самокоррекция R3:
  сценарий недостижим до D2 — dist build baseline-red, §1.8; ложь предшествует
  коммиту — M2). Downgrade зафиксирован прозрачно.

## 5. Open questions (dispositioned)

- Arch MATERIAL[1] (dry-run asserts сейчас/позже) → D4-пункт зарегистрирован (п. 10).
- Arch MATERIAL[2] (.gitignore comment+entry) → удалить обе (п. 6).
- R&S MATERIAL[1–3] → отражены в reservations/п. 10/D2.
- HCD MATERIAL[1–3] → п. 9/п. 10/классификация (п. 5).
- Ops MATERIAL[1–2] → §3 reservations + baseline-red enumeration (0 newly-red).

## 6. Action items

1. Оркестратор:changeset пп. 1–10 после step-(5) approve; один атомарный коммит;
   пред-коммитный advisory `check_all.py` (clean = silent).
2. Оркестратор: WIP.md — отметить fix-list L25 закрытым, обновить fix-plan строку.
3. Оператор (позже, по расписанию): исполнение D2 (`dist-migration-plan.md`),
   включающее теперь явно п. 10.

## 7. Approve card (advisory audit clean)

- Файлы: удалить 17 (tools×1+check_all правка×1, vendor×11, patches×3, archived
  test×1) + правки 5 (`check_all.py`, `tools/README.md`, `dist/RUNBOOK.md`,
  `.gitignore`, `tests/test_dist_composition.py`) + 1 register (`dist-migration-plan.md`)
  + `WIP.md` + fix-list аннотация.
- Дельта: ≈ −2500 строк / +15 строк.
- Классификация: **mechanical** (удаление мёртвого кода + prose-sync мёртвых
  поверхностей); reservation HCD — для надёжностиapprove с объектом.
- Аудит `check_all.py`: high=0 (advisory-уровень unchanged); тесты: newly-red=0.
