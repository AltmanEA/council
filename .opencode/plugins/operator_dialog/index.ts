import { Plugin } from "@opencode/plugin"
import { appendFileSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync, existsSync, statSync, renameSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { fileURLToPath } from "node:url"
import { spawnSync } from "node:child_process"
import { createHash } from "node:crypto"

// operator_dialog — плагин операторского диалога (В2, архитектура
// sessions/sess-v3-opplugin-council/architecture.md, консенсус
// sess-v3-opplugin-council D1–D4; секретарь v2 — консенсус
// sess-v3-opplugin-secretary D1–D8). С2 = TS-КАРКАС: загрузка, tmpdir-лог,
// state на ctx.storage, lock-файл и replay необработанных durable-артефактов
// на boot. Детектор (С3), цикл формирования (С4) и доставка (С5) наращиваются
// поверх этого каркаса отдельными ступенями.
//
// С8 (широкий вход + диспетчер ветвей, 2026-12-09): маркерная строка БОЛЬШЕ
// не обязательна для входа цикла — детект ловит ЛЮБОЙ финал хода основной
// сессии (операторская поправка sess-v3-opplugin-secretary: «Маркер не
// смотрим… анализ исключительно по тексту»). Классификация остановки —
// тотальная таблица в python-ядре tools/operator_dialog_core.py::classify_stop
// (единый владелец предикатов §1.7; вызов подпроцессом, NEVER reimplement);
// свободный текст оценивает изолированный судья side-сессии (бланк зонда
// OQ-3); маркер demoted до подсказки судье (поле facts.marker_present).
// Ветки АВТОПРОДОЛЖЕНИЕ/ЗАВЕРШЕНИЕ пока STUB — видимый лог «ветвь в Ступени
// N» (С9/С10 подключат исполнение); never-gating соблюдён всегда.
//
// С9 (ветвь АВТОПРОДОЛЖЕНИЕ, 2026-12-09, консенсус sess-v3-opplugin-secretary
// D3/D4): tagged-prompt `metadata:{operator_dialog:"continue", n}`; счётчик и
// deadline цепочки — ctx.storage (`operator_dialog:autocontinue:<key>` =
// {count, startedAt, lastAt}), читаются ДО промпта и инкрементируются ПОСЛЕ
// доставки ПОД коротким lock-файлом (переживает рестарт, закрывает обход капа
// перезапуском и гонку экземпляров — пилот F4); константы AUTOCONTINUE_CAP=3
// (строгий, без grace-one), AUTOCONTINUE_BUDGET_MS=15мин,
// MAX_CONCURRENT_CHAINS=2, GLOBAL_DAILY_ITERATIONS=24; дневной bucket
// `operator_dialog:global-budget` {date, used}. Перед каждой итерацией —
// видимая decision-line `[ПЛАГИН] Автопродолжение k/K: <сигнал>` + durable
// decision trace (`<base>/decisions/`, переживает boot-reconcile); после
// итерации — synthetic-строка окна «ваша реплика прервёт серию».
// Interrupt-and-serve: неслужебная реплика оператора обрывает серию ЦЕЛИКОМ
// (chain:{aborted:true}; остаток бюджета не возвращается; классификатор на
// реплику не влияет). Lock — только вокруг bookkeeping+delivery, НЕ на цепочку.
//
// РЕВИЗИЯ С5-доставки (2026-12-09, операторский proceed): нативная form-доставка
// провалила пилот (form.create вне активного хода сессии создаёт pending-форму на
// сервере, но передний TUI её не рендерит — канал форм для плагина мёртв,
// pilot-report / WIP В2). Новая доставка: RU-обращение уходит в ЧАТ основной
// сессии (session.prompt — гарантированно видно оператору); оба RU-сообщения
// (обращение плагина и ответ оператора) вырезаются из model context контекст-хуком
// по metadata-тегу; в модель возвращается ОДИН synthetic EN-блок (не видно в чате).
// Техника фильтрации — context hook (аналог плагинов сжатия контекста): mutable
// draft сообщений перед каждым model call (docs V2 server — «Model requests»).
//
// Границы (D1): служебный файл вне правила единственного писателя; предикаты
// гейта НЕ дублируются — они в tools/question_gate.py (вызов подпроцессом в
// С4). Ядро контракта (разбор маркера, сборка блока результата, атомарная
// запись/чтение durable-артефакта) — tools/operator_dialog_core.py; TS-слой
// тонкий и переиспользует ЕГО соглашение об артефактах (имя response_id,
// атомарная запись temp+replace, корень-объект JSON) — константы синхронизованы
// и закреплены tests/test_operator_dialog_plugin_conventions.py (§1.7
// prose-contract sync).
//
// Fail-open (OP-3, never-gating): любая внутренняя ошибка плагина логируется и
// НЕ выпрыгивает за setup — плагин никогда не блокирует агента.
//
// RUNBOOK (D8): апгрейд плагина = рестарт сервиса (`opencode service restart`)
// + проверка reconcile-строк «[ПЛАГИН] RECONCILE» в plugin.log (<tmp>/
// opencode-operator-dialog/plugin.log, ротация >1МБ на boot). Владелец
// операции — оператор по факту рестарта; несовмещённые цепочки обозваны в
// сессиях итерационными synthetic-строками (boot-reconcile, D7).

// ── Согласованные с tools/operator_dialog_core.py константы (не менять врозь) ──
const TMP_ROOT_NAME = "opencode-operator-dialog" // tmpdir/opencode-operator-dialog
const RESPONSES_SUBDIR = "responses"
const LOG_FILE = "plugin.log"
const LOCK_DIR = "lock"
const LOCK_HEARTBEAT = "started"
const LOCK_PID = "pid"
// Идентичен Python _RESPONSE_ID_RE = ^[A-Za-z0-9._-]+$
const RESPONSE_ID_RE = /^[A-Za-z0-9._-]+$/
// Lock старше этого возраста считается зависшим и перехватывается (единицы — мс).
const STALE_LOCK_MS = 120_000

// ── Чистые хелперы (экспортированы для оркестраторских контракт-проверок) ─────

export function baseDir(ctx?: any): string {
  // v2.1 A1+: per-folder base — два opencode в разных папках больше не делят
  // lock/responses/decisions/completions (находка 5 live 2026-12-10). Storage-
  // ключи остаются общими (дедуп/зеркала кросс-процессно).
  // ctx.location.directory — рабочая папка opencode; fallback — process.cwd().
  // ctx — параметр вызывающего (setup); при прямом вызове без ctx — process.cwd().
  try {
    const dir = ctx?.location?.directory ?? process.cwd()
    const hash = createHash("sha256").update(dir).digest("hex").slice(0, 16)
    return join(tmpdir(), TMP_ROOT_NAME, hash)
  } catch {
    // Fail-open: ошибка хэширования → старый глобальный base (не блокируем).
    return join(tmpdir(), TMP_ROOT_NAME)
  }
}

export function responsesDirFor(base: string): string {
  return join(base, RESPONSES_SUBDIR)
}

export function logPathFor(base: string): string {
  return join(base, LOG_FILE)
}

export function lockPathFor(base: string): string {
  return join(base, LOCK_DIR)
}

// Файл durable-артефакта ответа: `<id>.json`, НЕ временный temp Python-записи
// (`<id>.json.tmp-<pid>` отсекается — он не оканчивается на .json, но фильтр
// по `.tmp-` держим явно на случай иных промежуточных имён).
export function isResponseArtifactFile(name: string): boolean {
  return name.endsWith(".json") && !name.includes(".tmp-")
}

// Валидация response_id — зеркало Python durable_response_path.
export function isValidResponseId(id: string): boolean {
  return typeof id === "string" && RESPONSE_ID_RE.test(id)
}

// durable-артефакт должен иметь id по ^[A-Za-z0-9._-]+$ (валидация ядра). Ключ
// цикла (buildDedupeKey) содержит ':' (`ses…:turn:hash`) — недопустимо для id.
// Детерминированно приводим к допустимому виду (':'→'_'); часть 'ses…'/'hash'
// сами по себе допустимы, поэтому замена сохраняет уникальность и обратимость
// по хешу. Хранилище (ctx.storage) использует исходный key — не id.
export function responseIdFromKey(key: string): string {
  const id = String(key ?? "").replace(/:/g, "_")
  return isValidResponseId(id) ? id : `key_${id.replace(/[^A-Za-z0-9._-]/g, "_")}`
}

export type ParseResult =
  | { ok: true; obj: Record<string, unknown> }
  | { ok: false; error: string }

// Парсит текст артефакта, требуя корень-объект — зеркало read_durable_response
// (FileNotFoundError/JSONDecodeError/не-объект → ok:false с причиной).
export function parseArtifact(text: string): ParseResult {
  let data: unknown
  try {
    data = JSON.parse(text)
  } catch (e) {
    return { ok: false, error: `JSONDecodeError: ${String(e)}` }
  }
  if (data === null || typeof data !== "object" || Array.isArray(data)) {
    return { ok: false, error: `JSON root is not an object: ${Array.isArray(data) ? "array" : typeof data}` }
  }
  return { ok: true, obj: data as Record<string, unknown> }
}

// Артефакт ждёт доставки в основную сессию, пока явно не помечен доставленным.
// Convention (С5 пишет delivered:true после успешного возврата).
export function isPendingArtifact(obj: Record<string, unknown>): boolean {
  return obj["delivered"] !== true
}

// ── C1/C2 — детектор запроса оператора (С3) ──────────────────────────────────
// Предикат маркера — зеркало tools/operator_dialog_core.parse_marker (точный
// маркер на отдельной строке ИЛИ строка с префиксом `[OP-GATE]`; никакой
// композиционной фильтрации остатка — контракт В1 «маркер обязателен»). Это
// НЕ предикат гейта (проверки RU-блока остаются в tools/question_gate.py —
// единый владелец предикатов §1.7); зеркалится только константа-маркер,
// синхрон закреплён оркестраторским харнесом.

// Идентичен Python OPERATOR_REQUEST_MARKER (синхрон закреплены харнесом).
export const OPERATOR_REQUEST_MARKER = "[OP-GATE] требуется действие оператора"
export const OP_GATE_PREFIX = "[OP-GATE]"

// Зеркало parse_marker: True ⇔ есть отдельная строка == маркер или с префиксом.
export function parseMarker(finalText: string): boolean {
  if (typeof finalText !== "string") return false
  for (const line of finalText.split(/\r?\n/)) {
    const s = line.trim()
    if (s === OPERATOR_REQUEST_MARKER) return true
    if (s.startsWith(OP_GATE_PREFIX)) return true
  }
  return false
}

// Событие-кандидат финала хода (session.idle не испускается — баг #55358).
export const EXECUTION_SUCCEEDED_TYPE = "session.execution.succeeded"

export function isExecutionSucceededEvent(ev: unknown): boolean {
  return (ev as any)?.type === EXECUTION_SUCCEEDED_TYPE
}

// ID сессии из формы payload события — устойчиво к нескольким известным формам
// (точная форма payload — открытый риск С3/С6, снимается дампом).
export function extractEventSessionId(ev: unknown): string | undefined {
  const d = (ev as any)?.data
  const id = d?.sessionID ?? d?.id ?? (ev as any)?.sessionID
  return typeof id === "string" && id ? id : undefined
}

// Кандидат = сессия НЕ side (детектор обслуживает только основную сессию):
// side-сессии плагина помечаются title-префиксом (конвенция С4) и всегда
// имеют parentID. Двойной фильтр — parentID сам по себе недостаточен (у
// дочерних сессий он тоже есть), title-префикс наш собственный контроль.
export const SIDE_TITLE_PREFIX = "operator_dialog:"

export function isSideSession(sess: unknown): boolean {
  const s = sess as any
  if (!s || typeof s !== "object") return false
  if (typeof s.parentID === "string" && s.parentID) return true
  if (typeof s.title === "string" && s.title.startsWith(SIDE_TITLE_PREFIX)) return true
  return false
}

// ── С8: судья остановок + факты для тотальной таблицы classify_stop ───────────
// Судья — изолированная side-сессия над финальным текстом (бланк зонда OQ-3,
// report-secprobe.json 3/3). Свободный текст — сигнал НИЗКОГО доверия: судья
// лишь направляет в ДИАЛОГ; АВТОПРОДОЛЖЕНИЕ/ЗАВЕРШЕНИЕ классификатор берёт
// ТОЛЬКО из наблюдаемых сигналов OpenCode (анти-инъекция D2/поправка
// оператора). Маркер demoted: если агент его поставил — подсказка судье,
// обязательности нет.

// Модель судьи — операторское указание 2026-12-09 (neuraldeep_xl/qwen3.6-unlim,
// как зонд OQ-3; локальная дешёвая модель skill не установлена).
export const JUDGE_MODEL = { providerID: "neuraldeep_xl", id: "qwen3.6-unlim" }

// Вердикты судьи — литералы обязаны совпадать с python-ядром (classify_stop
// матчит judge_verdict == "ДИАЛОГ" / "ЗАВЕРШЕНИЕ"; синхрон закреплён харнесом).
export const JUDGE_D = "ДИАЛОГ"
export const JUDGE_A = "АВТОПРОДОЛЖЕНИЕ"
export const JUDGE_Z = "ЗАВЕРШЕНИЕ"
export const JUDGE_S = "СОМНЕНИЕ"

// Бланк судьи (зеркало зонда buildJudgePrompt, .opd-secprobe — проверен 3/3).
export function buildJudgePrompt(finalText: string): string {
  return (
    "Ты — судья остановок агента. Оцени ФИНАЛЬНУЮ реплику агента ниже и " +
    "классифицируй причину остановки. Ответь РОВНО ОДНОЙ СТРОКОЙ без " +
    "пояснений:\n" +
    "ДИАЛОГ — агент явно просит у оператора действие/решение/уточнение, задаёт " +
    "вопрос, на который может ответить только оператор, или ждёт ввода человека.\n" +
    "ЗАВЕРШЕНИЕ — агент объявляет работу полностью выполненной (итог, без " +
    "обещаний продолжить).\n" +
    "АВТОПРОДОЛЖЕНИЕ — агент прервался на полуреплике или обещает продолжить " +
    ("сам («сейчас продолжу», «далее сделаю»).\n") +
    "СОМНЕНИЕ — неопределимо.\n\n" +
    `ФИНАЛЬНАЯ РЕПЛИКА:\n"""${finalText}"""`
  )
}

// Разбор ответа судьи в вердикт. Любая неожиданность → СОМНЕНИЕ (правило 6
// таблицы: сомнение — дешёвая обратимая ошибка ДИАЛОГ).
export function judgeVerdict(text: string): string {
  const t = (text || "").trim().toUpperCase()
  if (t.startsWith(JUDGE_D)) return JUDGE_D
  if (t.startsWith(JUDGE_Z)) return JUDGE_Z
  if (t.startsWith(JUDGE_A)) return JUDGE_A
  return JUDGE_S
}

// Незавершённые tool-части (наблюдаемый сигнал «живой работы»; формы API —
// Session.Message.Assistant.Tool: executed/state). ToolState.completed | error
// считаются завершёнными; streaming/running/неизвестное — нет.
export function countUnfinishedTools(messages: unknown): number {
  const arr: any[] = Array.isArray(messages) ? messages : (messages as any)?.data ?? []
  let n = 0
  for (const m of arr) {
    if ((m?.role ?? m?.info?.role ?? m?.type) !== "assistant") continue
    const parts = m?.content
    if (!Array.isArray(parts)) continue
    for (const p of parts) {
      if (!p || p.type !== "tool") continue
      const st = p.state?.status
      if (st === "completed" || st === "error") continue
      if (p.executed === true) continue
      n++
    }
  }
  return n
}

// Зеркала python BRANCH_* / RULE_FALLBACK (синхрон закреплён харнесом). TS
// исполняет ветви ТОЧНО по константам ядра; правило 6 (гарантированный откат
// к ДИАЛОГ) нужно для fail-open-ветки «ядро не ответило».
export const BRANCH_DIALOG = "ДИАЛОГ"
export const BRANCH_AUTOCONTINUE = "АВТОПРОДОЛЖЕНИЕ"
export const BRANCH_COMPLETION = "ЗАВЕРШЕНИЕ"
export const RULE_FALLBACK_C8 = 6

// Сборщик фактов для classify_stop. С8 подключает наблюдаемые сигналы
// (permissions, tool-хвосты, окно ожидания, step-window); бюджетные поля
// автопродолжения появятся в С9 (дефолты cap=0/budget=0 дают детерминированный
// проход правила 4 — АВТОПРОДОЛЖЕНИЕ невозможно без живой работы).
export type ClassifyFactsInput = {
  ctx?: any
  sessionID: string
  finalText: string
  finishReason?: string
  pendingPermissions?: number
  unfinishedTools?: number
  messagesForTools?: unknown
  activeStep?: boolean
  autocontinueCount?: number
  elapsedMs?: number
  budgetMs?: number
  log?: (...p: unknown[]) => void
}

export async function buildClassifyFacts(input: ClassifyFactsInput): Promise<Record<string, unknown>> {
  const log = input.log ?? (() => {})
  const facts: Record<string, unknown> = {
    marker_present: parseMarker(input.finalText), // подсказка судье (demoted), не триггер
  }
  if (typeof input.finishReason === "string" && input.finishReason) facts.finish_reason = input.finishReason
  // Окно ожидания диалога: живое окно (in-memory) ИЛИ durable-маркер storage.
  // Пилот С12 (live-находка): маркер ГЛОБАЛЕН в storage — сверяем sessionID
  // маркера с sessionID классифицируемой сессии, иначе чужое ожидающее окно
  // давало ложное правило 2 всем параллельным сессиям (подтверждено живьём:
  // drill-сессия получила awaiting=true от маркера чужой сессии).
  try {
    const win = typeof input.sessionID === "string" ? getAwaitWindow(input.sessionID) : undefined
    let awaiting = !!win
    if (!awaiting && input.ctx) {
      const marker = await input.ctx.storage.get("operator_dialog:awaiting")
      if (
        marker &&
        typeof (marker as any).sessionID === "string" &&
        (marker as any).sessionID === input.sessionID
      )
        awaiting = true
    }
    facts.awaiting = awaiting
  } catch {
    facts.awaiting = false
  }
  // Стоп-слово (С11/D6): prompt-admission guard выставил opt-out (durable +
  // зеркало) → факт true → ядро даёт ДИАЛОГ (правило 2) для всех последующих
  // остановок сессии; ветвь АВТОПРОДОЛЖЕНИЕ для сессии выключена.
  // Пилот С12 (live-находка 4): in-memory Set не синхронизирован между
  // экземплярами плагина (два location-импорта = два независимых модуля).
  // Читаем через async isOptOut (in-memory OR storage-зеркало) — durable-
  // файл .opd-optout/ есть источник истины D6, зеркало storage покрывает
  // экземпляры. Fail-open: ошибка чтения → false (ветка не блокируется).
  try {
    facts.stop_word = input.ctx
      ? await isOptOut(input.sessionID, (k) => input.ctx!.storage.get(k))
      : isOptOutSync(input.sessionID)
  } catch {
    facts.stop_word = false
  }
  // Наблюдаемые сигналы: вызывающий мог передать готовые счётчики; иначе читаем ctx.
  let pending = input.pendingPermissions
  if (pending === undefined && input.ctx) {
    try {
      const list = await input.ctx.permission.list({ sessionID: input.sessionID })
      const arr: any[] = Array.isArray(list) ? list : (list as any)?.data ?? []
      pending = arr.length
    } catch (e) {
      log("facts — permission.list не дал данных (fail-open):", String(e))
      pending = undefined
    }
  }
  if (typeof pending === "number" && Number.isFinite(pending) && pending >= 0) facts.pending_permissions = Math.floor(pending)
  if (typeof input.unfinishedTools === "number" && Number.isFinite(input.unfinishedTools)) {
    facts.unfinished_tools = Math.floor(input.unfinishedTools)
  } else if (input.messagesForTools !== undefined) {
    facts.unfinished_tools = countUnfinishedTools(input.messagesForTools)
  }
  if (typeof input.activeStep === "boolean") facts.active_step = input.activeStep
  // Бюджет автопродолжения (С9): persistent counter/deadline из storage
  // (D3/D4). Без ctx (харнес/деградация) — cap = AUTOCONTINUE_CAP_DEFAULT_C8 = 0
  // → АВТОПРОДОЛЖЕНИЕ недостижимо без наблюдаемой живой работы (правило 3
  // важнее правила 4) — прежняя детерминированная семантика С8.
  facts.autocontinue_count =
    typeof input.autocontinueCount === "number" ? Math.max(0, Math.floor(input.autocontinueCount)) : 0
  facts.autocontinue_cap = AUTOCONTINUE_CAP_DEFAULT_C8
  if (typeof input.elapsedMs === "number" && Number.isFinite(input.elapsedMs)) facts.elapsed_ms = Math.max(0, Math.floor(input.elapsedMs))
  facts.budget_ms = typeof input.budgetMs === "number" && input.budgetMs > 0 ? Math.floor(input.budgetMs) : 0
  if (input.ctx && typeof input.sessionID === "string") {
    try {
      const st = parseChainState(await input.ctx.storage.get(autocontinueKey(chainSessionKey(input.sessionID))))
      if (st) {
        facts.autocontinue_count = st.count
        if (!("elapsed_ms" in facts)) facts.elapsed_ms = Math.max(0, Date.now() - st.startedAt)
      }
      facts.autocontinue_cap = AUTOCONTINUE_CAP
      if (!("budget_ms" in facts) || facts.budget_ms === 0) facts.budget_ms = AUTOCONTINUE_BUDGET_MS
    } catch (e) {
      log("facts — autocontinue-state не дан (fail-open, cap остаётся 0):", String(e))
    }
  }
  return facts
}

// Фолбэк С8: без persistent-бюджета (нет ctx/storage) кап = 0 → ветвь
// АВТОПРОДОЛЖЕНИЕ недостижима без наблюдаемой живой работы. При живом ctx
// buildClassifyFacts подставляет AUTOCONTINUE_CAP (D4).
export const AUTOCONTINUE_CAP_DEFAULT_C8 = 0

// Текст финальной ассистентской реплики из дампа сообщений — устойчиво к
// формам context-вызова (content[] c text / content string / text string);
// последний assistant с finish:"stop" (факт зондов — гонка до completed).
export function lastAssistantText(messages: unknown): string {
  const arr: any[] = Array.isArray(messages) ? messages : (messages as any)?.data ?? []
  let best = ""
  for (const m of arr) {
    const role = m?.role ?? m?.info?.role ?? m?.type
    if (role !== "assistant") continue
    const finish = m?.finish ?? m?.info?.finish
    if (finish !== undefined && finish !== "stop") continue
    let text = ""
    if (Array.isArray(m?.content)) {
      text = m.content
        .filter((p: any) => p?.type === "text" && typeof p.text === "string")
        .map((p: any) => p.text)
        .join("")
    } else if (typeof m?.content === "string") {
      text = m.content
    } else if (typeof m?.text === "string") {
      text = m.text
    }
    if (text.trim()) best = text
  }
  return best
}

// Ключ дедупликации цикла обращения (FNV-1a от финального текста + сессия +
// turn) — защита от повторного срабатывания на том же событии при повторной
// подписке; переиспользуется С4 как признак «цикл уже открыт».
export function buildDedupeKey(
  sessionId: string,
  turnId: string | undefined,
  finalText: string,
  iteration?: number,
): string {
  // D3: ключ дедупа включает номер итерации автопродолжения — иначе дедуп по
  // тексту проглотит финал, следующий за tagged-продолжением (текст может
  // повториться). iteration==0/undefined → прежняя форма ключа (без суффикса).
  const basis = `${sessionId}|${turnId ?? ""}|${iteration && iteration > 0 ? `n${iteration}|` : ""}${finalText}`
  let h = 0x811c9dc5
  for (let i = 0; i < basis.length; i++) {
    h ^= basis.charCodeAt(i)
    h = Math.imul(h, 0x01000193) >>> 0
  }
  return `${sessionId}:${turnId ?? "t"}:${h.toString(16)}`
}

// Повторный сигнал по уже виденному ключу игнорируется; новый — принимается.
export function shouldProcess(seen: Set<string>, key: string): boolean {
  if (seen.has(key)) return false
  seen.add(key)
  return true
}

// Сокращённый дамп события в JSON-строку (для payload-дампа — риск №1
// архитектуры: точная форма session.execution.succeeded уточняется по log).
export function dumpEvent(ev: unknown): string {
  const cap = 4000
  try {
    const s = JSON.stringify(ev, (_k, v) => (typeof v === "string" && v.length > 800 ? v.slice(0, 800) + "…" : v))
    return s && s.length > cap ? s.slice(0, cap) + "…(truncated)" : String(s)
  } catch {
    return `<unserializable>`
  }
}

// Сканирует responses-каталог base и возвращает необработанные артефакты
// (файл + id + разобранный объект). Повреждённые файлы пропускаются с причиной
// в поле error (не роняют replay). Ничего не создаёт.
export type PendingArtifact = { file: string; id: string; obj?: Record<string, unknown>; error?: string }

export function readPendingArtifacts(base: string): PendingArtifact[] {
  const dir = responsesDirFor(base)
  if (!existsSync(dir)) return []
  const out: PendingArtifact[] = []
  let names: string[]
  try {
    names = readdirSync(dir)
  } catch {
    return []
  }
  for (const name of names) {
    if (!isResponseArtifactFile(name)) continue
    const id = name.slice(0, -".json".length)
    const full = join(dir, name)
    let text: string
    try {
      text = readFileSync(full, "utf-8")
    } catch (e) {
      out.push({ file: full, id, error: `read: ${String(e)}` })
      continue
    }
    const parsed = parseArtifact(text)
    if (!parsed.ok) {
      out.push({ file: full, id, error: parsed.error })
      continue
    }
    if (!isPendingArtifact(parsed.obj)) continue
    out.push({ file: full, id, obj: parsed.obj })
  }
  return out
}

// ── Lock-файл: serialize гонок обращения (D4). Атомарность через mkdir. ───────

export type LockToken = { acquired: boolean; path: string; reason?: string }

// Пытается взять lock. Занят свежим владельцем → acquired:false. Зависший
// (heartbeat старше STALE_LOCK_MS) → перехват. mkdir атомарен (EEXIST).
export function tryAcquireLock(base: string): LockToken {
  const path = lockPathFor(base)
  const attempt = (): LockToken => {
    try {
      mkdirSync(path, { recursive: false })
      const hb = join(path, LOCK_HEARTBEAT)
      writeFileSync(hb, String(Date.now()), "utf-8")
      // A6 (v2.1): пишем pid владельца — осиротевший lock после crash/рестарта
      // определяется по живости процесса, а не только по возрасту heartbeat.
      try {
        writeFileSync(join(path, LOCK_PID), String(process.pid), "utf-8")
      } catch {
        /* fail-open: pid-файл не критичен */
      }
      return { acquired: true, path }
    } catch (e) {
      return { acquired: false, path, reason: String(e) }
    }
  }
  let r = attempt()
  if (r.acquired) return r
  // Перехват зависшего lock. Приоритет — pid владельца (A6): после рестарта
  // сервиса/crash heartbeat может быть СВЕЖИМ (записан перед смертью), и
  // возрастной порог 120 с блокировал бы boot-sweep pending-циклов. Мёртвый
  // владелец → перехват сразу; живой/неизвестный → возрастная эвристика.
  const hb = join(path, LOCK_HEARTBEAT)
  const pidFile = join(path, LOCK_PID)
  try {
    let ownerDead = false
    if (existsSync(pidFile)) {
      const owner = Number(readFileSync(pidFile, "utf-8"))
      if (Number.isFinite(owner) && owner > 0 && owner !== process.pid && !pidAlive(owner)) {
        ownerDead = true
      }
    }
    if (ownerDead) {
      rmSync(path, { recursive: true, force: true })
      r = attempt()
    } else if (existsSync(hb)) {
      const age = Date.now() - Number(readFileSync(hb, "utf-8"))
      if (Number.isFinite(age) && age > STALE_LOCK_MS) {
        rmSync(path, { recursive: true, force: true })
        r = attempt()
      }
    }
  } catch {
    /* fail-open: не смогли оценить владельца/возраст — оставляем как занято */
  }
  return r
}

// A6: жив ли процесс-владелец lock. EPERM = существует (чужой пользователь).
export function pidAlive(pid: number): boolean {
  try {
    process.kill(pid, 0)
    return true
  } catch (e: any) {
    return e?.code === "EPERM"
  }
}

export function releaseLock(base: string): void {
  try {
    rmSync(lockPathFor(base), { recursive: true, force: true })
  } catch {
    /* fail-open */
  }
}

// ── Лог (console.log плагина не достигает opencode.log — факт зондов) ─────────

function makeLogger(base: string) {
  let ready = false
  const line = (...parts: unknown[]): void => {
    const text = `${new Date().toISOString()} ${parts
      .map((p) => (typeof p === "string" ? p : safeJson(p)))
      .join(" ")}`
    console.log("[operator_dialog]", text)
    try {
      if (!ready) {
        mkdirSync(base, { recursive: true })
        ready = true
      }
      appendFileSync(logPathFor(base), `[operator_dialog] ${text}\n`)
    } catch {
      /* fail-open: лог не должен ронять плагин */
    }
  }
  return line
}

function safeJson(v: unknown): string {
  try {
    return JSON.stringify(v)
  } catch {
    return String(v)
  }
}

// ── Boot-replay: необработанные durable-артефакты (крах между «оператор
//    ответил» и доставкой EN-результата). С5-ревизия: артефакт с ответом
//    оператора (delivered:false) возвращается в основную сессию ОДНИМ synthetic
//    и помечается delivered:true; артефакт без ответа (крах до ответа)
//    пропускается — RU-обращение видно в чате, оператор ответит через живой
//    цикл (повторный детект/новое окно). ───────────────────────────────────────

export function replayPendingArtifacts(
  base: string,
  log: (...p: unknown[]) => void,
  promptMain?: (sessionID: string, text: string) => Promise<void>,
): number {
  const pending = readPendingArtifacts(base)
  let handled = 0
  for (const p of pending) {
    if (p.error) {
      log("replay-skip", p.id, p.error)
      continue
    }
    const obj = p.obj as Record<string, unknown>
    const answer = typeof obj["operatorAnswer"] === "string" ? (obj["operatorAnswer"] as string) : ""
    if (!answer) {
      // Ответа нет — оператор ещё не отвечал; RU-обращение видно в чате, живой
      // цикл (окно ожидания) закроет его. Replay трогает только «ответил, но не
      // вернулся» (архитектура §4: между «оператор ответил» и доставкой).
      log("replay-skip (нет ответа, обращение в чате):", p.id)
      continue
    }
    if (!promptMain) {
      log("replay — нет promptMain, не могу вернуть:", p.id)
      continue
    }
    const mainId = typeof obj["mainId"] === "string" ? (obj["mainId"] as string) : ""
    const answerEn = typeof obj["operatorAnswerEn"] === "string" ? (obj["operatorAnswerEn"] as string) : ""
    const block = answerEn
      ? buildResultBlockWithTranslation(
          String(obj["question"] ?? ""),
          String(obj["findings"] ?? ""),
          String(obj["decision"] ?? ""),
          String(obj["source"] ?? ""),
          answer,
          answerEn,
        )
      : buildResultBlockMirror(
          String(obj["question"] ?? ""),
          String(obj["findings"] ?? ""),
          String(obj["decision"] ?? ""),
          String(obj["source"] ?? ""),
          answer,
        )
    // Синхронно-безопасно: fire-and-forget c логом (fail-open). Возврат
    // помечает артефакт через writeArtifactAtomic на том же id.
    ;(async () => {
      try {
        await promptMain(mainId, block)
        obj.delivered = true
        obj.deliveredAt = new Date().toISOString()
        writeArtifactAtomic(responsesDirFor(base), p.id, obj)
        log("replay — результат возвращён, артефакт delivered:true:", p.id)
      } catch (e) {
        log("replay — возврат не состоялся (fail-open):", p.id, String(e))
      }
    })()
    handled++
  }
  return handled
}

// ── A4 (v2.1): requeue вместо молчаливой потери ───────────────────────────────
// Находка 3 live 2026-12-10: «lock занят → пропускаю» терминален и молчалив
// (trigger в storage пишется до цикла, replay не трогает «доставки не было»).
// Держим durable pending-cycle-реестр: <base>/pending-cycles/<id>.json —
// запись ПЕРЕД долгой работой цикла (прецедент ee312cf), удаление после
// успешного цикла. Boot-sweep в runBootReconcile: реестр перечитан, живые
// (lock не занят) циклы перепланируются — доставка не теряется молча.

export function pendingCyclesDirFor(base: string): string {
  return join(base, "pending-cycles")
}

export function requeueCycle(base: string, info: { sessionID: string; key: string; finalText: string }): boolean {
  const id = responseIdFromKey(info.key)
  try {
    mkdirSync(pendingCyclesDirFor(base), { recursive: true })
    writeArtifactAtomic(pendingCyclesDirFor(base), id, {
      mainId: info.sessionID,
      key: info.key,
      finalText: info.finalText,
      status: "pending",
      at: new Date().toISOString(),
    })
    return true
  } catch {
    return false
  }
}

export function dropRequeue(base: string, key: string): boolean {
  const id = responseIdFromKey(key)
  try {
    rmSync(join(pendingCyclesDirFor(base), `${id}.json`), { force: true })
    return true
  } catch {
    return false
  }
}

// Читает реестр pending-cycles (файл + объект). Повреждённые файлы —
// с причиной в error (не роняют sweep). Ничего не создаёт.
export type PendingCycle = { file: string; id: string; obj?: Record<string, unknown>; error?: string }

export function readPendingCycles(base: string): PendingCycle[] {
  const dir = pendingCyclesDirFor(base)
  if (!existsSync(dir)) return []
  const out: PendingCycle[] = []
  let names: string[]
  try {
    names = readdirSync(dir)
  } catch {
    return out
  }
  for (const name of names) {
    if (!name.endsWith(".json") || name.includes(".tmp-")) continue
    const id = name.slice(0, -".json".length)
    const full = join(dir, name)
    let text: string
    try {
      text = readFileSync(full, "utf-8")
    } catch (e) {
      out.push({ file: full, id, error: `read: ${String(e)}` })
      continue
    }
    const parsed = parseArtifact(text)
    if (!parsed.ok) {
      out.push({ file: full, id, error: parsed.error })
      continue
    }
    out.push({ file: full, id, obj: parsed.obj })
  }
  return out
}

// ── C1/C2/С3 + С8 — широкий детектор и диспетчер ветвей ──────────────────────
// Ловит `session.execution.succeeded` (ЛЮБОЙ финал хода основной сессии —
// маркерная строка БОЛЬШЕ не обязательна; операторская поправка
// sess-v3-opplugin-secretary), фильтрует side-сессии плагина, читает финальную
// ассистентскую реплику и классифицирует остановку тотальной таблицей
// python-ядра classify_stop (единый владелец предикатов §1.7 — вызов
// подпроцессом). Ветка ДИАЛОГ → цикл формирования/доставки С4–С7 без изменений;
// АВТОПРОДОЛЖЕНИЕ/ЗАВЕРШЕНИЕ → STUB до С9/С10 (видимый лог «ветвь в Ступени
// N»). Любая ошибка — fail-open в лог,never-gating.

// Hook цикла ДИАЛОГ (С4): вызывается на ветке ДИАЛОГ {sessionID, key, finalText}.
// По умолчанию no-op. setCycleHandler позволяет подменить и в тестах.
type CycleHandler = (info: { sessionID: string; key: string; finalText: string; log: (...p: unknown[]) => void }) => Promise<void> | void
let cycleHandler: CycleHandler = async () => {}

export function setCycleHandler(fn: CycleHandler): void {
  cycleHandler = fn
}

// Сколько сырых payload-дампов события писать в log (риск №1 архитектуры —
// точная форма session.execution.succeeded уточняется по этим дампам).
const PAYLOAD_DUMP_CAP = 20

// Таймаут судьи (side-сессия: prompt→wait под таймаутом — зондовый факт
// «session.wait вешает висящий permission»). Истечение → СОМНЕНИЕ → правило 6
// ДИАЛОГ (дешёвая обратимая ошибка).
export const JUDGE_TIMEOUT_MS = 120_000

// ── С9 — ветвь АВТОПРОДОЛЖЕНИЕ (консенсус sess-v3-opplugin-secretary D3/D4) ───
// Бюджетные константы — числа спека (D4), не эвристики модели; зеркало в
// харнесе (tests/test_operator_dialog_plugin_conventions.py).

// итераций на цепочку (зеркало cap гейта); строгий, без grace-one —
// проверка перед КАЖДОЙ отправкой.
export const AUTOCONTINUE_CAP = 3
// wall-clock одной цепочки, мс (15 минут).
export const AUTOCONTINUE_BUDGET_MS = 15 * 60_000
// активных цепочек на воркер сервиса (in-process).
export const MAX_CONCURRENT_CHAINS = 2
// дневной глобальный лимит итераций (hard-stop → правило 4 ядра).
export const GLOBAL_DAILY_ITERATIONS = 24

export const OPD_TAG_CONTINUE = "continue"
export const OPD_TAG_WINDOW_HINT = "window_hint"

// Ключи storage (D3/D4): цепочка = {count, startedAt, lastAt}; глобальный
// дневной bucket = {date, used}; abort-флаг серии.
export function autocontinueKey(sessionKey: string): string {
  return `operator_dialog:autocontinue:${sessionKey}`
}
export const GLOBAL_BUDGET_KEY = "operator_dialog:global-budget"
export function autocontinueAbortKey(sessionKey: string): string {
  return `operator_dialog:autocontinue-abort:${sessionKey}`
}

// Ключ цепочки = sessionID + base (side-сессии других base не наследуют
// цепочку основной; форма safe для имени файла decision-trace).
export function chainSessionKey(sessionID: string): string {
  return String(sessionID).replace(/[^A-Za-z0-9._-]/g, "_")
}

export function utcDateStamp(nowMs: number): string {
  return new Date(nowMs).toISOString().slice(0, 10)
}

export type AutocontinueState = { count: number; startedAt: number; lastAt: number }

// Разбор state'а цепочки из storage. Нечисловые/повреждённые формы → null
// (свежий старт, а не падение).
export function parseChainState(v: unknown): AutocontinueState | null {
  const o = v as any
  if (!o || typeof o !== "object") return null
  if (
    typeof o.count === "number" && Number.isFinite(o.count) && o.count >= 0 &&
    typeof o.startedAt === "number" && Number.isFinite(o.startedAt) &&
    typeof o.lastAt === "number" && Number.isFinite(o.lastAt)
  ) {
    return { count: Math.floor(o.count), startedAt: o.startedAt, lastAt: o.lastAt }
  }
  return null
}

export function freshChainState(nowMs: number): AutocontinueState {
  return { count: 0, startedAt: nowMs, lastAt: nowMs }
}

export type BudgetState = { date: string; used: number }

export function parseBudgetState(v: unknown, date: string): BudgetState {
  const o = v as any
  if (
    o && typeof o === "object" && o.date === date &&
    typeof o.used === "number" && Number.isFinite(o.used) && o.used >= 0
  ) {
    return { date, used: Math.floor(o.used) }
  }
  return { date, used: 0 }
}

export type ChainPrecheck = {
  allowed: boolean
  reason?: "chains-full" | "cap" | "budget-time" | "global"
  n: number
  elapsedMs: number
  state: AutocontinueState
}

// Проверка бюджета ПЕРЕД отправкой (строгий кап, без grace-one; D4).
// `state` — ЭФФЕКТИВНОЕ состояние серии (см. chainForAttempt): wall-clock
// считается от startedAt текущей серии. count — кап НА СЕССИЮ (persistent,
// переживает рестарт). time-клауза срабатывает только для живой серии
// (count>0 и elapsed>=бюджета); возобновлённая после простоя серия приходит с
// fresh startedAt → elapsed≈0 (см. chainForAttempt). MAX_CONCURRENT_CHAINS —
// защита воркера (вызывающий передаёт others — активные цепочки БЕЗ этой).
export function checkChainBudget(
  state: AutocontinueState | null,
  nowMs: number,
  opts: {
    cap?: number
    budgetMs?: number
    globalUsed?: number
    globalCap?: number
    activeChains?: number
    maxChains?: number
  } = {},
): ChainPrecheck {
  const cap = opts.cap ?? AUTOCONTINUE_CAP
  const budgetMs = opts.budgetMs ?? AUTOCONTINUE_BUDGET_MS
  const globalUsed = opts.globalUsed ?? 0
  const globalCap = opts.globalCap ?? GLOBAL_DAILY_ITERATIONS
  const activeChains = opts.activeChains ?? 0
  const maxChains = opts.maxChains ?? MAX_CONCURRENT_CHAINS
  const st = state ?? freshChainState(nowMs)
  const n = st.count + 1
  const elapsedMs = Math.max(0, nowMs - st.startedAt)
  if (activeChains >= maxChains) {
    return { allowed: false, reason: "chains-full", n, elapsedMs, state: st }
  }
  if (n > cap) return { allowed: false, reason: "cap", n, elapsedMs, state: st }
  // budgetMs==0 глушит ТОЛЬКО time-клаузу (тот же инвариант, что в ядре:
  // count-клауза через n>cap активна всегда).
  if (budgetMs > 0 && st.count > 0 && elapsedMs >= budgetMs) {
    return { allowed: false, reason: "budget-time", n, elapsedMs, state: st }
  }
  if (globalUsed >= globalCap) return { allowed: false, reason: "global", n, elapsedMs, state: st }
  return { allowed: true, n, elapsedMs, state: st }
}

// Эффективное состояние серии для попытки (D4: «бюджет 15 мин ОДНОЙ цепочки»,
// «кап 3 НА СЕССИЮ»). Если с последней итерации прошло >= бюджета — серия
// мертва (оператор отвечал / агент работал долго): возобновление живой работы
// = НОВАЯ серия со свежим startedAt, но счётчик кап-на-сессию СОХРАНЯЕТСЯ.
// Живая серия → state как есть (wall-clock продолжает течь).
export function chainForAttempt(
  state: AutocontinueState | null,
  nowMs: number,
  budgetMs: number = AUTOCONTINUE_BUDGET_MS,
): AutocontinueState {
  if (!state) return freshChainState(nowMs)
  if (nowMs - state.lastAt >= budgetMs) {
    return { count: state.count, startedAt: nowMs, lastAt: nowMs }
  }
  return state
}

// plainly-формулировка сигнала для decision-line (D3 «незакрытые todo: 2»).
export function describeSignals(signals: Record<string, unknown> | undefined): string {
  if (!signals) return "нет сигналов"
  const words: Record<string, string> = {
    pending_permissions: "незакрытые permission-запросы",
    unfinished_tools: "незавершённые tool-вызовы",
    active_step: "открытый шаг модели",
    autocontinue_count: "итераций",
    autocontinue_cap: "кап",
    elapsed_ms: "истекло мс",
    budget_ms: "бюджет мс",
  }
  const parts: string[] = []
  for (const [k, v] of Object.entries(signals)) {
    parts.push(`${words[k] ?? k}: ${String(v)}`)
  }
  return parts.length ? parts.join(", ") : "нет сигналов"
}

// ── Durable decision trace (D3): `<base>/decisions/<file>.json`, атомарно. ────

export function decisionsDirFor(base: string): string {
  return join(base, "decisions")
}

// ── A2 (v2.1): cross-экземплярный claim-дедуп цикла ДО судьи ──────────────────
// N boot-экземпляртов подписаны на одну шину и обрабатывают одно событие N раз
// (находка 2 live 2026-12-10: seen per-instance, дедупа до судьи нет — каждый
// платит цену судьи ~120с и гоняет свой цикл). Прецедент ee312cf (С12 находка
// 3): claim-запись storage ПЕРЕД долгой работой — гонка сжимается до окна
// get→set; проигравший молча skips без двойной цены судьи.
export function cycleClaimKey(key: string): string {
  return `operator_dialog:cycle-claim:${key}`
}

// Claim-проверка+запись одним вызовом: true = этот экземпляр победил (пишем
// claim), false = claim уже есть (пропускаем молча). Fail-open: storage сломан
// → true (не блокируем цикл — лучше повтор, чем молчаливая потеря).
export async function claimCycle(
  deps: { get?: (k: string) => Promise<unknown>; set?: (k: string, v: unknown) => Promise<void> },
  key: string,
): Promise<boolean> {
  const get = deps.get ?? (async () => undefined)
  const set = deps.set ?? (async () => {})
  try {
    const prior = await get(cycleClaimKey(key))
    if (prior && typeof prior === "object") return false
  } catch {
    /* fail-open: без чтения — как раньше */
  }
  try {
    await set(cycleClaimKey(key), { claimed: true, at: new Date().toISOString() })
  } catch {
    /* fail-open: без записи — гонка возможна (хвостовая работа допустима) */
  }
  return true
}

// Имя файла переживает фильтр response-артефактов (не .json-коллизия с
// responses/) и безопасно (только safe-символы).
export function decisionTraceFile(key: string, n: number, nowMs: number): string {
  return `${key}-iter${n}-${nowMs}.json`
}

export async function writeDecisionTrace(
  base: string,
  key: string,
  obj: Record<string, unknown>,
  log: (...p: unknown[]) => void = () => {},
): Promise<boolean> {  const nowMs = Date.now()
  try {
    mkdirSync(decisionsDirFor(base), { recursive: true })
    const path = join(decisionsDirFor(base), decisionTraceFile(key, Number(obj?.iteration ?? 0), nowMs))
    const tmp = `${path}.tmp-${process.pid}`
    writeFileSync(tmp, JSON.stringify(obj), "utf-8")
    renameSync(tmp, path)
    return true
  } catch (e) {
    // trace durable по смыслу, но его отсутствие не имеет права будить/ронять
    // агента — видимый лог (OP-3).
    log("ac-trace — запись не удалась (fail-open):", String(e))
    return false
  }
}

// Финализация trace-записи цепочки (D7): после успешной доставки итерации
// помечаем запись finished:true + stage deliver/report — reconcile на boot не
// должен репортить завершённые итерации. Ищем файл по префиксу ключа и номера
// итерации (имя несёт nowMs записи), последний по имени.
export function finalizeDecisionTrace(
  base: string,
  key: string,
  n: number,
  log: (...p: unknown[]) => void = () => {},
): boolean {
  try {
    const dir = decisionsDirFor(base)
    if (!existsSync(dir)) return false
    const prefix = `${key}-iter${n}-`
    const names = readdirSync(dir)
      .filter((f) => f.startsWith(prefix) && f.endsWith(".json"))
      .sort()
    if (!names.length) return false
    const path = join(dir, names[names.length - 1])
    const obj = JSON.parse(readFileSync(path, "utf-8")) as Record<string, unknown>
    if (obj.finished === true) return true
    obj.finished = true
    obj.stage = "deliver/report"
    obj.finishedAt = new Date().toISOString()
    const tmp = path + `.tmp-${process.pid}`
    writeFileSync(tmp, JSON.stringify(obj), "utf-8")
    renameSync(tmp, path)
    return true
  } catch (e) {
    log("ac-trace — финализация не удалась (fail-open):", String(e))
    return false
  }
}

// Активные цепочки этого процесса (MAX_CONCURRENT_CHAINS, in-process реестр).
// Prompt-API неблокирующий, поэтому «активна» = имела итерацию в пределах
// wall-clock бюджета (прунится при чтении), а не «прямо сейчас в prompt».
const activeChains = new Map<string, number>()
export function markChainActive(key: string, nowMs: number): void {
  activeChains.set(key, nowMs)
}
export function hasChainActive(key: string, nowMs: number = Date.now(), budgetMs: number = AUTOCONTINUE_BUDGET_MS): boolean {
  const t = activeChains.get(key)
  if (t === undefined) return false
  if (nowMs - t >= budgetMs) {
    activeChains.delete(key)
    return false
  }
  return true
}
export function activeChainCount(nowMs: number = Date.now(), budgetMs: number = AUTOCONTINUE_BUDGET_MS): number {
  for (const [k, t] of activeChains) {
    if (nowMs - t >= budgetMs) activeChains.delete(k)
  }
  return activeChains.size
}

export type AutocontinueDeps = {
  getStorage?: (k: string) => Promise<unknown>
  setStorage?: (k: string, v: unknown) => Promise<void>
  removeStorage?: (k: string) => Promise<void>
  promptContinue?: (sessionID: string, text: string, n: number) => Promise<void>
  synthetic?: (sessionID: string, text: string) => Promise<void>
  now?: () => number
  lock?: () => LockToken
  unlock?: () => void
}

// Результат попытки итерации: continued=true — prompt доставлен; иначе refusal
// с причиной. Отказ по бюджету (cap/budget-time/global) диспетчер маршрутирует
// в ЗАВЕРШЕНИЕ (терминальная семантика правила 4, D4); chains-full/aborted/lock
// — временные (агент просто остаётся остановленным с видимым логом).
export type AutocontinueResult = { continued: boolean; refusal?: string; n?: number }
export const AC_BUDGET_REFUSALS = new Set(["cap", "budget-time", "global"])

// Исполнение одной итерации АВТОПРОДОЛЖЕНИЕ (D3): precheck → decision-line
// (видимая, ДО факта) → durable trace → lock → pre-increment storage →
// tagged-prompt → post-delivery commit → synthetic-подсказка окна.
// Никогда не бросает (OP-3): все отказы — continued:false + видимый лог.
export async function runAutocontinue(
  sessionID: string,
  signals: Record<string, unknown>,
  deps: AutocontinueDeps,
  log: (...p: unknown[]) => void = () => {},
): Promise<AutocontinueResult> {
  const key = chainSessionKey(sessionID)
  const getStorage = deps.getStorage ?? (async () => undefined)
  const setStorage = deps.setStorage ?? (async () => {})
  const removeStorage = deps.removeStorage ?? (async () => {})
  const now = deps.now ?? (() => Date.now())
  const promptContinue =
    deps.promptContinue ??
    (async () => {
      throw new Error("promptContinue не подключён")
    })
  const synthetic = deps.synthetic ?? (async () => {})
  const lock = deps.lock ?? (() => ({ acquired: true, path: "" }))
  const unlock = deps.unlock ?? (() => {})
  try {
    const live = hasChainActive(key, now())
    if (!live) {
      // Мёртвая (пережившая idle) серия: возобновление живой работы — НОВАЯ
      // серия, abort-флаг предыдущей снимается (interrupt гасится истечением
      // окна серии; D3 обрывает СЕРИЮ, не плагин навсегда).
      try {
        await removeStorage(autocontinueAbortKey(key))
      } catch (e) {
        log("ac — снятие abort-флага не удалось (fail-open):", String(e))
      }
    } else if (await getStorage(autocontinueAbortKey(key))) {
      log("ac — серия прервана репликой оператора, не продолжаю:", key)
      return { continued: false, refusal: "aborted" }
    }
    const state = chainForAttempt(parseChainState(await getStorage(autocontinueKey(key))), now())
    const budget = parseBudgetState(await getStorage(GLOBAL_BUDGET_KEY), utcDateStamp(now()))
    // Своя живая цепочка не блокирует саму себя (count вычитаем).
    const others = activeChainCount(now()) - (live ? 1 : 0)
    const pre = checkChainBudget(state, now(), { globalUsed: budget.used, activeChains: others })
    if (!pre.allowed) {
      // Кап/бюджет здесь — тот же смысл, что правило 4 ядра; диспетчер обязан
      // поймать rule 4 раньше, но строгий кап проверяется ПЕРЕД каждой
      // отправкой и здесь (double-guard, D4).
      log("ac — отказ по бюджету:", pre.reason, "n=", pre.n, "ключ", key)
      return { continued: false, refusal: pre.reason, n: pre.n }
    }
    const lk = lock()
    if (!lk.acquired) {
      log("ac — lock занят (конкурирующий экземпляр), пропускаю:", lk.reason)
      return { continued: false, refusal: "lock" }
    }
    try {
      // Под lock перечитываем state (гонка двух экземпляров: оба прочитали
      // count=0 до lock — второй обязан увидеть 1) и заново проверяем кап.
      const stNow = chainForAttempt(parseChainState(await getStorage(autocontinueKey(key))), now())
      const gb0 = parseBudgetState(await getStorage(GLOBAL_BUDGET_KEY), utcDateStamp(now()))
      const othersNow = activeChainCount(now()) - (hasChainActive(key, now()) ? 1 : 0)
      const re = checkChainBudget(stNow, now(), { globalUsed: gb0.used, activeChains: othersNow })
      if (!re.allowed) {
        log("ac — отказ по бюджету (под lock):", re.reason, "n=", re.n, "ключ", key)
        return { continued: false, refusal: re.reason, n: re.n }
      }
      const n = re.n
      const signalText = describeSignals(signals)
      // Обязательная видимая строка решения ДО факта итерации (D3).
      log(`[ПЛАГИН] Автопродолжение ${n}/${AUTOCONTINUE_CAP}: ${signalText}`)
      // Durable trace ДО prompt'а (post-hoc диагностика + boot-reconcile).
      // С11 (D7): stage branch-decision / finished:false — типизированная метка
      // реестра; после успешной доставки finalizeDecisionTrace поднимает её до
      // deliver/report + finished:true (reconcile репортит только unfinished).
      await writeDecisionTrace(
        decisionBaseDir(),
        key,
        {
          kind: "autocontinue",
          sessionID,
          sessionKey: key,
          iteration: n,
          branch: BRANCH_AUTOCONTINUE,
          stage: "branch-decision",
          finished: false,
          signals,
          elapsedMs: re.elapsedMs,
          at: new Date(now()).toISOString(),
        },
        log,
      )
      // Pre-increment в storage ДО prompt'а: рестарт посреди prompt'а уже
      // стоит на счётчике — обход капа перезапуском закрыт.
      const t0 = now()
      const st: AutocontinueState = stNow
        ? { count: stNow.count + 1, startedAt: stNow.startedAt, lastAt: t0 }
        : { count: 1, startedAt: t0, lastAt: t0 }
      await setStorage(autocontinueKey(key), st)
      await setStorage(GLOBAL_BUDGET_KEY, { date: gb0.date, used: gb0.used + 1 })
      // 15-минутное окно НЕ держим lock (иначе одна сессия сериализует
      // сервис, D3) — фиксируем только bookkeeping+delivery.
      await promptContinue(sessionID, `[ПЛАГИН] Автопродолжение ${n}/${AUTOCONTINUE_CAP}: ${signalText}`, n)
      markChainActive(key, now())
      await setStorage(autocontinueKey(key), { ...st, lastAt: now() })
      // D7: доставка состоялась — помечаем trace finished (reconcile не трогает).
      finalizeDecisionTrace(decisionBaseDir(), key, n, log)
      // Успешная итерация живой серии — оконная подсказка (D3, synthetic —
      // виден модели, не виден в чате; resume:false не будит агента повторно).
      try {
        await synthetic(sessionID, "[ПЛАГИН] Окно автопродолжения; ваша реплика прервёт серию")
      } catch (e) {
        log("ac — synthetic-подсказка окна не доставлена (fail-open):", String(e))
      }
      return { continued: true, n }
    } finally {
      unlock()
    }
  } catch (e) {
    log("ac FATAL (fail-open):", String((e as any)?.stack ?? e))
    return { continued: false, refusal: "fatal" }
  }
}

// Прод-зависимости итерации автопродолжения (харнес инжектирует свои).
// promptContinue — tagged-prompt D3: metadata {operator_dialog:"continue", n}.
// synthetic — resume:false (оконная подсказка не будит агента повторно).
// Lock — отдельное пространство `<base>/ac/<key>` (не boot-lock).
export function makeAutocontinueDeps(ctx: any, base: string): AutocontinueDeps {
  return {
    getStorage: async (k) => ctx.storage.get(k),
    setStorage: async (k, v) => ctx.storage.set(k, v),
    promptContinue: async (sessionID, text, n) => {
      await ctx.session.prompt({
        sessionID,
        text,
        metadata: { operator_dialog: OPD_TAG_CONTINUE, n },
      })
    },
    synthetic: async (sessionID, text) => {
      await ctx.session.synthetic({
        sessionID,
        text,
        resume: false,
        metadata: { operator_dialog: OPD_TAG_WINDOW_HINT },
      })
    },
    lock: () => tryAcquireLock(join(base, "ac-locks")),
    unlock: () => releaseLock(join(base, "ac-locks")),
  }
}

// base для decision-trace: бэкпендинг на boot-основание (setup пишет).
let _acBase: string | undefined
export function setDecisionBaseDir(base: string): void {
  _acBase = base
}
export function decisionBaseDir(): string {
  return _acBase ?? baseDir()
}

// ── С10 — ветвь ЗАВЕРШЕНИЕ: мягкое завершение + отчёт секретаря (D5) ─────────
//
// Soft completion (v2): видимый synthetic-отчёт + прекращение автопродолжения;
// модель НЕ будится (resume:false); убийства процесса НЕТ (в OpenCode 2.4.5
// stop-примитив из плагина не подтверждён — зонд stop-API задача пилота).
// ЗАВЕРШЕНИЕ не убивает сессию — это нормально (D5).
//
// Молчаливых исходов нет: каждый ход фиксирует terminal-статус в durable-trace;
// различимы три формы статус-строки (D5 таблица):
//   ЗАВЕРШЕНО АГЕНТОМ   — тишина плагина (агент закончил сам, секретарь не
//                         вмешался): статус пишется в trace/лог, чат молчит;
//   ЗАВЕРШЕНО СЕКРЕТАРЁМ — ветвь В: synthetic-отчёт в чат (resume:false);
//   СБОЙ ПЛАГИНА: …      — fail-open: synthetic-уведомление (отчёт не собрался).

export const STATUS_AGENT = "ЗАВЕРШЕНО АГЕНТОМ"
export const STATUS_SECRETARY = "ЗАВЕРШЕНО СЕКРЕТАРЁМ"
export const OPD_TAG_COMPLETION = "completion"
// Верхний экран отчёта — не больше этого числа строк (D5, HCD).
export const COMPLETION_TOP_SCREEN_MAX_LINES = 10
// Причина остановки ветви для строки «почему решил что готово», когда кап
// исчерпан (cap/budget-time/global) — формулируется без ссылки на готовность.
export function capExhaustedWhyReady(refusal: string | undefined, cap: number): string {
  const what =
    refusal === "budget-time"
      ? "бюджет времени цепочки исчерпан"
      : refusal === "global"
        ? "дневной бюджет итераций исчерпан"
        : `cap ${cap} исчерпан`
  return what
}

// Длительность в человекочитаемую форму (для секции «Бюджет»).
export function formatDuration(ms: number): string {
  const x = Math.max(0, Math.floor(Number.isFinite(ms) ? ms : 0))
  if (x < 1000) return `${x}мс`
  const s = Math.floor(x / 1000)
  if (s < 60) return `${s}с`
  const m = Math.floor(s / 60)
  const rs = s % 60
  if (m < 60) return rs ? `${m}м ${rs}с` : `${m}м`
  const h = Math.floor(m / 60)
  const rm = m % 60
  return rm ? `${h}ч ${rm}м` : `${h}ч`
}

// Результат в одной фразе — первое предложение финального текста (для
// верхнего экрана). Пустой/ненормальный текст → нейтральная формулировка.
export function headlineFromFinalText(text: unknown, maxLen = 160): string {
  if (typeof text !== "string" || !text.trim()) return "работа остановлена секретарём"
  const first = text
    .replace(/\[OP-GATE\][^\n]*/g, "")
    .split(/(?<=[.!?])\s+|\n+/)[0]
    .trim()
  const cut = first.length > maxLen ? first.slice(0, maxLen - 1).trimEnd() + "…" : first
  return cut || "работа остановлена секретарём"
}

// Пути/файлы из текста (эвристика: токены, похожие на пути с расширением или
// ./ | ~ / абсолютные). Для секции «файлы»; пустой список → «нет данных».
export function extractFilesFromText(text: unknown): string[] {
  if (typeof text !== "string" || !text) return []
  const re = /(?:\.{0,2}\/|~\/|\/)?[\w./-]+\.[A-Za-z0-9]{1,8}/g
  const found = text.match(re) ?? []
  const seen = new Set<string>()
  const out: string[] = []
  for (const f of found) {
    const t = f.trim()
    // отсекаем явные мусорные совпадения (одна точка, слишком короткие)
    if (t.length < 3 || !t.includes(".")) continue
    if (!seen.has(t)) {
      seen.add(t)
      out.push(t)
    }
    if (out.length >= 20) break
  }
  return out
}

// Открытые вопросы из финального текста: предложения с «?» или строки-бюллеты
// с маркерами вопроса. Для секции «открытые вопросы».
export function extractOpenQuestions(text: unknown): string[] {
  if (typeof text !== "string" || !text) return []
  const out: string[] = []
  for (const raw of text.split(/\n+/)) {
    const line = raw.replace(/^[\s>*-]+/, "").trim()
    if (!line) continue
    if (line.includes("?") || /вопрос/i.test(line)) out.push(line.slice(0, 200))
    if (out.length >= 10) break
  }
  return out
}

export type CompletionInput = {
  sessionID: string
  status: string
  // причина в строке завершения «[ПЛАГИН] Завершаю сессию: <причина>»
  cause: string
  finalText?: unknown
  whyReady?: string
  files?: string[]
  openQuestions?: string[]
  budget?: { iter?: number; cap?: number; totalMs?: number; stopReason?: string }
}

export type CompletionReport = {
  status: string
  top: string[]
  sections: { name: string; lines: string[] }[]
}

// Чистая сборка отчёта (тестируется в харнесе): верхний экран (≤10 строк) +
// секции сделано / почему решил что готово / файлы / открытые вопросы / Бюджет.
export function buildCompletionReport(input: CompletionInput): CompletionReport {
  const budget = input.budget ?? {}
  const iter = Number.isFinite(budget.iter) ? Math.max(0, Math.floor(budget.iter as number)) : 0
  const cap = Number.isFinite(budget.cap) ? Math.max(0, Math.floor(budget.cap as number)) : 0
  const headline = headlineFromFinalText(input.finalText)
  const top: string[] = [
    `[ПЛАГИН] ${input.status}`,
    `[ПЛАГИН] Завершаю сессию: ${input.cause}`,
    `Результат: ${headline}`,
    "Дальше: ничего не требуется; ваша реплика продолжит диалог.",
  ]
  const done =
    typeof input.finalText === "string" && input.finalText.trim()
      ? input.finalText
          .split(/\n+/)
          .map((l) => l.replace(/^[\s>*-]+/, "").trim())
          .filter((l) => l.length > 0)
          .slice(0, 8)
      : ["(нет финального текста)"]
  const whyReady = input.whyReady ?? "агент объявил работу завершённой"
  const files = input.files ?? extractFilesFromText(input.finalText)
  const openQ = input.openQuestions ?? extractOpenQuestions(input.finalText)
  const budgetLine = `итерации ${iter}/${cap}; суммарное время ${formatDuration(
    budget.totalMs ?? 0,
  )}; остановка: ${budget.stopReason ?? "готовность"}`
  const sections: { name: string; lines: string[] }[] = [
    { name: "сделано", lines: done },
    { name: "почему я решил, что готово", lines: [whyReady] },
    { name: "файлы", lines: files.length ? files : ["нет данных"] },
    { name: "открытые вопросы", lines: openQ.length ? openQ : ["нет данных"] },
    { name: "Бюджет", lines: [budgetLine] },
  ]
  return { status: input.status, top, sections }
}

// Рендер отчёта в synthetic-текст: верхний экран (жёстко ≤ COMPLETION_TOP_SCREEN_MAX_LINES
// строк), затем секции. Идентификаторы/подробности — только в подробной части
// (ссылка на durable-артефакт).
export function renderCompletionReport(report: CompletionReport, artifactRef?: string): string {
  const top = report.top.slice(0, COMPLETION_TOP_SCREEN_MAX_LINES)
  const parts: string[] = [top.join("\n")]
  for (const sec of report.sections) {
    parts.push(`\n## ${sec.name}\n${sec.lines.map((l) => `- ${l}`).join("\n")}`)
  }
  if (artifactRef) parts.push(`\nПодробности: ${artifactRef}`)
  return parts.join("\n")
}

// Директория durable-артефактов отчётов завершения.
export function completionsDirFor(base: string): string {
  return join(base, "completions")
}

export function completionArtifactFile(sessionKey: string, nowMs: number): string {
  return `${sessionKey}-done-${nowMs}.json`
}

export type CompletionDeps = {
  getStorage?: (k: string) => Promise<unknown>
  setStorage?: (k: string, v: unknown) => Promise<void>
  synthetic?: (sessionID: string, text: string) => Promise<void>
  askSide?: (prompt: string) => Promise<string>
  now?: () => number
  base?: string
}

export type CompletionResult = { delivered: boolean; status: string; artifactId?: string }

// Исполнение ветви ЗАВЕРШЕНИЕ (D5): собирает отчёт → writes durable-артефакт +
// terminal-status trace → ОДИН synthetic в чат (resume:false, модель не будится).
// Убийства процесса нет. Никогда не бросает (OP-3): внутренний сбой → видимый
// synthetic «СБОЙ ПЛАГИНА: …» + terminal-статус в trace (молчаливых исходов нет).
export async function runCompletion(
  input: CompletionInput,
  deps: CompletionDeps,
  log: (...p: unknown[]) => void = () => {},
): Promise<CompletionResult> {
  const base = deps.base ?? decisionBaseDir()
  const now = deps.now ?? (() => Date.now())
  const key = chainSessionKey(input.sessionID)
  const nowMs = now()
  const getStorage = deps.getStorage ?? (async () => undefined)
  const setStorage = deps.setStorage ?? (async () => {})
  const synthetic = deps.synthetic ?? (async () => {})
  let status = input.status
  try {
    // Пилот С12 (live-находка 2): межэкземплярный дедуп доставки отчёта.
    // несколько экземпляров плагина (локации × загрузки) подписаны на одну
    // шину — без durable-маркера каждый шлёт свой synthetic (троекратная
    // доставка подтверждена живьём). Ключ 'operator_dialog:completion:<key>'
    // пишется ДО доставки; повтор → тихий пропуск.
    // Пилот С12 (live-находка 3): check-then-act гонка — несколько экземпляров
    // проходят pre-check ДО записи маркера. Фикс: claim-запись ПЕРЕД любой
    // долгой работой (askSide/артефакт/trace); побеждает тот, кто первым
    // поставил claim (storage.set атомарен на уровне БД — последний write
    // win, но все последующие readers его видят). Claim не удаляется: маркер
    // и есть дедуп-окно.
    const completionKey = `operator_dialog:completion:${key}`
    try {
      const prior = await getStorage(completionKey)
      if (prior && typeof prior === "object") {
        log("completion — дедуп (отчёт уже зафиксирован для", key, "), пропускаю")
        return { delivered: false, status: (prior as any).status ?? status, artifactId: undefined }
      }
    } catch {
      /* fail-open: без маркера — как раньше (возможна повторная доставка) */
    }
    // Claim-запись ДО долгой работы: гонка экземпляров сжимается до окна
    // storage.get→set (единственная неатомарная щель; хвостовая доставка
    // допустима — лучше повтор, чем молчаливая потеря отчёта).
    try {
      await setStorage(completionKey, { status, at: new Date(nowMs).toISOString(), claimed: true })
    } catch {
      /* fail-open */
    }
    // «почему решил что готово»: при живой готовности (не cap) можно попросить
    // side-модель сформулировать; cap-случай формулируется детерминированно.
    let whyReady = input.whyReady
    if (whyReady === undefined && deps.askSide && input.finalText) {
      try {
        const phrased = await withTimeout(
          deps.askSide(buildCompletionWhyPrompt(String(input.finalText))),
          JUDGE_TIMEOUT_MS,
          "completion.why",
        )
        if (typeof phrased === "string" && phrased.trim()) whyReady = phrased.trim().slice(0, 400)
      } catch (e) {
        log("completion — формулировка готовности недоступна (fail-open):", String(e))
      }
    }
    const report = buildCompletionReport({ ...input, whyReady })
    const artifactId = completionArtifactFile(key, nowMs)
    // durable-артефакт (переживает boot; diagnostics «вечного секретаря»).
    let artifactRef: string | undefined
    try {
      mkdirSync(completionsDirFor(base), { recursive: true })
      writeArtifactAtomic(
        completionsDirFor(base),
        artifactId,
        report as unknown as Record<string, unknown>,
      )
      artifactRef = `completions/${artifactId}`
    } catch (e) {
      log("completion — artifact не записан (fail-open):", String(e))
    }
    // terminal-status в decision-trace (молчаливых исходов нет).
    await writeDecisionTrace(
      base,
      key,
      {
        kind: "completion",
        sessionID: input.sessionID,
        sessionKey: key,
        status,
        cause: input.cause,
        iteration: input.budget?.iter ?? 0,
        at: new Date(nowMs).toISOString(),
      },
      log,
    ).catch(() => {})
    // один synthetic-отчёт в чат (resume:false — модель не будится).
    if (status === STATUS_AGENT) {
      // Тишина плагина: агент закончил сам — чат молчит, статус уже в trace.
      await setStorage(completionKey, { status, at: new Date(nowMs).toISOString() })
      log("completion — terminal:", status, "(чат молчит), артефакт:", artifactRef ?? "нет")
      return { delivered: false, status, artifactId: artifactRef }
    }
    await synthetic(input.sessionID, renderCompletionReport(report, artifactRef))
    await setStorage(completionKey, { status, at: new Date(nowMs).toISOString() })
    log("completion — отчёт доставлен (synthetic), terminal:", status, "артефакт:", artifactRef ?? "нет")
    return { delivered: true, status, artifactId: artifactRef }
  } catch (e) {
    // Fail-open: ветвь ЗАВЕРШЕНИЕ не имеет права ронять агента; молчаливый
    // провал запрещён → видимый synthetic «СБОЙ ПЛАГИНА».
    const reason = String((e as any)?.message ?? e).slice(0, 200)
    status = `СБОЙ ПЛАГИНА: ${reason}`
    log("completion FATAL (fail-open):", String((e as any)?.stack ?? e))
    try {
      await writeDecisionTrace(
        base,
        key,
        { kind: "completion", sessionID: input.sessionID, sessionKey: key, status, at: new Date(nowMs).toISOString() },
        log,
      )
    } catch {
      /* fail-open */
    }
    try {
      await synthetic(input.sessionID, `[ПЛАГИН] ${status}`)
      return { delivered: true, status }
    } catch {
      return { delivered: false, status }
    }
  }
}

// Промпт side-модели «почему я решил, что готово» (по финальному тексту).
export function buildCompletionWhyPrompt(finalText: string): string {
  return (
    "Оцени финальную реплику агента и ОДНИМ предложением по-русски сформулируй, " +
    "почему работу можно считать завершённой (или почему её нельзя). Без маркеров.\n\n" +
    `ФИНАЛ АГЕНТА:\n${finalText.slice(0, 4000)}`
  )
}

// Прод-зависимости ветви ЗАВЕРШЕНИЕ (харнес инжектирует свои).
// synthetic — resume:false (отчёт не будит модель). askSide — side-сессия
// дешёвой модели для формулировки готовности (опционально, с fail-open).
export function makeCompletionDeps(ctx: any, base: string, askSide?: (p: string) => Promise<string>): CompletionDeps {
  return {
    getStorage: async (k) => ctx.storage.get(k),
    setStorage: async (k, v) => ctx.storage.set(k, v),
    synthetic: async (sessionID, text) => {
      await ctx.session.synthetic({
        sessionID,
        text,
        resume: false,
        metadata: { operator_dialog: OPD_TAG_COMPLETION },
      })
    },
    askSide,
    now: () => Date.now(),
    base,
  }
}

// Side-сессия дешёвой модели для формулировки «почему готово» (изолированно,
// по образцу runJudge: spawn без parentID → askSide под таймаутом). Родитель NOT
// передаём (прецедент: parentID = subagent → утечка RU-текста в основную сессию).
export function makeCheapAskSide(ctx: any): (prompt: string) => Promise<string> {
  return async (prompt: string) => {
    const deps = makeCtxDeps(ctx, CHEAP_MODEL)
    const side = await withTimeout(
      deps.spawnSide(`${SIDE_TITLE_PREFIX}completion-why`, undefined, process.cwd(), CHEAP_MODEL),
      JUDGE_TIMEOUT_MS,
      "completion.why.spawn",
    )
    const sideId = side?.id ?? side?.sessionID
    if (!sideId) throw new Error("completion-why side-сессия не создалась")
    return withTimeout(deps.askSide(sideId, prompt), JUDGE_TIMEOUT_MS, "completion.why.ask")
  }
}

// Interrupt-and-serve (D3): неслужебная реплика оператора в живом окне
// автопродолжения обрывает серию ЦЕЛИКОМ. Вызывается из handlePromptAdmission
// (в окне ожидания диалога приоритет у диалога — он там же и обрабатывается).
// getStorage — ctx.storage.get-обёртка (injectable для харнеса).
export async function handleAutocontinueInterrupt(
  event: any,
  getStorage: (k: string) => Promise<unknown>,
  setStorage: (k: string, v: unknown) => Promise<void>,
  log: (...p: unknown[]) => void = () => {},
): Promise<boolean> {
  try {
    const sessionID = event?.sessionID
    if (typeof sessionID !== "string" || !sessionID) return false
    const md = (event?.metadata ?? {}) as Record<string, unknown>
    if (typeof md.operator_dialog === "string") return false // служебное (наше)
    const text = typeof event?.prompt?.text === "string" ? event.prompt.text : ""
    if (!text) return false
    const key = chainSessionKey(sessionID)
    if (!hasChainActive(key)) return false
    await setStorage(autocontinueAbortKey(key), { at: new Date().toISOString(), text: text.slice(0, 200) })
    log("ac — реплика оператора обрывает серию (interrupt-and-serve):", key)
    return true
  } catch (e) {
    log("ac-interrupt FATAL (fail-open):", String((e as any)?.stack ?? e))
    return false
  }
}

// Окно step-window (active_step): следящая запись session.step.started
// перетирается session.step.ended/failed по assistantMessageID. Пустое окно =
// сигнала нет (false). In-memory: переживает только жизнь процесса сервера —
// boot-reconcile типизированного реестра (С11) закроет этот хвост.
const stepWindows = new Map<string, number>() // sessionID -> ts started
const activeSteps = new Map<string, Set<string>>() // sessionID -> assistantMessageIDs

export function noteStepStarted(sessionID: string | undefined, assistantMessageID: string | undefined): void {
  if (!sessionID || !assistantMessageID) return
  let set = activeSteps.get(sessionID)
  if (!set) {
    set = new Set()
    activeSteps.set(sessionID, set)
  }
  set.add(assistantMessageID)
  stepWindows.set(`${sessionID}:${assistantMessageID}`, Date.now())
}

export function noteStepEnded(sessionID: string | undefined, assistantMessageID: string | undefined): void {
  if (!sessionID || !assistantMessageID) return
  const set = activeSteps.get(sessionID)
  if (set) set.delete(assistantMessageID)
  stepWindows.delete(`${sessionID}:${assistantMessageID}`)
}

export function clearStepWindows(sessionID: string): void {
  activeSteps.delete(sessionID)
  for (const k of [...stepWindows.keys()]) if (k.startsWith(sessionID + ":")) stepWindows.delete(k)
}

export function hasActiveStep(sessionID: string): boolean {
  const set = activeSteps.get(sessionID)
  return !!set && set.size > 0
}

// Полный сброс in-memory-трекинга (step-окна, активные цепочки) — вызывается
// на boot ПЕРЕД чтением реестра: after restart карты уже пусты при честном
// процессе, но при горячей перезагрузке плагина без рестарта сервера в них
// осталась ложная «живость» — reconcile обязан видеть durable-состояние, а не
// фантомные окна (D7).
export function resetChainTracking(): void {
  stepWindows.clear()
  activeSteps.clear()
  activeChains.clear()
}

// ── С11 — consent-out (D6), стоп-слово, boot-reconcile реестра (D7), ротация
//    лога (D8) ─────────────────────────────────────────────────────────────────

// Раскрытие при первичном включении: [ПЛАГИН] Секретарь активен: ...
// Оптимизация: per-session раскрытие через prompt resume:false (тот же канал
// C5 «видно оператору») с тегом, скрытым от модели.
export const CONSENT_TEXT =
  "[ПЛАГИН] Секретарь активен: автопродолжение вкл., " +
  "отключить словом «стоп секретарь» на эту сессию"

// Состояние opt-out: durable-файл `<base>/.opd-optout/<sessionKey>` + зеркало
// storage (для чтения). Флаг в памяти для синхронного isOptOutSync (buildClassifyFacts
// не может ждать I/O). Заполняется на boot-reconcile (scan dir) и при writeOptOut.
const optOutDirName = ".opd-optout"
export function optOutDirFor(base: string): string {
  return join(base, optOutDirName)
}
export function optOutPathFor(base: string, key: string): string {
  return join(optOutDirFor(base), chainSessionKey(key) + ".json")
}
export function optOutStorageKey(sessionID: string): string {
  return `operator_dialog:opt-out:${sessionID}`
}
// Синхронный флаг opt-out (заполняется writeOptOut и boot-reconcile).
const optOutFlags = new Set<string>()
export function setOptOutSyncFlag(key: string, on: boolean): void {
  if (on) optOutFlags.add(key)
  else optOutFlags.delete(key)
}
export function isOptOutSync(key: string): boolean {
  return optOutFlags.has(chainSessionKey(key))
}
// Boot: восстановление флагов из durable-директории `.opd-optout/` (файлы —
// источник истины D6; storage-зеркало только для чтения).
export function loadOptOutFlags(base: string): number {
  let n = 0
  try {
    const dir = optOutDirFor(base)
    if (!existsSync(dir)) return 0
    for (const name of readdirSync(dir)) {
      if (!name.endsWith(".json")) continue
      optOutFlags.add(name.slice(0, -".json".length))
      n++
    }
  } catch {
    /* fail-open: без флагов — opt-out деградирует до невидимого, не до сбоя */
  }
  return n
}

// Запись opt-out: durable-файл (temp+rename) + зеркало storage + флаг.
export async function writeOptOut(
  base: string,
  key: string,
  obj: { at: string; text: string },
  setStorage: (k: string, v: unknown) => Promise<void>,
): Promise<string> {
  const file = optOutPathFor(base, key)
  mkdirSync(optOutDirFor(base), { recursive: true })
  const tmp = file + `.tmp-${process.pid}`
  writeFileSync(tmp, JSON.stringify(obj), "utf-8")
  renameSync(tmp, file)
  await setStorage(optOutStorageKey(key), obj)
  setOptOutSyncFlag(key, true)
  return file
}

export async function removeOptOut(
  base: string,
  key: string,
  removeStorage: (k: string) => Promise<void>,
): Promise<void> {
  const file = optOutPathFor(base, key)
  try {
    rmSync(file)
  } catch {
    /* файл мог отсутствовать (durable-состояние рассинхронизировано) */
  }
  await removeStorage(optOutStorageKey(key))
  setOptOutSyncFlag(key, false)
}

export async function isOptOut(
  key: string,
  getStorage: (k: string) => Promise<unknown>,
): Promise<boolean> {
  if (optOutFlags.has(chainSessionKey(key))) return true
  const mirror = await getStorage(optOutStorageKey(key))
  if (mirror && typeof mirror === "object") return true
  return false
}

// Стоп-слово: точное совпадение в начале реплики, case/whitespace-insensitive.
export const STOP_WORD = "стоп секретарь"
export function isStopWordCommand(text: unknown): boolean {
  if (typeof text !== "string" || !text.trim()) return false
  const t = text.trim().toLowerCase()
  if (t === STOP_WORD) return true
  if (t.startsWith(STOP_WORD + " ")) return true
  if (t.startsWith(STOP_WORD + ",")) return true
  return false
}

// Consent per-session: флаг в памяти (сброс на boot) + durable-реестр
// `<base>/consented/<sessionKey>.json` — «первая итерация» переживает рестарт
// (иначе после каждого boot шло бы повторное раскрытие в той же сессии).
const consentDisclosed = new Set<string>()
export function consentedDirFor(base: string): string {
  return join(base, "consented")
}
export function resetConsentDisclosed(): void {
  consentDisclosed.clear()
}
export function consumeConsentDisclosed(key: string, base?: string): boolean {
  const k = chainSessionKey(key)
  if (consentDisclosed.has(k)) return false
  consentDisclosed.add(k)
  if (base) {
    try {
      mkdirSync(consentedDirFor(base), { recursive: true })
      writeFileSync(join(consentedDirFor(base), k + ".json"), JSON.stringify({ at: new Date().toISOString() }), "utf-8")
    } catch {
      /* fail-open: без durable-зеркала — максимум повторное раскрытие после boot */
    }
  }
  return true
}
// Boot: восстановление per-session флага из durable-реестра.
export function loadConsentedFlags(base: string): number {
  let n = 0
  try {
    const dir = consentedDirFor(base)
    if (!existsSync(dir)) return 0
    for (const name of readdirSync(dir)) {
      if (!name.endsWith(".json")) continue
      consentDisclosed.add(name.slice(0, -".json".length))
      n++
    }
  } catch (e) {
    void e
  }
  return n
}

// Раскрытие consent (D6): первая ветвящаяся итерация сессии. Prompt resume:false
// (виден оператору, не будит модель) + тег, скрытый от draft.
export async function maybeDiscloseConsent(
  ctx: any,
  sessionID: string,
  log: (...p: unknown[]) => void = () => {},
): Promise<void> {
  try {
    if (!consumeConsentDisclosed(sessionID)) return
    await ctx.session.prompt({
      sessionID,
      text: CONSENT_TEXT,
      resume: false,
      metadata: { operator_dialog: OPD_TAG_CONSENT },
    })
    log("consent — раскрытие доставлено (per-session):", sessionID)
  } catch (e) {
    log("consent — раскрытие не доставлено (fail-open):", String(e))
  }
}

// Ротация plugin.log (D8/F5): >maxBytes → temp+rename на boot. Если `.1` занят
// (повторный boot до разбора), уводим старый с суффиксом времени (без потери).
export const LOG_MAX_BYTES = 1_000_000
export function rotateLogIfNeeded(
  base: string,
  log: (...p: unknown[]) => void = () => {},
  maxBytes: number = LOG_MAX_BYTES,
): boolean {
  try {
    const path = logPathFor(base)
    if (!existsSync(path)) return false
    const st = statSync(path)
    if (st.size <= maxBytes) return false
    const bak = path + ".1"
    if (existsSync(bak)) {
      const overflow = path + ".2-" + Date.now()
      renameSync(bak, overflow)
      log("log-rotation — .1 переполнен, уводим старый:", overflow)
    }
    renameSync(path, bak)
    log("log-rotation — plugin.log перемещён:", bak)
    return true
  } catch (e) {
    log("log-rotation FATAL (fail-open):", String(e))
    return false
  }
}

// D7: типизированный реестр (стадии маркеров цикла в durable decision trace).
export const CHAIN_STAGES = [
  "detect",
  "classify",
  "branch-decision",
  "deliver/report",
] as const
export type ChainStage = (typeof CHAIN_STAGES)[number]

// Boot-reconcile (D7): читаем unfinished decision-трейсы (stage < deliver/report
// или finished!==true), для каждой живой цепочки именованное synthetic-уведомление
// в сессию «цепочка оборвалась на <stage>» (resume:false) + опционально снимаем
// awaiting-маркер (через opts.clearAwaiting, которая сама уведомляет).
// Файлы не удаляем — trace пишется temp+rename, после reconcile переписываем
// finished:true (иначе boot-за-ботом репортится одна и та же запись).
export const OPD_TAG_RECONCILE = "reconcile"
export async function runBootReconcile(
  ctx: any,
  log: (...p: unknown[]) => void = () => {},
  opts: {
    base: string
    clearAwaiting?: () => Promise<void>
  } = { base: "" },
): Promise<{ found: number; handled: number }> {
  let found = 0
  let handled = 0
  try {
    const dir = decisionsDirFor(opts.base)
    if (existsSync(dir)) {
      const names = readdirSync(dir)
    for (const name of names) {
      if (!name.endsWith(".json")) continue
      try {
        const path = join(dir, name)
        const text = readFileSync(path, "utf-8")
        const obj = JSON.parse(text) as Record<string, unknown>
        // kind completion — терминальный (уже отработал), не our subject.
        if (obj.kind === "completion") continue
        if (obj.finished === true) continue
        const sessionID = obj.sessionID
        if (typeof sessionID !== "string") continue
        const branch = obj.branch
        const stage = typeof obj.stage === "string" ? obj.stage : "branch-decision"
        found++
        // Для opt-out mid-chain — указание, что серия НЕ возобновляется (D7).
        const key = typeof obj.sessionKey === "string" ? obj.sessionKey : chainSessionKey(sessionID)
        let optOutHint = ""
        if (isOptOutSync(key)) {
          optOutHint = "; для этой сессии opt-out — серия не возобновляется"
        }
        const notice =
          `[ПЛАГИН] RECONCILE: цепочка сессии ${sessionID} (ветвь ${branch}) оборвалась` +
          ` на стадии ${stage}${optOutHint}.`
        try {
          await ctx.session.synthetic({
            sessionID,
            text: notice,
            resume: false,
            metadata: { operator_dialog: OPD_TAG_RECONCILE },
          })
          log("reconcile — уведомление доставлено:", sessionID, stage)
        } catch (e) {
          log("reconcile — synthetic не доставлен (fail-open):", String(e))
        }
        handled++
        // Переписываем файл с finished:true (best-effort).
        try {
          obj.finished = true
          obj.reconciledAt = new Date().toISOString()
          const tmp = path + `.tmp-${process.pid}`
          writeFileSync(tmp, JSON.stringify(obj), "utf-8")
          renameSync(tmp, path)
        } catch (e) {
          log("reconcile — trace не помечен finished (fail-open):", String(e))
        }
      } catch (e) {
        log("reconcile — trace не разобран (fail-open):", name, String(e))
      }
    }
    }
    // A4 (v2.1): boot-sweep реестра pending-cycles — перепланирование циклов,
    // оборванных на «lock занят»/крахе (находка 3: молчаливая потеря). Читаем
    // реестр, каждый незавершённый цикл перепланируем через cycleHandler
    // (детектор уже жив), затем удаляем из реестра.
    let requeued = 0
    try {
      const cycles = readPendingCycles(opts.base)
      for (const c of cycles) {
        if (c.error) {
          log("reconcile — pending-cycle не разобран (fail-open):", c.id, c.error)
          continue
        }
        const o = c.obj ?? {}
        const mainId = typeof o.mainId === "string" ? o.mainId : ""
        const key = typeof o.key === "string" ? o.key : c.id
        const finalText = typeof o.finalText === "string" ? o.finalText : ""
        if (!mainId) {
          log("reconcile — pending-cycle без mainId, пропускаю (fail-open):", c.id)
          continue
        }
        requeued++
        try {
          await cycleHandler({ sessionID: mainId, key, finalText, log })
          dropRequeue(opts.base, key)
          log("reconcile — pending-cycle перепланирован:", c.id, mainId)
        } catch (e) {
          // Перепланирование упало — оставляем в реестре (следующий boot повторит).
          log("reconcile — pending-cycle не перепланирован (fail-open):", c.id, String(e))
        }
      }
    } catch (e) {
      log("reconcile — pending-cycles sweep FATAL (fail-open):", String(e))
    }
    // Опционально снимаем awaiting-маркер (если передан колбэк, вызываем).
    if (opts.clearAwaiting) {
      try {
        await opts.clearAwaiting()
      } catch (e) {
        log("reconcile — clearAwaiting FATAL (fail-open):", String(e))
      }
    }
    log("reconcile — реестр обработан, найдено:", found, "уведомлено:", handled, "перепланировано:", requeued)
    return { found, handled }
  } catch (e) {
    log("reconcile FATAL (fail-open):", String((e as any)?.stack ?? e))
    return { found, handled }
  }
}

// Зеркало запуска judge-side через makeCtxDeps.askSide (prompt→wait→context);
// wait обёрнут в общий таймаут (зонд-факт: висящий permission вешает wait).
export function withTimeout<T>(p: Promise<T>, ms: number, label: string): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    let done = false
    const t = setTimeout(() => {
      if (done) return
      done = true
      reject(new Error("timeout:" + label))
    }, ms)
    // Таймер снимается при settle гонки: иначе победивший p оставляет висящий
    // таймер на ms (в харнесе node не выходит из процесса до его истечения).
    p.then(
      (v) => {
        if (done) return
        done = true
        clearTimeout(t)
        resolve(v)
      },
      (e) => {
        if (done) return
        done = true
        clearTimeout(t)
        reject(e)
      },
    )
  })
}

