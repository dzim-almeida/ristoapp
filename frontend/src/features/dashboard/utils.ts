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
