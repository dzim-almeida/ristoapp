// Pure helpers of the settings pages (Settings 05)
import { formatDecimal } from '@/shared/utils/decimal'
import { formatPhone } from '@/shared/utils/phone'

import { HISTORY_FIELDS } from './constants'

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })
const DAY_MONTH = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit' })
const TIME = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' })

/** Name of a history field in PT-BR; an unknown one shows as it came. */
export function historyFieldLabel(field: string): string {
  return HISTORY_FIELDS[field]?.label ?? field
}

/** A history value as the screen shows it: decimal comma, masks, "—" when empty. */
export function formatHistoryValue(field: string, value: string | null): string {
  if (value === null || value === '') return '—'
  switch (HISTORY_FIELDS[field]?.format) {
    case 'percent':
      return `${formatDecimal(value, { minPlaces: 2, maxPlaces: 2 })}%`
    case 'decimal':
      return formatDecimal(value, { minPlaces: 2, maxPlaces: 2 })
    case 'percentInt':
      return `${value}% do mínimo`
    case 'hours':
      return `${value} h`
    case 'zipCode':
      return /^\d{8}$/.test(value) ? `${value.slice(0, 5)}-${value.slice(5)}` : value
    case 'phone':
      return formatPhone(value)
    default:
      return value
  }
}

/** "02/12/2026, 14:30". */
export function formatChangedAt(iso: string): string {
  const date = new Date(iso)
  return `${DATE.format(date)}, ${TIME.format(date)}`
}

/** "hoje, 14:30" or "28/11, 07:00": the last test print (Settings 05 §4.2). */
export function formatPrintTest(iso: string, now: Date = new Date()): string {
  const date = new Date(iso)
  const today = date.getFullYear() === now.getFullYear() && date.getMonth() === now.getMonth() && date.getDate() === now.getDate()
  return `${today ? 'hoje' : DAY_MONTH.format(date)}, ${TIME.format(date)}`
}