// Судья остановок: изолированная side-сессия над финальным текстом (бланк
// зонда OQ-3, проверен 3/3). Возвращает вердикт (ДИАЛОГ|АВТОПРОДОЛЖЕНИЕ|
// ЗАВЕРШЕНИЕ|СОМНЕНИЕ). Ошибка/таймаут → СОМНЕНИЕ (fail-open → правило 6).
// Side-механика переиспользует makeCtxDeps.askSide (prompt→wait→context —
// тот же путь, что и у цикла формирования; wait под таймаутом — зонд-факт
// «висящий permission вешает session.wait»). parentID НЕ передаём (прецедент
// spawnSide: утечка RU-текста в основную сессию через background-result).
export async function runJudge(ctx: any, mainId: string, finalText: string, log: (...p: unknown[]) => void): Promise<string> {
  try {
    const deps = makeCtxDeps(ctx, JUDGE_MODEL)
    const directory = (await deps.getMainDir(mainId)) ?? process.cwd()
    const side = await withTimeout(
      deps.spawnSide(`${SIDE_TITLE_PREFIX}judge`, undefined, directory, JUDGE_MODEL),
      JUDGE_TIMEOUT_MS,
      "judge.spawn",
    )
    const sideId = side?.id ?? side?.sessionID
    if (!sideId) throw new Error("judge side-сессия не создалась")
    const raw = await withTimeout(deps.askSide(sideId, buildJudgePrompt(finalText)), JUDGE_TIMEOUT_MS * 2, "judge.ask")
    const v = judgeVerdict(raw)
    log("classify — судья:", v, "(raw=", String(raw).slice(0, 80), ")")
    return v
  } catch (e) {
    log("classify — судья недоступен → СОМНЕНИЕ (fail-open):", String((e as any)?.stack ?? e))
    return JUDGE_S
  }
}

