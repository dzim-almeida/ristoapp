// Pure helpers of the sales screens: dates, percentages and the texts of a line (Sales 10 §9.2).
import type { PeriodPreset, PostingListEntry, PostingPeriod } from './types'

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

// --- upload and period (Sales 11) ----------------------------------------------------------------

/** "YYYY-MM-DD" → days since the epoch, in UTC (no time zone shift between days). */
function dayNumber(day: string): number {
  const { year, month, date } = dayParts(day)
  return Date.UTC(Number(year), Number(month) - 1, Number(date)) / DAY_MS
}

function dayFromNumber(value: number): string {
  return new Date(value * DAY_MS).toISOString().slice(0, 10)
}

/** The day in the browser's time, "YYYY-MM-DD" (decision 22: the dates of the period are local). */
export function localDay(now: Date): string {
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

export function addDays(day: string, days: number): string {
  return dayFromNumber(dayNumber(day) + days)
}

/** From the day after the last posting until yesterday (Sales 11 §9.1); nothing without a posting. */
export function suggestPeriod(postedUntil: string | null, today: string): PostingPeriod | null {
  if (postedUntil === null) return null
  const yesterday = addDays(today, -1)
  const next = addDays(postedUntil, 1)
  return { start: next < yesterday ? next : yesterday, end: yesterday }
}

/** Both days counted: "10 dias", "1 dia". */
export function periodDays(start: string, end: string): string {
  return plural(dayNumber(end) - dayNumber(start) + 1, 'dia', 'dias')
}

const dayMonth = (day: string) => {
  const { month, date } = dayParts(day)
  return `${date}/${month}`
}

/** The days a period shares with a posting: "10/11", "08/11 e 09/11" or "de 08/11 a 17/11". */
export function overlapDays(period: PostingPeriod, overlap: { period_start: string; period_end: string }): string {
  const start = period.start > overlap.period_start ? period.start : overlap.period_start
  const end = period.end < overlap.period_end ? period.end : overlap.period_end
  const days = dayNumber(end) - dayNumber(start) + 1
  if (days <= 1) return dayMonth(start)
  if (days === 2) return `${dayMonth(start)} e ${dayMonth(end)}`
  return `de ${dayMonth(start)} a ${dayMonth(end)}`
}

const ONE_DECIMAL = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })

/** "14 KB", "1,2 MB" */
export function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${ONE_DECIMAL.format(bytes / (1024 * 1024))} MB`
}

/** The checks of the screen before sending (Sales 11 §6); the server stays the authority. */
export function uploadFileError(file: File, maxBytes: number, extensions: string[]): string | null {
  const name = file.name.toLowerCase()
  if (!extensions.some((extension) => name.endsWith(extension))) {
    return 'Use um arquivo CSV ou Excel (.xlsx) do relatório de vendas do caixa.'
  }
  if (file.size > maxBytes) return 'O arquivo passa de 5 MB. Gere o relatório de um período menor.'
  return null
}
