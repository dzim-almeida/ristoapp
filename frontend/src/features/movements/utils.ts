import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import type { Movement, Period, PeriodPreset } from './types'

const startOfDay = (date: Date) => new Date(date.getFullYear(), date.getMonth(), date.getDate())
const addDays = (date: Date, days: number) => new Date(date.getFullYear(), date.getMonth(), date.getDate() + days)
/** "2026-10-01" → 00:00 of that day in the browser's time zone. */
function localDay(value: string): Date {
  const [year = 0, month = 1, day = 1] = value.split('-').map(Number)
  return new Date(year, month - 1, day)
}

/**
 * Instants of a period in the browser's time zone (decision 26), end exclusive (Transactions
 * 03 D1): "hoje" on 13/10 15:00 → 13/10 00:00 to 14/10 00:00, as ISO UTC.
 */
export function periodRange(
  preset: PeriodPreset,
  now: Date,
  custom: { from: string | null; to: string | null } = { from: null, to: null },
): Period {
  const today = startOfDay(now)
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
 * "2026-10-08T17:00:37Z" → "08/10/2026 14:00", in the browser's time zone. Second copy of the
 * inventory's formatDateTime (rule between features); unify on the third (Transactions 05 D5).
 */
export function formatDateTime(iso: string): string {
  return DATE_TIME.format(new Date(iso)).replace(',', '')
}

/** "15.000" + "kg" → "+15 kg"; "-2.450" → "-2,45 kg" (the sign is always shown). */
export function formatSignedQuantity(quantity: string, unit: string): string {
  const text = formatDecimal(quantity)
  return `${text.startsWith('-') ? '' : '+'}${text} ${unit}`
}

/** "45.500" + "kg" → "45,5 kg". */
export function formatQuantity(quantity: string, unit: string): string {
  return `${formatDecimal(quantity)} ${unit}`
}

/** The amount without the sign: the sign and the color are on the quantity (D3). */
export function formatAbsoluteMoney(value: string | null): string {
  return value === null ? '—' : formatMoney(value.replace(/^-/, ''))
}

/** A card amount with its sign before the currency: "-1500.00" → "-R$ 1.500,00". */
export function formatSignedMoney(value: string): string {
  return value.startsWith('-') ? `-${formatMoney(value.slice(1))}` : formatMoney(value)
}

/** "100.0000" + "kg" → "R$ 100,00 / kg" (up to 4 places, as the cost per gram); null → null. */
export function formatUnitCost(value: string | null, unit: string): string | null {
  if (value === null) return null
  return `R$ ${formatDecimal(value, { minPlaces: 2, maxPlaces: 4 })} / ${unit}`
}

/** "movimentação" or "movimentações" after the count. */
export function movementsNoun(count: number): string {
  return count === 1 ? 'movimentação' : 'movimentações'
}

/** "1 estorno" / "12 estornos". */
export function reversalsText(count: number): string {
  return `${count} ${count === 1 ? 'estorno' : 'estornos'}`
}

/** "Filé mignon · PROD-0012", or the name alone. */
export function itemLabel(movement: Movement): string {
  return movement.item.sku ? `${movement.item.name} · ${movement.item.sku}` : movement.item.name
}