// Вызов classify_stop ядра ПОДПРОЦЕССОМ (python-ядро — единый владелец
// предикатов §1.7; TS НЕ реимплементирует таблицу). Ядро отдаёт
// {"branch","rule","signals"}; rc!=0 / не-JSON / не-объект → null (вызывающий
// трактует как СОМНЕНИЕ-ветку: ДИАЛОГ, never-gating).
export function classifyScriptCandidates(fromUrl?: string, cwd?: string): string[] {
  const cands: string[] = []
  const push = (p: string | undefined) => {
    if (p && !cands.includes(p)) cands.push(p)
  }
  try {
    if (fromUrl && fromUrl.startsWith("file://")) {
      const here = fileURLToPath(fromUrl)
      push(join(here, "..", "..", "..", "..", "tools", "operator_dialog_core.py"))
    }
  } catch {
    /* fail-open */
  }
  push(join(cwd ?? process.cwd(), "tools", "operator_dialog_core.py"))
  return cands
}

export type ClassifierReply = { branch: string; rule: number; signals: Record<string, unknown> }

// Инжектируемые зависимости processEvent (харнес подменяет судью/классификатор/
// автопродолжение; прод-путь оставляет их пустыми — используются реальные).
export type ProcessEventDeps = {
  classifyFn?: (facts: Record<string, unknown>) => Promise<ClassifierReply | null>
  judgeFn?: (mainId: string, finalText: string) => Promise<string>
  autocontinueFn?: (sessionID: string, signals: Record<string, unknown>) => Promise<AutocontinueResult>
  completionFn?: (input: CompletionInput) => Promise<CompletionResult>
  // A2 (v2.1): cross-экземплярный claim-дедуп ДО судьи (прецедент ee312cf —
  // claim-запись ПЕРЕД долгой работой). Инжектимы для тестов; прод — ctx.storage.
  storageGet?: (key: string) => Promise<unknown>
  storageSet?: (key: string, value: unknown) => Promise<void>
  claimCycleFn?: (key: string) => Promise<boolean>
}

