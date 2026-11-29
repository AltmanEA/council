# Dist Spec+Guide Migration Plan (исполняемый)

Status: executed 2026-11-29 (single atomic commit, D1+D2+D4 + prose contracts
+ spec council-distribution 0.2.0; operator step-(5) approve; gate results in
WIP.md; deviation from checklist: docs/ru/ sanitizer RETAINED per its stated
C-3 condition (shipped seed CHANGELOGS contain concrete docs/ru/...md history
tokens → convert/don't-delete), defaults/ excluded wholesale; operator-
approved tools/check_all.py --core-root extension to docs/spec/)
Source consensus: `sessions/sess-dist-spec-guide-migration/consensus-doc.md`
(council sess-dist-spec-guide-migration, 2026-11-27; C-1…C-8 — авторитетный
текст решений, этот файл — операционная выжимка-чеклист)
Execution trigger: оператор открывает исполнение после серии тестовых
консилиумов (dogfood-окон); требует шага (5) approve в чате.

## Scope (реализация: один атомарный коммит D1+D2+D4)

Не трогает: `draft/`, `.engine/`, `docs/`, `fallback/` — пины и gate-окна не
затрагиваются. Трогает только implementation-файлы: `dist/`, `tests/`.

## Чеклист исполнения

### D1 — path remap docs/en/ → docs/spec/ (C-2)
- [ ] `dist/build.sh`: copy_core-лист (documentation-rules, documenter-service,
      protocol-core, glossary), archive guard, stub-copy/fallback ветки → `docs/spec/`
- [ ] перенос `dist/stubs/docs/en/project-concept/` → `dist/stubs/docs/spec/project-concept/`
- [ ] `dist/install.sh`: строки ~566, 590–599 (Where-is-Council, Next steps) → `docs/spec/`
- [ ] `dist/update.sh`: комментарий строки 17
- [ ] `dist/remap_host_paths.py`: prefix-правила на `docs/spec/`; убрать `translation-project`
- [ ] `dist/test-dry-run.sh`: ассерты путей → `docs/spec/`
- [ ] `tests/test_dist_composition.py`, `tests/test_dist_isolated_layout.py`:
      path-ожидания → `docs/spec/`

### D2 — translation machinery out of dist (C-3)
- [ ] `dist/build.sh`: не shipить `vendor/`, `defaults/translation.lock`;
      убрать `translation-project` из copy_core и seed-CHANGELOGS списка
      (плюс убрать `documenter-service-impl-guide` из seed-списка)
- [ ] санитайзер `has_translation:` и `docs/ru/` sanitizer — удалить после
      проверки, что shipped corpus их больше не содержит (иначе — конвертировать, не удалять)
- [ ] `dist/install.sh`: убрать EN→RU hint (~468–477) и `vendor/techdoc-translator/.env`
      из `.council/.gitignore` skeleton
- [ ] `dist/remap_host_paths.py`: FRAMEWORK_DOC_IDS → раздвоенная карта
      `{"docs/spec/": [ids], "docs/guide/": []}` (пустой guide-map сохраняется
      для будущего Option-Y opt-in) — C-1
- [ ] update.sh баннер (a): credential advisory при удалении путей под
      `.council/vendor/techdoc-translator/` (упомянуть сохранение `.env` в backup)
- [ ] update.sh баннер (b): `[action required]` при расхождении old/new
      core-manifest по `docs/en/` путям (список файлов для ручной проверки
      operator-файлов; notice, не fail-stop)

### D4 — test realignment (C-4)
- [ ] skip-guards: `tests/test_dist_composition.py` BuildHelper +
      `tests/test_dist_isolated_layout.py` BaseIsolatedLayout.setUpClass —
      `skipTest("dev workspace: no fallback/")` при отсутствии source-директориев
- [ ] репрезентативная проверка из dev: staging-tree в `$TMPDIR` (синтетические
      `fallback/`, `docs/spec/`) + build.sh + dry-run с `COUNCIL_ALLOW_DIRTY=1`
- [ ] `dist/test-dry-run.sh` новые ассерты: нет `docs/en` на хосте; нет `vendor/`
      в core-manifest; есть `.council/docs/spec/`; нет `defaults/translation.lock`
- [ ] РЕГИСТРАЦИЯ (consensus `sess-fix-vendor-chain-delete`, 2026-11-28: vendor-patch
      цепочка уже удалена из рабочего дерева): удалить устаревшие ассерты
      `dist/test-dry-run.sh` L68–69 (`defaults/translation.lock` present) и L76
      (`.env` exclusion); ассерты наличия `defaults/translation.lock` в
      `tests/test_dist_isolated_layout.py` (~L190–191) и
      `tests/test_dist_composition.py` (~L277–280, ~L483–486) + seed-строку L117;
      мёртвые `copy_core "vendor"` / `rm -f .../.env` строки в `dist/build.sh`
      (L93–99) — graceful SKIP, убрать с удалением vendor-блока
- [ ] РЕГИСТРАЦИЯ (там же): спека `docs/spec/planned-architecture/council-distribution.md`
      §Core list (L43) и §7 Translation Engine (L157–166) — обновить через
      Документатора (step-(5) approve, council-dist 0.2.0); vendor больше не shipped
- [ ] 17 tearDown ERROR в `tests/test_install_hooks.py` — known-red, вне объёма

### Проза-контракты (C-6) — в том же коммите
- [ ] `dist/RUNBOOK.md`: секция translation → spec-reference note; rollback
      абзац (backup dir + `update.sh <old.tar.gz> --force`); версия-совместимость
      (C-5); preamble — строка о смене модели и не-published RU-гайдах
- [ ] `dist/README.md`: path-таблица → `docs/spec/`
- [ ] install.sh терминальная лексика + banner `council-dist 0.2.0 (Spec+Guide model)`
- [ ] stub comment + AGENTS.md.template next-steps — указатель на
      `docs/spec/glossary`, пометка «RU guides follow post-upgrade» (C-8)

### Версия (C-5)
- [ ] первая Spec+Guide сборка — `council-dist 0.2.0` (VERSION-аргумент или
      tag при релизе); существующие 0.1.x хосты не попадают в equal-version skip

## Gate перед коммитом
- [ ] `bash dist/test-dry-run.sh` (на staging-root) зелёный
- [ ] `python3 -m unittest tests.test_dist_composition tests.test_dist_isolated_layout`
      — skip-guards срабатывают, остальные зелёные (или CI-on-master для тяжёлых)
- [ ] `python3 tools/check_all.py` — high=0 (регрессий по docs нет)
- [ ] prose-contract синхрон проверен (RUNBOOK/README против фактического поведения скриптов)

## Отложено сознательно (D3 → switch-over окно)
- Content policy shipping RU-гайдов (Option X финально vs Option Y).
- Предпосылки Option Y (обязательны, если решение сменится на Y): закрытый
  набор гайдов (все guide↔guide ссылки) или build-time санитизация ссылок;
  build-time гейт `spec_refs[].version` ≤ shipped spec version.
