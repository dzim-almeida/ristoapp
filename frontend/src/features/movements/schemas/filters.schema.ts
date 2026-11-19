// Filters of the movements page kept in the URL (Transactions 05 §7.2). The URL comes from
// outside: each field falls back to its default alone.
import { z } from 'zod'

import { ORIGIN_QUERY, SEARCH_MAX } from '../constants'
import type { MovementsFilters } from '../types'

const DAY = /^\d{4}-\d{2}-\d{2}$/

export const movementsQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, SEARCH_MAX))
    .default(''),
  tipo: z
    .enum(['entrada', 'entrada-producao', 'saida', 'consumo-venda', 'perda', 'ajuste', 'estorno', 'saldo-inicial'])
    .nullable()
    .catch(null)
    .default(null),
  // Lines of production orders (Transactions 12) or of sale postings (Transactions 17) only
  origem: z.enum(['producao', 'vendas']).nullable().catch(null).default(null),
  categoria: z.uuid().nullable().catch(null).default(null),
  periodo: z.enum(['hoje', '7-dias', 'mes', 'personalizado']).catch('hoje').default('hoje'),
  de: z.string().regex(DAY).nullable().catch(null).default(null),
  ate: z.string().regex(DAY).nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** route.query → filters. "personalizado" without both days (or with them reversed) is "hoje". */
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
  const custom = parsed.periodo === 'personalizado' && parsed.de && parsed.ate && parsed.de <= parsed.ate
  return {
    search: parsed.busca,
    type: parsed.tipo,
    origin: parsed.origem === 'vendas' ? 'sales' : parsed.origem ? 'production' : null,
    categoryId: parsed.categoria,
    period: custom ? 'personalizado' : parsed.periodo === 'personalizado' ? 'hoje' : parsed.periodo,
    from: custom ? parsed.de : null,
    to: custom ? parsed.ate : null,
    page: parsed.pagina,
  }
}

/** filters → route.query, without the defaults: /movimentacoes alone is today's history. */
export function toMovementsQuery(filters: MovementsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.type) query.tipo = filters.type
  if (filters.origin) query.origem = ORIGIN_QUERY[filters.origin]
  if (filters.categoryId) query.categoria = filters.categoryId
  if (filters.period !== 'hoje') query.periodo = filters.period
  if (filters.period === 'personalizado' && filters.from && filters.to) {
    query.de = filters.from
    query.ate = filters.to
  }
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