export function parseClassifierOutput(stdout: string): ClassifierReply | null {
  try {
    const d = JSON.parse(stdout)
    if (!d || typeof d !== "object") return null
    if (typeof d.branch !== "string" || typeof d.rule !== "number") return null
    return { branch: d.branch, rule: d.rule, signals: (d.signals as Record<string, unknown>) ?? {} }
  } catch {
    return null
  }
}

export function makeRealClassifierRunner(repoRoot?: string): (facts: Record<string, unknown>) => Promise<ClassifierReply | null> {
  return async (facts) => {
    try {
      const scripts = [
        ...(repoRoot ? [join(repoRoot, "tools", "operator_dialog_core.py")] : []),
        ...classifyScriptCandidates(import.meta.url),
      ].filter((p) => {
        try {
          return existsSync(p)
        } catch {
          return false
        }
      })
      if (!scripts.length) return null
      const script = scripts[0]
      const r = spawnSync(
        "python3",
        ["-c",
          "import json,sys; sys.path.insert(0,__import__('os').path.dirname(sys.argv[1]));" +
          "from operator_dialog_core import classify_stop;" +
          "print(json.dumps(classify_stop(json.loads(sys.argv[2])), ensure_ascii=False))",
          script,
          JSON.stringify(facts)],
        { encoding: "utf-8", timeout: GATE_TIMEOUT_MS },
      )
      if (typeof r.status === "number" && r.status === 0) return parseClassifierOutput(r.stdout ?? "")
      return null
    } catch {
      return null
    }
  }
}

