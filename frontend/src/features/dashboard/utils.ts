import { formatMoney } from '@/shared/utils/decimal'
import { toApiError } from '@/shared/api/errors'

// Formatting of the dashboard. Day texts (YYYY-MM-DD) are read as text and never pass through a
// Date with a time zone (Dashboard 07 §5); only the position clock is local (decision D6).

const pad = (value: number): string => String(value).padStart(2, '0')

/** dd/mm of a YYYY-MM-DD text, without any date arithmetic. */
export function formatDay(day: string): string {
  const [, month, dayOfMonth] = day.split('-')
  return `${dayOfMonth}/${month}`
}

/** Adds days to a YYYY-MM-DD text in UTC, so no local time zone can shift the day. */
export function addDays(day: string, days: number): string {
  const [year, month, dayOfMonth] = day.split('-').map(Number)
  const date = new Date(Date.UTC(year, month - 1, dayOfMonth + days))
  return `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-${pad(date.getUTCDate())}`
}

/** The cycle label: starts the day after the start cut ("23/11 a 29/11/2026", Dashboard 08 §7.9). */
export function formatCycleRange(startDay: string, endDay: string): string {
  const [year, month, dayOfMonth] = endDay.split('-')
  return `${formatDay(addDays(startDay, 1))} a ${dayOfMonth}/${month}/${year}`
}

/** "07/12/2026, 09:40" in the clock of the browser (the position of the moment, decision D6). */
export function formatPosition(iso: string): string {
  const date = new Date(iso)
  const day = `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()}`
  return `${day}, ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

/** The label of the cycles pill of the header (Dashboard 07 §7.1). */
export function cyclesPillLabel(count: number): string {
  if (count === 0) return 'Nenhuma contagem completa'
  if (count === 1) return 'Último ciclo'
  return `Últimos ${count} ciclos`
}

/** Drops the filters without value, so no "undefined" goes to the URL or to the query key. */
export function cleanQuery(query: Record<string, string | undefined>): Record<string, string> {
  return Object.fromEntries(Object.entries(query).filter((entry): entry is [string, string] => entry[1] !== undefined))
}

/**
 * One retry, for network and server failures only: a 4xx answer (such as 403 FORBIDDEN_ROLE) is a
 * decision about the role or the request, so it is shown at once (Dashboard 07 D7, Revisão 3).
 */
export function retryOnce(failureCount: number, error: unknown): boolean {
  const { status } = toApiError(error)
  if (status >= 400 && status < 500) return false
  return failureCount < 1
}

/** "R$ 120,00" for a plus value and "-R$ 120,00" for a minus one (the sign goes before R$, as in the frames). */
export function formatSignedMoney(value: string): string {
  const negative = value.startsWith('-')
  const magnitude = negative ? value.slice(1) : value
  return `${negative ? '-' : ''}R$ ${formatMoneyDigits(magnitude)}`
}

/** A percent from the API ("-3.0") as shown on the screen: no sign (the arrow says it), comma as decimal mark. */
export function formatPercent(changePercent: string): string {
  return `${changePercent.replace('-', '').replace('.', ',')}%`
}

/** "23–29/11" (same month) or "23/11–02/12" for the cycle chips, starting the day after the start cut. */
export function formatCycleShort(startDay: string, endDay: string): string {
  const start = addDays(startDay, 1)
  const [, startMonth, startDayOfMonth] = start.split('-')
  const [, endMonth, endDayOfMonth] = endDay.split('-')
  if (startMonth === endMonth) return `${startDayOfMonth}–${endDayOfMonth}/${endMonth}`
  return `${startDayOfMonth}/${startMonth}–${endDayOfMonth}/${endMonth}`
}

/** dd/mm of an instant, in the clock of the browser (the revision day, decision D6). */
export function formatLocalDayMonth(iso: string): string {
  const date = new Date(iso)
  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}`
}

/** The text after the value when the card has no variation (Dashboard 08 §5). */
export function noComparisonLabel(reason: 'first_cycle' | 'not_adjacent' | 'without_value', withoutValueCount = 0): string {
  if (reason === 'first_cycle') return 'Sem comparação · primeiro ciclo'
  if (reason === 'not_adjacent') return 'Sem comparação · ciclo anterior incompleto'
  if (withoutValueCount > 0) return `Sem comparação · ${withoutValueCount} sem valor`
  return 'Sem comparação · perdas antigas sem valor'
}

