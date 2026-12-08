import { Plugin } from "@opencode/plugin"
import { appendFileSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync, existsSync, statSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { spawnSync } from "node:child_process"

// operator_dialog — плагин операторского диалога (В2, архитектура
// sessions/sess-v3-opplugin-council/architecture.md, консенсус
// sess-v3-opplugin-council D1–D4). С2 = TS-КАРКАС: загрузка, tmpdir-лог,
// state на ctx.storage, lock-файл и replay необработанных durable-артефактов
// на boot. Детектор (С3), цикл формирования (С4) и доставка form (С5)
// наращиваются поверх этого каркаса отдельными ступенями.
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

// ── Согласованные с tools/operator_dialog_core.py константы (не менять врозь) ──
const TMP_ROOT_NAME = "opencode-operator-dialog" // tmpdir/opencode-operator-dialog
const RESPONSES_SUBDIR = "responses"
const LOG_FILE = "plugin.log"
const LOCK_DIR = "lock"
const LOCK_HEARTBEAT = "started"
// Идентичен Python _RESPONSE_ID_RE = ^[A-Za-z0-9._-]+$
const RESPONSE_ID_RE = /^[A-Za-z0-9._-]+$/
// Lock старше этого возраста считается зависшим и перехватывается (единицы — мс).
const STALE_LOCK_MS = 120_000

// ── Чистые хелперы (экспортированы для оркестраторских контракт-проверок) ─────

export function baseDir(): string {
  return join(tmpdir(), TMP_ROOT_NAME)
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
export function buildDedupeKey(sessionId: string, turnId: string | undefined, finalText: string): string {
  const basis = `${sessionId}|${turnId ?? ""}|${finalText}`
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
      return { acquired: true, path }
    } catch (e) {
      return { acquired: false, path, reason: String(e) }
    }
  }
  let r = attempt()
  if (r.acquired) return r
  // Перехват зависшего lock.
  const hb = join(path, LOCK_HEARTBEAT)
  try {
    if (existsSync(hb)) {
      const age = Date.now() - Number(readFileSync(hb, "utf-8"))
      if (Number.isFinite(age) && age > STALE_LOCK_MS) {
        rmSync(path, { recursive: true, force: true })
        r = attempt()
      }
    }
  } catch {
    /* fail-open: не смогли оценить возраст — оставляем как занято */
  }
  return r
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
//    ответил» и доставкой в основную сессию). С5 подключит фактическую доставку;
//    С2 фиксирует находку и помечает обработанные. ─────────────────────────────

export function replayPendingArtifacts(base: string, log: (...p: unknown[]) => void): number {
  const pending = readPendingArtifacts(base)
  for (const p of pending) {
    if (p.error) {
      log("replay-skip", p.id, p.error)
      continue
    }
    // TODO(С5): доставить p.obj в основную сессию (prompt «Результат уточнения»),
    // затем поставить delivered:true через Python-ядро. С2 только находит.
    log("replay-pending", p.id, safeJson(p.obj))
  }
  return pending.length
}

// ── C1/C2 — детектор (С3): подписка на финалы хода основной сессии ───────────
// Ловит `session.execution.succeeded`, фильтрует side-сессии плагина, читает
// финальную ассистентскую реплику и по маркеру (зеркало parse_marker) открывает
// цикл обращения. С3 фиксирует детект (лог + storage-запись + счётчик циклов);
// тело цикла (обращение к оператору) подключает С4 через setCycleHandler.

// Hook С4: вызывается на подтверждённом детекте {sessionID, key, finalText}.
// По умолчанию no-op (С3). setCycleHandler позволяет подменить и в тестах.
type CycleHandler = (info: { sessionID: string; key: string; finalText: string; log: (...p: unknown[]) => void }) => Promise<void> | void
let cycleHandler: CycleHandler = async () => {}

export function setCycleHandler(fn: CycleHandler): void {
  cycleHandler = fn
}

// Сколько сырых payload-дампов события писать в log (риск №1 архитектуры —
// точная форма session.execution.succeeded уточняется по этим дампам).
const PAYLOAD_DUMP_CAP = 20

// Обрабатывает ОДНО событие подписки. Возвращает true, если детект подтверждён
// и цикл открыт (handler вызван). Все ошибки проглатываются (fail-open).
export async function processEvent(
  ctx: any,
  ev: unknown,
  seen: Set<string>,
  log: (...p: unknown[]) => void,
  dumpBudget = { left: PAYLOAD_DUMP_CAP },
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
    // Финальный текст: форма в событии или дотягиваем context'ом (факт зондов:
    // устойчивое чтение — по finish:"stop" после wait).
    let finalText: string | undefined
    if (typeof (ev as any)?.data?.text === "string") {
      finalText = (ev as any).data.text
    } else {
      try {
        const msgs = await ctx.session.context({ sessionID })
        finalText = lastAssistantText(msgs)
      } catch (e) {
        log("detect — session.context не дал текст (fail-open):", String(e))
        return false
      }
    }
    if (!finalText || !parseMarker(finalText)) return false
    const turnId = (ev as any)?.data?.turnID ?? (ev as any)?.data?.messageID
    const key = buildDedupeKey(sessionID, typeof turnId === "string" ? turnId : undefined, finalText)
    if (!shouldProcess(seen, key)) {
      log("detect — дедуп (ключ уже виден):", key)
      return false
    }
    log("detect — МАРКЕР ПОДТВЕРЖДЁН:", sessionID, "key=", key)
    // Счётчик циклов (state, прецедент W-D5) — детект открывает цикл.
    try {
      const cur = await ctx.storage.get("operator_dialog:cycle")
      const next = (typeof cur === "number" ? cur : 0) + 1
      await ctx.storage.set("operator_dialog:cycle", next)
      await ctx.storage.set(`operator_dialog:trigger:${key}`, {
        sessionID,
        at: new Date().toISOString(),
      })
    } catch (e) {
      log("detect — storage-ошибка фиксации (fail-open):", String(e))
    }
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
export function startDetector(
  ctx: any,
  log: (...p: unknown[]) => void,
): { controller: AbortController; seen: Set<string>; done: Promise<void> } {
  const controller = new AbortController()
  const seen = new Set<string>()
  const dumpBudget = { left: PAYLOAD_DUMP_CAP }
  const done = (async () => {
    try {
      for await (const ev of ctx.event.subscribe({ signal: controller.signal })) {
        await processEvent(ctx, ev, seen, log, dumpBudget)
      }
    } catch (e) {
      // Закрытие подписки — нормально; иная ошибка — fail-open в лог.
      log("detect — подписка закрыта/ошибка:", String(e))
    }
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
export const CHEAP_MODEL = { providerID: "neuraldeep", id: "qwen3.6-35b-a3b-noreason" }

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

// Реальный запуск question_gate.py --json (stdin→stdout). Путь к репо —
// от корня workspace плагина. Ошибка запуска/таймаут → code:null (НЕ ВЫПОЛЯЛСЯ).
export function makeRealGateRunner(repoRoot: string): Deps["runGate"] {
  return async (input) => {
    try {
      const r = spawnSync("python3", [join(repoRoot, "tools", "question_gate.py"), "--json"], {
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
      const baseArgs = { title, parentID, location: { directory } }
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
    const lock = tryAcquireLock(base)
    if (!lock.acquired) {
      log("cycle — lock занят (другая гонка), пропускаю:", info.key)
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
      // Фиксация результата в storage (С5 заберёт для доставки form).
      try {
        await ctx.storage.set(`operator_dialog:pending-form:${info.key}`, {
          mainId: info.sessionID,
          ruText: res.ruText,
          gateVerdict: res.gateVerdict,
          gateReasons: res.gateReasons,
          capExhausted: res.capExhausted,
          sideId: res.sideId,
          status: "awaiting-delivery",
          at: new Date().toISOString(),
        })
        log("cycle — результат зафиксирован, ожидает доставки (С5):", info.key)
      } catch (e) {
        log("cycle — storage-ошибка фиксации (fail-open):", String(e))
      }
    } finally {
      releaseLock(base)
    }
  }
}

// ── Точка входа плагина ───────────────────────────────────────────────────────

export default Plugin.define({
  id: "operator-dialog",
  async setup(ctx: any) {
    const base = baseDir()
    const log = makeLogger(base)
    try {
      mkdirSync(responsesDirFor(base), { recursive: true })
      log("boot", "pid=", process.pid, "base=", base)

      const lock = tryAcquireLock(base)
      if (!lock.acquired) {
        // Другой экземпляр держит lock — replay пропускаем (он его же сделает).
        log("boot — lock занят, пропускаю replay:", lock.reason)
        return
      }
      try {
        await ensureState(ctx, log)
        const n = replayPendingArtifacts(base, log)
        log("boot — replay завершён, необработанных артефактов:", n)
      } finally {
        releaseLock(base)
      }
      // C3/C4 — обработчик цикла (С4): подменяет no-op хук детектора реальной
      // машиной формирования. Хук вызывается из processEvent на детекте.
      setCycleHandler(makeCycleHandler(ctx, base, log))
      // C1/C2 — детектор (С3): read-loop подписки на финалы хода. Запускается
      // после boot-replay; ошибки внутри processEvent проглатываются (fail-open).
      // Контроллер храним на ctx-обёртке, чтобы не было утечки при перезапуске.
      try {
        startDetector(ctx, log)
        log("boot — детектор запущен")
      } catch (e) {
        log("boot — детектор не стартовал (fail-open):", String((e as any)?.stack ?? e))
      }
    } catch (e) {
      // Fail-open: никогда не блокируем загрузку/агента.
      log("boot FATAL (fail-open):", String((e as any)?.stack ?? e))
    }
  },
})