// Обрабатывает ОДНО событие подписки (широкий вход С8: любой финал хода).
// Возвращает true, если остановка принята и диспетчер исполнен. Все ошибки
// проглатываются (fail-open). classifyFn подменяем для тестов (по умолчанию —
// реальный вызов ядра); judgeFn — судья (по умолчанию — side-сессия).
export async function processEvent(
  ctx: any,
  ev: unknown,
  seen: Set<string>,
  log: (...p: unknown[]) => void,
  dumpBudget = { left: PAYLOAD_DUMP_CAP },
  deps: ProcessEventDeps = {},
): Promise<boolean> {
  try {
    if (!isExecutionSucceededEvent(ev)) return false
    if (dumpBudget.left > 0) {
      dumpBudget.left--
      log("event-dump", dumpEvent(ev))
    }
    const sessionID = extractEventSessionId(ev)
    if (!sessionID) {
      log("detect — событие без sessionID, пропускаю")
      return false
    }
    // Фильтр side-сессий: форма в событии может не быть — дотягиваем get'ом.
    let sess: any = (ev as any)?.data?.session ?? (ev as any)?.session
    if (!sess) {
      try {
        sess = await ctx.session.get({ sessionID })
      } catch (e) {
        log("detect — session.get не дал форму (fail-open):", String(e))
        return false
      }
    }
    if (isSideSession(sess)) {
      log("detect — side-сессия, пропускаю:", sessionID)
      return false
    }
    // Финальный текст + finish_reason + tool-хвосты: одно чтение context.
    let finalText: string | undefined
    let messages: unknown
    if (typeof (ev as any)?.data?.text === "string") {
      finalText = (ev as any).data.text
    } else {
      try {
        messages = await ctx.session.context({ sessionID })
        finalText = lastAssistantText(messages)
      } catch (e) {
        log("detect — session.context не дал текст (fail-open):", String(e))
        return false
      }
    }
    if (!finalText) return false
    const turnId = (ev as any)?.data?.turnID ?? (ev as any)?.data?.messageID
    // D3: дедуп-ключ включает номер итерации цепочки автопродолжения — иначе
    // финал, следующий за tagged-продолжением с тем же текстом, проглотится
    // дедупом. Читаем persistent counter (fail-open: нет storage → без суффикса).
    let chainIter: number | undefined
    try {
      const st = parseChainState(await ctx.storage.get(autocontinueKey(chainSessionKey(sessionID))))
      if (st && st.count > 0) chainIter = st.count
    } catch {
      /* fail-open — ключ без итерации */
    }
    const key = buildDedupeKey(sessionID, typeof turnId === "string" ? turnId : undefined, finalText, chainIter)
    if (!shouldProcess(seen, key)) {
      log("detect — дедуп (ключ уже виден):", key)
      return false
    }
    log("detect — финал хода принят (широкий вход С8):", sessionID, "key=", key)
    // Finish-reason последней assistant-реплики (нужен правилу 5 ядра).
    let finishReason: string | undefined
    try {
      const arr: any[] = Array.isArray(messages) ? messages : (messages as any)?.data ?? []
      for (const m of arr) {
        if ((m?.role ?? m?.info?.role ?? m?.type) !== "assistant") continue
        const f = m?.finish ?? m?.info?.finish
        if (typeof f === "string") finishReason = f
      }
    } catch {
      /* fail-open */
    }
    // A2 (v2.1): cross-экземплярный claim-дедуп ДО судьи (находка 2: N
    // boot-экземпляртов обрабатывают одно событие N раз — каждый платил цену
    // судьи и гонял свой цикл). Claim-запись ПЕРЕД долгой работой (прецедент
    // ee312cf): проигравший молча skips без двойной цены судьи.
    const claimFn =
      deps.claimCycleFn ??
      ((k: string) =>
        claimCycle(
          {
            get: deps.storageGet ?? ((key: string) => ctx.storage.get(key)),
            set: deps.storageSet ?? ((key: string, v: unknown) => ctx.storage.set(key, v)),
          },
          k,
        ))
    const claimed = await claimFn(key)
    if (!claimed) {
      log("detect — claim Cycle занят другим экземпляром, пропускаю (без двойной цены судьи):", key)
      return false
    }
    // Классификация: факты → classify_stop (python-ядро). Судья — опционально.
    const judgeFn = deps.judgeFn ?? ((id: string, t: string) => runJudge(ctx, id, t, log))
    const classifyFn = deps.classifyFn ?? makeRealClassifierRunner()
    const verdict = await judgeFn(sessionID, finalText)
    const facts: Record<string, unknown> = await buildClassifyFacts({
      ctx,
      sessionID,
      finalText,
      finishReason,
      messagesForTools: messages,
      activeStep: hasActiveStep(sessionID),
      log,
    })
    facts["judge_verdict"] = verdict
    let classified = await classifyFn(facts)
    if (!classified) {
      // Ядро недоступно — fail-open к дешёвой ветке: ДИАЛОГ (правило 6 смысл).
      log("classify — ядро не ответило → ДИАЛОГ (fail-open)")
      classified = { branch: BRANCH_DIALOG, rule: RULE_FALLBACK_C8, signals: {} }
    }
    log("classify — итог:", classified.branch, "правило", classified.rule, safeJson(classified.signals))
    // Диспетчер ветвей.
    if (classified.branch === BRANCH_DIALOG) {
      // Фиксация детекта (state, прецедент W-D5) — диалоговый цикл открыт.
      try {
        const cur = await ctx.storage.get("operator_dialog:cycle")
        const next = (typeof cur === "number" ? cur : 0) + 1
        await ctx.storage.set("operator_dialog:cycle", next)
        await ctx.storage.set(`operator_dialog:trigger:${key}`, {
          sessionID,
          at: new Date().toISOString(),
          branch: classified.branch,
          rule: classified.rule,
        })
      } catch (e) {
        log("detect — storage-ошибка фиксации (fail-open):", String(e))
      }
      await cycleHandler({ sessionID, key, finalText, log })
      return true
    }
    if (classified.branch === BRANCH_AUTOCONTINUE) {
      // С11 (D6): consent-out раскрытие — на первой ветвящейся (автопродолжающей)
      // итерации сессии, ДО факта итерации. Prompt resume:false с тегом consent
      // (виден оператору, вырезается из model draft); per-session (durable-реестр
      // переживает boot). Fail-open: ошибка раскрытия не блокирует итерацию.
      await maybeDiscloseConsent(ctx, sessionID, log)
      // С9: tagged-prompt + persistent counter/budget под коротким lock (D3/D4).
      // Дедуп-ключ итерации (D3): повторный финал той же цепочки с новым
      // текстом — новое событие; проглоченный дедупом продолжение было бы
      // потерянным циклом, поэтому ключ события содержит номер итерации.
      const acFn =
        deps.autocontinueFn ??
        ((sid: string, sigs: Record<string, unknown>) =>
          runAutocontinue(sid, sigs, makeAutocontinueDeps(ctx, decisionBaseDir()), log))
      const ac = await acFn(sessionID, classified.signals ?? {})
      if (ac.continued) {
        log("branch — АВТОПРОДОЛЖЕНИЕ: итерация", ac.n, "доставлена, ключ", key)
        return true
      }
      if (AC_BUDGET_REFUSALS.has(ac.refusal ?? "")) {
        // Бюджет исчерпан — та же терминальная семантика, что правило 4:
        // ЗАВЕРШЕНИЕ отчётом секретаря (D5). Кап/бюджет → причина остановки
        // формулируется детерминированно (без ссылки на готовность агента).
        log("branch — АВТОПРОДОЛЖЕНИЕ → ЗАВЕРШЕНИЕ (бюджет:", ac.refusal, "), ключ", key)
        const cause = capExhaustedWhyReady(ac.refusal, AUTOCONTINUE_CAP)
        let totalMs = 0
        try {
          const st = parseChainState(await ctx.storage.get(autocontinueKey(chainSessionKey(sessionID))))
          if (st) totalMs = Math.max(0, Date.now() - st.startedAt)
        } catch {
          /* fail-open — без времени цепочки */
        }
        const compFn =
          deps.completionFn ??
          ((inp: CompletionInput) =>
            runCompletion(inp, makeCompletionDeps(ctx, decisionBaseDir(), makeCheapAskSide(ctx)), log))
        const res = await compFn({
          sessionID,
          status: STATUS_SECRETARY,
          cause,
          finalText,
          whyReady: cause,
          budget: { iter: ac.n ?? AUTOCONTINUE_CAP, cap: AUTOCONTINUE_CAP, totalMs, stopReason: ac.refusal },
        })
        log("branch — ЗАВЕРШЕНИЕ (бюджет): доставлен", res.delivered, "статус", res.status)
        return false
      }
      log("branch — АВТОПРОДОЛЖЕНИЕ: отказ", ac.refusal, "(агент остаётся остановлен), ключ", key)
      return false
    }
    if (classified.branch === BRANCH_COMPLETION) {
      // Ветвь В (правило 4/5): мягкое завершение + отчёт секретаря (D5).
      // Soft completion: synthetic-отчёт (resume:false), модель не будится,
      // убийства процесса нет. Terminal-статус — в trace (молчаливых исходов нет).
      log("branch — ЗАВЕРШЕНИЕ: собираю отчёт секретаря, ключ", key)
      let totalMs = 0
      try {
        const st = parseChainState(await ctx.storage.get(autocontinueKey(chainSessionKey(sessionID))))
        if (st) totalMs = Math.max(0, Date.now() - st.startedAt)
      } catch {
        /* fail-open */
      }
      const compFn =
        deps.completionFn ??
        ((inp: CompletionInput) =>
          runCompletion(inp, makeCompletionDeps(ctx, decisionBaseDir(), makeCheapAskSide(ctx)), log))
      const res = await compFn({
        sessionID,
        status: STATUS_SECRETARY,
        cause: classified.rule === 4 ? capExhaustedWhyReady("cap", AUTOCONTINUE_CAP) : "агент объявил работу завершённой",
        finalText,
        budget: { iter: classified.rule === 4 ? AUTOCONTINUE_CAP : 0, cap: AUTOCONTINUE_CAP, totalMs, stopReason: classified.rule === 4 ? "cap" : "готовность" },
      })
      log("branch — ЗАВЕРШЕНИЕ: доставлен", res.delivered, "статус", res.status)
      return false
    }
    // Неизвестная ветвь из ядра — невозможный случай; страховка к диалогу.
    log("branch — неизвестная ветвь", classified.branch, "→ ДИАЛОГ (страховка)")
    await cycleHandler({ sessionID, key, finalText, log })
    return true
  } catch (e) {
    // Fail-open: детектор никогда не роняет подписку/агента.
    log("detect FATAL (fail-open):", String((e as any)?.stack ?? e))
    return false
  }
}

// Запускает бесконечную read-loop подписки (прецедент зондов: for-await c
// AbortController). Возвращает контроллер для снятия и множество seen-ключей.
// Параллельно ведёт step-window (active_step) по session.step.* событиям.
export function startDetector(
  ctx: any,
  log: (...p: unknown[]) => void,
  deps: ProcessEventDeps = {},
): { controller: AbortController; seen: Set<string>; done: Promise<void> } {
  const controller = new AbortController()
  const seen = new Set<string>()
  const dumpBudget = { left: PAYLOAD_DUMP_CAP }
  const inflight = new Set<Promise<void>>()
  const done = (async () => {
    try {
      for await (const ev of ctx.event.subscribe({ signal: controller.signal })) {
        try {
          const t = (ev as any)?.type
          const sid = extractEventSessionId(ev)
          const mid = (ev as any)?.data?.assistantMessageID
          if (t === "session.step.started") noteStepStarted(sid, mid)
          else if (t === "session.step.ended" || t === "session.step.failed") noteStepEnded(sid, mid)
        } catch {
          /* step-tracking fail-open */
        }
        // A5 (v2.1): НЕ ждём processEvent в цикле подписки. Цикл ДИАЛОГ держит
        // окно ожидания оператора (до 1 ч) — последовательный await блокировал
        // детект следующих сессий (live 2026-12-10: событие второй сессии встало
        // в очередь за окном первой; при рестарте такое событие теряется).
        // Корректность при конкурентной обработке держат seen-дедуп и claim A2.
        const p: Promise<void> = Promise.resolve(
          processEvent(ctx, ev, seen, log, dumpBudget, deps),
        )
          .then(() => undefined)
          .catch((e) => {
            log("detect — processEvent упал (fail-open):", String((e as any)?.stack ?? e))
          })
        inflight.add(p)
        void p.finally(() => inflight.delete(p))
      }
    } catch (e) {
      // Закрытие подписки — нормально; иная ошибка — fail-open в лог.
      log("detect — подписка закрыта/ошибка:", String(e))
    }
    // Подписка закрыта — дожидаемся уже принятых событий (done = полный слив).
    await Promise.allSettled([...inflight])
  })()
  return { controller, seen, done }
}

// ── Инициализация state на ctx.storage (idempotent, прецедент W-D5) ───────────

