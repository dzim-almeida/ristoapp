// Filters of the losses tab kept in the URL (Transactions 20 §5.3), with keys of their own so
// each tab keeps its filters. The URL comes from outside: each field falls back alone.
import { z } from 'zod'

import { SEARCH_MAX } from '../constants'
import type { LossesFilters, LossPeriod } from '../types'
import { isInstantRange, periodRange } from '../utils'
import { lossCauseSchema } from './declared-loss.schema'

export const LOSSES_QUERY_KEYS = new Set(['perda-busca', 'pessoa', 'causa', 'perda-periodo', 'perda-de', 'perda-ate', 'perda-pagina'])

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
  'perda-periodo': z.enum(['mes', '7-dias', 'hoje', 'tudo', 'painel']).catch(DEFAULT_LOSS_PERIOD).default(DEFAULT_LOSS_PERIOD),
  // Instants of the dashboard period (Transactions 21)
  'perda-de': z.string().nullable().catch(null).default(null),
  'perda-ate': z.string().nullable().catch(null).default(null),
  'perda-pagina': z.coerce.number().int().min(1).catch(1).default(1),
})

export const LOSSES_DEFAULTS: LossesFilters = {
  search: '',
  actorId: null,
  cause: null,
  period: DEFAULT_LOSS_PERIOD,
  from: null,
  to: null,
  page: 1,
}

/** route.query → filters. "painel" without two instants, the start first, is the default period. */
export function readLossesQuery(query: Record<string, unknown>): LossesFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = lossesQuerySchema.parse(
    Object.fromEntries([...LOSSES_QUERY_KEYS].map((key) => [key, first(query[key])])),
  )
  const panel = parsed['perda-periodo'] === 'painel' && isInstantRange(parsed['perda-de'], parsed['perda-ate'])
  const period = parsed['perda-periodo'] === 'painel' && !panel ? DEFAULT_LOSS_PERIOD : parsed['perda-periodo']
  return {
    search: parsed['perda-busca'],
    actorId: parsed.pessoa,
    cause: parsed.causa,
    period,
    from: panel ? parsed['perda-de'] : null,
    to: panel ? parsed['perda-ate'] : null,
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
  if (filters.period === 'painel' && filters.from && filters.to) {
    query['perda-de'] = filters.from
    query['perda-ate'] = filters.to
  }
  if (filters.page > 1) query['perda-pagina'] = String(filters.page)
  return query
}

/** The period in instants, in the browser's time zone; "tudo" has none; "painel" as it came. */
export function lossPeriodRange(
  filters: Pick<LossesFilters, 'period' | 'from' | 'to'>,
  now: Date,
): { occurredFrom: string | null; occurredTo: string | null } {
  if (filters.period === 'tudo') return { occurredFrom: null, occurredTo: null }
  const range = periodRange(filters.period, now, { from: filters.from, to: filters.to })
  return { occurredFrom: range.createdFrom, occurredTo: range.createdTo }
}
