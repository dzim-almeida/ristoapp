import { addDecimal, compareDecimal, formatDecimal, multiplyDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from './constants'
import type { AnyLot, AnyLotListItem, DayPeriod, Lot, LotListItem, LotStatus, Period, PeriodPreset, Unit } from './types'

/** "0.750" + "kg" → "0,75 kg"; "15.000" + "l" → "15 L" (no trailing zeros, V8). */
export function formatQuantity(value: string, unit: Unit): string {
  return `${formatDecimal(value)} ${UNIT_LABELS[unit]}`
}

const HOUR_MS = 3_600_000
const DAY_MS = 24 * HOUR_MS

/** How long a pending order has been open (decision 18), relative to the viewer's clock (D5). */
export function openedFor(createdAt: string, now: Date): string {
  const elapsed = now.getTime() - new Date(createdAt).getTime()
  if (elapsed < HOUR_MS) return 'aberta agora'
  if (elapsed < DAY_MS) return `aberta há ${Math.floor(elapsed / HOUR_MS)} h`
  const days = Math.floor(elapsed / DAY_MS)
  return days === 1 ? 'aberta há 1 dia' : `aberta há ${days} dias`
}

/** Today in the browser's time zone (F13): 29/10 15:00 → 29/10 00:00 to 30/10 00:00, as ISO UTC. */
export function dayPeriod(now: Date): DayPeriod {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  const end = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1)
  return { dayFrom: start.toISOString(), dayTo: end.toISOString() }
}

const addDays = (date: Date, days: number) => new Date(date.getFullYear(), date.getMonth(), date.getDate() + days)
/** "2026-10-01" → 00:00 of that day in the browser's time zone. */
function localDay(value: string): Date {
  const [year = 0, month = 1, day = 1] = value.split('-').map(Number)
  return new Date(year, month - 1, day)
}

/**
 * Instants of the opening period in the browser's time zone, end exclusive; null for "todos".
 * Copy of the movements' periodRange (features do not import each other).
 */
export function periodRange(
  preset: PeriodPreset,
  now: Date,
  custom: { from: string | null; to: string | null } = { from: null, to: null },
): Period | null {
  if (preset === 'todos') return null
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  let from = today
  let to = addDays(today, 1)
  if (preset === '7-dias') from = addDays(today, -6)
  else if (preset === 'mes') from = new Date(today.getFullYear(), today.getMonth(), 1)
  else if (preset === 'personalizado' && custom.from && custom.to) {
    from = localDay(custom.from)
    to = addDays(localDay(custom.to), 1)
  }
  return { createdFrom: from.toISOString(), createdTo: to.toISOString() }
}