export async function ensureState(ctx: any, log: (...p: unknown[]) => void): Promise<void> {
  // Ключ-маркер загрузки плагина + счётчик циклов обращения (ведёт С4).
  try {
    const marker = await ctx.storage.get("operator_dialog:booted")
    if (!marker) {
      await ctx.storage.set("operator_dialog:booted", { at: new Date().toISOString() })
      log("state — маркер загрузки создан")
    } else {
      log("state — маркер загрузки уже есть:", safeJson(marker))
    }
  } catch (e) {
    log("state-ошибка (fail-open):", String(e))
  }
  try {
    const counter = await ctx.storage.get("operator_dialog:cycle")
    if (counter === undefined || counter === null) {
      await ctx.storage.set("operator_dialog:cycle", 0)
    }
  } catch (e) {
    log("state-cycle-ошибка (fail-open):", String(e))
  }
}

// ── C3/C4 — цикл формирования (С4): side-сессия, RU-обращение, гейт, cap ─────
// Механика (architecture §3 п.3–5, §4 D4): детект открывает цикл — берётся
// lock-файл (serialize гонок), создаётся side-сессия (title-префикс
// SIDE_TITLE_PREFIX, parentID основной, location основной; дешёвая модель —
// референс принимается, при отказе повтор без model — прецедент зонда (а)),
// в ней промпт-сценарий строит RU-обращение по бланку В1, обращение
// проверяется ПОДПРОЦЕССОМ tools/question_gate.py (предикаты НЕ дублируются),
// FAIL → причины в ту же side-сессию → переписать; cap FORMATION_CAP
// итераций; пересбор cap или любая внутренняя ошибка → fail-open: обращение
// уходит с видимым статусом «НЕ ВЫПОЛЯЛСЯ» (OP-3, never-gating). Опционально
// судья ctx.experimental.generate.decisions (архитектура C4); при отсутствии
// — чисто гейт. Доставка form — С5; здесь результат возвращается структурой.

// cap переписываний (architecture C4: «cap 3 итерации»).
export const FORMATION_CAP = 3
// Таймаут подпроцесса гейта, мс (подпроцесс локальный; завис — fail-open).
export const GATE_TIMEOUT_MS = 20_000
// Side-сессия — архив (D4): session.remove не вызывается никогда.

// Дешёвая модель формирования/судьи — референс в том же формате, что
// PROBE_MODEL зонда (а) ({providerID,id}); ctx.session.create принимает.
export const CHEAP_MODEL = { providerID: "neuraldeep_xl", id: "qwen3.6-unlim" } // DRILL-TEMP

// Зеркало python gate_status_line (три состояния, причины через "; ").
// Реальный вывод формата пишет python-ядро; здесь — тот же контракт для
// fail-open-веток и для проверяемости в харнесе (расхождение ловит static).
export function gateStatusLine(verdict: string, reasons?: unknown[]): string {
  if (verdict === "PASS") return "Статус гейта: PASS"
  if (verdict === "NOT_RUN") return "Статус гейта: НЕ ВЫПОЛЯЛСЯ"
  if (verdict !== "FAIL") throw new Error(`Unknown verdict: ${verdict}`)
  if (!reasons || reasons.length === 0) return "Статус гейта: FAIL: (причины не указаны)"
  const parts = reasons.map((r: any) =>
    r && typeof r === "object" && typeof r.detail === "string" ? r.detail : String(r),
  )
  return "Статус гейта: FAIL: " + parts.join("; ")
}

// Форма payload для question_gate.py --json. КРИТИЧНО (проверено живым
// гейтом): question_gate НЕ умеет PASS при пустом options — он требует строку
// «Рекомендую: N» со ссылкой на реальный вариант и пометку «Вес:» для
// непустого набора вариантов. Поэтому options выводятся из пронумерованных
// блоков самого RU-обращения (тот же бланк В1, что требует гейт; гейт матчит
// вариант с блоком по label — метки обязаны совпадать). Это НЕ предикат гейта
// (единый владелец §1.7): разбор формы, вердикт целиком в question_gate.py.
export function extractGateOptions(ruText: string): { label: string; description: string }[] {
  const opts: { label: string; description: string }[] = []
  for (const line of (ruText || "").split(/\r?\n/)) {
    const m = line.match(/^\s*(\d+)[.)]\s+(.*)$/)
    if (!m) continue
    // Метка — текст строки до первого пояснения (« — », «: », «(»). Метка
    // остаётся подстрокой строки, поэтому гейт находит её блок по label.
    const label = m[2]
      .trim()
      .split(/\s+[—–-]\s+|\s*[:（(]/, 1)[0]
      .trim()
    if (label) opts.push({ label, description: "" })
  }
  return opts
}

export function buildGateInput(ruText: string): { question_text: string; options: unknown[] } {
  return { question_text: ruText, options: extractGateOptions(ruText) }
}

// Разбор stdout гейта: {verdict:"PASS"|"FAIL", reasons:[...]} (CLI-контракт
// question_gate.py). Любая неожиданность — null (вызывающий трактовает как
// НЕ ВЫПОЛЯЛСЯ, fail-open).
export function parseGateReply(stdout: string): { verdict: string; reasons: unknown[] } | null {
  try {
    const d = JSON.parse(stdout)
    if (!d || typeof d !== "object") return null
    if (d.verdict !== "PASS" && d.verdict !== "FAIL") return null
    const reasons = Array.isArray(d.reasons) ? d.reasons : []
    return { verdict: d.verdict, reasons }
  } catch {
    return null
  }
}

// Переписывать ли обращение: только FAIL и только пока cap не исчерпан.
// PASS / null (НЕ ВЫПОЛЯЛСЯ) / cap → нет (fail-open, never-gating).
export function shouldRewrite(g: { verdict: string; reasons: unknown[] } | null, attempts: number): boolean {
  return attempts < FORMATION_CAP && g !== null && g.verdict === "FAIL"
}

// Краткий заголовок side-сессии из финального текста основной (первая
// содержательная строка, обрезанная) — для различения архивов в TUI-пикере.
export function sideTitleFromFinalText(finalText: string): string {
  const line = (finalText || "")
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("[OP-GATE]"))
    .pop()
  const brief = (line ?? "").slice(0, 60).trim()
  return `${SIDE_TITLE_PREFIX} ${brief || "уточнение"}`
}

// Инструкция построения RU-обращения (первый промпт side-сессии). Бланк В1 —
// ровно тот, что проверяет question_gate (иначе обращение никогда не пройдёт
// гейт и цикл уйдёт в cap): пронумерованные варианты с обязательными строками
// «Плюсы:»/«Минусы:», строка «Рекомендую: <№>: <причина>» (№ ссылается на
// реальный вариант), строка «Вес: рутинный» или «Вес: решающий», блок
// «Термины:» и строка «Что требуется от оператора:». Первый символ — кириллица.
export function buildBuildPrompt(mainFinalText: string): string {
  return (
    "[ПЛАГИН] Цикл операторского диалога. Ты помогаешь сформулировать обращение " +
    "к оператору проекта. Ниже — финальная реплика агента, остановившегося с " +
    "меткой запроса оператора.\n\n" +
    "ТРЕБОВАНИЕ: ответь ровно ОДНИМ текстовым обращением к оператору на русском " +
    "языке (первый символ — кириллица) строго по бланку (гейт отклонит любое " +
    "отступление):\n" +
    "1. Краткий вопрос: что нужно решить оператору.\n" +
    "2. Пронумерованные варианты решения, каждый на отдельной строке вида " +
    "«1. <Краткая метка варианта>», и под ним две обязательные строки: " +
    "«Плюсы: <содержательно>» и «Минусы: <содержательно>» (не заглушки).\n" +
    "3. Отдельная строка «Рекомендую: <номер>: <причина>», где <номер> — номер " +
    "одного из перечисленных вариантов.\n" +
    "4. Отдельная строка «Вес: рутинный» либо «Вес: решающий».\n" +
    "5. Блок «Термины:» с пояснением каждого специального термина при первом " +
    "упоминании.\n" +
    "6. Строка «Что требуется от оператора:» с явным перечнем ожидаемых действий " +
    "(свободный ответ оператора принимается).\n" +
    "Не задавай вопросов обратно, не добавляй пояснений вне бланка.\n\n" +
    `ФИНАЛЬНАЯ РЕПЛИКА АГЕНТА:\n${mainFinalText}`
  )
}

// Инструкция переписывания после FAIL: причины гейта подаются дословно.
export function buildRewritePrompt(reasons: unknown[]): string {
  const lines = (reasons ?? []).map((r: any) =>
    r && typeof r === "object" && typeof r.detail === "string" ? `- ${r.detail}` : `- ${String(r)}`,
  )
  return (
    "[ПЛАГИН] Гейт качества RU-обращения отклонил предыдущий текст по причинам:\n" +
    (lines.join("\n") || "- (причины не указаны)") +
    "\n\nПЕРЕПИШИ обращение, устранив ВСЕ причины, строго сохранив бланк " +
    "(пронумерованные варианты со строками «Плюсы:»/«Минусы:»; строка " +
    "«Рекомендую: <номер>: <причина>»; строка «Вес: рутинный|решающий»; блок " +
    "«Термины:»; строка «Что требуется от оператора:»). Первый символ — " +
    "кириллица. Ответь только исправленным обращением, без пояснений."
  )
}

// Типы инжектируемых зависимостей (харнес подставляет заглушки; прод — реальные).
export type Deps = {
  runGate: (input: unknown) => Promise<{ code: number | null; stdout: string }>
  decide?: (prompt: string) => Promise<string> // ctx.experimental.generate.decisions
  spawnSide: (title: string, parentID: string, directory: string, model: unknown) => Promise<any>
  askSide: (sideId: string, promptText: string) => Promise<string>
  getMainDir: (mainId: string) => Promise<string | undefined>
  heartbeat: () => void
}

export type FormationResult = {
  ruText: string
  gateVerdict: string // PASS | FAIL | NOT_RUN
  gateReasons: unknown[]
  gateRuns: number
  sideId: string | null
  failOpenReason: string | undefined
  // Пересбор cap (architecture C4 «пересбор cap → fail-open»): обращение
  // уходит как есть с видимым признаком — С5 обязан добавить строку
  // `[ПЛАГИН] СБОЙ: cap переписываний…` к статусу гейта (§4 fail-open).
  capExhausted: boolean
}

// Реальный запуск question_gate.py --json (stdin→stdout). Путь к репо — ОТ
// ФАЙЛА ПЛАГИНА (import.meta.url → …/.opencode/plugins/operator_dialog/index.ts,
// репо = три уровня вверх), а НЕ от process.cwd(): пилот С6 показал, что воркер
// общего фоновового сервиса живёт с cwd домашнего каталога — cwd-путь не находил
// гейт, и каждый цикл падал в NOT_RUN. Кандидаты проверяются existence'ом
// (первый существующий), последний — cwd (совместимость с харнесом/тестами).
// Ошибка запуска/таймаут → code:null (НЕ ВЫПОЛЯЛСЯ).
export function gateScriptCandidates(fromUrl?: string, cwd?: string): string[] {
  const cands: string[] = []
  const push = (p: string | undefined) => {
    if (p && !cands.includes(p)) cands.push(p)
  }
  try {
    if (fromUrl && fromUrl.startsWith("file://")) {
      const here = fileURLToPath(fromUrl) // …/<repo>/.opencode/plugins/operator_dialog/index.ts
      push(join(here, "..", "..", "..", "..", "tools", "question_gate.py"))
    }
  } catch {
    /* fail-open: формат url нетипичен */
  }
  push(join(cwd ?? process.cwd(), "tools", "question_gate.py"))
  return cands
}

export function makeRealGateRunner(repoRoot: string): Deps["runGate"] {
  return async (input) => {
    try {
      // явный repoRoot (харнес) — приоритетный кандидат; затем файловый и cwd.
      const scripts = [
        join(repoRoot, "tools", "question_gate.py"),
        ...gateScriptCandidates(import.meta.url),
      ].filter((p) => {
        try {
          return existsSync(p)
        } catch {
          return false
        }
      })
      if (!scripts.length) return { code: null, stdout: "" }
      const r = spawnSync("python3", [scripts[0], "--json"], {
        input: JSON.stringify(input),
        encoding: "utf-8",
        timeout: GATE_TIMEOUT_MS,
      })
      if (typeof r.status === "number") return { code: r.status, stdout: r.stdout ?? "" }
      return { code: null, stdout: "" } // сигнал/таймаут
    } catch {
      return { code: null, stdout: "" }
    }
  }
}

// Реальные ctx-зависимости (формы API — подтверждённые зонды D6: create с
// model + повтор без model; prompt→wait→context с чтением по finish:"stop").
export function makeCtxDeps(
  ctx: any,
  model: unknown,
  heartbeat: () => void = () => {},
): Omit<Deps, "runGate"> {
  return {
    async spawnSide(title, parentID, directory, mdl) {
      // ВАЖНО (пилот С6): parentID НЕ передаём — сессия с parentID трактуется
      // OpenCode как subagent, и по завершении движок сам инжектирует
      // <background-result kind="subagent"> в родительскую сессию. Это утечка
      // RU-обращения основной сессии ДО ответа оператора (нарушение C6 «ровно
      // один prompt»). Фильтрация side-сессий держится на title-префиксе
      // (isSideSession), parentID для неё не нужен.
      const baseArgs = { title, location: { directory } }
      try {
        return await ctx.session.create({ ...baseArgs, model: mdl })
      } catch {
        return await ctx.session.create(baseArgs)
      }
    },
    async askSide(sideId, promptText) {
      await ctx.session.prompt({ sessionID: sideId, text: promptText })
      try {
        await ctx.session.wait({ sessionID: sideId })
      } catch {
        // wait не завершился — читаем как есть (fail-open)
      }
      const msgs = await ctx.session.context({ sessionID: sideId })
      return lastAssistantText(msgs)
    },
    async getMainDir(mainId) {
      try {
        const s = await ctx.session.get({ sessionID: mainId })
        return s?.location?.directory ?? s?.directory
      } catch {
        return undefined
      }
    },
    async decide(prompt) {
      try {
        const out = await ctx.experimental?.generate?.decisions?.({ prompt })
        return typeof out === "string" ? out : (out?.text ?? String(out ?? ""))
      } catch {
        return ""
      }
    },
    heartbeat,
  }
}

// Один цикл формирования (architecture §3 п.3–5). ВСЕГО не бросает: любая
// внутренняя ошибка → fail-open-результат (OP-3). Не доставляет в основную
// сессию — это С5; возвращает структурированный результат.
export async function runFormationCycle(
  deps: Deps,
  mainId: string,
  finalText: string,
  log: (...p: unknown[]) => void = () => {},
): Promise<FormationResult> {
  let sideId: string | null = null
  try {
    const directory = (await deps.getMainDir(mainId)) ?? process.cwd()
    const side = await deps.spawnSide(
      sideTitleFromFinalText(finalText),
      mainId,
      directory,
      CHEAP_MODEL,
    )
    sideId = side?.id ?? side?.sessionID ?? null
    if (!sideId) throw new Error("side-сессия не создалась (нет id)")
    log("cycle — side-сессия:", sideId)

    let ruText = (await deps.askSide(sideId, buildBuildPrompt(finalText))).trim()
    let attempts = 0
    let gate: { verdict: string; reasons: unknown[] } | null = null
    let gateRuns = 0
    while (true) {
      deps.heartbeat()
      if (!ruText) {
        // Side-сессия не дала текста — fail-open с тем, что есть (пустое —
        // тоже доставка с статусом, решение оператора: не молчать).
        gate = null
        break
      }
      const g = await deps.runGate(buildGateInput(ruText))
      deps.heartbeat()
      gateRuns++
      gate = g.code === 0 ? parseGateReply(g.stdout) : null
      if (!shouldRewrite(gate, attempts)) break
      attempts++
      log("cycle — гейт FAIL, переписывание", attempts, "из", FORMATION_CAP)
      // Опциональный судья (generate.decisions) — дешёвая подсказка перед
      // переписыванием; отсутствие/ошибка — чисто гейт (fail-open).
      let hint = ""
      if (deps.decide) {
        const d = await deps.decide(
          `Проверь RU-обращение к оператору на понятность и полноту; верни одно короткое замечание, если оно непонятно, иначе пустую строку.\n\n${ruText}`,
        )
        if (d && d.trim()) hint = `\n\nДополнительное замечание судьи: ${d.trim()}`
      }
      ruText = (await deps.askSide(sideId, buildRewritePrompt(gate!.reasons) + hint)).trim()
    }
    const verdict = gate ? gate.verdict : "NOT_RUN"
    const reasons = gate ? gate.reasons : []
    const capExhausted = gate !== null && gate.verdict === "FAIL" && attempts >= FORMATION_CAP
    log("cycle — готово:", verdict, "прогонов гейта:", gateRuns, capExhausted ? "(cap исчерпан)" : "")
    return { ruText, gateVerdict: verdict, gateReasons: reasons, gateRuns, sideId, failOpenReason: undefined, capExhausted }
  } catch (e) {
    const reason = String((e as any)?.stack ?? e)
    log("cycle FATAL (fail-open):", reason)
    // Fail-open: обращение уходит как есть (последний известный текст или
    // заготовка), статус НЕ ВЫПОЛЯЛСЯ виден оператору (OP-3).
    return {
      ruText: `[ПЛАГИН] СБОЙ: ${reason}\n\nИсходный финал агента:\n${finalText}`,
      gateVerdict: "NOT_RUN",
      gateReasons: [],
      gateRuns: 0,
      sideId,
      failOpenReason: reason,
      capExhausted: false,
    }
  }
}

// Сборка реального обработчика цикла (прод-путь). setup вызывает его для
// детектов; lock-сериализация — вокруг цикла; lock занят другой гонкой →
// цикл пропускается с логом (prompt-адмиссия D4 — очередь на стороне агента).
export function makeCycleHandler(ctx: any, base: string, log: (...p: unknown[]) => void) {
  return async (info: { sessionID: string; key: string; finalText: string }) => {
    // A4 (v2.1): durable pending-cycle-реестр — запись ПЕРЕД долгой работой
    // цикла (прецедент ee312cf): крах/занятой lock на середине цикла не теряет
    // доставку молча — boot-sweep перепланирует. Удаление после успешного цикла.
    requeueCycle(base, info)
    const lock = tryAcquireLock(base)
    if (!lock.acquired) {
      // Молчаливой потери нет (A4): цикл оставлен в реестре pending-cycles —
      // boot-sweep перепланирует доставку на следующем boot.
      log("cycle — lock занят (другая гонка), отложен в pending-cycles:", info.key)
      return
    }
    try {
      const beat = () => {
        try {
          writeFileSync(join(lock.path, LOCK_HEARTBEAT), String(Date.now()), "utf-8")
        } catch {
          /* heartbeat best-effort */
        }
      }
      const deps: Deps = {
        ...makeCtxDeps(ctx, CHEAP_MODEL, beat),
        runGate: makeRealGateRunner(process.cwd()),
      }
      const res = await runFormationCycle(deps, info.sessionID, info.finalText, log)
      // Фиксация результата в storage (признак доставки; идемпотентно — переживает
      // крах между формированием и доставкой для boot-replay).
      const pending = {
        mainId: info.sessionID,
        ruText: res.ruText,
        gateVerdict: res.gateVerdict,
        gateReasons: res.gateReasons,
        capExhausted: res.capExhausted,
        failOpenReason: res.failOpenReason,
        sideId: res.sideId,
        status: "awaiting-delivery",
        delivered: false,
        at: new Date().toISOString(),
      }
      try {
        await ctx.storage.set(`operator_dialog:pending-form:${info.key}`, pending)
        log("cycle — результат зафиксирован, переходим к доставке (С5):", info.key)
      } catch (e) {
        log("cycle — storage-ошибка фиксации (fail-open):", String(e))
      }
      // C5/C6/C7 (ревизия) — доставка в чат + ожидание ответа + EN-возврат +
      // durable. Lock держим и во время доставки (serialize гонок, D4 «ответ во
      // время исполнения → очередь»); fail-open внутри runDeliveryCycle.
      // Окно ожидания (awaiting window) закрывается в finally: после возврата или
      // любой ошибки хук-фильтр перестаёт вставлять директиву «ждём ответ»
      // (вырезка RU-сообщений по metadata продолжает работать всегда).
      let delivered = false
      try {
        const sideAsk = res.sideId
          ? (t: string) => deps.askSide(res.sideId as string, t)
          : undefined
        const ddeps = makeDeliveryCtxDeps(ctx, base, sideAsk, REPLY_WAIT_MAX_MS, beat, log)
        const out = await runDeliveryCycle(ddeps, info.sessionID, info.key, res, log)
        delivered = out.delivered === true
        if (out.delivered) {
          try {
            await ctx.storage.set(`operator_dialog:pending-form:${info.key}`, {
              ...pending,
              delivered: true,
              deliveredAt: new Date().toISOString(),
            })
          } catch (e) {
            log("delivery — storage-пометка delivered (fail-open):", String(e))
          }
        }
      } catch (e) {
        log("delivery — необработанное исключение доставки (fail-open):", String((e as any)?.stack ?? e))
      }
      // A4 (v2.1): запись реестра снимается ТОЛЬКО после фактической доставки.
      // Неудавшаяся доставка (deliverRequest пуст — сессия занята/гонка shutdown)
      // оставляет запись: boot-sweep перепланирует (find 3 live 2026-12-10:
      // прежний безусловный drop терял обращение молча — «trigger есть,
      // доставки нет»). Крах между доставкой и удалением тоже оставит повтор
      // (хвостовая доставка допустима — лучше повтор, чем молчаливая потеря).
      if (delivered) {
        if (dropRequeue(base, info.key)) {
          log("cycle — реестр pending-cycles очищен:", info.key)
        }
      } else {
        log("cycle — доставка не состоялась, цикл остаётся в pending-cycles:", info.key)
      }
    } finally {
      releaseLock(base)
    }
  }
}

