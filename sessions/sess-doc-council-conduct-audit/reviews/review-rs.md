# Reliability & Security Specialist Review

## Summary Position
Аудит выявляет 6 находок (2 medium, 3 low, 1 informational): кумулятивный риск от ветвления путей и жёстких ограничений в fallback-инструментах не приводит к критическим векторам отказа, поскольку режим dogfood и collection-only блокируют эксплуатацию; дефекты относятся преимущественно к категории residue-spec drift без влияния на поведение инструментов.

## Key Findings

- [severity medium] **Путь `../docs/protocol-core/index.md` из всех файлов engine (`index.md`, строки 20/306/316/335/341) нерезолвится после Spec+Guide миграции**: ссылка ведёт к `docs/protocol-core/`, но фактический путь — `docs/spec/protocol-core/`. Из шести упоминаний `../docs/protocol-core/index.md` ни один не указывает путь к существующему файлу. В режиме fallback оператор читает эти ссылки вручную, что создаёт иллюзию связности (SUBJ-001). Это расхождение не меняет поведение парсеров или инструментов, однако оно нарушает контракты ссылок внутри документации, которые должны быть проверяемы автоматически.

- [severity medium] **Вектор инъекции через stdin Koda профиля (`koda-execution-mode.md`, строка 67–75)**: полная задача передаётся по stdin под процесс `koda` без санитизации. Если бриф (или ответ CA-3 оператора, строка 146–148) содержит данные, интерпретируемые как системные флаги koda (--append-system-prompt, --allowed-tools, --output-format), возможен injection prompt-a роли через префикс stdin. `--max-turns 2` ограничивает ущерб одной ротацией LLM, но это DoS-подобный сценарий: злая роль может спровоцировать бесконечное расходование токенов через рекурсивный retry loop (retry budget ≤3, каждый ~12K токенов, при параллельных 4 ролях → ~360K токенов за раунд, строки 215–219).

- [severity medium] **Криптографическое несоответствие hash-лейбла в Phase 5 Promotion Gate**: `koda-execution-mode.md` (строка 231) использует хеш `` hash: sha256:<64hex> `` в backticked provenance run, в то время как `service-contract` §Common Conventions определяет формат `sha256:<64 lowercase hex>` (без пробела между двоеточием и значением). В fallback mode этот хеш хранится в plain-text без верификации, что означает отсутствие integrity-guarantee для project-wide Action Items. Расхождение форматов меняет способ парсинга при будущем переходе на code Moderator (SUBJ-007).

- [severity low] **Жёсткое ограничение «exactly three roles» в consolidation prompt (`session-consolidation-prompt.md`, строка 13)**, конфликтующее с Core+Extended моделью ролей протокола. Конфликт уже признан оператором (CA-3 Q1 = C, оставить на рассмотрение совета). Сам по себе дефект не влияет на поведение — это текстовое описание, а не код, но он задаёт неверную expectation для orchestration layer при ручном применении. Дополнительное уточнение: `session-task-brief-template.md` (строка 13) также фиксирует «three subagents».

- [severity low] **Отсутствие crash-resume защиты для Consolidation Prompt**: `session-consolidation-prompt.md` (Step 4, строки 69–136) описывает генерацию Consensus Document как single-shot process без checkpoint'а. При сбоя orchestrator'a между началом Step 4 и завершением — весь результат теряется, и session возвращается к фазовому boundary (Phase 3). Поскольку Phase 3 требует повторного запуска всех ролей (LLM non-determinism), это создаёт окно потенциального инкрементального изменения контекста (SUBJ-006).

- [severity low] **Противоречие artifact naming между `koda-execution-mode.md` и `fallback/index.md` (engine index.md, строка 326)**: `koda-execution-mode.md` (строки 107–109) использует slug `ReliabilitySecurity` для R&S роли, тогда как `session-consolidation-prompt.md` (строка 13) и `session-task-brief-template.md` (строка 39) ожидают полное имя `Reliability & Security Specialist`. В fallback mode этот разрыв приводит к несовпадению между именами ролей в консолидации и именами slug файлов `review-*.md` (SUBJ-006).

- [severity informational] **Неполнота exclusion list workspace convention**: `index.md` строка 326 перечисляет retained файлы сессии (`task-brief.md`, `review-<role>.md`, `consensus-doc.md`, `dedup-candidates.md`, `discussion-round-N.md`), но не включает `prompts/` директорию и `raw-*.json`/`runs.log` из Koda профиля. Fallback sessions в opencode mode создают другой набор файлов, чем koda mode — inconsistency между профилями (SUBJ-008).

## Recommendations

1. Исправить все `../docs/protocol-core/index.md` на `../docs/spec/protocol-core/index.md` в `.engine/draft-rehearsal-1/index.md` (5 вхождений), чтобы cross-refs резолвились относительно location файла engine.
2. Добавить sanitisation wrapper для stdin данных перед подачей в `koda -p` — экранировать любые строки вида `--<key> <value>`, начинающиеся с дефиса, которые могут быть интерпретированы как флаги CLI.
3. Синхронизировать format hash между `koda-execution-mode.md` и `service-contract`: использовать единый шаблон `hash:` (без пробела между двоеточием и значением), согласовав с `service-contract` §Common Conventions.
4. Убрать «exactly three roles» из `session-consolidation-prompt.md` (строка 13) и заменить на dynamic role count pattern, совместимый с Extended tier.
5. Документировать crash-resume checkpoint для Phase 4/5 transition (post-processing of reviews into Consensus Document) в engine index.md или вынести в отдельный section.

