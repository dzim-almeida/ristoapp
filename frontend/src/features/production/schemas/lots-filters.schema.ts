// Filters of the lots page kept in the URL (Production 08 §5): busca, situacao, categoria, pagina.
// The URL comes from outside: each field falls back to its default alone.
import { z } from 'zod'

import { LOT_SEARCH_MAX } from '../constants'
import type { LotsFilters, LotStatus } from '../types'

const STATUS_FROM_URL = {
  valido: 'valid',
  'vence-em-breve': 'expiring',
  vencido: 'expired',
  esgotado: 'depleted',
} as const satisfies Record<string, LotStatus>

export const LOT_STATUS_TO_URL: Record<LotStatus, keyof typeof STATUS_FROM_URL> = {
  valid: 'valido',
  expiring: 'vence-em-breve',
  expired: 'vencido',
  depleted: 'esgotado',
}

const lotsQuerySchema = z.object({
  busca: z
    .string()
    .trim()
    .max(LOT_SEARCH_MAX)
    .catch((ctx) => String(ctx.value ?? '').trim().slice(0, LOT_SEARCH_MAX))
    .default(''),
  situacao: z.enum(Object.keys(STATUS_FROM_URL) as [keyof typeof STATUS_FROM_URL]).nullable().catch(null).default(null),
  categoria: z.uuid().nullable().catch(null).default(null),
  pagina: z.coerce.number().int().min(1).catch(1).default(1),
})

/** route.query → filters. From a repeated parameter the first value counts. */
export function readLotsQuery(query: Record<string, unknown>): LotsFilters {
  const first = (value: unknown) => (Array.isArray(value) ? value[0] : value) ?? undefined
  const parsed = lotsQuerySchema.parse({
    busca: first(query.busca),
    situacao: first(query.situacao),
    categoria: first(query.categoria),
    pagina: first(query.pagina),
  })
  return {
    search: parsed.busca,
    status: parsed.situacao ? STATUS_FROM_URL[parsed.situacao] : null,
    categoryId: parsed.categoria,
    page: parsed.pagina,
  }
}

/** filters → route.query, without the empty ones. */
export function toLotsQuery(filters: LotsFilters): Record<string, string> {
  const query: Record<string, string> = {}
  if (filters.search) query.busca = filters.search
  if (filters.status) query.situacao = LOT_STATUS_TO_URL[filters.status]
  if (filters.categoryId) query.categoria = filters.categoryId
  if (filters.page > 1) query.pagina = String(filters.page)
  return query
}
