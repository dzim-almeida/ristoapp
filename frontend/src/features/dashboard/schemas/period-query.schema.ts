// The period in the address (Dashboard 07 §5): route.query ↔ choice → parameters of the API. The names in the URL are
// in Portuguese, as in the other screens. The URL comes from outside: an incomplete choice counts as none.
import { z } from 'zod'

import type { PeriodChoice, PeriodParams } from '../types'
import { monthSchema } from './common.schema'

const periodQuerySchema = z.discriminatedUnion('periodo', [
  z.object({ periodo: z.literal('ultimo-ciclo') }).transform((): PeriodChoice => ({ period: 'last_cycle' })),
  z.object({ periodo: z.literal('ultimos-3-ciclos') }).transform((): PeriodChoice => ({ period: 'last_3_cycles' })),
  z
    .object({ periodo: z.literal('personalizado'), de: z.uuid(), ate: z.uuid() })
    .transform(({ de, ate }): PeriodChoice => ({ period: 'custom', firstCountId: de, lastCountId: ate })),
  z.object({ periodo: z.literal('mes'), mes: monthSchema }).transform(({ mes }): PeriodChoice => ({ period: 'month', month: mes })),
  z.object({ periodo: z.literal('ultimos-3-meses') }).transform((): PeriodChoice => ({ period: 'last_3_months' })),
  z
    .object({ periodo: z.literal('ano'), ano: z.string().regex(/^2\d{3}$/) })
    .transform(({ ano }): PeriodChoice => ({ period: 'year', year: Number(ano) })),
  z.object({ periodo: z.literal('em-aberto') }).transform((): PeriodChoice => ({ period: 'open' })),
])

/** The keys a choice may write: the other filters of a page stay. */
export const PERIOD_QUERY_KEYS = ['periodo', 'mes', 'ano', 'de', 'ate'] as const

/** route.query → choice; null is the default period. From a repeated parameter the first value counts. */
export function readPeriodQuery(query: Record<string, unknown>): PeriodChoice | null {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value)
  const parsed = periodQuerySchema.safeParse(Object.fromEntries(PERIOD_QUERY_KEYS.map((key) => [key, first(query[key])])))
  return parsed.success ? parsed.data : null
}

export function toPeriodQuery(choice: PeriodChoice | null): Record<string, string> {
  switch (choice?.period) {
    case undefined:
      return {}
    case 'last_cycle':
      return { periodo: 'ultimo-ciclo' }
    case 'last_3_cycles':
      return { periodo: 'ultimos-3-ciclos' }
    case 'custom':
      return { periodo: 'personalizado', de: choice.firstCountId, ate: choice.lastCountId }
    case 'month':
      return { periodo: 'mes', mes: choice.month }
    case 'last_3_months':
      return { periodo: 'ultimos-3-meses' }
    case 'year':
      return { periodo: 'ano', ano: String(choice.year) }
    case 'open':
      return { periodo: 'em-aberto' }
  }
}

export function toPeriodParams(choice: PeriodChoice | null): PeriodParams {
  if (choice === null) return {}
  if (choice.period !== 'custom') return choice
  return { period: 'custom', first_count_id: choice.firstCountId, last_count_id: choice.lastCountId }
}
