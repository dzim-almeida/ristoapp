// The period of the CMV in the URL (Stock-Count 24 §4, D4): ?modo=&de=&ate=. Anything invalid falls back to
// the current week (D2), never an error.
import { z } from 'zod'

import { CMV_PERIOD_MAX_DAYS } from '../constants'
import { daysBetween, periodOf, type CmvMode, type CmvPeriod } from '../utils'
import { daySchema } from './common.schema'

// No day mode: a cycle goes from a closing to the next one (Stock-Count 32 §10.5)
export const CMV_MODES = ['semana', 'quinzena', 'mes', 'livre'] as const satisfies readonly CmvMode[]

const modeSchema = z.enum(CMV_MODES)

export interface CmvFilters extends CmvPeriod {
  mode: CmvMode
}

/** Why a free period is refused, by field (the texts of G06). */
export function freePeriodError(period: CmvPeriod, today: string): string | null {
  if (period.end > today) return 'Escolha uma data até hoje.'
  if (period.start > period.end) return 'A data inicial vem antes da final.'
  if (daysBetween(period.start, period.end) > CMV_PERIOD_MAX_DAYS) return 'O período pode ter até 366 dias.'
  return null
}

/** Reads ?modo=&de=&ate= against today; a fixed mode is normalized to the period that holds `de`. */
export function parseCmvQuery(query: Record<string, unknown>, today: string): CmvFilters {
  const fallback: CmvFilters = { mode: 'semana', ...periodOf('semana', today) }
  const mode = modeSchema.safeParse(query.modo)
  const start = daySchema.safeParse(query.de)
  if (!mode.success) return fallback
  if (mode.data === 'livre') {
    const end = daySchema.safeParse(query.ate)
    if (!start.success || !end.success || freePeriodError({ start: start.data, end: end.data }, today)) return fallback
    return { mode: 'livre', start: start.data, end: end.data }
  }
  const day = start.success && start.data <= today ? start.data : today
  return { mode: mode.data, ...periodOf(mode.data, day) }
}

/** The query of a period, the inverse of parseCmvQuery. */
export const cmvQuery = (filters: CmvFilters): Record<string, string> =>
  filters.mode === 'livre' ? { modo: 'livre', de: filters.start, ate: filters.end } : { modo: filters.mode, de: filters.start }