function formatMoneyDigits(value: string): string {
  return formatMoney(value).replace('R$ ', '')
}

/** "23/11 a 29/11" for the cycle selector button (no year, the day after the start cut). */
export function formatCycleDayMonth(startDay: string, endDay: string): string {
  return `${formatDay(addDays(startDay, 1))} a ${formatDay(endDay)}`
}

/** True for a value written as zero ("0.00"), without turning it into a number. */
export function isZeroValue(value: string): boolean {
  return /^-?0+(\.0+)?$/.test(value)
}

/** True for a negative value written as text. */
export function isNegativeValue(value: string): boolean {
  return value.startsWith('-')
}

/**
 * The axis of the history chart: the smallest step of 1, 2 or 5 × 10ⁿ whose triple reaches the
 * biggest value (Dashboard 14 §6). Without a positive value the step is R$ 1 mil.
 */
export function axisStep(maxValue: number): number {
  if (maxValue <= 0) return 1000
  for (let exponent = 0; ; exponent += 1) {
    for (const base of [1, 2, 5]) {
      const step = base * 10 ** exponent
      if (3 * step >= maxValue) return step
    }
  }
}

/** Heights of the bars as a fraction of the axis top: text to number, only for the drawing (decision D3). */
export function barHeights(values: string[], ceiling: number): number[] {
  return values.map((value) => Math.min(1, Math.max(0, Number(value)) / ceiling))
}

/** "R$ 850" below R$ 1.000 and "R$ 12,4 mil" from it: a label for the bar only, never a total. */
export function formatCompactMoney(value: string): string {
  const amount = Number(value)
  if (Math.abs(amount) < 1000) return `${amount < 0 ? '-' : ''}R$ ${Math.abs(Math.round(amount))}`
  return `${amount < 0 ? '-' : ''}R$ ${(Math.abs(amount) / 1000).toFixed(1).replace('.', ',')} mil`
}

/** "+3,3%" or "−1,5%": the sign of the variation, with the real minus sign. */
export function formatSignedPercent(changePercent: string): string {
  const sign = changePercent.startsWith('-') ? '−' : '+'
  return `${sign}${formatPercent(changePercent)}`
}

/**
 * The donut legend: up to five lines. With more categories, the four biggest stay and the rest are
 * "Outras categorias", summed as text (Dashboard 09 §5.1, decision D2).
 */
export function groupCategories<T extends { name: string; value: string; share_percent: string | null }>(
  categories: T[],
  addMoney: (a: string, b: string) => string,
  addShare: (a: string, b: string) => string,
): { name: string; value: string; share_percent: string | null; grouped: boolean }[] {
  const rows = categories.map((category) => ({ ...category, grouped: false }))
  if (rows.length <= 5) return rows
  const head = rows.slice(0, 4)
  const rest = rows.slice(4)
  const value = rest.reduce((sum, row) => addMoney(sum, row.value), '0.00')
  const share = rest.every((row) => row.share_percent !== null)
    ? rest.reduce((sum, row) => addShare(sum, row.share_percent!), '0.0')
    : null
  return [...head, { name: 'Outras categorias', value, share_percent: share, grouped: true }]
}

/** "35%" for the legend: the share without the ",0" that the frame does not show. */
export function formatShare(share: string | null): string {
  if (share === null) return '—'
  return `${share.replace(/,0$|\.0$/, '')}%`
}

/** The note of the stock section: the position and the last complete count, when there is one (Dashboard 09 §5.4). */
export function formatPositionNote(asOf: string, lastCompleteDay?: string): string {
  const position = `Posição de ${formatPosition(asOf)}`
  return lastCompleteDay ? `${position} · última contagem completa em ${formatDay(lastCompleteDay)}` : position
}

/** "96", "72,5": a quantity as text without the zeros the API keeps (3 places). Never a number. */
export function formatQuantity(value: string): string {
  const [integer, fraction = ''] = value.split('.')
  const trimmed = fraction.replace(/0+$/, '')
  return trimmed ? `${integer},${trimmed}` : integer
}

/** "40,9%" from the API's "40.9": the CMV percent as the screen writes it. */
export function formatCmvPercent(value: string): string {
  return `${value.replace('.', ',')}%`
}
