// Filters of the movements page kept in the URL (Transactions 05 §7.2). The URL comes from
// outside: each field falls back to its default alone.
import { z } from 'zod'

import { DEFAULT_PERIOD, ORIGIN_QUERY, SEARCH_MAX, TYPE_FILTERS } from '../constants'
import type { MovementsFilters } from '../types'
import { isInstantRange } from '../utils'

const DAY = /^\d{4}-\d{2}-\d{2}$/

/** The keys of the movements tab in the URL: the losses tab writes its own (Transactions 20). */
export const MOVEMENTS_QUERY_KEYS = new Set(['busca', 'tipo', 'origem', 'categoria', 'periodo', 'de', 'ate', 'pagina'])

export const movementsQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
    .default(''),
  // An old word (saida, perda, ajuste, consumo-venda, saldo-inicial) falls back to every type (Transactions 20)
  tipo: z
    .enum(Object.keys(TYPE_FILTERS) as [keyof typeof TYPE_FILTERS, ...(keyof typeof TYPE_FILTERS)[]])
    .nullable()
    .catch(null)
    .default(null),
  // Lines of production orders (Transactions 12), sale postings (Transactions 17) or counts only
  origem: z.enum(['producao', 'vendas', 'contagem']).nullable().catch(null).default(null),
  categoria: z.uuid().nullable().catch(null).default(null),
  periodo: z.enum(['hoje', '7-dias', 'mes', 'personalizado', 'painel']).catch(DEFAULT_PERIOD).default(DEFAULT_PERIOD),
  // Days of "personalizado" or instants of "painel": the period decides which (readMovementsQuery)
  de: z.string().nullable().catch(null).default(null),
  ate: z.string().nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

const ORIGINS = { producao: 'production', vendas: 'sales', contagem: 'stock_count' } as const

/**
 * route.query → filters. "personalizado" without both days (or with them reversed) is the default
 * period, and so is "painel" without two instants with a time zone, the start first (Transactions 21).
 */
export function readMovementsQuery(query: Record<string, unknown>): MovementsFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = movementsQuerySchema.parse({
    busca: first(query.busca),
    tipo: first(query.tipo),
    origem: first(query.origem),
    categoria: first(query.categoria),
    periodo: first(query.periodo),
    de: first(query.de),
    ate: first(query.ate),
    pagina: first(query.pagina),
  })
  const { de, ate } = parsed
  const days = !!de && !!ate && DAY.test(de) && DAY.test(ate) && de <= ate
  const custom = parsed.periodo === 'personalizado' && days
  const panel = parsed.periodo === 'painel' && isInstantRange(de, ate)
  const ranged = custom || panel
  return {
    search: parsed.busca,
    type: parsed.tipo,
    origin: parsed.origem ? ORIGINS[parsed.origem] : null,
    categoryId: parsed.categoria,
    period: ranged || (parsed.periodo !== 'personalizado' && parsed.periodo !== 'painel') ? parsed.periodo : DEFAULT_PERIOD,
    from: ranged ? de : null,
    to: ranged ? ate : null,
    page: parsed.pagina,
  }
}

/** filters → route.query, without the defaults: /movimentacoes alone is this month's history (J01). */
export function toMovementsQuery(filters: MovementsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.type) query.tipo = filters.type
  if (filters.origin) query.origem = ORIGIN_QUERY[filters.origin]
  if (filters.categoryId) query.categoria = filters.categoryId
  if (filters.period !== DEFAULT_PERIOD) query.periodo = filters.period
  if ((filters.period === 'personalizado' || filters.period === 'painel') && filters.from && filters.to) {
    query.de = filters.from
    query.ate = filters.to
  }
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