## Open Questions

- [MATERIAL] Каков scope resolver'а для `../docs/` путей — должен ли engine использовать абсолютные пути к docs/spec/ (например `/home/pn/projects/council-dev/docs/spec/...`) вместо относительных, чтобы избежать зависимости от позиции запуска скрипта?
- [MATERIAL] Есть ли у Koda-профиля механизм детекции и эскейпинга stdin payload перед передачей в процесс `koda`, или это решается только на уровне промпта? Без этого injection vector остаётся открытым даже в collection mode.
- Не влияет ли отсутствие явного hash integrity check для Consensus Document в fallback mode (поскольку нет SessionManifest) на способность auditor'a верифицировать post-hoc, что документ не был изменён после consensus lock?

## Round 1 Responses

### Кросс-рефы (SUBJ-001) — Architect / DocGov / TA / HCD
Все четыре ревью подтверждают мою позицию: перелом путей `../docs/…` после Spec+Guide миграции — реальная проблема, но severity различается. Архитектор классифицировал часть ссылок как critical потому, что автоматические инструменты упадут; я сохраняю medium, потому что в dogfood/fallback режиме оператор читает вслепую и обнаруживает облом вручную — это иллюзия связности, но не failure-mode. DocGov и TA corroborate: template author нашёл 4 обломанных ссылки в task-brief-template, docgov нашёл version-statement rot как вторичный symptom того же root cause. **Reaffirmed** — medium stands. Однако архитектурный comment полезен: если когда-либо будет построен парсер cross-referencing для автоматического gate-проверки, current state становится blocking. Рекомендация #5 архитектора (pre-flight validation step в dogfood gate) принимается как полезное дополнение к моей рекомендации #1.

### Стандарты hash (SUBJ-007/SUBJ-003) — CCA
CCA classifies мой hash-crypto-mismatch finding как low advisory restatement (переclassification after Q2=B conformance strictness). Соглашаюсь: в fallback mode hash хранится в plain-text без проверки, и никакой tool не парсит его напрямую. Разница лишь в наличии пробела `sha256:<>` vs `sha256:<>` — cosmetic, не behavioral. **Adjusted: medium → low**. Тем не менее, когда Moderator станет available, formatter expectations будут enforced, и residual spec-drift materializes как defect при migration. Рекомендация #3 остаётся — синхронизация до перехода на structured moderation.

### CA-3 Artifact Naming (SUBJ-004) — CCA
CCA подняла SUBJ-004 до critical behavioral defect, утверждая schema mismatch между `ca3-clarify.jsonl` и `ca-run.jsonl`. Мой original finding focused на hash-формате внутри Koda profile, а не на artifact naming. Перечитав service-contract: CCA правильно замечает, что engine пишет trace-records с `sequence_id` в `ca-run.jsonl`, тогда как protocol-core ожидает структуру `timestamp, agent, input_hash, output_hash, decision, operator_overridden`. Однако согласно Q2=B (materiality gate), defect существует only когда it changes behavior/parsing. В fallback mode JSONL файлы читаются человеком (не автоматическим парсером), поэтому structural mismatch имеет limited operational impact. **Reaffirmed medium** (отличается от оригинального RS finding, который был о hash-формате; здесь я отвечаю на overlap с CCA'S critical). CCA's own reclassification of pre_phase_0 as advisory confirms Q2=B applies analogously: tooling doesn't parse internal structure of these artifacts in fallback.

### Crash-Resume (SUBJ-006) — HCD
HCD corroborates наш общий concerns о cognitive-overload и single-shot failure modes, но видит её с human-factors перспективы. Моя RS находка: при падении orchestrator'а в middle Step 4 консенсус теряется, Phase 3 перезапускается non-deterministically, creating window context-drift. HCD подтверждает: operator already overloaded by N×6 matrix normalization + dedup + consensus-pattern-matching в single operation — добавление error-recovery logic compounding problem. **Reaffirmed**, severity остаётся low because recovery is possible via full re-run, but the cost is proportional to the number of roles × token budget per round.

### Stdin Injection (unique RS finding) — No contradictions
Ни одна другая роль не обнаружила vector инъекции через stdin Koda профиля. Это специфически RS-находка: stdin pipeline unsanitized, `--max-turns 2` ограничивает blast radius, но retry loop potential unbounded в theory. В dogfood mode с trusted participants attack surface minimal; однако для future production deployment (when external roles participate) sanitization required. **Reaffirmed** medium. Добавлю в open questions: нужно ли добавить explicit escape directive в koda-execution-mode.md для operators.

### Role Naming Mismatch (SUBJ-006) — Low, reaffirmed
Architecture / HCD / CCA / TA все упоминают "exactly three roles" issue independently — **cross-role consensus** подтверждает materiality. My severity stays low (textual drift, no parsing effect) because Koda profile override instruction (line 160–165) provides implicit resolution, но only if user reads both files. Recommendation #4 stands.

### Workspace Exclusion (SUBJ-008) — Informational, reaffirmed
DocGov found version-statement rot (high severity) under SUBJ-008 umbrella; I found incomplete exclusion list (informational). These are distinct facets of same subject. Neither conflicts with RS position. **No change.**

### Итог Round 1
Найдены разногласия по severity только в одном случае: hash-crypto mismatch понижен с medium до low по Q2=B rationale (CCA confirmed). Остальные позиции reaffirmed. Cross-role agreement на "three roles" issue strengthens case for recommendation #4. Unique RS stdin-injection finding has zero counterclaims — threat model accepted by peers.

## Status
agree
