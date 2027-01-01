// What an item cost before and now, in words (Dashboard 13 §4)
import { compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { PriceRow, Purchases } from '../types'
import { monthName, percent, shortDate } from './format'

export type Comparison = NonNullable<Purchases['prices']>['comparison']

/** "outubro", "junho a agosto"; the year of another one is written once when both months are of it. */
function monthsBefore(first: string, last: string): string {
  const [from, to] = [monthName(first).toLowerCase(), monthName(last).toLowerCase()]
  if (first === last) return to
  return `${first.slice(0, 4) === last.slice(0, 4) ? from.split(' de ')[0] : from} a ${to}`
}

function before({ kind, cycles, first_month: first, last_month: last, year, before_day: day }: Comparison): string {
  if (kind === 'previous_purchase') return 'a compra anterior'
  if (kind === 'last_purchase') return day ? `a última compra antes de ${shortDate(day)}` : 'a última compra'
  if (kind === 'last_cycle') return 'o último ciclo'
  if (year !== null) return String(year)
  if (first && last) return monthsBefore(first, last)
  return cycles > 1 ? `os ${cycles} ciclos anteriores` : 'o ciclo anterior'
}

/** "Comparado com outubro". */
export const comparedWith = (comparison: Comparison): string => `Comparado com ${before(comparison)}`

/** Compared with a period, the subtitle also says the order. */
export function pricesDescription(comparison: Comparison): string {
  const withPeriod = comparison.kind === 'previous_period' || comparison.kind === 'last_cycle'
  return withPeriod ? `${comparedWith(comparison)}, maior diferença primeiro` : comparedWith(comparison)
}

/** Two prices to compare: with two places or, if they would look the same, with four (D3). */
export function comparedPrices(one: string, other: string): [string, string] {
  const [short, shortOther] = [formatMoney(one), formatMoney(other)]
  if (short !== shortOther) return [short, shortOther]
  const long = (price: string): string => `R$ ${formatDecimal(price, { minPlaces: 4, maxPlaces: 4 })}`
  return [long(one), long(other)]
}

/** "R$ 62,00 → R$ 67,00 por kg". */
export function priceChange({ previous_price: previous, price, unit, previous_date: date }: PriceRow): string {
  const [was, is] = comparedPrices(previous, price)
  return `${date ? `Última compra em ${shortDate(date)} · ` : ''}${was} → ${is} por ${UNIT_LABELS[unit]}`
}

export const wentUp = ({ difference }: PriceRow): boolean => compareDecimal(difference, '0') > 0

/** "R$ 420,00 a mais". */
export const priceDifference = (row: PriceRow): string =>
  wentUp(row) ? `${formatMoney(row.difference)} a mais` : `${formatMoney(row.difference.replace('-', ''))} a menos`

/** "8,1%", without the sign: the arrow and its name say the direction. */
export const priceVariation = ({ change_percent: change }: PriceRow): string => percent(change.replace('-', ''))
