import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from './constants'
import type { DayPeriod, LotStatus, Period, PeriodPreset, Unit } from './types'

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

const SHORTCUT_SIZES = [2, 5, 10]

/** Portions of a lot (decision 60): 2, 5 and 10 that are fewer than the stored ones, and "Todas". */
export function portionShortcuts(stored: number): { count: number; label: string }[] {
  if (stored <= 0) return []
  return [
    ...SHORTCUT_SIZES.filter((size) => size < stored).map((size) => ({ count: size, label: `${size} porções` })),
    { count: stored, label: `Todas · ${stored}` },
  ]
}

/** A whole lot (decision 60): 2, 5 and 10 of its unit that are less than the stored, and "Tudo". */
export function quantityShortcuts(stored: string, unit: Unit): { quantity: string; label: string }[] {
  if (!(Number(stored) > 0)) return []
  return [
    ...SHORTCUT_SIZES.filter((size) => size < Number(stored)).map((size) => ({
      quantity: String(size),
      label: formatQuantity(String(size), unit),
    })),
    { quantity: stored, label: `Tudo · ${formatQuantity(stored, unit)}` },
  ]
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
