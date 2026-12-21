# Arbiter Gate Rules

Status: active · Owner: operator, operational workspace (`council/`, branch `main`; text of rules owned by this file)
Origin: consensus `sessions/sess-branch-version-strategy/consensus-doc.md`, operator decision №3 (C, two-pin contract), 2026-11-23.
Scope: acceptance criteria for the dogfood gate (3–5 sessions after feature freeze) preceding go-live (current cycle: v5; v3/v4-cycle history — git + `council/sessions/sess-gate-arbiter-1/`, `sessions/sess-v3-gate-arbiter-g/`, `sessions/sess-v4-gate-arbiter/`). Advisory per **Instant operator approval**: the arbiter issues a verdict, the operator approves it.

**Правила арбитра gate** (полномочия — только вердикт, не правки):

1. **Состав:** арбитр — одна сессия на последнем операционном движке (для окна v5: `arbiter: v4.0.1@c65c2a11`; общий вид `arbiter: <semver>@<sha>`, разрешённое значение, без алиасов), locked Core (Architect + Reliability&Security + Human-Centric Designer), без Extended-ролей; арбитр не редактирует `draft/`.
2. **Вход:** gate-окно = 3–5 сессий после feature freeze; каждая обязана иметь `task-brief.md` + `consensus-doc.md` с **двумя пинами** в шапке (`engine: draft@<sha>`, `arbiter: <semver>@<sha>`) и канонической строкой `MODE: dev-dogfood/...`. Отсутствие артефакта или пина ⇒ сессия не засчитывается.
3. **Единый пин:** все сессии окна идут по одному и тому же `draft@<sha>`; смена sha черновика внутри окна ⇒ gate **FAIL**, окно перезапускается.
4. **Статусы сессий:** `completed` (consensus-doc + пины + MODE) — засчитывается; `aborted` (без consensus-doc) — не засчитывается, требует перезапуска; `premise-drift` — засчитывается только с операторской пометкой; `invalid` (черновик правился во время сессии от Фазы 1 до consensus-doc) — засчитывается как провал.
5. **Проход gate:** ≥3 сессии `completed` на едином пине, ноль незакрытых critical-находок ролей арбитра, черновик выполним на себе (ни одна сессия окна не сорвалась по причине противоречия в самом черновике).
6. **Провал gate:** любое нарушение заморозки, <3 completed, critical-дефект протокола, найденный арбитром. Провал ⇒ фикс отдельным approved-коммитом, заморозка заново, **новое окно** (счётчик не переносится).
7. **Формат вердикта:** в consensus-doc арбитра — секция `GATE VERDICT: PASS|FAIL` + таблица статусов сессий окна + обоснование; этот документ — основание для go-live шага switch-over. Оператор утверждает вердикт (**Мгновенное утверждение оператором**, без гейтинга).
8. **Pre-flight ссылок обязателен перед открытием gate-окна** (консенсус `sess-fix-gate-preflight-links`, BLG-sess-doc-4). Команда: `python3 tools/check_gate_preflight.py --engine-dir .engine/<pin>` ⇒ `OK` (exit 0) открывает окно; `SKIPPED | v1 exempt` (exit 0) — движок не того тира (арбитражные сессии на v1), проверяется пин-движок окна; `BROKEN`/`MISSING` (exit 1) — окно не открывается: починить ссылки в `draft/` (sibling/spec форма, `documentation-rules` §7.9), перегенерировать движок через `gen_engine.sh`, перезапустить pre-flight до `OK`. Мандат ритуальный (fallback, §1.5 AGENTS.md): кодового принуждения нет — механический counterpart реализован инструментом `tools/check_gate_preflight.py` (блокирующий, единственная точка исполнения правила); JSON-verdict принуждения отложен до боевой активации code-Moderator'а (BLG-sess-fix-6, consensus `sess-v3-win1-backlog`; reopening — вместе с боевой активацией).
9. **Процедура засчитывания окна (эталонный чеклист).** Статус `completed` присваивается по единому эталону — для каждой сессии окна: (1) `task-brief.md` присутствует; (2) `consensus-doc.md` присутствует с секцией Decision; (3) пин `engine:` разрешённый (не алиас); (4) пин `arbiter:` разрешённый (не алиас); (5) каноническая строка `MODE:`; (6) draft-guard kickoff==finish (хэш пересчитан на пине окна). Оркестратор заполняет этот список в consensus-doc (пустые чекбоксы из шаблона), арбитр сверяет построчно; расхождение ⇒ эскалация, не молчаливый зачёт. Статус, присвоенный оркестратором, — проект решения; окончательный verdict за арбитром (правило 7). Мера F-1, consensus `sess-v3-wing3-frictionlog` §Реестр, подтверждена gate-сессией `sess-v3-gate-arbiter-g` (2026-12-11).

## Precedents

Кейс-лоу арбитра (источник истины для применения правил к установленным фактам; не
подменяет текст правил). Арбитр применяет прецедент только при полном совпадении фактов;
будущие окна заново проверяют факты — механический вызов прецедента без проверки
всех precondition-условий ниже запрещён.

### ADJUDICATION-1 — missing canonical MODE *form* = remediable formatting

*Записан:* consensus `sessions/sess-gate-arbiter-1/consensus-doc.md` §Adjudications
(GATE VERDICT: PASS, operator-approved 2026-11-29). *Кодифицирован:* control session
`sess-switch-over-control` (switch-over step 7.4), operator-approved 2026-11-29.

Каноническая формулировка (verbatim, не перефразировать):

> *missing canonical MODE **form**, with both pins present and consistent, a semantic
> mode-declaration present, and root cause traced to a known engine-skeleton defect ⇒
> remediable formatting, session countable.*

**Preconditions (все обязательны, MUST — проверяются conjunctively, частичное
удовлетворение не даёт исключения):**

1. Каноническая строка `MODE:` отсутствует или имеет неканоническую **форму** (например
   строчная `mode:` без значения-префикса), но при этом:
2. пин `engine:` **присутствует** и содержит разрешённое значение (не алиас);
3. пин `arbiter:` **присутствует** и содержит разрешённое значение (не алиас);
4. пины **согласованы** между собой и с фактическим движком окна (pin chain проверяем);
5. **семантическое** объявление режима/вида сессии присутствует (назначение сессии
   недвусмысленно из артефактов);
6. причина коренится в **документированном** дефекте toolchain (skeleton-дефект движка),
   доказанном артефактом: diff/ссылка на дефектный исходник (например, отсутствие
   copyable MODE/pin snippet в consolidation skeleton) — не голословное утверждение арбитра.

**Scope Boundary:** отклонения вне условий 1–6 остаются non-countable по правилу 2 в
редактированной силе (санкция «Отсутствие артефакта или пина ⇒ сессия не засчитывается»).

**Контрастное предупреждение:** Exception: form-gap only. Wholly absent mode declaration,
absent/mismatched pins, or absent artifacts ⇒ non-countable per rule 2 as written.

*Характер прецедента:* retrospective application, prospective availability — решение
валидирует прошлое окно (facts), текст правила информирует будущие решения (case-law),
но не является binding authority для существенно иных контекстов.