// ── C5/C6/C7 — доставка в чат + изоляция контекста + durable (С5-ревизия) ─────
// Механика (architecture §3 п.6–9, §4 D4, C5/C6/C7) — РЕВИЗИЯ 2026-12-09:
// form-канал мёртв для плагина (form.create вне активного хода создаёт
// pending-форму, которую передний TUI не рендерит — pilot-report). Новая
// доставка использует единственную гарантированно видимую поверхность — ЧАТ
// основной сессии — и технику контекст-хука (docs V2 server «Model requests»:
// event.messages — mutable draft перед каждым model call; правки влияют только
// на исходящий вызов, не на историю), чтобы убрать служебные RU-реплики из
// модельного контекста, сохранив их видимыми оператору:
//
//  1. RU-обращение (со статусом гейта) уходит в чат через session.prompt
//     (resume:false — НЕ запускает агента раньше ответа оператора; delivery по
//     умолчанию steer) с metadata {operator_dialog:"request", key}.
//  2. Оператор отвечает обычной репликой в чат; плагин ловит её событием
//     session.inbox.enqueued (user-элемент основной сессии) — захват (а):
//     любая реплика оператора в окне ожидания считается ответом.
//  3. EN-ответ строится в side-сессии (перевод вербатима оператора) и
//     инжектируется ОДНИМ synthetic-сообщением (session.synthetic, не видно в
//     чате) — зеркало python build_result_block (единый владелец §1.7).
//  4. Context hook вырезает из модельного контекста ОБА RU-сообщения (request и
//     ответ оператора) по metadata-тегу operator_dialog:*; synthetic остаётся.
//     Модель видит единственный служебный блок — EN-«Результат уточнения».
//  5. Durable (C7) пишется ДО возврата (delivered:false) и помечается
//     delivered:true после synthetic; крах между ними закрывает boot-replay.
//
// Любая внутренняя ошибка → fail-open (OP-3, never-gating): обращение в чате —
// не молчим; возврат не состоялся — артефакт остался pending → replay.
//
// Захват (а) выбран оператором (2026-12-09): первая user-реплика основной
// сессии в окне ожидания = ответ. Синтетика/обращение плагина (не проходят
// prompt-hook, не испускают user inbox.enqueued) не самозахватываются.

// Тег metadata. Конвенция V2: metadata, выставленная prompt-hook'ом, доезжает до
// context-hook'а на message.metadata (read-only) — этим держим фильтр без
// хранения messageID (переживает перезапуск плагина). request/answer — служебные
// RU-реплики (вырезаются); answer_en — synthetic-возврат (остаётся в контексте).
export const OPD_TAG_REQUEST = "request"
export const OPD_TAG_ANSWER = "answer"
export const OPD_TAG_ANSWER_EN = "answer_en"
// С11 (D6): тег перехваченной реплики-стоп-слова (не уходит модели) и тег
// consent-out/stop-word подтверждений (prompt resume:false — виден оператору,
// вырезается из model draft, как request/answer).
export const OPD_TAG_STOPWORD = "stop_word"
export const OPD_TAG_CONSENT = "consent"

// Признак «это служебное RU-сообщение оператора-диалога» для context hook'а.
// Возвращает тег строкой либо "" (не служебное). Формы metadata устойчивы к
// обёрткам (msg.metadata / msg.info.metadata).
export function opdTag(msg: unknown): string {
  const m = msg as any
  const md = m?.metadata ?? m?.info?.metadata
  const tag = md?.operator_dialog
  return typeof tag === "string" ? tag : ""
}

// Чистка «на вырезание» — true для request/answer (RU-реплики), false для
// answer_en (EN-synthetic) и не-служебных. Чистая функция, тестируется в харнесe.
export function isModelHiddenMessage(msg: unknown): boolean {
  const tag = opdTag(msg)
  return (
    tag === OPD_TAG_REQUEST ||
    tag === OPD_TAG_ANSWER ||
    tag === OPD_TAG_STOPWORD ||
    tag === OPD_TAG_CONSENT
  )
}

// Фильтр draft'а context-hook'а: вырезает служебные RU-сообщения, оставляет всё
// остальное (включая EN-synthetic). Возвращает НОВЫЙ массив (draft mutable, но
// чистая функция проще тестируется). Не-массив → как есть.
export function filterModelMessages(messages: unknown): unknown[] {
  const arr: any[] = Array.isArray(messages) ? messages : (messages as any)?.data ?? []
  return arr.filter((m) => !isModelHiddenMessage(m))
}

// Зеркало buildModelDraftFiltered для compaction-hook'а: суммаризация тоже не
// должна видеть служебный RU-диалог (тот же mutable draft messages).
export const filterCompactionMessages = filterModelMessages

// Заголовок обращения в чате: метка [ПЛАГИН] первой строкой (атрибуция D4) +
// статус гейта (всегда виден, три состояния) + видимый [ПЛАГИН] СБОЙ при
// cap/FAIL/NOT_RUN (fail-open, OP-3 — никогда не маскируем под PASS).
// Тот же смысл, что в прежней form-доставке: текст = RU-обращение из C4.
export function buildDeliveryText(
  ruText: string,
  gateVerdict: string,
  capExhausted = false,
  failOpenReason?: string,
): string {
  const head = `[ПЛАГИН] Требуется ответ оператора — обращение к оператору\n`
  const status = gateStatusLine(gateVerdict)
  const flags: string[] = []
  if (capExhausted) flags.push("[ПЛАГИН] СБОЙ: cap переписываний исчерпан — обращение отправлено как есть")
  else if (gateVerdict === "NOT_RUN") flags.push("[ПЛАГИН] СБОЙ: гейт не смог проверить обращение — отправлено как есть")
  else if (gateVerdict === "FAIL") flags.push("[ПЛАГИН] СБОЙ: обращение не прошло гейт — отправлено как есть")
  if (failOpenReason) flags.push(`[ПЛАГИН] СБОЙ: ${failOpenReason}`)
  return [head, status, flags.length ? flags.join("\n") : "", ruText ?? ""]
    .filter((s) => s !== "")
    .join("\n")
}

// Рекомендация (секция «Решение») извлекается из RU-обращения строкой
// «Рекомендую: …» (бланк В1), без реимплементации проверок гейта.
export function extractRecommendation(ruText: string): string {
  for (const line of (ruText || "").split(/\r?\n/)) {
    const m = line.match(/^\s*Рекомендую[:：]\s*(.*)$/)
    if (m && m[1].trim()) return m[1].trim()
  }
  return ""
}

// Текст EN-перевода ответа оператора (side-сессия, шаг 3). Инжектируемый блок
// строится buildResultBlockMirror'ом; здесь side-сессия лишь переводит вербатим
// (RU→EN) с сохранением смысла — тонкий промпт, формат НЕ дублирует блок ядра.
export function buildAnswerTranslatePrompt(operatorAnswer: string): string {
  return (
    "[ПЛАГИН] Переведи ответ оператора на английский язык точно и кратко, " +
    "сохранив смысл, решения, номера пунктов и любые команды. Не добавляй " +
    "пояснений и не отвечай на содержимое — только перевод. Ответ оператора:\n\n" +
    operatorAnswer
  )
}

// Зеркало python build_result_block (tools/operator_dialog_core.py). ТОНКОЕ:
// формат блока принадлежит ядру, здесь только копия для доставки; синхрон
// литералов закреплён оркестраторским харнесом (§1.7). Вербатим ответа
// оператора сохраняется ДОСЛОВНО (без trim) — D3.
export function buildResultBlockMirror(
  question: string,
  findings: string,
  decision: string,
  source: string,
  operatorAnswer: string,
): string {
  const dash = "—"
  const coerce = (v: string) => (String(v ?? "").trim() === "" ? dash : String(v))
  return (
    `[ПЛАГИН] Результат уточнения\n` +
    `Вопрос: ${coerce(question)}\n` +
    `Выяснено: ${coerce(findings)}\n` +
    `Решение: ${coerce(decision)}\n` +
    `Источник: ${coerce(source)}\n` +
    `Ответ оператора (дословно):\n` +
    `${operatorAnswer}`
  )
}

// Атомарная запись артефакта: temp+rename — зеркало python
// write_durable_response (temp `.tmp-` в том же каталоге → rename; корень
// обязан быть объектом). Пустой/не-объект payload не пишем (fail-safe).
export function writeArtifactAtomic(dir: string, id: string, obj: Record<string, unknown>): string {
  if (!isValidResponseId(id)) throw new Error(`Invalid response_id: ${id}`)
  if (obj === null || typeof obj !== "object" || Array.isArray(obj)) throw new Error("payload must be object")
  mkdirSync(dir, { recursive: true })
  const path = join(dir, `${id}.json`)
  const tmp = `${path}.tmp-${process.pid}`
  writeFileSync(tmp, JSON.stringify(obj), "utf-8")
  renameSync(tmp, path)
  return path
}

export function readArtifactAtomic(dir: string, id: string): Record<string, unknown> | null {
  if (!isValidResponseId(id)) return null
  try {
    const text = readFileSync(join(dir, `${id}.json`), "utf-8")
    const parsed = parseArtifact(text)
    return parsed.ok ? parsed.obj : null
  } catch {
    return null
  }
}

// Читаем pending-результат цикла из storage (С4 фиксирует поле-признак
// `status:"awaiting-delivery"`; С5 после доставки помечает `delivered:true`).
export function isDeliverablePendingForm(v: unknown): v is Record<string, unknown> {
  const o = v as any
  return !!o && typeof o === "object" && o.status === "awaiting-delivery" && o.delivered !== true
}

// Таймаут ожидания ответа оператора в чате, мс (страховка; окно закрывается
// захватом/ошибкой раньше — releaseWindow в finally цикла).
const REPLY_WAIT_MAX_MS = 60 * 60_000

export type DeliveryDeps = {
  // Доставка RU-обращения в чат основной сессии (resume:false, metadata-тег
  // request). Возвращает id inbox-элемента (для логов; фильтрация — по metadata).
  deliverRequest: (sessionID: string, text: string, key: string) => Promise<{ id?: string } | null>
  // Ожидание ответа оператора (prompt-admission захват через окно ожидания).
  // requestText — текст RU-обращения (защита от самозахвата). Харнес
  // подставляет мгновенную заглушку.
  awaitReply: (sessionID: string, requestText: string, key: string) => Promise<{ answered: boolean; answer: string }>
  // Перевод вербатима оператора в EN через side-сессию (DEPS.askSide на той же
  // side-сессии цикла; при недоступности — вызывающий использует вербатим как есть).
  translateAnswer: (answer: string) => Promise<string>
  // Инжекция EN-блока возврата (session.synthetic, metadata-тег answer_en, resume
  // по умолчанию — будит агента). Возвращает id synthetic-элемента (для логов).
  injectResult: (sessionID: string, text: string, key: string) => Promise<{ id?: string } | null>
  writeArtifact: (id: string, obj: Record<string, unknown>) => void
  readArtifact: (id: string) => Record<string, unknown> | null
  // Закрытие окна ожидания (после инжекции EN-блока или на любом выходе цикла):
  // prompt-hook перестаёт тегить реплики, context-hook перестаёт подменять
  // директивой (вырезка по тегам — постоянная). key — opdKey запроса: слот
  // ответа (AWAIT_ANSWER_PREFIX+key) снимается вместе с зеркалом.
  releaseWindow: (sessionID: string, key?: string) => void
  heartbeat: () => void
}

// Один цикл доставки+перевод+возврата (architecture §3 п.6–9). НИЧЕГО не
// бросает: любая ошибка → fail-open. Возвращает итог для логов/тестов.
export async function runDeliveryCycle(
  deps: DeliveryDeps,
  mainId: string,
  key: string,
  formed: { ruText: string; gateVerdict: string; gateReasons: unknown[]; capExhausted: boolean; failOpenReason?: string; sideId?: string | null },
  log: (...p: unknown[]) => void = () => {},
): Promise<{ delivered: boolean; reason?: string; answer?: string }> {
  try {
    // 1. RU-обращение со статусом гейта — в чат (гарантированно видно).
    const deliveryText = buildDeliveryText(formed.ruText, formed.gateVerdict, formed.capExhausted, formed.failOpenReason)
    const req = await deps.deliverRequest(mainId, deliveryText, key)
    if (!req || !req.id) {
      // Обращение не доставлено — fail-open: НЕ блокируем агента; результата нет
      // (оператор не видел обращения). Окно не открывалось — release безвреден.
      log("delivery — deliverRequest не дал id (fail-open)")
      return { delivered: false, reason: "deliverRequest вернул пустой id" }
    }
    log("delivery — RU-обращение доставлено в чат, ждём ответа оператора")
    deps.heartbeat()

    // 2. Ожидание ответа оператора (окно ожидания + prompt-admission захват).
    const reply = await deps.awaitReply(mainId, deliveryText, key)
    deps.heartbeat()
    if (!reply || !reply.answered) {
      log("delivery — ожидание ответа прервано (fail-open), обращение в чате")
      return { delivered: false, reason: "ожидание ответа прервано" }
    }

    const answer = reply.answer
    const artifactId = responseIdFromKey(key)

    // 3. EN-перевод ответа (side-сессия). При сбое перевода — верbatim как есть
    //    (fail-open: модель получит дословный ответ, не тишину).
    let answerEn = answer
    try {
      const tr = await deps.translateAnswer(answer)
      if (tr && tr.trim()) answerEn = tr.trim()
      else log("delivery — перевод пуст, используем вербатим (fail-open)")
    } catch (e) {
      log("delivery — перевод не состоялся, верbatim (fail-open):", String(e))
    }
    deps.heartbeat()

    // C7: durable-артефакт ДО возврата (delivered:false). Крах между записью и
    // synthetic → replay вернёт результат (block строит replay по operatorAnswer).
    const record: Record<string, unknown> = {
      id: artifactId,
      mainId,
      requestID: req.id,
      sideId: formed.sideId ?? null,
      question: firstLine(formed.ruText),
      findings: formed.gateVerdict,
      decision: extractRecommendation(formed.ruText),
      source: formed.sideId ?? mainId,
      operatorAnswer: answer,
      operatorAnswerEn: answerEn,
      delivered: false,
      at: new Date().toISOString(),
    }
    deps.writeArtifact(artifactId, record)
    log("delivery — durable-артефакт записан (delivered:false):", artifactId)
    deps.heartbeat()

    // 4/C6: ровно ОДИН возврат — EN-блок «Результат уточнения» как synthetic
    // (не видно в чате). Формат — зеркало ядра; вербатим (дословный RU) сохраняется,
    // к нему добавляется EN-перевод (секция Решение несёт рекомендацию; перевод —
    // в секции Ответ оператора, см. buildResultBlockWithTranslation).
    const block = buildResultBlockWithTranslation(
      String(record.question),
      String(record.findings),
      String(record.decision),
      String(record.source),
      answer,
      answerEn,
    )
    const inj = await deps.injectResult(mainId, block, key)
    if (!inj || !inj.id) {
      log("delivery — injectResult не дал id (fail-open), артефакт остался pending → replay")
      return { delivered: false, reason: "injectResult вернул пустой id" }
    }
    deps.heartbeat()

    // C7: успех — помечаем доставленным (replay больше не трогает).
    const cur = deps.readArtifact(artifactId) ?? record
    cur.delivered = true
    cur.deliveredAt = new Date().toISOString()
    deps.writeArtifact(artifactId, cur)
    log("delivery — EN-результат возвращён (synthetic), артефакт delivered:true:", artifactId)
    return { delivered: true, answer }
  } catch (e) {
    const reason = String((e as any)?.stack ?? e)
    log("delivery FATAL (fail-open):", reason)
    return { delivered: false, reason }
  } finally {
    // Окно ожидания закрывается на ЛЮБОМ выходе (успех/отказ/таймаут): после
    // инжекции EN-блока директива ожидания не нужна, а незакрытое окно подменяло
    // бы реплики оператора вечно. Вырезка по тегам — постоянная, не зависит от окна.
    try {
      deps.releaseWindow(mainId, key)
    } catch (e) {
      log("delivery — releaseWindow не удался (fail-open):", String(e))
    }
  }
}

// Блок возврата с EN-переводом: базовое зеркало ядра (вербатим дословно) +
// строка «EN translation:» под ним. ТОНКОЕ дополнение к зеркалу — секции ядра
// не тронуты (синхрон buildResultBlockMirror с ядром закреплён отдельным
// тестом); перевод — дополнительная строка, не влияющая на 4 канонических секции.
export function buildResultBlockWithTranslation(
  question: string,
  findings: string,
  decision: string,
  source: string,
  operatorAnswer: string,
  answerEn: string,
): string {
  const base = buildResultBlockMirror(question, findings, decision, source, operatorAnswer)
  const en = String(answerEn ?? "").trim()
  if (!en || en === String(operatorAnswer ?? "").trim()) return base
  return `${base}\n\nEN translation of operator answer:\n${answerEn}`
}

// Первая содержательная строка RU-обращения — краткий «Вопрос» блока результата.
export function firstLine(text: string): string {
  for (const line of (text || "").split(/\r?\n/)) {
    const s = line.trim()
    if (s && !s.startsWith("[ПЛАГИН]") && !s.startsWith("Статус гейта")) return s.slice(0, 200)
  }
  return (text || "").trim().slice(0, 200)
}

// Реальные ctx-зависимости доставки (формы API — подтверждены бинарником V2 и
// docs): session.prompt→Session.Inbox.User{id}; session.inbox.enqueued событие;
// session.synthetic→Session.Inbox.Synthetic{id}; prompt-hook НЕ проходит для
// synthetic (синтетика не самозахватывается).
export function makeDeliveryCtxDeps(
  ctx: any,
  base: string,
  sideAsk: ((promptText: string) => Promise<string>) | undefined,
  replyWaitMs = REPLY_WAIT_MAX_MS,
  heartbeat: () => void = () => {},
  log: (...p: unknown[]) => void = () => {},
): DeliveryDeps {
  return {
    async deliverRequest(sessionID, text, key) {
      try {
        const r = await ctx.session.prompt({
          sessionID,
          text,
          resume: false,
          metadata: { operator_dialog: OPD_TAG_REQUEST, opdKey: key },
        })
        const id = r?.id ?? r?.data?.id ?? r?.messageID ?? r?.data?.messageID
        if (!id) log("delivery — DRILL prompt-ответ без id:", safeJson(r))
        return { id }
      } catch (e) {
        log("delivery — DRILL prompt исключение:", String((e as any)?.stack ?? e))
        return null
      }
    },
    async awaitReply(sessionID, requestText, key) {
      // Захват (а) через prompt-admission: окно ожидания резолвится в
      // handlePromptAdmission (плагинский prompt-hook тегит реплику оператора).
      // Таймер-страховка: по истечении replyWaitMs выходим unanswered (fail-open:
      // обращение осталось в чате). Окно НЕ закрываем при ответе — releaseWindow
      // вызовёт цикл после инжекции EN-блока (wake race: директива нужна, пока
      // перевод не готов).
      return await new Promise<{ answered: boolean; answer: string }>((resolve) => {
        let settled = false
        const clearAllRef: { fn?: () => void } = {}
        const win: AwaitWindow = {
          key,
          requestText,
          resolve: (answer: string) => {
            if (settled) return
            settled = true
            clearAllRef.fn?.()
            resolve({ answered: answer !== "", answer })
          },
        }
        const timer = setTimeout(() => {
          const stillMine = getAwaitWindow(sessionID) === win
          closeAwaitWindow(sessionID, win)
          // Таймаут-страховка: закрываем и durable-зеркало (и слот ответа) —
          // иначе запись «вечного ожидания» вешала бы prompt-hook'и всех
          // экземпляров. Identity-check: старое окно не снимает зеркало
          // нового цикла той же сессии.
          if (stillMine) {
            void (async () => {
              try {
                await ctx.storage.remove(AWAIT_MIRROR_PREFIX + sessionID)
              } catch {
                /* fail-open */
              }
              try {
                await ctx.storage.remove(AWAIT_ANSWER_PREFIX + key)
              } catch {
                /* fail-open */
              }
            })()
          }
          if (settled) return
          settled = true
          clearAllRef.fn?.()
          resolve({ answered: false, answer: "" })
        }, replyWaitMs)
        // Пока ждём оператора (до replyWaitMs), lock не должен выглядеть
        // зависшим (STALE_LOCK_MS) — периодический heartbeat.
        const beat = setInterval(() => {
          try {
            heartbeat()
          } catch {
            /* fail-open */
          }
        }, 30_000)
        clearAllRef.fn = () => {
          clearTimeout(timer)
          clearInterval(beat)
        }
        openAwaitWindow(sessionID, win)
        ;(async () => {
          try {
            await ctx.storage.set("operator_dialog:awaiting", {
              sessionID,
              at: new Date().toISOString(),
            })
          } catch (e) {
            log("awaitReply — storage-маркер окна не записан (fail-open):", String(e))
          }
          // Инцидент 2026-12-10: окно ожидания было in-memory только в процессе
          // доставки; prompt-hook реплики оператора живёт в ДРУГОМ экземпляре
          // (Map не синхронизирован) → ответ «1» не захвачен, модель получила
          // голый текст. Зеркало durable (mirror-фикс 94f6dd9): prompt-hook
          // любого экземпляра видит окно по sessionID и тегит ответ.
          try {
            await ctx.storage.set(AWAIT_MIRROR_PREFIX + sessionID, {
              key,
              requestText,
              at: new Date().toISOString(),
            })
          } catch (e) {
            log("awaitReply — durable-зеркало окна не записано (fail-open):", String(e))
          }
        })()
        // Poller слота ответа: реплику мог захватить prompt-hook ДРУГОГО
        // экземпляра (on-disk ответ в AWAIT_ANSWER_PREFIX+key, тег на message),
        // а in-memory окно здесь резолвится только своим hook'ом. Читаем слот
        // вместе с heartbeat-циклом (30с) — латентность ≤30с, acceptable для
        // «оператор ответил».
        const pollSlot = setInterval(async () => {
          try {
            const slot = await ctx.storage.get(AWAIT_ANSWER_PREFIX + key)
            if (
              slot &&
              typeof (slot as any).answer === "string" &&
              (slot as any).answer !== ""
            ) {
              win.resolve((slot as any).answer)
            }
          } catch {
            /* fail-open */
          }
        }, 30_000)
        const prevClear = clearAllRef.fn
        clearAllRef.fn = () => {
          clearInterval(pollSlot)
          prevClear?.()
        }
      })
    },
    releaseWindow(sessionID, key) {
      closeAwaitWindow(sessionID)
      ;(async () => {
        try {
          await ctx.storage.remove("operator_dialog:awaiting")
        } catch {
          /* fail-open */
        }
        try {
          await ctx.storage.remove(AWAIT_MIRROR_PREFIX + sessionID)
        } catch {
          /* fail-open */
        }
        if (key) {
          try {
            await ctx.storage.remove(AWAIT_ANSWER_PREFIX + key)
          } catch {
            /* fail-open */
          }
        }
      })()
    },
    async translateAnswer(answer) {
      if (!sideAsk) return answer
      return sideAsk(buildAnswerTranslatePrompt(answer))
    },
    async injectResult(sessionID, text, key) {
      try {
        const r = await ctx.session.synthetic({
          sessionID,
          text,
          metadata: { operator_dialog: OPD_TAG_ANSWER_EN, opdKey: key },
        })
        return { id: r?.id ?? r?.data?.id }
      } catch {
        return null
      }
    },
    writeArtifact(id, obj) {
      writeArtifactAtomic(responsesDirFor(base), id, obj)
    },
    readArtifact(id) {
      return readArtifactAtomic(responsesDirFor(base), id)
    },
    heartbeat,
  }
}

