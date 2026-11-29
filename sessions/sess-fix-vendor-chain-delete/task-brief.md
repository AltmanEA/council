# Session Task Brief — Fix #1 (fix-list L25): Удаление мёртвой vendor-patch цепочки

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **pin:** n/a (fix-design council, not a gate window)
- **arbiter:** n/a (fix-design council, not a gate window)
- **backlog_id:** n/a (fix-list item, run 1 SUBJ-002; not a BLG entry)

## Session Goal
Закрыть находку `dogfood-findings-fix-list.md` L25: цепочка vendor-patch
описана как рабочая, фактически мертва (`record_vendor_patch.py` всегда exit 2;
`check_vendor_integrity()` молча «чисто» — хуже громкого падения). Решение
оператора уже принято в confluence-сессии `sess-doc-documenter-consistency-v2`
(Q2=A, action A-1, P0, ×6 ролей сошлись): **УДАЛИТЬ всю цепочку** — инструмент,
запись в RULE_DISPATCH, `vendor/techdoc-translator/`, каталог патчей;
со-удалить упоминание в docstring `check_all.py`. Восстановление — только через
git history.

Консилиум НЕ пересматривает решение об удалении (оно операторское, 2026-11-27).
Консилиум разрешает ТРИ неоднозначности объёма (см. Focus Areas) и утверждает
итоговый changeset. Результат — changeset proposal; лендинг через операторское
step-(5) approve, один атомарный коммит (implementation-файлы — прямое
редактирование оркестратором; docs/ — только через Документатора).

## Background (verified at HEAD, 2026-11-28)
- **Смерть цепочки подтверждена:** `defaults/translation.lock` перемещён в
  `defaults/archive/` миграцией Spec+Guide (consensus `sess-doc-redesign-spec-guide`,
  M2). `record_vendor_patch.py` читает `defaults/translation.lock` → отсутствует →
  всегда exit 2 (проверено живым запуском). `check_vendor_integrity()` не находит
  lock → `return findings` (пусто) — тихое «чисто».
- **Инвентарь live-следов (verified grep/чтение):**
  - `tools/record_vendor_patch.py` (73 строки) — удалить;
  - `tools/check_all.py`: группа `vendor-integrity` в `_RULES_BY_GROUP`
    (L152–153), функция `check_vendor_integrity` + хелперы `_diff_touched_files`,
    `_vendor_worktree_diff`, `_patch_body` (~L1291–1444), запись RULE_DISPATCH
    (L1916) — удалить; (в module docstring живого упоминания vendor не найдено —
    «со-удалить упоминание» из fix-list относится к README-строке правила);
  - `tools/README.md`: строка таблицы `record_vendor_patch.py` (L23), описание
    группы **vendor-integrity** в строке `check_all.py` (L16), абзац L154–160
    («retained in git as history… The vendor-integrity rule stays defined but
    is inert…») — синхронизировать (prose-контракт §1.7 AGENTS.md);
  - `vendor/techdoc-translator/` — 11 git-отслеживаемых файлов (+ `.env` в
    .gitignore L22–23) — удалить;
  - `documenter/artifacts/translation/patches/` (README.md +
    glossary-list-parser.patch + translate-sh-deviation.patch) — удалить каталог;
  - `tests/archive/test_vendor_integrity.py` — уже краснеет при коллекте
    (ImportError: check_all); `tests/test_dist_composition.py` L98
    (`os.makedirs(.../vendor/techdoc-translator)`) — убрать строку;
  - `.gitignore` L22–23 (vendor/techdoc-translator/.env) — вывод.
- **НЕ в минимальном объёме (history, «not authority»):**
  `defaults/archive/translation.lock`, `tools/archive/*` (check_drift,
  translation_status, sync_translator), `docs/spec/archive/translation-project/`,
  `documenter/artifacts/translation/*.json` (provenance-артефакты,
  «observational history» по tools/README и M2-решению).
