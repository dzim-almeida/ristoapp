// Filters of the losses tab kept in the URL (Transactions 20 §5.3), with keys of their own so
// each tab keeps its filters. The URL comes from outside: each field falls back alone.
import { z } from 'zod'

import { SEARCH_MAX } from '../constants'
import type { LossesFilters, LossPeriod } from '../types'
import { periodRange } from '../utils'
import { lossCauseSchema } from './declared-loss.schema'

export const LOSSES_QUERY_KEYS = new Set(['perda-busca', 'pessoa', 'causa', 'perda-periodo', 'perda-pagina'])

const DEFAULT_LOSS_PERIOD: LossPeriod = 'mes'

const lossesQuerySchema = z.object({
  'perda-busca': z
    .string()
    .trim()
    .max(SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
    .default(''),
  pessoa: z.uuid().nullable().catch(null).default(null),
  causa: lossCauseSchema.nullable().catch(null).default(null),
  'perda-periodo': z.enum(['mes', '7-dias', 'hoje', 'tudo']).catch(DEFAULT_LOSS_PERIOD).default(DEFAULT_LOSS_PERIOD),
  'perda-pagina': z.coerce.number().int().min(1).catch(1).default(1),
})

export const LOSSES_DEFAULTS: LossesFilters = { search: '', actorId: null, cause: null, period: DEFAULT_LOSS_PERIOD, page: 1 }

/** route.query → filters. */
export function readLossesQuery(query: Record<string, unknown>): LossesFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = lossesQuerySchema.parse(
    Object.fromEntries([...LOSSES_QUERY_KEYS].map((key) => [key, first(query[key])])),
  )
  return {
    search: parsed['perda-busca'],
    actorId: parsed.pessoa,
    cause: parsed.causa,
    period: parsed['perda-periodo'],
    page: parsed['perda-pagina'],
  }
}

/** filters → route.query, without the defaults. */
export function toLossesQuery(filters: LossesFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query['perda-busca'] = filters.search
  if (filters.actorId) query.pessoa = filters.actorId
  if (filters.cause) query.causa = filters.cause
  if (filters.period !== DEFAULT_LOSS_PERIOD) query['perda-periodo'] = filters.period
  if (filters.page > 1) query['perda-pagina'] = String(filters.page)
  return query
}

/** The period in instants, in the browser's time zone; "tudo" has none. */
export function lossPeriodRange(period: LossPeriod, now: Date): { occurredFrom: string | null; occurredTo: string | null } {
  if (period === 'tudo') return { occurredFrom: null, occurredTo: null }
  const range = periodRange(period, now, { from: null, to: null })
  return { occurredFrom: range.createdFrom, occurredTo: range.createdTo }
}