/** Today as "YYYY-MM-DD" in the browser's time zone (the last day of the calendar). */
export function todayText(now: Date): string {
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

const DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

/**
 * "2026-10-08T17:00:37Z" → "08/10/2026 14:00", in the browser's time zone. Third copy (inventory,
 * movements): features do not import each other; unify in shared/ (Transactions 05 D5).
 */
export function formatDateTime(iso: string): string {
  return DATE_TIME.format(new Date(iso)).replace(',', '')
}

/**
 * Yield variance against the planned volume, rounded to 2 places before any comparison (Production
 * 06 D2): 12 of 15 → "-20.00" (never "-20.000000000000004"). Display only; the API records its own.
 */
export function yieldVariance(actual: string, planned: string): string | null {
  const plannedValue = Number(planned)
  if (!Number.isFinite(plannedValue) || plannedValue <= 0) return null
  const percent = Math.round(((Number(actual) - plannedValue) / plannedValue) * 10_000) / 100
  return (Object.is(percent, -0) ? 0 : percent).toFixed(2)
}

/** "-20.00" → "−20,00%"; "20.00" → "+20,00%" (a real minus sign, as the screens write it). */
/**
 * "Foi 100% do previsto": how much of the planned yield came out, from the variance the API
 * sends ("-7.50" → 92,5%). A yield on the mark read as an error when it showed "0,00%"
 * (production review R20).
 */
export function formatYieldShare(variance: string): string {
  return `Foi ${formatDecimal(addDecimal('100', variance, 2))}% do previsto`
}

export function formatVariance(variance: string): string {
  const text = formatDecimal(variance.replace(/^-/, ''), { minPlaces: 2, maxPlaces: 2 })
  if (variance.startsWith('-')) return `−${text}%`
  return Number(variance) === 0 ? `${text}%` : `+${text}%`
}

/** "3.000" → "3"; "2.500" → "2.5": the yield as the volume field starts (decimal text, dot). */
export function trimDecimal(value: string): string {
  return value.includes('.') ? value.replace(/0+$/, '').replace(/\.$/, '') : value
}

/** "Ordem criada: OP-2026-085." or "3 ordens criadas: OP-2026-085, OP-2026-086 e OP-2026-087." */
export function createdNotice(codes: string[]): string {
  if (codes.length === 1) return `Ordem criada: ${codes[0]}.`
  const list = `${codes.slice(0, -1).join(', ')} e ${codes[codes.length - 1]}`
  return `${codes.length} ordens criadas: ${list}.`
}

/** history.state → the notice brought from the Nova Produção (decision 33), once. */
export function readProductionNotice(state: unknown): string | null {
  if (typeof state !== 'object' || state === null || !('productionNotice' in state)) return null
  const notice = (state as { productionNotice: unknown }).productionNotice
  return typeof notice === 'string' && notice.length > 0 ? notice : null
}

/** "-30.00" → "30"; "-20.50" → "20,5": the hint of the low yield badge. */
export function percentBelow(variance: string): string {
  return formatDecimal(variance.replace(/^-/, ''))
}

const MINUTE_MS = 60_000

/** "24 min", "2 h", "1 dia", "3 dias": the gap of the expiry text. */
function gap(ms: number): string {
  if (ms < HOUR_MS) return `${Math.max(1, Math.floor(ms / MINUTE_MS))} min`
  if (ms < DAY_MS) return `${Math.floor(ms / HOUR_MS)} h`
  const days = Math.floor(ms / DAY_MS)
  return days === 1 ? '1 dia' : `${days} dias`
}

/**
 * The relative expiry of a lot (Production 08 §9.2), by the viewer's clock: "venceu há 2 h",
 * "vence em 16 h". The status comes from the server clock (decision 58); a depleted lot has no
 * date of depletion in the list: "sem saldo".
 */
export function expiryText(lot: { status: LotStatus; expires_at: string }, now: Date): string {
  if (lot.status === 'depleted') return 'sem saldo'
  const delta = new Date(lot.expires_at).getTime() - now.getTime()
  return delta <= 0 ? `venceu há ${gap(-delta)}` : `vence em ${gap(delta)}`
}

// --- completion (Production 10) --------------------------------------------------------------

/** Units of a portion: the order's and the smaller one of the same dimension (D2 of Production 07). */
export function portionUnits(unit: Unit): Unit[] {
  if (unit === 'l') return ['l', 'ml']
  if (unit === 'kg') return ['kg', 'g']
  return [unit]
}

export const LABELS_PER_ORDER_MAX = 50

export type PortioningChoice = { kind: 'whole' } | { kind: 'portions'; quantity: string; unit: Unit; count: number }

export interface PortioningSummary {
  labels: number
  /** "4 porções de 2 L + restante de 1,5 L". */
  text: string
  /** In the unit of the order; null without a remainder. */
  remainder: string | null
  /** The local check (the API confirms): above the yield or above 50 labels. */
  error: string | null
}

/** The portions of a completion, as the API counts them (Production 07 §5). */
export function portioningSummary(actual: string, unit: Unit, choice: PortioningChoice): PortioningSummary {
  if (choice.kind === 'whole') return { labels: 1, text: 'Lote inteiro', remainder: null, error: null }
  const { quantity, count } = choice
  const inOrderUnit = choice.unit === unit ? quantity : multiplyDecimal(quantity, '0.001', 3)
  const total = multiplyDecimal(inOrderUnit, String(count), 3)
  const portion = formatQuantity(quantity, choice.unit)
  const noun = count === 1 ? 'porção' : 'porções'
  if (compareDecimal(total, actual) > 0) {
    return { labels: count, text: '', remainder: null, error: `${count} ${noun} de ${portion} passam do rendimento de ${formatQuantity(actual, unit)}.` }
  }
  const left = addDecimal(actual, `-${total}`, 3)
  const remainder = compareDecimal(left, '0') > 0 ? left : null
  const labels = count + (remainder ? 1 : 0)
  const text = `${count} ${noun} de ${portion}${remainder ? ` + restante de ${formatQuantity(remainder, unit)}` : ''}`
  const error = labels > LABELS_PER_ORDER_MAX ? `No máximo ${LABELS_PER_ORDER_MAX} etiquetas por produção.` : null
  return { labels, text, remainder, error }
}

/**
 * The expiry the screen foresees (D1): now plus the period of the mode, or the earliest lot the
 * PVPS will consume, when sooner (decision 54). The recorded one comes from the server.
 */
export function predictedExpiry(
  now: Date,
  shelfLifeHours: number,
  plannedLots: { id: string; code: string; item_name: string; expires_at: string }[],
): { expiresAt: Date; limitedBy: (typeof plannedLots)[number] | null; byRecipe: Date } {
  const byRecipe = new Date(now.getTime() + shelfLifeHours * HOUR_MS)
  const earliest = [...plannedLots].sort((a, b) => a.expires_at.localeCompare(b.expires_at))[0] ?? null
  if (earliest && new Date(earliest.expires_at) < byRecipe) {
    return { expiresAt: new Date(earliest.expires_at), limitedBy: earliest, byRecipe }
  }
  return { expiresAt: byRecipe, limitedBy: null, byRecipe }
}

/** "A", "A e B", "A, B e C". */
export function joinLabels(labels: string[]): string {
  if (labels.length <= 1) return labels[0] ?? ''
  return `${labels.slice(0, -1).join(', ')} e ${labels[labels.length - 1]}`
}

/** Balance over the initial quantity, 0 to 100: the width of the bar (display only). */
export function balancePercent(balance: string, initial: string): number {
  const total = Number(initial)
  if (!(total > 0)) return 0
  return Math.min(100, Math.max(0, Math.round((Number(balance) / total) * 100)))
}

// --- readings and lots without stock (Production 21) ------------------------------------------

const DAY_MONTH = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit' })
const HOUR_MINUTE = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' })

/** "05/12", in the browser's time zone. */
export function dayMonth(iso: string): string {
  return DAY_MONTH.format(new Date(iso))
}

/** "14:30", in the browser's time zone. */
export function hourMinute(iso: string): string {
  return HOUR_MINUTE.format(new Date(iso))
}

/** Admin and stockist get the balance; the cook and the device get portions only (Inventory 31). */
export function isManagerLot<T extends AnyLot | AnyLotListItem>(lot: T): lot is Extract<T, Lot | LotListItem> {
  return 'balance' in lot
}

/** "7 de 10 porções de 0,5 kg"; a whole lot: "Lote inteiro" or "Lote inteiro · usado". */
export function lotPortionsText(lot: {
  portioning: 'whole' | 'portions'
  labels_in_stock: number
  portion_count: number | null
  portion_quantity: string | null
  item: { unit: Unit }
}): string {
  if (lot.portioning === 'whole' || lot.portion_count === null) return lot.labels_in_stock > 0 ? 'Lote inteiro' : 'Lote inteiro · usado'
  const noun = lot.portion_count === 1 ? 'porção' : 'porções'
  const size = lot.portion_quantity === null ? '' : ` de ${formatQuantity(lot.portion_quantity, lot.item.unit)}`
  return `${lot.labels_in_stock} de ${lot.portion_count} ${noun}${size}`
}

/** Whole hours since an instant, rounded down (the D06 warning). */
export function hoursSince(iso: string, now: Date): number {
  return Math.max(0, Math.floor((now.getTime() - new Date(iso).getTime()) / HOUR_MS))
}

const IN_STOCK: ReadonlySet<string> = new Set(['stored', 'label_pending'])

/**
 * The admin's "7 de 10 porções de 0,5 kg e 1 sobra de 0,2 kg" (D05), from the portions of the
 * lot: the portions still in stock, then the remainders and leftovers in stock.
 */
export function managerPortionsText(lot: Lot): string {
  const inStock = lot.portions.filter((portion) => IN_STOCK.has(portion.status))
  const base = lotPortionsText({
    portioning: lot.portioning,
    labels_in_stock: inStock.filter((portion) => portion.kind === 'portion' || portion.kind === 'whole').length,
    portion_count: lot.portion_count,
    portion_quantity: lot.portion_quantity,
    item: lot.item,
  })
  const spare = inStock.filter((portion) => portion.kind === 'remainder' || portion.kind === 'leftover')
  if (spare.length === 0) return base
  const total = spare.reduce((sum, portion) => addDecimal(sum, portion.quantity, 3), '0')
  return `${base} e ${spare.length} ${spare.length === 1 ? 'sobra' : 'sobras'} de ${formatQuantity(total, lot.item.unit)}`
}

/** Something of the lot is still in stock: the balance for the admin, the labels for the cook. */
export function lotHasStock(lot: AnyLot | AnyLotListItem): boolean {
  return isManagerLot(lot) ? compareDecimal(lot.balance, '0') > 0 : lot.labels_in_stock > 0
}

/** What a discard takes out: the kg for the admin, the portions for the cook (Production 21). */
export function lotStockText(lot: AnyLot | AnyLotListItem): string {
  return isManagerLot(lot) ? formatQuantity(lot.balance, lot.item.unit) : lotPortionsText(lot)
}