- **Ambiguity 1 — dist-цепочка.** `dist/build.sh` shipит `copy_core "vendor"` +
  `defaults/translation.lock` (L93–112); `dist/install.sh` — EN→RU hint
  (L441, L468–477); `dist/remap_host_paths.py` L61–70 — vendor-правила;
  `dist/README.md` (6 мест), `dist/RUNBOOK.md` (§7), `dist/test-dry-run.sh`
  (L68–76 ассерты). ПЕРЕКРЫВАЕТСЯ с утверждённым операторским планом
  `dist-migration-plan.md` D2 «translation machinery out of dist» (consensus
  `sess-dist-spec-guide-migration`, council-dist 0.2.0), исполнение **отложено
  оператором до конца test councils**. dist уже structurally broken в dev
  workspace (baseline 5 red tests, отсутствие fallback/ по §1.8).
  Вопрос: вынести vendor-часть dist сейчас или оставить D2?
- **Ambiguity 2 — история vs удаление.** M2-решение и tools/README L154
  фиксируют vendor-копию «retained in git as history». Фикс-лист и решение
  Q2=A предписывают удаление каталога (восстановление через git history).
  Требуется явное разрешение кажущегося противоречия (git history переживает
  удаление файла; «retained in git» = коммиты, не working tree?) и граница
  каталога патчей vs соседних provenance-JSON.
- **Ambiguity 3 — spec `council-distribution`.** `docs/spec/planned-architecture/council-distribution.md`
  §Core list (L43) и §7 Translation Engine (L157–166) описывают shipping vendor
  как часть core. После удаления каталога spec врёт; но spec — `docs/` (зона
  Документатора, step-(5)), и его обновление (council-dist 0.2.0) уже входит в
  утверждённый D2-план. Вопрос: правка spec сейчас (через Документатора) или в
  составе D2?

## Focus Areas
- [ ] Q1 (dist): объём A — минимальный (только live-инвентарь выше, dist ждёт
      D2) vs объём B — сейчас вынести vendor-часть dist (build.sh, install.sh
      hint, remap-правила, README/RUNBOOK/dry-run ассерты), не трогая остальное
      D2 (docs/en remap и пр.). Критерии: целостность онбординг-поверхности,
      риск конфликта с отложенным D2, never-gating, volume.
- [ ] Q2 (history): подтверждение, что удаление `vendor/techdoc-translator/` и
      каталога патчей совместимо с M2 «retained in git as history»; граница
      «удаляется / остаётся» (проvenance-JSON, archived lock/tools/spec —
      остаются?); синхронизация формулировки tools/README L154–160.
- [ ] Q3 (spec): правка `council-distribution` §Core/§7 сейчас vs в составе D2;
      если сейчас — через Документатора, version bump по classify_bump.
- [ ] Вердикт по классификации: mechanical vs semantic для коммита (проза
      README/spec), формат approve-фразы.
- [ ] Проверка полноты: grep-инвентарь live-ссылок после proposal-объёма;
      отсутствие красных тестов после удаления (кроме baseline-red dist).

## Constraints
- Решение об удалении цепочки не пересматривается (оператор, Q2=A, 2026-11-27).
- `draft/`, `.engine/`, `fallback/` — не трогать (режим dev-engine, §1.8).
- v1 (`../council/`) не трогать; `premise-shift:` оценить (ожидается none —
  vendor-цепочка не операционный регламент).
- `docs/`, манифест, CHANGELOGS — только через Документатора после approve (§2).
- Never-gating: check_all остаётся advisory; удаления группы не создают gating.

## Output Structure
См. `.engine/ab9ae1f/index.md` §Output Structure (Summary Position / Key
Findings [severity] / Recommendations / Open Questions (MATERIAL[n]) /
Stance / Status / Escalation Reason).

## Subject List
- SUBJ-001: объём удаления vs dist-D2 (Q1)
- SUBJ-002: история vs working-tree удаление; граница каталога (Q2)
- SUBJ-003: spec council-distribution — сейчас vs D2 (Q3)
- SUBJ-004: prose-контракт синхронизация tools/README и полнота инвентаря
- SUBJ-005: классификация changeset (mechanical/semantic), premise-shift
