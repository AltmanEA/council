# Session Task Brief — Test Suite Repair (Debt cleanup task #1)

> `MODE: dev-engine` — движок v2.0.0 (Mode A: консилиум ведётся v2-движком; `draft/` — объект обсуждения, не регламент). Ссылочная конвенция файлов движка: `documentation-rules` §7.9.

## Provenance (mandatory, copied to consensus-doc header)
- **worktree-path:** /home/pn/projects/council-dev
- **mode:** dev-engine
- **engine:** v2.0.0@0229e50
- **arbiter:** n/a (не gate-окно)
- **session:** sess-v3-debt-tests
- **ca3_skipped:** true
- **ca3_skip_reason:** operator
- **brief_version:** 1

### Session Goal

Определить **принципиальные решения по трём развилкам** ремонта тестового набора
(`WIP.md` → «Debt cleanup — post-Stage A remediation», task #1), чтобы механическая
починка 20+ пре-экзистинг фейлов pytest прошла без скрытых предпосылок. Итог —
консенсус по D-A/D-B/D-C (что чиним как infra-bug, что как production-дефект, что
легитимно остаётся behavioral-фейлом), а не сам патч.

### Subjects

- **SUBJ-001** — `tests/test_install_hooks.py`: `tearDown` вызывает `shutil.rmtree(self.tmp)`, где `self.tmp = _make_repo()` возвращает кортеж `(d, repo)`. 14 фейлов (`InstallHooks`, `HookExitCodeContract`) — единая причина: `self.tmp` должен быть строкой `d`, `.repo` — `self.tmp[1]`. Механический test-infra crash.
- **SUBJ-002** — `tests/test_collect_telemetry.py` (`InstallEnableTelemetry`, `InstallNoTelemetry`, 2 фейла): `dist/install.sh` на verify-шаге требует присутствия `.council/tools/check_all.py`, `AGENTS.md`, `.council/fallback/index.md`, `.council/docs/spec/documentation-rules/index.md`. Тестовая фикстура `_make_minimal_dist()` этих файлов не создаёт → install завершается exit 1. **Особо:** `install.sh` требует `.council/fallback/index.md`, но `fallback/` retirement состоялся при Spec+Guide-миграции (consensus `sess-doc-redesign-spec-guide`, 2026-11-27) — возможный дрейф dist-контракта относительно операционного регламента.
- **SUBJ-003** — `tests/test_link_integrity.py::TestLiveCorpus::test_full_scan_baseline_unchanged` (1 фейл): комментарий говорит «assert only the blocking count», но assert требует `high/medium == []`. Полный скан `check_all.py` на живом corpus даёт 24 medium `wal-vs-guard` (legacy-сессии до Starter Ritual guard REC-4 — тот же класс, что `WIP.md` debt task #4) + иную medium-мелочь. Тест падает не из-за link-integrity, а из-за audit-шума corpus.
- **SUBJ-004** — `tests/archive/test_check_drift*.py` (35 фейлов, collection чистая — 54 collected, `ModuleNotFoundError` нет): тесты вызывают `check_drift.py` как subprocess через `WORKTREE = dirname×2` (после relocation `tests/` 2026-11-28 даёт `tests/` вместо корня) и `TOOLS_DIR/check_drift.py` (модуль retired в `tools/archive/`), плюс fixtures-путь `tools/tests/fixtures/check_drift/phase4`. Subprocess даёт rc=2 (crash). **Природа фейла — infra vs behavioral?** Acceptance criterion WIP: «zero ModuleNotFoundError/import failures; behavioral assertions on retired logic may legitimately fail; goal is clean collection and no infra crashes».

### Развилки (фокус консилиума)

- **D-A (SUBJ-002):** чинить **тестовую фикстуру** `_make_minimal_dist()` (добавить требуемые install.sh файлы) — или это **production-дефект `install.sh`** (required-list ссылается на retired `fallback/index.md` и должен актуализирован под Spec+Guide)? Критерий выбора: что является истиной — dist-контракт install.sh или состав minimal-dist.
- **D-B (SUBJ-003):** **сузить assertion** теста до link-integrity-scoped (он в классе TestLiveCorpus про link-integrity, а не про весь audit) — или **очистить corpus** (делегировать шум в WIP task #4 wal-vs-guard exemption)? Граница: тест-страж vs noise-carrying.
- **D-C (SUBJ-004):** rc=2 от `check_drift.py` subprocess — чинить как **infra-краш** (починить WORKTREE/TOOLS_DIR/fixtures, чтобы модуль хотя бы запускался) — или оставить behavioral-фейлами retired-логики (модуль retired, API мог измениться)? Где граница «clean collection + no infra crash» из acceptance?

### Focus Areas
- Не создавать новый defect-класс «test green via vacuous assertion» (ср. BLG-sess-sel-1 registered-not-enforced): сужение D-B не должно обесценить страж.
- Не править retired-логику `check_drift.py` ради зелёных archive-тестов (Maximum simplicity; module retired ADR-014).
- `install.sh` required-list vs фактический состав dist — источник истины.
- Границы: `draft/` не правится (arbiter rule 4); `tests/`, `tools/`, `dist/` — implementation files (AGENTS.md §1.6), чинятся напрямую, не через Documentation Worker.

### Questionnaire per Role

**Architect:**
- Q1: D-A — `_make_minimal_dist()` обязан отражать реальный состав dist, или install.sh required-list — канон, а фикстура обязана его эмулировать? Что есть носитель dist-контракта?
- Q2: D-B — каков единственный канонический предмет теста `test_full_scan_baseline_unchanged` (link-integrity-страж vs весь-corpus blocking-страж)? Где carrier его интента?

**Reliability & Security Specialist:**
- Q1: D-A — если `install.sh` требует `.council/fallback/index.md` после retirement `fallback/`, это ложный gate (установка валидного dist падает) или реальная зависимость? Failure mode каждого из двух исходов D-A?
- Q2: D-B — сужение assertion: какой gaming-surface открывается (страж, который ничего не сторожит) и как его закрыть честным скоупом?

**Human-Centric Designer:**
- Q1: Что читает будущий оператор/контрибьютор из зелёного набора после каждого из вариантов D-A/D-B/D-C — не создаёт ли «зелёный CI = всё в порядке» ложного доверия?
- Q2: D-C — остаётся ли archive-набор читаемым сигналом (retired, но запускаем) или становится шумом?

**Operations Engineer (advisory):**
- Q1: Стоимость каждого исхода D-C (чинить инфраструктуру archive-тестов vs задокументировать behavioral-фейлы) относительно acceptance criteria WIP и gate-окна.
- Q2: D-B — чистка corpus (wal-vs-guard exemption, task #4) разблокирует ли тест дешевле, чем переписывание assert?
