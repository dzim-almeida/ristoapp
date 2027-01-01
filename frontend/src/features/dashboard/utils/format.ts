// How the Painel writes money, days and percents (Dashboard 07 §6.1). The sums stay in decimal text.
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { Unit } from '../types'

/** Names of the months, January first. */
export const MONTHS = [
  'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro',
] // prettier-ignore

const SAO_PAULO_MONTH = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit' })
/** "2026-12", in São Paulo. */
export const currentMonth = (): string => SAO_PAULO_MONTH.format(new Date())
const currentYear = (): string => currentMonth().slice(0, 4)

/** The sign of a printed number: U+2212 has the width of the digits. */
const signed = (text: string, prefix = ''): string => (text.startsWith('-') ? `−${prefix}${text.slice(1)}` : `${prefix}${text}`)

/** "43100.00" → "R$ 43.100"; "-400.00" → "−R$ 400". */
export function wholeMoney(value: string | null): string {
  return value === null ? '—' : signed(formatDecimal(value, { maxPlaces: 0 }), 'R$ ')
}

/** "45.7" → "45,7%". */
export function percent(value: string | null): string {
  return value === null ? '—' : `${signed(formatDecimal(value, { minPlaces: 1, maxPlaces: 1 }))}%`
}

/** "8.1" → "+8,1%"; "-4.7" → "−4,7%". */
export function signedPercent(value: string): string {
  const text = percent(value)
  return /^(−|0,0%)/.test(text) ? text : `+${text}`
}

/** "84.000", kg → "84 kg". */
export function quantity(value: string, unit: Unit): string {
  return `${signed(formatDecimal(value))} ${UNIT_LABELS[unit]}`
}

function writeDay(day: string, withYear: boolean): string {
  const [year, month, date] = day.split('-')
  return withYear ? `${date}/${month}/${year}` : `${date}/${month}`
}

const ofAnotherYear = (day: string): boolean => day.slice(0, 4) !== currentYear()

/** "03/12", or "03/12/2025" when it is not of the current year. */
export function shortDate(day: string): string {
  return writeDay(day, ofAnotherYear(day))
}

/** "03/12/2026", always with the year. */
export function fullDate(day: string): string {
  return writeDay(day, true)
}

/** "26/10 a 03/12"; both ends show the year when one of them is not of the current one. */
export function dayRange(start: string, end: string): string {
  const withYear = ofAnotherYear(start) || ofAnotherYear(end)
  return `${writeDay(start, withYear)} a ${writeDay(end, withYear)}`
}

/** "2026-11" → "Novembro"; of another year, "Novembro de 2025". */
export function monthName(month: string): string {
  const [year, number] = month.split('-')
  const name = MONTHS[Number(number) - 1]!
  return ofAnotherYear(month) ? `${name} de ${year}` : name
}

/** "2026-11" → "Nov", for the month grid and the axes, where the year is beside it. */
export function monthShort(month: string): string {
  return MONTHS[Number(month.slice(5)) - 1]!.slice(0, 3)
}

/** "1 ciclo", "2 ciclos". */
export function plural(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`
}
