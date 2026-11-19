// Pure helpers of the sales screens: dates, percentages and the texts of a line (Sales 10 §9.2).
import type { PeriodPreset, PostingListEntry } from './types'

const DAY_MS = 24 * 60 * 60 * 1000

/** "YYYY-MM-DD" → its three parts, without going through Date (no time zone shift). */
function dayParts(day: string): { year: string; month: string; date: string } {
  const [year = '', month = '', date = ''] = day.split('-')
  return { year, month, date }
}

/** "09/11/2026" */
export function formatDay(day: string): string {
  const { year, month, date } = dayParts(day)
  return `${date}/${month}/${year}`
}

/** "03/11 a 09/11/2026"; with two years, both: "29/12/2025 a 04/01/2026". */
export function formatPeriod(start: string, end: string): string {
  const first = dayParts(start)
  const last = dayParts(end)
  const head = first.year === last.year ? `${first.date}/${first.month}` : formatDay(start)
  return `${head} a ${formatDay(end)}`
}

/** "03/11 a 09/11": the period of a card, without the year. */
export function formatShortPeriod(start: string, end: string): string {
  const first = dayParts(start)
  const last = dayParts(end)
  return `${first.date}/${first.month} a ${last.date}/${last.month}`
}

const pad = (value: number) => String(value).padStart(2, '0')

/** "10/11/2026 · 09:12", in the browser's time. */
export function formatDateTime(iso: string): string {
  const moment = new Date(iso)
  const day = `${pad(moment.getDate())}/${pad(moment.getMonth() + 1)}/${moment.getFullYear()}`
  return `${day} · ${pad(moment.getHours())}:${pad(moment.getMinutes())}`
}

/** "92.0" → "92%": the frame shows whole numbers (D6); null (no revenue) → "—". */
export function formatPercent(value: string | null): string {
  return value === null ? '—' : `${Math.round(Number(value))}%`
}

const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`

/** "Excel · 169 produtos", "CSV · 171 produtos" or "Manual · 12 itens". */
export function originLabel(entry: PostingListEntry): string {
  if (entry.source === 'manual') return `Manual · ${plural(entry.products_count, 'item', 'itens')}`
  const format = entry.file_format === 'xlsx' ? 'Excel' : entry.file_format === 'csv' ? 'CSV' : 'Arquivo'
  return `${format} · ${plural(entry.products_count, 'produto', 'produtos')}`
}

/** "3 com divergência" or "sem divergência". */
export function shortfallLabel(count: number): string {
  return count > 0 ? `${count} com divergência` : 'sem divergência'
}

/** "há 1 dia", "há 9 dias". */
export function daysAgoLabel(days: number): string {
  return `há ${plural(days, 'dia', 'dias')}`
}

/** First instant of a period of the filter, in UTC (Sales 10 §8); null = the whole history. */
export function periodStart(preset: PeriodPreset | null, now: Date): string | null {
  if (preset === null) return null
  if (preset === 'mes') return new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), 1)).toISOString()
  const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate())
  const days = preset === '30-dias' ? 30 : 90
  return new Date(today - days * DAY_MS).toISOString()
}
