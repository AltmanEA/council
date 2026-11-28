# Consensus Document

> **purpose:** исправление находки #2 fix-плана серии догфуд (BLG-sess-doc-6,
> critical, оператор APPROVE в run 3): класс тихих сбоев маршрутизации не
> отслеживается. Детектор verify-and-signal в check_all.py (advisory, never-gating).

## Provenance
- **worktree-path:** `/home/pn/projects/council-dev`
- **mode:** dev-engine
- **engine:** v0.6.1@ab9ae1f (`.engine/ab9ae1f`)
- **session_id:** sess-fix-silent-routing
- **backlog_id:** BLG-sess-doc-6
- **brief_version:** 2 (CA-3: 5 ответов, 0 dismissed; все A)
- analyzer: принят (extended 0; ростер Core-4); раунды обсуждения: 1

## Decision
Новая advisory-проверка «запись манифеста ↔ источник»: при прогоне
`check_all.py` для каждой записи на-дисковом манифеста резолвится `path`
(нет файла → **ghost-path** finding), исходник парсится `docmeta.parse_header`
(ошибка → finding, не крах) и сравниваются поля `version`, `status`, `title`
(с fallback H1, как в gen_manifest), `abstraction`; `type` НЕ сравнивается
(деривирован из дерева). Ничего не хранится, схема манифеста НЕ меняется
(Q2=A; DEFER F3/BLG-sess-doc-8 не затронут). Потолок severity — **medium**
(никогда high: block-mode-хук блокирует по grep `severity=high`, high нарушил
бы Q3=A never-gating). Имя правила и ряд деталей — ниже; операторские
решения OQ-1…OQ-3 вынесены на approve.

## Rationale
- Root cause (run 3, F1, APPROVE): агент, следующий записи манифеста, не узнаёт
  о расхождении записи с фронтоматтером/файлом источника; `gen_manifest --check`
  ловит только drift генерации; ghost cross-links — BLG-sess-doc-4.
- Reconstructивный on-the-fly механизм (4/4): `_load_manifest_entries()` →
  per-entry `docmeta.parse_header` → diff; переиспользование, ~50 мс на 37 доках,
  детерминированно. Хеш в записи отвергнут (sole-writer, куриная яйцевидность).
- Medium ceiling (4/4 после проверки Arch/R&S/Ops хука): high = гейтинг при
  поднятом block-mode.flag = нарушение never-gating. Отличие от generation
  drift (high, весь манифест): отдельная запись — medium.
- Residual риски приняты (R&S, реестр): TOCTOU, непрогон check_all агентом,
  in-session кэш — следствия never-gating + commit-audit-as-error-control;
  гейтинг невозможен без нарушения принципа оператора.
- Selector spec не правится (4/4): claim sha256 = file-level auditability,
  иной концепт; per-entry storage там не заявлен (текстово проверено).
- Forward-port: v1 содержит check_all.py/gen_manifest.py (Ops, ls-tree);
  Q5=A согласован — premise-shift: none (прецедент fix #1).

## Subjects with Outcomes
| Subject | Status | Notes |
|---------|--------|-------|
| SUBJ-001 граница класса | Agreed | triangle: generation drift / source-drift / ghost-links(BLG-4); ghost-path в объёме (Q1=A); поля: version/status/title/abstraction; type исключён (4/4) |
| SUBJ-002 механизм | Agreed | on-the-fly reconstructивный; без схемы/хранилища; DEFER F3 intact |
| SUBJ-003 форма сигнала | Conditionally agreed | medium ceiling 4/4; **OQ-1**: version drift medium (R&S/Ops) vs low (Arch/HCD); **OQ-2**: имя/размещение — 3:1 `manifest-source-drift` vs `source-drift`-подгруппа (Arch) |
| SUBJ-004 синхронизация | Conditionally agreed | составлен список; **OQ-3**: SKILL.md naming (HCD+R&S «да», Arch «нет», Ops воздержался) |
| SUBJ-005 forward-port | Agreed | premise-shift: none |

## Open Questions (к оператору, на approve)
- **OQ-1** severity version-drift: **medium** (якорь свежести —Recommended) / low.
- **OQ-2** имя: **`manifest-source-drift`** как отдельная группа (3:1 —Recommended)
  / `source-drift` под-механизм группы `manifest-parity`.
- **OQ-3** SKILL.md: вписать имя правила в compliance-checklist (HCD/R&S:
  непонятый сигнал = функционально тихий — **Recommended**) / не трогать.

## Changeset (после approve; один атомарный коммит, AGENTS.md §2)
| Слой | Файл | Δ |
|---|---|---|
| implementation (напрямую) | tools/check_all.py — функция-проверка + регистрация + docstring/EPILOG | ~+120 |
| implementation | tests/test_check_all_manifest_source_drift.py — 6 фикстур (drift/negative/ghost/reverse/parse-error/isolated --rule) | ~+180 |
| prose-contract | tools/README.md — правило в rule coverage | ~+3 |
| spec (через Документатора) | docs/spec/documentation-rules §2.2 — одно предложение; 0.10.0→0.10.1 + changelog | ~+1 |

Шаблон finding (aggregated на запись):
`rule=manifest-source-drift severity=<low|medium> file=<src-path>` +
`<id>: version: manifest=X vs source=Y … → regenerate manifest
(tools/gen_manifest.py --write)`.

## Rollout
Live-корпус сегодня: ожидаемо НОЛЬ новых находков (манифест регенерируется
после правок); exit-коды не меняются; блок-режим не затрагивается.

## Reservations
- R&S: concern-класс остаётся закрытым только при прогоне check_all
  (непрогон = принятый остаточный риск).
- Arch: держит имя `source-drift` внутри manifest-parity (записано в OQ-2).
- HCD: без SKILL.md-нейминга сигнал рискует быть неверно истолкован (OQ-3).