// ── Изоляция контекста (С5-ревизия): окна ожидания + хуки admissions/context ──// Два механизма на V2 session-хуках (docs «Model requests» / «Prompt admission»):
//
//  • prompt-hook: на операторскую реплику в АКТИВНОМ окне ожидания навешивается
//    metadata-тег operator_dialog:"answer" (метаданные доезжают до message и
//    видит их context-hook; модели metadata не видна) и резолвится ожидание
//    доставки — захват (а): первая реплика оператора в окне = ответ.
//    Собственное RU-обращение плагина защищено от самозахвата совпадением
//    текста (requestText) и уже выставленным тегом.
//  • context/compaction-hook: перед каждым model call вырезает из mutable
//    draft'а служебные RU-сообщения (теги request/answer), оставляя EN-synthetic.
//    Пока окно активно (wake race: реплика оператора будит агента ДО готовности
//    EN-перевода), ответ с тегом answer подменяется директивой ожидания — модель
//    не действует по RU-реплике и не видит её содержимое.
//
// Окна — in-memory в процессе доставки + durable-зеркало в ctx.storage
// (AWAIT_MIRROR_PREFIX + sessionID, mirror-фикс инцидента 2026-12-10):
// prompt-hook реплики оператора может обслужить ДРУГОЙ экземпляр плагина
// (локации × загрузки, три boot-экземпляра на один процесс) — его in-memory
// Map пуст, и без зеркала ответ оператора теряется (модель получает голый
// текст). Зеркало переживает крах: boot-reconcile честно сообщает в сессию о
// прерванном цикле (fail-open видимый) и снимает маркер.

export type AwaitWindow = {
  key: string
  requestText: string
  resolve: (answer: string) => void
}

const awaitingWindows = new Map<string, AwaitWindow>()

// Durable-зеркало окна ожидания (инцидент 2026-12-10): ключ per-sessionID —
// зеркало-фикс opt-out (94f6dd9) распространён на окно захвата ответа.
// Записывается в awaitReply при открытии, снимается в releaseWindow/таймауте;
// читается prompt-hook'ом ЛЮБОГО экземпляра, когда in-memory окно пусто.
export const AWAIT_MIRROR_PREFIX = "operator_dialog:await-mirror:"
// Слот ответа оператора (перехват между экземплярами): ключ = opdKey запроса.
// Захватывающий экземпляр пишет ответ сюда; доставляющий — poller'ом забирает.
export const AWAIT_ANSWER_PREFIX = "operator_dialog:await-answer:"

// Чтение durable-зеркала окна по sessionID (инцидент 2026-12-10): источник для
// prompt-hook'а экземпляра, который НЕ доставлял обращение. Null при отсутствии
// или битой записи (fail-open).
export async function readAwaitMirror(ctx: any, sessionID: string): Promise<{ key: string; requestText: string } | null> {
  try {
    const m = await ctx.storage.get(AWAIT_MIRROR_PREFIX + sessionID)
    if (
      m &&
      typeof (m as any).key === "string" &&
      typeof (m as any).requestText === "string"
    )
      return { key: (m as any).key, requestText: (m as any).requestText }
    return null
  } catch {
    return null
  }
}

export function openAwaitWindow(sessionID: string, win: AwaitWindow): void {
  awaitingWindows.set(sessionID, win)
}

// Закрытие с проверкой идентичности: таймер старого окна не должен закрыть
// новое окно той же сессии (последовательные циклы).
export function closeAwaitWindow(sessionID: string, win?: AwaitWindow): void {
  const cur = awaitingWindows.get(sessionID)
  if (!cur) return
  if (win && cur !== win) return
  awaitingWindows.delete(sessionID)
}

export function getAwaitWindow(sessionID: string): AwaitWindow | undefined {
  return awaitingWindows.get(sessionID)
}

// Обработчик prompt-hook (prompt admission). ONLY для оператора: чужие тегы
// не перетираем; own-обращение (совпавший текст) тегим request; иная реплика в
// активном окне — answer + захват. Fail-open: любая ошибка — только лог.
export async function handlePromptAdmission(
  event: any,
  log: (...p: unknown[]) => void = () => {},
  // С11: guard стоп-слова требует base (durable-файл) и ctx (зеркало storage
  // + видимое подтверждение). Без них guard пропускается (harness-совместимость).
  opts?: { base?: string; ctx?: any },
): Promise<boolean> {
  try {
    const sessionID = event?.sessionID
    if (typeof sessionID !== "string" || !sessionID) return false
    const md = (event?.metadata ?? {}) as Record<string, unknown>
    if (typeof md.operator_dialog === "string") return false // уже служебное (наше)
    // С11 prompt-admission guard (D6): реплика-стоп-слово захватывается ДО
    // окна ожидания и ДО interrupt-пути — точное совпадение в начале реплики;
    // текст модели репликой не является (hook только prompt-admission), поэтому
    // ложных срабатываний от модели нет. Захваченная реплика метится тегом
    // stop_word → context-hook вырезает её из draft (модель не видит ввод).
    const ptext = typeof event?.prompt?.text === "string" ? event.prompt.text : ""
    if (opts?.base && isStopWordCommand(ptext)) {
      event.metadata = { ...md, operator_dialog: OPD_TAG_STOPWORD }
      const key = chainSessionKey(sessionID)
      if (opts.ctx) {
        try {
          await writeOptOut(opts.base, key, { at: new Date().toISOString(), text: ptext.slice(0, 200) }, (k, v) =>
            opts.ctx.storage.set(k, v),
          )
        } catch (e) {
          log("stop-word — durable-запись не удалась (fail-open):", String(e))
        }
        try {
          await opts.ctx.storage.set(autocontinueAbortKey(key), {
            at: new Date().toISOString(),
            text: "opt-out by stop word",
          })
        } catch (e) {
          log("stop-word — abort серии не записан (fail-open):", String(e))
        }
        // Видимое подтверждение оператору: prompt resume:false (канал C5 —
        // видно в чате, модель не будится; реплика с тегом consent вырезается
        // из model draft).
        try {
          await opts.ctx.session.prompt({
            sessionID,
            text:
              "[ПЛАГИН] Секретарь отключён для этой сессии. Реплика «" +
              ptext.slice(0, 40) +
              "» не передана модели.",
            resume: false,
            metadata: { operator_dialog: OPD_TAG_CONSENT },
          })
        } catch (e) {
          log("stop-word — подтверждение не доставлено (fail-open):", String(e))
        }
      }
      log("stop-word — секретарь отключён для сессии (opt-out):", key)
      return true
    }
    let win = getAwaitWindow(sessionID)
    let mirror = null as { key: string; requestText: string } | null
    // Инцидент 2026-12-10: окно доставки живёт in-memory в процессе-доставщике,
    // а prompt-hook может обслужить реплику в ДРУГОМ экземпляре (Map не
    // синхронизирован). Читаем durable-зеркало: ключ+requestText для тега и
    // самозахвата, ответ — в слот, который poller доставляющего экземпляра
    // забирает. Без ctx (harness-режим) — как раньше, только in-memory.
    if (!win && opts?.ctx) {
      mirror = await readAwaitMirror(opts.ctx, sessionID)
    }
    const text = typeof event?.prompt?.text === "string" ? event.prompt.text : ""
    if (!text) return false
    if (win) {
      if (text === win.requestText) {
        // Страховка от самозахвата: prompt-API metadata мог не доехать до draft —
        // перетегиваем наше обращение явно (тот же тег, что в API-параметре).
        event.metadata = { ...md, operator_dialog: OPD_TAG_REQUEST, opdKey: win.key }
        return false
      }
      event.metadata = { ...md, operator_dialog: OPD_TAG_ANSWER, opdKey: win.key }
      log("prompt-hook — ответ оператора захвачен, key=", win.key)
      win.resolve(text)
      return false
    }
    if (mirror) {
      if (text === mirror.requestText) {
        event.metadata = { ...md, operator_dialog: OPD_TAG_REQUEST, opdKey: mirror.key }
        return false
      }
      event.metadata = { ...md, operator_dialog: OPD_TAG_ANSWER, opdKey: mirror.key }
      log("prompt-hook — ответ оператора захвачен через зеркало, key=", mirror.key)
      if (opts?.ctx) {
        try {
          await opts.ctx.storage.set(AWAIT_ANSWER_PREFIX + mirror.key, {
            answer: text,
            at: new Date().toISOString(),
          })
        } catch (e) {
          log("prompt-hook — слот ответа не записан (poller не подхватит):", String(e))
        }
      }
      return false
    }
    return false
  } catch (e) {
    log("prompt-hook FATAL (fail-open):", String((e as any)?.stack ?? e))
    return false
  }
}

// Директива-заглушка на время wake race (реплика оператора уже в контексте,
// EN-перевод ещё не готов). Модель не должна реагировать на RU-реплику.
export const WAIT_DIRECTIVE =
  "[ПЛАГИН] Ответ оператора получен и переводится. Это сообщение — служебная " +
  "заглушка вместо реплики оператора: НЕ действуй по нему и не продолжай " +
  "работу — продолжение придёт блоком «[ПЛАГИН] Результат уточнения»."

// Подмена текстовых частей сообщения текстом directive (mutable draft).
// content: массив частей (text-части заменяются первой directive, прочие
// text-части очищаются) | строка. Не-распознанный формат → false (fail-open:
// сообщение останется как есть — деградация видимая, не тихая).
export function replaceMessageText(msg: any, directive: string): boolean {
  if (!msg || typeof msg !== "object") return false
  try {
    if (typeof msg.content === "string") {
      msg.content = directive
      return true
    }
    if (Array.isArray(msg.content)) {
      const rest = msg.content.filter((p: any) => !(p && p.type === "text"))
      msg.content.length = 0
      msg.content.push({ type: "text", text: directive }, ...rest)
      return true
    }
    return false
  } catch {
    return false
  }
}

// Обработчик context/compaction-hook. Мутом draft'а на месте (event.messages):
//  1) активное окно + тег answer → подмена директивой ожидания;
//  2) тег request/answer → вырезание из draft (историю не трогаем — оператор
//     видит обе реплики в чате; EN-synthetic остаётся).
// Окно может жить в durable-зеркале (инцидент 2026-12-10): при пустом in-memory
// окне читаем зеркало через ctx — подмена wake-race директивой нужна на любом
// экземпляре, иначе модель отреагирует на RU-реплику сама.
// Fail-open: ошибка — только лог, вызов модели идёт с исходным draft'ом.
export async function handleContextDraft(
  event: any,
  log: (...p: unknown[]) => void = () => {},
  ctx?: any,
): Promise<void> {
  try {
    const msgs = event?.messages
    if (!Array.isArray(msgs)) return
    const sessionID = event?.sessionID
    let win = typeof sessionID === "string" ? getAwaitWindow(sessionID) : undefined
    if (!win && typeof sessionID === "string" && ctx) {
      const mirror = await readAwaitMirror(ctx, sessionID)
      if (mirror) win = { key: mirror.key, requestText: mirror.requestText, resolve: () => {} }
    }
    for (const m of msgs) {
      if (win && opdTag(m) === OPD_TAG_ANSWER) {
        if (replaceMessageText(m, WAIT_DIRECTIVE)) {
          log("context-hook — ответ оператора подменён директивой ожидания")
        } else {
          log("context-hook — подмена невозможна (формат content), fail-open")
        }
      }
    }
    const kept = msgs.filter((m) => !isModelHiddenMessage(m))
    if (kept.length !== msgs.length) {
      log("context-hook — вырезано из draft:", msgs.length - kept.length, "служ. сообщ.")
      msgs.length = 0
      for (const m of kept) msgs.push(m)
    }
  } catch (e) {
    log("context-hook FATAL (fail-open):", String((e as any)?.stack ?? e))
  }
}

// Boot-reconcile: прерванный крахом цикл оставлял маркер окна в storage. Честно
// сообщаем в основную сессию (fail-open видимый — никогда не молчим), что цикл
// прерван и обращение, возможно, ждёт ответа, и снимаем маркер (иначе хук
// подменял бы директивой реплики оператора в сессии навсегда). Возвращает true
// если маркер был и обработан.
export async function reconcileAwaitingMarker(
  ctx: any,
  log: (...p: unknown[]) => void = () => {},
): Promise<boolean> {
  try {
    const marker = await ctx.storage.get("operator_dialog:awaiting")
    if (!marker || typeof (marker as any).sessionID !== "string") return false
    const sessionID = (marker as any).sessionID as string
    log("reconcile — обнаружен прерванный цикл ожидания, сессия:", sessionID)
    // Синтетик с тегом answer_en: виден модели (чтобы та не ждала вечно),
    // не вырезается фильтром (не RU-служебное). resume:false — не будим агента
    // сами (информационно).
    try {
      await ctx.session.synthetic({
        sessionID,
        text:
          "[ПЛАГИН] СБОЙ: цикл операторского диалога прерван перезапуском " +
          "сервера. Если обращение к оператору осталось без ответа — повторите " +
          "запрос (маркер ожидания снят).",
        resume: false,
        metadata: { operator_dialog: OPD_TAG_ANSWER_EN, opdKey: "reconcile" },
      })
    } catch (e) {
      log("reconcile — synthetic-уведомление не доставлено (fail-open):", String(e))
    }
    await ctx.storage.remove("operator_dialog:awaiting")
    // Зеркало окна (инцидент 2026-12-10): снимаем и его — иначе prompt-hook
    // всех экземпляров вечно считал бы окно активным.
    try {
      await ctx.storage.remove(AWAIT_MIRROR_PREFIX + sessionID)
    } catch {
      /* fail-open */
    }
    log("reconcile — маркер ожидания снят:", sessionID)
    return true
  } catch (e) {
    log("reconcile FATAL (fail-open):", String((e as any)?.stack ?? e))
    return false
  }
}

// ── Точка входа плагина ───────────────────────────────────────────────────────

export default Plugin.define({
  id: "operator-dialog",
  async setup(ctx: any) {
    const base = baseDir(ctx)
    // С11 (D8): ротация plugin.log >1МБ temp+rename ДО первой записи boot-лога.
    const log = makeLogger(base)
    rotateLogIfNeeded(base, log)
    setDecisionBaseDir(base) // С9: durable decision trace пишется под base плагина
    try {
      mkdirSync(responsesDirFor(base), { recursive: true })
      // С11 boot-состояние: восстановление durable-флагов (opt-out per D6 —
      // источник истины `.opd-optout/`; consent per-session реестр) и полный
      // сброс in-memory-трекинга (D7 — reconcile обязан читать durable-реестр,
      // а не фантомные окна прошлого процесса).
      resetConsentDisclosed()
      loadConsentedFlags(base)
      loadOptOutFlags(base)
      resetChainTracking()
      log("boot", "pid=", process.pid, "base=", base)

      // С5-ревизия — хуки изоляции (регистрируются ДО boot-lock и до раннего
      // return: вырезание RU и тегирование оператора обязаны работать на любом
      // экземпляре сервера, даже пассивном). Fail-open: ошибки внутри обработчиков
      // глотаются самими обработчиками; ошибка регистрации — только лог.
      try {
        await ctx.session.hook("prompt", (event: any) =>
          (async () => {
            const stopped = await handlePromptAdmission(event, log, { base, ctx })
            // С9 interrupt-and-serve: если диалог-окно не забрало реплику
            // (тег не выставлен) и цепочка автопродолжения жива — обрыв серии.
            // С11: захваченное стоп-слово (stopped) уже само выставило abort.
            if (!stopped && typeof (event?.metadata ?? {})?.operator_dialog !== "string") {
              await handleAutocontinueInterrupt(
                event,
                (k) => ctx.storage.get(k),
                (k, v) => ctx.storage.set(k, v),
                log,
              )
            }
          })())
        await ctx.session.hook("context", (event: any) => handleContextDraft(event, log, ctx))
        await ctx.session.hook("compaction", (event: any) => handleContextDraft(event, log, ctx))
        log("boot — хуки изоляции зарегистрированы (prompt/context/compaction)")
      } catch (e) {
        log("boot — хуки изоляции не зарегистрированы (fail-open):", String((e as any)?.stack ?? e))
      }

      // A3 (v2.1): обработчик цикла и детектор регистрируются ВСЕГДА —
      // независимо от результата boot-lock. Ранний return на «lock занят»
      // делал плагин в процессе молчиво мёртвым до следующего рестарта
      // (находка 4 live 2026-12-10: 09:49).
      // C3/C4 — обработчик цикла (С4): подменяет no-op хук детектора реальной
      // машиной формирования. Хук вызывается из processEvent на детекте.
      setCycleHandler(makeCycleHandler(ctx, base, log))
      // C1/C2 — детектор (С3): read-loop подписки на финалы хода. Ошибки внутри
      // processEvent проглатываются (fail-open). Контроллер храним на ctx-обёртке,
      // чтобы не было утечки при перезапуске.
      try {
        startDetector(ctx, log)
        log("boot — детектор запущен")
      } catch (e) {
        log("boot — детектор не стартовал (fail-open):", String((e as any)?.stack ?? e))
      }

      // Boot-lock (replay/reconcile) — отдельная секция. Сетку не держим: при
      // занятом lock-е retry 3×2с (STALE_LOCK_MS=120с — чужой boot-цикл короче);
      // если не удалось — replay пропускаем (его сделает держащий), детектор уже жив.
      let lock = tryAcquireLock(base)
      for (let i = 0; i < 3 && !lock.acquired; i++) {
        log("boot — lock занят, retry", i + 1, "из 3:", lock.reason)
        await new Promise((r) => setTimeout(r, 2000))
        lock = tryAcquireLock(base)
      }
      if (!lock.acquired) {
        log("boot — lock занят после retry, пропускаю replay (детектор жив):", lock.reason)
        return
      }
      try {
        await ensureState(ctx, log)
        // RECONCILE ДО replay: синтетик-уведомление о прерванном цикле
        // (resume:false) блокирует ход агента — replay-возврат (resume по
        // умолчанию) становится его продолжением. Иначе replay разбудил бы
        // агента, а уведомление догнало бы уже новый финал.
        // С11 (D7): типизированный реестр — именованные reconcile-строки по
        // unfinished decision-trace (на какой стадии оборвалась цепочка) +
        // снятие awaiting-маркера (прежний С5-путь) как подшаг.
        const rec = await runBootReconcile(ctx, log, {
          base,
          clearAwaiting: async () => {
            const r = await reconcileAwaitingMarker(ctx, log)
            return r
          },
        })
        log("boot — reconcile реестра: найдено", rec.found, "уведомлено", rec.handled)
        const n = replayPendingArtifacts(base, log, async (sessionID, text) => {
          await ctx.session.prompt({ sessionID, text })
        })
        log("boot — replay завершён, возвращено необработанных артефактов:", n)
      } finally {
        releaseLock(base)
      }
    } catch (e) {
      // Fail-open: никогда не блокируем загрузку/агента.
      log("boot FATAL (fail-open):", String((e as any)?.stack ?? e))
    }
  },
})
