// Days and instants (Stock-Count 07 §9.2): the day of a routine is the local one in São Paulo.
import type { HistoryPeriod, PeriodPreset } from '@/features/stock-count/types'
import { TIME_ZONE, WEEKDAY_SHORT } from '@/features/stock-count/constants'

const dayFormat = new Intl.DateTimeFormat('en-CA', { timeZone: TIME_ZONE, year: 'numeric', month: '2-digit', day: '2-digit' })
export const timeFormat = new Intl.DateTimeFormat('pt-BR', { timeZone: TIME_ZONE, hour: '2-digit', minute: '2-digit', hour12: false })

/** "YYYY-MM-DD" of an instant in São Paulo. */
export function localDay(instant: Date): string {
  return dayFormat.format(instant)
}

export const localToday = (now: Date): string => localDay(now)

/** A calendar day as a UTC date, so adding days and reading the weekday never cross a time zone. */
export function calendar(day: string): Date {
  return new Date(`${day}T12:00:00Z`)
}

export function addDays(day: string, days: number): string {
  const date = calendar(day)
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

/** "Hoje" for today, otherwise "Qua 25/11". */
export function formatDay(day: string, now: Date): string {
  return day === localToday(now) ? 'Hoje' : weekdayDay(day)
}

/** "Ter 24/11", never "Hoje": the next dates of a routine (§9.2). */
export function weekdayDay(day: string): string {
  const [, month, date] = day.split('-')
  return `${WEEKDAY_SHORT[calendar(day).getUTCDay()]} ${date}/${month}`
}

/** An instant as "12/11/2026", the day in São Paulo. */
export function formatDate(instant: string): string {
  const [year, month, day] = localDay(new Date(instant)).split('-')
  return `${day}/${month}/${year}`
}

/** "08:30:00" → "08:30". */
export const formatTime = (time: string): string => time.slice(0, 5)

/** The period filter of the executions as days, today included (§9.3); the week starts on Monday. */
export function periodDays(period: PeriodPreset | null, now: Date): { dateFrom: string | null; dateTo: string | null } {
  if (period === null) return { dateFrom: null, dateTo: null }
  const today = localToday(now)
  switch (period) {
    case 'today':
      return { dateFrom: today, dateTo: today }
    case 'week':
      return { dateFrom: addDays(today, -((calendar(today).getUTCDay() + 6) % 7)), dateTo: today }
    case 'month':
      return { dateFrom: `${today.slice(0, 8)}01`, dateTo: today }
    case 'last-30':
      return { dateFrom: addDays(today, -29), dateTo: today }
  }
}

/** The period of the history of a routine as days (Stock-Count 09 §8): today included. */
export function historyDays(period: HistoryPeriod, now: Date): { dateFrom: string | null; dateTo: string | null } {
  if (period === 'all') return { dateFrom: null, dateTo: null }
  const today = localToday(now)
  return { dateFrom: addDays(today, period === 'last-30' ? -29 : -89), dateTo: today }
}
